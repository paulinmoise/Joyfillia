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

// Text written in lines (a Memory, a line of a note): the signs ordinary writing needs stay where they hide nothing
// and turn nothing around. A port of the add-on's `_in_its_place`, sign for sign (`shown.py`; the cases are
// `unseen.cases.json`, `lines`).
const JOINERS = ['\u200c', '\u200d']
const MARKS = ['\u200e', '\u200f']
const FLAG_START = '\u{1f3f4}'
const FLAG_END = '\u{e007f}'
const FLAG_LENGTH = 7
const asTags = (letters: string) => Array.from(letters, letter => String.fromCodePoint(0xe0000 + letter.charCodeAt(0))).join('')

/** The only flags made of tags (England, Scotland, Wales), whole. Any other run of tags may carry hidden words. */
const FLAGS = new Set(['gbeng', 'gbsct', 'gbwls'].map(region => FLAG_START + asTags(region) + FLAG_END))

/** The letters that read right to left (category L, bidirectional class R or AL), as the add-on's `_right_to_left`
 *  reads them. The language has no bidirectional class, so the ranges are written out; a test holds them to the table. */
export const RIGHT_TO_LEFT: [number, number][] = [
  [0x05d0, 0x05ea], [0x05ef, 0x05f2], [0x0620, 0x064a], [0x066e, 0x066f], [0x0671, 0x06d3],
  [0x06d5, 0x06d5], [0x06e5, 0x06e6], [0x06ee, 0x06ef], [0x06fa, 0x06fc], [0x06ff, 0x06ff],
  [0x0710, 0x0710], [0x0712, 0x072f], [0x074d, 0x07a5], [0x07b1, 0x07b1], [0x07ca, 0x07ea],
  [0x07f4, 0x07f5], [0x07fa, 0x07fa], [0x0800, 0x0815], [0x081a, 0x081a], [0x0824, 0x0824],
  [0x0828, 0x0828], [0x0840, 0x0858], [0x0860, 0x086a], [0x0870, 0x0887], [0x0889, 0x088e],
  [0x08a0, 0x08c9], [0xfb1d, 0xfb1d], [0xfb1f, 0xfb28], [0xfb2a, 0xfb36], [0xfb38, 0xfb3c],
  [0xfb3e, 0xfb3e], [0xfb40, 0xfb41], [0xfb43, 0xfb44], [0xfb46, 0xfbb1], [0xfbd3, 0xfd3d],
  [0xfd50, 0xfd8f], [0xfd92, 0xfdc7], [0xfdf0, 0xfdfb], [0xfe70, 0xfe74], [0xfe76, 0xfefc],
  [0x10800, 0x10805], [0x10808, 0x10808], [0x1080a, 0x10835], [0x10837, 0x10838], [0x1083c, 0x1083c],
  [0x1083f, 0x10855], [0x10860, 0x10876], [0x10880, 0x1089e], [0x108e0, 0x108f2], [0x108f4, 0x108f5],
  [0x10900, 0x10915], [0x10920, 0x10939], [0x10980, 0x109b7], [0x109be, 0x109bf], [0x10a00, 0x10a00],
  [0x10a10, 0x10a13], [0x10a15, 0x10a17], [0x10a19, 0x10a35], [0x10a60, 0x10a7c], [0x10a80, 0x10a9c],
  [0x10ac0, 0x10ac7], [0x10ac9, 0x10ae4], [0x10b00, 0x10b35], [0x10b40, 0x10b55], [0x10b60, 0x10b72],
  [0x10b80, 0x10b91], [0x10c00, 0x10c48], [0x10c80, 0x10cb2], [0x10cc0, 0x10cf2], [0x10d00, 0x10d23],
  [0x10d4a, 0x10d65], [0x10d6f, 0x10d85], [0x10e80, 0x10ea9], [0x10eb0, 0x10eb1], [0x10ec2, 0x10ec4],
  [0x10f00, 0x10f1c], [0x10f27, 0x10f27], [0x10f30, 0x10f45], [0x10f70, 0x10f81], [0x10fb0, 0x10fc4],
  [0x10fe0, 0x10ff6], [0x1e800, 0x1e8c4], [0x1e900, 0x1e943], [0x1e94b, 0x1e94b], [0x1ee00, 0x1ee03],
  [0x1ee05, 0x1ee1f], [0x1ee21, 0x1ee22], [0x1ee24, 0x1ee24], [0x1ee27, 0x1ee27], [0x1ee29, 0x1ee32],
  [0x1ee34, 0x1ee37], [0x1ee39, 0x1ee39], [0x1ee3b, 0x1ee3b], [0x1ee42, 0x1ee42], [0x1ee47, 0x1ee47],
  [0x1ee49, 0x1ee49], [0x1ee4b, 0x1ee4b], [0x1ee4d, 0x1ee4f], [0x1ee51, 0x1ee52], [0x1ee54, 0x1ee54],
  [0x1ee57, 0x1ee57], [0x1ee59, 0x1ee59], [0x1ee5b, 0x1ee5b], [0x1ee5d, 0x1ee5d], [0x1ee5f, 0x1ee5f],
  [0x1ee61, 0x1ee62], [0x1ee64, 0x1ee64], [0x1ee67, 0x1ee6a], [0x1ee6c, 0x1ee72], [0x1ee74, 0x1ee77],
  [0x1ee79, 0x1ee7c], [0x1ee7e, 0x1ee7e], [0x1ee80, 0x1ee89], [0x1ee8b, 0x1ee9b], [0x1eea1, 0x1eea3],
  [0x1eea5, 0x1eea9], [0x1eeab, 0x1eebb]
]

const plain = (character: string, kinds: RegExp) => character !== '' && kinds.test(character) && !unseen(character)
const asciiLetter = (character: string) => /^[A-Za-z]$/.test(character)

const rightToLeft = (character: string) =>
  plain(character, /^\p{L}$/u) && RIGHT_TO_LEFT.some(([low, high]) => code(character) >= low && code(character) <= high)

function inItsPlace(characters: string[], at: number): boolean {
  const character = characters[at]
  const [before, after] = [characters[at - 1] ?? '', characters[at + 1] ?? '']

  if (JOINERS.includes(character)) {
    // Never between two ASCII letters: it hides nothing there, but makes a look-alike an exact match misses.
    return plain(before, /^[\p{L}\p{M}]$/u) && plain(after, /^[\p{L}\p{M}]$/u) && !(asciiLetter(before) && asciiLetter(after))
  }

  if (MARKS.includes(character)) {
    // Only beside a letter that reads right to left: beside any other it can turn numbers around.
    return before !== '' && after !== '' && !unseen(before) && !unseen(after) && (rightToLeft(before) || rightToLeft(after))
  }

  if (code(character) >= 0xe0000 && code(character) < 0xe0080) {
    // One of the three flags, by a fixed compare of its seven characters: at most seven windows, so linear.
    for (let start = Math.max(0, at - FLAG_LENGTH + 1); start < at; start += 1) {
      if (FLAGS.has(characters.slice(start, start + FLAG_LENGTH).join(''))) {
        return true
      }
    }
  }

  return false
}

/** `text` with every character the Owner cannot see written as its code in brackets, [U+202E], and a combining
 *  mark that stands on nothing too, as the add-on writes it (`shown.visible`): what he reads is all there is. A
 *  joiner inside an emoji sequence is part of it. With `lines`, text written in lines (a Memory, a line of a
 *  note): a sign in its place in ordinary writing stays as it is, as `visible(..., lines=True)` keeps it. */
export function visible(text: string, { lines = false }: { lines?: boolean } = {}): string {
  const characters = Array.from(text)
  let base = false

  return characters
    .map((character, at) => {
      const mark = MARK.test(character)

      if ((unseen(character) && !partOfAnEmoji(characters, at) && !(lines && inItsPlace(characters, at))) || (mark && !base)) {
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
  const line = { before: visible(raw.before, { lines: true }), after: visible(raw.after, { lines: true }), note: visible(raw.note, { lines: true }) }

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
