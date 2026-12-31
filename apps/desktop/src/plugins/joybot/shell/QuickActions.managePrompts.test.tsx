import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({ prompts: [] as unknown[], list: vi.fn() }))

vi.mock('../prompts/usePromptActions', () => ({ usePromptActions: () => h.prompts }))
vi.mock('../prompts/usePrompts', () => ({ useWorkspaceOfPlace: () => ({ id: 3, name: 'MenyaAI' }) }))
vi.mock('../prompts/api', () => ({ promptsApi: { list: h.list } }))

import { type QuickAction, QuickActions } from './QuickActions'

const order: QuickAction = { id: 'prompt-1', kind: 'prompt', icon: null, label: 'Weekly order', run: vi.fn() }
const field = () => screen.getByRole('textbox', { name: 'What do you want to do?' })
const rows = () => screen.getAllByRole('option').map(row => row.textContent)

const show = (onClose = vi.fn()) => {
  h.list.mockResolvedValue([])
  render(<QuickActions actions={[]} onClose={onClose} />)

  return onClose
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  h.prompts = []
})

describe('the way to rename and delete prompts from quick actions', () => {
  it('is the last row under Prompts, found by what it does', () => {
    h.prompts = [order]
    show()

    expect(rows()).toEqual(['Weekly order', 'Rename or delete prompts'])
    fireEvent.change(field(), { target: { value: 'delete' } })
    expect(rows()).toEqual(['Rename or delete prompts'])
  })

  it('is not offered when the Workspace has no saved prompt', () => {
    show()

    expect(screen.queryByText('Rename or delete prompts')).toBeNull()
  })

  it('opens the card in place of the box, from the keyboard, and Escape comes back to the box', async () => {
    h.prompts = [order]
    const onClose = show()
    fireEvent.keyDown(field(), { key: 'ArrowDown' })
    fireEvent.keyDown(field(), { key: 'Enter' })

    expect(screen.getByRole('dialog', { name: 'Saved prompts in MenyaAI' })).toBeTruthy()
    expect(screen.queryByRole('textbox', { name: 'What do you want to do?' })).toBeNull()
    await waitFor(() => expect(h.list).toHaveBeenCalledWith(3))

    fireEvent.keyDown(screen.getByRole('button', { name: 'Close' }), { key: 'Escape' })
    expect(document.activeElement).toBe(field())
    expect(onClose).not.toHaveBeenCalled()
    expect(order.run).not.toHaveBeenCalled()
  })
})
