// The Company's and the Owner's names for the screens, kept fresh.
import { host, useQuery, useValue } from '@hermes/plugin-sdk'
import { useRef } from 'react'

import { type Company, staffApi } from './api'

const REFRESH_MS = 30_000

/** Null until the engine has given the names once. A call that fails keeps the last ones. */
export function useCompany(): Company | null {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)

  const query = useQuery({
    queryKey: ['joybot', 'company', connectionId],
    queryFn: () => staffApi.company(),
    enabled: socket === 'open',
    refetchInterval: REFRESH_MS
  })

  const lastGood = useRef<Company | null>(null)

  if (query.data !== undefined) {
    lastGood.current = query.data
  }

  return lastGood.current
}
