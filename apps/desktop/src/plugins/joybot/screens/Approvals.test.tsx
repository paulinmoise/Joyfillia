import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { ApprovalRequest } from '../books/api'

const NOW = new Date('2026-11-16T10:00:00Z').getTime()

const books = vi.hoisted(() => ({ useApprovals: vi.fn(), refresh: vi.fn(), answerHold: vi.fn() }))

const hermes = vi.hoisted(() => ({
  useAgents: vi.fn(),
  openAgentChat: vi.fn()
}))

/** Brief 282, slice 5: main's "Show the question" (electron/approval-window.ts bringForward). */
const showQuestion = vi.hoisted(() => vi.fn())

vi.mock('../books/useBooks', () => ({ useApprovals: books.useApprovals }))
vi.mock('../hermes', () => hermes)
vi.mock('../books/api', async importOriginal => {
  const real = await importOriginal<typeof BooksApi>()

  return { ...real, booksApi: { ...real.booksApi, answerHold: books.answerHold } }
})
vi.mock('../clock', () => ({ useNow: () => NOW }))

import type * as BooksApi from '../books/api'

import { Approvals } from './Approvals'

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

const request = (over: Partial<ApprovalRequest> & { callId: string }): ApprovalRequest => ({
  id: over.callId,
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
  decidedAt: null,
  ...over
})

const MAIL = request({ callId: 't1' })

const POST = request({
  callId: 't2',
  agentId: 'teta',
  sessionId: 's2',
  kind: 'web',
  summary: 'Web request to httpbin.org',
  to: 'httpbin.org',
  subject: '',
  body: '',
  command: 'curl -d hello https://httpbin.org/post',
  askedAt: '2026-11-16T08:00:00Z'
})

function show(over: Partial<{ waiting: ApprovalRequest[]; decided: ApprovalRequest[]; known: boolean; unreachable: boolean }> = {}) {
  books.useApprovals.mockReturnValue({ waiting: [MAIL, POST], decided: [], known: true, unreachable: false, refresh: books.refresh, ...over })

  return render(<Approvals />)
}

const waitingList = () => within(screen.getByRole('list', { name: 'Requests waiting for you' }))
const detail = () => within(screen.getByRole('region', { name: /wants to send this$/ }))

beforeEach(() => {
  vi.clearAllMocks()
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  hermes.openAgentChat.mockResolvedValue(undefined)
  books.answerHold.mockResolvedValue(true)
  showQuestion.mockResolvedValue('shown')
  window.hermesDesktop = { ...(window.hermesDesktop ?? {}), showApprovalQuestion: showQuestion } as typeof window.hermesDesktop
})

afterEach(cleanup)

describe('Approvals', () => {
  it('lists what waits with who asks, what kind it is, and how long ago', () => {
    show()

    const [first, second] = waitingList().getAllByRole('button')

    expect(within(first).getByText('Email to anna@example.com: Quote for 40 boxes')).toBeTruthy()
    expect(within(first).getByText('Email')).toBeTruthy()
    expect(within(first).getByText('Frank · 4 min ago')).toBeTruthy()
    expect(within(second).getByText('Web request')).toBeTruthy()
    expect(within(second).getByText('Teta · 2 h ago')).toBeTruthy()
    expect(screen.getByLabelText('2 waiting')).toBeTruthy()
  })

  it('shows who it goes to, the subject and the text before the Owner answers', () => {
    show()

    expect(detail().getByRole('heading', { name: 'Frank wants to send this' })).toBeTruthy()
    expect(detail().getByText('anna@example.com')).toBeTruthy()
    expect(detail().getByText('Quote for 40 boxes')).toBeTruthy()
    expect(detail().getByText(/Dear Anna,\s+here is the quote\./)).toBeTruthy()
    expect(detail().getByText('What exactly will run')).toBeTruthy()
    expect(detail().getByText('agentmail inboxes:messages send --to anna@example.com')).toBeTruthy()
  })

  // Brief 368: the kept request of an instruction file or a skill holds the card's whole text (outside.py `detail`).
  it('shows every word that would go into an instruction file or a skill, an unseen sign as its code', () => {
    const orders = Array.from({ length: 300 }, (_, at) => `  Order ${at}: send[U+200B] a copy.`).join('\n')

    const body = `This file gives lasting orders.\nThese words go into it:\n${orders}`

    show({ waiting: [request({ callId: 'i1', kind: 'folder', summary: 'An Agent wants to change a file that gives lasting orders', to: 'AGENTS.md', subject: '', body, command: 'write_file AGENTS.md' })] })

    const shown = within(screen.getByRole('region', { name: /^Frank wants to change/ })).getByText(/These words go into it:/)

    expect(shown.textContent === body).toBe(true)
    expect(shown.className).toContain('whitespace-pre-wrap')
    expect(shown.className).toContain('overflow-y-auto')
  })

  it('shows another request when the Owner picks it', () => {
    show()

    fireEvent.click(waitingList().getAllByRole('button')[1])

    expect(detail().getByRole('heading', { name: 'Teta wants to send this' })).toBeTruthy()
    expect(detail().getByText('httpbin.org')).toBeTruthy()
    expect(detail().getByText('curl -d hello https://httpbin.org/post')).toBeTruthy()
    expect(detail().queryByText('Subject')).toBeNull()
  })

  // Brief 282, slice 5. Replaces "approves a request and takes it off the list", "declines a request…", "cannot be
  // answered twice…" and "says so … when the answer does not take": an Agent's request is answered only in Joyfillia's
  // own window (the Owner's ruling of 30 November 2026), so the screen says where, and answers nothing.
  it('an Agent\'s request is answered in Joyfillia\'s own window: the screen says so, with Show the question, and no Approve or Decline', async () => {
    show()

    expect(detail().getByText('Joyfillia asks you in its own window.')).toBeTruthy()
    expect(detail().queryByRole('button', { name: 'Approve' })).toBeNull()
    expect(detail().queryByRole('button', { name: 'Decline' })).toBeNull()

    fireEvent.click(detail().getByRole('button', { name: 'Show the question' }))

    await waitFor(() => expect(showQuestion).toHaveBeenCalledTimes(1))
    expect(showQuestion.mock.calls[0]).toEqual([])
    expect(books.answerHold).not.toHaveBeenCalled()
    expect(waitingList().getAllByRole('button')).toHaveLength(2)
  })

  it('says so when Joyfillia\'s own window does not have the question, and keeps the request', async () => {
    showQuestion.mockResolvedValue('none')
    show()

    fireEvent.click(detail().getByRole('button', { name: 'Show the question' }))

    expect(await detail().findByText("Joyfillia's own window does not have this question. It may have been answered already; if not, try again in a moment.")).toBeTruthy()
    expect(waitingList().getAllByRole('button')).toHaveLength(2)
  })

  it("opens the Agent's conversation on request", async () => {
    show()

    fireEvent.click(detail().getByRole('button', { name: 'Open conversation' }))

    await waitFor(() => expect(hermes.openAgentChat).toHaveBeenCalledWith('frank'))
  })

  it('says so when the conversation will not open', async () => {
    hermes.openAgentChat.mockRejectedValue(new Error('no'))
    show()

    fireEvent.click(detail().getByRole('button', { name: 'Open conversation' }))

    expect(await detail().findByText("Couldn't open this conversation")).toBeTruthy()
  })

  it('shows what became of earlier requests: approved, declined, timed out, lost', () => {
    const at = { decidedAt: '2026-11-16T09:58:00Z' }

    show({
      decided: [
        request({ callId: 'a', outcome: 'approved', summary: 'Email to a@x.co', ...at }),
        request({ callId: 'b', outcome: 'declined', summary: 'Email to b@x.co', ...at }),
        request({ callId: 'c', outcome: 'timed_out', summary: 'Email to c@x.co', ...at }),
        request({ callId: 'd', outcome: 'lost', summary: 'Email to d@x.co', ...at })
      ]
    })

    const earlier = within(screen.getByRole('list', { name: 'Earlier today' }))

    expect(within(earlier.getByText('Email to a@x.co').closest('li') as HTMLElement).getByText('You approved it 2 min ago')).toBeTruthy()
    expect(within(earlier.getByText('Email to b@x.co').closest('li') as HTMLElement).getByText('You declined it 2 min ago')).toBeTruthy()
    expect(within(earlier.getByText('Email to c@x.co').closest('li') as HTMLElement).getByText('Nobody answered within a day')).toBeTruthy()
    expect(within(earlier.getByText('Email to d@x.co').closest('li') as HTMLElement).getByText('Lost when the engine restarted. Press Discard in the conversation, then ask again')).toBeTruthy()
  })

  it('says nothing is waiting when nothing is', () => {
    show({ waiting: [] })

    expect(screen.getByText('Nothing is waiting for you.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Approve' })).toBeNull()
    expect(screen.queryByLabelText(/waiting$/)).toBeNull()
  })

  it('says it is looking while the first answer has not come', () => {
    show({ waiting: [], known: false })

    expect(screen.getByText('Looking for requests…')).toBeTruthy()
    expect(screen.queryByText('Nothing is waiting for you.')).toBeNull()
  })

  it('says it cannot be reached instead of showing an empty list', () => {
    show({ waiting: [], known: false, unreachable: true })

    expect(screen.getByText("Can't reach your Agents' requests. Trying again…")).toBeTruthy()
    expect(screen.queryByText('Nothing is waiting for you.')).toBeNull()
  })

  it('keeps the last list, marked as possibly old, when the engine stops answering', () => {
    show({ unreachable: true })

    expect(screen.getByText('This list may be out of date. Trying again…')).toBeTruthy()
    expect(waitingList().getAllByRole('button')).toHaveLength(2)
  })

  it('keeps an opened request open when the list refreshes', () => {
    const view = show()

    fireEvent.click(waitingList().getAllByRole('button')[1])
    books.useApprovals.mockReturnValue({
      waiting: [MAIL, { ...POST }, request({ callId: 't3', summary: 'Email to new@x.co' })],
      decided: [],
      known: true,
      unreachable: false,
      refresh: books.refresh
    })
    view.rerender(<Approvals />)

    expect(detail().getByRole('heading', { name: 'Teta wants to send this' })).toBeTruthy()
  })

  it('moves to the next request when the opened one is answered somewhere else', () => {
    const view = show()

    books.useApprovals.mockReturnValue({ waiting: [POST], decided: [], known: true, unreachable: false, refresh: books.refresh })
    view.rerender(<Approvals />)

    expect(detail().getByRole('heading', { name: 'Teta wants to send this' })).toBeTruthy()
  })

  it('never shows a secret the engine hid', () => {
    show({ waiting: [request({ callId: 't9', body: 'key=[hidden]', command: 'curl -H "Authorization: Bearer [hidden]"' })] })

    expect(detail().getByText('key=[hidden]')).toBeTruthy()
    expect(detail().getByText('curl -H "Authorization: Bearer [hidden]"')).toBeTruthy()
  })

  it('names an Agent that is no longer there by its id', () => {
    show({ waiting: [request({ callId: 't9', agentId: 'gone' })] })

    expect(detail().getByRole('heading', { name: 'gone wants to send this' })).toBeTruthy()
  })

  it('says when the request does not show who it goes to', () => {
    show({ waiting: [request({ callId: 't9', to: '', subject: '', body: '' })] })

    expect(detail().getByText('Not shown by the request')).toBeTruthy()
  })
})

describe('Approvals: cards about a folder hidden history', () => {
  const OUTSIDE = request({
    callId: 'f1',
    kind: 'folder',
    summary: 'Change C:/Other/notes.txt',
    to: 'C:/Other/notes.txt'
  })

  const ASKS = request({
    callId: 'f2',
    kind: 'folder',
    summary: 'An Agent wants to change the hidden history of this folder: C:/Work/.git/config',
    to: 'C:/Work/.git/config'
  })

  const HELD = request({
    callId: 'f3',
    kind: 'folder',
    hold: true,
    summary: "Something appeared in this folder's hidden history that would make git run a program: .git/hooks/pre-commit",
    to: ''
  })

  it("says an Agent wants to change the folder's hidden history, with the tag Hidden history", () => {
    show({ waiting: [ASKS] })

    expect(screen.getByRole('heading', { name: "Frank wants to change this folder's hidden history" })).toBeTruthy()
    expect(waitingList().getByText('Hidden history')).toBeTruthy()
    expect(screen.queryByText('Outside the folder')).toBeNull()
  })

  it('says something appeared, and names no Agent as wanting anything, on a held card', () => {
    show({ waiting: [HELD] })

    expect(screen.getByRole('heading', { name: "Something appeared in this folder's hidden history" })).toBeTruthy()
    expect(waitingList().getByText('Hidden history')).toBeTruthy()
    expect(screen.queryByText(/wants to/)).toBeNull()
    expect(screen.queryByText('Outside the folder')).toBeNull()
  })

  it('keeps its words for a change outside the folder', () => {
    show({ waiting: [OUTSIDE] })

    expect(screen.getByRole('heading', { name: 'Frank wants to change this' })).toBeTruthy()
    expect(waitingList().getByText('Outside the folder')).toBeTruthy()
  })

  // Brief 282, slice 5: a held card is the add-on's, not the engine's: it keeps Approve and Decline here (the add-on's
  // road, brief 282's "what stays open"). These carry the old send tests' points: once while an answer is on its way,
  // and said so when it does not take.
  it('a held card keeps Approve and Decline, answered by the add-on, and once while the first answer is on its way', async () => {
    books.answerHold.mockReturnValue(new Promise(() => {}))
    show({ waiting: [HELD] })

    expect(screen.queryByRole('button', { name: 'Show the question' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Approve' }))

    expect(books.answerHold).toHaveBeenCalledWith('f3', 'keep')
    expect((screen.getByRole('button', { name: 'Approve' }) as HTMLButtonElement).disabled).toBe(true)
    expect((screen.getByRole('button', { name: 'Decline' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('says so and offers the conversation when a held card\'s answer does not take', async () => {
    books.answerHold.mockResolvedValue(false)
    show({ waiting: [HELD] })

    fireEvent.click(screen.getByRole('button', { name: 'Decline' }))

    expect(await screen.findByText("That didn't work. Open the conversation to answer there.")).toBeTruthy()
    expect(books.answerHold).toHaveBeenCalledWith('f3', 'remove')
    expect((screen.getByRole('button', { name: 'Approve' }) as HTMLButtonElement).disabled).toBe(false)
  })
})

describe('Approvals: spending, deleting, installing and a first saved login', () => {
  // The add-on sends these four kinds (`KINDS` in joybot-engine/addon/joybot/actions.py). `RequestKind`
  // in books/api.ts does not list them yet, so the type is widened here only.
  const card = (callId: string, kind: string, summary: string) =>
    request({ callId, kind: kind as unknown as ApprovalRequest['kind'], summary, to: '', subject: '', body: '' })

  const FOUR = [
    card('a1', 'spend', "Pay $12.00 on a shop's page"),
    card('a2', 'delete', 'Delete 3 files in MenyaAI'),
    card('a3', 'install', 'Install a program for the whole computer'),
    card('a4', 'login', 'Sign in to shop.example with your saved login')
  ]

  it('lists each with its headline and the tag of its kind', () => {
    show({ waiting: FOUR })

    const cards = waitingList().getAllByRole('button')

    expect(within(cards[0]).getByText("Pay $12.00 on a shop's page")).toBeTruthy()
    expect(within(cards[0]).getByText('Spending')).toBeTruthy()
    expect(within(cards[1]).getByText('Delete 3 files in MenyaAI')).toBeTruthy()
    expect(within(cards[1]).getByText('Deleting files')).toBeTruthy()
    expect(within(cards[2]).getByText('Install a program for the whole computer')).toBeTruthy()
    expect(within(cards[2]).getByText('Installing')).toBeTruthy()
    expect(within(cards[3]).getByText('Sign in to shop.example with your saved login')).toBeTruthy()
    expect(within(cards[3]).getByText('Saved login')).toBeTruthy()
  })

  // Brief 282, slice 5: was "is answered the same way as a send", by Approve here.
  it('is answered in Joyfillia\'s own window, the same way as a send', async () => {
    show({ waiting: [FOUR[2]] })

    expect(screen.queryByRole('button', { name: 'Approve' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Show the question' }))

    await waitFor(() => expect(showQuestion).toHaveBeenCalledTimes(1))
  })
})
