// A Budget for one Mission (brief 027): on the Mission's page, the Owner is asked the way the Company's
// Budget asks, with the Mission's own words: he raises it there, or stops the Mission.
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { MissionPage, MissionTask } from '../missions/api'
import type { TeamBudget } from '../team/api'

const hermes = vi.hoisted(() => ({ useAgents: vi.fn(), useMissionId: vi.fn(), decideMission: vi.fn(), openAgentChat: vi.fn(), goTo: vi.fn() }))
const missions = vi.hoisted(() => ({ useMission: vi.fn(), refresh: vi.fn() }))
const team = vi.hoisted(() => ({ setBudget: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../clock', () => ({ useNow: () => Date.parse('2026-11-22T09:30:00Z') }))
vi.mock('../missions/useMissions', () => missions)
vi.mock('../team/api', async original => ({ ...(await original<Record<string, unknown>>()), teamApi: team }))
vi.mock('../ui/mascots/Mascot', () => ({ Mascot: ({ name }: { name: string }) => <span data-mascot={name} /> }))

import { Mission } from './Mission'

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

const paused = (position: number, title: string, agentId: string): MissionTask => ({
  position,
  title,
  agent: agentId,
  kind: 'task',
  what: title,
  finishLine: '',
  after: [],
  now: { status: 'paused', startedAt: null, endedAt: null, result: '', summary: '', files: [], failedReason: null, pausedFor: 'budget' }
})

const page = (budget: null | TeamBudget): MissionPage => ({
  mission: {
    id: 7,
    sentence: 'Launch week',
    workspaceId: 4,
    lead: 'default',
    model: '',
    state: 'working',
    finishLine: '',
    reviewer: '',
    startedAt: '2026-11-22T09:00:00Z',
    plannedAt: '2026-11-22T09:00:00Z',
    endedAt: null,
    ownersCall: null,
    planRefusal: '',
    planRefusals: 0,
    round: 1
  },
  board: true,
  waitingReason: 'budget',
  tasks: [paused(1, 'Pricing page', 'frank')],
  review: null,
  verdict: null,
  cost: { company: 0.11, byAgent: { frank: 0.11 }, unpricedCalls: 0, unpricedModels: [], unpricedByAgent: {}, onPlanCalls: 0, onPlanByAgent: {} },
  earlier: [],
  team: {
    bossSession: 'launch',
    workers: [{ position: 1, agent: 'frank', title: 'Pricing page', copy: 'mission-7-1', copyEnded: null, status: 'paused', failedReason: null }],
    budget,
    problems: []
  }
})

const shows = (shown: MissionPage) =>
  missions.useMission.mockReturnValue({ page: shown, missing: false, unreachable: false, refresh: missions.refresh, show: vi.fn() })

beforeEach(() => {
  hermes.useAgents.mockReturnValue({ agents: [agent('default', 'Stella'), agent('frank', 'Frank')], reach: 'ready' })
  hermes.useMissionId.mockReturnValue(7)
  team.setBudget.mockResolvedValue(undefined)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('a Mission whose own Budget is used up', () => {
  it('asks the Owner as the Company’s Budget does, in the Mission’s words, and the Mission can still be stopped', () => {
    shows(page({ limit: 0.1, spent: 0.11, runs: 0, reached: true }))
    render(<Mission />)

    expect(screen.getByText('This Mission’s Budget of $0.10 is used up ($0.11 spent), so its workers wait. They carry on when you raise it.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Change Budgets' })).toBeNull()
    expect(screen.getByRole('button', { name: 'Stop' })).toBeTruthy()
  })

  it('raises it one step, to the next choice of the dialog, and reads the Mission again', async () => {
    shows(page({ limit: 0.1, spent: 0.11, runs: 0, reached: true }))
    render(<Mission />)

    fireEvent.click(screen.getByRole('button', { name: 'Raise it to $0.25' }))

    await waitFor(() => expect(team.setBudget).toHaveBeenCalledWith(7, 0.25))
    await waitFor(() => expect(missions.refresh).toHaveBeenCalled())
  })

  it('says so when the raise does not take', async () => {
    team.setBudget.mockRejectedValue(new Error('503'))
    shows(page({ limit: 0.1, spent: 0.11, runs: 0, reached: true }))
    render(<Mission />)

    fireEvent.click(screen.getByRole('button', { name: 'Raise it to $0.25' }))

    expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'That did not take. Try again.')
  })

  it('says its workers wait when its Budget cannot be read, and offers no amount', () => {
    shows(page({ limit: null, spent: null, runs: null, reached: true }))
    render(<Mission />)

    expect(screen.getByText('This Mission’s Budget cannot be read, so its workers wait. You can stop the Mission.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: /Raise it/ })).toBeNull()
  })

  it('leaves the Company’s question as it was when only another Budget holds the workers', () => {
    shows(page({ limit: 2, spent: 0.11, runs: 0, reached: false }))
    render(<Mission />)

    expect(screen.getByRole('button', { name: 'Change Budgets' })).toBeTruthy()
    expect(screen.queryByText(/This Mission’s Budget/)).toBeNull()
  })
})
