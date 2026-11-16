// Whose standing conversation each one is, kept where Hermes's conversation screen can read it:
// that screen knows a conversation's id and nothing about GwizaBot's Agents.
// Like `looks`, it imports nothing from the app, so any file may read it.
import { useSyncExternalStore } from 'react'

export interface Speaker {
  /** The Agent's id. */
  id: string
  /** The Agent's name as GwizaBot's sidebar shows it. */
  name: string
}

let speakers: Readonly<Record<string, Speaker>> = {}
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

/** The Agent a conversation belongs to, or undefined when it is nobody's standing conversation. */
export function useSpeaker(conversationId: null | string): Speaker | undefined {
  const read = () => (conversationId ? speakers[conversationId] : undefined)

  return useSyncExternalStore(subscribe, read, read)
}
