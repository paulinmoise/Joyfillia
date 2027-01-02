import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { Memory, NotePage, NotePageRead, Summary, Workspace } from '../brain/api'

type Reachable = Extract<Summary, { reachable: true }>

const data = vi.hoisted(() => ({
  useSummary: vi.fn(),
  useMemories: vi.fn(),
  useAttachFailed: vi.fn((): string[] => [])
}))

const api = vi.hoisted(() => ({
  notes: vi.fn(),
  notePage: vi.fn(),
  noteChanges: vi.fn(),
  tidy: vi.fn(),
  movePage: vi.fn()
}))

const door = vi.hoisted(() => ({ askForFile: vi.fn(() => false) }))
const hermes = vi.hoisted(() => ({ useAgents: vi.fn(), showFolder: vi.fn() }))
const where = vi.hoisted(() => ({ place: 2 as 'home' | number }))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')
  const query = await import('@tanstack/react-query')

  return {
    atom,
    useValue: useStore,
    useQuery: query.useQuery,
    useQueryClient: query.useQueryClient,
    host: { state: { gateway: atom('open'), connectionId: atom('local') } }
  }
})
vi.mock('../brain/useBrain', () => data)
vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), brainApi: api }))
vi.mock('../hermes', () => hermes)
vi.mock('../shell/filesDoor', () => door)
vi.mock('../shell/place', () => ({ usePlace: () => where.place }))

import { Brain } from './Brain'

const agent = (id: string, name: string): JoyAgent => ({
  id,
  name,
  role: '',
  mascot: 'frank',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null
})

const CAKES: Workspace = { id: 2, name: 'MenyaAI', memberIds: ['frank'], readerIds: [], memoryCount: 3, folder: 'C:\\Work\\Cakes' }
const BARE: Workspace = { id: 3, name: 'GreenLend', memberIds: [], readerIds: [], memoryCount: 0, folder: null }

const summary = (): Reachable => ({
  reachable: true,
  version: 6,
  company: 9,
  workspace: 3,
  newToday: 1,
  workspaces: [CAKES, BARE],
  connected: { frank: 'x' },
  problem: null
})

const memory = (id: number, text: string): Memory => ({
  id,
  text,
  layer: 'workspace',
  workspaceId: 2,
  recordedBy: 'frank',
  statedByOwner: false,
  ownerReported: false,
  sourceKind: 'conversation',
  recordedAt: '2026-11-21T09:00:00Z',
  editedAt: null
})

const page = (name: string, count: number, first = ''): NotePage => ({ name, file: `${name}.md`, count, first })

const PAGES = [
  page('Front page', 3),
  page('Mission', 0),
  page('Goals', 1, 'Take 40 orders a week.'),
  page('How we work', 0),
  page('Decisions', 0),
  page('Notes', 0),
  page('Prices', 2, 'Birthday cake 25,000 RWF.')
]

const PRICES = [memory(1, 'Birthday cake 25,000 RWF.'), memory(2, 'Delivery is free, see [[Goals]].')]

const read = (name: string, memories: Memory[], text = ''): NotePageRead => ({ ...page(name, memories.length), text, memories })

function pagesAre(pages: NotePage[]) {
  api.notes.mockResolvedValue({ folder: 'brain', pages })
  api.notePage.mockImplementation(async (_ws: number, name: string) => {
    if (name === 'Front page') {
      return read('Front page', [memory(3, 'Take 40 orders a week.'), ...PRICES])
    }

    if (name === 'Prices') {
      return read('Prices', PRICES, '- Delivery is free, see [[Goals]]. · Frank noted · 21 Nov\n')
    }

    return read(name, name === 'Goals' ? [memory(3, 'Take 40 orders a week.')] : [])
  })
}

function show() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={client}>{children}</QueryClientProvider>

  return render(<Brain />, { wrapper })
}

const switchButton = (name: string) => within(screen.getByRole('group', { name: 'How to see the Brain' })).getByRole('button', { name })

beforeEach(() => {
  where.place = 2
  hermes.useAgents.mockReturnValue({ agents: [agent('frank', 'Frank')], reach: 'ready' })
  hermes.showFolder.mockResolvedValue(true)
  data.useSummary.mockReturnValue({ summary: summary(), unreachable: false, refresh: vi.fn() })
  data.useMemories.mockReturnValue({ memories: [], loading: false, failed: false, refresh: vi.fn() })
  api.noteChanges.mockResolvedValue([])
  api.tidy.mockResolvedValue({ night: null, proposals: [] })
  pagesAre(PAGES)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the switch of three', () => {
  it('opens on Notes for a Workspace with a folder', async () => {
    show()

    expect(switchButton('Notes').getAttribute('aria-pressed')).toBe('true')
    expect(await screen.findByRole('heading', { name: 'Front page', level: 2 })).toBeTruthy()
  })

  it('offers the List only for a Workspace with no folder, and says why', () => {
    where.place = 3
    show()

    expect((switchButton('Notes') as HTMLButtonElement).disabled).toBe(true)
    expect((switchButton('Map') as HTMLButtonElement).disabled).toBe(true)
    expect(switchButton('List').getAttribute('aria-pressed')).toBe('true')
    expect(screen.getByText('Notes are written once this Workspace has its folder.')).toBeTruthy()
    expect(api.notes).not.toHaveBeenCalled()
  })

  it('offers the List only on Home', () => {
    where.place = 'home'
    show()

    expect((switchButton('Notes') as HTMLButtonElement).disabled).toBe(true)
    expect(screen.getByRole('heading', { name: 'Newest' })).toBeTruthy()
    expect(api.notes).not.toHaveBeenCalled()
  })

  it('goes to the List when the Owner searches', async () => {
    show()
    await screen.findByRole('heading', { name: 'Front page', level: 2 })

    fireEvent.change(screen.getByRole('searchbox', { name: 'Search the Brain' }), { target: { value: 'cake' } })

    expect(switchButton('List').getAttribute('aria-pressed')).toBe('true')
  })
})

describe('Notes', () => {
  it('writes out the hidden signs of a page’s name, in the list and on the map', async () => {
    pagesAre([...PAGES, page('Pri\u202eces 2', 1)])
    const { container } = show()

    const pages = await screen.findByRole('navigation', { name: 'Pages' })
    expect(within(pages).getByText('Pri[U+202E]ces 2')).toBeTruthy()
    fireEvent.click(switchButton('Map'))
    // The list's row stays beside the map, so the page is named twice: there and on its dot.
    await waitFor(() => expect(screen.getAllByRole('button', { name: /Pri\[U\+202E\]ces 2/ })).toHaveLength(2))
    expect(container.innerHTML).not.toContain('\u202e')
  })

  it('lists the pages with their counts, the topic pages after the fixed ones', async () => {
    show()

    const pages = await screen.findByRole('navigation', { name: 'Pages' })

    const names = within(pages)
      .getAllByRole('button')
      .map(button => button.textContent)

    expect(names).toEqual(['Front page', 'Mission0', 'Goals1', 'How we work0', 'Decisions0', 'Notes0', 'Prices2'])
  })

  it('shows the Front page: its pages as links with their first line, and the newest Memories', async () => {
    show()

    const front = await screen.findByRole('region', { name: 'Front page' })

    expect(within(front).getByText(/Written by Joyfillia from MenyaAI’s Brain/)).toBeTruthy()
    expect(await within(front).findByText('Birthday cake 25,000 RWF.', { selector: 'span' })).toBeTruthy()
    expect(within(front).getAllByText(/^Frank · /)).toHaveLength(3)

    fireEvent.click(within(front).getByRole('button', { name: 'Prices' }))

    expect(await screen.findByRole('region', { name: 'Prices' })).toBeTruthy()
  })

  it('shows a note’s words as text, never as HTML', async () => {
    api.notePage.mockResolvedValue(read('Front page', [memory(9, '<img src=x onerror=alert(1)><b>bold</b>')]))
    const { container } = show()

    expect(await screen.findByText('<img src=x onerror=alert(1)><b>bold</b>')).toBeTruthy()
    expect(container.querySelector('img')).toBeNull()
    expect(container.querySelector('b')).toBeNull()
  })

  it('opens the page’s note in the folder', async () => {
    show()

    fireEvent.click(await screen.findByRole('button', { name: 'Open in the folder' }))

    expect(hermes.showFolder).toHaveBeenCalledWith('C:\\Work\\Cakes\\brain\\Front page.md')
  })

  it('opens the page’s note in the Files tool when the door takes it', async () => {
    door.askForFile.mockReturnValue(true)
    show()

    fireEvent.click(await screen.findByRole('button', { name: 'Open in the folder' }))

    expect(door.askForFile).toHaveBeenCalledWith(2, 'brain/Front page.md')
    expect(hermes.showFolder).not.toHaveBeenCalled()
  })

  it('falls back to the computer’s own file window when the door has no Session to use', async () => {
    door.askForFile.mockReturnValue(false)
    show()

    fireEvent.click(await screen.findByRole('button', { name: 'Open in the folder' }))

    expect(hermes.showFolder).toHaveBeenCalledWith('C:\\Work\\Cakes\\brain\\Front page.md')
  })

  it('offers no folder button when the notes have no folder to be written in', async () => {
    api.notes.mockResolvedValue({ folder: null, pages: PAGES })
    show()

    await screen.findByRole('region', { name: 'Front page' })

    expect(screen.queryByRole('button', { name: 'Open in the folder' })).toBeNull()
  })
})

describe('moving a Memory to another page', () => {
  const openPrices = async () => {
    fireEvent.click(await within(await screen.findByRole('navigation', { name: 'Pages' })).findByRole('button', { name: /^Prices/ }))
    const region = await screen.findByRole('region', { name: 'Prices' })

    await within(region).findByText('Birthday cake 25,000 RWF.')

    return region
  }

  it('offers every other page of the Workspace, never the one it is on and never the Front page', async () => {
    show()
    const region = await openPrices()

    fireEvent.click(within(region).getAllByRole('button', { name: 'Move' })[0])

    const offered = within(region)
      .getAllByRole('button', { name: /^Move to / })
      .map(button => button.textContent)

    expect(offered).toEqual(['Move to Mission', 'Move to Goals', 'Move to How we work', 'Move to Decisions', 'Move to Notes', 'Move to a new page'])
  })

  it('moves it, asks the Brain again, and shows the page the add-on answered with', async () => {
    api.movePage.mockResolvedValue({ memory: memory(1, 'Birthday cake 25,000 RWF.'), page: 'Goals' })
    const refresh = vi.fn()
    data.useSummary.mockReturnValue({ summary: summary(), unreachable: false, refresh })
    show()
    const region = await openPrices()

    fireEvent.click(within(region).getAllByRole('button', { name: 'Move' })[0])
    fireEvent.click(within(region).getByRole('button', { name: 'Move to Goals' }))

    expect(await screen.findByRole('region', { name: 'Goals' })).toBeTruthy()
    expect(api.movePage).toHaveBeenCalledWith(1, 'Goals')
    expect(refresh).toHaveBeenCalled()
  })

  it('names a new page, and follows the page the add-on made of the name', async () => {
    api.movePage.mockResolvedValue({ memory: memory(1, 'Birthday cake 25,000 RWF.'), page: 'Price list' })
    pagesAre([...PAGES, page('Price list', 1)])
    show()
    const region = await openPrices()

    fireEvent.click(within(region).getAllByRole('button', { name: 'Move' })[0])
    fireEvent.click(within(region).getByRole('button', { name: 'Move to a new page' }))

    const field = within(region).getByRole('textbox', { name: 'Name of the page' })

    expect((within(region).getByRole('button', { name: 'Move it' }) as HTMLButtonElement).disabled).toBe(true)

    fireEvent.change(field, { target: { value: '../Price list' } })
    fireEvent.click(within(region).getByRole('button', { name: 'Move it' }))

    expect(await screen.findByRole('region', { name: 'Price list' })).toBeTruthy()
    // The screen never cleans a name: the add-on's check is the only one.
    expect(api.movePage).toHaveBeenCalledWith(1, '../Price list')
  })

  it("says the add-on's own sentence when it refuses the name, and stays on the page", async () => {
    api.movePage.mockRejectedValue(new Error('Request failed 422: {"detail":"A page\'s name cannot hold a character that does not show on screen."}'))
    show()
    const region = await openPrices()

    fireEvent.click(within(region).getAllByRole('button', { name: 'Move' })[0])
    fireEvent.click(within(region).getByRole('button', { name: 'Move to Goals' }))

    expect((await within(region).findByRole('alert')).textContent).toBe("A page's name cannot hold a character that does not show on screen.")
    expect(screen.getByRole('region', { name: 'Prices' })).toBeTruthy()
  })
})

describe('Map', () => {
  it('draws a dot for each page that holds a Memory, and Company memory apart', async () => {
    pagesAre([...PAGES, page('Delivery', 1)])
    show()
    fireEvent.click(switchButton('Map'))

    const map = await screen.findByRole('group', { name: 'Map of what MenyaAI knows' })

    await waitFor(() => expect(within(map).getByRole('button', { name: /^Prices, 2 Memories/ })).toBeTruthy())
    expect(within(map).getByRole('button', { name: /^Goals, 1 Memory/ })).toBeTruthy()
    expect(within(map).queryByRole('button', { name: /^Mission/ })).toBeNull()

    fireEvent.click(within(map).getByRole('button', { name: 'Show Company memory in the List' }))

    expect(switchButton('List').getAttribute('aria-pressed')).toBe('true')
    expect(data.useMemories.mock.calls.at(-1)?.[0]).toMatchObject({ layer: 'company' })
  })

  it('shows the empty state with fewer than two pages that hold a Memory', async () => {
    pagesAre([page('Front page', 2), page('Notes', 2), page('Goals', 0)])
    show()
    fireEvent.click(switchButton('Map'))

    expect(await screen.findByText('The map grows as your Agents learn. Nothing is drawn until there are two pages to join.')).toBeTruthy()
    expect(screen.queryByRole('group', { name: 'Map of what MenyaAI knows' })).toBeNull()
  })

  it('opens a page from its dot', async () => {
    show()
    fireEvent.click(switchButton('Map'))

    const map = await screen.findByRole('group', { name: 'Map of what MenyaAI knows' })

    fireEvent.click(await within(map).findByRole('button', { name: /^Prices, 2 Memories/ }))

    expect(switchButton('Notes').getAttribute('aria-pressed')).toBe('true')
    expect(await screen.findByRole('region', { name: 'Prices' })).toBeTruthy()
  })
})

describe('the right column’s cards (slice b)', () => {
  const NIGHT = { night: '2026-11-23', ranAt: '2026-11-23T01:00:00Z', merged: 3, proposed: 0, line: '' }

  it('stand above the layers in Notes and Map, and not in the List', async () => {
    api.tidy.mockResolvedValue({ night: NIGHT, proposals: [] })
    show()

    expect(await screen.findByRole('region', { name: 'Last night’s tidy-up' })).toBeTruthy()
    expect(api.noteChanges).toHaveBeenCalledWith(2)

    fireEvent.click(switchButton('Map'))
    expect(await screen.findByRole('region', { name: 'Last night’s tidy-up' })).toBeTruthy()

    fireEvent.click(switchButton('List'))
    expect(screen.queryByRole('region', { name: 'Last night’s tidy-up' })).toBeNull()
  })
})
