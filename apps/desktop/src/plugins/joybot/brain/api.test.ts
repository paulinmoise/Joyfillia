import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindBrainApi, brainApi, call, refusal, type Rest } from './api'

const WIRE_MEMORY = {
  id: 7,
  text: 'The oven supplier is Kigali Steel',
  layer: 'workspace',
  workspace_id: 2,
  recorded_by: 'frank',
  stated_by_owner: false,
  source_kind: 'conversation',
  source_ref: 'c-1',
  recorded_at: '2026-11-16T09:00:00Z',
  edited_at: null,
  owner_reported: true
}

const MEMORY = {
  id: 7,
  text: 'The oven supplier is Kigali Steel',
  layer: 'workspace',
  workspaceId: 2,
  recordedBy: 'frank',
  statedByOwner: false,
  sourceKind: 'conversation',
  recordedAt: '2026-11-16T09:00:00Z',
  editedAt: null,
  ownerReported: true
}

const WIRE_WORKSPACE = { id: 2, name: 'Bakery', member_ids: ['frank', 'shema'], reader_ids: ['teta'], memory_count: 3 }
// A Workspace made before folders: the engine sends neither, and the screens read both as null.
const WORKSPACE = { id: 2, name: 'Bakery', memberIds: ['frank', 'shema'], readerIds: ['teta'], memoryCount: 3, folder: null, tint: null, sessionOrder: [] }

let rest: ReturnType<typeof vi.fn>

beforeEach(() => {
  rest = vi.fn()
  bindBrainApi(rest as unknown as Rest)
})

describe('brainApi', () => {
  it('asks for Memories with the filter as a query string and returns screen shapes', async () => {
    rest.mockResolvedValue({ memories: [WIRE_MEMORY] })

    const found = await brainApi.memories({ query: 'oven & steel', layer: 'workspace', workspaceId: 2 })

    expect(rest).toHaveBeenCalledWith('/memories?query=oven+%26+steel&layer=workspace&workspace_id=2&profile=default', undefined)
    expect(found).toEqual([MEMORY])
  })

  it('asks for the newest Memories when no filter is given', async () => {
    rest.mockResolvedValue({ memories: [] })

    expect(await brainApi.memories({})).toEqual([])
    expect(rest).toHaveBeenCalledWith('/memories?profile=default', undefined)
  })

  it('reads the summary into screen shapes', async () => {
    rest.mockResolvedValue({
      reachable: true,
      version: 6,
      company: 4,
      workspace: 9,
      new_today: 2,
      workspaces: [WIRE_WORKSPACE],
      connected: { frank: '2026-11-16T09:00:00Z' },
      problem: { at: '2026-11-16T05:02:00Z', agent: 'frank', operation: 'record' }
    })

    const summary = await brainApi.summary('2026-11-15T15:00:00Z')

    expect(rest).toHaveBeenCalledWith('/summary?today_from=2026-11-15T15%3A00%3A00Z&profile=default', undefined)
    expect(summary).toEqual({
      reachable: true,
      version: 6,
      company: 4,
      workspace: 9,
      newToday: 2,
      workspaces: [WORKSPACE],
      connected: { frank: '2026-11-16T09:00:00Z' },
      problem: { at: '2026-11-16T05:02:00Z', agent: 'frank', operation: 'record' }
    })
  })

  // Brief 275, step 4, part B, slice 2: the home folder, so a conversation started there can be told (JF-32).
  it('reads the home folder from the summary; none from an older add-on or one that is not text', async () => {
    const wire = { reachable: true, version: 161, company: 0, workspace: 0, new_today: 0, workspaces: [], connected: {}, problem: null }

    rest.mockResolvedValue({ ...wire, home: 'C:\\Users\\moses' })
    expect(await brainApi.summary('2026-11-15T15:00:00Z')).toMatchObject({ home: 'C:\\Users\\moses' })

    for (const home of [undefined, null, '', 7]) {
      rest.mockResolvedValue({ ...wire, home })
      expect(Object.hasOwn(await brainApi.summary('2026-11-15T15:00:00Z'), 'home')).toBe(false)
    }
  })

  it('reports an unreachable Brain as { reachable: false }', async () => {
    rest.mockResolvedValue({ reachable: false })

    expect(await brainApi.summary('2026-11-15T15:00:00Z')).toEqual({ reachable: false })
  })

  // Brief 275, slice 3, step 3: an Agent's own chat works in the folder the add-on lists for it (agent_folders.py).
  it('reads an Agent\'s own folder from the summary; none for an Agent listed without one, unknown, or an older add-on', async () => {
    rest.mockResolvedValue({
      reachable: true,
      agents: [{ id: 'default', folder: 'C:\\Users\\a\\Joyfillia\\Agents\\default' }, { id: 'frank', folder: null }, { id: 'con', folder: 7 }]
    })

    expect(await brainApi.agentFolder('default')).toBe('C:\\Users\\a\\Joyfillia\\Agents\\default')
    // The chat's own read names its Agent, so a folder that could not be made is tried again for it (never the poll).
    expect(rest.mock.calls[0][0]).toMatch(/^\/summary\?today_from=[^&]+&make_folder=default&profile=default$/)
    expect(await brainApi.agentFolder('frank')).toBeNull()
    expect(await brainApi.agentFolder('con')).toBeNull()
    expect(await brainApi.agentFolder('stella')).toBeNull()

    rest.mockResolvedValue({ reachable: true, workspaces: [] })
    expect(await brainApi.agentFolder('default')).toBeNull()
  })

  it('fails to read an Agent\'s folder when the add-on cannot be read, never reading it as no folder', async () => {
    rest.mockResolvedValue({ reachable: false })
    await expect(brainApi.agentFolder('default')).rejects.toThrow()

    rest.mockRejectedValue(new Error('offline'))
    await expect(brainApi.agentFolder('default')).rejects.toThrow('offline')
  })

  it('adds a Memory in the layer the Owner picked', async () => {
    rest.mockResolvedValue({ memory: WIRE_MEMORY })

    expect(await brainApi.add({ text: 'x y', layer: 'workspace', workspaceId: 2 })).toEqual(MEMORY)
    expect(rest).toHaveBeenCalledWith('/memories?profile=default', { method: 'POST', body: { text: 'x y', layer: 'workspace', workspace_id: 2 } })
  })

  it('sends a correction as PATCH with the text', async () => {
    rest.mockResolvedValue({ memory: WIRE_MEMORY })

    await brainApi.correct(7, 'The oven supplier is Rwanda Steel')

    expect(rest).toHaveBeenCalledWith('/memories/7?profile=default', { method: 'PATCH', body: { text: 'The oven supplier is Rwanda Steel' } })
  })

  it('moves a Memory to a page by naming it, and returns the page the add-on put it on', async () => {
    rest.mockResolvedValue({ memory: { ...WIRE_MEMORY, page: 'Prices' } })

    const answer = await brainApi.movePage(7, 'price list')

    expect(rest).toHaveBeenCalledWith('/memories/7?profile=default', { method: 'PATCH', body: { page: 'price list' } })
    expect(answer).toEqual({ memory: MEMORY, page: 'Prices' })
  })

  it("reads a Memory's page as Notes when the add-on names none", async () => {
    rest.mockResolvedValue({ memory: WIRE_MEMORY })

    expect((await brainApi.movePage(7, '')).page).toBe('')
  })

  it('moves a Memory by naming its new layer', async () => {
    rest.mockResolvedValue({ memory: WIRE_MEMORY })

    await brainApi.move(7, { layer: 'company', workspaceId: null })

    expect(rest).toHaveBeenCalledWith('/memories/7?profile=default', { method: 'PATCH', body: { layer: 'company', workspace_id: null } })
  })

  it('deletes a Memory', async () => {
    rest.mockResolvedValue({ deleted: true })

    await brainApi.remove(7)

    expect(rest).toHaveBeenCalledWith('/memories/7?profile=default', { method: 'DELETE' })
  })

  it('creates and changes a Workspace', async () => {
    rest.mockResolvedValue({ workspace: WIRE_WORKSPACE })

    expect(await brainApi.createWorkspace('Bakery')).toEqual(WORKSPACE)
    expect(rest).toHaveBeenLastCalledWith('/workspaces?profile=default', { method: 'POST', body: { name: 'Bakery' } })

    await brainApi.saveWorkspace(2, { name: 'Kigali Bakery', memberIds: ['frank'], readerIds: [] })
    expect(rest).toHaveBeenLastCalledWith('/workspaces/2?profile=default', {
      method: 'PATCH',
      body: { name: 'Kigali Bakery', member_ids: ['frank'], reader_ids: [] }
    })

    await brainApi.saveWorkspace(2, { memberIds: ['frank'] })
    expect(rest).toHaveBeenLastCalledWith('/workspaces/2?profile=default', { method: 'PATCH', body: { member_ids: ['frank'] } })
  })

  it('makes a Workspace from a folder, with the colour of its tile, and reads both back', async () => {
    rest.mockResolvedValue({ workspace: { ...WIRE_WORKSPACE, folder: 'D:\\cakes', tint: 'teta' } })

    expect(await brainApi.createWorkspace('Cakes', { folder: 'D:\\cakes', tint: 'teta' })).toEqual({
      ...WORKSPACE,
      folder: 'D:\\cakes',
      tint: 'teta'
    })
    expect(rest).toHaveBeenLastCalledWith('/workspaces?profile=default', {
      method: 'POST',
      body: { name: 'Cakes', folder: 'D:\\cakes', tint: 'teta' }
    })

    await brainApi.createWorkspace('Cakes', { folder: 'D:\\cakes' })
    expect(rest).toHaveBeenLastCalledWith('/workspaces?profile=default', { method: 'POST', body: { name: 'Cakes', folder: 'D:\\cakes' } })
  })

  it('gives a Workspace its folder', async () => {
    rest.mockResolvedValue({ workspace: { ...WIRE_WORKSPACE, folder: 'D:\\shop' } })

    expect((await brainApi.setWorkspaceFolder(2, 'D:\\shop')).folder).toBe('D:\\shop')
    expect(rest).toHaveBeenLastCalledWith('/workspaces/2?profile=default', { method: 'PATCH', body: { folder: 'D:\\shop' } })
  })

  it('looks at a folder, and asks for an empty one by the name of the Workspace', async () => {
    rest.mockResolvedValue({ path: 'D:\\cakes', files: 14, more: false })

    expect(await brainApi.lookAtFolder('D:\\cakes')).toEqual({ path: 'D:\\cakes', files: 14, more: false })
    expect(rest).toHaveBeenLastCalledWith('/folders/look?profile=default', { method: 'POST', body: { path: 'D:\\cakes' } })

    await brainApi.newFolder('Cakes')
    expect(rest).toHaveBeenLastCalledWith('/folders/new?profile=default', { method: 'POST', body: { name: 'Cakes' } })
  })

  it('asks the engine to connect every Agent', async () => {
    const report = { attached: ['teta'], unchanged: ['default'], failed: [] }

    rest.mockResolvedValue(report)

    expect(await brainApi.attachAgents()).toEqual(report)
    expect(rest).toHaveBeenCalledWith('/agents/attach?profile=default', { method: 'POST' })
  })

  // Found on the first real run: with a named Agent's conversation open, Hermes sends the
  // call to that Agent, whose settings do not carry the add-on's web API ("Plugin not found").
  it('always asks the first Agent, whose folder holds the one Brain, whichever conversation is open', async () => {
    rest.mockResolvedValue({ memories: [] })

    await brainApi.memories({ query: 'x y' })

    expect(new URLSearchParams(String(rest.mock.calls[0][0]).split('?')[1]).get('profile')).toBe('default')
  })

  it('fails loudly when used before it is bound', async () => {
    bindBrainApi(null)

    await expect(brainApi.memories({})).rejects.toThrow(/before/)
  })
})

describe('a call that may take long', () => {
  it('hands its own time limit to the bridge', async () => {
    rest.mockResolvedValue({ shared: 1 })

    await call('/folders/history/online/share', { method: 'POST', body: { workspace_id: 4 }, timeoutMs: 180_000 })

    expect(rest).toHaveBeenCalledWith('/folders/history/online/share?profile=default', { method: 'POST', body: { workspace_id: 4 }, timeoutMs: 180_000 })
  })
})

describe('refusal', () => {
  it("gives the server's sentence for a refusal", () => {
    expect(refusal(new Error('422: {"detail":"A Workspace needs a name."}'))).toBe('A Workspace needs a name.')
    expect(
      refusal(new Error(`Error invoking remote method 'hermes:api': Error: 422: {"detail":"A Memory cannot be empty."}`))
    ).toBe('A Memory cannot be empty.')
  })

  it('gives null for anything else', () => {
    expect(refusal(new Error('404: {"detail":"There is no Memory 9."}'))).toBeNull()
    expect(refusal(new Error('503: {"detail":"The Brain could not be reached."}'))).toBeNull()
    expect(refusal(new Error('422: not json'))).toBeNull()
    expect(refusal(new Error('422: {"detail":[{"msg":"field required"}]}'))).toBeNull()
    expect(refusal('422')).toBeNull()
    expect(refusal(null)).toBeNull()
  })
})

// ── Stage 4, phase 4: the notes, the changes waiting and the tidy-up ──

describe('brainApi, the notes and the tidy-up', () => {
  it('reads the pages of a Workspace', async () => {
    rest.mockResolvedValue({ folder: 'brain', pages: [{ name: 'Front page', file: 'Front page.md', count: 3, first: '' }] })

    expect(await brainApi.notes(2)).toEqual({ folder: 'brain', pages: [{ name: 'Front page', file: 'Front page.md', count: 3, first: '' }] })
    expect(rest).toHaveBeenCalledWith('/notes?workspace_id=2&profile=default', undefined)
  })

  it('reads one page, with its Memories in screen shapes', async () => {
    rest.mockResolvedValue({ name: 'How we work', file: 'How we work.md', count: 1, text: '# How we work\n', memories: [WIRE_MEMORY] })

    expect(await brainApi.notePage(2, 'How we work')).toEqual({ name: 'How we work', file: 'How we work.md', count: 1, text: '# How we work\n', memories: [MEMORY] })
    expect(rest).toHaveBeenCalledWith('/notes/page?workspace_id=2&page=How+we+work&profile=default', undefined)
  })

  const WIRE_CHANGE = {
    file: 'Prices.md',
    page: 'Prices',
    digest: 'abc',
    changed_at: '2026-11-23T09:15:00Z',
    readable: true,
    lines: [{ before: 'Cake 25,000 RWF', after: 'Cake 27,000 RWF', note: '' }]
  }

  const CHANGE = { file: 'Prices.md', page: 'Prices', digest: 'abc', changedAt: '2026-11-23T09:15:00Z', readable: true, lines: WIRE_CHANGE.lines }

  it('reads the changes waiting, and answers them by the version shown', async () => {
    rest.mockResolvedValue({ changes: [WIRE_CHANGE] })

    expect(await brainApi.noteChanges(2)).toEqual([CHANGE])
    expect(rest).toHaveBeenCalledWith('/notes/changes?workspace_id=2&profile=default', undefined)

    expect(await brainApi.keepNoteChange(2, 'Prices.md', 'abc', 1)).toEqual([CHANGE])
    expect(rest).toHaveBeenLastCalledWith('/notes/changes/keep?profile=default', {
      method: 'POST',
      body: { workspace_id: 2, file: 'Prices.md', digest: 'abc', seen: 1 }
    })

    rest.mockResolvedValue({ changes: [] })
    expect(await brainApi.putNoteBack(2, 'Prices.md')).toEqual([])
    expect(rest).toHaveBeenLastCalledWith('/notes/changes/put-back?profile=default', { method: 'POST', body: { workspace_id: 2, file: 'Prices.md' } })
  })

  it('reads a change that is not whole as one that cannot be kept', async () => {
    rest.mockResolvedValue({ changes: [{ ...WIRE_CHANGE, readable: 'yes', lines: undefined }] })

    expect(await brainApi.noteChanges(2)).toEqual([{ ...CHANGE, readable: false, lines: [] }])
  })

  const WIRE_TIDY = {
    night: { night: '2026-11-23', ran_at: '2026-11-23T01:00:00Z', merged: 3, proposed: 2, line: 'Merged 3', notes_failed: [] },
    proposals: [{ id: 4, kind: 'same', memories: [WIRE_MEMORY], made_at: '2026-11-23T01:00:00Z', shown: 'd4' }]
  }

  const TIDY = {
    night: { night: '2026-11-23', ranAt: '2026-11-23T01:00:00Z', merged: 3, proposed: 2, line: 'Merged 3' },
    proposals: [{ id: 4, kind: 'same', memories: [MEMORY], madeAt: '2026-11-23T01:00:00Z', shown: 'd4' }]
  }

  it('reads the last night and its proposals, and sends an answer', async () => {
    rest.mockResolvedValue(WIRE_TIDY)

    expect(await brainApi.tidy()).toEqual(TIDY)
    expect(rest).toHaveBeenCalledWith('/tidy?profile=default', undefined)

    expect(await brainApi.answerTidy(4, 'keep-both', 'd4')).toEqual(TIDY)
    expect(rest).toHaveBeenLastCalledWith('/tidy/proposals/4?profile=default', { method: 'POST', body: { answer: 'keep-both', shown: 'd4' } })
  })

  it('reads no night as null', async () => {
    rest.mockResolvedValue({ night: null, proposals: [] })

    expect(await brainApi.tidy()).toEqual({ night: null, proposals: [] })
  })
})
