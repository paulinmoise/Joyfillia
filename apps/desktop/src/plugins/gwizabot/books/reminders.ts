// While a request waits for the Owner's answer, the app reminds them every three hours.
// The reminders come from the app, so they stop while it is closed.
import { host } from '@hermes/plugin-sdk'
import { useEffect, useRef } from 'react'

import { useAgents } from '../hermes'
import { t } from '../i18n'

import type { ApprovalRequest } from './api'
import { useApprovals } from './useBooks'

const text = t.approvals.reminder

export const REMIND_EVERY_MS = 3 * 60 * 60 * 1000
const CHECK_EVERY_MS = 60_000
const STORE_KEY = 'gwizabot.approval-reminders'
const APPROVALS = '/approvals'

/** The waiting requests the Owner should be reminded of now: three hours after each was asked,
 *  and three hours after each reminder. `lastReminded` maps a request to when it was last reminded. */
export function dueReminders(waiting: ApprovalRequest[], lastReminded: Record<string, number>, now: number): ApprovalRequest[] {
  return waiting.filter(request => {
    if (request.outcome !== null) {
      return false
    }

    const since = lastReminded[request.callId] ?? new Date(request.askedAt).getTime()

    return Number.isFinite(since) && now - since >= REMIND_EVERY_MS
  })
}

export interface ReminderDeps {
  /** When each request was last reminded, as kept across a reload. */
  read: () => Record<string, number>
  write: (next: Record<string, number>) => void
  /** The app's own notifier. */
  toast: (reminder: { title: string; message: string }) => void
  /** A Windows notification, when the system allows one. */
  system: (reminder: { title: string; message: string }) => void
  now: () => number
}

// What was reminded while the record could not be written, so a full disk does not mean a reminder a minute.
const unwritten = new WeakMap<ReminderDeps, Record<string, number>>()

/** Shows one reminder per due request and writes down that it did. Returns how many it showed. */
export function remind(waiting: ApprovalRequest[], names: Record<string, string>, deps: ReminderDeps): number {
  let kept: Record<string, number> = {}

  try {
    kept = deps.read() ?? {}
  } catch {
    kept = {}
  }

  const known = { ...kept, ...unwritten.get(deps) }
  const now = deps.now()
  const due = dueReminders(waiting, known, now)

  for (const request of due) {
    const reminder = { title: text.title(names[request.agentId] ?? request.agentId), message: request.summary }

    deps.toast(reminder)

    try {
      deps.system(reminder)
    } catch {
      // The system said no. The reminder inside the app was shown.
    }

    known[request.callId] = now
  }

  // Only what still waits is kept, so the record does not grow for ever.
  const next = Object.fromEntries(waiting.filter(request => request.callId in known).map(request => [request.callId, known[request.callId]]))

  try {
    deps.write(next)
    unwritten.delete(deps)
  } catch {
    unwritten.set(deps, next)
  }

  return due.length
}

const browserDeps: ReminderDeps = {
  read: () => JSON.parse(window.localStorage.getItem(STORE_KEY) ?? '{}') as Record<string, number>,
  write: next => window.localStorage.setItem(STORE_KEY, JSON.stringify(next)),
  toast: ({ title, message }) =>
    host.notify({
      kind: 'info',
      title,
      message,
      persistent: true,
      action: { label: text.open, onClick: () => host.navigate(APPROVALS) }
    }),
  system: ({ title, message }) => void window.hermesDesktop?.notify?.({ title, body: message, tag: 'gwizabot-approvals', activate: APPROVALS }),
  now: () => Date.now()
}

/** Mounted once, in the sidebar, so it runs whichever page is open. */
export function useApprovalReminders(): void {
  const { waiting, known } = useApprovals()
  const { agents } = useAgents()
  const latest = useRef({ waiting, agents, known })

  latest.current = { waiting, agents, known }

  useEffect(() => {
    const check = () => {
      const { agents: staff, known: listed, waiting: open } = latest.current

      // Until the engine has answered once there is no list to remind from.
      if (listed) {
        remind(open, Object.fromEntries(staff.map(agent => [agent.id, agent.name])), browserDeps)
      }
    }

    check()
    const timer = setInterval(check, CHECK_EVERY_MS)

    return () => clearInterval(timer)
  }, [])
}
