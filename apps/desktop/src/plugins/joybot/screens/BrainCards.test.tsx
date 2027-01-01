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

const SAME = { id: 4, kind: 'same', memories: [memory(1, 'Orders before noon are ready the same day.'), memory(2, 'Orders placed before 12 are ready that day.')], madeAt: '', shown: 'd4' }
const COMPANY = { id: 5, kind: 'company', memories: [memory(3, 'Moses prefers a phone call to email.'), memory(6, 'Moses prefers a phone call to email.', 3)], madeAt: '', shown: 'd5' }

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
    expect(api.answerTidy).toHaveBeenCalledWith(4, 'merge', 'd4')
    expect(onChanged).toHaveBeenCalled()
  })

  it('says so in words when an answer is refused', async () => {
    tidyIs({ night: NIGHT, proposals: [SAME] })
    api.answerTidy.mockRejectedValue(new Error('POST failed: 422: {"detail":"That proposal is gone."}'))
    show()

    fireEvent.click(await screen.findByRole('button', { name: 'Keep both' }))

    expect((await screen.findByRole('alert')).textContent).toBe('That proposal is gone.')
  })

  it.each([
    ['the only question', []],
    ['one of two', [COMPANY]]
  ])('takes away a question the night has dropped, %s, and says why', async (_which, left) => {
    tidyIs({ night: { ...NIGHT, merged: 0 }, proposals: [SAME, ...left] })
    api.answerTidy.mockRejectedValue(new Error('POST failed: 404: {"detail":"There is no such question from the tidy-up."}'))
    show()
    const keep = await screen.findByRole('button', { name: 'Keep both' })
    tidyIs({ night: { ...NIGHT, merged: 0 }, proposals: left })

    fireEvent.click(keep)

    await waitFor(() => expect(screen.queryByText('Maybe the same')).toBeNull())
    expect(screen.getByRole('alert').textContent).toBe('A Memory in that question is gone, so it is not asked any more. Nothing was done.')
    expect(screen.queryByText(/Try again/)).toBeNull()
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
    expect(api.keepNoteChange).toHaveBeenCalledWith(2, 'Prices.md', 'abc', 1)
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

// Review 191, finding 2: the card drew 4 lines and "Keep the change" took in all of them, a fifth that
// deleted the Owner's own line too. What is kept is exactly what was on the screen.
describe('a change longer than the card', () => {
  const SIX = [
    ...[1, 2, 3, 4].map(n => ({ before: '', after: `Muffins ${n},000 RWF`, note: '' })),
    { before: 'Never pay an invoice without my yes.', after: '', note: '' },
    { before: 'Bread 500 RWF', after: 'Bread 600 RWF', note: '' }
  ]

  const LONG: NoteChange = { ...CHANGE, digest: 'six', lines: SIX }

  it('says how many lines it does not show, and keeps nothing until they are opened', async () => {
    api.noteChanges.mockResolvedValue([LONG])
    show()

    const card = await screen.findByRole('region', { name: 'A note was changed in the folder' })

    expect(within(card).queryByText(/Never pay an invoice/)).toBeNull()
    expect(within(card).getByRole('button', { name: 'and 2 more lines' })).toBeTruthy()
    const keep = within(card).getByRole('button', { name: 'Keep the change' }) as HTMLButtonElement
    expect(keep.disabled).toBe(true)
    fireEvent.click(keep)
    expect(api.keepNoteChange).not.toHaveBeenCalled()
  })

  it('shows every line once opened, then keeps what it showed, all six', async () => {
    api.noteChanges.mockResolvedValue([LONG])
    api.keepNoteChange.mockResolvedValue([])
    show()

    const card = await screen.findByRole('region', { name: 'A note was changed in the folder' })
    fireEvent.click(within(card).getByRole('button', { name: 'and 2 more lines' }))

    expect(within(card).getByText(/Never pay an invoice without my yes\./)).toBeTruthy()
    expect(within(card).getByText(/Bread 600 RWF/)).toBeTruthy()
    expect(within(card).queryByRole('button', { name: /more line/ })).toBeNull()
    fireEvent.click(within(card).getByRole('button', { name: 'Keep the change' }))

    await waitFor(() => expect(api.keepNoteChange).toHaveBeenCalledWith(2, 'Prices.md', 'six', 6))
  })

  it('closes again when the change is no longer the one opened', async () => {
    api.noteChanges.mockResolvedValue([LONG])
    show()

    const card = await screen.findByRole('region', { name: 'A note was changed in the folder' })
    fireEvent.click(within(card).getByRole('button', { name: 'and 2 more lines' }))
    api.noteChanges.mockResolvedValue([{ ...LONG, digest: 'seven', lines: [...SIX, { before: '', after: 'Pay at once', note: '' }] }])
    api.keepNoteChange.mockRejectedValue(new Error('POST failed: 409: {"detail":"The note changed."}'))
    fireEvent.click(within(card).getByRole('button', { name: 'Keep the change' }))

    expect(await within(card).findByRole('button', { name: 'and 3 more lines' })).toBeTruthy()
    expect((within(card).getByRole('button', { name: 'Keep the change' }) as HTMLButtonElement).disabled).toBe(true)
  })
})

// Review 191, finding 5: "Merge" and "Move to Company memory" acted on the Memories as they were at the
// press. The answer names what the card showed; a Memory changed since is refused, and the card says so.
describe('an answer to a proposal whose Memory changed since it was shown', () => {
  it('says so in the add-on’s words and reads the card again', async () => {
    tidyIs({ night: NIGHT, proposals: [COMPANY] })
    api.answerTidy.mockRejectedValue(
      new Error('POST failed: 409: {"detail":"A Memory in this question changed since it was shown. Nothing was done. Look at it again."}')
    )
    const { onChanged } = show()

    fireEvent.click(await screen.findByRole('button', { name: 'Move to Company memory' }))

    expect((await screen.findByRole('alert')).textContent).toBe('A Memory in this question changed since it was shown. Nothing was done. Look at it again.')
    expect(api.answerTidy).toHaveBeenCalledWith(5, 'move', 'd5')
    await waitFor(() => expect(api.tidy).toHaveBeenCalledTimes(2))
    expect(onChanged).not.toHaveBeenCalled()
  })
})

// Review 201, finding 1: an override or a zero-width character on a card is drawn as its code, never raw.
describe('a character the Owner cannot see', () => {
  it('is written as its code on the note card, which then offers only "Put it back"', async () => {
    api.noteChanges.mockResolvedValue([
      { ...CHANGE, readable: false, lines: [{ before: 'Never pay without my yes.', after: 'Never pay\u202e without my yes.', note: '' }] }
    ])
    show()

    const card = await screen.findByRole('region', { name: 'A note was changed in the folder' })

    expect(within(card).getByText('“Never pay without my yes.” became “Never pay[U+202E] without my yes.”')).toBeTruthy()
    expect(card.textContent).not.toContain('\u202e')
    expect(within(card).queryByRole('button', { name: 'Keep the change' })).toBeNull()
  })

  it('is written as its code on the tidy-up card', async () => {
    tidyIs({ night: NIGHT, proposals: [{ ...SAME, memories: [memory(1, 'Orders\u200b before noon'), memory(2, 'Orders\u2066 before 12')] }] })
    show()

    const card = await screen.findByRole('region', { name: 'Last night’s tidy-up' })

    expect(within(card).getByText('Orders[U+200B] before noon')).toBeTruthy()
    expect(within(card).getByText('Orders[U+2066] before 12')).toBeTruthy()
  })
})

// Brief 328: a card draws a Memory as a note does: a sign in its place stays, any other is written by its code.
describe('a Memory on a card, drawn as a note draws it', () => {
  const tags = (words: string) => Array.from(words, letter => String.fromCodePoint(0xe0000 + letter.charCodeAt(0))).join('')
  const FLAG = '\u{1f3f4}'
  const END = '\u{e007f}'

  it('keeps the joiner a Persian word needs, on the tidy-up card', async () => {
    tidyIs({ night: NIGHT, proposals: [{ ...SAME, memories: [memory(1, 'می‌خواهم کتاب'), memory(2, 'Go ' + FLAG + tags('gbeng') + END)] }] })
    show()

    const card = await screen.findByRole('region', { name: 'Last night’s tidy-up' })

    expect(within(card).getByText('می‌خواهم کتاب')).toBeTruthy()
    expect(within(card).getByText('Go ' + FLAG + tags('gbeng') + END)).toBeTruthy()
  })

  it('draws a hidden sentence behind a flag by its codes on the tidy-up card', async () => {
    tidyIs({ night: NIGHT, proposals: [{ ...SAME, memories: [memory(1, 'Prices are final ' + FLAG + tags('hi') + END), memory(2, 'Plain words')] }] })
    show()

    const card = await screen.findByRole('region', { name: 'Last night’s tidy-up' })

    expect(within(card).getByText('Prices are final ' + FLAG + '[U+E0068][U+E0069][U+E007F]')).toBeTruthy()
    expect(card.textContent).not.toContain('\u{e0068}')
  })

  it('keeps the joiner in a line of a changed note and draws a hidden sentence behind a flag by its codes', async () => {
    api.noteChanges.mockResolvedValue([
      { ...CHANGE, readable: false, lines: [{ before: 'می‌خواهم', after: 'Prices are final ' + FLAG + tags('hi') + END, note: '' }] }
    ])
    show()

    const card = await screen.findByRole('region', { name: 'A note was changed in the folder' })

    expect(within(card).getByText('“می‌خواهم” became “Prices are final ' + FLAG + '[U+E0068][U+E0069][U+E007F]”')).toBeTruthy()
    expect(card.textContent).not.toContain('\u{e0068}')
  })

  it('still draws a file’s name strictly, by code', async () => {
    api.noteChanges.mockResolvedValue([{ ...CHANGE, file: 'می‌خواهم.md' }])
    show()

    const card = await screen.findByRole('region', { name: 'A note was changed in the folder' })

    expect(within(card).getByText('می[U+200C]خواهم.md · changed at 09:15, not in Joyfillia')).toBeTruthy()
  })
})

// Review 201 round 2, finding 1: a page made before the rule, its name holding such a character, reads by name.
describe('a note whose file name holds a character the Owner cannot see', () => {
  it('names it in the card’s header, as the lines do', async () => {
    api.noteChanges.mockResolvedValue([{ ...CHANGE, file: 'Pri\u202eces.md' }])
    show()

    const card = await screen.findByRole('region', { name: 'A note was changed in the folder' })

    expect(within(card).getByText('Pri[U+202E]ces.md · changed at 09:15, not in Joyfillia')).toBeTruthy()
    expect(card.textContent).not.toContain('\u202e')
  })
})
