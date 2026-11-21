import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { MissionPage, MissionTask } from '../missions/api'

const hermes = vi.hoisted(() => ({ useAgents: vi.fn(), useMissionId: vi.fn(), decideMission: vi.fn(), openAgentChat: vi.fn(), goTo: vi.fn() }))
const missions = vi.hoisted(() => ({ useMission: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../clock', () => ({ useNow: () => Date.parse('2026-11-21T09:30:00Z') }))
vi.mock('../missions/useMissions', () => missions)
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

const done = (position: number, title: string, agentId: string): MissionTask => ({
  position,
  title,
  agent: agentId,
  kind: 'task',
  what: title,
  finishLine: '',
  after: [],
  now: { status: 'done', startedAt: null, endedAt: null, result: '', summary: 'Done.', files: [], failedReason: null, pausedFor: null }
})

const TEAM_PAGE: MissionPage = {
  mission: {
    id: 7,
    sentence: 'Launch week',
    workspaceId: 4,
    lead: 'default',
    model: '',
    state: 'for_owner',
    finishLine: '',
    reviewer: '',
    startedAt: '2026-11-21T09:00:00Z',
    plannedAt: '2026-11-21T09:00:00Z',
    endedAt: null,
    ownersCall: null,
    planRefusal: '',
    planRefusals: 0,
    round: 1
  },
  board: true,
  waitingReason: null,
  tasks: [done(1, 'Pricing page', 'frank'), done(2, 'Questions page', 'shema')],
  review: null,
  verdict: null,
  cost: { company: 0, byAgent: {}, unpricedCalls: 0, unpricedModels: [], unpricedByAgent: {}, onPlanCalls: 0, onPlanByAgent: {} },
  earlier: [],
  team: {
    bossSession: 'launch',
    workers: [
      { position: 1, agent: 'frank', title: 'Pricing page', copy: 'mission-7-1', copyEnded: null, status: 'done', failedReason: null },
      { position: 2, agent: 'shema', title: 'Questions page', copy: 'mission-7-2', copyEnded: null, status: 'done', failedReason: null }
    ]
  }
}

beforeEach(() => {
  hermes.useAgents.mockReturnValue({ agents: [agent('default', 'Stella'), agent('frank', 'Frank'), agent('shema', 'Shema')], reach: 'ready' })
  hermes.useMissionId.mockReturnValue(7)
  missions.useMission.mockReturnValue({ page: TEAM_PAGE, missing: false, unreachable: false, refresh: vi.fn(), show: vi.fn() })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the page of a team', () => {
  it('offers no Accept or Send back, and says the work is merged from the Boss’s Session', () => {
    render(<Mission />)

    expect(screen.queryByRole('button', { name: 'Accept' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Send back' })).toBeNull()
    expect(screen.getByText('This is a team. Its work is brought back with Merge what is done, in Stella’s Session.')).toBeTruthy()
  })
})
