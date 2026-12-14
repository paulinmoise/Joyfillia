import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Summary } from './api'

type Reachable = Extract<Summary, { reachable: true }>

// What React Query would hand back for the summary and for the Memories, set per test.
const world = vi.hoisted(() => ({
  summary: { data: undefined as Summary | undefined, isError: false, refetch: vi.fn() },
  memories: { data: undefined as unknown[] | undefined, isError: false, isPending: false, refetch: vi.fn() },
  invalidate: vi.fn()
}))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')

  return {
    atom,
    useValue: useStore,
    useQuery: (options: { queryKey: unknown[] }) => (options.queryKey[2] === 'summary' ? world.summary : world.memories),
    useQueryClient: () => ({ invalidateQueries: world.invalidate }),
    host: { state: { gateway: atom('open'), connectionId: atom('local') } }
  }
})

import { host as sdkHost } from '@hermes/plugin-sdk'

import { noteAttach, useAttachFailed, useMemories, useSummary, useWorkspaces } from './useBrain'

const host = sdkHost as unknown as { state: { gateway: { set: (value: string) => void } } }

const GOOD: Reachable = {
  reachable: true,
  version: 6,
  company: 2,
  workspace: 3,
  newToday: 1,
  workspaces: [{ id: 1, name: 'Bakery', memberIds: ['frank'], readerIds: [], memoryCount: 3 }],
  connected: {},
  problem: null
}

beforeEach(() => {
  world.summary = { data: undefined, isError: false, refetch: vi.fn() }
  world.memories = { data: undefined, isError: false, isPending: false, refetch: vi.fn() }
  host.state.gateway.set('open')
})

afterEach(cleanup)

describe('useSummary', () => {
  it('asks again for everything the Brain shows (summary, Memories, notes, map) in one call', () => {
    const view = renderHook(() => useSummary())

    view.result.current.refresh()

    expect(world.invalidate).toHaveBeenCalledTimes(1)
    expect(world.invalidate).toHaveBeenCalledWith({ queryKey: ['joybot', 'brain'] })
  })

  it('knows nothing, and does not call that unreachable, until the first answer', () => {
    expect(renderHook(() => useSummary()).result.current).toMatchObject({ summary: null, unreachable: false })
  })

  it('gives the answer once there is one', () => {
    world.summary.data = GOOD

    expect(renderHook(() => useSummary()).result.current).toMatchObject({ summary: GOOD, unreachable: false })
  })

  it.each([
    ['the call fails', () => (world.summary.isError = true)],
    ['the engine says the store will not open', () => (world.summary.data = { reachable: false })],
    ['the connection to the engine is down', () => act(() => host.state.gateway.set('connecting'))]
  ])('keeps the last good answer and says it may be old when %s', (_name, breakIt) => {
    world.summary.data = GOOD
    const view = renderHook(() => useSummary())

    breakIt()
    view.rerender()

    expect(view.result.current).toMatchObject({ summary: GOOD, unreachable: true })
  })

  it('is unreachable with nothing to show when the first call already fails', () => {
    world.summary.isError = true

    expect(renderHook(() => useSummary()).result.current).toMatchObject({ summary: null, unreachable: true })
  })
})

describe('useWorkspaces', () => {
  it('keeps the Workspaces it knew while the Brain cannot be reached, so the sidebar keeps its groups', () => {
    world.summary.data = GOOD
    const view = renderHook(() => useWorkspaces())

    world.summary.data = { reachable: false }
    view.rerender()

    expect(view.result.current.map(workspace => workspace.name)).toEqual(['Bakery'])
  })
})

describe('useMemories', () => {
  it('keeps the last list while the Brain cannot be reached', () => {
    world.memories.data = [{ id: 1 }]
    const view = renderHook(() => useMemories({ query: '' }))

    world.memories.isError = true
    view.rerender()

    expect(view.result.current).toMatchObject({ memories: [{ id: 1 }], failed: true })
  })
})

describe('noteAttach', () => {
  it('remembers which Agents the last attempt to connect failed for', () => {
    const view = renderHook(() => useAttachFailed())

    act(() => noteAttach({ attached: [], unchanged: [], failed: [{ agent: 'frank', reason: 'OSError' }] }))
    expect(view.result.current).toEqual(['frank'])

    act(() => noteAttach({ attached: ['frank'], unchanged: [], failed: [] }))
    expect(view.result.current).toEqual([])
  })
})
