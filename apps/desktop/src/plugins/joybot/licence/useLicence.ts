// Asks the add-on where the Owner stands on Free's limits, and keeps the last answer for every screen
// that shows a line about it. Like `shell/workspaces`, it needs no provider, so a screen that shows
// the line renders the same anywhere; an add-on that cannot be asked leaves the line out.
import { useEffect, useSyncExternalStore } from 'react'

import { call } from '../brain/api'

import { type Licence, type LimitKind, mayStart, toLicence } from './model'
import { renewPro } from './proDialog'

const REFRESH_MS = 10_000

/** What a screen knows that the add-on cannot count: a Workspace's open Sessions, a team's workers. */
export interface Asked {
  openSessions?: number
  workers?: number
}

let current: Licence | null = null
const listeners = new Set<() => void>()

/** The add-on's answer, or null when it cannot be had. Never throws: a limit is a check, not a wall. */
export async function askLicence(asked: Asked = {}): Promise<Licence | null> {
  const query = new URLSearchParams()

  if (asked.openSessions !== undefined) {
    query.set('open_sessions', String(asked.openSessions))
  }

  if (asked.workers !== undefined) {
    query.set('workers', String(asked.workers))
  }

  try {
    return toLicence(await call<unknown>(`/licence${query.size ? `?${query}` : ''}`))
  } catch {
    return null
  }
}

/** The add-on's sentence when Free has no room for the step the plugin is about to run itself, else null.
 *  Asked fresh each time, never from the last answer on screen: what was true a minute ago may not be.
 *  When the add-on cannot be asked the answer is null, so the step goes on. */
export async function refusalBefore(kind: LimitKind, asked: Asked = {}): Promise<null | string> {
  const may = mayStart(await askLicence(asked), kind)

  return may.may ? null : may.sentence
}

/** Reads the add-on again for the screens. A failed read leaves what they show as it was. */
export async function refreshLicence(): Promise<void> {
  const next = await askLicence()

  if (next) {
    current = next
    listeners.forEach(listener => listener())
  }
}

/** For tests. */
export function forgetLicence(): void {
  current = null
  listeners.forEach(listener => listener())
}

const subscribe = (listener: () => void) => {
  listeners.add(listener)

  return () => listeners.delete(listener)
}

const read = () => current

/** Free or Pro and each limit, null until the add-on has answered. Asked again when `watch` changes
 *  (pass the number of Workspaces) and every few seconds. */
export function useLicence(watch?: unknown): Licence | null {
  useEffect(() => {
    // Every screen with a Free line has this: the add-on renews Pro here when it is due (phase 3c).
    renewPro()
    void refreshLicence()

    const timer = setInterval(() => void refreshLicence(), REFRESH_MS)

    return () => clearInterval(timer)
  }, [watch])

  return useSyncExternalStore(subscribe, read, read)
}
