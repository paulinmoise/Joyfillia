import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Memory, NoteChange, Tidy } from '../brain/api'

const api = vi.hoisted(() => ({
  noteChanges: vi.fn(),
  keepNoteChange: vi.fn(),
  putNoteBack: vi.fn(),
  tidy: vi.fn(),
  answerTidy: vi.fn()
}))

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
vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), brainApi: api }))

import { BrainCards } from './BrainCards'

const memory = (id: number, text: string, workspaceId = 2): Memory => ({
  id,
  text,
  layer: 'workspace',
  workspaceId,
  recordedBy: 'frank',
  statedByOwner: false,
  ownerReported: false,
  sourceKind: 'conversation',
  recordedAt: '2026-11-21T09:00:00Z',
  editedAt: null
})

const NIGHT = { night: '2026-11-23', ranAt: '2026-11-23T01:00:00Z', merged: 3, proposed: 2, line: '' }

const SAME = { id: 4, kind: 'same', memories: [memory(1, 'Orders before noon are ready the same day.'), memory(2, 'Orders placed before 12 are ready that day.')], madeAt: '' }
const COMPANY = { id: 5, kind: 'company', memories: [memory(3, 'Moses prefers a phone call to email.'), memory(6, 'Moses prefers a phone call to email.', 3)], madeAt: '' }

const CHANGE: NoteChange = {
  file: 'Prices.md',
  page: 'Prices',
  digest: 'abc',
  changedAt: new Date(new Date().setHours(9, 15, 0, 0)).toISOString(),
  readable: true,
  lines: [{ before: 'Birthday cake 25,000 RWF', after: 'Birthday cake 27,000 RWF', note: '' }]
}

const tidyIs = (tidy: Tidy) => api.tidy.mockResolvedValue(tidy)

function show(workspaceId = 2) {
  const onChanged = vi.fn()
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })

  const view = render(
    <QueryClientProvider client={client}>
      <BrainCards onChanged={onChanged} workspaceId={workspaceId} />
    </QueryClientProvider>
  )

  return { ...view, onChanged }
}

const settled = () => waitFor(() => expect(api.tidy).toHaveBeenCalled())

beforeEach(() => {
  tidyIs({ night: null, proposals: [] })
  api.noteChanges.mockResolvedValue([])
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the cards appear only with something to show', () => {
  it('shows no card when nothing waits and the night merged nothing', async () => {
    tidyIs({ night: { ...NIGHT, merged: 0, proposed: 0 }, proposals: [] })
    const { container } = show()

    await settled()
    await waitFor(() => expect(api.noteChanges).toHaveBeenCalledWith(2))

    expect(container.textContent).toBe('')
  })

  it('shows no card while the routes cannot be read', async () => {
    api.tidy.mockRejectedValue(new Error('down'))
    api.noteChanges.mockRejectedValue(new Error('down'))
    const { container } = show()

    await settled()

    expect(container.textContent).toBe('')
  })

  it('shows the night’s line with no yellow edge when only copies were merged', async () => {
    tidyIs({ night: { ...NIGHT, merged: 2 }, proposals: [] })
    show()

    const card = await screen.findByRole('region', { name: 'Last night’s tidy-up' })

    expect(within(card).getByText('Merged 2 copies')).toBeTruthy()
    expect(card.dataset.waiting).toBe('false')
  })
})

describe('Last night’s tidy-up', () => {
  it('asks about each proposal, with a yellow edge', async () => {
    tidyIs({ night: NIGHT, proposals: [SAME, COMPANY] })
    show()

    const card = await screen.findByRole('region', { name: 'Last night’s tidy-up' })

    expect(card.dataset.waiting).toBe('true')
    expect(within(card).getByText('Merged 3 copies · 2 things to look at')).toBeTruthy()
    expect(within(card).getByText('Maybe the same')).toBeTruthy()
    expect(within(card).getByText('Orders placed before 12 are ready that day.')).toBeTruthy()
    expect(within(card).getByText('Seen in 2 Workspaces')).toBeTruthy()
    expect(within(card).getAllByText('Moses prefers a phone call to email.')).toHaveLength(1)
    expect(within(card).getByRole('button', { name: 'Move to Company memory' })).toBeTruthy()
    expect(within(card).getByRole('button', { name: 'Leave it' })).toBeTruthy()
  })

  it('sends the answer, shows what is left and says the Brain changed', async () => {
    tidyIs({ night: NIGHT, proposals: [SAME, COMPANY] })
    api.answerTidy.mockResolvedValue({ night: NIGHT, proposals: [COMPANY] })
    const { onChanged } = show()

    fireEvent.click(await screen.findByRole('button', { name: 'Merge' }))

    await waitFor(() => expect(screen.queryByText('Maybe the same')).toBeNull())
    expect(api.answerTidy).toHaveBeenCalledWith(4, 'merge')
    expect(onChanged).toHaveBeenCalled()
  })

  it('says so in words when an answer is refused', async () => {
    tidyIs({ night: NIGHT, proposals: [SAME] })
    api.answerTidy.mockRejectedValue(new Error('POST failed: 422: {"detail":"That proposal is gone."}'))
    show()

    fireEvent.click(await screen.findByRole('button', { name: 'Keep both' }))

    expect((await screen.findByRole('alert')).textContent).toBe('That proposal is gone.')
  })

  it('offers no answer to a proposal it cannot read', async () => {
    tidyIs({ night: NIGHT, proposals: [{ ...SAME, kind: 'rename' }] })
    show()

    const card = await screen.findByRole('region', { name: 'Last night’s tidy-up' })

    expect(within(card).queryAllByRole('button')).toHaveLength(0)
  })
})

describe('A note was changed in the folder', () => {
  it('shows the file, when, and what became what', async () => {
    api.noteChanges.mockResolvedValue([CHANGE])
    show()

    const card = await screen.findByRole('region', { name: 'A note was changed in the folder' })

    expect(within(card).getByText('Prices.md · changed at 09:15, not in Joyfillia')).toBeTruthy()
    expect(within(card).getByText('“Birthday cake 25,000 RWF” became “Birthday cake 27,000 RWF”')).toBeTruthy()
    expect(card.dataset.waiting).toBe('true')
  })

  it('keeps the change as shown, by its version', async () => {
    api.noteChanges.mockResolvedValue([CHANGE])
    api.keepNoteChange.mockResolvedValue([])
    const { onChanged } = show()

    fireEvent.click(await screen.findByRole('button', { name: 'Keep the change' }))

    await waitFor(() => expect(screen.queryByRole('region', { name: 'A note was changed in the folder' })).toBeNull())
    expect(api.keepNoteChange).toHaveBeenCalledWith(2, 'Prices.md', 'abc')
    expect(onChanged).toHaveBeenCalled()
  })

  it('puts the note back', async () => {
    api.noteChanges.mockResolvedValue([CHANGE])
    api.putNoteBack.mockResolvedValue([])
    show()

    fireEvent.click(await screen.findByRole('button', { name: 'Put it back' }))

    await waitFor(() => expect(api.putNoteBack).toHaveBeenCalledWith(2, 'Prices.md'))
  })

  it('offers only "Put it back" for a change it cannot read', async () => {
    api.noteChanges.mockResolvedValue([{ ...CHANGE, readable: false }])
    show()

    const card = await screen.findByRole('region', { name: 'A note was changed in the folder' })

    expect(within(card).queryByRole('button', { name: 'Keep the change' })).toBeNull()
    expect(within(card).getByRole('button', { name: 'Put it back' })).toBeTruthy()
    expect(within(card).getByText(/cannot be kept/)).toBeTruthy()
  })

  it('says the note changed again when its version is no longer the one shown', async () => {
    api.noteChanges.mockResolvedValue([CHANGE])
    api.keepNoteChange.mockRejectedValue(new Error('POST failed: 409: {"detail":"The note changed."}'))
    const { onChanged } = show()

    fireEvent.click(await screen.findByRole('button', { name: 'Keep the change' }))

    expect((await screen.findByRole('alert')).textContent).toBe('The note changed again. Look at it once more.')
    expect(onChanged).not.toHaveBeenCalled()
  })
})
