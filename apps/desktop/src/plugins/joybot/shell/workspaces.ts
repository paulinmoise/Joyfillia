// The Workspaces every screen shows: the engine's list, with what the Owner saved a moment ago laid
// over it, so a new Workspace is on the rail at once and not at the list's next refresh.
import { useSyncExternalStore } from 'react'

import type { Workspace } from '../brain/api'
import { useWorkspaces } from '../brain/useBrain'

/** How long a Workspace the Owner just saved is shown before the engine's list has to hold it. */
export const SAVED_MS = 30_000

interface Saved {
  workspace: Workspace
  at: number
}

let saved: readonly Saved[] = []
const listeners = new Set<() => void>()

const publish = (next: readonly Saved[]) => {
  saved = next
  listeners.forEach(listener => listener())
}

/** A Workspace as the engine answered when it was made or changed. */
export function noteSavedWorkspace(workspace: Workspace, now = Date.now()): void {
  publish([...saved.filter(other => other.workspace.id !== workspace.id), { workspace, at: now }])
}

/** For tests. */
export function forgetSavedWorkspaces(): void {
  publish([])
}

/** The engine's list with the saved ones over it. A saved one gives way once the list says the
 *  same, or after `SAVED_MS` if it never does: the engine's list is the truth, and a Workspace
 *  that is gone from it must not stay on the rail. */
export function mergeSaved(fromEngine: Workspace[], lately: readonly Saved[], now = Date.now()): Workspace[] {
  const fresh = lately.filter(one => now - one.at < SAVED_MS).map(one => one.workspace)

  const waiting = fresh.filter(mine => {
    const theirs = fromEngine.find(other => other.id === mine.id)

    return !theirs || (theirs.folder ?? null) !== (mine.folder ?? null) || theirs.name !== mine.name
  })

  if (waiting.length === 0) {
    return fromEngine
  }

  const merged = fromEngine.map(theirs => waiting.find(mine => mine.id === theirs.id) ?? theirs)

  return [...merged, ...waiting.filter(mine => !fromEngine.some(other => other.id === mine.id))]
}

const subscribe = (listener: () => void) => {
  listeners.add(listener)

  return () => listeners.delete(listener)
}

const read = () => saved

/** Every Workspace, for the rail, the list and Home. */
export function useAllWorkspaces(): Workspace[] {
  const fromEngine = useWorkspaces()
  const lately = useSyncExternalStore(subscribe, read, read)

  return mergeSaved(fromEngine, lately)
}
