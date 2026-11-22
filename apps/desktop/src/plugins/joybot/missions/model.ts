// What the screens say about a Mission, worked out from the data. Pure functions only.
import { spentLabel } from '../books/model'
import { t } from '../i18n'
import type { TeamProblem } from '../team/api'

import type { Mission, MissionCost, MissionLine, MissionPage, MissionState, MissionTask, Verdict } from './api'

const text = t.missions

/** How many Plans of one Mission the engine lets be refused (`REFUSALS_MOST` in mission_books.py). */
export const REFUSALS_MOST = 5

/** Nothing more will happen in a finished Mission. A failed one is not finished: it waits to be stopped. */
export function isFinished(state: MissionState): boolean {
  return state === 'accepted' || state === 'stopped'
}

/** The Boss's Plans were refused so often that the Mission takes no more. */
export function planningStopped(mission: Mission): boolean {
  return (mission.state === 'planning' || mission.state === 'sent_back') && mission.planRefusals >= REFUSALS_MOST
}

/** How long a Boss is given to hand over its first Plan before the Mission is said to have none.
 *  On the real app a Plan came 6 to 20 seconds after Start, and within a few minutes when refused first. */
export const PLAN_WAIT_MS = 5 * 60_000

/** No Plan has come in the time a Plan takes: the request never reached the Boss, the Boss
 *  answered in words, or the engine was restarted in the middle. Nothing will move it but the Owner. */
export function planOverdue(mission: Mission, now: number): boolean {
  const stated = Date.parse(mission.startedAt)

  return mission.state === 'planning' && !planningStopped(mission) && Number.isFinite(stated) && now - stated > PLAN_WAIT_MS
}

/** A Mission that only the Owner can move on. `now` is the time in milliseconds; without it a
 *  Mission that waits too long for its Plan is not counted. */
export function needsOwner(line: Pick<MissionLine, 'mission'>, now?: number): boolean {
  const { mission } = line

  return (
    mission.state === 'for_owner' ||
    mission.state === 'failed' ||
    planningStopped(mission) ||
    (now !== undefined && planOverdue(mission, now))
  )
}

/** What one Mission asks of the Owner in Needs you, each on a line of its own (brief 027): the Chief of
 *  Staff once for each worker that has stopped for good, the team's own Budget when it is used up, and otherwise
 *  the Mission itself when only the Owner can move it on. A team whose workers stopped for good is not also
 *  said to be unable to go on: that would be a second line for the same failure. */
export type Ask = { kind: 'budget' } | { kind: 'mission' } | { kind: 'problem'; problem: TeamProblem }

export function asksOf(line: Pick<MissionLine, 'mission' | 'team'>, now?: number): Ask[] {
  const problems = line.team?.problems ?? []
  const asks: Ask[] = problems.map(problem => ({ kind: 'problem', problem }))

  if (line.team?.budget?.reached && !isFinished(line.mission.state)) {
    asks.push({ kind: 'budget' })
  }

  if (problems.length === 0 && needsOwner(line, now)) {
    asks.push({ kind: 'mission' })
  }

  return asks
}

function howFar(line: MissionLine, names: Record<string, string>, now?: number): string {
  const name = (agent: string) => names[agent] ?? agent

  switch (line.mission.state) {
    case 'planning':
      return planningStopped(line.mission)
        ? text.line.planningStopped
        : now !== undefined && planOverdue(line.mission, now)
          ? text.line.noPlanYet
          : text.line.planning
    case 'working': {
      const done = text.line.tasksDone(line.tasksDone, line.tasksTotal)

      if (line.working.length === 0) {
        return done
      }

      return `${done} · ${line.working.length === 1 ? text.line.oneWorking(name(line.working[0])) : text.line.manyWorking(line.working.length)}`
    }

    case 'in_review':
      return text.line.inReview(name(line.reviewer))

    case 'for_owner':
      return text.line.forOwner

    case 'accepted':
      return text.line.accepted

    case 'sent_back':
      return planningStopped(line.mission) ? text.line.planningStopped : text.line.sentBack(name(line.mission.lead))

    case 'stopped':
      return text.line.stopped

    default:
      // A Mission with a failed Task is never "working", whatever else is still running.
      return text.line.failed
  }
}

/** One Mission in one line: "2 of 3 Tasks done · Frank is working", "In Review with Teta",
 *  "Yours to decide", "Waiting for a Budget". `names` are the Agents' shown names by id. */
export function lineLabel(line: MissionLine, names: Record<string, string>, now?: number): string {
  const state = line.mission.state
  const moving = state === 'working' || state === 'in_review'

  if (moving && line.waitingReason) {
    return line.waitingReason === 'budget' ? text.line.budget : text.line.approvalsOff
  }

  // What is on the task board was not read: the line is how the Mission last was.
  return !line.board && (moving || state === 'for_owner' || state === 'failed') ? text.line.lastSeen(howFar(line, names, now)) : howFar(line, names, now)
}

/** One Task's state. A Task the task board could not be read for has none. */
export function taskLabel(task: MissionTask): string {
  const now = task.now

  if (!now) {
    return text.task.unread
  }

  switch (now.status) {
    case 'failed':
      return text.task.failed[now.failedReason ?? 'parked'] ?? text.task.failed.parked

    case 'paused':
      return text.task.paused[now.pausedFor ?? 'budget'] ?? text.task.paused.budget

    default:
      return text.task[now.status] ?? text.task.unread
  }
}

/** What a Task handed back, as far as it is shown: its summary, else its result. */
export function handedBack(task: MissionTask): string {
  return task.now?.summary.trim() || task.now?.result.trim() || ''
}

/** "$0.42", "$0.42 + 12 on your plan", "12 calls on your plan". Never "$0.00" beside calls that
 *  have no amount, and "Nothing spent yet" while no call was made at all. */
export function costLabel(cost: MissionCost, state?: MissionState): string {
  if (cost.company > 0 || cost.unpricedCalls > 0 || cost.onPlanCalls > 0) {
    return spentLabel(cost.company, cost.unpricedCalls, cost.onPlanCalls)
  }

  // While the Boss plans, its calls are not known to belong to the Mission until it answers.
  return state === 'planning' ? text.page.costPlanning : text.page.costNone
}

export function verdictLabel(verdict: Verdict): string {
  return verdict.passes === null ? text.page.verdict.none : verdict.passes ? text.page.verdict.passes : text.page.verdict.changes
}

/** Accept and Send back: only while it is the Owner's to decide, and the engine can vouch for it. */
export function canDecide(page: Pick<MissionPage, 'board' | 'mission' | 'team'>): boolean {
  // A team is never accepted or sent back: its work is merged from its Boss's Session (brief 016).
  return page.mission.state === 'for_owner' && page.board && !page.team
}

export function canStop(page: Pick<MissionPage, 'mission'>): boolean {
  return !isFinished(page.mission.state)
}

/** The one line for a Mission, from its page: the same words the list on Home uses. */
export function pageLine(page: MissionPage): MissionLine {
  const read = [...page.tasks, ...(page.review ? [page.review] : [])]

  return {
    mission: page.mission,
    board: page.board,
    waitingReason: page.waitingReason,
    tasksTotal: page.tasks.length,
    tasksDone: page.tasks.filter(task => task.now?.status === 'done').length,
    working: [...new Set(read.filter(task => task.now?.status === 'running').map(task => task.agent))].sort(),
    reviewer: page.mission.reviewer
  }
}
