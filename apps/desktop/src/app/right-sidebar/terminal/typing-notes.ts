import type { Terminal } from '@xterm/xterm'

// JOYBOT: brief 308, slice 3. What the person reads in the Owner's terminal when main does not take what the page
// would have typed (the terminal takes typing only from a person: the Owner's yes of 7 December 2026, ledger item 5).
// AWAITING THE OWNER'S YES: these words are the brief's proposal of 6 December 2026, not approved words. Change them
// here only, once he has answered.
export const TYPING_NOTES = {
  firstLineOnly: 'Only the first line was pasted. Paste one line at a time.',
  pasteWithKeys: 'To paste here, press Ctrl+V.',
  dropOff: 'Dropping files here is off. Type or paste the path.'
} as const

export type TypingNote = keyof typeof TYPING_NOTES

/** How long the same note waits before it is shown again in the same terminal. */
const NOTE_MS = 10_000

const shown = new WeakMap<Terminal, Map<TypingNote, number>>()

/** Shows a note dimmed on its own line of the terminal's screen. It is drawn only: nothing reaches the shell. */
export function showTypingNote(term: Terminal, note: TypingNote): void {
  const notes = shown.get(term) ?? new Map<TypingNote, number>()
  const now = Date.now()
  const last = notes.get(note)

  if (last !== undefined && now - last < NOTE_MS) {
    return
  }

  notes.set(note, now)
  shown.set(term, notes)
  term.write(`\r\n\x1b[2m${TYPING_NOTES[note]}\x1b[22m\r\n`)
}
