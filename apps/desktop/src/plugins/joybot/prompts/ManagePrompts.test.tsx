import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({ prompts: [] as unknown[], list: vi.fn() }))

vi.mock('./usePrompts', () => ({ useWorkspaceOfFolder: () => ({ id: 3, name: 'MenyaAI' }), useWorkspacePrompts: () => h.prompts }))
vi.mock('./api', () => ({ promptsApi: { list: h.list } }))

import { ManagePromptsLine } from './ManagePrompts'

const LINE = 'Rename or delete prompts'
const line = () => screen.getByRole('button', { name: LINE })

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  h.prompts = []
})

describe('the quiet line under the ways to start', () => {
  it('opens the card of that Workspace, and closing it gives the keyboard back', async () => {
    h.prompts = [{ id: 1 }]
    h.list.mockResolvedValue([])
    render(<ManagePromptsLine folder="D:\\cakes" />)
    fireEvent.click(line())

    expect(screen.getByRole('dialog', { name: 'Saved prompts in MenyaAI' })).toBeTruthy()
    await waitFor(() => expect(h.list).toHaveBeenCalledWith(3))

    fireEvent.click(screen.getByRole('button', { name: 'Close' }))
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(document.activeElement).toBe(line())
  })

  it('goes with the last prompt, and the open card stays until it is closed', async () => {
    h.prompts = [{ id: 1 }]
    h.list.mockResolvedValue([])
    const { rerender } = render(<ManagePromptsLine folder="D:\\cakes" />)
    fireEvent.click(line())
    h.prompts = []
    rerender(<ManagePromptsLine folder="D:\\cakes" />)

    expect(screen.queryByRole('button', { name: LINE })).toBeNull()
    expect(screen.getByRole('dialog')).toBeTruthy()
  })
})
