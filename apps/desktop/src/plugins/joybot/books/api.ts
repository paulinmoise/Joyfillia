// Calls to the books in JoyBot's web API (joybot-engine/addon/joybot/dashboard/plugin_api.py):
// what was spent, the Budgets, and what Agents asked to send outside the Company.
import { call, withQuery } from '../brain/api'

/** `handoff`: an Agent wants to start Claude Code or Codex with more than file tools.
 *  `folder`: an Agent wants to change something outside the folder of the Workspace it works in. */
export type RequestKind = 'email' | 'folder' | 'handoff' | 'message' | 'tool' | 'web'
export type Outcome =
  | 'approvals_off'
  | 'approved'
  | 'cancelled'
  | 'declined'
  | 'in_task'
  | 'lost'
  | 'timed_out'
  | 'unasked'
  | 'unattended'

/** One thing an Agent asked to send outside the Company. */
export interface ApprovalRequest {
  /** The request's own number. What tells two requests apart: a tool call's id is unique only
   *  inside one conversation, and some models reuse it for the same command. */
  id: string
  /** The tool call it belongs to. The engine's card for it carries this id. */
  callId: string
  agentId: string
  /** The conversation it waits in. */
  sessionId: string
  kind: RequestKind
  /** One line: "Email to anna@example.com: Quote for 40 boxes". */
  summary: string
  to: string
  subject: string
  /** What would be sent, as far as the request shows it. The engine has hidden any secret in it. */
  body: string
  /** The command or tool call itself. */
  command: string
  /** UTC. */
  askedAt: string
  /** Null while it waits. */
  outcome: null | Outcome
  decidedAt: null | string
  /** A card for what appeared in a folder's hidden history, already out of action. The add-on's own
   *  door takes its answer, not the engine. */
  hold?: boolean
  /** A card of the wall around a team's worker (it has `hold` too): something changed outside its copy. */
  wall?: boolean
}

export interface Budgets {
  /** Dollars per day. Null: no limit. */
  companyPerDay: null | number
  agentPerDay: null | number
  /** How many turns a day the Company's Agents may run on the Owner's plan. Null: no limit. */
  planRunsPerDay?: null | number
}

export interface Spend {
  /** Dollars today, priced calls only. */
  company: number
  byAgent: Record<string, number>
  /** Calls today whose price is not known. They are in no total. */
  unpricedCalls: number
  unpricedModels: string[]
  /** The same calls, by the Agent that made them. */
  unpricedByAgent: Record<string, number>
  /** Calls today made on a subscription plan. They have no amount and are in no Budget. */
  onPlanCalls: number
  onPlanByAgent: Record<string, number>
  budgets: Budgets
  /** The Company's Budget, when it is reached. */
  reached: null | { which: 'agent' | 'company'; budget: number; spent: number }
  /** Agents that have reached either Budget. */
  pausedAgents: string[]
  /** Turns run on the Owner's plan today, by every Agent together. */
  planRunsUsed?: number
}

interface WireBudgets {
  company_per_day: null | number
  agent_per_day: null | number
}

interface WireSpend {
  company: number
  by_agent: Record<string, number>
  unpriced_calls: number
  unpriced_models: string[]
  /** Not sent by an add-on installed before it was counted. */
  unpriced_by_agent?: Record<string, number>
  on_plan_calls?: number
  on_plan_by_agent?: Record<string, number>
  budgets: WireBudgets
  reached: Spend['reached']
  paused_agents: string[]
  /** Not sent by an add-on installed before runs on a plan were limited. */
  plan_runs?: { limit: null | number; used: number }
}

interface WireRequest {
  /** Not sent by an add-on installed before requests had a number of their own. */
  id?: number
  call_id: string
  agent: string
  session_id: string
  kind: RequestKind
  summary: string
  detail: Partial<Record<'body' | 'command' | 'subject' | 'to', string>>
  asked_at: string
  outcome: null | Outcome
  decided_at: null | string
  /** Not sent by an add-on from before the history check. */
  hold?: boolean
  /** A card of the wall around a team's worker: sent with `hold`. Not sent by an add-on from before it. */
  wall?: boolean
}

/** `planRuns` is left out by an add-on from before runs on a plan were limited: the field is then left out too. */
function toBudgets(wire: WireBudgets, planRuns?: null | number): Budgets {
  const budgets: Budgets = { companyPerDay: wire.company_per_day, agentPerDay: wire.agent_per_day }

  return planRuns === undefined ? budgets : { ...budgets, planRunsPerDay: planRuns }
}

function toRequest(wire: WireRequest): ApprovalRequest {
  const detail = wire.detail ?? {}

  return {
    id: wire.id === undefined ? `${wire.session_id}:${wire.call_id}` : String(wire.id),
    callId: wire.call_id,
    agentId: wire.agent,
    sessionId: wire.session_id,
    kind: wire.kind,
    summary: wire.summary,
    to: detail.to ?? '',
    subject: detail.subject ?? '',
    body: detail.body ?? '',
    command: detail.command ?? '',
    askedAt: wire.asked_at,
    outcome: wire.outcome,
    decidedAt: wire.decided_at,
    ...(wire.hold === true ? { hold: true } : {}),
    ...(wire.wall === true ? { wall: true } : {})
  }
}

export const booksApi = {
  /** `todayFrom` is local midnight as a UTC time, so "today" is the Owner's own day. */
  async spend(todayFrom: string): Promise<Spend> {
    const wire = await call<WireSpend>(withQuery('/spend', { today_from: todayFrom }))

    return {
      company: wire.company,
      byAgent: wire.by_agent,
      unpricedCalls: wire.unpriced_calls,
      unpricedModels: wire.unpriced_models,
      unpricedByAgent: wire.unpriced_by_agent ?? {},
      onPlanCalls: wire.on_plan_calls ?? 0,
      onPlanByAgent: wire.on_plan_by_agent ?? {},
      budgets: toBudgets(wire.budgets, wire.plan_runs?.limit),
      reached: wire.reached,
      pausedAgents: wire.paused_agents,
      ...(wire.plan_runs ? { planRunsUsed: wire.plan_runs.used } : {})
    }
  },

  /** Changes one Budget or both. A Budget left out stays as it is; null means no limit.
   *  An amount the engine refuses rejects with its own sentence (see `refusal`). */
  async setBudgets(change: { companyPerDay?: unknown; agentPerDay?: unknown; planRunsPerDay?: unknown }): Promise<Budgets> {
    const body: Record<string, unknown> = {}

    if ('companyPerDay' in change) {
      body.company_per_day = change.companyPerDay
    }

    if ('agentPerDay' in change) {
      body.agent_per_day = change.agentPerDay
    }

    if ('planRunsPerDay' in change) {
      body.plan_runs_per_day = change.planRunsPerDay
    }

    const saved = await call<{ budgets: WireBudgets; plan_runs_per_day?: null | number }>('/budgets', { method: 'PUT', body })

    return toBudgets(saved.budgets, saved.plan_runs_per_day)
  },

  /** Everything that waits, oldest first, and what was decided or lost since `todayFrom`, newest first. */
  async approvals(todayFrom: string): Promise<{ waiting: ApprovalRequest[]; decided: ApprovalRequest[] }> {
    const wire = await call<{ waiting: WireRequest[]; decided: WireRequest[] }>(withQuery('/approvals', { today_from: todayFrom }))

    return { waiting: wire.waiting.map(toRequest), decided: wire.decided.map(toRequest) }
  },

  /** The Owner's answer to a card for what an Agent added to a folder's hidden history. It waits
   *  on the add-on's list, not in the engine, so the add-on's own door takes the answer. */
  async answerHold(id: string, choice: 'keep' | 'remove'): Promise<boolean> {
    await call(`/history-holds/${encodeURIComponent(id)}`, { method: 'POST', body: { choice } })

    return true
  }
}

/** Whether a request is a card for what appeared in a folder's hidden history. The add-on says so
 *  in a field of its own, kept in its store by the request's number: a tool call's id cannot. */
/** What the add-on's card says an Agent asked for in a folder's hidden history (`folder.py`, `Outside.headline`).
 *  A change outside the folder reads "Change <place>", so the two are told apart by it. */
const HISTORY_ASK = 'An Agent wants to change the hidden history of this folder'

/** Whether a request is an Agent asking to change the hidden history of a Workspace's folder. */
export function isHistoryAsk(request: Pick<ApprovalRequest, 'hold' | 'kind' | 'summary'>): boolean {
  return request.kind === 'folder' && request.hold !== true && request.summary.startsWith(HISTORY_ASK)
}

export function isHistoryHold(request: Pick<ApprovalRequest, 'hold'>): boolean {
  return request.hold === true
}
