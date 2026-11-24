// The installed plugins for the screens, as one query that the page, the menu and the tabs share. A call
// that fails never reads as an empty shelf, and never takes away what was already shown.
import { host, useQuery, useQueryClient, useValue } from '@hermes/plugin-sdk'
import { useRef } from 'react'

import { type Plugin, pluginsApi } from './api'

export interface PluginShelf {
  plugins: Plugin[]
  /** Rows the add-on gave that could not be read whole, and so are not in `plugins`. */
  unreadable: number
}

/** `shelf` is null until the add-on has answered once. */
export function usePlugins(): { shelf: PluginShelf | null; unreachable: boolean; refresh: () => void } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const client = useQueryClient()
  const lastGood = useRef<PluginShelf | null>(null)

  const query = useQuery({
    queryKey: ['joybot', 'plugins', connectionId],
    queryFn: () => pluginsApi.list(),
    enabled: socket === 'open'
  })

  if (query.data !== undefined) {
    lastGood.current = query.data
  }

  return {
    shelf: lastGood.current,
    unreachable: socket !== 'open' || query.isError,
    refresh: () => void client.invalidateQueries({ queryKey: ['joybot', 'plugins'] })
  }
}
