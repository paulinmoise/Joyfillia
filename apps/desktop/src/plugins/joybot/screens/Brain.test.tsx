import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { Memory, Summary, Workspace } from '../brain/api'

const data = vi.hoisted(() => ({
  useSummary: vi.fn(),
  useMemories: vi.fn(),
  useAttachFailed: vi.fn((): string[] => []),
  refreshSummary: vi.fn(),
  refreshMemories: vi.fn()
}))

const api = vi.hoisted(() => ({
  add: vi.fn(),
  correct: vi.fn(),
  move: vi.fn(),
  remove: vi.fn(),
  createWorkspace: vi.fn(),
  saveWorkspace: vi.fn()
}))

const hermes = vi.hoisted(() => ({ useAgents: vi.fn() }))

vi.mock('../brain/useBrain', () => ({
  useSummary: data.useSummary,
  useMemories: data.useMemories,
  useAttachFailed: data.useAttachFailed
}))
vi.mock('../brain/api', () => ({
  brainApi: api,
  // The engine's sentence rides on the error in these tests.
  refusal: (error: unknown) => (error as { refusal?: string } | null)?.refusal ?? null
}))
vi.mock('../hermes', () => hermes)
// Brief 372: what waits is asked of the add-on by its own hook (Brain.waiting.test.tsx). Here nothing waits.
vi.mock('../brain/useWaiting', () => ({ useBrainWaiting: () => ({ night: null, proposals: [], notes: {}, count: 0 }) }))

import { Brain } from './Brain'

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

const STAFF = [agent('default', 'Stella', 'stella'), agent('frank', 'Frank'), agent('teta', 'Teta', 'teta')]

const BAKERY: Workspace = { id: 2, name: 'Bakery', memberIds: ['frank'], readerIds: ['teta'], memoryCount: 2 }
const LENDING: Workspace = { id: 3, name: 'Lending', memberIds: [], readerIds: [], memoryCount: 0 }

const today = (hour: number, minute: number) => {
  const date = new Date()

  date.setHours(hour, minute, 0, 0)

  return date.toISOString()
}

const memory = (over: Partial<Memory> & { id: number; text: string }): Memory => ({
  layer: 'workspace',
  workspaceId: 2,
  recordedBy: 'frank',
  statedByOwner: false,
  sourceKind: 'conversation',
  recordedAt: today(9, 5),
  editedAt: null,
  ownerReported: false,
  ...over
})

const SUPPLIER = memory({ id: 1, text: 'The oven supplier is Kigali Steel' })

const REPORTS = memory({
  id: 2,
  text: 'Reports are one page at most',
  layer: 'company',
  workspaceId: null,
  recordedBy: 'owner',
  statedByOwner: true,
  sourceKind: 'owner'
})

type Reachable = Extract<Summary, { reachable: true }>

const reachable = (over: Partial<Reachable> = {}): Reachable => ({
  reachable: true,
  version: 6,
  company: 1,
  workspace: 2,
  newToday: 2,
  workspaces: [BAKERY, LENDING],
  connected: { default: 'x', frank: 'x', teta: 'x' },
  problem: null,
  ...over
})

/** What the hooks hand the screen. `summary` is the last good answer; `unreachable` says it may be old. */
function given(summary: null | Reachable, memories: Memory[], unreachable = false, loading = false) {
  data.useSummary.mockReturnValue({ summary, unreachable, refresh: data.refreshSummary })
  data.useMemories.mockReturnValue({ memories, loading, failed: false, refresh: data.refreshMemories })
}

function show(summary: null | Reachable = reachable(), memories: Memory[] = [REPORTS, SUPPLIER], unreachable = false) {
  given(summary, memories, unreachable)

  return render(<Brain />)
}

const row = (text: string) => screen.getByText(text).closest('li') as HTMLElement
const lastFilter = () => data.useMemories.mock.calls.at(-1)?.[0]

beforeEach(() => {
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  data.useAttachFailed.mockReturnValue([])

  for (const call of Object.values(api)) {
    call.mockResolvedValue(undefined)
  }
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  vi.useRealTimers()
})

describe('Brain', () => {
  it('lists the newest Memories with who recorded each, where it lives and when', () => {
    show()

    const supplier = row('The oven supplier is Kigali Steel')

    expect(within(supplier).getByText(/Frank · Today 09:05/)).toBeTruthy()
    expect(within(supplier).getByText('Bakery')).toBeTruthy()
    expect(within(row('Reports are one page at most')).getByText(/You · Today 09:05/)).toBeTruthy()
    expect(within(row('Reports are one page at most')).getByText('Company memory')).toBeTruthy()
  })

  it('has no title of its own, for the bar names it (JF-13)', () => {
    show()

    expect(screen.queryByRole('heading', { name: 'Brain' })).toBeNull()
  })

  it('searches as the Owner types, after a short pause', () => {
    vi.useFakeTimers()
    show()

    fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'sup' } })
    fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'suppl' } })
    act(() => {
      vi.advanceTimersByTime(200)
    })
    expect(lastFilter().query).toBe('')

    act(() => {
      vi.advanceTimersByTime(100)
    })
    expect(lastFilter().query).toBe('suppl')
    expect(data.useMemories.mock.calls.some(([filter]) => filter.query === 'sup')).toBe(false)
  })

  it('narrows to Company memory, or to one Workspace, from the Layers card', () => {
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Show only Company memory' }))
    expect([lastFilter().layer, lastFilter().workspaceId]).toEqual(['company', undefined])

    fireEvent.click(screen.getByRole('button', { name: 'Show only Bakery' }))
    expect([lastFilter().layer, lastFilter().workspaceId]).toEqual([undefined, 2])
    expect(screen.getByRole('button', { name: 'Show only Bakery' }).getAttribute('aria-pressed')).toBe('true')

    fireEvent.click(screen.getByRole('button', { name: 'Show only Bakery' }))
    expect([lastFilter().layer, lastFilter().workspaceId]).toEqual([undefined, undefined])
  })

  it('shows real counts and no number it does not have', () => {
    const { container } = show()

    expect(screen.getByText('3 Memories')).toBeTruthy()
    expect(screen.getByText('2 new today')).toBeTruthy()
    expect(container.textContent ?? '').not.toMatch(/Private notes|conflict|AutoWiki|Vault|\$\d/i)
  })

  it("names each Workspace's Members and Readers as the sidebar names them", () => {
    show()

    const bakery = screen.getByRole('button', { name: 'Show only Bakery' }).closest('li') as HTMLElement

    expect(within(bakery).getByText('Frank')).toBeTruthy()
    expect(within(bakery).getByText('Teta can read it')).toBeTruthy()
    expect(within(screen.getByRole('button', { name: 'Show only Lending' }).closest('li') as HTMLElement).getByText('No Members yet')).toBeTruthy()
  })

  it('says the Brain is not reachable instead of showing zero', () => {
    const { container } = show(null, [], true)

    expect(screen.getByRole('status').textContent).toBe("The Brain can't be reached. Trying again…")
    expect(container.textContent ?? '').not.toMatch(/\d+ Memor|new today|Nothing in the Brain/)
    expect(screen.queryByRole('button', { name: 'Add a Memory' })).toBeNull()
  })

  // The review's finding: one failed refresh used to swap the whole screen out, closing an
  // open dialog and losing what the Owner had typed into it.
  it('keeps the screen and what the Owner is typing when the Brain drops out, and says so', () => {
    const view = show()

    fireEvent.click(screen.getByRole('button', { name: 'Add a Memory' }))
    fireEvent.change(screen.getByLabelText('What should your Company know?'), { target: { value: 'Half a sentence' } })

    given(reachable(), [REPORTS, SUPPLIER], true)
    view.rerender(<Brain />)

    expect((screen.getByLabelText('What should your Company know?') as HTMLTextAreaElement).value).toBe('Half a sentence')
    expect(screen.getByRole('status').textContent).toBe("The Brain can't be reached. Trying again…")
    expect(screen.getByText('The oven supplier is Kigali Steel')).toBeTruthy()
    expect(view.container.querySelector('[data-stale="true"]')).toBeTruthy()
  })

  it('does not say "nothing here" while the list is still on its way', () => {
    given(reachable(), [], false, true)
    const { container } = render(<Brain />)

    expect(container.textContent ?? '').not.toMatch(/Nothing here yet|Nothing in the Brain yet/)
  })

  it('says when an Agent only reports that the Owner said something', () => {
    show(reachable(), [memory({ id: 6, text: 'Delivery is on Thursday', ownerReported: true })])

    expect(within(row('Delivery is on Thursday')).getByText(/Frank says you said this/)).toBeTruthy()
    expect(within(row('Delivery is on Thursday')).queryByText('You said this')).toBeNull()
  })

  it('names an Agent the last attempt to connect failed for, even if it loaded the Brain before', () => {
    data.useAttachFailed.mockReturnValue(['frank'])
    show()

    expect(screen.getByText('Frank is not connected to the Brain yet.')).toBeTruthy()
  })

  it('says it is opening while nothing is known yet', () => {
    show(null, [], false)

    expect(screen.getByRole('status').textContent).toBe('Opening the Brain…')
  })

  it('explains how Memories arrive when there are none', () => {
    show(reachable({ company: 0, workspace: 0, newToday: 0, workspaces: [] }), [])

    expect(screen.getByText('Nothing in the Brain yet')).toBeTruthy()
    expect(screen.getByText(/when an Agent records something worth keeping, or when you add one yourself/)).toBeTruthy()
  })

  it('says so when a search finds nothing', () => {
    vi.useFakeTimers()
    show(reachable(), [])

    fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'zebra' } })
    act(() => {
      vi.advanceTimersByTime(300)
    })

    expect(screen.getByText('Nothing found for "zebra".')).toBeTruthy()
  })

  it('adds a Memory the Owner types, into the layer the Owner picks', async () => {
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Add a Memory' }))
    const dialog = screen.getByRole('dialog', { name: 'Add a Memory' })

    fireEvent.change(within(dialog).getByLabelText('What should your Company know?'), { target: { value: 'We close on Sundays' } })
    fireEvent.change(within(dialog).getByLabelText('Where it lives'), { target: { value: '2' } })
    fireEvent.click(within(dialog).getByRole('button', { name: 'Add' }))

    await waitFor(() => expect(api.add).toHaveBeenCalledWith({ text: 'We close on Sundays', layer: 'workspace', workspaceId: 2 }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(data.refreshMemories).toHaveBeenCalled()
    expect(data.refreshSummary).toHaveBeenCalled()
  })

  it('adds to Company memory unless the Owner picks a Workspace', async () => {
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Add a Memory' }))
    fireEvent.change(screen.getByLabelText('What should your Company know?'), { target: { value: 'We close on Sundays' } })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    await waitFor(() => expect(api.add).toHaveBeenCalledWith({ text: 'We close on Sundays', layer: 'company', workspaceId: null }))
  })

  it("shows the engine's sentence when a Memory is refused, and keeps the words", async () => {
    api.add.mockRejectedValue({ refusal: 'A Memory can be at most 2000 characters.' })
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Add a Memory' }))
    fireEvent.change(screen.getByLabelText('What should your Company know?'), { target: { value: 'Far too long' } })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe('A Memory can be at most 2000 characters.'))
    expect((screen.getByLabelText('What should your Company know?') as HTMLTextAreaElement).value).toBe('Far too long')
  })

  it('says it did not work when a change fails for another reason', async () => {
    api.add.mockRejectedValue(new Error('503'))
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Add a Memory' }))
    fireEvent.change(screen.getByLabelText('What should your Company know?'), { target: { value: 'We close on Sundays' } })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe("That didn't work. Try again."))
  })

  it('does not add an empty Memory', () => {
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Add a Memory' }))

    expect((screen.getByRole('button', { name: 'Add' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('corrects a Memory in place', async () => {
    show()

    fireEvent.click(within(row('The oven supplier is Kigali Steel')).getByRole('button', { name: 'Edit' }))
    const field = screen.getByLabelText('The corrected Memory') as HTMLTextAreaElement

    expect(field.value).toBe('The oven supplier is Kigali Steel')
    fireEvent.change(field, { target: { value: 'The oven supplier is Rwanda Steel' } })
    fireEvent.keyDown(field, { key: 'Enter' })

    await waitFor(() => expect(api.correct).toHaveBeenCalledWith(1, 'The oven supplier is Rwanda Steel'))
    await waitFor(() => expect(screen.queryByLabelText('The corrected Memory')).toBeNull())
    expect(data.refreshMemories).toHaveBeenCalled()
  })

  it('leaves a Memory as it was when the Owner presses Escape', () => {
    show()

    fireEvent.click(within(row('The oven supplier is Kigali Steel')).getByRole('button', { name: 'Edit' }))
    fireEvent.change(screen.getByLabelText('The corrected Memory'), { target: { value: 'Changed my mind' } })
    fireEvent.keyDown(screen.getByLabelText('The corrected Memory'), { key: 'Escape' })

    expect(api.correct).not.toHaveBeenCalled()
    expect(screen.getByText('The oven supplier is Kigali Steel')).toBeTruthy()
  })

  it('moves a Workspace Memory to Company memory', async () => {
    show()

    fireEvent.click(within(row('The oven supplier is Kigali Steel')).getByRole('button', { name: 'Move' }))
    expect(screen.queryByRole('button', { name: 'Move to Bakery' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Move to Company memory' }))

    await waitFor(() => expect(api.move).toHaveBeenCalledWith(1, { layer: 'company', workspaceId: null }))
    expect(data.refreshSummary).toHaveBeenCalled()
  })

  it('moves a Company Memory into a Workspace', async () => {
    show()

    fireEvent.click(within(row('Reports are one page at most')).getByRole('button', { name: 'Move' }))
    fireEvent.click(screen.getByRole('button', { name: 'Move to Lending' }))

    await waitFor(() => expect(api.move).toHaveBeenCalledWith(2, { layer: 'workspace', workspaceId: 3 }))
  })

  it('deletes only after the Owner confirms, and says it cannot be undone', async () => {
    show()

    fireEvent.click(within(row('The oven supplier is Kigali Steel')).getByRole('button', { name: 'Delete' }))
    const dialog = screen.getByRole('dialog', { name: 'Delete this Memory?' })

    expect(dialog.textContent).toContain('cannot be brought back')
    expect(dialog.textContent).toContain('The oven supplier is Kigali Steel')
    expect(api.remove).not.toHaveBeenCalled()

    fireEvent.click(within(dialog).getByRole('button', { name: 'Delete for good' }))

    await waitFor(() => expect(api.remove).toHaveBeenCalledWith(1))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(data.refreshMemories).toHaveBeenCalled()
  })

  it('keeps the Memory when the Owner backs out of deleting', () => {
    show()

    fireEvent.click(within(row('The oven supplier is Kigali Steel')).getByRole('button', { name: 'Delete' }))
    fireEvent.click(screen.getByRole('button', { name: 'Keep it' }))

    expect(api.remove).not.toHaveBeenCalled()
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('marks what the Owner said and what was corrected', () => {
    show(reachable(), [memory({ id: 5, text: 'Delivery is on Thursday', statedByOwner: true, editedAt: today(10, 0) })])

    const delivery = row('Delivery is on Thursday')

    expect(within(delivery).getByText('You said this')).toBeTruthy()
    expect(within(delivery).getByText(/corrected/)).toBeTruthy()
  })

  it('names an Agent that is not connected to the Brain', () => {
    show(reachable({ connected: { default: 'x', frank: 'x' } }))

    expect(screen.getByText('Teta is not connected to the Brain yet.')).toBeTruthy()
  })

  it('says nothing about connection when every Agent is connected', () => {
    const { container } = show()

    expect(container.textContent ?? '').not.toContain('not connected')
  })

  it('shows a noted problem with its time and none of its details', () => {
    const { container } = show(reachable({ problem: { at: today(14, 2), agent: 'frank', operation: 'record' } }))

    expect(screen.getByText('The Brain could not save something at 14:02.')).toBeTruthy()
    expect(container.textContent ?? '').not.toMatch(/record\b|OperationalError/)
  })

  // Brief 328: a row draws a Memory as a note does; an old row with a sign that cannot be seen shows it by its code.
  it('draws an old row with a hidden sign by its code, and keeps the joiner a Persian word needs', () => {
    show(reachable(), [
      memory({ id: 11, text: 'Never pay‮ without my yes' }),
      memory({ id: 12, text: 'می‌خواهم' }),
      memory({ id: 13, text: 'Final price \u{1f3f4}\u{e0068}\u{e0069}\u{e007f}' })
    ])

    expect(screen.getByText('Never pay[U+202E] without my yes')).toBeTruthy()
    expect(screen.getByText('می‌خواهم')).toBeTruthy()
    expect(screen.getByText('Final price \u{1f3f4}[U+E0068][U+E0069][U+E007F]')).toBeTruthy()
  })

  it('draws the Memory in the delete question as the row does', () => {
    show(reachable(), [memory({ id: 11, text: 'Never pay‮ without my yes' })])

    fireEvent.click(within(row('Never pay[U+202E] without my yes')).getByRole('button', { name: 'Delete' }))

    expect(screen.getByRole('dialog', { name: 'Delete this Memory?' }).textContent).toContain('Never pay[U+202E] without my yes')
  })

  it("shows a deleted Agent's Memories under the id it had", () => {
    show(reachable(), [memory({ id: 9, text: 'Left by someone who is gone', recordedBy: 'old-intern' })])

    expect(within(row('Left by someone who is gone')).getByText(/old-intern · /)).toBeTruthy()
  })

  it('opens the Workspace dialog for a new Workspace and for an existing one', () => {
    show()

    fireEvent.click(screen.getByRole('button', { name: 'New Workspace' }))
    expect(screen.getByRole('dialog', { name: 'New Workspace' })).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    fireEvent.click(screen.getByRole('button', { name: 'Edit Bakery' }))
    expect(screen.getByRole('dialog', { name: 'Edit Bakery' })).toBeTruthy()
  })

  it('never calls an Agent a bot or a profile', () => {
    const { container } = show()

    expect(container.textContent ?? '').not.toMatch(/\bbots?\b|\bprofiles?\b/i)
  })

  it('paints its own paper', () => {
    const { container } = show()

    expect((container.firstElementChild as HTMLElement).className).toContain('canvas-paper')
  })
})
