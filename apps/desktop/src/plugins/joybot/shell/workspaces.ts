// The Workspaces every screen shows: the engine's list, with what the Owner saved a moment ago laid
// over it, so a new Workspace is on the rail at once and not at the list's next refresh.
import { useSyncExternalStore } from 'react'

import type { Workspace } from '../brain/api'
import { useWorkspaces } from '../brain/useBrain'

let saved: readonly Workspace[] = []
const listeners = new Set<() => void>()

const publish = (next: readonly Workspace[]) => {
  saved = next
  listeners.forEach(listener => listener())
}

/** A Workspace as the engine answered when it was made or changed. */
export function noteSavedWorkspace(workspace: Workspace): void {
  publish([...saved.filter(other => other.id !== workspace.id), workspace])
}

/** For tests. */
export function forgetSavedWorkspaces(): void {
  publish([])
}

/** The engine's list with the saved ones over it. A saved one gives way once the list says the same. */
export function mergeSaved(fromEngine: Workspace[], lately: readonly Workspace[]): Workspace[] {
  const waiting = lately.filter(mine => {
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
