// Calls to the Missions in JoyBot's web API (joybot-engine/addon/joybot/dashboard/plugin_api.py),
// and the one place their snake_case shapes become the shapes the screens use.
import { call, withQuery } from '../brain/api'
import { type Team, toTeam, type WireTeam } from '../team/api'

export type MissionState =
  | 'accepted'
  | 'failed'
  | 'for_owner'
  | 'in_review'
  | 'planning'
  | 'sent_back'
  | 'stopped'
  | 'working'

/** What one Task is doing. `paused`: held back by JoyBot, not failed. `stopped`: taken off the task board. */
export type TaskStatus = 'done' | 'failed' | 'paused' | 'ready' | 'running' | 'stopped' | 'waiting'
export type Failure = 'asked_for_help' | 'could_not_start' | 'crashed' | 'missing' | 'parked' | 'timed_out'
export type WaitingReason = 'approvals_off' | 'budget'

export interface Mission {
  /** The Mission's number, which the Owner and the Boss know it by. */
  id: number
  sentence: string
  workspaceId: number
  lead: string
  /** The one model every Task runs on. Empty: each Agent's own. */
  model: string
  /** As last worked out by the engine. */
  state: MissionState
  finishLine: string
  reviewer: string
  /** UTC. */
  startedAt: string
  plannedAt: null | string
  endedAt: null | string
  ownersCall: 'accepted' | 'sent_back' | null
  /** Why the Boss's last Plan was refused, in the words the Boss was given. Empty when none was. */
  planRefusal: string
  /** How many Plans were refused in this round. */
  planRefusals: number
  /** Which Plan of the Mission this is. A Mission the Owner sent back takes a new one. */
  round: number
}

/** What the task board says of one Task now. */
export interface TaskNow {
  status: TaskStatus
  startedAt: null | string
  endedAt: null | string
  /** What it handed back. The engine has hidden any secret in it and cut it. */
  result: string
  summary: string
  /** Files it handed back, inside the Company's folders. */
  files: string[]
  failedReason: Failure | null
  pausedFor: null | WaitingReason
}

export interface MissionTask {
  /** Its number in the Plan, from 1. The Review comes last. */
  position: number
  title: string
  agent: string
  kind: 'review' | 'task'
  what: string
  finishLine: string
  /** The numbers of the Tasks it waits for. */
  after: number[]
  /** Null when the task board could not be read. Never show that as any state. */
  now: null | TaskNow
}

/** What a Mission cost so far. A call with no known price, or on a plan, has no amount. */
export interface MissionCost {
  company: number
  byAgent: Record<string, number>
  unpricedCalls: number
  unpricedModels: string[]
  unpricedByAgent: Record<string, number>
  onPlanCalls: number
  onPlanByAgent: Record<string, number>
}

export interface Verdict {
  /** Null: the reviewer gave no verdict anyone can read. That is never a pass. */
  passes: boolean | null
  reasons: string
}

/** One Mission as its page shows it. */
export interface MissionPage {
  mission: Mission
  /** False when the task board could not be reached: the Mission is then shown as last seen. */
  board: boolean
  waitingReason: null | WaitingReason
  tasks: MissionTask[]
  review: MissionTask | null
  verdict: null | Verdict
  cost: MissionCost
  /** The rounds before this one, oldest first, when the Owner sent the Mission back. */
  earlier: EarlierRound[]
  /** A team started in a Session (brief 016): its Boss Session and workers. Absent for a Mission a Boss planned. */
  team?: Team
}

/** One earlier Plan of a Mission, as its Tasks ended. */
export interface EarlierRound {
  round: number
  tasks: MissionTask[]
  review: MissionTask | null
  verdict: null | Verdict
}

/** One Mission as one line of the list. */
export interface MissionLine {
  mission: Mission
  board: boolean
  waitingReason: null | WaitingReason
  tasksTotal: number
  tasksDone: number
  /** The Agents running one of its Tasks now. */
  working: string[]
  reviewer: string
  /** A team started in a Session (brief 016). Absent for a Mission a Boss planned. */
  team?: Team
}

interface WireMission {
  id: number
  sentence: string
  workspace_id: number
  lead: string
  model: string
  state: MissionState
  finish_line: string
  reviewer: string
  started_at: string
  planned_at: null | string
  ended_at: null | string
  owners_call: Mission['ownersCall']
  plan_refusal: string
  /** Not sent by an add-on installed before refused Plans were counted. */
  plan_refusals?: number
  /** Not sent by an add-on installed before a Mission could be planned again. */
  round?: number
}

interface WireTaskState {
  status: TaskStatus
  started_at: null | string
  ended_at: null | string
  result: string
  summary: string
  files: string[]
  failed_reason: Failure | null
  paused_for: null | WaitingReason
}

interface WireTask {
  position: number
  title: string
  agent: string
  kind: MissionTask['kind']
  what: string
  finish_line: string
  after: number[]
  state: null | WireTaskState
}

interface WireCost {
  company: number
  by_agent: Record<string, number>
  unpriced_calls: number
  unpriced_models: string[]
  unpriced_by_agent: Record<string, number>
  on_plan_calls: number
  on_plan_by_agent: Record<string, number>
}

interface WirePage {
  mission: WireMission
  board: boolean
  waiting_reason: null | WaitingReason
  tasks: WireTask[]
  review: null | WireTask
  verdict: null | Verdict
  cost: WireCost
  earlier?: { round: number; tasks: WireTask[]; review: null | WireTask; verdict: null | Verdict }[]
  /** Not sent by an add-on installed before teams. */
  team?: null | WireTeam
}

interface WireLine {
  mission: WireMission
  board: boolean
  waiting_reason: null | WaitingReason
  tasks_total: number
  tasks_done: number
  working: string[]
  reviewer: string
  /** Not sent by an add-on installed before teams. */
  team?: null | WireTeam
}

function toMission(wire: WireMission): Mission {
  return {
    id: wire.id,
    sentence: wire.sentence,
    workspaceId: wire.workspace_id,
    lead: wire.lead,
    model: wire.model,
    state: wire.state,
    finishLine: wire.finish_line,
    reviewer: wire.reviewer,
    startedAt: wire.started_at,
    plannedAt: wire.planned_at,
    endedAt: wire.ended_at,
    ownersCall: wire.owners_call,
    planRefusal: wire.plan_refusal,
    planRefusals: wire.plan_refusals ?? 0,
    round: wire.round ?? 1
  }
}

function toTask(wire: WireTask): MissionTask {
  const state = wire.state

  return {
    position: wire.position,
    title: wire.title,
    agent: wire.agent,
    kind: wire.kind,
    what: wire.what,
    finishLine: wire.finish_line,
    after: wire.after,
    now: state && {
      status: state.status,
      startedAt: state.started_at,
      endedAt: state.ended_at,
      result: state.result,
      summary: state.summary,
      files: state.files,
      failedReason: state.failed_reason,
      pausedFor: state.paused_for
    }
  }
}

function toPage(wire: WirePage): MissionPage {
  return {
    mission: toMission(wire.mission),
    board: wire.board,
    waitingReason: wire.waiting_reason,
    tasks: wire.tasks.map(toTask),
    review: wire.review && toTask(wire.review),
    verdict: wire.verdict,
    cost: {
      company: wire.cost.company,
      byAgent: wire.cost.by_agent,
      unpricedCalls: wire.cost.unpriced_calls,
      unpricedModels: wire.cost.unpriced_models,
      unpricedByAgent: wire.cost.unpriced_by_agent,
      onPlanCalls: wire.cost.on_plan_calls,
      onPlanByAgent: wire.cost.on_plan_by_agent
    },
    earlier: (wire.earlier ?? []).map(before => ({
      round: before.round,
      tasks: before.tasks.map(toTask),
      review: before.review && toTask(before.review),
      verdict: before.verdict
    })),
    ...teamOf(wire.team)
  }
}

/** A team's field, only when the Mission is one. */
function teamOf(wire: null | undefined | WireTeam): { team?: Team } {
  const team = toTeam(wire)

  return team ? { team } : {}
}

function toLine(wire: WireLine): MissionLine {
  return {
    mission: toMission(wire.mission),
    board: wire.board,
    waitingReason: wire.waiting_reason,
    tasksTotal: wire.tasks_total,
    tasksDone: wire.tasks_done,
    working: wire.working,
    reviewer: wire.reviewer,
    ...teamOf(wire.team)
  }
}

/** What the Boss is to be sent, with the Mission as it is after the call. */
export interface Briefed {
  mission: Mission
  brief: string
}

async function briefed(path: string, opts: { method: string; body?: unknown }): Promise<Briefed> {
  const wire = await call<{ mission: WireMission; brief: string }>(path, opts)

  return { mission: toMission(wire.mission), brief: wire.brief }
}

export const missionsApi = {
  /** Opens a Mission. Nothing is spent yet: the brief is what its Boss is then sent. A Mission
   *  the engine refuses rejects with its own sentence (see `saidWhy`). */
  start(asked: { sentence: string; workspaceId: number; lead: string; model?: string }): Promise<Briefed> {
    return briefed('/missions', {
      method: 'POST',
      body: { sentence: asked.sentence, workspace_id: asked.workspaceId, lead: asked.lead, ...(asked.model ? { model: asked.model } : {}) }
    })
  },

  /** Every Mission that is not finished, whatever day it started on, then the ones that
   *  finished since `todayFrom` (local midnight as a UTC time). */
  async list(todayFrom: string): Promise<{ missions: MissionLine[]; board: boolean }> {
    const wire = await call<{ missions: WireLine[]; board: boolean }>(withQuery('/missions', { today_from: todayFrom }))

    return { missions: wire.missions.map(toLine), board: wire.board }
  },

  async page(id: number): Promise<MissionPage> {
    return toPage(await call<WirePage>(`/missions/${id}`))
  },

  async stop(id: number): Promise<MissionPage> {
    return toPage(await call<WirePage>(`/missions/${id}/stop`, { method: 'POST' }))
  },

  /** The Owner accepts. The brief asks the Boss to email the result; it is given once. */
  accept(id: number): Promise<Briefed> {
    return briefed(`/missions/${id}/accept`, { method: 'POST' })
  },

  /** The Owner sends the Mission back. The brief carries the reviewer's reasons. */
  sendBack(id: number): Promise<Briefed> {
    return briefed(`/missions/${id}/send-back`, { method: 'POST' })
  }
}

/** The engine's own sentence when it refused a Mission call (422), said it is not the Owner's
 *  to decide (409) or found no such Mission (404). Null for anything else. */
export function saidWhy(error: unknown): null | string {
  const message = error instanceof Error ? error.message : ''
  const body = /(?:^|\s)(?:404|409|422): (\{.*\})\s*$/s.exec(message)?.[1]

  if (!body) {
    return null
  }

  try {
    const detail: unknown = (JSON.parse(body) as { detail?: unknown }).detail

    return typeof detail === 'string' && detail ? detail : null
  } catch {
    return null
  }
}
