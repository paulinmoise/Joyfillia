// The AI accounts for the screens, kept fresh. A call that fails never takes away what was shown.
import { host, useQuery, useValue } from '@hermes/plugin-sdk'
import { useRef } from 'react'

import { startOfToday } from '../brain/model'

import { type Plans, plansApi } from './api'

const REFRESH_MS = 5_000
/** While the Owner is signing in in his browser, the page should turn as soon as he has finished. */
const SIGNING_IN_MS = 2_000

/**
 * `plans` is null until the engine has answered once. The engine remembers what it found of the
 * programs for a few minutes, because asking starts each of them; the first look of a page, and
 * `refresh(true)`, ask them again.
 */
export function usePlans(): { plans: null | Plans; unreachable: boolean; refresh: (fresh?: boolean) => Promise<void> } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const lastGood = useRef<null | Plans>(null)
  const wantFresh = useRef(true)

  const query = useQuery({
    queryKey: ['joybot', 'plans', connectionId],
    queryFn: () => {
      const fresh = wantFresh.current || lastGood.current?.chat.signingIn === 'waiting'

      wantFresh.current = false

      return plansApi.plans(startOfToday(new Date()), fresh)
    },
    enabled: socket === 'open',
    refetchInterval: found => (found.state.data?.chat.signingIn === 'waiting' ? SIGNING_IN_MS : REFRESH_MS)
  })

  if (query.data !== undefined) {
    lastGood.current = query.data
  }

  return {
    plans: lastGood.current,
    unreachable: socket !== 'open' || query.isError,
    refresh: async (fresh = false) => {
      wantFresh.current = fresh
      await query.refetch()
    }
  }
}
