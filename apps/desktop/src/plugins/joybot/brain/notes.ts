// The Brain as notes (JF-13): what the screens say about a Workspace's pages, a note's change and the
// night's tidy-up, worked out from the data. Pure functions only. The pages themselves are written
// by the add-on (`joybot-engine/addon/joybot/notes.py`); nothing here writes a note.
import { t } from '../i18n'
import type { Place } from '../shell/place'

import type { Workspace } from './api'

const text = t.brain

/** The page in the middle of the notes and of the map. As `notes.FRONT` names it. */
export const FRONT_PAGE = 'Front page'
/** The six fixed pages, in the order the Front page lists them (`notes.PAGES`). */
export const FIXED_PAGES = [FRONT_PAGE, 'Mission', 'Goals', 'How we work', 'Decisions', 'Notes'] as const

const two = (n: number) => String(n).padStart(2, '0')
const MONTH = new Intl.DateTimeFormat('en-GB', { month: 'short' })
const sameDay = (a: Date, b: Date) => a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate()

/** "12:42" today, "21 Nov" before. Empty for a time that cannot be read. */
export function timeLabel(at: string, now: Date): string {
  const date = new Date(at)

  if (Number.isNaN(date.getTime())) {
    return ''
  }

  return sameDay(date, now) ? `${two(date.getHours())}:${two(date.getMinutes())}` : `${date.getDate()} ${MONTH.format(date)}`
}

/**
 * Whether Notes and Map may be offered, and for which Workspace: the one chosen in the list, when it
 * has a folder. Otherwise the List only, and why: 'home' (no Workspace chosen) or 'noFolder'.
 */
export function notesOffered(
  place: Place,
  workspaces: Workspace[]
): { workspace: null; why: 'home' | 'noFolder' } | { workspace: Workspace; why: null } {
  const workspace = place === 'home' ? undefined : workspaces.find(found => found.id === place)

  if (!workspace) {
    return { workspace: null, why: 'home' }
  }

  return workspace.folder ? { workspace, why: null } : { workspace: null, why: 'noFolder' }
}

/** The six fixed pages, then the topic pages under a line (JF-13). */
export function sections<P extends { name: string }>(pages: P[]): { fixed: P[]; topics: P[] } {
  const fixed = new Set<string>(FIXED_PAGES)

  return { fixed: pages.filter(page => fixed.has(page.name)), topics: pages.filter(page => !fixed.has(page.name)) }
}

const LINK = /\[\[([^\]\n]*)\]\]/g

/**
 * Pairs of pages that link to each other, from `[[Page]]` in their words: each pair once, by name as
 * the pages spell it. The Front page is left out (every page links it), and so is anything that is
 * not one of `known`.
 */
export function linksOf(pages: { name: string; text: string }[], known: string[]): [string, string][] {
  const byFolded = new Map(known.filter(name => name !== FRONT_PAGE).map(name => [name.trim().toLowerCase(), name]))
  const pairs = new Map<string, [string, string]>()

  for (const page of pages) {
    if (!byFolded.has(page.name.trim().toLowerCase())) {
      continue
    }

    for (const found of page.text.matchAll(LINK)) {
      const target = byFolded.get(found[1].split(/[|#]/)[0].trim().toLowerCase())

      if (target && target !== page.name) {
        const pair = [page.name, target].sort() as [string, string]

        pairs.set(pair.join('\n'), pair)
      }
    }
  }

  return [...pairs.values()]
}

const tookWords = (memory: { recordedAt: string; editedAt: null | string }) => memory.editedAt ?? memory.recordedAt

/** The Memory that last took its words, or null. */
export function newest<M extends { id: number; recordedAt: string; editedAt: null | string }>(memories: M[]): M | null {
  return memories.reduce<M | null>((best, memory) => {
    if (!best) {
      return memory
    }

    const [a, b] = [Date.parse(tookWords(memory)), Date.parse(tookWords(best))]

    return a > b || (a === b && memory.id > best.id) ? memory : best
  }, null)
}

/** "updated 12:42": when the newest Memory on the page took its words. Empty with none. */
export function updatedLabel(memories: { recordedAt: string; editedAt: null | string }[], now: Date): string {
  const last = newest(memories.map((memory, id) => ({ ...memory, id })))

  return last ? timeLabel(tookWords(last), now) : ''
}

const plainName = (name: string) => name.trim() !== '' && !/[\\/]/.test(name) && name !== '.' && name !== '..'

/**
 * The whole path of a note: the Workspace's folder, its notes folder, the page's file. Null for a name
 * that is not one plain name (a separator, `..`): nothing outside the notes folder is ever shown.
 */
export function notePath(folder: string, notesFolder: string, file: string): null | string {
  if (!plainName(notesFolder) || !plainName(file)) {
    return null
  }

  const separator = folder.includes('\\') ? '\\' : '/'
  const top = folder.replace(/[\\/]+$/, '')

  return [top, notesFolder, file].join(separator)
}

/** The same note as the Files tool names it: from the Workspace's folder, with `/`. Null as `notePath` is. */
export function noteFile(notesFolder: string, file: string): null | string {
  return plainName(notesFolder) && plainName(file) ? `${notesFolder}/${file}` : null
}

// What the eye cannot see or trust on a card, by the add-on's rule (`shown.py`; one table of cases for both,
// `unseen.cases.json`): Unicode's own classes (control, format, surrogate, private use, unassigned, line and
// paragraph separators), its default-ignorable characters, and the fillers no class names (`FILLERS`).
const UNSEEN = /^[\p{Cc}\p{Cf}\p{Cs}\p{Co}\p{Cn}\p{Zl}\p{Zp}\p{Default_Ignorable_Code_Point}]$/u

// The add-on's `DEFAULT_IGNORABLE`, written out there for want of the property; asked here too, so neither is wider.
const DEFAULT_IGNORABLE: [number, number][] = [
  [0x034f, 0x034f], [0x115f, 0x1160], [0x17b4, 0x17b5], [0x180b, 0x180d], [0x180f, 0x180f], [0x2065, 0x2065],
  [0x3164, 0x3164], [0xfe00, 0xfe0f], [0xffa0, 0xffa0], [0xfff0, 0xfff8], [0xe0000, 0xe0fff]
]

const FILLERS = new Set([0x2800, 0x2d7f, 0x1107f, 0x113d0, 0x11a47, 0x11a99, 0x11f42, 0x13441, 0x13442, 0x16fe4, 0x1d159])
const MARK = /^\p{M}$/u
const SPACE = /^\s$/u
const SYMBOL = /^\p{So}$/u
const JOINER = '\u200d'
const PRESENTATION = ['\ufe0e', '\ufe0f']
const KEYCAP = '\u20e3'

const code = (character: string) => character.codePointAt(0) ?? 0

const unseen = (character: string) =>
  UNSEEN.test(character) || FILLERS.has(code(character)) || DEFAULT_IGNORABLE.some(([low, high]) => code(character) >= low && code(character) <= high)

const pictograph = (character: string) => SYMBOL.test(character) && !FILLERS.has(code(character))

/** A joiner or a presentation selector that belongs to an emoji sequence, as the add-on reads it. */
function partOfAnEmoji(characters: string[], at: number): boolean {
  const character = characters[at]
  const after = characters[at + 1] ?? ''

  if (PRESENTATION.includes(character)) {
    const before = characters[at - 1] ?? ''

    return before !== '' && (pictograph(before) || ('0123456789#*'.includes(before) && after === KEYCAP))
  }

  if (character === JOINER) {
    let back = at - 1

    while (back >= 0 && (PRESENTATION.includes(characters[back]) || (code(characters[back]) >= 0x1f3fb && code(characters[back]) <= 0x1f3ff))) {
      back -= 1
    }

    return back >= 0 && pictograph(characters[back]) && after !== '' && pictograph(after)
  }

  return false
}

/** `text` with every character the Owner cannot see written as its code in brackets, [U+202E], and a combining
 *  mark that stands on nothing too, as the add-on writes it (`shown.visible`): what he reads is all there is. A
 *  joiner inside an emoji sequence is part of it. */
export function visible(text: string): string {
  const characters = Array.from(text)
  let base = false

  return characters
    .map((character, at) => {
      const mark = MARK.test(character)

      if ((unseen(character) && !partOfAnEmoji(characters, at)) || (mark && !base)) {
        base = false

        return `[U+${code(character).toString(16).toUpperCase().padStart(4, '0')}]`
      }

      base = mark ? base : !(SPACE.test(character) || character === '"')

      return character
    })
    .join('')
}

/** One changed line of a note, as the card says it, nothing hidden in its words. */
export function changeLine(raw: { before: string; after: string; note: string }): string {
  const line = { before: visible(raw.before), after: visible(raw.after), note: visible(raw.note) }

  const said = line.before && line.after
    ? text.cards.change.became(line.before, line.after)
    : line.after
      ? text.cards.change.added(line.after)
      : text.cards.change.removed(line.before)

  return line.note ? `${said} (${line.note})` : said
}

/** "Merged 3 copies · 2 things to look at". */
export function tidyLine(night: null | { merged: number }, waiting: number): string {
  return [
    ...(night && night.merged > 0 ? [text.cards.tidy.merged(night.merged)] : []),
    ...(waiting > 0 ? [text.cards.tidy.waiting(waiting)] : [])
  ].join(' · ')
}

/** How many Workspaces the Memories of a proposal were found in. */
export function seenIn(memories: { workspaceId: null | number }[]): number {
  return new Set(memories.map(memory => memory.workspaceId)).size
}
