// The Library's shelf for the screen, with what one Workspace has added. A call that fails never reads
// as an empty shelf, and never takes away what was already shown.
import { host, useQuery, useQueryClient, useValue } from '@hermes/plugin-sdk'
import { useRef } from 'react'

import { libraryApi, type LibraryItem } from './api'

interface Shelf {
  items: LibraryItem[]
  added: string[]
}

/** `shelf` is null until the engine has answered once. */
export function useLibrary(workspaceId: null | number): { shelf: Shelf | null; unreachable: boolean; refresh: () => void } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const client = useQueryClient()
  const lastGood = useRef<{ id: null | number; shelf: Shelf } | null>(null)

  const query = useQuery({
    queryKey: ['joybot', 'library', workspaceId, connectionId],
    queryFn: () => libraryApi.shelf(workspaceId),
    enabled: socket === 'open'
  })

  if (query.data !== undefined) {
    lastGood.current = { id: workspaceId, shelf: query.data }
  }

  return {
    shelf: lastGood.current?.id === workspaceId ? lastGood.current.shelf : null,
    unreachable: socket !== 'open' || query.isError,
    refresh: () => void client.invalidateQueries({ queryKey: ['joybot', 'library'] })
  }
}
