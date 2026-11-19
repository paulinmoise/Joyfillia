// What Mission Control says, worked out from the Agents. Pure functions only.
import type { JoyAgent } from './agents'
import { t } from './i18n'
import { MASCOT_NAMES, type MascotName } from './ui/mascots/names'

const text = t.missionControl

const WEEKDAY = new Intl.DateTimeFormat('en-GB', { weekday: 'long' })
const MONTH = new Intl.DateTimeFormat('en-GB', { month: 'long' })

/** "Good evening, Moses." The name is left out while it is not known. */
export function greeting(hour: number, ownerName: string): string {
  const part = hour >= 5 && hour < 12 ? text.greeting.morning : hour >= 12 && hour < 18 ? text.greeting.afternoon : text.greeting.evening
  const name = ownerName.trim()

  return name ? `${part}, ${name}.` : `${part}.`
}

/** "Sunday 15 November". */
export function todayLine(date: Date): string {
  return `${WEEKDAY.format(date)} ${date.getDate()} ${MONTH.format(date)}`
}

export function needsYou(agents: JoyAgent[]): JoyAgent[] {
  return agents.filter(agent => agent.state === 'needs-owner')
}

export function liveNow(agents: JoyAgent[]): JoyAgent[] {
  return agents.filter(agent => agent.state === 'working')
}

/** The Agents waiting for the Owner for a reason that is not already listed as a request of theirs. */
export function waitingBesides(agents: JoyAgent[], requests: { agentId: string }[]): JoyAgent[] {
  const askers = new Set(requests.map(request => request.agentId))

  return needsYou(agents).filter(agent => !askers.has(agent.id))
}

/** The one line under the greeting. `waiting` is how many things need the Owner, when the caller
 *  has counted more than Agents: requests to send something, a Budget that is used up. */
export function summaryLine(agents: JoyAgent[], waiting = needsYou(agents).length): string {
  if (agents.length === 0) {
    return text.summary.noAgents
  }

  if (waiting > 0) {
    return text.summary.needsYou(waiting)
  }

  const working = liveNow(agents).length

  return working > 0 ? text.summary.working(working) : text.summary.idle
}

/** One Workspace as Home shows it. */
export interface WorkspaceRow {
  id: number
  name: string
  /** The colour of its tile: that of one of its Members, when it has one. */
  tint?: MascotName
  members: number
  /** The Member the Owner should hear about first: one that waits for them, else one at work. */
  about: null | { name: string; state: 'needs-owner' | 'working' }
  /** What its Members spent today. Null when it is not known, or would be counted wrongly. */
  spent: null | number
}

/**
 * Home's list of Workspaces. Spending is recorded by Agent, so a Workspace's amount is its Members'.
 * It is given only when every Member belongs to this Workspace alone: an Agent in two Workspaces
 * would be counted in both, and a wrong amount is worse than none.
 */
export function workspaceRows(
  workspaces: { id: number; name: string; memberIds: string[]; tint?: null | string }[],
  agents: JoyAgent[],
  spentByAgent: null | Record<string, number>
): WorkspaceRow[] {
  const homes = new Map<string, number>()

  for (const workspace of workspaces) {
    for (const id of workspace.memberIds) {
      homes.set(id, (homes.get(id) ?? 0) + 1)
    }
  }

  return workspaces.map(workspace => {
    const members = agents.filter(agent => workspace.memberIds.includes(agent.id))
    const first = members.find(agent => agent.state === 'needs-owner') ?? members.find(agent => agent.state === 'working')
    const shared = workspace.memberIds.some(id => (homes.get(id) ?? 0) > 1)

    return {
      id: workspace.id,
      name: workspace.name,
      // The colour the Owner picked for the tile, else that of its first Member.
      tint: (MASCOT_NAMES as readonly string[]).includes(workspace.tint ?? '') ? (workspace.tint as MascotName) : members[0]?.mascot,
      members: members.length,
      about: first ? { name: first.name, state: first.state as 'needs-owner' | 'working' } : null,
      spent: spentByAgent && !shared ? workspace.memberIds.reduce((sum, id) => sum + (spentByAgent[id] ?? 0), 0) : null
    }
  })
}
