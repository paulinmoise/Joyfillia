import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { ApprovalRequest, Spend } from './api'

// What React Query would hand back for spending and for the requests, set per test.
const world = vi.hoisted(() => ({
  spend: { data: undefined as Spend | undefined, isError: false, refetch: vi.fn() },
  approvals: {
    data: undefined as undefined | { waiting: ApprovalRequest[]; decided: ApprovalRequest[] },
    isError: false,
    refetch: vi.fn()
  },
  options: [] as { queryKey: unknown[]; enabled: boolean; refetchInterval: number }[]
}))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')

  return {
    atom,
    useValue: useStore,
    useQuery: (options: { queryKey: unknown[]; enabled: boolean; refetchInterval: number }) => {
      world.options.push(options)

      return options.queryKey[2] === 'spend' ? world.spend : world.approvals
    },
    host: { state: { gateway: atom('open'), connectionId: atom('local') } }
  }
})

import { host as sdkHost } from '@hermes/plugin-sdk'

import { useApprovals, useSpend } from './useBooks'

const host = sdkHost as unknown as { state: { gateway: { set: (value: string) => void } } }

const SPEND: Spend = {
  company: 0.42,
  byAgent: { frank: 0.42 },
  unpricedCalls: 0,
  unpricedModels: [],
  unpricedByAgent: {},
  onPlanCalls: 0,
  onPlanByAgent: {},
  budgets: { companyPerDay: 2, agentPerDay: 1 },
  reached: null,
  pausedAgents: []
}

const REQUEST: ApprovalRequest = {
  id: '1',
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

beforeEach(() => {
  world.spend = { data: undefined, isError: false, refetch: vi.fn() }
  world.approvals = { data: undefined, isError: false, refetch: vi.fn() }
  world.options = []
  host.state.gateway.set('open')
})

afterEach(cleanup)

describe('useSpend', () => {
  it('knows no amount, and does not call that unreachable, until the first answer', () => {
    expect(renderHook(() => useSpend()).result.current).toMatchObject({ spend: null, unreachable: false })
  })

  it('gives the spending once there is an answer', () => {
    world.spend.data = SPEND

    expect(renderHook(() => useSpend()).result.current).toMatchObject({ spend: SPEND, unreachable: false })
  })

  it.each([
    ['the call fails', () => (world.spend.isError = true)],
    ['the connection to the engine is down', () => act(() => host.state.gateway.set('connecting'))]
  ])('keeps the last good answer and says it may be old when %s', (_name, breakIt) => {
    world.spend.data = SPEND
    const view = renderHook(() => useSpend())

    breakIt()
    world.spend.data = undefined
    view.rerender()

    expect(view.result.current).toMatchObject({ spend: SPEND, unreachable: true })
  })

  it('never turns a failed first call into an amount', () => {
    world.spend.isError = true

    expect(renderHook(() => useSpend()).result.current).toMatchObject({ spend: null, unreachable: true })
  })

  it('asks again every five seconds, and only while the engine is connected', () => {
    renderHook(() => useSpend())

    expect(world.options.at(-1)).toMatchObject({ enabled: true, refetchInterval: 5000 })

    act(() => host.state.gateway.set('connecting'))

    expect(world.options.at(-1)).toMatchObject({ enabled: false })
  })

  it('refreshes on request', () => {
    const view = renderHook(() => useSpend())

    view.result.current.refresh()

    expect(world.spend.refetch).toHaveBeenCalledTimes(1)
  })
})

describe('useApprovals', () => {
  it('has no list, and says so, until the first answer', () => {
    expect(renderHook(() => useApprovals()).result.current).toMatchObject({ waiting: [], decided: [], known: false, unreachable: false })
  })

  it('gives what waits and what was decided', () => {
    const decided = { ...REQUEST, callId: 't0', outcome: 'approved' as const }
    world.approvals.data = { waiting: [REQUEST], decided: [decided] }

    expect(renderHook(() => useApprovals()).result.current).toMatchObject({ waiting: [REQUEST], decided: [decided], known: true })
  })

  it('keeps the last list and says it may be old when the call fails', () => {
    world.approvals.data = { waiting: [REQUEST], decided: [] }
    const view = renderHook(() => useApprovals())

    world.approvals.isError = true
    world.approvals.data = undefined
    view.rerender()

    expect(view.result.current).toMatchObject({ waiting: [REQUEST], known: true, unreachable: true })
  })

  it('never shows an empty list as known when the first call fails', () => {
    world.approvals.isError = true

    expect(renderHook(() => useApprovals()).result.current).toMatchObject({ waiting: [], known: false, unreachable: true })
  })
})
