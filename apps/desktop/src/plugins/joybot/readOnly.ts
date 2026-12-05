// A conversation that can only be read (brief 275, part B, slice 3; drawing JF-32, approved 30 November 2026).
// A conversation started in the home folder runs nothing: main refuses what would run there (electron/socket-relay.ts).
// The window draws Joyfillia's box in place of the engine's message box, so the person reads why and how to go on.
// The sidebar, on screen whichever page is open, publishes which conversation that is, by its stored id
// (`setReadOnlyConversation`); the plugin binds the box at `register` (`bindReadOnlyBox`); the engine's composer asks
// `readOnlyBoxFor` with its own conversation's stored id (app/chat/composer/index.tsx). A mistake here draws the wrong
// box, never a wrong pass: main stays the one that refuses. This file imports only the store library and React's types,
// so the engine's files can import it without the plugin's SDK. With nothing bound (the engine's own tests), no box.
import { atom } from 'nanostores'
import type { ComponentType } from 'react'

export interface ReadOnlyBoxProps {
  /** The stored id of the conversation the box stands in. */
  storedId: string
}

let box: ComponentType<ReadOnlyBoxProps> | null = null

/** Called once, from the plugin's `register`. */
export function bindReadOnlyBox(next: ComponentType<ReadOnlyBoxProps> | null): void {
  box = next
}

/** The stored id of the conversation on screen that can only be read, or null. */
export const $readOnlyConversation = atom<null | string>(null)

export function setReadOnlyConversation(storedId: null | string): void {
  if ($readOnlyConversation.get() !== storedId) {
    $readOnlyConversation.set(storedId)
  }
}

/** The box to draw instead of the message box of conversation `storedId`, or null for the message box. */
export function readOnlyBoxFor(
  storedId: null | string | undefined,
  readOnly: null | string
): ComponentType<ReadOnlyBoxProps> | null {
  return box && storedId && storedId === readOnly ? box : null
}
