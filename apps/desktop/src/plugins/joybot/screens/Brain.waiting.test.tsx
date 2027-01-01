// Brief 372: what waits in the Brain shows in the List too, and "Add" starts on the Workspace on screen.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Memory, NoteChange, Summary, TidyProposal, Workspace } from '../brain/api'

type Reachable = Extract<Summary, { reachable: true }>

const data = vi.hoisted(() => ({
  useSummary: vi.fn(),
  useMemories: vi.fn(),
  useAttachFailed: vi.fn((): string[] => [])
}))

const api = vi.hoisted(() => ({
  add: vi.fn(),
  notes: vi.fn(),
  notePage: vi.fn(),
  noteChanges: vi.fn(),
  tidy: vi.fn()
}))

const hermes = vi.hoisted(() => ({ useAgents: vi.fn(), showFolder: vi.fn() }))
const where = vi.hoisted(() => ({ place: 'home' as 'home' | number }))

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
vi.mock('../shell/place', () => ({ usePlace: () => where.place }))

import { Brain } from './Brain'

const CAKES: Workspace = { id: 2, name: 'MenyaAI', memberIds: [], readerIds: [], memoryCount: 0, folder: 'C:\\Work\\Cakes' }
const LEND: Workspace = { id: 3, name: 'GreenLend', memberIds: [], readerIds: [], memoryCount: 0, folder: 'C:\\Work\\Lend' }
const BARE: Workspace = { id: 4, name: 'Bare', memberIds: [], readerIds: [], memoryCount: 0, folder: null }

const summary = (workspaces: Workspace[]): Reachable => ({
  reachable: true,
  version: 6,
  company: 1,
  workspace: 1,
  newToday: 0,
  workspaces,
  connected: {},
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

const SAME: TidyProposal = {
  id: 4,
  kind: 'same',
  memories: [memory(1, 'Ready the same day.'), memory(2, 'Ready that day.')],
  madeAt: '',
  shown: 'd4'
}

const CHANGE: NoteChange = {
  file: 'Prices.md',
  page: 'Prices',
  digest: 'abc',
  changedAt: new Date(new Date().setHours(9, 15, 0, 0)).toISOString(),
  readable: true,
  lines: [{ before: 'Cake 25,000', after: 'Cake 27,000', note: '' }]
}

function show() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={client}>{children}</QueryClientProvider>

  return render(<Brain />, { wrapper })
}

const switchButton = (name: string) => within(screen.getByRole('group', { name: 'How to see the Brain' })).getByRole('button', { name })
const tidyCard = () => screen.findByRole('region', { name: 'Last night’s tidy-up' })
const changeCards = () => screen.findAllByRole('region', { name: 'A note was changed in the folder' })

function given(workspaces: Workspace[]) {
  data.useSummary.mockReturnValue({ summary: summary(workspaces), unreachable: false, refresh: vi.fn() })
}

beforeEach(() => {
  where.place = 'home'
  hermes.useAgents.mockReturnValue({ agents: [], reach: 'ready' })
  given([CAKES, LEND, BARE])
  data.useMemories.mockReturnValue({ memories: [], loading: false, failed: false, refresh: vi.fn() })
  api.tidy.mockResolvedValue({ night: null, proposals: [SAME] })
  api.noteChanges.mockImplementation(async (id: number) => (id === 2 || id === 3 ? [CHANGE] : []))
  api.notes.mockResolvedValue({ folder: 'brain', pages: [] })
  api.notePage.mockResolvedValue({ name: 'Front page', file: 'Front page.md', count: 0, first: '', text: '', memories: [] })
  api.add.mockResolvedValue(memory(9, 'New'))
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('what waits shows in the List', () => {
  it('shows the night’s questions and every Workspace’s changed notes, each named', async () => {
    show()

    expect(within(await tidyCard()).getByRole('button', { name: 'Merge' })).toBeTruthy()

    const cards = await changeCards()

    expect(cards.map(card => within(card).getByText(/changed at/).textContent)).toEqual([
      'Prices.md in MenyaAI · changed at 09:15, not in Joyfillia',
      'Prices.md in GreenLend · changed at 09:15, not in Joyfillia'
    ])
    expect(api.noteChanges).not.toHaveBeenCalledWith(4)
  })

  it('shows the night’s questions for a Workspace with no folder', async () => {
    where.place = 4
    given([BARE])
    show()

    expect(await tidyCard()).toBeTruthy()
  })

  it('keeps them after a search', async () => {
    where.place = 2
    show()
    fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'cake' } })

    expect(switchButton('List').getAttribute('aria-pressed')).toBe('true')
    expect(await tidyCard()).toBeTruthy()
    expect(await changeCards()).toHaveLength(2)
  })
})

describe('the bar says what is known, so the screen does not', () => {
  it('does not say "What your Company knows."', () => {
    show()

    expect(screen.queryByText('What your Company knows.')).toBeNull()
  })
})

describe('where a new Memory starts', () => {
  const whereBox = () => screen.getByRole('combobox', { name: 'Where it lives' }) as HTMLSelectElement
  const openAdd = () => fireEvent.click(screen.getByRole('button', { name: 'Add a Memory' }))

  it('is the Workspace on screen in Notes and in Map', () => {
    where.place = 2
    show()
    openAdd()

    expect(whereBox().value).toBe('2')

    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Cancel' }))
    fireEvent.click(switchButton('Map'))
    openAdd()

    expect(whereBox().value).toBe('2')
  })

  it('never moves while the person types, though the Workspace on screen changes', async () => {
    where.place = 2
    const view = show()
    openAdd()
    fireEvent.change(screen.getByRole('textbox', { name: 'What should your Company know?' }), { target: { value: 'Flour' } })
    where.place = 3
    view.rerender(<Brain />)
    await act(async () => {})

    expect(whereBox().value).toBe('2')
    expect((screen.getByRole('textbox', { name: 'What should your Company know?' }) as HTMLTextAreaElement).value).toBe('Flour')
  })

  it('stays Company memory in the List', () => {
    where.place = 2
    show()
    fireEvent.click(switchButton('List'))
    openAdd()

    expect(whereBox().value).toBe('company')
  })
})
