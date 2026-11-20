// The place in the bar where the page that is open may put its own controls (the Roadmap's
// filter, Tidy and New card). The bar is drawn once, by the list beside the rail, so a page
// cannot hand it props: the bar keeps the place here, and the page draws into it.
import { useSyncExternalStore } from 'react'

let slot: HTMLElement | null = null
const listeners = new Set<() => void>()

/** Given to the place's `ref` by the bar. */
export function setBarSlot(element: HTMLElement | null): void {
  if (element !== slot) {
    slot = element
    listeners.forEach(listener => listener())
  }
}

const subscribe = (listener: () => void) => {
  listeners.add(listener)

  return () => listeners.delete(listener)
}

const read = () => slot

/** The bar's place for a page's controls. Null while no bar is on screen. */
export function useBarSlot(): HTMLElement | null {
  return useSyncExternalStore(subscribe, read, () => null)
}
