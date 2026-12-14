// The Brain's data for the screens, kept fresh. A call that fails reads as an
// unreachable Brain, never as an empty one, and never takes away what was already shown.
import { atom, host, useQuery, useQueryClient, useValue } from '@hermes/plugin-sdk'
import { useRef } from 'react'

import { type AttachReport, brainApi, type Layer, type Memory, type Summary, type Workspace } from './api'
import { startOfToday } from './model'

const REFRESH_MS = 10_000
const NONE: Workspace[] = []

type Reachable = Extract<Summary, { reachable: true }>

function useSummaryState(): { summary: null | Reachable; unreachable: boolean; refetch: () => unknown } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)

  const query = useQuery({
    queryKey: ['joybot', 'brain', 'summary', connectionId],
    queryFn: () => brainApi.summary(startOfToday(new Date())),
    enabled: socket === 'open',
    refetchInterval: REFRESH_MS
  })

  // The last answer that came from a store that opened. An old answer is still worth showing,
  // marked as old, while the Brain cannot be reached: a blank screen would lose the Owner's place.
  const lastGood = useRef<null | Reachable>(null)

  if (query.data?.reachable) {
    lastGood.current = query.data
  }

  const unreachable = socket !== 'open' || query.isError || query.data?.reachable === false

  return { summary: lastGood.current, unreachable, refetch: query.refetch }
}

/** Counts, Workspaces and who is connected. `summary` is the last good answer, null until
 *  there is one. `unreachable` is true while that answer may be old.
 *
 *  `refresh` is the screen's one road after any change (a Memory added, moved or removed, a card
 *  answered, a Workspace saved): everything the Brain shows is asked again, the counts, the List,
 *  the pages and the map. Every query of the Brain lives under `['joybot', 'brain']`. */
export function useSummary(): { summary: null | Reachable; unreachable: boolean; refresh: () => void } {
  const { summary, unreachable } = useSummaryState()
  const client = useQueryClient()

  return { summary, unreachable, refresh: () => void client.invalidateQueries({ queryKey: ['joybot', 'brain'] }) }
}

/** The home folder the add-on tells (brief 275, part B, slice 2), or null while it is not known. The same read as the
 *  rest of the summary: no new question of the add-on. */
export function useHomeFolder(): null | string {
  return useSummaryState().summary?.home ?? null
}

/** The Workspace register, for anything that groups Agents. Empty until known. */
export function useWorkspaces(): Workspace[] {
  return useSummaryState().summary?.workspaces ?? NONE
}

export interface MemoryFilter {
  query: string
  layer?: Layer
  workspaceId?: number
}

/** The Memories that match, newest first when nothing is searched. `loading` is true only
 *  while there is no list at all yet. */
export function useMemories(filter: MemoryFilter): { memories: Memory[]; loading: boolean; failed: boolean; refresh: () => void } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)

  const query = useQuery({
    queryKey: ['joybot', 'brain', 'memories', connectionId, filter.query, filter.layer ?? null, filter.workspaceId ?? null],
    queryFn: () => brainApi.memories(filter),
    enabled: socket === 'open',
    refetchInterval: REFRESH_MS,
    // Keep the last list on screen while the next one loads, so typing does not blank it.
    placeholderData: (previous: Memory[] | undefined) => previous
  })

  return {
    memories: query.data ?? [],
    loading: query.data === undefined && !query.isError,
    failed: query.isError,
    refresh: () => void query.refetch()
  }
}

/** The Agents the last attempt to connect to the Brain failed for. */
const $attachFailed = atom<string[]>([])

/** Keeps what the engine said after connecting the Agents, so a failed one can be named. */
export function noteAttach(report: AttachReport): void {
  $attachFailed.set(report.failed.map(failure => failure.agent))
}

export function useAttachFailed(): string[] {
  return useValue($attachFailed)
}
