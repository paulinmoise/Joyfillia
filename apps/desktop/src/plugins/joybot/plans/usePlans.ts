// The AI accounts for the screens, kept fresh. A call that fails never takes away what was shown.
import { host, useQuery, useValue } from '@hermes/plugin-sdk'
import { useRef } from 'react'

import { startOfToday } from '../brain/model'

import { type Plans, plansApi } from './api'

const REFRESH_MS = 5_000
/** While the Owner is signing in in his browser, the page should turn as soon as he has finished. */
const SIGNING_IN_MS = 2_000

/** `plans` is null until the engine has answered once. */
export function usePlans(): { plans: null | Plans; unreachable: boolean; refresh: () => Promise<void> } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const lastGood = useRef<null | Plans>(null)

  const query = useQuery({
    queryKey: ['joybot', 'plans', connectionId],
    queryFn: () => plansApi.plans(startOfToday(new Date()), lastGood.current?.chat.signingIn === 'waiting'),
    enabled: socket === 'open',
    refetchInterval: found => (found.state.data?.chat.signingIn === 'waiting' ? SIGNING_IN_MS : REFRESH_MS)
  })

  if (query.data !== undefined) {
    lastGood.current = query.data
  }

  return {
    plans: lastGood.current,
    unreachable: socket !== 'open' || query.isError,
    refresh: async () => {
      await query.refetch()
    }
  }
}
