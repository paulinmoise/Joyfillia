import { afterEach, describe, expect, it, vi } from 'vitest'

import type * as BrainApi from './brain/api'

const call = vi.hoisted(() => vi.fn())

vi.mock('./brain/api', async original => ({ ...(await original<typeof BrainApi>()), call }))

import { historyApi, MOST_SAVES, NoAnswer, onlyHere, plainPath } from './history'

afterEach(() => vi.clearAllMocks())

describe("a folder's history, in plain words", () => {
  it('names a file by its name, with the folder it is in', () => {
    expect(plainPath('site/index.html')).toEqual({ name: 'index.html', place: 'site' })
    expect(plainPath('notes.md')).toEqual({ name: 'notes.md', place: '' })
    expect(plainPath('a/b/c.txt')).toEqual({ name: 'c.txt', place: 'a/b' })
  })

  it('counts the saves only on this computer, and says when the list was cut', () => {
    const save = (shared: boolean) => ({ id: 'x', line: 'l', by: 'b', at: '2026-11-21T10:00:00Z', shared })

    expect(onlyHere([save(false), save(true), save(false)])).toEqual({ count: 2, more: false })
    expect(onlyHere(Array.from({ length: MOST_SAVES }, () => save(false)))).toEqual({ count: MOST_SAVES, more: true })
    expect(onlyHere([])).toEqual({ count: 0, more: false })
  })

  it('reads what an Agent said beside a change, and the line it proposes', async () => {
    const said = { sentence: 'The order button is bigger and pink', by: 'Frank' }
    const proposed = { line: 'A bigger pink order button', by: 'Frank' }

    call.mockResolvedValueOnce({ history: true, changes: [{ path: 'site/index.html', kind: 'changed', said }, { path: 'b.md', kind: 'new' }], proposed })
    expect(await historyApi.changes(4)).toEqual({
      history: true,
      changes: [
        { path: 'site/index.html', kind: 'changed', said },
        { path: 'b.md', kind: 'new' }
      ],
      proposed
    })
  })

  it('reads which folders and files no save takes in, and nothing of another shape', async () => {
    call.mockResolvedValueOnce({ history: true, changes: [], own_history: ['app'], in_its_place: ['lib'], not_looked_at: ['prices.md'] })
    expect(await historyApi.changes(4)).toEqual({ history: true, changes: [], ownHistory: ['app'], inItsPlace: ['lib'], notLookedAt: ['prices.md'] })

    for (const strange of [null, 'app', [], [7], {}]) {
      call.mockResolvedValueOnce({ history: true, changes: [], own_history: strange, in_its_place: strange, not_looked_at: strange })
      expect(await historyApi.changes(4)).toEqual({ history: true, changes: [] })
    }
  })

  it('leaves out words of a shape it does not know, and never the change', async () => {
    for (const said of [null, 'words', {}, { sentence: 'a' }, { sentence: '', by: 'Frank' }, { sentence: 7, by: 'Frank' }, { sentence: 'a', by: '' }]) {
      call.mockResolvedValueOnce({ history: true, changes: [{ path: 'b.md', kind: 'new', said }], proposed: said })
      expect(await historyApi.changes(4)).toEqual({ history: true, changes: [{ path: 'b.md', kind: 'new' }] })
    }
  })

  it('asks each door for one Workspace and reads its answer', async () => {
    call.mockResolvedValueOnce({ history: true, changes: [{ path: 'b.md', kind: 'renamed', was: 'a.md' }] })
    expect(await historyApi.changes(4)).toEqual({ history: true, changes: [{ path: 'b.md', kind: 'renamed', was: 'a.md' }] })
    expect(call).toHaveBeenLastCalledWith('/folders/history/changes', { method: 'POST', body: { workspace_id: 4 } })

    call.mockResolvedValueOnce({ history: true, online: false, saves: [] })
    await historyApi.saves(4)
    expect(call).toHaveBeenLastCalledWith('/folders/history/saves', { method: 'POST', body: { workspace_id: 4, most: MOST_SAVES } })

    call.mockResolvedValueOnce({ save: { id: 'a1' } })
    await historyApi.save(4, 'June prices')
    expect(call).toHaveBeenLastCalledWith('/folders/history/save', { method: 'POST', body: { workspace_id: 4, line: 'June prices' } })

    call.mockResolvedValueOnce({ kept: 'k1' })
    expect(await historyApi.undoAll(4)).toBe('k1')
    expect(call).toHaveBeenLastCalledWith('/folders/history/undo-all', { method: 'POST', body: { workspace_id: 4 }, timeoutMs: 180_000 })

    call.mockResolvedValueOnce({ brought_back: 'k1' })
    await historyApi.bringBack(4, 'k1')
    expect(call).toHaveBeenLastCalledWith('/folders/history/bring-back', { method: 'POST', body: { workspace_id: 4, kept: 'k1' } })

    call.mockResolvedValueOnce({ made: true })
    await historyApi.start(4)
    expect(call).toHaveBeenLastCalledWith('/folders/history/start', { method: 'POST', body: { workspace_id: 4 } })
  })
})

describe('going back', () => {
  const undone = { kept: 'k1', at: '2026-12-29T10:00:00Z', files: 4, again: 1 }

  it('reads what Undo all took away, and leaves out what is not of the shape it knows', async () => {
    call.mockResolvedValueOnce({ seen: 's1', undone: [undone, null, 'x', { ...undone, files: '4' }, { ...undone, again: -1 }, { ...undone, kept: '' }] })
    expect(await historyApi.undone(4)).toEqual({ seen: 's1', undone: [undone] })
    expect(call).toHaveBeenLastCalledWith('/folders/history/undone', { method: 'POST', body: { workspace_id: 4 } })

    call.mockResolvedValueOnce({ seen: null })
    expect(await historyApi.undone(4)).toEqual({ seen: '', undone: [] })
  })

  it('sends back what the yes was given to, and waits as long as the add-on may write', async () => {
    call.mockResolvedValue({})
    await historyApi.bringBack(4, 'k1', 's1')
    expect(call).toHaveBeenLastCalledWith('/folders/history/bring-back', { method: 'POST', body: { workspace_id: 4, kept: 'k1', seen: 's1' }, timeoutMs: 180_000 })
    await historyApi.backTo(4, 'a1', 's1')
    expect(call).toHaveBeenLastCalledWith('/folders/history/back-to', { method: 'POST', body: { workspace_id: 4, save: 'a1', seen: 's1' }, timeoutMs: 180_000 })
    await historyApi.letGo(4, 'k1')
    expect(call).toHaveBeenLastCalledWith('/folders/history/let-go', { method: 'POST', body: { workspace_id: 4, kept: 'k1', yes: true } })
    call.mockReset()
  })

  it('never asks a question from an answer it cannot read', async () => {
    call.mockResolvedValueOnce({ files: 3, own: ['app', 7], seen: 's1' })
    expect(await historyApi.lookBack(4, 'a1')).toEqual({ files: 3, own: ['app'], seen: 's1' })

    call.mockResolvedValueOnce({ files: 3, own: [], seen: 's1', let_in: ['.env', 'a'], let_in_count: 7 })
    expect(await historyApi.lookBack(4, 'a1')).toEqual({ files: 3, letIn: { names: ['.env', 'a'], count: 7 }, own: [], seen: 's1' })

    // Files that would be let in and cannot be read are no "none": the person would not be told of them.
    const odder = [{ let_in: ['.env'] }, { let_in: '.env', let_in_count: 1 }, { let_in: [7], let_in_count: 1 }, { let_in_count: 3 }, { let_in: ['a', 'b'], let_in_count: 1 }]

    for (const odd of [{}, { files: 3 }, { files: '3', seen: 's1' }, { files: 3, seen: '' }, ...odder.map(one => ({ files: 3, own: [], seen: 's1', ...one }))]) {
      call.mockResolvedValueOnce(odd)
      await expect(historyApi.lookBack(4, 'a1')).rejects.toBeInstanceOf(NoAnswer)
    }
  })
})

describe("a folder's online copy", () => {
  it('asks the online doors for one Workspace, and only by POST', async () => {
    call.mockResolvedValueOnce({ online: true })
    expect(await historyApi.onlineStatus(4)).toEqual({ online: true })
    expect(call).toHaveBeenLastCalledWith('/folders/history/online/status', { method: 'POST', body: { workspace_id: 4 } })

    call.mockResolvedValueOnce({ brought_in: 2, saved: false, clash: [] })
    expect(await historyApi.getLatest(4)).toEqual({ brought_in: 2, saved: false, clash: [] })
    expect(call).toHaveBeenLastCalledWith('/folders/history/online/get-latest', { method: 'POST', body: { workspace_id: 4 }, timeoutMs: 180_000 })

    call.mockResolvedValueOnce({ shared: 3 })
    expect(await historyApi.share(4)).toEqual({ shared: 3 })
    expect(call).toHaveBeenLastCalledWith('/folders/history/online/share', { method: 'POST', body: { workspace_id: 4 }, timeoutMs: 180_000 })
  })
})

describe('when a door fails', () => {
  const bridge = (inner: string) => new Error(`Error invoking remote method 'hermes:api': Error: ${inner}`)
  const TOO_LONG = 'The online copy took too long to answer. Nothing more was done; try again.'

  it('gives the question of a Share with the id its yes goes back with', async () => {
    const row = {
      what: 'file', kind: 'key', sentence: 'Looks like a key.', path: 'a.md', folder: '', inside: '', line: 2, places: 1,
      save: { line: 'June', at: '2027-01-01T10:00:00Z' }, later: 0, gone: false, still: false, files: 0
    }

    const ask = { id: 'q1', saves: 2, found: [row], unseen: [], rest: true }

    call.mockResolvedValueOnce({ shared: 0, ask })
    expect(await historyApi.share(4, 'q0')).toEqual({ shared: 0, ask })
    expect(call).toHaveBeenLastCalledWith('/folders/history/online/share', { method: 'POST', body: { workspace_id: 4, yes: 'q0' }, timeoutMs: 180_000 })
  })

  it('never takes a question it cannot read for a Share that went, nor leaves a row of it out', async () => {
    const good = { id: 'q1', saves: 2, found: [], unseen: [], rest: true }

    for (const ask of [null, 'x', {}, { ...good, id: '' }, { ...good, found: undefined }, { ...good, found: [{}] }, { ...good, unseen: [null] }, { ...good, rest: 'yes' }]) {
      call.mockResolvedValueOnce({ shared: 0, ask })
      await expect(historyApi.share(4)).rejects.toBeInstanceOf(NoAnswer)
    }
  })

  it("gives the add-on's own sentence, and only that, when it refused", async () => {
    call.mockRejectedValueOnce(bridge(`422: {"detail":"${TOO_LONG}"}`))

    const failed = await historyApi.share(4).catch((error: unknown) => error)

    expect(failed).toBeInstanceOf(Error)
    expect(failed).not.toBeInstanceOf(NoAnswer)
    expect((failed as Error).message).toBe(TOO_LONG)
  })

  it('says no answer came, without the raw text, when the bridge gave up or broke', async () => {
    for (const raw of [bridge('Timed out connecting to Joyfillia backend after 30000ms'), bridge('503: {"detail":"x"}'), new Error('fetch failed'), 'gone']) {
      call.mockRejectedValueOnce(raw)

      const failed = await historyApi.getLatest(4).catch((error: unknown) => error)

      expect(failed).toBeInstanceOf(NoAnswer)
      expect((failed as Error).message).not.toMatch(/hermes|backend|30000|503|fetch/i)
    }
  })
})
