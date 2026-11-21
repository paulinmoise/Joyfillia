// Calls to a team in JoyBot's web API (the `/teams` doors in joybot-engine/addon/joybot/dashboard/plugin_api.py),
// and the one place their snake_case shapes become the shapes the screens use (brief 016).
import { call } from '../brain/api'
import type { Failure, TaskStatus } from '../missions/api'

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
  /** A merged copy kept for files its history leaves out: those files. Only while that copy is there. */
  keptFiles?: string[]
}

/** A team: the Session whose Agent is the Boss, and its workers in order. */
export interface Team {
  bossSession: string
  workers: TeamWorker[]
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
}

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
}

export interface WireTeam {
  boss_session: string
  workers: WireWorker[]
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
      ...(worker.kept_files ? { keptFiles: worker.kept_files } : {})
    }))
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

export const teamApi = {
  /** Starts the team the Owner pressed "Start N workers" for. With `line`, the folder's unsaved
   *  changes are saved first. A team the engine refuses rejects with its own sentence (`saidWhy`). */
  async start(asked: {
    workspaceId: number
    sessionId: string
    lead: string
    sentence: string
    workers: StartWorker[]
    line?: string
  }): Promise<{ missionId: number; team: null | Team }> {
    const wire = await call<{ mission: { id: number }; team: WireTeam }>('/teams', {
      method: 'POST',
      body: {
        workspace_id: asked.workspaceId,
        session_id: asked.sessionId,
        lead: asked.lead,
        sentence: asked.sentence,
        workers: asked.workers,
        ...(asked.line ? { line: asked.line } : {})
      }
    })

    return { missionId: wire.mission.id, team: toTeam(wire.team) }
  },

  /** "Merge what is done": every worker that is done, one copy at a time, stopping at the first clash. */
  merge(missionId: number): Promise<Merged> {
    return call<Merged>(`/teams/${missionId}/merge`, { method: 'POST' })
  },

  /** After a clash: the folder's version of those files is kept in that worker's own copy. The folder is not touched. */
  keepFolders(missionId: number, position: number, paths: string[]): Promise<{ kept: string[] }> {
    return call<{ kept: string[] }>(`/teams/${missionId}/keep-folders`, { method: 'POST', body: { position, paths } })
  },

  /** "Throw this away", after the Owner's "Yes, throw it away": that worker's copy is removed with its work. */
  throwAway(missionId: number, position: number): Promise<{ thrown_away: number }> {
    return call<{ thrown_away: number }>(`/teams/${missionId}/throw-away`, { method: 'POST', body: { position, yes: true } })
  }
}
