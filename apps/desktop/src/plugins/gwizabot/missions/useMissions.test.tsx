import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { MissionLine, MissionPage, MissionState } from './api'

type Answer<T> = { data: T | undefined; isError: boolean; error: unknown; refetch: ReturnType<typeof vi.fn> }
type Options = {
  queryKey: unknown[]
  enabled: boolean
  refetchInterval: (asked: { state: { data: unknown } }) => false | number
  queryFn: () => unknown
}

/** How long until the hook asks again, given the answer it got last. */
const pace = (answer: unknown) => world.options.at(-1)!.refetchInterval({ state: { data: answer } })

// What React Query would hand back for the list and for one Mission's page, set per test.
const world = vi.hoisted(() => ({
  list: { data: undefined, isError: false, error: null, refetch: vi.fn() } as Answer<{ missions: MissionLine[]; board: boolean }>,
  page: { data: undefined, isError: false, error: null, refetch: vi.fn() } as Answer<MissionPage>,
  options: [] as Options[],
  setQueryData: vi.fn()
}))

const api = vi.hoisted(() => ({ list: vi.fn(), page: vi.fn() }))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')

  return {
    atom,
    useValue: useStore,
    useQuery: (options: Options) => {
      world.options.push(options)

      return options.queryKey[2] === 'list' ? world.list : world.page
    },
    useQueryClient: () => ({ setQueryData: world.setQueryData }),
    host: { state: { gateway: atom('open'), connectionId: atom('local') } }
  }
})
vi.mock('./api', async original => ({ ...(await original<Record<string, unknown>>()), missionsApi: api }))

import { host as sdkHost } from '@hermes/plugin-sdk'

import { useMission, useMissions } from './useMissions'

const host = sdkHost as unknown as { state: { gateway: { set: (value: string) => void } } }

const mission = (state: MissionState, id = 3) => ({
  id,
  sentence: 'Compare two suppliers',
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
  planRefusals: 0,
  round: 1
})

const line = (state: MissionState, id = 3): MissionLine => ({
  mission: mission(state, id),
  board: true,
  waitingReason: null,
  tasksTotal: 2,
  tasksDone: 1,
  working: [],
  reviewer: 'teta'
})

const page = (state: MissionState): MissionPage => ({
  mission: mission(state),
  board: true,
  waitingReason: null,
  tasks: [],
  review: null,
  verdict: null,
  cost: { company: 0, byAgent: {}, unpricedCalls: 0, unpricedModels: [], unpricedByAgent: {}, onPlanCalls: 0, onPlanByAgent: {} },
  earlier: []
})

beforeEach(() => {
  world.list = { data: undefined, isError: false, error: null, refetch: vi.fn() }
  world.page = { data: undefined, isError: false, error: null, refetch: vi.fn() }
  world.options = []
  world.setQueryData.mockClear()
  host.state.gateway.set('open')
})

afterEach(cleanup)

describe('useMissions', () => {
  it('has no list, and says so, until the first answer', () => {
    expect(renderHook(() => useMissions()).result.current).toMatchObject({ lines: [], known: false, board: true, unreachable: false })
  })

  it('gives the Missions and whether the task board answered', () => {
    world.list.data = { missions: [line('working')], board: false }

    expect(renderHook(() => useMissions()).result.current).toMatchObject({ lines: [line('working')], known: true, board: false })
  })

  it.each([
    ['the call fails', () => (world.list.isError = true)],
    ['the connection to the engine is down', () => act(() => host.state.gateway.set('connecting'))]
  ])('keeps the last good list on screen and says it may be old when %s', (_name, breakIt) => {
    world.list.data = { missions: [line('working')], board: true }
    const view = renderHook(() => useMissions())

    breakIt()
    world.list.data = undefined
    view.rerender()

    expect(view.result.current).toMatchObject({ lines: [line('working')], known: true, unreachable: true })
  })

  it('never shows "no Missions" as known when the first call fails', () => {
    world.list.isError = true

    expect(renderHook(() => useMissions()).result.current).toMatchObject({ lines: [], known: false, unreachable: true })
  })

  it('asks again every five seconds while a Mission is not finished, and only while the engine is connected', () => {
    renderHook(() => useMissions())

    expect(world.options.at(-1)).toMatchObject({ enabled: true })
    expect(pace({ missions: [line('stopped', 1), line('working', 2)], board: true })).toBe(5000)

    act(() => host.state.gateway.set('connecting'))

    expect(world.options.at(-1)).toMatchObject({ enabled: false })
  })

  it('asks less often once every Mission is finished, and before the first answer asks at once', () => {
    renderHook(() => useMissions())

    expect(pace(undefined)).toBe(5000)
    expect(pace({ missions: [line('stopped', 1), line('accepted', 2)], board: true })).toBe(30000)
    expect(pace({ missions: [], board: true })).toBe(30000)
  })

  it("asks from the start of the Owner's own day", () => {
    renderHook(() => useMissions())
    world.options.at(-1)!.queryFn()

    expect(api.list).toHaveBeenCalledWith(expect.stringMatching(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/))
  })

  it('refreshes on request', () => {
    const view = renderHook(() => useMissions())

    view.result.current.refresh()

    expect(world.list.refetch).toHaveBeenCalledTimes(1)
  })
})

describe('useMission', () => {
  it('has no page until the first answer', () => {
    expect(renderHook(() => useMission(3)).result.current).toMatchObject({ page: null, missing: false, unreachable: false })
  })

  it('gives the page of that Mission', () => {
    world.page.data = page('working')
    const view = renderHook(() => useMission(3))

    expect(view.result.current.page).toEqual(page('working'))
    world.options.at(-1)!.queryFn()
    expect(api.page).toHaveBeenCalledWith(3)
    expect(world.options.at(-1)!.queryKey).toEqual(['gwizabot', 'missions', 'page', 3, 'local'])
  })

  it('keeps the last good page on screen and says it may be old when a call fails', () => {
    world.page.data = page('working')
    const view = renderHook(() => useMission(3))

    world.page.isError = true
    world.page.error = new Error('503: {"detail":"The Brain could not be reached."}')
    world.page.data = undefined
    view.rerender()

    expect(view.result.current).toMatchObject({ page: page('working'), missing: false, unreachable: true })
  })

  it('says a Mission is missing only when the engine says there is none', () => {
    world.page.isError = true
    world.page.error = new Error('404: {"detail":"There is no Mission 9."}')

    expect(renderHook(() => useMission(9)).result.current).toMatchObject({ page: null, missing: true })
  })

  it('asks nothing for a page with no Mission number', () => {
    expect(renderHook(() => useMission(null)).result.current).toMatchObject({ page: null, missing: true })
    expect(world.options.at(-1)).toMatchObject({ enabled: false })
  })

  it('asks again every five seconds while the Mission is not finished, and stops when it is', () => {
    renderHook(() => useMission(3))

    expect([pace(undefined), pace(page('in_review')), pace(page('failed'))]).toEqual([5000, 5000, 5000])
    expect([pace(page('accepted')), pace(page('stopped'))]).toEqual([false, false])
  })

  it('shows at once a page an action handed back', () => {
    const view = renderHook(() => useMission(3))

    view.result.current.show(page('stopped'))

    expect(world.setQueryData).toHaveBeenCalledWith(['gwizabot', 'missions', 'page', 3, 'local'], page('stopped'))
  })

  it('never carries one Mission over to the page of another', () => {
    world.page.data = page('working')
    const view = renderHook(({ id }) => useMission(id), { initialProps: { id: 3 } })

    world.page.data = undefined
    view.rerender({ id: 4 })

    expect(view.result.current.page).toBeNull()
  })
})
