// One Workspace's Roadmap for the screens, kept fresh. A call that fails never reads as "no cards",
// and never takes away what was already shown.
import { host, useQuery, useQueryClient, useValue } from '@hermes/plugin-sdk'
import { useEffect, useRef, useState } from 'react'

import { type Card, roadmapApi } from './api'
import { inProgress } from './model'

/** Agents move their own cards while the page is open. */
const REFRESH_MS = 10_000

export function roadmapKey(workspaceId: null | number, connectionId: null | string | undefined) {
  return ['joybot', 'roadmap', workspaceId, connectionId] as const
}

/** `cards` is null until the engine has answered once. */
export function useRoadmap(workspaceId: null | number): { cards: Card[] | null; unreachable: boolean; refresh: () => void } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const client = useQueryClient()
  const lastGood = useRef<{ id: null | number; cards: Card[] } | null>(null)
  const queryKey = roadmapKey(workspaceId, connectionId)

  const query = useQuery({
    queryKey,
    queryFn: () => roadmapApi.cards(workspaceId as number),
    enabled: socket === 'open' && workspaceId !== null,
    refetchInterval: REFRESH_MS
  })

  if (query.data !== undefined) {
    lastGood.current = { id: workspaceId, cards: query.data }
  }

  const kept = lastGood.current?.id === workspaceId ? lastGood.current.cards : null

  return {
    cards: kept,
    unreachable: socket !== 'open' || query.isError,
    refresh: () => void client.invalidateQueries({ queryKey: ['joybot', 'roadmap'] })
  }
}

/** How many of that Workspace's cards are In progress, for the list beside the rail. Asked of the
 *  engine directly, not through the page's query: the list is drawn where no query client may be.
 *  0 until the engine has answered, and kept as it was when a call fails. */
export function useInProgress(workspaceId: number): number {
  const [count, setCount] = useState<{ id: number; n: number } | null>(null)

  useEffect(() => {
    let live = true

    const ask = () =>
      roadmapApi.cards(workspaceId).then(
        cards => live && setCount({ id: workspaceId, n: inProgress(cards) }),
        () => {} // the count stays as it was; the page itself says when the Roadmap cannot be read
      )

    void ask()
    const timer = setInterval(ask, REFRESH_MS)

    return () => {
      live = false
      clearInterval(timer)
    }
  }, [workspaceId])

  return count?.id === workspaceId ? count.n : 0
}
