// The Session that was started a moment ago and has no first message yet: which Agent it is with,
// and in which folder. Kept where the engine app's own opening screen can read it too.
// Like `conversations`, it imports nothing from the app, so any file may read it.
import { host } from '@hermes/plugin-sdk'
import { useSyncExternalStore } from 'react'

export interface DraftSession {
  agentId: string
  folder: string
}

let draft: DraftSession | null = null
const listeners = new Set<() => void>()

export function setDraftSession(next: DraftSession | null): void {
  if (draft === next || (draft && next && draft.agentId === next.agentId && draft.folder === next.folder)) {
    return
  }

  draft = next
  listeners.forEach(listener => listener())
}

const subscribe = (listener: () => void) => {
  listeners.add(listener)

  return () => listeners.delete(listener)
}

const read = () => draft

export function useDraftSession(): DraftSession | null {
  return useSyncExternalStore(subscribe, read, read)
}

/** Start a Session: a new conversation with this Agent, in this folder. It opens on screen,
 *  empty, and becomes a conversation the engine keeps with the Owner's first message. */
export function startSession(agentId: string, folder: string, words?: string): void {
  setDraftSession({ agentId, folder })
  host.newChatInFolder(folder, { connectionId: host.state.connectionId.get() ?? 'local', profile: agentId }, words)
}
