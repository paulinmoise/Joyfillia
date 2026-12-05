import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { ApprovalRequest } from '../books/api'
import type { Inbox as InboxData, InboxItem } from '../books/inbox'

const NOW = new Date('2026-11-16T10:00:00Z').getTime()

const books = vi.hoisted(() => ({
  useApprovals: vi.fn(),
  useInbox: vi.fn(),
  markRead: vi.fn(),
  refreshApprovals: vi.fn(),
  refreshInbox: vi.fn()
}))

const hermes = vi.hoisted(() => ({
  useAgents: vi.fn(),
  openAgentChat: vi.fn(),
  goTo: vi.fn(),
  missionPath: (id: number) => `/mission?id=${id}`
}))

/** Brief 282, slice 5: main's "Show the question" (electron/approval-window.ts bringForward). */
const showQuestion = vi.hoisted(() => vi.fn())

vi.mock('../books/useBooks', () => ({ useApprovals: books.useApprovals }))
// The rule for a note's address is the real one: only the calls and the hook are stood in for.
vi.mock('../books/inbox', async importOriginal => ({
  ...(await importOriginal<Record<string, unknown>>()),
  useInbox: books.useInbox,
  inboxApi: { markRead: books.markRead }
}))
vi.mock('../hermes', () => hermes)
vi.mock('../clock', () => ({ useNow: () => NOW }))

import { Inbox } from './Inbox'

const agent = (id: string, name: string, mascot: JoyAgent['mascot'] = 'frank', state: JoyAgent['state'] = 'idle'): JoyAgent => ({
  id,
  name,
  role: '',
  mascot,
  workspace: null,
  status: '',
  state,
  lastActive: '',
  chatSessionId: null
})

const STAFF = [agent('default', 'Stella', 'stella'), agent('frank', 'Frank'), agent('teta', 'Teta', 'teta', 'needs-owner')]

const MAIL: ApprovalRequest = {
  id: '7',
  callId: 't1',
  agentId: 'frank',
  sessionId: 's1',
  kind: 'email',
  summary: 'Email to anna@example.com: Quote for 40 boxes',
  to: 'anna@example.com',
  subject: 'Quote for 40 boxes',
  body: 'Dear Anna,\nhere is the quote.',
  command: 'agentmail inboxes:messages send --to anna@example.com',
  askedAt: '2026-11-16T09:56:00Z',
  outcome: null,
  decidedAt: null
}

const item = (over: Partial<InboxItem> & Pick<InboxItem, 'id' | 'kind' | 'line'>): InboxItem => ({
  at: '2026-11-16T09:56:00Z',
  agentId: '',
  ref: '',
  link: '',
  read: false,
  outcome: '',
  note: '',
  ...over
})

const REQUEST_ITEM = item({ id: 'request:7', kind: 'request', line: MAIL.summary, agentId: 'frank', ref: '7' })

const BUDGET_ITEM = item({
  id: 'budget:company',
  kind: 'budget',
  line: "Today's Company Budget of $10.00 is used up.",
  ref: 'company',
  at: '2026-11-16T09:00:00Z'
})

const WAITING_ITEM = item({ id: 'agent_waiting:teta', kind: 'agent_waiting', line: 'Teta is waiting for you.', agentId: 'teta', ref: 'teta', at: '2026-11-16T10:00:00Z' })
const MISSION_ITEM = item({ id: 'mission:12', kind: 'mission', line: 'Mission 12 is ready for your decision: Find a supplier', agentId: 'frank', ref: '12', at: '2026-11-16T08:00:00Z' })
const STOPPED_ITEM = item({ id: 'worker_stopped:12:3', kind: 'worker_stopped', line: 'Frank stopped on "Prices" in Mission 12.', agentId: 'frank', ref: '12:3', at: '2026-11-16T07:00:00Z' })

const NOTE_ITEM = item({
  id: 'note:3',
  kind: 'note',
  line: 'The Monday sales summary is ready',
  agentId: 'frank',
  ref: '3',
  link: '/brain',
  note: 'loop_result',
  at: '2026-11-16T09:40:00Z'
})

const KEY_NOTE = item({ id: 'note:4', kind: 'note', line: 'Your key does not answer', ref: '4', note: 'key', at: '2026-11-16T09:00:00Z' })

const APPROVED_ITEM = item({
  id: 'request:5',
  kind: 'request',
  line: 'Web request to httpbin.org',
  agentId: 'teta',
  ref: '5',
  outcome: 'approved',
  at: '2026-11-16T09:30:00Z'
})

const DECLINED_ITEM = item({ id: 'request:4', kind: 'request', line: 'Email to bob@example.com: Hello', agentId: 'frank', ref: '4', outcome: 'declined', at: '2026-11-16T09:20:00Z' })
const READ_NOTE = item({ id: 'note:2', kind: 'note', line: 'Mail signed out. Sign in again', ref: '2', note: 'app', read: true, at: '2026-11-16T08:00:00Z' })

function inboxOf(over: Partial<InboxData> = {}): InboxData {
  return {
    needsYou: { count: 2, items: [REQUEST_ITEM, BUDGET_ITEM] },
    forYourInfo: { count: 2, items: [NOTE_ITEM, KEY_NOTE] },
    done: { count: 3, items: [APPROVED_ITEM, DECLINED_ITEM, READ_NOTE] },
    unreadable: [],
    ...over
  }
}

function show(
  inbox: InboxData | null = inboxOf(),
  over: Partial<{ unreachable: boolean; waiting: ApprovalRequest[] }> = {}
) {
  books.useInbox.mockReturnValue({ inbox, unreachable: over.unreachable ?? false, refresh: books.refreshInbox })
  books.useApprovals.mockReturnValue({
    waiting: over.waiting ?? [MAIL],
    decided: [],
    known: true,
    unreachable: false,
    refresh: books.refreshApprovals
  })

  return render(<Inbox />)
}

const tab = (name: RegExp) => screen.getByRole('tab', { name })
const list = (name: string) => within(screen.getByRole('list', { name }))
const detail = (name: RegExp) => within(screen.getByRole('region', { name }))

beforeEach(() => {
  vi.clearAllMocks()
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  hermes.openAgentChat.mockResolvedValue(undefined)
  showQuestion.mockResolvedValue('shown')
  window.hermesDesktop = { ...(window.hermesDesktop ?? {}), showApprovalQuestion: showQuestion } as typeof window.hermesDesktop
  books.markRead.mockResolvedValue(undefined)
})

afterEach(cleanup)

describe('the Inbox', () => {
  it('opens on Needs you, with each section’s count, and the first item chosen', () => {
    show()

    expect(screen.getByRole('heading', { level: 1, name: 'Inbox' })).toBeTruthy()
    expect(tab(/^Needs you/).getAttribute('aria-selected')).toBe('true')
    expect(tab(/^Needs you/).textContent).toBe('Needs you2')
    expect(tab(/^For your info/).textContent).toBe('For your info2')
    // Done has no count: nothing there needs the Owner.
    expect(tab(/^Done/).textContent).toBe('Done')

    const cards = list('What needs you').getAllByRole('button')

    expect(cards.map(card => card.getAttribute('aria-pressed'))).toEqual(['true', 'false'])
    expect(cards[0].textContent).toContain(MAIL.summary)
    expect(cards[0].textContent).toContain('4 min')
    // The chosen request, in full, as on Approvals today.
    expect(detail(/wants to send this$/).getByText('anna@example.com')).toBeTruthy()
  })

  it('asks for the Agents the engine says wait for the Owner', () => {
    show()

    expect(books.useInbox).toHaveBeenCalledWith(['teta'])
  })

  // Brief 282, slice 5. Replaces "approves a request as Approvals does…", "declines a request as Approvals does" and
  // "keeps a request it cannot answer here, and says so": a request is answered only in Joyfillia's own window.
  it('a request is answered in Joyfillia\'s own window, as on Approvals: Show the question, no Approve or Decline', async () => {
    show()

    expect(detail(/wants to send this$/).getByText('Joyfillia asks you in its own window.')).toBeTruthy()
    expect(detail(/wants to send this$/).queryByRole('button', { name: 'Approve' })).toBeNull()
    fireEvent.click(detail(/wants to send this$/).getByRole('button', { name: 'Show the question' }))

    await waitFor(() => expect(showQuestion).toHaveBeenCalledTimes(1))
    expect(list('What needs you').getByText(MAIL.summary)).toBeTruthy()
  })

  it('keeps a request Joyfillia\'s own window does not have, and says so', async () => {
    showQuestion.mockResolvedValue('none')
    show()

    fireEvent.click(detail(/wants to send this$/).getByRole('button', { name: 'Show the question' }))

    expect(await screen.findByRole('alert')).toBeTruthy()
    expect(list('What needs you').getByText(MAIL.summary)).toBeTruthy()
  })

  it('shows another item when the Owner picks its card', () => {
    show()

    fireEvent.click(list('What needs you').getByText(BUDGET_ITEM.line))

    expect(screen.queryByRole('region', { name: /wants to send this$/ })).toBeNull()
    fireEvent.click(detail(/Budget of \$10\.00 is used up/).getByRole('button', { name: 'Change Budgets' }))
    expect(hermes.goTo).toHaveBeenCalledWith('/joybot-settings')
  })

  it('sends the Owner to an Agent that waits, and to a Mission that asks', () => {
    show(inboxOf({ needsYou: { count: 3, items: [WAITING_ITEM, MISSION_ITEM, STOPPED_ITEM] } }))

    fireEvent.click(detail(/^Teta is waiting/).getByRole('button', { name: 'Open conversation' }))
    expect(hermes.openAgentChat).toHaveBeenCalledWith('teta')

    fireEvent.click(list('What needs you').getByText(MISSION_ITEM.line))
    fireEvent.click(detail(/^Mission 12 is ready/).getByRole('button', { name: 'Open the Mission' }))
    expect(hermes.goTo).toHaveBeenLastCalledWith('/mission?id=12')

    fireEvent.click(list('What needs you').getByText(STOPPED_ITEM.line))
    fireEvent.click(detail(/stopped on/).getByRole('button', { name: 'Open the Mission' }))
    expect(hermes.goTo).toHaveBeenLastCalledWith('/mission?id=12')
  })

  it('does not show a request card whose full request it cannot find', () => {
    show(inboxOf(), { waiting: [] })

    // The engine's lists can be a moment apart: the card is shown, but not answered blind.
    fireEvent.click(list('What needs you').getByText(MAIL.summary))
    expect(screen.queryByRole('button', { name: 'Approve' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Show the question' })).toBeNull()
  })

  it('says plainly when a request is no longer waiting, and does not count it', () => {
    show(inboxOf(), { waiting: [] })

    fireEvent.click(list('What needs you').getByText(MAIL.summary))

    expect(detail(/Quote for 40 boxes/).getByText('This request is no longer waiting for you.')).toBeTruthy()
    expect(list('What needs you').getByText(/No longer waiting/)).toBeTruthy()
    // Two in Needs you, one of them gone: the tab counts one.
    expect(tab(/^Needs you/).textContent).toBe('Needs you1')
  })
})

describe('the request the Owner is reading', () => {
  const NEWER: ApprovalRequest = { ...MAIL, id: '9', callId: 't9', summary: 'Email to carl@example.com: Invoice', to: 'carl@example.com', askedAt: '2026-11-16T09:59:00Z' }
  const NEWER_ITEM = item({ id: 'request:9', kind: 'request', line: NEWER.summary, agentId: 'frank', ref: '9', at: NEWER.askedAt })
  const OLDER: ApprovalRequest = { ...MAIL, id: '3', callId: 't3', summary: 'Email to dora@example.com: Hello', to: 'dora@example.com', askedAt: '2026-11-16T09:00:00Z' }
  const OLDER_ITEM = item({ id: 'request:3', kind: 'request', line: OLDER.summary, agentId: 'frank', ref: '3', at: OLDER.askedAt })

  const needing = (...items: InboxItem[]) => inboxOf({ needsYou: { count: items.length, items } })

  it('is the oldest waiting request at first, as on Approvals', () => {
    show(needing(NEWER_ITEM, REQUEST_ITEM, BUDGET_ITEM), { waiting: [MAIL, NEWER] })

    expect(detail(/wants to send this$/).getByText('anna@example.com')).toBeTruthy()
  })

  // Brief 282, slice 5: was "…, and Approve answers the one shown"; nothing is answered here now.
  it('does not change when a newer request arrives', async () => {
    const view = show(needing(REQUEST_ITEM), { waiting: [MAIL] })

    books.useInbox.mockReturnValue({ inbox: needing(NEWER_ITEM, REQUEST_ITEM), unreachable: false, refresh: books.refreshInbox })
    books.useApprovals.mockReturnValue({ waiting: [NEWER, MAIL], decided: [], known: true, unreachable: false, refresh: books.refreshApprovals })
    view.rerender(<Inbox />)

    expect(detail(/wants to send this$/).getByText('anna@example.com')).toBeTruthy()
  })

  it('does not change when an older item arrives', () => {
    const view = show(needing(REQUEST_ITEM), { waiting: [MAIL] })

    books.useInbox.mockReturnValue({ inbox: needing(REQUEST_ITEM, OLDER_ITEM), unreachable: false, refresh: books.refreshInbox })
    books.useApprovals.mockReturnValue({ waiting: [MAIL, OLDER], decided: [], known: true, unreachable: false, refresh: books.refreshApprovals })
    view.rerender(<Inbox />)

    expect(detail(/wants to send this$/).getByText('anna@example.com')).toBeTruthy()
  })

  // Brief 282, slice 5: "answered" is now in Joyfillia's own window: the request leaves the engine's list.
  it('moves only when the Owner picks another, or the one shown is answered', async () => {
    const view = show(needing(NEWER_ITEM, REQUEST_ITEM), { waiting: [MAIL, NEWER] })

    fireEvent.click(list('What needs you').getByText(NEWER.summary))
    expect(detail(/wants to send this$/).getByText('carl@example.com')).toBeTruthy()

    books.useInbox.mockReturnValue({ inbox: needing(REQUEST_ITEM), unreachable: false, refresh: books.refreshInbox })
    books.useApprovals.mockReturnValue({ waiting: [MAIL], decided: [], known: true, unreachable: false, refresh: books.refreshApprovals })
    view.rerender(<Inbox />)
    await waitFor(() => expect(detail(/wants to send this$/).getByText('anna@example.com')).toBeTruthy())
  })
})

describe('For your info', () => {
  it('lists the notes, and a note is read where it points', async () => {
    show()

    fireEvent.click(tab(/^For your info/))

    expect(tab(/^For your info/).getAttribute('aria-selected')).toBe('true')
    expect(list('For your info').getAllByRole('button')).toHaveLength(2)

    fireEvent.click(detail(/Monday sales summary/).getByRole('button', { name: 'Read it' }))

    await waitFor(() => expect(books.markRead).toHaveBeenCalledWith('3'))
    expect(hermes.goTo).toHaveBeenCalledWith('/brain')
    await waitFor(() => expect(books.refreshInbox).toHaveBeenCalled())
  })

  it('marks a note read without going anywhere', async () => {
    show()

    fireEvent.click(tab(/^For your info/))
    fireEvent.click(list('For your info').getByText(KEY_NOTE.line))
    // A note with no address offers nothing to open.
    expect(screen.queryByRole('button', { name: 'Check it' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Mark as read' }))

    await waitFor(() => expect(books.markRead).toHaveBeenCalledWith('4'))
    expect(hermes.goTo).not.toHaveBeenCalled()
  })

  it('names a note about a trusted folder taken off as Skills, with nothing to open (brief 196)', async () => {
    const SKILLS_NOTE = item({
      id: 'note:7',
      kind: 'note',
      line: 'Skills in the folder of the Workspace "Cakes" will no longer be used by frank',
      agentId: 'frank',
      ref: '7',
      note: 'skills',
      at: '2026-11-16T09:10:00Z'
    })

    show(inboxOf({ forYourInfo: { count: 1, items: [SKILLS_NOTE] } }))
    fireEvent.click(tab(/^For your info/))

    expect(list('For your info').getAllByText(/Skills/).length).toBeGreaterThan(0)
    expect(screen.queryByRole('button', { name: 'Read it' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Mark as read' }))
    await waitFor(() => expect(books.markRead).toHaveBeenCalledWith('7'))
  })

  it('says so when a note could not be marked read', async () => {
    books.markRead.mockRejectedValue(new Error('no'))
    show()

    fireEvent.click(tab(/^For your info/))
    fireEvent.click(screen.getByRole('button', { name: 'Mark as read' }))

    expect(await screen.findByRole('alert')).toBeTruthy()
  })

  it('never follows an address that leaves the app', async () => {
    show(inboxOf({ forYourInfo: { count: 1, items: [{ ...NOTE_ITEM, link: '//evil.example/x' }] } }))

    fireEvent.click(tab(/^For your info/))

    expect(screen.queryByRole('button', { name: 'Read it' })).toBeNull()
  })
})

describe('Done', () => {
  it('lists what was answered and read, with a tick or a cross', () => {
    show()

    fireEvent.click(tab(/^Done/))

    const rows = list('What was done').getAllByRole('listitem')

    expect(rows).toHaveLength(3)
    expect(rows[0].textContent).toContain('Web request to httpbin.org')
    expect(rows[0].textContent).toContain('You approved it 30 min ago')
    expect(rows[1].textContent).toContain('You declined it 40 min ago')
    expect(rows[2].textContent).toContain('Read 2 h ago')
  })
})

describe('when the Inbox is not known', () => {
  it('says it is looking, and never shows an empty Inbox', () => {
    show(null)

    expect(screen.getByRole('status').textContent).toBe('Looking through your Inbox…')
    expect(screen.queryByRole('tab')).toBeNull()
  })

  it('says it cannot reach the Inbox', () => {
    show(null, { unreachable: true })

    expect(screen.getByRole('status').textContent).toBe("Can't reach your Inbox. Trying again…")
  })

  it('keeps what it showed, and says it may be old', () => {
    show(inboxOf(), { unreachable: true })

    expect(screen.getByText('This list may be out of date. Trying again…')).toBeTruthy()
    expect(list('What needs you').getByText(MAIL.summary)).toBeTruthy()
  })

  it('says when part of it could not be read', () => {
    show(inboxOf({ unreadable: ['budgets'] }))

    expect(screen.getByText(/could not be read just now/)).toBeTruthy()
  })

  it('says when a section is empty', () => {
    show(inboxOf({ needsYou: { count: 0, items: [] } }))

    expect(screen.getByText('Nothing is waiting for you.')).toBeTruthy()
  })
})
