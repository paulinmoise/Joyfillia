// Spending and Approval requests for the screens, kept fresh. A call that fails never reads as
// "nothing spent" or "nothing waiting", and never takes away what was already shown.
import { host, useQuery, useValue } from '@hermes/plugin-sdk'
import { useRef } from 'react'

import { startOfToday } from '../brain/model'

import { type ApprovalRequest, booksApi, type Spend } from './api'

const REFRESH_MS = 5_000
const NONE: ApprovalRequest[] = []

/** The last answer the engine gave for `name`, null until there is one, and whether it may be old. */
export function useLastGood<T>(name: string, ask: () => Promise<T>): { data: null | T; unreachable: boolean; refresh: () => void } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)

  const query = useQuery({
    queryKey: ['joybot', 'books', name, connectionId],
    queryFn: ask,
    enabled: socket === 'open',
    refetchInterval: REFRESH_MS
  })

  const lastGood = useRef<null | T>(null)

  if (query.data !== undefined) {
    lastGood.current = query.data
  }

  return { data: lastGood.current, unreachable: socket !== 'open' || query.isError, refresh: () => void query.refetch() }
}

/** Today's spending against the Budgets. `spend` is null until it is known: never show that as $0. */
export function useSpend(): { spend: null | Spend; unreachable: boolean; refresh: () => void } {
  // The day is worked out at each call, so the total starts again at the Owner's own midnight.
  const { data, unreachable, refresh } = useLastGood('spend', () => booksApi.spend(startOfToday(new Date())))

  return { spend: data, unreachable, refresh }
}

/** What waits for the Owner and what was decided today. `known` is false until the engine has answered once. */
export function useApprovals(): {
  waiting: ApprovalRequest[]
  decided: ApprovalRequest[]
  known: boolean
  unreachable: boolean
  refresh: () => void
} {
  const { data, unreachable, refresh } = useLastGood('approvals', () => booksApi.approvals(startOfToday(new Date())))

  return { waiting: data?.waiting ?? NONE, decided: data?.decided ?? NONE, known: data !== null, unreachable, refresh }
}
