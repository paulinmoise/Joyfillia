// What the app sends to the `/sessions/copies` doors (brief 040, review 077).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const call = vi.hoisted(() => vi.fn())

vi.mock('../brain/api', async load => ({ ...(await load<object>()), call }))

import { saidWhy } from '../missions/api'

import { copiesApi } from './copies'

afterEach(() => {
  vi.clearAllMocks()
})

const NAME = 'session-0123abcd'
const MERGED = { merged: true, removed: true, clash: [] }

const CANNOT_TELL =
  'Joyfillia cannot tell whether the merge was finished. Look in Save and share: if the copy is still under Copies, press Merge into the folder again. Nothing is merged twice.'

const going = { merge: { run: 'r1', going: true, result: null, refused: null, failed: false } }
const ended = (end: object) => ({ merge: { run: 'r1', going: false, result: null, refused: null, failed: false, ...end } })

describe('the calls for a Session on a copy', () => {
  it('sends the Owner’s yes, true itself, only with "Throw it away"', async () => {
    call.mockResolvedValue({ thrown_away: 'session-0123abcd' })
    await copiesApi.throwAway(7, 'session-0123abcd')

    expect(call).toHaveBeenCalledWith('/sessions/copies/throw-away', {
      method: 'POST',
      body: { workspace_id: 7, name: 'session-0123abcd', yes: true }
    })

    call.mockResolvedValueOnce({ run: 'r1', going: true })
    call.mockResolvedValueOnce(ended({ result: { merged: true, removed: true, clash: [] } }))
    await copiesApi.merge(7, 'session-0123abcd', 'Work of Frank')
    expect(call.mock.calls[1][1].body).not.toHaveProperty('yes')
  })

  it('asks which copy a Session is held to by its ids, and says none when there is none', async () => {
    call.mockResolvedValue({ copy: { name: 'session-0123abcd', path: 'D:\\Work\\.worktrees\\session-0123abcd', workspace_id: 7 } })
    expect(await copiesApi.bound(['c1', 'k1'])).toEqual({
      name: 'session-0123abcd',
      path: 'D:\\Work\\.worktrees\\session-0123abcd',
      workspaceId: 7
    })
    expect(call).toHaveBeenCalledWith('/sessions/copies/bound', { method: 'POST', body: { session_ids: ['c1', 'k1'] } })

    call.mockResolvedValue({ copy: null })
    expect(await copiesApi.bound(['c2'])).toBeNull()
  })

  it('says that a copy holds more when its saves leave anything out', async () => {
    const one = { name: 'session-0123abcd', unmerged: 0, unsaved: false, left_out: false, own_history: [] as string[] }

    for (const [over, more] of [[{}, false], [{ left_out: true }, true], [{ own_history: ['app'] }, true]] as const) {
      call.mockResolvedValue({ copies: [{ ...one, ...over }] })
      expect(await copiesApi.state(7, one.name)).toEqual({ ...(more ? { more } : {}), unmerged: 0, unsaved: false })
    }
  })
})

// Brief 386: a merge may take longer than the window waits for one call, so it is started, and its end asked for.
describe('a long merge', () => {
  const start = async () => {
    call.mockResolvedValueOnce({ copy: { name: NAME, path: `D:\\Work\\.worktrees\\${NAME}`, workspace_id: 7 } })
    await copiesApi.bound(['c1', 'k1'])
    call.mockResolvedValueOnce({ run: 'r1', going: true })
    const settled = vi.fn()
    const merge = copiesApi.merge(7, NAME, 'Work of Frank')
    merge.then(settled, settled)

    return { merge, settled }
  }

  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
    call.mockReset()
  })

  it('is waited for past the 30 seconds of one call, and ends with what it did', async () => {
    const { merge, settled } = await start()
    call.mockResolvedValue(going)
    await vi.advanceTimersByTimeAsync(300_000)
    expect(settled).not.toHaveBeenCalled()
    // Asked for with the Session's ids: the add-on tells it to nobody else.
    expect(call).toHaveBeenLastCalledWith('/sessions/copies/merge/state', {
      method: 'POST',
      body: { workspace_id: 7, name: NAME, session_ids: ['c1', 'k1'] }
    })

    call.mockResolvedValue(ended({ result: MERGED }))
    await vi.advanceTimersByTimeAsync(2_000)
    expect(await merge).toEqual(MERGED)
  })

  it('goes on being waited for when one ask is lost', async () => {
    const { merge } = await start()
    call.mockRejectedValueOnce(new Error('Timed out connecting to Joyfillia backend after 30000ms'))
    call.mockResolvedValue(ended({ result: MERGED }))
    await vi.advanceTimersByTimeAsync(5_000)
    expect(await merge).toEqual(MERGED)
  })

  it('ends with the add-on’s own words when it was refused', async () => {
    const { settled } = await start()
    call.mockResolvedValue(ended({ refused: 'This folder has unsaved changes.' }))
    await vi.advanceTimersByTimeAsync(2_000)
    expect(saidWhy(settled.mock.calls[0][0])).toBe('This folder has unsaved changes.')
  })

  it.each([
    ['the engine was closed in between', { merge: null }],
    ['another merge took its place', { merge: { ...going.merge, run: 'r2' } }],
    ['its answer cannot be read', ended({ result: { merged: 'yes' } })]
  ])('says that it cannot tell, and what to do in either case, when %s', async (_, answer) => {
    const { settled } = await start()
    call.mockResolvedValue(answer)
    await vi.advanceTimersByTimeAsync(2_000)
    expect(saidWhy(settled.mock.calls[0][0])).toBe(CANNOT_TELL)
  })

  it('is given up after five asks lost in a row, and not after four', async () => {
    const { settled } = await start()
    const lost = () => call.mockRejectedValueOnce(new Error('the engine does not answer'))
    Array.from({ length: 4 }, lost)
    call.mockResolvedValueOnce(going)
    Array.from({ length: 4 }, lost)
    call.mockResolvedValueOnce(going)
    await vi.advanceTimersByTimeAsync(10_000)
    expect(settled).not.toHaveBeenCalled()

    call.mockRejectedValue(new Error('the engine does not answer'))
    await vi.advanceTimersByTimeAsync(4_000)
    expect(settled).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1_000)
    expect(saidWhy(settled.mock.calls[0][0])).toBe(CANNOT_TELL)
  })

  it('that goes on is told with the state of the copy, even while the copy is not listed', async () => {
    call.mockImplementation(async (path: string) => (path.endsWith('/merge/state') ? going : { copies: [] }))
    expect(await copiesApi.state(7, NAME)).toEqual({ unmerged: 0, unsaved: null, merging: true })
  })

  it('is asked for once by two strips of one Session, and both get the one end', async () => {
    const { merge } = await start()
    call.mockResolvedValue(going)
    const other = copiesApi.follow(7, NAME)
    const before = call.mock.calls.length
    await vi.advanceTimersByTimeAsync(3_000)
    expect(call.mock.calls.length - before).toBe(3)

    call.mockResolvedValue(ended({ result: MERGED }))
    await vi.advanceTimersByTimeAsync(1_000)
    // The very same answer: the Session is closed once for it (`OnACopy`, `closed`).
    expect(await other).toBe(await merge)
  })

  it('is followed by a strip opened later, which gets its end', async () => {
    call.mockResolvedValue(going)
    const followed = copiesApi.follow(7, NAME)
    await vi.advanceTimersByTimeAsync(3_000)
    call.mockResolvedValue(ended({ result: MERGED }))
    await vi.advanceTimersByTimeAsync(2_000)
    expect(await followed).toEqual(MERGED)
  })
})

it('a copy of a folder with no history may take longer than one call: its first save is made first', async () => {
  call.mockResolvedValue({ copy: { name: NAME, path: 'x', history_started: true } })
  await copiesApi.make('D:\\Work')
  expect(call).toHaveBeenLastCalledWith('/sessions/copies/make', { method: 'POST', body: { folder: 'D:\\Work' }, timeoutMs: 180_000 })
})
