// One "Merge what is done" of a team (brief 330): how the team's state says it goes on or what it gave, read as
// unknown, and what the team's foot (`shell/TeamPanes.tsx`) shows of it from one ask of the list to the next.
// The merge is started at once and goes on in the add-on (`long_acts.py`); the call never waits for its end.
import { t } from '../i18n'

import type { ClashFile, ClashVersion, Merged, TeamClash } from './api'

const text = t.team.panes

/** One "Merge what is done" (brief 330): it is started at once and goes on in the add-on, so the call never waits for
 *  it. Going, or what it gave: what was merged, the words of a refusal, or that it failed. `run` names that one. */
export interface MergeAct {
  run: string
  going: boolean
  result: Merged | null
  refused: null | string
  failed: boolean
}

export const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null && !Array.isArray(value)

const isVersion = (value: unknown): value is ClashVersion =>
  isRecord(value) && typeof value.is === 'string' && (value.text === null || typeof value.text === 'string')

const isClashFile = (value: unknown): value is ClashFile =>
  isRecord(value) && typeof value.path === 'string' && isVersion(value.folder) && isVersion(value.copy)

/** The worker a merge stopped at, read as unknown; null when it is not that shape. */
function toClash(raw: unknown): TeamClash | null {
  if (!isRecord(raw) || !Number.isInteger(raw.position) || typeof raw.agent !== 'string' || typeof raw.title !== 'string') {
    return null
  }

  return {
    position: raw.position as number,
    agent: raw.agent,
    title: raw.title,
    files: Array.isArray(raw.files) ? raw.files.filter(isClashFile) : []
  }
}

/** What one merge gave, read as unknown; null when it is not that shape. */
function toMerged(raw: unknown): Merged | null {
  if (!isRecord(raw) || !Array.isArray(raw.merged) || !raw.merged.every(Number.isInteger)) {
    return null
  }

  const notes = Array.isArray(raw.notes) ? raw.notes.filter((note): note is string => typeof note === 'string') : []

  return {
    merged: raw.merged as number[],
    clash: toClash(raw.clash),
    notes,
    ...(typeof raw.refused === 'string' ? { refused: raw.refused } : {})
  }
}

/** The team's last merge, read as unknown (rule 13): null when it cannot be read, so nothing false is shown. */
export function toMergeAct(raw: unknown): MergeAct | null {
  if (!isRecord(raw) || typeof raw.run !== 'string' || typeof raw.going !== 'boolean') {
    return null
  }

  return {
    run: raw.run,
    going: raw.going,
    result: toMerged(raw.result),
    refused: typeof raw.refused === 'string' ? raw.refused : null,
    failed: raw.failed === true
  }
}


/** The merge the foot follows: its run, and how many asks of the list came since without it (`watchMerge`). */
export interface MergeWatch {
  run: string
  asks: number
}

/** Asks of the list without the followed run before the foot stops following it: one answer may have left before
 *  the start, so it is two. Then the engine no longer knows that run (it was closed or restarted): what each worker
 *  shows is still true, and nothing is said of a merge whose end nobody can read. */
export const ASKS_BEFORE_GONE = 2

/**
 * One new answer of the list, seen by the foot that may be following a merge. A merge seen going is followed,
 * whoever started it; the followed run, once seen not going, has ended, and its end is handed back to be shown
 * once. A merge that ended before the foot followed it is never news.
 */
export function watchMerge(watch: MergeWatch | null, act: MergeAct | null | undefined): { watch: MergeWatch | null; ended: MergeAct | null } {
  if (act?.going) {
    return { watch: { run: act.run, asks: 0 }, ended: null }
  }

  if (watch === null) {
    return { watch: null, ended: null }
  }

  if (act?.run === watch.run) {
    return { watch: null, ended: act }
  }

  const asks = watch.asks + 1

  return { watch: asks >= ASKS_BEFORE_GONE ? null : { run: watch.run, asks }, ended: null }
}

/** What the foot says of a merge that ended: how many were merged, or why it stopped. Null after a clash: the
 *  clash card says it. */
export function saidOfMerge(ended: MergeAct): null | { words: string; failed?: boolean } {
  const done = ended.result

  if (!done) {
    return { words: ended.refused ?? text.mergeFailed, failed: true }
  }

  return done.refused
    ? { words: done.refused, failed: true }
    : done.merged.length > 0
      ? { words: [text.mergedSome(done.merged.length), ...done.notes].join(' ') }
      : done.clash
        ? null
        : { words: text.nothingDone }
}
