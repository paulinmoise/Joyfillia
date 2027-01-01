// What the part "Copies" of Save and share asks the add-on and the engine, and how it reads the answers (brief 365).
import { afterEach, describe, expect, it, vi } from 'vitest'

import type * as BrainApi from '../brain/api'

const call = vi.hoisted(() => vi.fn())
const engine = vi.hoisted(() => ({ closedConversations: vi.fn(), storedConversation: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<typeof BrainApi>()), call }))
vi.mock('../hermes', () => engine)

import { NoAnswer } from '../history'

import { copiesList, type FolderCopy, held } from './copiesList'

const wire = {
  name: 'session-0123abcd',
  path: 'D:\\cakes\\.worktrees\\session-0123abcd',
  unmerged: 2,
  unsaved: true,
  usable: true,
  left_out: false,
  made_at: '2026-12-29T09:00:00+00:00',
  size: { bytes: 50_331_648, more: false },
  whose: { kind: 'session', session_id: 'c-1' }
}

const copy = (over: Partial<FolderCopy>): FolderCopy => ({
  name: 'session-0123abcd',
  unmerged: 0,
  unsaved: false,
  leftOut: false,
  usable: true,
  madeAt: null,
  size: null,
  whose: null,
  ...over
})

afterEach(() => vi.resetAllMocks())

describe('the list of copies', () => {
  it('reads each copy with whose it is, its work, its age and its size, and the ones put away', async () => {
    const worker = { kind: 'worker', mission_id: 3, position: 1, agent: 'shema', title: 'June prices', lead: 'frank', session_id: 'c-boss' }

    call.mockResolvedValueOnce({
      copies: [wire, { ...wire, name: 'mission-3-1', whose: worker, size: null }, { ...wire, name: 'x', whose: null }],
      archived: [{ id: 'a1', name: 'session-9', unmerged: 1, unsaved: false, archived_at: '2026-12-27T00:00:00+00:00', whose: null }]
    })

    const read = await copiesList.read(4)

    expect(call).toHaveBeenCalledWith('/folders/history/copies/list', { method: 'POST', body: { workspace_id: 4 } })
    expect(read.copies[0]).toEqual({
      name: 'session-0123abcd',
      unmerged: 2,
      unsaved: true,
      leftOut: false,
      usable: true,
      madeAt: '2026-12-29T09:00:00+00:00',
      size: { bytes: 50_331_648, more: false },
      whose: { kind: 'session', sessionId: 'c-1' }
    })
    expect(read.copies[1].whose).toEqual({ kind: 'worker', missionId: 3, position: 1, agent: 'shema', title: 'June prices', lead: 'frank', sessionId: 'c-boss' })
    expect(read.copies[1].size).toBeNull()
    expect(read.copies[2].whose).toBeNull()
    expect(read.putAway).toEqual([{ id: 'a1', name: 'session-9', putAwayAt: '2026-12-27T00:00:00+00:00', whose: null }])
  })

  it('reads what an answer leaves out as not known, never as nothing', async () => {
    call.mockResolvedValueOnce({ copies: [{ name: 'x', whose: null }] })
    const [one] = (await copiesList.read(4)).copies

    expect(one).toMatchObject({ unmerged: null, unsaved: null, leftOut: null, usable: false, madeAt: null, size: null })
  })

  it('takes an answer it cannot read, or an owner it does not know, for no answer', async () => {
    for (const answer of [null, {}, { copies: [{}] }, { copies: [{ name: 'x' }] }, { copies: [{ name: 'x', whose: { kind: 'other' } }] }]) {
      call.mockResolvedValueOnce(answer)
      await expect(copiesList.read(4)).rejects.toBeInstanceOf(NoAnswer)
    }
  })
})

describe('a copy with more in it than git says', () => {
  it('reads the folders with a history of their own, and that it left its branch', async () => {
    call.mockResolvedValueOnce({ copies: [{ ...wire, own_history: ['app'], left_its_branch: true, not_merged: 'Why not.' }, { ...wire, own_history: [7], not_merged: 7 }] })
    const [one, strange] = (await copiesList.read(4)).copies

    expect(one).toMatchObject({ ownHistory: ['app'], leftItsBranch: true, notMerged: 'Why not.' })
    expect(strange.ownHistory).toBeUndefined()
    expect(strange.leftItsBranch).toBeUndefined()
    expect(strange.notMerged).toBeUndefined()
  })

  it('holds work when a folder in it has a history of its own', () => {
    expect(held(copy({ ownHistory: ['app'] }))).toBe('work')
  })
})

describe('what a copy holds', () => {
  it('says nothing new only when its saves, its changes and its left out files are all known to be none', () => {
    expect(held(copy({}))).toBe('nothing')
    expect(held(copy({ leftOut: true }))).toBe('left out')
    expect(held(copy({ unmerged: 1 }))).toBe('work')
    expect(held(copy({ unsaved: true, leftOut: null }))).toBe('work')

    for (const unknown of [{ unmerged: null }, { unsaved: null }, { leftOut: null }]) {
      expect(held(copy(unknown))).toBe('not known')
    }
  })
})

describe('throwing away', () => {
  it("goes through the door of whose the copy is, each with the Owner's yes", async () => {
    call.mockResolvedValue({})
    await copiesList.throwAway(4, copy({ whose: { kind: 'session', sessionId: 'c-1' } }))
    expect(call).toHaveBeenLastCalledWith('/sessions/copies/throw-away', { method: 'POST', body: { workspace_id: 4, name: 'session-0123abcd', yes: true } })

    await copiesList.throwAway(4, copy({ whose: { kind: 'worker', missionId: 3, position: 1, agent: 'shema', title: '', lead: 'frank', sessionId: null } }))
    expect(call).toHaveBeenLastCalledWith('/teams/3/throw-away', { method: 'POST', body: { position: 1, yes: true } })

    await copiesList.throwAway(4, copy({}))
    expect(call).toHaveBeenLastCalledWith('/folders/history/copies/throw-away', {
      method: 'POST',
      body: { workspace_id: 4, name: 'session-0123abcd', yes: true }
    })
    expect(call).toHaveBeenCalledTimes(3)
  })

  it("gives the add-on's own sentence when a door refuses, and no raw text otherwise", async () => {
    call.mockRejectedValueOnce(new Error('409: {"detail":"An Agent is still working in this copy."}'))
    await expect(copiesList.throwAway(4, copy({}))).rejects.toThrow('An Agent is still working in this copy.')

    call.mockRejectedValueOnce(new Error('socket hang up'))
    await expect(copiesList.throwAway(4, copy({}))).rejects.toBeInstanceOf(NoAnswer)
  })
})

describe('bringing back', () => {
  it('names the archive by its id, and waits longer than for a list', async () => {
    call.mockResolvedValueOnce({ copy: wire })
    await copiesList.bringBack(4, 'a1')
    expect(call).toHaveBeenCalledWith('/folders/history/copies/bring-back', { method: 'POST', body: { workspace_id: 4, id: 'a1' }, timeoutMs: 180_000 })
  })
})

describe('the Sessions of copies that are not on the list of open ones', () => {
  it('finds a closed one, and one only the engine’s own record knows', async () => {
    const closed = { id: 'c-9', session_key: 'c-1', profile: 'frank', title: 'Birthday page' }
    engine.closedConversations.mockResolvedValue([closed])
    engine.storedConversation.mockImplementation(async (id: string, profile: string) => {
      if (profile !== 'teta') {
        throw new Error('404: {"detail":"Session not found"}')
      }

      return { id, cwd: null, profile: null }
    })

    expect(await copiesList.sessions(['c-1', 'c-2'], ['default', 'teta'])).toEqual({
      'c-1': { is: 'closed', row: closed },
      'c-2': { is: 'open', row: { id: 'c-2', cwd: null, profile: 'teta' } }
    })
  })

  it('calls one gone only when every Agent’s engine says it has no record of it', async () => {
    engine.closedConversations.mockResolvedValue([])
    engine.storedConversation.mockRejectedValue(new Error('404: {"detail":"Session not found"}'))
    expect(await copiesList.sessions(['c-1'], ['default', 'frank'])).toEqual({ 'c-1': { is: 'gone' } })

    engine.storedConversation.mockRejectedValueOnce(new Error('404: {}')).mockRejectedValueOnce(new Error('the engine is starting'))
    expect(await copiesList.sessions(['c-1'], ['default', 'frank'])).toEqual({ 'c-1': { is: 'not known' } })
    expect(await copiesList.sessions(['c-1'], [])).toEqual({ 'c-1': { is: 'not known' } })
  })
})
