// Which place the list beside the rail shows: Home, or one Workspace.
// It imports nothing from the app, so any file may read it.
import { useSyncExternalStore } from 'react'

/** 'home', or a Workspace's id. */
export type Place = 'home' | number

const KEY = 'joybot.place'
const listeners = new Set<() => void>()

function stored(): Place {
  try {
    const kept = Number(window.localStorage.getItem(KEY))

    return Number.isInteger(kept) && kept > 0 ? kept : 'home'
  } catch {
    return 'home'
  }
}

let place: Place = typeof window === 'undefined' ? 'home' : stored()

export function setPlace(next: Place): void {
  if (next === place) {
    return
  }

  place = next

  try {
    if (next === 'home') {
      window.localStorage.removeItem(KEY)
    } else {
      window.localStorage.setItem(KEY, String(next))
    }
  } catch {
    // The place still holds for this window; it is only not kept for the next start.
  }

  listeners.forEach(listener => listener())
}

const subscribe = (listener: () => void) => {
  listeners.add(listener)

  return () => listeners.delete(listener)
}

const read = () => place

export function usePlace(): Place {
  return useSyncExternalStore(subscribe, read, read)
}
