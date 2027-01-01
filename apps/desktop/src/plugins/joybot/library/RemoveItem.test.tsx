import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const api = vi.hoisted(() => ({ remove: vi.fn() }))

vi.mock('./api', async original => ({ ...(await original<Record<string, unknown>>()), libraryApi: api }))

import { AsksAgain, type ItemState, type LibraryItem } from './api'
import { RemoveItem } from './RemoveItem'

const item = (id: string, kind: LibraryItem['kind'], name: string, over: Partial<LibraryItem> = {}): LibraryItem => ({
  id,
  kind,
  name,
  line: '',
  adds: [],
  skills: [],
  prompts: [],
  steps: [],
  instruction: null,
  ...over
})

const PLAIN = item('plain', 'skill', 'Write in plain words', { adds: ['SKILL.md'] })
const SHOP = item('shop', 'starter-kit', 'A shop page', { adds: ['site/index.html'], skills: ['plain'], prompts: [{ name: 'Fill it', words: 'Fill it in.' }] })
const WARM = item('warm', 'design-pack', 'Warm and bright', { adds: ['.agents/skills/follow-the-design-pack/SKILL.md', 'design-pack/Design.md'] })
const SHORTER = item('shorter', 'prompt', 'Make it shorter', { prompts: [{ name: 'Make it shorter', words: 'Half.' }] })
const SHELF = [PLAIN, SHOP, WARM, SHORTER]

const state = (over: Partial<ItemState> = {}): ItemState => ({ usedBy: ['frank'], why: null, names: [], more: 0, skill: null, seen: null, ...over })
const WORKS = state({ skill: '.agents/skills/plain' })
const CHANGED = state({ usedBy: [], why: 'changed', skill: '.agents/skills/plain', seen: 'f'.repeat(64) })

const refresh = vi.fn()
const onRemoved = vi.fn()

const drawn = (chosen: LibraryItem, told: ItemState | undefined) => (
  <RemoveItem item={chosen} onRemoved={onRemoved} refresh={refresh} shelf={SHELF} state={told} workspace={{ id: 1, name: 'Bakery' }} />
)

const ask = (chosen: LibraryItem, told: ItemState | undefined) => {
  const shown = render(drawn(chosen, told))
  fireEvent.click(screen.getByRole('button', { name: 'Remove from Bakery' }))

  return shown
}

const question = () => screen.getByRole('group').textContent ?? ''

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('taking an item off a Workspace', () => {
  it('asks first, with what goes, and removes nothing until yes', () => {
    ask(PLAIN, WORKS)

    expect(question()).toContain('Remove Write in plain words from Bakery?')
    expect(question()).toContain('Its folder goes: .agents/skills/plain.')
    expect(question()).not.toContain('changed')
    expect(refresh).toHaveBeenCalled()
    expect(api.remove).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Keep it' }))
    expect(screen.queryByRole('group')).toBeNull()
    expect(api.remove).not.toHaveBeenCalled()
  })

  it('removes on yes, and says so', async () => {
    api.remove.mockResolvedValue({ changed: [], failed: [] })
    ask(PLAIN, WORKS)
    fireEvent.click(screen.getByRole('button', { name: 'Yes, remove it' }))

    await waitFor(() => expect(onRemoved).toHaveBeenCalledWith(['Write in plain words is removed from Bakery.']))
    expect(api.remove).toHaveBeenCalledWith(1, 'plain', null)
  })

  it('says the changes go too when it was changed, and sends back what the question was drawn from', async () => {
    api.remove.mockResolvedValue({ changed: [], failed: [] })
    ask(PLAIN, CHANGED)

    expect(question()).toContain('It was changed after it was added. The changes go too, and cannot be brought back.')
    fireEvent.click(screen.getByRole('button', { name: 'Yes, remove it' }))
    await waitFor(() => expect(api.remove).toHaveBeenCalledWith(1, 'plain', 'f'.repeat(64)))
  })

  it('asks again, with the change in the question, when it was changed after the question was drawn', async () => {
    api.remove.mockRejectedValue(new AsksAgain('This skill was changed after it was added. Nothing was removed.'))
    const shown = ask(PLAIN, WORKS)
    refresh.mockClear()
    fireEvent.click(screen.getByRole('button', { name: 'Yes, remove it' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe('This skill was changed after it was added. Nothing was removed.'))
    expect(refresh).toHaveBeenCalled()
    expect(onRemoved).not.toHaveBeenCalled()

    shown.rerender(drawn(PLAIN, CHANGED))
    expect(question()).toContain('The changes go too, and cannot be brought back.')
  })

  it('keeps the change it asked about when the shelf is read again under the question, until it asks again', async () => {
    api.remove.mockRejectedValue(new AsksAgain('This skill was changed after it was added. Nothing was removed.'))
    const later = { ...CHANGED, seen: 'e'.repeat(64) }
    const shown = ask(PLAIN, CHANGED)
    shown.rerender(drawn(PLAIN, later))

    fireEvent.click(screen.getByRole('button', { name: 'Yes, remove it' }))
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(api.remove).toHaveBeenLastCalledWith(1, 'plain', CHANGED.seen)

    fireEvent.click(screen.getByRole('button', { name: 'Yes, remove it' }))
    await waitFor(() => expect(api.remove).toHaveBeenLastCalledWith(1, 'plain', later.seen))
  })

  it('sends what it opened with when the skill is changed under the open question, and then asks about the change', async () => {
    api.remove.mockRejectedValue(new AsksAgain('This skill was changed after it was added. Nothing was removed.'))
    const shown = ask(PLAIN, WORKS)
    shown.rerender(drawn(PLAIN, CHANGED))
    expect(question()).not.toContain('The changes go too')

    fireEvent.click(screen.getByRole('button', { name: 'Yes, remove it' }))
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(api.remove).toHaveBeenLastCalledWith(1, 'plain', null)
    expect(question()).toContain('The changes go too, and cannot be brought back.')
  })

  it("shows a refusal in the add-on's own sentence and keeps the question", async () => {
    api.remove.mockRejectedValue(new Error('422: {"detail":"Nothing was removed. .agents/skills holds a link."}'))
    ask(PLAIN, WORKS)
    fireEvent.click(screen.getByRole('button', { name: 'Yes, remove it' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe('Nothing was removed. .agents/skills holds a link.'))
    expect(onRemoved).not.toHaveBeenCalled()
  })

  it('says where what could not be deleted is', async () => {
    api.remove.mockResolvedValue({ changed: [], failed: [], left: '.agents/.plain.removed-1' })
    ask(PLAIN, WORKS)
    fireEvent.click(screen.getByRole('button', { name: 'Yes, remove it' }))

    await waitFor(() =>
      expect(onRemoved).toHaveBeenCalledWith([
        'Write in plain words is removed from Bakery.',
        'A part of its folder could not be deleted. It is in .agents/.plain.removed-1, where no Agent uses it.'
      ])
    )
  })

  it('says a kit leaves everything it brought', () => {
    ask(SHOP, state())
    expect(question()).toContain(
      'Nothing leaves the folder: its files stay, and so does the skill Write in plain words. Its saved prompts stay too, except any you have deleted. Only the mark “Added” goes.'
    )
  })

  it('does not say of a kit that a skill stays which is not there', () => {
    ask(SHOP, state({ usedBy: [], why: 'not-added', names: ['Write in plain words'] }))
    expect(question()).toContain('Nothing leaves the folder: its files stay. Its saved prompts stay too, except any you have deleted.')
  })

  it("says a design pack's skill goes and its files stay, a prompt stays, and a folder already gone is gone", () => {
    ask(WARM, state({ skill: '.agents/skills/follow-the-design-pack' }))
    expect(question()).toContain('The skill that tells Agents to follow it goes: .agents/skills/follow-the-design-pack.')
    expect(question()).toContain('The files in design-pack stay. A design pack you add later replaces those nobody changed.')
    cleanup()

    ask(SHORTER, state())
    expect(question()).toContain('The saved prompt stays in Bakery’s prompts. Only the mark “Added” goes.')
    cleanup()

    ask(PLAIN, state({ usedBy: [], why: 'gone', skill: '.agents/skills/plain' }))
    expect(question()).toContain('Its folder is not there any more. Only the mark “Added” goes.')
  })
})
