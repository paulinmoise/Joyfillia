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

// Asking to see a Workspace's list. In a narrow window the list is folded away, so choosing a
// Workspace must also bring it out, even when that Workspace is already the place.
const askListeners = new Set<() => void>()

/** Choose a Workspace and ask for its list to be on screen. */
export function showPlace(next: Place): void {
  setPlace(next)
  askListeners.forEach(listener => listener())
}

/** Hear every time a Workspace's list is asked for. Returns how to stop hearing. */
export function onAskedToShow(listener: () => void): () => void {
  askListeners.add(listener)

  return () => {
    askListeners.delete(listener)
  }
}

// Brief 275, part B, slice 4: "New Session" in a Workspace's Session started in the home folder opens the New Workspace
// dialog (the Owner's ruling of 30 November 2026). The box asks here; the sidebar, which draws that dialog, listens.
const newWorkspaceListeners = new Set<() => void>()

/** Ask for the New Workspace dialog. */
export function askNewWorkspace(): void {
  newWorkspaceListeners.forEach(listener => listener())
}

/** Hear every time the New Workspace dialog is asked for. Returns how to stop hearing. */
export function onAskedNewWorkspace(listener: () => void): () => void {
  newWorkspaceListeners.add(listener)

  return () => {
    newWorkspaceListeners.delete(listener)
  }
}
