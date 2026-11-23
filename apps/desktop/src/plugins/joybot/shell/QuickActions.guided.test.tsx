import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { LibraryItem } from '../library/api'

const h = vi.hoisted(() => ({
  shelf: vi.fn(),
  startGuided: vi.fn(async () => null),
  setPlace: vi.fn(),
  workspace: undefined as undefined | { id: number; folder: null | string; memberIds: string[] }
}))

vi.mock('../prompts/usePromptActions', () => ({ usePromptActions: () => [] }))
vi.mock('../prompts/usePrompts', () => ({ useWorkspaceOfPlace: () => h.workspace }))
vi.mock('./place', () => ({ usePlace: () => 7, setPlace: h.setPlace }))
vi.mock('../chat/GuidedSession', () => ({ startGuided: h.startGuided }))
vi.mock('../library/api', async original => ({
  ...(await original<Record<string, unknown>>()),
  libraryApi: { shelf: h.shelf }
}))

import { QuickActions } from './QuickActions'

const item = (id: string, kind: LibraryItem['kind'], name: string, instruction: null | string = null): LibraryItem => ({
  id,
  kind,
  name,
  line: 'Does one thing.',
  adds: [],
  skills: [],
  prompts: [],
  steps: kind === 'guided' ? ['One.', 'Two.', 'Three.'] : [],
  instruction
})

const SHELF = {
  items: [
    item('plan-a-launch-week', 'guided', 'Plan a launch week', 'Ask one question at a time.'),
    item('broken', 'guided', 'Broken', ''),
    item('plain', 'skill', 'Write in plain words')
  ],
  added: []
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  h.workspace = undefined
})

describe('guided Sessions in quick actions', () => {
  it("offers the shelf's guided Sessions under Do, and starts one in the Workspace the list shows", async () => {
    h.workspace = { id: 7, folder: 'D:\\cakes', memberIds: ['keza', 'teta'] }
    h.shelf.mockResolvedValue(SHELF)
    const onClose = vi.fn()
    render(<QuickActions actions={[]} onClose={onClose} />)

    const row = await screen.findByRole('option', { name: /Plan a launch week/ })
    expect(screen.queryByRole('option', { name: /Broken/ })).toBeNull()
    expect(screen.queryByRole('option', { name: /Write in plain words/ })).toBeNull()
    expect(screen.getByText('Do')).toBeTruthy()

    fireEvent.click(row)

    expect(onClose).toHaveBeenCalled()
    expect(h.setPlace).toHaveBeenCalledWith(7)
    expect(h.startGuided).toHaveBeenCalledWith(SHELF.items[0], 'keza', 'D:\\cakes')
  })

  it('offers none for a Workspace with no folder, and does not ask the shelf', async () => {
    h.workspace = { id: 7, folder: null, memberIds: ['keza'] }
    h.shelf.mockResolvedValue(SHELF)
    render(<QuickActions actions={[]} onClose={vi.fn()} />)

    await waitFor(() => expect(screen.getByText('Nothing by that name.')).toBeTruthy())
    expect(h.shelf).not.toHaveBeenCalled()
  })

  it('offers none, and says nothing, when the shelf cannot be read', async () => {
    h.workspace = { id: 7, folder: 'D:\\cakes', memberIds: ['keza'] }
    h.shelf.mockRejectedValue(new Error('down'))
    render(<QuickActions actions={[]} onClose={vi.fn()} />)

    await waitFor(() => expect(h.shelf).toHaveBeenCalled())
    expect(screen.queryAllByRole('option')).toHaveLength(0)
  })
})
