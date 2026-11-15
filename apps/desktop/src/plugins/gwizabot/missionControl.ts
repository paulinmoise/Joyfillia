// What Mission Control says, worked out from the Agents. Pure functions only.
import type { GwizaAgent } from './agents'
import { t } from './i18n'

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

export function needsYou(agents: GwizaAgent[]): GwizaAgent[] {
  return agents.filter(agent => agent.state === 'needs-owner')
}

export function liveNow(agents: GwizaAgent[]): GwizaAgent[] {
  return agents.filter(agent => agent.state === 'working')
}

/** The one line under the greeting. */
export function summaryLine(agents: GwizaAgent[]): string {
  if (agents.length === 0) {
    return text.summary.noAgents
  }

  const waiting = needsYou(agents).length

  if (waiting > 0) {
    return text.summary.needsYou(waiting)
  }

  const working = liveNow(agents).length

  return working > 0 ? text.summary.working(working) : text.summary.idle
}
