import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { Workspace } from '../brain/api'
import type { Card } from '../roadmap/api'

const hermes = vi.hoisted(() => ({ useAgents: vi.fn(), openSession: vi.fn(), startSession: vi.fn() }))
const roadmap = vi.hoisted(() => ({ useRoadmap: vi.fn(), refresh: vi.fn() }))
const api = vi.hoisted(() => ({ cards: vi.fn(), add: vi.fn(), change: vi.fn(), remove: vi.fn(), handed: vi.fn() }))
const actions = vi.hoisted(() => ({ handToSession: vi.fn(), tidy: vi.fn() }))
const where = vi.hoisted(() => ({ place: 1 as 'home' | number, workspaces: [] as Workspace[] }))

vi.mock('../hermes', () => hermes)
vi.mock('../roadmap/useRoadmap', () => roadmap)
vi.mock('../roadmap/api', async original => ({ ...(await original<Record<string, unknown>>()), roadmapApi: api }))
vi.mock('../roadmap/session', () => actions)
vi.mock('../shell/place', () => ({ usePlace: () => where.place }))
vi.mock('../shell/workspaces', () => ({ useAllWorkspaces: () => where.workspaces }))
vi.mock('../ui/mascots/Mascot', () => ({ Mascot: ({ name }: { name: string }) => <span data-mascot={name} /> }))

import { setBarSlot } from '../shell/barSlot'

import { Roadmap } from './Roadmap'

const agent = (id: string, name: string, mascot: JoyAgent['mascot'] = 'frank'): JoyAgent => ({
  id,
  name,
  role: '',
  mascot,
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null
})

const STAFF = [agent('default', 'Stella', 'stella'), agent('frank', 'Frank'), agent('shema', 'Shema', 'shema')]

const BAKERY: Workspace = { id: 1, name: 'Bakery', memberIds: ['frank', 'shema'], readerIds: [], memoryCount: 0, folder: 'C:\\Bakery' }

let next = 1

const card = (title: string, over: Partial<Card> = {}): Card => ({
  id: next++,
  workspaceId: 1,
  title,
  text: '',
  column: 'idea',
  priority: 'considering',
  area: '',
  agent: '',
  sessionId: '',
  createdBy: 'owner',
  createdAt: '2026-11-21T09:00:00Z',
  updatedAt: '2026-11-21T09:00:00Z',
  ...over
})

function showing(cards: Card[] | null, unreachable = false) {
  roadmap.useRoadmap.mockReturnValue({ cards, unreachable, refresh: roadmap.refresh })
}

const column = (name: string) => screen.getByRole('region', { name })

beforeEach(() => {
  next = 1
  where.place = 1
  where.workspaces = [BAKERY]
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  actions.tidy.mockResolvedValue(undefined)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the Roadmap', () => {
  it('shows an honest empty state and "New card" when the Workspace has no cards', () => {
    showing([])
    render(<Roadmap />)

    expect(screen.getByText(/No cards yet/)).toBeTruthy()
    expect(screen.getAllByRole('button', { name: 'New card' }).length).toBeGreaterThan(0)
    expect(roadmap.useRoadmap).toHaveBeenCalledWith(1)
  })

  it('says it is reading, not that there are no cards, before the engine answers', () => {
    showing(null)
    render(<Roadmap />)

    expect(screen.getByText('Reading the Roadmap…')).toBeTruthy()
    expect(screen.queryByText(/No cards yet/)).toBeNull()
  })

  it('shows the five columns, each with its own cards and count', () => {
    showing([
      card('Gift cards', { priority: 'considering', area: 'sales' }),
      card('A map of where we deliver', { column: 'backlog', priority: 'must', area: 'site' }),
      card('Landing page', { column: 'progress', priority: 'must', area: 'site', agent: 'frank' }),
      card('Instagram captions', { column: 'testing', agent: 'shema' }),
      card('Logo and colours', { column: 'done' })
    ])
    render(<Roadmap />)

    for (const name of ['Idea bank', 'Backlog', 'In progress', 'Testing', 'Done']) {
      expect(column(name)).toBeTruthy()
    }

    expect(within(column('Idea bank')).getByText('Gift cards')).toBeTruthy()
    expect(within(column('Idea bank')).getByText(/Considering/)).toBeTruthy()
    expect(within(column('Backlog')).getByText('Must-have')).toBeTruthy()
    expect(within(column('In progress')).getByText('Frank is on it')).toBeTruthy()
    expect(within(column('Done')).getByText('Logo and colours')).toBeTruthy()
  })

  it('marks cards in Testing as needing the Owner, with "Try it" and "Send back"', async () => {
    showing([card('Instagram captions', { column: 'testing', agent: 'shema' }), card('Questions page', { column: 'testing' })])
    api.change.mockResolvedValue(card('Instagram captions', { column: 'progress' }))
    render(<Roadmap />)

    const testing = column('Testing')
    expect(within(testing).getByText('2 need you')).toBeTruthy()
    expect(within(testing).getAllByRole('button', { name: 'Try it' })).toHaveLength(2)

    fireEvent.click(within(testing).getAllByRole('button', { name: 'Send back' })[0])
    await waitFor(() => expect(api.change).toHaveBeenCalledWith(1, { column: 'progress' }))
  })

  it('shows the last four done and how many more', () => {
    showing(['One', 'Two', 'Three', 'Four', 'Five', 'Six'].map(title => card(title, { column: 'done' })))
    render(<Roadmap />)

    expect(within(column('Done')).queryByText('Five')).toBeNull()
    fireEvent.click(within(column('Done')).getByRole('button', { name: '2 more' }))
    expect(within(column('Done')).getByText('Six')).toBeTruthy()
  })

  it('hands a card to a Session with the Agent chosen, in the Workspace folder', async () => {
    const landing = card('Landing page', { text: 'Build it' })
    showing([landing])
    api.change.mockResolvedValue(landing)
    actions.handToSession.mockResolvedValue({ card: { ...landing, column: 'progress', agent: 'shema' }, sent: true })
    render(<Roadmap />)

    fireEvent.click(screen.getByRole('button', { name: /Landing page/ }))
    const dialog = screen.getByRole('dialog')
    fireEvent.click(within(within(dialog).getByRole('group', { name: 'Hand it to' })).getByLabelText('Shema'))
    fireEvent.click(within(dialog).getByRole('button', { name: 'Hand to a Session' }))

    await waitFor(() => expect(actions.handToSession).toHaveBeenCalledWith(landing, 'shema', 'C:\\Bakery'))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })

  it('saves what the dialog holds before handing the card, and sends the saved title and text', async () => {
    const gift = card('Gift cards')
    const saved = { ...gift, text: 'A card for 20, 50 or 100 dollars.' }
    showing([gift])
    api.change.mockResolvedValue(saved)
    actions.handToSession.mockResolvedValue({ card: { ...saved, column: 'progress', agent: 'frank' }, sent: true })
    render(<Roadmap />)

    fireEvent.click(screen.getByRole('button', { name: /Gift cards/ }))
    const dialog = screen.getByRole('dialog')
    fireEvent.change(within(dialog).getByLabelText('What it is'), { target: { value: 'A card for 20, 50 or 100 dollars.' } })
    fireEvent.click(within(dialog).getByRole('button', { name: 'Hand to a Session' }))

    await waitFor(() => expect(actions.handToSession).toHaveBeenCalledWith(saved, 'frank', 'C:\\Bakery'))
    expect(api.change).toHaveBeenCalledWith(gift.id, expect.objectContaining({ text: 'A card for 20, 50 or 100 dollars.' }))
    expect(api.change.mock.invocationCallOrder[0]).toBeLessThan(actions.handToSession.mock.invocationCallOrder[0])
  })

  it('hands nothing and says so plainly when the card cannot be saved first', async () => {
    showing([card('Gift cards')])
    api.change.mockRejectedValue(new Error('503'))
    render(<Roadmap />)

    fireEvent.click(screen.getByRole('button', { name: /Gift cards/ }))
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Hand to a Session' }))

    expect(await screen.findByRole('alert')).toBeTruthy()
    expect(screen.getByRole('alert').textContent).toBe('The card could not be saved, so it was not handed to a Session. Try again.')
    expect(actions.handToSession).not.toHaveBeenCalled()
  })

  it('cannot hand a card to a Session in a Workspace with no folder', () => {
    where.workspaces = [{ ...BAKERY, folder: null }]
    showing([card('Landing page')])
    render(<Roadmap />)

    fireEvent.click(screen.getByRole('button', { name: /Landing page/ }))
    expect(screen.queryByRole('button', { name: 'Hand to a Session' })).toBeNull()
    expect(screen.getByText(/no folder yet/)).toBeTruthy()
  })

  it('asks the Chief of Staff to tidy, and changes no card itself', async () => {
    showing([card('Gift cards')])
    render(<Roadmap />)

    fireEvent.click(screen.getByRole('button', { name: 'Tidy' }))

    await waitFor(() => expect(actions.tidy).toHaveBeenCalledWith('Bakery'))
    expect(await screen.findByText(/is tidying the board/)).toBeTruthy()
    expect(api.change).not.toHaveBeenCalled()
    expect(api.add).not.toHaveBeenCalled()
    expect(api.remove).not.toHaveBeenCalled()
  })

  it('adds a new card to this Workspace', async () => {
    showing([])
    api.add.mockResolvedValue(card('Order form'))
    render(<Roadmap />)

    fireEvent.click(screen.getAllByRole('button', { name: 'New card' })[0])
    const dialog = screen.getByRole('dialog')
    fireEvent.change(within(dialog).getByLabelText('Title'), { target: { value: 'Order form' } })
    fireEvent.change(within(dialog).getByLabelText('Area'), { target: { value: 'site' } })
    fireEvent.click(within(dialog).getByLabelText('Must-have'))
    fireEvent.click(within(dialog).getByRole('button', { name: 'Add card' }))

    await waitFor(() =>
      expect(api.add).toHaveBeenCalledWith(1, { title: 'Order form', text: '', column: 'idea', priority: 'must', area: 'site', agent: '' })
    )
  })

  it('filters by priority', () => {
    showing([card('Gift cards', { priority: 'unlikely' }), card('Order form', { priority: 'must' })])
    render(<Roadmap />)

    fireEvent.change(screen.getByLabelText('Show cards of priority'), { target: { value: 'must' } })
    expect(screen.queryByText('Gift cards')).toBeNull()
    expect(screen.getByText('Order form')).toBeTruthy()
  })

  it('puts its controls in the app bar when the bar is on screen, and draws no bar of its own', () => {
    const slot = render(<div />).container
    setBarSlot(slot)
    showing([card('Gift cards')])

    try {
      render(<Roadmap />)

      expect(within(slot).getByRole('button', { name: 'Tidy' })).toBeTruthy()
      expect(within(slot).getByRole('button', { name: 'New card' })).toBeTruthy()
      expect(within(slot).getByLabelText('Show cards of priority')).toBeTruthy()
      expect(screen.queryByRole('heading', { name: 'Roadmap' })).toBeNull()
    } finally {
      cleanup()
      setBarSlot(null)
    }
  })

  it('keeps Try it and Send back on one line, in a Testing column wider than the others', () => {
    showing([card('Questions page', { column: 'testing' })])
    render(<Roadmap />)

    const buttons = within(column('Testing')).getByRole('button', { name: 'Try it' }).parentElement as HTMLElement
    expect(buttons.className).toContain('flex-nowrap')
    expect(within(buttons).getByRole('button', { name: 'Send back' })).toBeTruthy()
    expect((column('Testing').parentElement as HTMLElement).className).toContain('grid-cols-[1fr_1fr_1fr_1.4fr_1fr]')
  })

  it('asks for a Workspace when the list shows Home', () => {
    where.place = 'home'
    showing(null)
    render(<Roadmap />)

    expect(screen.getByText('Choose a Workspace to see its Roadmap.')).toBeTruthy()
  })
})
