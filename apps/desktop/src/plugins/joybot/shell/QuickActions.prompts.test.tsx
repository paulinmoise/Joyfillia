import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({ prompts: [] as unknown[] }))

vi.mock('../prompts/usePromptActions', () => ({ usePromptActions: () => h.prompts }))

import { type QuickAction, QuickActions } from './QuickActions'

const action = (id: string, kind: QuickAction['kind'], label: string, hint?: string): QuickAction => ({ id, kind, icon: null, label, hint, run: vi.fn() })

const make = () => [action('new-session', 'do', 'New Session', 'in MenyaAI'), action('home', 'goto', 'Home')]
const field = () => screen.getByRole('textbox', { name: 'What do you want to do?' })
const rows = () => screen.getAllByRole('option').map(row => row.textContent)

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  h.prompts = []
})

describe('the Prompts group in quick actions', () => {
  it('sits between Do and Go to, and the arrow keys walk the groups in that order', () => {
    const order = action('prompt-1', 'prompt', 'Weekly order', 'Write the weekly order.')
    h.prompts = [order]
    render(<QuickActions actions={make()} onClose={vi.fn()} />)

    expect(screen.getAllByText(/^(Do|Prompts|Go to)$/).map(heading => heading.textContent)).toEqual(['Do', 'Prompts', 'Go to'])
    expect(rows()).toEqual(['New Sessionin MenyaAI', 'Weekly orderWrite the weekly order.', 'Home'])

    fireEvent.keyDown(field(), { key: 'ArrowDown' })
    fireEvent.keyDown(field(), { key: 'Enter' })
    expect(order.run).toHaveBeenCalledTimes(1)
  })

  it('finds a prompt by its name or its words', () => {
    h.prompts = [action('prompt-1', 'prompt', 'Weekly order', 'Write the weekly order.'), action('prompt-2', 'prompt', 'Price list', 'Update prices.')]
    render(<QuickActions actions={make()} onClose={vi.fn()} />)

    fireEvent.change(field(), { target: { value: 'prices' } })
    expect(rows()).toEqual(['Price listUpdate prices.'])
  })

  it('is not drawn when the Workspace has no prompts', () => {
    render(<QuickActions actions={make()} onClose={vi.fn()} />)

    expect(screen.queryByText('Prompts')).toBeNull()
  })
})
