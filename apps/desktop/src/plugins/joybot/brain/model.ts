// What the Brain screen says about a Memory, worked out from the data. Pure functions only.
import { t } from '../i18n'

import type { BrainProblem, Memory, Workspace } from './api'

const text = t.brain

const OWNER = 'owner'
const MONTH = new Intl.DateTimeFormat('en-GB', { month: 'short' })

const two = (n: number) => String(n).padStart(2, '0')
const clock = (date: Date) => `${two(date.getHours())}:${two(date.getMinutes())}`
const dayStart = (date: Date) => new Date(date.getFullYear(), date.getMonth(), date.getDate())

/** Midnight on the PC's own clock, as the UTC time the engine counts "new today" from. */
export function startOfToday(now: Date): string {
  return dayStart(now).toISOString().replace(/\.\d{3}Z$/, 'Z')
}

/** "You", the Agent's name as the sidebar shows it, or its raw id once the Agent is gone. */
export function whoRecorded(memory: Memory, agentNames: Record<string, string>): string {
  return memory.recordedBy === OWNER ? text.who.owner : (agentNames[memory.recordedBy] ?? memory.recordedBy)
}

/** "Company memory", or the Workspace's name. */
export function whereLabel(memory: Memory, workspaces: Workspace[]): string {
  if (memory.layer === 'company') {
    return text.layers.company
  }

  return workspaces.find(workspace => workspace.id === memory.workspaceId)?.name ?? text.layers.workspaceFallback
}

/** "Today 14:02", "Yesterday", "12 Nov", "31 Dec 2025". Empty for a date that cannot be read. */
export function dayLabel(recordedAt: string, now: Date): string {
  const date = new Date(recordedAt)

  if (Number.isNaN(date.getTime())) {
    return ''
  }

  const daysAgo = Math.round((dayStart(now).getTime() - dayStart(date).getTime()) / 86_400_000)

  if (daysAgo === 0) {
    return text.when.today(clock(date))
  }

  if (daysAgo === 1) {
    return text.when.yesterday
  }

  const short = `${date.getDate()} ${MONTH.format(date)}`

  return date.getFullYear() === now.getFullYear() ? short : `${short} ${date.getFullYear()}`
}

/** The shown names of Agents that are not running the Brain: never loaded it, still on an
 *  older copy of it, or `failed` at the last attempt to connect them. */
export function notConnected(
  agents: { id: string; name: string }[],
  connected: Record<string, string>,
  failed: string[] = []
): string[] {
  return agents.filter(agent => !(agent.id in connected) || failed.includes(agent.id)).map(agent => agent.name)
}

/** The local time of a problem the Brain noted today, or null. Yesterday's is not kept on screen. */
export function problemToday(problem: BrainProblem | null, now: Date): null | string {
  if (!problem) {
    return null
  }

  const date = new Date(problem.at)

  return !Number.isNaN(date.getTime()) && dayStart(date).getTime() === dayStart(now).getTime() ? clock(date) : null
}
