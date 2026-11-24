import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { ApprovalRequest } from '../books/api'

const NOW = new Date('2026-11-16T10:00:00Z').getTime()

const books = vi.hoisted(() => ({ useApprovals: vi.fn(), refresh: vi.fn() }))

const hermes = vi.hoisted(() => ({
  useAgents: vi.fn(),
  answerApproval: vi.fn(),
  openAgentChat: vi.fn()
}))

vi.mock('../books/useBooks', () => ({ useApprovals: books.useApprovals }))
vi.mock('../hermes', () => hermes)
vi.mock('../clock', () => ({ useNow: () => NOW }))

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
  hermes.answerApproval.mockResolvedValue(true)
  hermes.openAgentChat.mockResolvedValue(undefined)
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

  it('shows another request when the Owner picks it', () => {
    show()

    fireEvent.click(waitingList().getAllByRole('button')[1])

    expect(detail().getByRole('heading', { name: 'Teta wants to send this' })).toBeTruthy()
    expect(detail().getByText('httpbin.org')).toBeTruthy()
    expect(detail().getByText('curl -d hello https://httpbin.org/post')).toBeTruthy()
    expect(detail().queryByText('Subject')).toBeNull()
  })

  it('approves a request and takes it off the list', async () => {
    show()

    fireEvent.click(detail().getByRole('button', { name: 'Approve' }))

    await waitFor(() => expect(hermes.answerApproval).toHaveBeenCalledWith(MAIL, 'once'))
    await waitFor(() => expect(waitingList().getAllByRole('button')).toHaveLength(1))
    expect(books.refresh).toHaveBeenCalled()
    expect(detail().getByRole('heading', { name: 'Teta wants to send this' })).toBeTruthy()
  })

  it('declines a request and takes it off the list', async () => {
    show()

    fireEvent.click(detail().getByRole('button', { name: 'Decline' }))

    await waitFor(() => expect(hermes.answerApproval).toHaveBeenCalledWith(MAIL, 'deny'))
    await waitFor(() => expect(waitingList().getAllByRole('button')).toHaveLength(1))
  })

  it('cannot be answered twice while the first answer is on its way', () => {
    hermes.answerApproval.mockReturnValue(new Promise(() => {}))
    show()

    fireEvent.click(detail().getByRole('button', { name: 'Approve' }))

    expect((detail().getByRole('button', { name: 'Approve' }) as HTMLButtonElement).disabled).toBe(true)
    expect((detail().getByRole('button', { name: 'Decline' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('says so and offers the conversation when the answer does not take', async () => {
    hermes.answerApproval.mockResolvedValue(false)
    show()

    fireEvent.click(detail().getByRole('button', { name: 'Approve' }))

    expect(await detail().findByText("That didn't work. Open the conversation to answer there.")).toBeTruthy()
    expect(waitingList().getAllByRole('button')).toHaveLength(2)
    expect((detail().getByRole('button', { name: 'Approve' }) as HTMLButtonElement).disabled).toBe(false)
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

  it('is answered the same way as a send', async () => {
    show({ waiting: [FOUR[2]] })

    fireEvent.click(screen.getByRole('button', { name: 'Approve' }))

    await waitFor(() => expect(hermes.answerApproval).toHaveBeenCalledWith(FOUR[2], 'once'))
  })
})
