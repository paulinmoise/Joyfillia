// Reports, and the Boss acting on them (brief 039): what the watcher does with each look at the teams.
// With "acts on reports by itself" on, the next waiting report of a worker that reports goes into the
// Boss's conversation, one per team per look, while that Session is on screen. Nothing goes without a
// claim from the add-on, which keeps the cap of 6 an hour and sends each report once (`reports.py`):
// the checks here only spare it a refused call. The Owner's click goes the same way, as the Owner.
import { useSyncExternalStore } from 'react'

import { createWatcher, type Watcher } from '../missions/watch'

import { type ReportBy, teamApi, type TeamReport, type TeamReports } from './api'

/** How one report went: seen going out, never taken by the box, or perhaps sent. */
export type Sent = 'not taken' | 'sent' | 'unsure'

export interface ReportDeps {
  /** Whether that Session is on screen, so its message box can take the report. */
  shown: (sessionId: string) => boolean
  claim: (missionId: number, boardId: string, by: ReportBy) => Promise<string>
  sent: (missionId: number, boardId: string) => Promise<void>
  back: (missionId: number, boardId: string) => Promise<void>
  send: (sessionId: string, text: string) => Promise<Sent>
}

/** Claims one report and sends it. 'refused' when the add-on said no: nothing was sent. */
export async function deliverReport(team: TeamReports, report: TeamReport, by: ReportBy, deps: ReportDeps): Promise<'refused' | Sent> {
  let text: string

  try {
    text = await deps.claim(team.missionId, report.boardId, by)
  } catch {
    return 'refused'
  }

  const went = await deps.send(team.bossSession, text)

  if (went === 'sent') {
    await deps.sent(team.missionId, report.boardId).catch(() => {
      // The add-on takes it as perhaps sent after a while: it never goes again by itself.
    })
  } else if (went === 'not taken') {
    await deps.back(team.missionId, report.boardId).catch(() => {})
  }

  // 'unsure': left as it is. The add-on makes it wait for the Owner's click.
  return went
}

/** The report that goes next by itself in that team, if any may. */
export function nextByItself(team: TeamReports): TeamReport | undefined {
  if (!team.actsByItself || team.budgetReached || team.cap.used >= team.cap.most) {
    return undefined
  }

  return team.reports.find(report => report.reports && report.state === 'waiting')
}

export function createReportReactor(deps: ReportDeps): (teams: TeamReports[]) => Promise<void> {
  return async teams => {
    for (const team of teams) {
      const next = nextByItself(team)

      if (next && deps.shown(team.bossSession)) {
        await deliverReport(team, next, 'boss', deps)
      }
    }
  }
}

export interface SendDeps {
  ready: (sessionId: string) => boolean
  submit: (sessionId: string, text: string) => boolean
  watch: (sessionId: string) => { taken: () => boolean; stop: () => void }
  now: () => number
  sleep: (ms: number) => Promise<void>
}

/** The Boss's box takes a send within this time, or the report waits for the next look. */
const READY_MS = 5_000
/** A conversation shows a send within a few milliseconds (as `send.ts`). */
const CONFIRM_MS = 5_000
const RETRY_MS = 150

/** Submits the report to that Session's message box once, and says how it went. Never asks twice:
 *  asking again could deliver the same words twice. */
export async function sendReport(deps: SendDeps, sessionId: string, text: string): Promise<Sent> {
  const watch = deps.watch(sessionId)

  try {
    let deadline = deps.now() + READY_MS

    while (!(deps.ready(sessionId) && deps.submit(sessionId, text))) {
      if (deps.now() >= deadline) {
        return 'not taken'
      }

      await deps.sleep(RETRY_MS)
    }

    deadline = deps.now() + CONFIRM_MS

    while (!watch.taken()) {
      if (deps.now() >= deadline) {
        return 'unsure'
      }

      await deps.sleep(RETRY_MS)
    }

    return 'sent'
  } finally {
    watch.stop()
  }
}

// ── the app's own watcher and reactor ───────────────────────────────────────

const NONE: TeamReports[] = []
let watcher: null | Watcher<TeamReports[]> = null

/** The app's one watcher of the teams' reports. */
export function teamWatcher(): Watcher<TeamReports[]> {
  watcher ??= createWatcher({ look: () => teamApi.reports() })

  return watcher
}

/** Starts the watcher, with the Boss acting on reports as its first reactor. Gives back its stop. */
export function startWatching(deps: ReportDeps): () => void {
  const one = teamWatcher()
  const remove = one.register(createReportReactor(deps))

  one.start()

  return () => {
    remove()
    one.stop()
  }
}

/** The teams' reports as the last look saw them, for the screens. */
export function useTeamReports(): TeamReports[] {
  return useSyncExternalStore(
    listener => teamWatcher().listen(listener),
    () => teamWatcher().latest() ?? NONE,
    () => NONE
  )
}

/** The fence lines of the reports the add-on sent or is sending, in every team at work. */
export function sentFences(teams: readonly TeamReports[]): ReadonlySet<string> {
  return new Set(teams.flatMap(team => team.reports.flatMap(report => (report.fence ? [report.fence] : []))))
}

/** How many reports of that team wait to reach the Boss: by itself, or by the Owner's click. */
export function waitingOf(team: TeamReports | undefined): number {
  return team ? team.reports.filter(report => report.reports && (report.state === 'waiting' || report.state === 'unsure')).length : 0
}

/** The reports of the team whose Boss is that Session. */
export function reportsOfSession(all: readonly TeamReports[], sessionId: null | string | undefined): TeamReports | undefined {
  return sessionId ? all.find(team => team.bossSession === sessionId) : undefined
}

// ── a report in the conversation ────────────────────────────────────────────

const FIRST_LINE = /^Report from (.+?) \(worker \d+, "(.*)"\): done(?:, (\d+) files? changed)?\.$/

/** What the first line of a report the watcher sent says (`reports.py`, `words`), or null for any
 *  other message. The conversation shows such a message as a worker's report, not as the Owner's words. */
export function reportLine(text: string): null | { name: string; title: string; files: null | number } {
  const found = FIRST_LINE.exec(text.split('\n', 1)[0] ?? '')

  return found ? { name: found[1], title: found[2], files: found[3] === undefined ? null : Number(found[3]) } : null
}
