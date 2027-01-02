import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { setPlace } from './place'
import { matching, type QuickAction, QuickActions } from './QuickActions'

const action = (id: string, kind: QuickAction['kind'], label: string, hint?: string): QuickAction => ({
  id,
  kind,
  icon: null,
  label,
  hint,
  run: vi.fn()
})

const make = () => [
  action('new-session', 'do', 'New Session', 'in MenyaAI'),
  action('new-workspace', 'do', 'New Workspace', 'a folder on this computer'),
  action('hire', 'do', 'Hire an Agent', 'for the JoyBot staff'),
  action('s-1', 'goto', 'Landing page', 'Session · Frank is working'),
  action('home', 'goto', 'Home')
]

const onClose = vi.fn()
const field = () => screen.getByRole('textbox', { name: 'What do you want to do?' })
const chosen = () => screen.getAllByRole('option').find(row => row.getAttribute('aria-selected') === 'true')?.textContent

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('matching', () => {
  it('keeps the actions whose name or hint holds every word typed, whatever the capitals', () => {
    const actions = make()

    expect(matching(actions, '').map(found => found.id)).toEqual(actions.map(found => found.id))
    expect(matching(actions, 'new').map(found => found.id)).toEqual(['new-session', 'new-workspace'])
    expect(matching(actions, 'FRANK landing').map(found => found.id)).toEqual(['s-1'])
    expect(matching(actions, 'nothing like it')).toEqual([])
  })
})

describe('quick actions', () => {
  it('shows what can be done and where to go, with the first row chosen', () => {
    render(<QuickActions actions={make()} onClose={onClose} />)

    expect(screen.getByText('Do')).toBeTruthy()
    expect(screen.getByText('Go to')).toBeTruthy()
    expect(screen.getAllByRole('option')).toHaveLength(5)
    expect(chosen()).toContain('New Session')
    expect(window.document.activeElement).toBe(field())
  })

  it('opens the chosen row with Enter and closes', () => {
    const actions = make()

    render(<QuickActions actions={actions} onClose={onClose} />)
    fireEvent.keyDown(field(), { key: 'Enter' })

    expect(actions[0].run).toHaveBeenCalledTimes(1)
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('moves with the arrow keys, across both lists, and stops at the ends', () => {
    const actions = make()

    render(<QuickActions actions={actions} onClose={onClose} />)
    fireEvent.keyDown(field(), { key: 'ArrowUp' })
    expect(chosen()).toContain('New Session')

    for (let step = 0; step < 3; step++) {
      fireEvent.keyDown(field(), { key: 'ArrowDown' })
    }

    expect(chosen()).toContain('Landing page')

    for (let step = 0; step < 9; step++) {
      fireEvent.keyDown(field(), { key: 'ArrowDown' })
    }

    expect(chosen()).toContain('Home')
    fireEvent.keyDown(field(), { key: 'Enter' })
    expect(actions[4].run).toHaveBeenCalled()
  })

  it('narrows the lists as the Owner types, and chooses the first that is left', () => {
    const actions = make()

    render(<QuickActions actions={actions} onClose={onClose} />)
    fireEvent.keyDown(field(), { key: 'ArrowDown' })
    fireEvent.change(field(), { target: { value: 'hire' } })

    expect(screen.getAllByRole('option')).toHaveLength(1)
    expect(screen.queryByText('Go to')).toBeNull()
    fireEvent.keyDown(field(), { key: 'Enter' })
    expect(actions[2].run).toHaveBeenCalled()
  })

  it('says so when nothing matches, and Enter then does nothing', () => {
    render(<QuickActions actions={make()} onClose={onClose} />)
    fireEvent.change(field(), { target: { value: 'zzz' } })

    expect(screen.getByText('Nothing by that name.')).toBeTruthy()
    fireEvent.keyDown(field(), { key: 'Enter' })
    expect(onClose).not.toHaveBeenCalled()
  })

  it('finds a row by what it is sought by, when its label is drawn another way', () => {
    const drawn = { ...action('f', 'goto', 'in[U+202E]voice'), sought: 'in\u202evoice' }

    expect(matching([drawn], 'in\u202evo').map(found => found.id)).toEqual(['f'])
    expect(matching([drawn], 'U+202E')).toEqual([])
  })

  it('says at Home where saved prompts are, and does not say it in a Workspace', () => {
    render(<QuickActions actions={make()} onClose={onClose} />)
    expect(screen.queryByText('Saved prompts are in their Workspace.')).toBeNull()
    fireEvent.change(field(), { target: { value: 'zzz' } })
    expect(screen.getByText('Saved prompts are in their Workspace.')).toBeTruthy()

    act(() => setPlace(3))
    expect(screen.getByText('Nothing by that name.')).toBeTruthy()
    expect(screen.queryByText('Saved prompts are in their Workspace.')).toBeNull()
    act(() => setPlace('home'))
  })

  it('opens a row that is clicked', () => {
    const actions = make()

    render(<QuickActions actions={actions} onClose={onClose} />)
    fireEvent.click(screen.getByRole('option', { name: /Hire an Agent/ }))

    expect(actions[2].run).toHaveBeenCalled()
    expect(onClose).toHaveBeenCalled()
  })

  it('closes with Escape and with a click beside the box, and does nothing else', () => {
    const actions = make()

    render(<QuickActions actions={actions} onClose={onClose} />)
    fireEvent.keyDown(field(), { key: 'Escape' })
    fireEvent.mouseDown(screen.getByRole('dialog').parentElement as HTMLElement)

    expect(onClose).toHaveBeenCalledTimes(2)
    expect(actions.every(one => (one.run as ReturnType<typeof vi.fn>).mock.calls.length === 0)).toBe(true)
  })
})

describe('files in quick actions', () => {
  const files = () => [action('f-1', 'goto', 'site/index.html', 'File · Kigali Cakes'), action('f-2', 'goto', 'notes/prices.md', 'File · Kigali Cakes')]

  it('are not listed until something is typed', () => {
    render(<QuickActions actions={make()} files={files()} onClose={onClose} />)

    expect(screen.getAllByRole('option')).toHaveLength(5)
  })

  it('are found by a part of their path, and open with Enter', () => {
    const found = files()

    render(<QuickActions actions={make()} files={found} onClose={onClose} />)
    fireEvent.change(field(), { target: { value: 'index' } })

    expect(screen.getAllByRole('option').map(row => row.textContent)).toEqual(['site/index.htmlFile · Kigali Cakes'])
    fireEvent.keyDown(field(), { key: 'Enter' })
    expect(found[0].run).toHaveBeenCalled()
  })

  it('are cut to the first few that match', () => {
    const many = Array.from({ length: 30 }, (_, index) => action(`f-${index}`, 'goto', `pages/page-${index}.html`, 'File · Kigali Cakes'))

    render(<QuickActions actions={[]} files={many} onClose={onClose} />)
    fireEvent.change(field(), { target: { value: 'page' } })

    expect(screen.getAllByRole('option')).toHaveLength(8)
  })
})
