// Missions for the screens, kept fresh. A call that fails never reads as "no Missions", and
// never takes away what was already shown.
import { host, useQuery, useQueryClient, useValue } from '@hermes/plugin-sdk'
import { useRef } from 'react'

import { startOfToday } from '../brain/model'

import { type MissionLine, type MissionPage, missionsApi } from './api'
import { isFinished } from './model'

/** While a Mission is not finished. */
const REFRESH_MS = 5_000
/** While every Mission on the list is finished: only another window could add one. */
const IDLE_REFRESH_MS = 30_000
const NONE: MissionLine[] = []

/** The Missions that are not finished, then today's finished ones. `known` is false until the
 *  engine has answered once. `board` is false when the task board could not be reached. */
export function useMissions(): { lines: MissionLine[]; known: boolean; board: boolean; unreachable: boolean; refresh: () => void } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const lastGood = useRef<null | { missions: MissionLine[]; board: boolean }>(null)

  const query = useQuery({
    queryKey: ['gwizabot', 'missions', 'list', connectionId],
    // The day is worked out at each call, so "finished today" follows the Owner's own midnight.
    queryFn: () => missionsApi.list(startOfToday(new Date())),
    enabled: socket === 'open',
    // Worked out from the answer just given, so the pace changes with it.
    refetchInterval: asked => {
      const listed = asked.state.data

      return listed && listed.missions.every(line => isFinished(line.mission.state)) ? IDLE_REFRESH_MS : REFRESH_MS
    }
  })

  if (query.data !== undefined) {
    lastGood.current = query.data
  }

  return {
    lines: lastGood.current?.missions ?? NONE,
    known: lastGood.current !== null,
    board: lastGood.current?.board ?? true,
    unreachable: socket !== 'open' || query.isError,
    refresh: () => void query.refetch()
  }
}

/** One Mission's page: the last good answer, null until there is one. `missing` is true only
 *  when the engine says there is no such Mission. `show` puts a page an action handed back on
 *  screen at once. */
export function useMission(id: null | number): {
  page: MissionPage | null
  missing: boolean
  unreachable: boolean
  refresh: () => void
  show: (page: MissionPage) => void
} {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const client = useQueryClient()
  const queryKey = ['gwizabot', 'missions', 'page', id, connectionId]
  const lastGood = useRef<null | MissionPage>(null)

  // The last good page of another Mission is not this one's.
  if (lastGood.current !== null && lastGood.current.mission.id !== id) {
    lastGood.current = null
  }

  const query = useQuery({
    queryKey,
    queryFn: () => missionsApi.page(id as number),
    enabled: socket === 'open' && id !== null,
    // A finished Mission does not change any more.
    refetchInterval: asked => (asked.state.data && isFinished(asked.state.data.mission.state) ? false : REFRESH_MS)
  })

  if (query.data !== undefined && query.data.mission.id === id) {
    lastGood.current = query.data
  }

  const gone = query.isError && query.error instanceof Error && /(?:^|\s)404: /.test(query.error.message)

  return {
    page: lastGood.current,
    missing: id === null || (gone && lastGood.current === null),
    unreachable: socket !== 'open' || (query.isError && !gone),
    refresh: () => void query.refetch(),
    show: page => client.setQueryData(queryKey, page)
  }
}
