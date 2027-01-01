// Calls to a team in JoyBot's web API (the `/teams` doors in joybot-engine/addon/joybot/dashboard/plugin_api.py),
// and the one place their snake_case shapes become the shapes the screens use (brief 016).
import { call, LONG_WAIT_MS } from '../brain/api'
import type { Failure, TaskStatus } from '../missions/api'
import { type AgentCommand, agentCommands } from '../work'

import { DEFAULT_MISSION_BUDGET } from './budget'
import { isRecord, type MergeAct, toMergeAct } from './merging'
import type { Effort } from './proposal'

/** How a worker's copy of the folder ended. */
export type CopyEnded = 'merged' | 'thrown_away'

export interface TeamWorker {
  position: number
  agent: string
  /** Its job, in a few words. */
  title: string
  /** The name of its copy of the Workspace's folder. */
  copy: string
  /** Null while its copy is there. */
  copyEnded: CopyEnded | null
  /** What the task board says of its Task. Null when the board could not be read. */
  status: null | TaskStatus
  failedReason: Failure | null
  /** Why the copy of a merged worker is still there: what it holds that no save keeps, by name; none when its files were
   *  in use. Only while that copy is there. */
  keptFiles?: string[]
  /** The same as the add-on's own words, to stand after "because". */
  keptWhy?: string
}

/** A team's own Budget (brief 027) and what counts against it: dollars on a key, and each run on the
 *  plan at a fixed amount. A Budget that cannot be read has no amounts and is reached. */
export interface TeamBudget {
  limit: null | number
  spent: null | number
  runs: null | number
  reached: boolean
}

/** A worker that has stopped and will not be tried again, for the Chief of Staff's line in Needs you (brief 027). */
export interface TeamProblem {
  position: number
  agent: string
  title: string
  reason: Failure
  /** Only the Owner can fix it: its program could not start. Otherwise it can be tried another way. */
  ownerOnly: boolean
}

/** A team: the Session whose Agent is the Boss, and its workers in order. */
export interface Team {
  bossSession: string
  workers: TeamWorker[]
  /** Null for a team made before Budgets. Absent from an add-on before brief 027. */
  budget?: null | TeamBudget
  /** Absent from an add-on before brief 027. */
  problems?: TeamProblem[]
  /** Its last "Merge what is done" while the engine runs; null before one. Absent from an add-on before brief 330. */
  merge?: MergeAct | null
}


/** One side of a clashing file, as the engine read it to be shown. */
export interface ClashVersion {
  is: 'not shown' | 'not text' | 'removed' | 'text' | 'too large'
  text: null | string
}

/** A file changed both in the folder and in a worker's copy: the folder's version and the copy's. */
export interface ClashFile {
  path: string
  folder: ClashVersion
  copy: ClashVersion
}

/** The worker whose copy "Merge what is done" stopped at. */
export interface TeamClash {
  position: number
  agent: string
  title: string
  files: ClashFile[]
}

/** What one "Merge what is done" did: the workers merged, in order, and the clash it stopped at. */
export interface Merged {
  merged: number[]
  clash: null | TeamClash
  notes: string[]
  /** Why it stopped after merging some. */
  refused?: string
  /** Only of "Save, merge and close all" (brief 364): whether the folder was saved, whether everything is in, so
   *  the Boss's Session may be closed, and why it stopped when it is not (a clash says it by itself). */
  saved?: boolean
  ready?: boolean
  stopped?: null | string
}

/** How far one worker's report is (brief 039): kept once it is done, then claimed, sent, or waiting. */
export type ReportState = 'sending' | 'sent' | 'unreadable' | 'unsure' | 'waiting'

export interface TeamReport {
  boardId: string
  position: number
  agent: string
  title: string
  state: ReportState
  /** The worker's switch: whether it reports to the Boss at all. */
  reports: boolean
  /** How many files changed in its copy. */
  files: number
  /** The fence line it was sent in, once claimed: how the conversation knows a message is this report. */
  fence?: null | string
}

/** A team at work with its workers' reports, as the watcher sees it. Never a worker's words. */
export interface TeamReports {
  missionId: number
  boss: string
  bossSession: string
  actsByItself: boolean
  budgetReached: boolean
  /** The claims by itself in the last hour, of at most `most`; when the next place is free. */
  cap: { used: number; most: number; freeAt: null | string }
  reports: TeamReport[]
  /** Each worker's switch, done or not. Absent from an add-on before brief 039's last change. */
  workers?: Array<{ position: number; reports: boolean }>
}

interface WireTeamReports {
  mission_id: number
  boss: string
  boss_session: string
  acts_by_itself: boolean
  budget_reached: boolean
  cap: { used: number; most: number; free_at: null | string }
  workers?: Array<{ position: number; reports: boolean }>
  reports: Array<{
    board_id: string
    position: number
    agent: string
    title: string
    state: ReportState
    reports: boolean
    files: number
    fence?: null | string
  }>
}

export function toTeamReports(wire: WireTeamReports): TeamReports {
  return {
    missionId: wire.mission_id,
    boss: wire.boss,
    bossSession: wire.boss_session,
    actsByItself: wire.acts_by_itself,
    budgetReached: wire.budget_reached,
    cap: { used: wire.cap.used, most: wire.cap.most, freeAt: wire.cap.free_at },
    ...(wire.workers ? { workers: wire.workers } : {}),
    reports: wire.reports.map(one => ({
      boardId: one.board_id,
      position: one.position,
      agent: one.agent,
      title: one.title,
      state: one.state,
      reports: one.reports,
      files: one.files,
      fence: one.fence ?? null
    }))
  }
}

/** Who sends a report: the Boss by itself, under the cap, or the Owner's click. */
export type ReportBy = 'boss' | 'owner'

/** A worker as the Owner left it in the dialog. */
export interface StartWorker {
  agent: string
  job: string
  effort: Effort
}

interface WireWorker {
  position: number
  agent: string
  title: string
  copy: string
  copy_ended: CopyEnded | null
  status: null | TaskStatus
  failed_reason: Failure | null
  kept_files?: null | string[]
  kept_why?: null | string
}

interface WireProblem {
  position: number
  agent: string
  title: string
  reason: Failure
  owner_only: boolean
}

export interface WireTeam {
  boss_session: string
  workers: WireWorker[]
  /** Not sent by an add-on installed before brief 027. */
  budget?: null | TeamBudget
  problems?: WireProblem[]
  merge?: unknown
}

/** The screens' shape of a team. Null for a Mission a Boss planned. */
export function toTeam(wire: null | undefined | WireTeam): null | Team {
  if (!wire) {
    return null
  }

  return {
    bossSession: wire.boss_session,
    workers: wire.workers.map(worker => ({
      position: worker.position,
      agent: worker.agent,
      title: worker.title,
      copy: worker.copy,
      copyEnded: worker.copy_ended,
      status: worker.status,
      failedReason: worker.failed_reason,
      ...(worker.kept_files ? { keptFiles: worker.kept_files } : {}),
      ...(worker.kept_why ? { keptWhy: worker.kept_why } : {})
    })),
    ...(wire.budget !== undefined ? { budget: wire.budget } : {}),
    ...(wire.problems
      ? {
          problems: wire.problems.map(problem => ({
            position: problem.position,
            agent: problem.agent,
            title: problem.title,
            reason: problem.reason,
            ownerOnly: problem.owner_only
          }))
        }
      : {}),
    ...(wire.merge !== undefined ? { merge: toMergeAct(wire.merge) } : {})
  }
}

/** How far a worker is, in the words the list and the panes use (`t.team.list.status`). */
export type WorkerState = 'done' | 'merged' | 'needsYou' | 'stopped' | 'thrownAway' | 'waiting' | 'working'

const STATE_OF: Record<TaskStatus, WorkerState> = {
  done: 'done',
  failed: 'needsYou',
  paused: 'needsYou',
  ready: 'waiting',
  running: 'working',
  stopped: 'stopped',
  waiting: 'waiting'
}

export function workerState(worker: TeamWorker): WorkerState {
  if (worker.copyEnded) {
    return worker.copyEnded === 'merged' ? 'merged' : 'thrownAway'
  }

  return worker.status ? STATE_OF[worker.status] : 'waiting'
}

/** What a worker ran, as its pane shows it (brief 363). */
export interface WorkerCommands {
  /** It works on the plan, whose program hands its commands over only when it has finished. */
  onPlan: boolean
  commands: AgentCommand[]
}

/** The door's calls as commands, read by the one reader (`work.ts`). Null when they cannot be read now. */
function toWorkerCommands(raw: unknown): null | WorkerCommands {
  if (!isRecord(raw) || raw.readable !== true || !Array.isArray(raw.calls)) {
    return null
  }

  const parts = raw.calls
    .filter(isRecord)
    .map(call => ({ type: 'tool-call', toolCallId: call.id, toolName: call.tool, args: { command: call.command }, result: call.result }))

  return { onPlan: raw.on_plan === true, commands: agentCommands([{ parts }]) }
}

/** Starts an act of a team that goes on in the add-on, and hands back its run. */
async function started(path: string, body?: Record<string, unknown>): Promise<string> {
  const answer = await call<unknown>(path, { method: 'POST', ...(body ? { body } : {}) })

  if (!isRecord(answer) || typeof answer.run !== 'string') {
    throw new Error('the merge was not started')
  }

  return answer.run
}

export const teamApi = {
  /** Starts the team the Owner pressed "Start N workers" for. With `line`, the folder's unsaved
   *  changes are saved first; with `firstSave`, a folder with no history is given one, with a first save. A team the engine refuses rejects with its own sentence (`saidWhy`). */
  async start(asked: {
    workspaceId: number
    sessionId: string
    lead: string
    sentence: string
    workers: StartWorker[]
    line?: string
    /** Only when the dialog said so before the press (brief 386). */
    firstSave?: boolean
    /** The team's own Budget, in dollars. Left out when it is the engine's own $2.00. */
    budget?: number
    /** "<Boss> acts on reports by itself" (brief 039). Left out when it is the dialog's own default, on. */
    actsByItself?: boolean
  }): Promise<{ missionId: number; team: null | Team }> {
    const wire = await call<{ mission: { id: number }; team: WireTeam }>('/teams', {
      method: 'POST',
      body: {
        workspace_id: asked.workspaceId,
        session_id: asked.sessionId,
        lead: asked.lead,
        sentence: asked.sentence,
        workers: asked.workers,
        ...(asked.line ? { line: asked.line } : {}),
        ...(asked.firstSave ? { first_save: true } : {}),
        ...(asked.budget !== undefined && asked.budget !== DEFAULT_MISSION_BUDGET ? { budget: asked.budget } : {}),
        ...(asked.actsByItself !== undefined ? { acts_by_itself: asked.actsByItself } : {})
      },
      timeoutMs: LONG_WAIT_MS
    })

    return { missionId: wire.mission.id, team: toTeam(wire.team) }
  },

  /** The Owner raises a team's own Budget (brief 027). Its workers held back by it go on again. */
  async setBudget(missionId: number, budget: number): Promise<void> {
    await call<unknown>(`/missions/${missionId}/budget`, { method: 'PUT', body: { budget } })
  },

  /** "Merge what is done": every worker that is done, one copy at a time, stopping at the first clash. It is
   *  started and this answers at once with its run; its end is read from the team's state (`Team.merge`). */
  merge(missionId: number): Promise<string> {
    return started(`/teams/${missionId}/merge`)
  },

  /** "Save, merge and close all" (brief 364), with the line the person saw for what is not saved, or null. Started
   *  and read as `merge` is; the window closes the Boss's Session once it is `ready` (`CloseAllKeeper`). */
  close(missionId: number, line: null | string): Promise<string> {
    return started(`/teams/${missionId}/close`, { line })
  },

  /** After a clash: the folder's version of those files is kept in that worker's own copy. The folder is not touched. */
  keepFolders(missionId: number, position: number, paths: string[]): Promise<{ kept: string[] }> {
    return call<{ kept: string[] }>(`/teams/${missionId}/keep-folders`, { method: 'POST', body: { position, paths } })
  },

  /** The commands one worker ran, and what they printed (brief 363). Null when they cannot be read now. */
  async commands(missionId: number, position: number): Promise<null | WorkerCommands> {
    return toWorkerCommands(await call<unknown>(`/teams/${missionId}/workers/${position}/commands`))
  },

  /** Every team at work with its workers' reports (brief 039). */
  async reports(): Promise<TeamReports[]> {
    const wire = await call<{ teams: WireTeamReports[] }>('/teams/reports')

    return wire.teams.map(toTeamReports)
  },

  /** The one way a report is sent: claimed first, once. Rejects, with the add-on's reason, when it may not go now. */
  async claim(missionId: number, boardId: string, by: ReportBy): Promise<string> {
    const wire = await call<{ text: string }>(`/teams/${missionId}/reports/${encodeURIComponent(boardId)}/claim`, { method: 'POST', body: { by } })

    return wire.text
  },

  /** The report was seen going out in the Boss's conversation. */
  async sent(missionId: number, boardId: string): Promise<void> {
    await call<unknown>(`/teams/${missionId}/reports/${encodeURIComponent(boardId)}/sent`, { method: 'POST' })
  },

  /** The report never reached the Boss's message box: it waits again. */
  async back(missionId: number, boardId: string): Promise<void> {
    await call<unknown>(`/teams/${missionId}/reports/${encodeURIComponent(boardId)}/back`, { method: 'POST' })
  },

  /** The Owner's switch on the Boss. */
  async setActs(missionId: number, on: boolean): Promise<void> {
    await call<unknown>(`/teams/${missionId}/acts`, { method: 'PUT', body: { on } })
  },

  /** The Owner's switch on one worker. */
  async setReports(missionId: number, position: number, on: boolean): Promise<void> {
    await call<unknown>(`/teams/${missionId}/workers/${position}/reports`, { method: 'PUT', body: { on } })
  },

  /** "Throw this away", after the Owner's "Yes, throw it away": that worker's copy is removed with its work. */
  throwAway(missionId: number, position: number): Promise<{ thrown_away: number }> {
    return call<{ thrown_away: number }>(`/teams/${missionId}/throw-away`, { method: 'POST', body: { position, yes: true } })
  }
}
