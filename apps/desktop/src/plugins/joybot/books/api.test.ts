import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindBrainApi, type Rest } from '../brain/api'

import { booksApi } from './api'

const DAY = '2026-11-15T15:00:00Z'

const WIRE_REQUEST = {
  call_id: 't1',
  agent: 'frank',
  session_id: 's1',
  tool: 'terminal',
  kind: 'email',
  summary: 'Email to anna@example.com: Quote',
  detail: { to: 'anna@example.com', subject: 'Quote', body: 'Dear Anna', command: 'agentmail send' },
  asked_at: '2026-11-16T00:10:00Z',
  outcome: null,
  decided_at: null,
  id: 7
}

const REQUEST = {
  id: '7',
  callId: 't1',
  agentId: 'frank',
  sessionId: 's1',
  kind: 'email',
  summary: 'Email to anna@example.com: Quote',
  to: 'anna@example.com',
  subject: 'Quote',
  body: 'Dear Anna',
  command: 'agentmail send',
  askedAt: '2026-11-16T00:10:00Z',
  outcome: null,
  decidedAt: null
}

let rest: ReturnType<typeof vi.fn>

beforeEach(() => {
  rest = vi.fn()
  bindBrainApi(rest as unknown as Rest)
})

describe('booksApi', () => {
  it("asks for the day's spending and returns it in the screen's shape", async () => {
    rest.mockResolvedValue({
      company: 0.42,
      by_agent: { frank: 0.3, default: 0.12 },
      unpriced_calls: 2,
      unpriced_models: ['x/unknown'],
      unpriced_by_agent: { frank: 2 },
      budgets: { company_per_day: 2, agent_per_day: null },
      reached: { which: 'company', budget: 2, spent: 2.03 },
      paused_agents: ['frank']
    })

    const spend = await booksApi.spend(DAY)

    expect(rest).toHaveBeenCalledWith('/spend?today_from=2026-11-15T15%3A00%3A00Z&profile=default', undefined)
    expect(spend).toEqual({
      company: 0.42,
      byAgent: { frank: 0.3, default: 0.12 },
      unpricedCalls: 2,
      unpricedModels: ['x/unknown'],
      unpricedByAgent: { frank: 2 },
      onPlanCalls: 0,
      onPlanByAgent: {},
      budgets: { companyPerDay: 2, agentPerDay: null },
      reached: { which: 'company', budget: 2, spent: 2.03 },
      pausedAgents: ['frank']
    })
  })

  it('keeps "nobody has reached a Budget" as null', async () => {
    rest.mockResolvedValue({
      company: 0,
      by_agent: {},
      unpriced_calls: 0,
      unpriced_models: [],
      budgets: { company_per_day: 2, agent_per_day: 1 },
      reached: null,
      paused_agents: []
    })

    expect((await booksApi.spend(DAY)).reached).toBeNull()
  })

  it('sends only the Budgets that were changed', async () => {
    rest.mockResolvedValue({ budgets: { company_per_day: 2.5, agent_per_day: 1 } })

    const budgets = await booksApi.setBudgets({ companyPerDay: 2.5 })

    expect(rest).toHaveBeenCalledWith('/budgets?profile=default', { method: 'PUT', body: { company_per_day: 2.5 } })
    expect(budgets).toEqual({ companyPerDay: 2.5, agentPerDay: 1 })
  })

  it('sends null for "no limit", which is not the same as leaving a Budget out', async () => {
    rest.mockResolvedValue({ budgets: { company_per_day: 2, agent_per_day: null } })

    await booksApi.setBudgets({ agentPerDay: null })

    expect(rest).toHaveBeenCalledWith('/budgets?profile=default', { method: 'PUT', body: { agent_per_day: null } })
  })

  it("asks for what waits and what was decided today, in the screen's shape", async () => {
    rest.mockResolvedValue({
      waiting: [WIRE_REQUEST],
      decided: [{ ...WIRE_REQUEST, call_id: 't0', outcome: 'declined', decided_at: '2026-11-16T00:05:00Z' }]
    })

    const list = await booksApi.approvals(DAY)

    expect(rest).toHaveBeenCalledWith('/approvals?today_from=2026-11-15T15%3A00%3A00Z&profile=default', undefined)
    expect(list.waiting).toEqual([REQUEST])
    expect(list.decided).toEqual([{ ...REQUEST, callId: 't0', outcome: 'declined', decidedAt: '2026-11-16T00:05:00Z' }])
  })

  it('reads a request whose details are missing as empty text, not as an error', async () => {
    rest.mockResolvedValue({ waiting: [{ ...WIRE_REQUEST, detail: {} }], decided: [] })

    const [request] = (await booksApi.approvals(DAY)).waiting

    expect([request.to, request.subject, request.body, request.command]).toEqual(['', '', '', ''])
  })
})

describe('an add-on installed before requests had a number of their own', () => {
  it('still tells two requests apart, by conversation and tool call', async () => {
    const { id: _id, ...old } = WIRE_REQUEST
    rest.mockResolvedValue({ waiting: [old, { ...old, session_id: 's2' }], decided: [] })

    const list = await booksApi.approvals(DAY)

    expect(list.waiting.map(request => request.id)).toEqual(['s1:t1', 's2:t1'])
  })

  it('reads spending that names no unpriced calls per Agent', async () => {
    rest.mockResolvedValue({
      company: 0,
      by_agent: {},
      unpriced_calls: 1,
      unpriced_models: ['x/unknown'],
      budgets: { company_per_day: 2, agent_per_day: 1 },
      reached: null,
      paused_agents: []
    })

    expect((await booksApi.spend(DAY)).unpricedByAgent).toEqual({})
  })
})

describe('the limit of runs on the plan', () => {
  it('comes with the day\'s spending when the engine reports it, and is sent like a Budget', async () => {
    const rest = vi.fn(async (path: string, opts?: { method?: string; body?: unknown }) =>
      opts?.method === 'PUT'
        ? { budgets: { company_per_day: 2, agent_per_day: 1 }, plan_runs_per_day: 40 }
        : {
            company: 0,
            by_agent: {},
            unpriced_calls: 0,
            unpriced_models: [],
            budgets: { company_per_day: 2, agent_per_day: 1 },
            reached: null,
            paused_agents: [],
            plan_runs: { limit: null, used: 7 }
          }
    )

    bindBrainApi(rest as never)

    const spend = await booksApi.spend('2026-11-16T15:00:00Z')

    expect(spend.budgets.planRunsPerDay).toBeNull()
    expect(spend.planRunsUsed).toBe(7)
    expect((await booksApi.setBudgets({ planRunsPerDay: 40 })).planRunsPerDay).toBe(40)
    expect(rest.mock.calls.at(-1)?.[1]).toEqual({ method: 'PUT', body: { plan_runs_per_day: 40 } })
  })
})

describe('a card for what an Agent added to a folder’s hidden history', () => {
  it('is told apart by the field the add-on sends, never by its call id', async () => {
    const { isHistoryHold } = await import('./api')

    expect(isHistoryHold({ hold: true })).toBe(true)
    expect(isHistoryHold({ hold: false })).toBe(false)
    expect(isHistoryHold({})).toBe(false)

    rest.mockResolvedValue({
      waiting: [{ ...WIRE_REQUEST, call_id: 'toolu_1:history' }, { ...WIRE_REQUEST, id: 8, hold: true }],
      decided: []
    })
    const { waiting } = await booksApi.approvals(DAY)

    expect(waiting.map(isHistoryHold)).toEqual([false, true])
  })

  it("sends the Owner's keep or remove to the add-on's own door", async () => {
    rest.mockResolvedValue({ answered: 'keep' })

    expect(await booksApi.answerHold('12', 'keep')).toBe(true)
    expect(rest).toHaveBeenCalledWith('/history-holds/12?profile=default', { method: 'POST', body: { choice: 'keep' } })
  })
})

describe('a card of the wall around a team’s worker', () => {
  it('is marked by the field the add-on sends, and still answered as a hold', async () => {
    const { isHistoryHold } = await import('./api')

    rest.mockResolvedValue({ waiting: [{ ...WIRE_REQUEST, id: 9, hold: true, wall: true }, { ...WIRE_REQUEST, id: 8, hold: true }], decided: [] })
    const { waiting } = await booksApi.approvals(DAY)

    expect(waiting.map(request => request.wall === true)).toEqual([true, false])
    expect(waiting.map(isHistoryHold)).toEqual([true, true])
  })
})
