// Whether the Owner has been through GwizaBot's first run. Asked of the engine once it is
// up, and kept for the whole window: the sidebar, the welcome and Hermes's own first-run
// screen all read the same answer.
import { atom, host, useQuery, useValue } from '@hermes/plugin-sdk'
import { useEffect } from 'react'

import { staffApi } from '../staff/api'

const REFRESH_MS = 5_000

/** Null until the engine has answered. */
export const $setupDone = atom<boolean | null>(null)

/** The first run was finished (or asked for again) in this window a moment ago. */
export function noteSetupDone(done: boolean): void {
  $setupDone.set(done)
}

/** The engine's answer, null until there is one. Asks every few seconds until it has it;
 *  an engine that cannot be asked is "not known", never "not done". */
export function useSetupDone(): boolean | null {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const known = useValue($setupDone)

  const query = useQuery({
    queryKey: ['gwizabot', 'setup', connectionId],
    queryFn: () => staffApi.setup(),
    enabled: socket === 'open' && known === null,
    refetchInterval: REFRESH_MS
  })

  const answer = query.data

  useEffect(() => {
    // What this window noted itself is newer than an answer that was already on its way.
    if (answer !== undefined && $setupDone.get() === null) {
      $setupDone.set(answer)
    }
  }, [answer])

  return known ?? answer ?? null
}

/** Whether Hermes's own first-run screen (its provider picker) may be on screen. It covers the
 *  whole window from the first frame, even before it knows whether it is needed, so it is kept
 *  out until GwizaBot's first run is known to be done: that first run has its own step for
 *  connecting a model. `askedFor`: the Owner opened the picker, or a message could not be sent
 *  for want of a model; then it shows as it always did. */
export function useHermesPickerAllowed(askedFor: boolean): boolean {
  return useValue($setupDone) === true || askedFor
}
