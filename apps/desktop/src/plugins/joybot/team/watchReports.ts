// The Boss acting on reports, wired to the app (brief 039): the watcher's reactor sends through the Boss's
// own message box, only while its Session is on screen, and confirms or gives back each claim.
import { host } from '@hermes/plugin-sdk'

import { connected, onScreen, watchForSend } from '../hermes'

import { teamApi } from './api'
import { type ReportDeps, sendReport, startWatching } from './reports'

/** What the reactor and the Owner's click use in the app. */
export const appReportDeps: ReportDeps = {
  shown: sessionId => connected(sessionId),
  claim: (missionId, boardId, by) => teamApi.claim(missionId, boardId, by),
  sent: (missionId, boardId) => teamApi.sent(missionId, boardId),
  back: (missionId, boardId) => teamApi.back(missionId, boardId),
  send: (sessionId, text) =>
    sendReport(
      {
        ready: id => onScreen(id) && connected(id),
        submit: (id, words) => host.composer.submit(id, words),
        watch: watchForSend,
        now: () => Date.now(),
        sleep: ms => new Promise(resolve => setTimeout(resolve, ms))
      },
      sessionId,
      text
    )
}

let stop: (() => void) | null = null

/** Starts the app's one watcher of the teams, once. Gives back its stop, for when the plugin is put away. */
export function startReportWatch(): () => void {
  stop ??= startWatching(appReportDeps)

  return () => {
    stop?.()
    stop = null
  }
}
