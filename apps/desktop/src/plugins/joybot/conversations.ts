// Whose each conversation is, and what the Owner is called, kept where Hermes's conversation screen
// can read it: that screen knows a conversation's id and nothing about JoyBot's Agents.
// Like `looks`, it imports nothing from the app, so any file may read it.
import { useSyncExternalStore } from 'react'

export interface Speaker {
  /** The Agent's id. */
  id: string
  /** The Agent's name as JoyBot's sidebar shows it. */
  name: string
}

let speakers: Readonly<Record<string, Speaker>> = {}
/** The Agents of Sessions: conversations that are nobody's standing one. */
let sessionSpeakers: Readonly<Record<string, Speaker>> = {}
let ownerName = ''
const listeners = new Set<() => void>()

/** Replaces the list: one entry per Agent that has a standing conversation, by that conversation's stored id. */
export function setSpeakers(next: Record<string, Speaker>): void {
  const ids = Object.keys(next)

  const unchanged =
    ids.length === Object.keys(speakers).length &&
    ids.every(id => speakers[id]?.id === next[id].id && speakers[id]?.name === next[id].name)

  if (unchanged) {
    return
  }

  speakers = next
  listeners.forEach(listener => listener())
}

const subscribe = (listener: () => void) => {
  listeners.add(listener)

  return () => listeners.delete(listener)
}

const sameSpeakers = (a: Readonly<Record<string, Speaker>>, b: Record<string, Speaker>) => {
  const ids = Object.keys(b)

  return ids.length === Object.keys(a).length && ids.every(id => a[id]?.id === b[id].id && a[id]?.name === b[id].name)
}

/** The stored ids of the Agents' standing conversations: those are reached from the staff and are not Sessions. */
export function standingIds(): ReadonlySet<string> {
  return new Set(Object.keys(speakers))
}

/** Replaces the list of Sessions' Agents, by each Session's stored id. */
export function setSessionSpeakers(next: Record<string, Speaker>): void {
  if (sameSpeakers(sessionSpeakers, next)) {
    return
  }

  sessionSpeakers = next
  listeners.forEach(listener => listener())
}

/** What the Owner is called. '' while it is not known. */
export function setOwnerName(next: string): void {
  if (next === ownerName) {
    return
  }

  ownerName = next
  listeners.forEach(listener => listener())
}

export function useOwnerName(): string {
  return useSyncExternalStore(
    subscribe,
    () => ownerName,
    () => ownerName
  )
}

/** The Agent a conversation is with, or undefined when it is not known. A standing conversation's
 *  Agent comes first: it is the one the Owner named it by. */
export function useSpeaker(conversationId: null | string): Speaker | undefined {
  const read = () => (conversationId ? (speakers[conversationId] ?? sessionSpeakers[conversationId]) : undefined)

  return useSyncExternalStore(subscribe, read, read)
}
