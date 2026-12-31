// The teams at work, for the Sessions list and the Terminal tool (brief 016): one poll of the list of
// Missions, shared by every place that shows a team, running only while one is on screen. A call that
// fails never takes away the teams already shown; before the first answer there are none.
import { useSyncExternalStore } from 'react'

import { startOfToday } from '../brain/model'
import { type MissionLine, missionsApi } from '../missions/api'
import { isFinished } from '../missions/model'

import type { Team } from './api'

/** As often as the list of Missions is asked for while one is not finished. */
const REFRESH_MS = 5_000

export interface TeamAtWork {
  missionId: number
  workspaceId: number
  /** The Boss's Agent. */
  lead: string
  sentence: string
  team: Team
}

const NONE: TeamAtWork[] = []
let teams: TeamAtWork[] = NONE
const listeners = new Set<() => void>()
let timer: null | ReturnType<typeof setInterval> = null

/**
 * The teams among the Missions that are not finished, and a stopped one while a worker's copy is still
 * there: its pane is where the Owner throws that copy away (ledger, 21 November 2026, kept copies). So does one
 * asked to close (brief 364): its foot is where the Owner presses again.
 */
export function teamsOf(lines: readonly MissionLine[]): TeamAtWork[] {
  return lines.flatMap(line =>
    line.team && (!isFinished(line.mission.state) || line.team.workers.some(worker => worker.copyEnded === null || worker.keptFiles) || line.team.merge?.result?.ready !== undefined)
      ? [{ missionId: line.mission.id, workspaceId: line.mission.workspaceId, lead: line.mission.lead, sentence: line.mission.sentence, team: line.team }]
      : []
  )
}

/** Ask now, and tell every place that shows a team. */
export function refreshTeams(): void {
  missionsApi
    .list(startOfToday(new Date()))
    .then(listed => {
      teams = teamsOf(listed.missions)
      listeners.forEach(listener => listener())
    })
    .catch(() => {
      // Not known now: what was shown stays.
    })
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener)

  if (timer === null) {
    refreshTeams()
    timer = setInterval(refreshTeams, REFRESH_MS)
  }

  return () => {
    listeners.delete(listener)

    if (listeners.size === 0 && timer !== null) {
      clearInterval(timer)
      timer = null
    }
  }
}

export function useTeams(): TeamAtWork[] {
  return useSyncExternalStore(
    subscribe,
    () => teams,
    () => teams
  )
}

/** The team whose Boss is that Session, if it is at work. */
export function teamOfSession(all: readonly TeamAtWork[], sessionId: null | string | undefined): TeamAtWork | undefined {
  return sessionId ? all.find(found => found.team.bossSession === sessionId) : undefined
}
