// The clash the last "Merge what is done" stopped at, per team (brief 016): set by the Terminal tool's
// foot, read by the panes and by the clash card above the message box. Kept only while the app runs:
// the next merge finds the clash again if it is still there. After the Owner kept the folder's version,
// the team is "kept" until the next merge, so the card can say to merge again.
import { useSyncExternalStore } from 'react'

import type { TeamClash } from './api'

let clashes: Readonly<Record<number, 'kept' | TeamClash>> = {}
const listeners = new Set<() => void>()

/** What the last merge said of the team: the clash it stopped at, or none. */
export function setClash(missionId: number, clash: 'kept' | null | TeamClash): void {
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

/** The clash the team's last merge stopped at; "kept" once the Owner settled it, until the next merge. */
export function useClash(missionId: null | number | undefined): 'kept' | null | TeamClash {
  const all = useSyncExternalStore(
    subscribe,
    () => clashes,
    () => clashes
  )

  return missionId == null ? null : (all[missionId] ?? null)
}
