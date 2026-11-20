// The clash the last "Merge what is done" stopped at, per team (brief 016): set by the Terminal tool's
// foot, read by the panes and by the clash card above the message box. Kept only while the app runs:
// the next merge finds the clash again if it is still there.
import { useSyncExternalStore } from 'react'

import type { TeamClash } from './api'

let clashes: Readonly<Record<number, TeamClash>> = {}
const listeners = new Set<() => void>()

export function setClash(missionId: number, clash: null | TeamClash): void {
  const { [missionId]: _gone, ...others } = clashes

  clashes = clash ? { ...others, [missionId]: clash } : others
  listeners.forEach(listener => listener())
}

/** For tests: no team has a clash. */
export function forgetClashes(): void {
  clashes = {}
  listeners.forEach(listener => listener())
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener)

  return () => listeners.delete(listener)
}

export function useClash(missionId: null | number | undefined): null | TeamClash {
  const all = useSyncExternalStore(
    subscribe,
    () => clashes,
    () => clashes
  )

  return missionId == null ? null : (all[missionId] ?? null)
}
