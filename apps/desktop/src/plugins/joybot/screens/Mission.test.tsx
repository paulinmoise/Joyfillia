import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { MissionPage, Mission as MissionRecord, MissionState, MissionTask, TaskNow } from '../missions/api'

const hermes = vi.hoisted(() => ({
  useAgents: vi.fn(),
  useMissionId: vi.fn(),
  decideMission: vi.fn(),
  openAgentChat: vi.fn(),
  goTo: vi.fn()
}))

// The Mission of these tests was stated at 09:00:00 UTC. Two minutes later, unless a test says otherwise.
const clock = vi.hoisted(() => ({ now: Date.parse('2026-11-17T09:02:00Z') }))

const missions = vi.hoisted(() => ({ useMission: vi.fn(), refresh: vi.fn(), show: vi.fn() }))
const api = vi.hoisted(() => ({ stop: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../clock', () => ({ useNow: () => clock.now }))
vi.mock('../missions/useMissions', () => missions)
vi.mock('../missions/api', async original => ({ ...(await original<Record<string, unknown>>()), missionsApi: api }))
vi.mock('../ui/mascots/Mascot', () => ({ Mascot: ({ name }: { name: string }) => <span data-mascot={name} /> }))

import { Mission } from './Mission'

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

const STAFF = [agent('default', 'Stella', 'stella'), agent('frank', 'Frank'), agent('shema', 'Shema', 'shema'), agent('teta', 'Teta', 'teta')]

const record = (state: MissionState, over: Partial<MissionRecord> = {}): MissionRecord => ({
  id: 3,
  sentence: 'Compare two cake-box suppliers and recommend one',
  workspaceId: 1,
  lead: 'default',
  model: '',
  state,
  finishLine: 'A one-page recommendation with sources.',
  reviewer: 'teta',
  startedAt: '2026-11-17T09:00:00Z',
  plannedAt: '2026-11-17T09:02:00Z',
  endedAt: null,
  ownersCall: null,
  planRefusal: '',
  planRefusals: 0,
  round: 1,
  ...over
})

const now = (over: Partial<TaskNow> = {}): TaskNow => ({
  status: 'waiting',
  startedAt: null,
  endedAt: null,
  result: '',
  summary: '',
  files: [],
  failedReason: null,
  pausedFor: null,
  ...over
})

const task = (position: number, title: string, agentId: string, state: null | Partial<TaskNow>, over: Partial<MissionTask> = {}): MissionTask => ({
  position,
  title,
  agent: agentId,
  kind: 'task',
  what: `What to do for ${title}.`,
  finishLine: `Finish line of ${title}.`,
  after: [],
  now: state && now(state),
  ...over
})

const review = (state: null | Partial<TaskNow>): MissionTask =>
  task(3, 'Review', 'teta', state, { kind: 'review', what: '', after: [1, 2], finishLine: 'A one-page recommendation with sources.' })

const page = (state: MissionState, over: Partial<MissionPage> = {}, of: Partial<MissionRecord> = {}): MissionPage => ({
  mission: record(state, of),
  board: true,
  waitingReason: null,
  tasks: [
    task(1, 'Find three suppliers', 'frank', { status: 'done', summary: 'Three suppliers found.' }),
    task(2, 'Compare the prices', 'shema', { status: 'running' }, { after: [1] })
  ],
  review: review({ status: 'waiting' }),
  verdict: null,
  cost: { company: 0.42, byAgent: { frank: 0.42 }, unpricedCalls: 0, unpricedModels: [], unpricedByAgent: {}, onPlanCalls: 0, onPlanByAgent: {} },
  earlier: [],
  ...over
})

const REVIEWED: Partial<MissionPage> = {
  tasks: [
    task(1, 'Find three suppliers', 'frank', { status: 'done', summary: 'Three suppliers found.' }),
    task(2, 'Compare the prices', 'shema', { status: 'done', summary: 'Supplier B is cheaper.' }, { after: [1] })
  ],
  review: review({ status: 'done', summary: 'Two prices have no source.' }),
  verdict: { passes: false, reasons: 'Two prices have no source.' }
}

const shows = (current: MissionPage | null, over: Record<string, unknown> = {}) =>
  missions.useMission.mockReturnValue({
    page: current,
    missing: false,
    unreachable: false,
    refresh: missions.refresh,
    show: missions.show,
    ...over
  })

const button = (name: string) => screen.queryByRole('button', { name }) as HTMLButtonElement | null
const row = (title: string) => screen.getByRole('listitem', { name: new RegExp(title) })

beforeEach(() => {
  vi.clearAllMocks()
  clock.now = Date.parse('2026-11-17T09:02:00Z')
  hermes.openAgentChat.mockResolvedValue(undefined)
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  hermes.useMissionId.mockReturnValue(3)
  hermes.decideMission.mockResolvedValue({ ok: true, mission: record('accepted'), delivered: true })
  api.stop.mockResolvedValue(page('stopped'))
  shows(page('working'))
})

afterEach(cleanup)

describe('Mission', () => {
  it('shows the sentence, the finish line, who leads it and how far it is', () => {
    render(<Mission />)

    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Compare two cake-box suppliers and recommend one')
    expect(screen.getByText('Mission 3')).toBeTruthy()
    expect(screen.getByText('A one-page recommendation with sources.')).toBeTruthy()
    expect(screen.getByText('Boss: Stella')).toBeTruthy()
    expect(screen.getByTestId('mission-state').textContent).toBe('1 of 2 Tasks done · Shema is working')
    expect(missions.useMission).toHaveBeenCalledWith(3)
  })

  it('lists the Tasks in order, each with who does it, its state and what it handed back', () => {
    render(<Mission />)

    const tasks = within(screen.getByRole('list', { name: 'Tasks' })).getAllByRole('listitem')

    expect(tasks).toHaveLength(2)
    expect(within(tasks[0]).getByText('Find three suppliers')).toBeTruthy()
    expect(within(tasks[0]).getByText('Frank')).toBeTruthy()
    expect(within(tasks[0]).getByText('Done')).toBeTruthy()
    expect(within(tasks[0]).getByText('Three suppliers found.')).toBeTruthy()
    expect(within(tasks[1]).getByText('Compare the prices')).toBeTruthy()
    expect(within(tasks[1]).getByText('Shema')).toBeTruthy()
    expect(within(tasks[1]).getByText('Working')).toBeTruthy()
    expect(within(tasks[1]).getByText('After Task 1')).toBeTruthy()
    expect(within(tasks[1]).getByText('What to do for Compare the prices.')).toBeTruthy()
  })

  it('offers the files a Task handed back by name, with where each one is', () => {
    shows(page('working', { tasks: [task(1, 'Find three suppliers', 'frank', { status: 'done', files: ['D:\\data\\kanban\\attachments\\t_1\\report.md', '/data/x/prices.csv'] })] }))
    render(<Mission />)

    expect(within(row('Find three suppliers')).getByText('report.md').getAttribute('title')).toBe('D:\\data\\kanban\\attachments\\t_1\\report.md')
    expect(within(row('Find three suppliers')).getByText('prices.csv')).toBeTruthy()
  })

  it('writes out the hidden signs of a handed-back file’s name and place', () => {
    shows(page('working', { tasks: [task(1, 'Find three suppliers', 'frank', { status: 'done', files: ['/data/invoice\u202egpj.txt'] })] }))
    render(<Mission />)

    expect(within(row('Find three suppliers')).getByText('invoice[U+202E]gpj.txt').getAttribute('title')).toBe('/data/invoice[U+202E]gpj.txt')
  })

  it('is never shown as working when one of its Tasks failed', () => {
    const tasks = [
      task(1, 'Find three suppliers', 'frank', { status: 'failed', failedReason: 'crashed' }),
      task(2, 'Compare the prices', 'shema', { status: 'running' })
    ]

    shows(page('failed', { tasks }))
    render(<Mission />)

    expect(screen.getByTestId('mission-state').textContent).toBe('A Task failed')
    expect(within(row('Find three suppliers')).getByText('Failed: it broke off and was not finished')).toBeTruthy()
    expect(screen.getByText('A Task failed, so this Mission cannot go on. You can stop it.')).toBeTruthy()
    expect(button('Stop')).not.toBeNull()
    expect(button('Accept')).toBeNull()
  })

  it('shows a Task paused for a Budget as paused, says why, and leads to the Budgets', () => {
    const tasks = [task(1, 'Find three suppliers', 'frank', { status: 'paused', pausedFor: 'budget' }), task(2, 'Compare the prices', 'shema', { status: 'waiting' })]

    shows(page('working', { tasks, waitingReason: 'budget' }))
    render(<Mission />)

    expect(screen.getByTestId('mission-state').textContent).toBe('Waiting for a Budget')
    expect(within(row('Find three suppliers')).getByText('Paused: waiting for a Budget')).toBeTruthy()
    expect(screen.queryByText(/failed/i)).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Change Budgets' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/joybot-settings')
  })

  it("shows the Review's verdict and reasons once it has ended", () => {
    shows(page('for_owner', REVIEWED))
    render(<Mission />)

    const block = screen.getByRole('region', { name: 'Review by Teta' })

    expect(within(block).getByText('Needs changes')).toBeTruthy()
    expect(within(block).getByText('Two prices have no source.')).toBeTruthy()
  })

  it("puts the reviewer's verdict and reasons right above Accept and Send back, where the Owner decides", () => {
    shows(page('for_owner', REVIEWED))
    render(<Mission />)

    const decision = screen.getByRole('group', { name: "Teta's Review" })

    expect(within(decision).getByText('Needs changes')).toBeTruthy()
    expect(within(decision).getByText('Two prices have no source.')).toBeTruthy()
    expect(within(decision).getByRole('button', { name: 'Accept' })).toBeTruthy()
    expect(within(decision).getByRole('button', { name: 'Send back' })).toBeTruthy()
    cleanup()

    // Before the Review has ended there is no verdict to show, and nothing to decide.
    shows(page('working'))
    render(<Mission />)
    expect(screen.queryByRole('group', { name: "Teta's Review" })).toBeNull()
  })

  it('says so when the reviewer gave no verdict anyone can read, and never calls that a pass', () => {
    shows(page('for_owner', { ...REVIEWED, verdict: { passes: null, reasons: '' } }))
    render(<Mission />)

    const block = screen.getByRole('region', { name: 'Review by Teta' })

    expect(within(block).getByText('The reviewer gave no clear verdict')).toBeTruthy()
    expect(within(block).getByText('The reviewer gave no reasons.')).toBeTruthy()
    expect(within(block).queryByText('Passes')).toBeNull()
  })

  it("offers Accept and Send back only when it is the Owner's to decide", () => {
    for (const state of ['planning', 'working', 'in_review', 'failed', 'stopped', 'accepted', 'sent_back'] as const) {
      shows(page(state))
      render(<Mission />)

      expect([state, button('Accept'), button('Send back')]).toEqual([state, null, null])
      cleanup()
    }

    shows(page('for_owner', REVIEWED))
    render(<Mission />)

    expect(button('Accept')).not.toBeNull()
    expect(button('Send back')).not.toBeNull()
  })

  it('does not offer the Owner\'s call while the task board cannot vouch for the Mission', () => {
    shows(page('for_owner', { ...REVIEWED, board: false }))
    render(<Mission />)

    expect([button('Accept'), button('Send back')]).toEqual([null, null])
    expect(screen.getByText('The task board cannot be reached. What you see is how things last were.')).toBeTruthy()
  })

  it('accepts once, and tells the Boss through its conversation', async () => {
    shows(page('for_owner', REVIEWED))
    render(<Mission />)
    fireEvent.click(button('Accept')!)
    fireEvent.click(screen.getByRole('button', { name: 'One moment…' }))

    await waitFor(() => expect(missions.refresh).toHaveBeenCalled())
    expect(hermes.decideMission).toHaveBeenCalledTimes(1)
    expect(hermes.decideMission).toHaveBeenCalledWith(record('for_owner'), 'accept', 'Stella')
  })

  it('says on the page when the decision was kept but the Boss was not reached', async () => {
    hermes.decideMission.mockResolvedValue({ ok: true, mission: record('accepted'), delivered: false })
    shows(page('for_owner', REVIEWED))
    render(<Mission />)
    fireEvent.click(button('Accept')!)

    expect((await screen.findByRole('alert')).textContent).toBe(
      "Done, but the message may not have reached Stella. Look in Stella's conversation first: if it is not there, it is waiting in the message box for you to send."
    )
  })

  it('sending back asks first, and says it means new work that costs more', async () => {
    shows(page('for_owner', REVIEWED))
    render(<Mission />)
    fireEvent.click(button('Send back')!)

    // Asked first: a new Plan means new Tasks, which are paid for.
    expect(hermes.decideMission).not.toHaveBeenCalled()
    expect(
      screen.getByText('Send this back to Stella? Stella writes a new Plan and your Agents do its Tasks, which costs more.')
    ).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Send it back' }))

    await waitFor(() => expect(hermes.decideMission).toHaveBeenCalledWith(record('for_owner'), 'send-back', 'Stella'))
    expect(hermes.decideMission).toHaveBeenCalledTimes(1)
  })

  it('leaves the Mission as it is when the Owner does not send it back after all', () => {
    shows(page('for_owner', REVIEWED))
    render(<Mission />)
    fireEvent.click(button('Send back')!)
    fireEvent.click(screen.getByRole('button', { name: 'Not now' }))

    expect(hermes.decideMission).not.toHaveBeenCalled()
    expect(button('Accept')).not.toBeNull()
  })

  it('shows the earlier round of a Mission that was sent back, with what the reviewer said then', () => {
    const earlier = [
      {
        round: 1,
        tasks: [task(1, 'Find three suppliers', 'frank', { status: 'done', summary: 'Three suppliers found.' })],
        review: review({ status: 'done', summary: 'Two prices have no source.' }),
        verdict: { passes: false, reasons: 'Two prices have no source.' }
      }
    ]

    const tasks = [task(1, 'Find the missing sources', 'frank', { status: 'running' })]

    shows(page('working', { tasks, earlier }, { round: 2 }))
    render(<Mission />)

    const before = screen.getByRole('region', { name: 'Earlier work, round 1' })

    expect(within(before).getByText('Find three suppliers')).toBeTruthy()
    expect(within(before).getByText('Three suppliers found.')).toBeTruthy()
    expect(within(before).getByText('Needs changes')).toBeTruthy()
    expect(within(before).getByText('Two prices have no source.')).toBeTruthy()
    // The round that is going on is the one counted at the top.
    expect(screen.getByTestId('mission-state').textContent).toBe('0 of 1 Tasks done · Frank is working')
    expect(within(screen.getByRole('list', { name: 'Tasks' })).getAllByRole('listitem')).toHaveLength(1)
  })

  it('says the Boss is writing a new Plan while a Mission that was sent back waits for it', () => {
    shows(page('sent_back', REVIEWED))
    render(<Mission />)

    expect(screen.getByText('You sent this back to Stella. Stella is writing a new Plan.')).toBeTruthy()
    expect(screen.getByTestId('mission-state').textContent).toBe('Sent back to Stella')
    expect([button('Accept'), button('Send back')]).toEqual([null, null])
    expect(button('Stop')).not.toBeNull()
  })

  it("shows the engine's own sentence when the Owner's call is refused", async () => {
    hermes.decideMission.mockResolvedValue({ ok: false, refused: 'Mission 3 was already accepted.' })
    shows(page('for_owner', REVIEWED))
    render(<Mission />)
    fireEvent.click(button('Accept')!)

    expect((await screen.findByRole('alert')).textContent).toBe('Mission 3 was already accepted.')
    expect(missions.refresh).toHaveBeenCalled()
  })

  it('stopping asks once and then shows Stopped', async () => {
    render(<Mission />)
    fireEvent.click(button('Stop')!)

    // Asked first: nothing is stopped by one click.
    expect(api.stop).not.toHaveBeenCalled()
    expect(screen.getByText('Stop this Mission? Tasks that have not started are cancelled, and Tasks that are running are ended.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Stop the Mission' }))

    await waitFor(() => expect(missions.show).toHaveBeenCalledWith(page('stopped')))
    expect(api.stop).toHaveBeenCalledTimes(1)
    expect(api.stop).toHaveBeenCalledWith(3)

    shows(page('stopped'))
    cleanup()
    render(<Mission />)

    expect(screen.getByTestId('mission-state').textContent).toBe('Stopped')
    expect([button('Stop'), button('Accept'), button('Send back')]).toEqual([null, null, null])
  })

  it('keeps the Mission going when the Owner thinks again', () => {
    render(<Mission />)
    fireEvent.click(button('Stop')!)
    fireEvent.click(screen.getByRole('button', { name: 'Keep it going' }))

    expect(api.stop).not.toHaveBeenCalled()
    expect(button('Stop')).not.toBeNull()
  })

  it('says when a stop did not get through, and can be tried again', async () => {
    api.stop.mockRejectedValue(new Error('503: {"detail":"The Brain could not be reached."}'))
    render(<Mission />)
    fireEvent.click(button('Stop')!)
    fireEvent.click(screen.getByRole('button', { name: 'Stop the Mission' }))

    expect((await screen.findByRole('alert')).textContent).toBe("That didn't work. Try again.")
    expect(button('Stop')).not.toBeNull()
  })

  it('a Mission whose Plan was refused shows the reason the Boss was given', () => {
    const reason = 'shema has a Task in this Plan, so it cannot do the Review. Name a reviewer that has no Task.'

    shows(page('planning', { tasks: [], review: null }, { planRefusal: reason, planRefusals: 1, finishLine: '', reviewer: '' }))
    render(<Mission />)

    expect(screen.getByText(`The last Plan was refused: ${reason}`)).toBeTruthy()
    expect(screen.getByText('Stella is writing the Plan.')).toBeTruthy()
    expect(screen.getByTestId('mission-state').textContent).toBe('Planning')
  })

  it('says when planning was stopped after five refused Plans, and what to do', () => {
    shows(page('planning', { tasks: [], review: null }, { planRefusal: 'A Plan has 2 to 6 Tasks. This one has 1.', planRefusals: 5 }))
    render(<Mission />)

    expect(screen.getByTestId('mission-state').textContent).toBe('Planning stopped')
    expect(screen.getByText(/Stella handed over five Plans and all were refused/)).toBeTruthy()
    expect(screen.queryByText('Stella is writing the Plan.')).toBeNull()
    expect(button('Stop')).not.toBeNull()
  })

  it('says what it cost so far, and never $0.00 for calls that have no amount', () => {
    const cost = { company: 0, byAgent: {}, unpricedCalls: 0, unpricedModels: [], unpricedByAgent: {}, onPlanCalls: 12, onPlanByAgent: { frank: 12 } }

    shows(page('working', { cost }))
    render(<Mission />)

    expect(screen.getByTestId('mission-cost').textContent).toBe('12 calls on your plan')
    expect(screen.queryByText(/\$0\.00/)).toBeNull()
  })

  it('gives a Task the task board could not be read for no state at all', () => {
    shows(page('working', { board: false, tasks: [task(1, 'Find three suppliers', 'frank', null)], review: review(null) }))
    render(<Mission />)

    expect(within(row('Find three suppliers')).getByText('Cannot be read right now')).toBeTruthy()
    expect(screen.getByTestId('mission-state').textContent).toBe('0 of 1 Tasks done (as last seen)')
  })

  it('keeps the last good page on screen and says it may be old when the engine stops answering', () => {
    shows(page('working'), { unreachable: true })
    render(<Mission />)

    expect(screen.getByText('The engine is not answering. What you see is how things last were.')).toBeTruthy()
    expect(screen.getByText('Find three suppliers')).toBeTruthy()
  })

  it('says it is reading until the first answer, and says so when there is no such Mission', () => {
    shows(null)
    render(<Mission />)
    expect(screen.getByRole('status').textContent).toBe('Reading the Mission…')
    cleanup()

    shows(null, { missing: true })
    render(<Mission />)
    expect(screen.getByRole('status').textContent).toBe('There is no such Mission.')
    cleanup()

    shows(null, { unreachable: true })
    render(<Mission />)
    expect(screen.getByRole('status').textContent).toBe('Missions cannot be read right now.')
  })

  it('leads back to Home', () => {
    render(<Mission />)
    fireEvent.click(screen.getByRole('button', { name: 'Home' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/home')
  })

  it('names an Agent that has left by its id', () => {
    shows(page('working', {}, { lead: 'ganza' }))
    render(<Mission />)

    expect(screen.getByText('Boss: ganza')).toBeTruthy()
  })

  // ── from the fresh review of Stage B: nothing says "is writing the Plan" when nobody is ──

  const UNPLANNED = { tasks: [], review: null }

  it('never says the Boss is writing a Plan for a Mission that was stopped before it had one', () => {
    shows(page('stopped', UNPLANNED, { finishLine: '', reviewer: '', endedAt: '2026-11-17T09:01:00Z' }))
    render(<Mission />)

    expect(screen.queryByText(/is writing/)).toBeNull()
    expect(screen.getByText('It was stopped before it had a Plan.')).toBeTruthy()
  })

  it('says so, and leads to the conversation, when no Plan has come after five minutes', async () => {
    clock.now = Date.parse('2026-11-17T09:05:01Z')
    shows(page('planning', UNPLANNED, { finishLine: '', reviewer: '' }))
    render(<Mission />)

    expect(screen.queryByText('Stella is writing the Plan.')).toBeNull()
    expect(screen.getByText("No Plan has come from Stella yet. Open Stella's conversation to see why, or stop the Mission.")).toBeTruthy()
    expect(screen.getByTestId('mission-state').textContent).toBe('No Plan yet')
    fireEvent.click(screen.getByRole('button', { name: "Open Stella's conversation" }))

    await waitFor(() => expect(hermes.openAgentChat).toHaveBeenCalledWith('default'))
    expect(button('Stop')).not.toBeNull()
  })

  it('still says the Boss is writing the Plan in the first minutes', () => {
    clock.now = Date.parse('2026-11-17T09:04:59Z')
    shows(page('planning', UNPLANNED))
    render(<Mission />)

    expect(screen.getByText('Stella is writing the Plan.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: "Open Stella's conversation" })).toBeNull()
  })

  it('says why, and what to do, when the new Plan of a Mission that was sent back was refused five times', () => {
    shows(page('sent_back', REVIEWED, { planRefusals: 5, planRefusal: 'A Plan has 2 to 6 Tasks. This one has 1.' }))
    render(<Mission />)

    expect(screen.getByTestId('mission-state').textContent).toBe('Planning stopped')
    expect(screen.getByText(/Stella handed over five Plans and all were refused/)).toBeTruthy()
    expect(screen.getByText('The last Plan was refused: A Plan has 2 to 6 Tasks. This one has 1.')).toBeTruthy()
    expect(screen.queryByText(/is writing a new Plan/)).toBeNull()
  })

  it('shows why a new Plan was refused while the Boss still has tries left', () => {
    shows(page('sent_back', REVIEWED, { planRefusals: 1, planRefusal: 'A Plan has 2 to 6 Tasks. This one has 1.' }))
    render(<Mission />)

    expect(screen.getByText('You sent this back to Stella. Stella is writing a new Plan.')).toBeTruthy()
    expect(screen.getByText('The last Plan was refused: A Plan has 2 to 6 Tasks. This one has 1.')).toBeTruthy()
  })

  it('says what happens next once a Mission was accepted', () => {
    shows(page('accepted', REVIEWED, { ownersCall: 'accepted', endedAt: '2026-11-17T09:30:00Z' }))
    render(<Mission />)

    expect(
      screen.getByText(
        "You accepted this. Stella was asked to email you the result, and that email waits for your Approval. If no address is set for you in Settings, the result is in Stella's conversation."
      )
    ).toBeTruthy()
  })

  it('does not say nothing was spent while the Boss is planning and its calls are not counted yet', () => {
    const nothing = { company: 0, byAgent: {}, unpricedCalls: 0, unpricedModels: [], unpricedByAgent: {}, onPlanCalls: 0, onPlanByAgent: {} }

    shows(page('planning', { ...UNPLANNED, cost: nothing }))
    render(<Mission />)
    expect(screen.getByTestId('mission-cost').textContent).toBe('Not counted yet')
    cleanup()

    shows(page('working', { cost: nothing }))
    render(<Mission />)
    expect(screen.getByTestId('mission-cost').textContent).toBe('Nothing spent yet')
  })
})
