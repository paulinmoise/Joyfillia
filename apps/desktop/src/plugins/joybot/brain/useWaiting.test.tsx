import { focusManager, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, renderHook } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Memory, NoteChange, TidyProposal } from './api'

const api = vi.hoisted(() => ({ noteChanges: vi.fn(), tidy: vi.fn() }))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')
  const query = await import('@tanstack/react-query')

  return {
    useValue: useStore,
    useQuery: query.useQuery,
    useQueryClient: query.useQueryClient,
    host: { state: { gateway: atom('open'), connectionId: atom('local') } }
  }
})
vi.mock('./api', () => ({ brainApi: api }))

import { useBrainWaiting } from './useWaiting'

const PROPOSAL: TidyProposal = { id: 4, kind: 'same', memories: [] as Memory[], madeAt: '', shown: 'd4' }
const CHANGE = (file: string): NoteChange => ({ file, page: null, digest: file, changedAt: '', readable: true, lines: [] })

function ask(ids: number[], options?: { nightSeldom: boolean }) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={client}>{children}</QueryClientProvider>

  return renderHook(() => useBrainWaiting(ids, options), { wrapper })
}

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))

beforeEach(() => {
  vi.useFakeTimers()
  api.tidy.mockResolvedValue({ night: null, proposals: [PROPOSAL] })
  api.noteChanges.mockImplementation(async (id: number) => (id === 2 ? [CHANGE('Prices.md'), CHANGE('Goals.md')] : []))
})

afterEach(() => {
  cleanup()
  focusManager.setFocused(undefined)
  vi.useRealTimers()
  vi.clearAllMocks()
})

describe('what waits for the person in the Brain', () => {
  it('counts the night’s questions and the changed notes of the Workspaces asked for', async () => {
    const { result } = ask([2, 3])
    await pass(0)

    expect(result.current.count).toBe(3)
    expect(result.current.notes[2].map(change => change.file)).toEqual(['Prices.md', 'Goals.md'])
    expect(api.noteChanges.mock.calls).toEqual([[2], [3]])
  })

  it('has the night’s questions when no Workspace has a folder', async () => {
    const { result } = ask([])
    await pass(0)

    expect(result.current.count).toBe(1)
    expect(api.noteChanges).not.toHaveBeenCalled()
  })

  it('counts nothing while the Brain cannot be read, and keeps what was read for the cards', async () => {
    const { result } = ask([2])
    await pass(0)
    api.tidy.mockRejectedValue(new Error('down'))
    api.noteChanges.mockRejectedValue(new Error('down'))
    await pass(10_000)
    // react-query tells its watchers a tick later.
    await pass(1)

    expect(result.current.count).toBe(0)
    expect(result.current.proposals).toHaveLength(1)
    expect(result.current.notes[2]).toHaveLength(2)
  })

  it('counts the night’s questions though the only Workspace’s notes cannot be read', async () => {
    api.noteChanges.mockRejectedValue(new Error('the folder is away'))
    const { result } = ask([2])
    await pass(1)

    expect(result.current.count).toBe(1)
  })

  it('still counts the rest when one Workspace’s notes cannot be read', async () => {
    api.noteChanges.mockImplementation(async (id: number) => {
      if (id === 3) {
        throw new Error('no folder')
      }

      return [CHANGE('Prices.md')]
    })
    const { result } = ask([2, 3])
    await pass(0)

    expect(result.current.count).toBe(2)
  })

  it('asks about notes every 10 seconds, and about the night far less often where that is wanted', async () => {
    ask([2], { nightSeldom: true })
    await pass(0)
    await pass(60_000)

    expect(api.noteChanges.mock.calls.length).toBe(7)
    expect(api.tidy.mock.calls.length).toBe(1)
  })

  it('asks nothing while the window is not seen', async () => {
    ask([2])
    await pass(0)
    focusManager.setFocused(false)
    await pass(60_000)

    expect(api.noteChanges).toHaveBeenCalledTimes(1)
    expect(api.tidy).toHaveBeenCalledTimes(1)
  })
})
