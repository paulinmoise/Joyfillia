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

/**
 * The whole path of a note: the Workspace's folder, its notes folder, the page's file. Null for a name
 * that is not one plain name (a separator, `..`): nothing outside the notes folder is ever shown.
 */
export function notePath(folder: string, notesFolder: string, file: string): null | string {
  const plain = (name: string) => name.trim() !== '' && !/[\\/]/.test(name) && name !== '.' && name !== '..'

  if (!plain(notesFolder) || !plain(file)) {
    return null
  }

  const separator = folder.includes('\\') ? '\\' : '/'
  const top = folder.replace(/[\\/]+$/, '')

  return [top, notesFolder, file].join(separator)
}

/** One changed line of a note, as the card says it. */
export function changeLine(line: { before: string; after: string; note: string }): string {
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
