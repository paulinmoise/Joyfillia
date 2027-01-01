// One "Merge what is done" of a team (brief 330): how the team's state says it goes on or what it gave, read as
// unknown, and what the team's foot (`shell/TeamPanes.tsx`) shows of it from one ask of the list to the next.
// The merge is started at once and goes on in the add-on (`long_acts.py`); the call never waits for its end.
// "Save, merge and close all" (brief 364) goes the same way; its end is the keeper's to show (`CloseAllKeeper.tsx`).
import { t } from '../i18n'

import type { ClashFile, ClashVersion, Merged, TeamClash } from './api'
import { setClash } from './clash'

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

export const isClashFile = (value: unknown): value is ClashFile =>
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
    ...(typeof raw.refused === 'string' ? { refused: raw.refused } : {}),
    ...(typeof raw.ready === 'boolean'
      ? { saved: raw.saved === true, ready: raw.ready, stopped: typeof raw.stopped === 'string' ? raw.stopped : null }
      : {})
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

/** The runs whose end was shown on this screen while the app runs, so an end is shown once (review 331). */
const shownRuns = new Set<string>()

/** Its end was shown: no answer of the list shows it again. */
export function markMergeShown(run: string): void {
  shownRuns.add(run)
}

/** For tests: no end was shown. */
export function forgetShownMerges(): void {
  shownRuns.clear()
}

/** The runs of "Save, merge and close all" pressed in this window, and those whose end the keeper took. */
const closePressed = new Set<string>()
const closeTaken = new Set<string>()

/** "Save, merge and close all" was pressed here: only for such a run is a Session closed with no other press. */
export function noteClosePressed(run: string): void {
  closePressed.add(run)
}

/** For tests: none was pressed, and no end was taken. */
export function forgetCloses(): void {
  closePressed.clear()
  closeTaken.clear()
}

/** Whether that act is a "Save, merge and close all": it says so by itself, or it was pressed here. */
const isClose = (act: MergeAct): boolean => act.result?.ready !== undefined || closePressed.has(act.run)

/** The end of a "Save, merge and close all", handed out once: whether it was pressed in this window. Null for
 *  anything else, or an end already handed out. */
export function takeCloseEnd(act: MergeAct | null | undefined): { act: MergeAct; pressed: boolean } | null {
  if (!act || act.going || !isClose(act) || closeTaken.has(act.run)) {
    return null
  }

  closeTaken.add(act.run)

  return { act, pressed: closePressed.has(act.run) }
}

/** An end the Owner must hear of even if nobody watched it: a clash, a refusal or a failure. A plain success is
 *  not: each worker's state says it. */
function needsSaying(act: MergeAct): boolean {
  return act.failed || act.refused !== null || act.result?.clash != null || act.result?.refused !== undefined
}

/**
 * One new answer of the list, seen by the foot that may be following a merge. A merge seen going is followed,
 * whoever started it; the followed run, once seen not going, has ended, and its end is handed back to be shown.
 * An end nobody followed (the window was closed, another Session was shown) is handed back too when it needs
 * saying and was not shown before (`shown`); a plain success that nobody followed is never news. The end of a "Save,
 * merge and close all" is followed but never handed back: the keeper shows it, wherever the Owner is.
 */
export function watchMerge(
  watch: MergeWatch | null,
  act: MergeAct | null | undefined,
  shown: ReadonlySet<string> = shownRuns
): { watch: MergeWatch | null; ended: MergeAct | null } {
  if (act?.going) {
    return { watch: { run: act.run, asks: 0 }, ended: null }
  }

  if (watch !== null && act?.run === watch.run) {
    return { watch: null, ended: shown.has(act.run) || isClose(act) ? null : act }
  }

  const asks = watch === null ? 0 : watch.asks + 1
  const next = watch === null || asks >= ASKS_BEFORE_GONE ? null : { run: watch.run, asks }

  return { watch: next, ended: act && !shown.has(act.run) && !isClose(act) && needsSaying(act) ? act : null }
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

/**
 * Once a merge's end is shown: it is marked shown, and its clash, if any, set for the panes and the card. The list
 * carries a clash without its files (review 331), so the page is read once (`readMerge`) for them; if it cannot be
 * read, the card names the worker without the two versions. Answers how to stop waiting for that read.
 */
export function showMergeEnd(missionId: number, ended: MergeAct, readMerge: (missionId: number) => Promise<MergeAct | null | undefined>): () => void {
  markMergeShown(ended.run)

  const clash = ended.result?.clash ?? null
  let current = true

  if (ended.result) {
    setClash(missionId, clash)
  }

  if (clash) {
    readMerge(missionId)
      .then(full => {
        if (current && full?.run === ended.run && full.result?.clash) {
          setClash(missionId, full.result.clash)
        }
      })
      .catch(() => {
        // Not read now: the card names the worker, without the two versions of its files.
      })
  }

  return () => {
    current = false
  }
}
