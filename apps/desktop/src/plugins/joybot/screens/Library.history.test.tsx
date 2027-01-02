// Adding what brings a skill to a folder that keeps no history (brief 400): the question, its yes and its no, through the
// Library's own doors; only the engine's answers are stood in for.
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { LONG_WAIT_MS, type Workspace } from '../brain/api'

const rest = vi.hoisted(() => ({ call: vi.fn() }))
const shelf = vi.hoisted(() => ({ useLibrary: vi.fn(), refresh: vi.fn() }))
const where = vi.hoisted(() => ({ place: 1, workspaces: [] as Workspace[] }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: rest.call }))
vi.mock('../hermes', () => ({ startSession: vi.fn(), useAgents: () => ({ agents: [] }) }))
vi.mock('../chat/GuidedSession', () => ({ startGuided: vi.fn() }))
vi.mock('../library/useLibrary', () => shelf)
vi.mock('../shell/place', () => ({ usePlace: () => where.place }))
vi.mock('../shell/workspaces', () => ({ useAllWorkspaces: () => where.workspaces }))

import { Library } from './Library'

const item = (id: string, kind: string, name: string, adds: string[]) => ({
  id,
  kind,
  name,
  line: 'One line.',
  adds,
  skills: [],
  prompts: [],
  steps: [],
  instruction: null
})

const PLAIN = item('plain', 'skill', 'Write in plain words', ['SKILL.md'])
const CALM = item('calm', 'design-pack', 'Calm', ['.agents/skills/follow-the-design-pack/SKILL.md'])
const STALL = item('stall', 'starter-kit', 'A stall', ['prices.md'])

const workspace = (id: number, name: string): Workspace => ({
  id,
  name,
  memberIds: ['frank'],
  readerIds: [],
  memoryCount: 0,
  folder: `C:\\${name}`
})

const QUESTION = new Error(
  '409: {"detail":"This folder has no history yet. Add this from the Library.","seen":null,"asks":"history"}'
)

const SAYS =
  'Agents find a skill only in a folder that keeps its history. Adding Write in plain words keeps one from now on, and first saves the files in it, those with keys or passwords too. It does not save what the folder’s own rules leave out, a folder with a history of its own, or Joyfillia’s notes. The history stays on this computer unless you share it.'

const shelfWith = (history: null | string) =>
  shelf.useLibrary.mockReturnValue({
    shelf: { items: [PLAIN, CALM, STALL], added: [], states: {}, history },
    unreachable: false,
    refresh: shelf.refresh
  })

const question = () => screen.queryByRole('group', { name: 'This folder has no history yet.' })

const button = (name: string) => screen.getByRole<HTMLButtonElement>('button', { name })

const press = (name: string) => fireEvent.click(button(name))

const asked = async (name = 'Add Write in plain words') => {
  press(name)
  await waitFor(() => expect(question()).toBeTruthy())
}

beforeEach(() => {
  where.place = 1
  where.workspaces = [workspace(1, 'Bakery'), workspace(2, 'Garage')]
  shelfWith('no-history')
})

afterEach(() => {
  cleanup()
  rest.call.mockReset()
  vi.clearAllMocks()
})

describe('a skill for a folder that keeps no history', () => {
  it('says what is saved before anything is, and adds on the one yes', async () => {
    rest.call.mockRejectedValueOnce(QUESTION)
    render(<Library />)
    await asked()

    expect(within(question() as HTMLElement).getByText(SAYS)).toBeTruthy()
    expect(rest.call).toHaveBeenCalledTimes(1)
    expect(rest.call).toHaveBeenLastCalledWith('/library/add', {
      method: 'POST',
      body: { workspace_id: 1, item_id: 'plain' }
    })

    rest.call.mockResolvedValueOnce({ added: { item_id: 'plain', skills: ['plain'], history: true } })
    press('Keep a history and add it')

    await waitFor(() => expect(screen.getByText('Write in plain words is added to Bakery.')).toBeTruthy())
    expect(
      screen.getByText('Joyfillia keeps this folder’s history from now on. The files in it were saved first.')
    ).toBeTruthy()
    expect(question()).toBeNull()
    expect(rest.call).toHaveBeenLastCalledWith('/library/add', {
      method: 'POST',
      body: { workspace_id: 1, item_id: 'plain', first_save: true },
      timeoutMs: LONG_WAIT_MS
    })
  })

  it.each([
    ['the button', () => press('Don’t add it')],
    ['Escape', () => fireEvent.keyDown(document.activeElement as Element, { key: 'Escape' })]
  ])('adds nothing on %s, with the keyboard already in the question', async (_how, no) => {
    rest.call.mockRejectedValueOnce(QUESTION)
    render(<Library />)
    await asked()
    expect(question()?.contains(document.activeElement)).toBe(true)

    no()

    expect(question()).toBeNull()
    expect(rest.call).toHaveBeenCalledTimes(1)
  })

  it('stays on screen while it runs, and can be neither pressed twice nor sent away', async () => {
    rest.call.mockRejectedValueOnce(QUESTION)
    render(<Library />)
    await asked()

    let answer = (_wire: unknown) => {}
    rest.call.mockReturnValueOnce(new Promise(resolve => (answer = resolve)))
    press('Keep a history and add it')

    await waitFor(() => expect(button('Adding…').disabled).toBe(true))
    expect(button('Don’t add it').disabled).toBe(true)
    fireEvent.keyDown(question() as HTMLElement, { key: 'Escape' })
    expect(question()).toBeTruthy()

    answer({ added: { item_id: 'plain', history: true } })
    await waitFor(() => expect(question()).toBeNull())
  })

  it('keeps a yes about the first design pack when it asks about the history after it', async () => {
    rest.call.mockRejectedValueOnce(new Error('409: {"detail":"Adding \\"Calm\\" replaces it.","seen":"abc"}'))
    render(<Library />)
    press('Add Calm')
    await waitFor(() => expect(screen.getByText('Adding "Calm" replaces it.')).toBeTruthy())
    expect(question()).toBeNull()

    rest.call.mockRejectedValueOnce(QUESTION)
    await asked('Replace it')

    rest.call.mockResolvedValueOnce({ added: { item_id: 'calm', replaced: 'warm', history: true } })
    press('Keep a history and add it')
    await waitFor(() => expect(screen.getByText('Calm is added to Bakery.')).toBeTruthy())
    expect(rest.call.mock.lastCall?.[1].body).toEqual({
      workspace_id: 1,
      item_id: 'calm',
      replace: true,
      seen: 'abc',
      first_save: true
    })
  })

  it('does not say it did not work when no answer came, for the save may go on', async () => {
    rest.call.mockRejectedValueOnce(QUESTION)
    render(<Library />)
    await asked()
    rest.call.mockRejectedValueOnce(new Error('The request timed out after 180000 ms'))
    press('Keep a history and add it')

    await waitFor(() =>
      expect(
        screen.getByText(
          'No answer came. The files may still be being saved: look at the Library again in a moment before you press again.'
        )
      ).toBeTruthy()
    )
    expect(screen.queryByText("That didn't work. Try again.")).toBeNull()
  })

  it('tells what was refused after the first save in the add-on’s own words', async () => {
    const both = "That didn't work. Try again. The folder's history was started, with a first save, and stays."
    rest.call.mockRejectedValueOnce(QUESTION)
    render(<Library />)
    await asked()
    rest.call.mockRejectedValueOnce(new Error(`422: ${JSON.stringify({ detail: both })}`))
    press('Keep a history and add it')

    await waitFor(() => expect(screen.getByText(both)).toBeTruthy())
    expect(question()).toBeNull()
  })

  it('is not asked of another Workspace than the one it was about', async () => {
    rest.call.mockRejectedValueOnce(QUESTION)
    const { rerender } = render(<Library />)
    await asked()
    where.place = 2
    rerender(<Library />)

    expect(question()).toBeNull()
  })
})

describe('a folder inside a larger one that keeps the history', () => {
  const INSIDE = /so Joyfillia cannot keep one for this folder, and no Agent uses the skill here/

  it('says before the press that no Agent will use the skill, and not of an item that brings none', () => {
    shelfWith('inside-history')
    render(<Library />)
    fireEvent.click(screen.getByText('Write in plain words'))

    expect(screen.getByText(INSIDE)).toBeTruthy()
    expect(screen.queryByText(/use it from their next conversation/)).toBeNull()

    fireEvent.click(screen.getByText('A stall'))
    expect(screen.queryByText(INSIDE)).toBeNull()
  })

  it('says what it said before everywhere else', () => {
    render(<Library />)
    fireEvent.click(screen.getByText('Write in plain words'))

    expect(screen.queryByText(INSIDE)).toBeNull()
    expect(screen.getByText(/Agents of Bakery use it from their next conversation/)).toBeTruthy()
  })
})
