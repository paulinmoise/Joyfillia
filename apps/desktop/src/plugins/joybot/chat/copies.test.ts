// What the app sends to the `/sessions/copies` doors (brief 040, review 077).
import { afterEach, describe, expect, it, vi } from 'vitest'

const call = vi.hoisted(() => vi.fn())

vi.mock('../brain/api', () => ({ call }))

import { copiesApi } from './copies'

afterEach(() => {
  vi.clearAllMocks()
})

describe('the calls for a Session on a copy', () => {
  it('sends the Owner’s yes, true itself, only with "Throw it away"', async () => {
    call.mockResolvedValue({ thrown_away: 'session-0123abcd' })
    await copiesApi.throwAway(7, 'session-0123abcd')

    expect(call).toHaveBeenCalledWith('/sessions/copies/throw-away', {
      method: 'POST',
      body: { workspace_id: 7, name: 'session-0123abcd', yes: true }
    })

    call.mockResolvedValue({ merged: true, removed: true, clash: [] })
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
      expect(await copiesApi.state(7, one.name)).toEqual({ more, unmerged: 0, unsaved: false })
    }
  })
})
