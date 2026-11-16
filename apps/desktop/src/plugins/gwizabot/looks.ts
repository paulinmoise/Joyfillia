// The name and character the Owner gave each Agent, kept where every screen can read them at
// once: GwizaBot's own, and Hermes's kept ones (which only know an Agent's id).
// It imports nothing from the app, so any file may read it.
import { useSyncExternalStore } from 'react'

import type { MascotName } from './ui/mascots/names'

export interface Look {
  name?: string
  mascot?: MascotName
}

/** How long a look the Owner just saved is shown before the engine's list has to agree with it. */
export const PENDING_MS = 15_000

let looks: Readonly<Record<string, Look>> = {}
const pending = new Map<string, { look: Look; at: number }>()
const listeners = new Set<() => void>()

const same = (a: Look | undefined, b: Look | undefined) => a?.name === b?.name && a?.mascot === b?.mascot

function publish(next: Record<string, Look>): void {
  const kept = Object.fromEntries(Object.entries(next).map(([id, look]) => [id, same(looks[id], look) ? looks[id] : look]))
  const ids = Object.keys(kept)

  if (ids.length === Object.keys(looks).length && ids.every(id => kept[id] === looks[id])) {
    return
  }

  looks = kept
  listeners.forEach(listener => listener())
}

/** Replaces every Agent's look. For tests, and for a list that is known to be the truth. */
export function setLooks(next: Record<string, Look>): void {
  pending.clear()
  publish(next)
}

/** The look the Owner saved a moment ago. It shows at once, before the engine's list catches up. */
export function noteSavedLook(agentId: string, look: Look, now: number): void {
  pending.set(agentId, { look, at: now })
  publish({ ...looks, [agentId]: look })
}

/** What the engine's list says, with anything saved in the last moments laid over it. A saved
 *  look gives way once the list agrees with it, or after `PENDING_MS` if it never does. */
export function mergeLooks(fromEngine: Record<string, Look>, now: number): Record<string, Look> {
  const merged = { ...fromEngine }

  for (const [agentId, saved] of pending) {
    if (same(fromEngine[agentId], saved.look) || now - saved.at >= PENDING_MS) {
      pending.delete(agentId)
    } else {
      merged[agentId] = saved.look
    }
  }

  return merged
}

/** Takes the engine's list of looks and shows it, keeping what was saved a moment ago. */
export function syncLooks(fromEngine: Record<string, Look>, now: number): Record<string, Look> {
  const merged = mergeLooks(fromEngine, now)

  publish(merged)

  return merged
}

const subscribe = (listener: () => void) => {
  listeners.add(listener)

  return () => listeners.delete(listener)
}

/** Every Agent's look, re-read whenever one changes. */
export function useLooks(): Readonly<Record<string, Look>> {
  return useSyncExternalStore(
    subscribe,
    () => looks,
    () => looks
  )
}

/** One Agent's look, re-read whenever it changes. */
export function useLook(agentId: string): Look | undefined {
  return useSyncExternalStore(
    subscribe,
    () => looks[agentId],
    () => looks[agentId]
  )
}
