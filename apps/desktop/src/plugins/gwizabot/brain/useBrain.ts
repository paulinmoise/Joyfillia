// The Brain's data for the screens, kept fresh. A call that fails reads as an
// unreachable Brain, never as an empty one.
import { host, useQuery, useValue } from '@hermes/plugin-sdk'

import { brainApi, type Layer, type Memory, type Summary, type Workspace } from './api'
import { startOfToday } from './model'

const SUMMARY_MS = 10_000
const NONE: Workspace[] = []

function useSummaryQuery() {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)

  return useQuery({
    queryKey: ['gwizabot', 'brain', 'summary', connectionId],
    queryFn: () => brainApi.summary(startOfToday(new Date())),
    enabled: socket === 'open',
    refetchInterval: SUMMARY_MS
  })
}

/** Counts, Workspaces and who is connected. `summary` is null only until the first answer. */
export function useSummary(): { summary: null | Summary; refresh: () => void } {
  const query = useSummaryQuery()
  const summary: null | Summary = query.isError ? { reachable: false } : (query.data ?? null)

  return { summary, refresh: () => void query.refetch() }
}

/** The Workspace register, for anything that groups Agents. Empty until known. */
export function useWorkspaces(): Workspace[] {
  const { data } = useSummaryQuery()

  return data?.reachable ? data.workspaces : NONE
}

export interface MemoryFilter {
  query: string
  layer?: Layer
  workspaceId?: number
}

/** The Memories that match, newest first when nothing is searched. */
export function useMemories(filter: MemoryFilter): { memories: Memory[]; loading: boolean; failed: boolean; refresh: () => void } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)

  const query = useQuery({
    queryKey: ['gwizabot', 'brain', 'memories', connectionId, filter.query, filter.layer ?? null, filter.workspaceId ?? null],
    queryFn: () => brainApi.memories(filter),
    enabled: socket === 'open',
    refetchInterval: SUMMARY_MS,
    // Keep the last list on screen while the next one loads, so typing does not blank it.
    placeholderData: (previous: Memory[] | undefined) => previous
  })

  return {
    memories: query.data ?? [],
    loading: query.isPending,
    failed: query.isError,
    refresh: () => void query.refetch()
  }
}
