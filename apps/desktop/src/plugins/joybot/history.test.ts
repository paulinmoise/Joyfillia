import { afterEach, describe, expect, it, vi } from 'vitest'

import type * as BrainApi from './brain/api'

const call = vi.hoisted(() => vi.fn())

vi.mock('./brain/api', async original => ({ ...(await original<typeof BrainApi>()), call }))

import { historyApi, MOST_SAVES, onlyHere, plainPath } from './history'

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
    expect(call).toHaveBeenLastCalledWith('/folders/history/undo-all', { method: 'POST', body: { workspace_id: 4 } })

    call.mockResolvedValueOnce({ brought_back: 'k1' })
    await historyApi.bringBack(4, 'k1')
    expect(call).toHaveBeenLastCalledWith('/folders/history/bring-back', { method: 'POST', body: { workspace_id: 4, kept: 'k1' } })

    call.mockResolvedValueOnce({ made: true })
    await historyApi.start(4)
    expect(call).toHaveBeenLastCalledWith('/folders/history/start', { method: 'POST', body: { workspace_id: 4 } })
  })
})

describe("a folder's online copy", () => {
  it('asks the online doors for one Workspace, and only by POST', async () => {
    call.mockResolvedValueOnce({ online: true })
    expect(await historyApi.onlineStatus(4)).toEqual({ online: true })
    expect(call).toHaveBeenLastCalledWith('/folders/history/online/status', { method: 'POST', body: { workspace_id: 4 } })

    call.mockResolvedValueOnce({ brought_in: 2, saved: false, clash: [] })
    expect(await historyApi.getLatest(4)).toEqual({ brought_in: 2, saved: false, clash: [] })
    expect(call).toHaveBeenLastCalledWith('/folders/history/online/get-latest', { method: 'POST', body: { workspace_id: 4 } })

    call.mockResolvedValueOnce({ shared: 3 })
    expect(await historyApi.share(4)).toEqual({ shared: 3 })
    expect(call).toHaveBeenLastCalledWith('/folders/history/online/share', { method: 'POST', body: { workspace_id: 4 } })
  })
})
