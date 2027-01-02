import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { ApprovalRequest, Spend } from '../books/api'
import type { MissionLine, MissionState } from '../missions/api'

const hermes = vi.hoisted(() => ({
  useAgents: vi.fn(),
  openAgentChat: vi.fn(),
  openHireAgent: vi.fn(),
  sendToChiefOfStaff: vi.fn(),
  goTo: vi.fn(),
  missionPath: (id: number) => `/mission?id=${id}`
}))

const books = vi.hoisted(() => ({ useApprovals: vi.fn(), useSpend: vi.fn(), refresh: vi.fn(), answerHold: vi.fn() }))
/** Brief 282, slice 5: main's "Show the question" (electron/approval-window.ts bringForward). */
const showQuestion = vi.hoisted(() => vi.fn())
const missionsHook = vi.hoisted(() => ({ useMissions: vi.fn(), refresh: vi.fn() }))

const register = vi.hoisted(() => ({
  useWorkspaces: vi.fn((): { id: number; name: string; memberIds: string[]; readerIds: string[]; memoryCount: number }[] => [])
}))

const names = vi.hoisted(() => ({ useCompany: vi.fn((): null | { name: string; owner: string; ownerEmail: string } => null) }))
const place = vi.hoisted(() => ({ setPlace: vi.fn(), showPlace: vi.fn() }))
/** Brief 372: what waits in the Brain (brain/useWaiting.ts). */
const inBrain = vi.hoisted(() => ({ useBrainWaiting: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../books/useBooks', () => books)
vi.mock('../books/api', async importOriginal => {
  const real = await importOriginal<typeof BooksApi>()

  return { ...real, booksApi: { ...real.booksApi, answerHold: books.answerHold } }
})
vi.mock('../missions/useMissions', () => missionsHook)
vi.mock('../brain/useBrain', () => register)
vi.mock('../brain/useWaiting', () => inBrain)
vi.mock('../staff/useCompany', () => names)
vi.mock('../shell/place', () => place)
vi.mock('./NewWorkspaceDialog', () => ({
  NewWorkspaceDialog: ({ onClose }: { onClose: () => void }) => (
    <div data-testid="workspace-dialog">
      <button onClick={onClose} type="button">
        close the workspace dialog
      </button>
    </div>
  )
}))
vi.mock('./NewMissionDialog', () => ({
  NewMissionDialog: ({ onClose }: { onClose: () => void }) => (
    <div role="dialog">
      <button onClick={onClose} type="button">
        close the dialog
      </button>
    </div>
  )
}))

import type * as BooksApi from '../books/api'

import { Home } from './Home'

const agent = (over: Partial<JoyAgent> & { id: string }): JoyAgent => ({
  name: over.id,
  role: '',
  mascot: 'frank',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null,
  ...over
})

const STAFF: JoyAgent[] = [
  agent({ id: 'default', name: 'Stella', mascot: 'stella' }),
  agent({ id: 'frank', name: 'Frank', state: 'working', status: 'Reading seller pages' }),
  agent({ id: 'teta', name: 'Teta', state: 'needs-owner', status: 'May I send the report?' })
]

const request = (over: Partial<ApprovalRequest> & { callId: string }): ApprovalRequest => ({
  id: over.callId,
  agentId: 'teta',
  sessionId: 's1',
  kind: 'email',
  summary: 'Email to anna@example.com: Quote for 40 boxes',
  to: 'anna@example.com',
  subject: 'Quote for 40 boxes',
  body: 'Dear Anna',
  command: 'agentmail send',
  askedAt: '2026-11-16T09:56:00Z',
  outcome: null,
  decidedAt: null,
  ...over
})

const spend = (over: Partial<Spend> = {}): Spend => ({
  company: 0.42,
  byAgent: { frank: 0.42 },
  unpricedCalls: 0,
  unpricedModels: [],
  unpricedByAgent: {},
  onPlanCalls: 0,
  onPlanByAgent: {},
  budgets: { companyPerDay: 2, agentPerDay: 1 },
  reached: null,
  pausedAgents: [],
  ...over
})

const requests = (waiting: ApprovalRequest[]) =>
  books.useApprovals.mockReturnValue({ waiting, decided: [], known: true, unreachable: false, refresh: books.refresh })

const spent = (current: null | Spend) => books.useSpend.mockReturnValue({ spend: current, unreachable: false, refresh: books.refresh })

const field = () => screen.getByRole('textbox')

const mission = (id: number, state: MissionState, over: Partial<MissionLine> = {}, planRefusals = 0): MissionLine => ({
  mission: {
    id,
    sentence: `Sentence of Mission ${id}`,
    workspaceId: 1,
    lead: 'default',
    model: '',
    state,
    finishLine: '',
    reviewer: 'teta',
    startedAt: '2026-11-17T09:00:00Z',
    plannedAt: null,
    endedAt: null,
    ownersCall: null,
    planRefusal: '',
    planRefusals,
    round: 1
  },
  board: true,
  waitingReason: null,
  tasksTotal: 3,
  tasksDone: 2,
  working: [],
  reviewer: 'teta',
  ...over
})

const listed = (lines: MissionLine[], over: Record<string, unknown> = {}) =>
  missionsHook.useMissions.mockReturnValue({ lines, known: true, board: true, unreachable: false, refresh: missionsHook.refresh, ...over })

const missionsCard = () => screen.getByRole('heading', { name: 'Missions' }).closest('section') as HTMLElement

beforeEach(() => {
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  hermes.openAgentChat.mockResolvedValue(undefined)
  hermes.sendToChiefOfStaff.mockResolvedValue(undefined)
  books.answerHold.mockResolvedValue(true)
  showQuestion.mockResolvedValue('shown')
  window.hermesDesktop = { ...(window.hermesDesktop ?? {}), showApprovalQuestion: showQuestion } as typeof window.hermesDesktop
  requests([])
  spent(null)
  listed([])
  register.useWorkspaces.mockReturnValue([])
  names.useCompany.mockReturnValue(null)
  inBrain.useBrainWaiting.mockReturnValue({ count: 0 })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('Home', () => {
  // Brief 403: in a narrow window the three columns ran into each other.
  it('stands its three columns one under the other when the page has no room for them, "Needs you" first', () => {
    const { container } = render(<Home />)
    const row = screen.getByRole('heading', { name: 'Needs you' }).closest('section')!.parentElement!.parentElement!

    expect([...row.querySelectorAll('h2')].map(heading => heading.textContent)).toEqual(['Needs you', 'Workspaces', 'Missions'])
    // Measured on the page's own width: one column until there is room for three, then a row.
    expect((container.firstElementChild as HTMLElement).classList.contains('@container')).toBe(true)
    expect(row.classList.contains('flex-col')).toBe(true)
    expect(row.classList.contains('@[760px]:flex-row')).toBe(true)
  })

  it('greets the Owner and sums up the day', () => {
    render(<Home />)

    expect(screen.getByRole('heading', { level: 1 }).textContent).toMatch(/^Good (morning|afternoon|evening)\.$/)
    expect(screen.getByText('One thing needs you. Everything else is moving.')).toBeTruthy()
  })

  it('greets the Owner by name once it is known', () => {
    names.useCompany.mockReturnValue({ name: 'Moses & Co.', owner: 'Moses', ownerEmail: '' })
    render(<Home />)

    expect(screen.getByRole('heading', { level: 1 }).textContent).toMatch(/^Good (morning|afternoon|evening), Moses\.$/)
  })

  it('shows the date and the spending nowhere on the page: the bar and the list have them', () => {
    spent(spend())
    const { container } = render(<Home />)

    expect(container.textContent ?? '').not.toMatch(/\$0\.42 of/)
    expect(container.textContent ?? '').not.toMatch(/(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day \d/)
  })

  it('lists each Agent waiting for the Owner with a way to answer it', () => {
    render(<Home />)

    expect(screen.getByText('Teta is waiting for you')).toBeTruthy()
    expect(screen.getByText('May I send the report?')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Open conversation' }))
    expect(hermes.openAgentChat).toHaveBeenCalledWith('teta')
  })

  it('says so on the card when a waiting conversation will not open', async () => {
    hermes.openAgentChat.mockRejectedValue(new Error('engine said no'))
    render(<Home />)

    fireEvent.click(screen.getByRole('button', { name: 'Open conversation' }))

    await waitFor(() => expect(screen.getByText("Couldn't open this conversation")).toBeTruthy())
  })

  it('paints its own paper, so it stays readable whatever skin the rest of the app is in', () => {
    const { container } = render(<Home />)

    expect((container.firstElementChild as HTMLElement).className).toContain('canvas-paper')
  })

  it('says so when nothing is waiting', () => {
    hermes.useAgents.mockReturnValue({ agents: [STAFF[0], STAFF[1]], reach: 'ready' })
    render(<Home />)

    expect(screen.getByText('Nothing is waiting for you.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Open conversation' })).toBeNull()
  })

  it('says so when there is no Mission yet, and offers to start one', () => {
    render(<Home />)

    expect(missionsCard().textContent).toContain('No Missions yet.')
    expect(within(missionsCard()).getByRole('button', { name: 'New Mission' })).toBeTruthy()
  })

  it('lists each Mission in one line, and opens its page', () => {
    listed([
      mission(4, 'working', { working: ['frank'] }),
      mission(3, 'in_review'),
      mission(2, 'working', { waitingReason: 'budget' }),
      mission(1, 'stopped')
    ])
    render(<Home />)

    const rows = within(missionsCard()).getAllByRole('button', { name: /^Open Mission/ })

    // Each line carries the Mission's number: two Missions can have the same sentence.
    expect(rows.map(row => row.textContent)).toEqual([
      'Sentence of Mission 4Mission 4 · 2 of 3 Tasks done · Frank is working',
      'Sentence of Mission 3Mission 3 · In Review with Teta',
      'Sentence of Mission 2Mission 2 · Waiting for a Budget',
      'Sentence of Mission 1Mission 1 · Stopped'
    ])
    fireEvent.click(rows[1])

    expect(hermes.goTo).toHaveBeenCalledWith('/mission?id=3')
  })

  it('never shows a Mission as working when one of its Tasks failed', () => {
    listed([mission(5, 'failed', { working: ['frank'] })])
    render(<Home />)

    const row = within(missionsCard()).getByRole('button', { name: 'Open Mission 5' })

    // The "!" is the mark of something that waits on the Owner. No Agent's colour is on the row.
    expect(row.textContent).toBe('Sentence of Mission 5Mission 5 · A Task failed!')
    expect(row.querySelector('[class*="bg-agent-"]')).toBeNull()
  })

  it("counts a Mission that is the Owner's to decide, or cannot go on, among what needs the Owner", () => {
    hermes.useAgents.mockReturnValue({ agents: STAFF.slice(0, 2), reach: 'ready' })
    listed([mission(3, 'for_owner'), mission(2, 'failed'), mission(1, 'planning', {}, 5), mission(6, 'working')])
    render(<Home />)

    const needs = screen.getByRole('heading', { name: 'Needs you' }).closest('section') as HTMLElement

    expect(screen.getByText('3 things need you. Everything else is moving.')).toBeTruthy()
    expect(within(needs).getByText('Mission 3 is yours to decide')).toBeTruthy()
    expect(within(needs).getByText('Mission 2 cannot go on: a Task failed')).toBeTruthy()
    expect(within(needs).getByText('Mission 1 could not be planned')).toBeTruthy()
    expect(within(needs).queryByText(/Mission 6/)).toBeNull()
    fireEvent.click(within(needs).getAllByRole('button', { name: 'Open the Mission' })[0])

    expect(hermes.goTo).toHaveBeenCalledWith('/mission?id=3')
  })

  it('lists a Mission that has had no Plan for five minutes among what needs the Owner', () => {
    hermes.useAgents.mockReturnValue({ agents: STAFF.slice(0, 2), reach: 'ready' })
    const unplanned = mission(8, 'planning')

    // Stated long before these tests run: the screen reads the real clock.
    unplanned.mission.startedAt = '2020-01-01T00:00:00Z'
    listed([unplanned, mission(9, 'working')])
    render(<Home />)

    const needs = screen.getByRole('heading', { name: 'Needs you' }).closest('section') as HTMLElement

    expect(within(needs).getByText('Mission 8 has no Plan yet')).toBeTruthy()
    // In the list it carries the "!" of everything that waits on the Owner.
    expect(within(missionsCard()).getByRole('button', { name: 'Open Mission 8' }).textContent).toBe('Sentence of Mission 8Mission 8 · No Plan yet!')
  })

  it('shows no list at all until Missions are known, and says so when they cannot be read', () => {
    listed([], { known: false })
    render(<Home />)
    expect(missionsCard().textContent).not.toContain('No Missions yet.')
    cleanup()

    listed([], { known: false, unreachable: true })
    render(<Home />)

    expect(missionsCard().textContent).toContain('Missions cannot be read right now.')
  })

  it('keeps the list on screen and says it may be old when the engine or the task board stops answering', () => {
    listed([mission(3, 'in_review', { board: false })], { board: false })
    render(<Home />)

    expect(missionsCard().textContent).toContain('The task board cannot be reached.')
    expect(within(missionsCard()).getByRole('button', { name: 'Open Mission 3' }).textContent).toContain('In Review with Teta (as last seen)')
    cleanup()

    listed([mission(3, 'in_review')], { unreachable: true })
    render(<Home />)

    expect(missionsCard().textContent).toContain('The engine is not answering.')
  })

  it('opens the dialog that starts a Mission, and reads the list again when it closes', () => {
    render(<Home />)
    expect(screen.queryByRole('dialog')).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'New Mission' }))
    expect(screen.getByRole('dialog')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'close the dialog' }))

    expect(screen.queryByRole('dialog')).toBeNull()
    expect(missionsHook.refresh).toHaveBeenCalled()
  })

  it('still sends what is typed in the box to the Chief of Staff as a message, not as a Mission', async () => {
    render(<Home />)
    fireEvent.change(field(), { target: { value: 'What did Frank find?' } })
    fireEvent.submit(field().closest('form')!)

    await waitFor(() => expect(hermes.sendToChiefOfStaff).toHaveBeenCalledWith('What did Frank find?'))
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('says so when there is no Workspace yet', () => {
    render(<Home />)

    expect(screen.getByText('No Workspaces yet.')).toBeTruthy()
  })

  it('lists each Workspace with its Agents, the one that waits, and what it spent today', () => {
    register.useWorkspaces.mockReturnValue([
      { id: 1, name: 'MenyaAI', memberIds: ['frank', 'teta'], readerIds: [], memoryCount: 0 },
      { id: 2, name: 'Bakery', memberIds: [], readerIds: [], memoryCount: 0 }
    ])
    spent(spend({ byAgent: { frank: 0.42, teta: 1.42 } }))
    render(<Home />)

    const menya = screen.getByRole('button', { name: 'Show MenyaAI in the list' })

    expect(menya.textContent).toContain('2 Agents')
    expect(menya.textContent).toContain('Teta waits for you')
    expect(within(menya).getByLabelText('$1.84 spent today')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Show Bakery in the list' }).textContent).toContain('No Agents yet')

    fireEvent.click(menya)
    expect(place.showPlace).toHaveBeenCalledWith(1)
  })

  it('offers to make a new Workspace from its card', () => {
    render(<Home />)

    fireEvent.click(screen.getByRole('button', { name: 'New Workspace' }))
    expect(screen.getByTestId('workspace-dialog')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'close the workspace dialog' }))
    expect(screen.queryByTestId('workspace-dialog')).toBeNull()
  })

  it('shows no amount for a Workspace while spending is not known', () => {
    register.useWorkspaces.mockReturnValue([{ id: 1, name: 'MenyaAI', memberIds: ['frank'], readerIds: [], memoryCount: 0 }])
    render(<Home />)

    expect(screen.getByRole('button', { name: 'Show MenyaAI in the list' }).textContent).not.toMatch(/\$/)
  })

  it('puts the first words of a start in the box, for the Owner to finish', () => {
    render(<Home />)

    fireEvent.click(screen.getByRole('button', { name: 'Research an idea' }))
    expect((field() as HTMLInputElement).value).toBe('Research this idea for me: ')

    fireEvent.click(screen.getByRole('button', { name: 'Build a page' }))
    expect((field() as HTMLInputElement).value).toBe('Build a page for ')
    expect(hermes.sendToChiefOfStaff).not.toHaveBeenCalled()
  })

  it('offers to hire an Agent under the box', () => {
    render(<Home />)

    fireEvent.click(screen.getByRole('button', { name: 'Hire an Agent' }))
    expect(hermes.openHireAgent).toHaveBeenCalled()
  })

  it('says which Budget is used up and offers to change it', () => {
    spent(spend({ company: 2.03, reached: { which: 'company', budget: 2, spent: 2.03 }, pausedAgents: ['default', 'frank', 'teta'] }))
    render(<Home />)

    expect(screen.getByText("Today's Company Budget is used up.")).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Change Budgets' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/joybot-settings')
  })

  it('names the Agent that used up its own Budget', () => {
    spent(spend({ pausedAgents: ['frank'] }))
    render(<Home />)

    expect(screen.getByText("Frank has used up today's Budget.")).toBeTruthy()
    expect(screen.getByText('Two things need you. Everything else is moving.')).toBeTruthy()
  })

  it('lists each waiting request once, by what it asks', () => {
    requests([request({ callId: 't1' }), request({ callId: 't2', agentId: 'frank', summary: 'Web request to httpbin.org', kind: 'web' })])
    render(<Home />)

    expect(screen.getAllByText('Email to anna@example.com: Quote for 40 boxes')).toHaveLength(1)
    expect(screen.getByText('Web request to httpbin.org')).toBeTruthy()
    expect(screen.getByText('Teta wants to send this')).toBeTruthy()
    expect(screen.getByText('Frank wants to send this')).toBeTruthy()
    expect(screen.getAllByRole('button', { name: 'Show the question' })).toHaveLength(2)
  })

  it('does not list an Agent twice for the request already shown', () => {
    requests([request({ callId: 't1' })])
    render(<Home />)

    expect(screen.queryByText('Teta is waiting for you')).toBeNull()
    expect(screen.getByText('One thing needs you. Everything else is moving.')).toBeTruthy()
  })

  it('still lists an Agent that waits for something other than a listed request', () => {
    requests([request({ callId: 't1', agentId: 'frank' })])
    render(<Home />)

    expect(screen.getByText('Teta is waiting for you')).toBeTruthy()
    expect(screen.getByText('Two things need you. Everything else is moving.')).toBeTruthy()
  })

  // Brief 282, slice 5. Replaces "approves a request from the card and takes it off", "declines a request from the
  // card" and "sends the Owner to the Approvals screen … when an answer does not take": an Agent's request is answered
  // only in Joyfillia's own window. The card says so; reading it in full is still one press away.
  it('a request on Home is answered in Joyfillia\'s own window: Show the question, no Approve or Decline', async () => {
    requests([request({ callId: 't1' })])
    render(<Home />)

    expect(screen.getByText('Joyfillia asks you in its own window.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Approve' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Decline' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Show the question' }))

    await waitFor(() => expect(showQuestion).toHaveBeenCalledTimes(1))
    expect(screen.getByText('Email to anna@example.com: Quote for 40 boxes')).toBeTruthy()
  })

  it('sends the Owner to the Approvals screen to read a request in full, and says when Joyfillia\'s own window does not have it', async () => {
    showQuestion.mockResolvedValue('none')
    requests([request({ callId: 't1' })])
    render(<Home />)

    fireEvent.click(screen.getByRole('button', { name: 'Show the question' }))

    expect(await screen.findByText("Joyfillia's own window does not have this question. It may have been answered already; if not, try again in a moment.")).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Read it first' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/approvals')
  })

  it('never shows $0.00 when what was spent could not be priced, and says no Budget counts it', () => {
    spent(spend({ company: 0, byAgent: {}, unpricedCalls: 3, unpricedModels: ['x/unknown'], unpricedByAgent: { frank: 3 } }))
    requests([])
    render(<Home />)

    expect(screen.queryByText(/\$0\.00/)).toBeNull()
    expect(screen.getByText('3 calls today have no known price, so no Budget counts them.')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Change Budgets' })).toBeTruthy()
  })

  // Brief 282, slice 5: was about two engine requests sharing a tool call's id; only held cards are answered here now,
  // and the point is the same: the one pressed, by its own number, is the one answered.
  it('lists two held cards whose tool calls share an id, and answers the one that was pressed', async () => {
    const first = request({ id: '1', callId: 'call_0', hold: true, kind: 'folder', summary: 'Something appeared in a.example\'s hidden history' })
    const second = request({ id: '2', callId: 'call_0', hold: true, kind: 'folder', sessionId: 's2', agentId: 'frank', summary: 'Something appeared in b.example\'s hidden history' })
    requests([first, second])
    render(<Home />)

    expect(screen.getByText("Something appeared in a.example's hidden history")).toBeTruthy()
    fireEvent.click(screen.getAllByRole('button', { name: 'Approve' })[1])

    await waitFor(() => expect(screen.queryByText("Something appeared in b.example's hidden history")).toBeNull())
    expect(books.answerHold).toHaveBeenCalledWith('2', 'keep')
    expect(screen.getByText("Something appeared in a.example's hidden history")).toBeTruthy()
  })


  it('sends what the Owner types to the Chief of Staff', async () => {
    render(<Home />)

    fireEvent.change(field(), { target: { value: 'Find three cake sellers' } })
    fireEvent.submit(field().closest('form')!)

    expect(hermes.sendToChiefOfStaff).toHaveBeenCalledWith('Find three cake sellers')
    await waitFor(() => expect((field() as HTMLInputElement).value).toBe(''))
  })

  it('does not send an empty message', () => {
    render(<Home />)

    fireEvent.change(field(), { target: { value: '   ' } })
    fireEvent.submit(field().closest('form')!)

    expect(hermes.sendToChiefOfStaff).not.toHaveBeenCalled()
    expect((screen.getByRole('button', { name: 'Send' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('keeps the text and says so when the message does not send', async () => {
    hermes.sendToChiefOfStaff.mockRejectedValue(new Error('engine said no'))
    render(<Home />)

    fireEvent.change(field(), { target: { value: 'Find three cake sellers' } })
    fireEvent.submit(field().closest('form')!)

    await waitFor(() => expect(screen.getByText("That didn't send. Try again.")).toBeTruthy())
    expect((field() as HTMLInputElement).value).toBe('Find three cake sellers')
  })

  it('points a Company with no Agents at hiring the first one', () => {
    hermes.useAgents.mockReturnValue({ agents: [], reach: 'ready' })
    render(<Home />)

    expect(screen.getByText('Hire your first Agent to get started.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Hire your first Agent' }))
    expect(hermes.openHireAgent).toHaveBeenCalledTimes(1)
  })

  it.each([
    ['connecting', 'Starting your Agents…'],
    ['lost', "Can't reach your Agents. Trying again…"]
  ] as const)('replaces the cards with a plain notice while the engine is %s', (reach, notice) => {
    hermes.useAgents.mockReturnValue({ agents: STAFF, reach })
    render(<Home />)

    expect(screen.getByText(notice)).toBeTruthy()
    expect(screen.queryByRole('heading', { name: 'Missions' })).toBeNull()
    expect(screen.queryByText('Teta is waiting for you')).toBeNull()
  })
})

// A Budget for one Mission, and problems to the Chief of Staff (brief 027): the existing Mission line of
// Needs you, with "Open the Mission", in their own words. One line for each worker that failed twice.
describe('Home, a team in Needs you', () => {
  const worker = (position: number, agentId: string, title: string) => ({
    position,
    agent: agentId,
    title,
    copy: `mission-5-${position}`,
    copyEnded: null,
    status: 'failed' as const,
    failedReason: 'crashed' as const
  })

  const teamLine = (state: MissionState, team: Partial<NonNullable<MissionLine['team']>>) =>
    mission(5, state, {
      team: { bossSession: 'boss-1', workers: [worker(1, 'frank', 'The pricing page'), worker(2, 'teta', 'The questions page')], budget: null, problems: [], ...team }
    })

  const needsCard = () => screen.getByRole('heading', { name: 'Needs you' }).closest('section') as HTMLElement

  it('asks about a Mission whose own Budget is used up, by its number and its sentence, and opens it', () => {
    listed([teamLine('working', { budget: { limit: 0.1, spent: 0.11, runs: 0, reached: true } })])
    render(<Home />)

    expect(within(needsCard()).getByText('Mission 5’s Budget of $0.10 is used up: its workers wait')).toBeTruthy()
    expect(within(needsCard()).getByText('Sentence of Mission 5')).toBeTruthy()
    fireEvent.click(within(needsCard()).getByRole('button', { name: 'Open the Mission' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/mission?id=5')
  })

  it('has the Chief of Staff say once that a worker has stopped, in words true after one try or two, and not also that the Mission cannot go on', () => {
    hermes.useAgents.mockReturnValue({ agents: STAFF.slice(0, 2), reach: 'ready' })
    listed([teamLine('failed', { problems: [{ position: 1, agent: 'frank', title: 'The pricing page', reason: 'crashed', ownerOnly: false }] })])
    render(<Home />)

    const card = needsCard()
    const said = within(card).getAllByText(/Frank has stopped/)

    expect(said).toHaveLength(1)
    expect(said[0].textContent).toBe('Stella: Frank has stopped on “The pricing page” and will not try again on its own. Open the Mission and stop it when you are ready, then start a new one for this job.')
    expect(within(card).queryByText('Mission 5 cannot go on: a Task failed')).toBeNull()
    expect(card.querySelector('[data-testid="waiting-face"]')?.getAttribute('data-face')).toBe('stella')
    expect(screen.getByText('One thing needs you. Everything else is moving.')).toBeTruthy()
  })

  it('says what only the Owner can fix, and gives each worker that failed twice its own line', () => {
    hermes.useAgents.mockReturnValue({ agents: STAFF.slice(0, 2), reach: 'ready' })
    listed([
      teamLine('failed', {
        problems: [
          { position: 1, agent: 'frank', title: 'The pricing page', reason: 'timed_out', ownerOnly: false },
          { position: 2, agent: 'teta', title: 'The questions page', reason: 'could_not_start', ownerOnly: true }
        ]
      })
    ])
    render(<Home />)

    const card = needsCard()
    expect(within(card).getByText('Stella: Frank got stuck on “The pricing page” and will not try again on its own. Open the Mission and stop it when you are ready, then start a new one with the job cut smaller.')).toBeTruthy()
    expect(within(card).getByText('Stella: teta could not start on “The questions page” and will not try again on its own. Only you can fix this: teta’s key or plan sign-in does not work. Look at it on the AI accounts page. Then stop the Mission and start a new one.')).toBeTruthy()
    expect(within(card).getAllByRole('button', { name: 'Open the Mission' })).toHaveLength(2)
  })

  it('shows nothing for a team at work under its Budget', () => {
    listed([teamLine('working', { budget: { limit: 2, spent: 0.11, runs: 0, reached: false } })])
    render(<Home />)

    expect(within(needsCard()).queryByText(/Mission 5/)).toBeNull()
  })
})

describe('the Brain’s questions on Home (brief 372)', () => {
  const asks = (count: number) => inBrain.useBrainWaiting.mockReturnValue({ count })
  const card = () => screen.getByRole('heading', { name: 'Needs you' }).closest('section') as HTMLElement

  it('says in one line how many wait, counted as one thing that needs the Owner', () => {
    asks(3)
    render(<Home />)

    expect(within(card()).getByText('The Brain has 3 questions for you.')).toBeTruthy()
    // Teta, and the Brain's line.
    expect(within(card().querySelector('div') as HTMLElement).getByText('2')).toBeTruthy()
    expect(screen.getByText('Two things need you. Everything else is moving.')).toBeTruthy()
  })

  it('says a single question as one', () => {
    asks(1)
    render(<Home />)

    expect(within(card()).getByText('The Brain has a question for you.')).toBeTruthy()
  })

  it('opens the Brain on the whole Company’s list with one press', () => {
    asks(2)
    render(<Home />)

    fireEvent.click(within(card()).getByRole('button', { name: 'Open the Brain' }))

    expect(place.setPlace).toHaveBeenCalledWith('home')
    expect(hermes.goTo).toHaveBeenCalledWith('/brain')
  })

  it('has no line when nothing waits', () => {
    render(<Home />)

    expect(screen.queryByRole('button', { name: 'Open the Brain' })).toBeNull()
  })

  it('asks for the changed notes of the Workspaces with a folder, and about the night seldom', () => {
    register.useWorkspaces.mockReturnValue([
      { id: 2, name: 'Cakes', memberIds: [], readerIds: [], memoryCount: 0, folder: 'C:\\Work' },
      { id: 3, name: 'Bare', memberIds: [], readerIds: [], memoryCount: 0 }
    ] as never)
    render(<Home />)

    expect(inBrain.useBrainWaiting).toHaveBeenLastCalledWith([2], { nightSeldom: true })
  })
})
