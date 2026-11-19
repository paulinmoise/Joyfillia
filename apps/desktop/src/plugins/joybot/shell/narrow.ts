// Whether the window is too narrow for the full layout: below this the list folds away and the rail stays.
// The same number stands in ui/shell.css, which narrows the left pane itself.
import { useSyncExternalStore } from 'react'

export const NARROW_BELOW = 1360

const query = () => (typeof window === 'undefined' || !window.matchMedia ? null : window.matchMedia(`(max-width: ${NARROW_BELOW - 1}px)`))

const subscribe = (listener: () => void) => {
  const media = query()

  media?.addEventListener('change', listener)

  return () => media?.removeEventListener('change', listener)
}

const read = () => query()?.matches ?? false

export function useNarrow(): boolean {
  return useSyncExternalStore(subscribe, read, () => false)
}
