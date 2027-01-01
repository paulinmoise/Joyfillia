// Calls for a Session on its own copy of the Workspace's folder (brief 040): the `/sessions/copies` doors in
// joybot-engine/addon/joybot/dashboard/plugin_api.py. The copy, its merge and its clash are a team worker's
// (`history_copies.py`); only a copy the add-on made for a Session is reached here. A merge may take longer than one
// call is waited for, so it is started and its end asked for here (`long_acts.py`): the strip waits for one answer.
import { call, LONG_WAIT_MS } from '../brain/api'
import { t } from '../i18n'
import type { ClashFile } from '../team/api'
import { isClashFile, isRecord } from '../team/merging'

export interface SessionCopy {
  name: string
  path: string
  /** True when the folder had no history and was given one first: said once. */
  historyStarted: boolean
}

/** The copy a Session is held to, with its Workspace. */
export interface BoundCopy {
  name: string
  path: string
  workspaceId: number
}

/** What "Merge into the folder" did. A clash changed nothing in the folder. */
export interface CopyMerged {
  merged: boolean
  removed: boolean
  clash: ClashFile[]
  /** Why a merged copy was kept, in the add-on's own sentence. */
  note?: string
}

const post = <T>(door: string, body: Record<string, unknown>, timeoutMs?: number) =>
  call<T>(`/sessions/copies/${door}`, { method: 'POST', body, ...(timeoutMs ? { timeoutMs } : {}) })

// ── a merge, from its start to its end ──

const ASK_EVERY_MS = 1_000
/** So many asks lost in a row, and how the merge went is not known. */
const MOST_LOST = 5

/** The ids each copy's Session was asked for by: the add-on tells how a merge goes only to the copy's own Session. */
const sessionOf = new Map<string, string[]>()
/** The merges this window waits for, so two strips of one Session wait for the same end. */
const waitedFor = new Map<string, Promise<CopyMerged>>()
const keyOf = (workspaceId: number, name: string) => `${workspaceId}:${name}`

/** A refusal that came at the end of a merge, in the form a door that refuses at once gives it (`saidWhy` reads both). */
const refused = (words: string) => new Error(`422: ${JSON.stringify({ detail: words })}`)

function toMerged(raw: unknown): CopyMerged | null {
  if (!isRecord(raw) || typeof raw.merged !== 'boolean' || typeof raw.removed !== 'boolean') {
    return null
  }

  return {
    merged: raw.merged,
    removed: raw.removed,
    clash: Array.isArray(raw.clash) ? raw.clash.filter(isClashFile) : [],
    ...(typeof raw.note === 'string' ? { note: raw.note } : {})
  }
}

/** The copy's last merge, as the add-on tells it. Null when its program knows of none: the engine was closed since. */
async function lastMerge(workspaceId: number, name: string): Promise<null | Record<string, unknown>> {
  const answer = await post<unknown>('merge/state', { workspace_id: workspaceId, name, session_ids: sessionOf.get(keyOf(workspaceId, name)) ?? [] })

  return isRecord(answer) && isRecord(answer.merge) ? answer.merge : null
}

/** The end of that run, or of the one that goes on now. Rejects with the words of its refusal, or that nobody can tell. */
async function endOf(workspaceId: number, name: string, asked?: unknown): Promise<CopyMerged> {
  const cannotTell = () => refused(t.shell.onACopy.cannotTell)
  let run = asked

  for (let lost = 0; lost < MOST_LOST; ) {
    await new Promise(resolve => setTimeout(resolve, ASK_EVERY_MS))

    const act = await lastMerge(workspaceId, name).catch(() => undefined)

    if (act === undefined) {
      lost += 1

      continue
    }

    lost = 0
    run ??= act?.run

    if (!act || act.run !== run) {
      throw cannotTell()
    }

    if (act.going === true) {
      continue
    }

    if (typeof act.refused === 'string') {
      throw refused(act.refused)
    }

    if (act.failed === true) {
      throw new Error('the merge broke off')
    }

    const merged = toMerged(act.result)

    if (!merged) {
      throw cannotTell()
    }

    return merged
  }

  throw cannotTell()
}

/** Waits for one end, once for the whole window. */
function wait(workspaceId: number, name: string, run?: unknown): Promise<CopyMerged> {
  const key = keyOf(workspaceId, name)
  const waiting = waitedFor.get(key) ?? endOf(workspaceId, name, run).finally(() => waitedFor.delete(key))

  waitedFor.set(key, waiting)

  return waiting
}

export const copiesApi = {
  /** A copy of the Workspace's folder for a new Session, made for the folder the Session was started in. */
  async make(folder: string): Promise<SessionCopy> {
    const { copy } = await post<{ copy: { name: string; path: string; history_started?: boolean } }>('make', { folder }, LONG_WAIT_MS)

    return { name: copy.name, path: copy.path, historyStarted: copy.history_started === true }
  },

  /**
   * The copy one of these Sessions (its stored id, its key) is held to, as the add-on binds it, or null. The
   * strip follows this and not the Session's folder, which moves with the Agent's `cd` (review 077, finding 4).
   */
  async bound(sessionIds: string[]): Promise<BoundCopy | null> {
    const { copy } = await post<{ copy: null | { name: string; path: string; workspace_id: number } }>('bound', {
      session_ids: sessionIds
    })

    if (!copy) {
      return null
    }

    sessionOf.set(keyOf(copy.workspace_id, copy.name), sessionIds)

    return { name: copy.name, path: copy.path, workspaceId: copy.workspace_id }
  },

  /** Back to "In the folder" before the first message: the copy goes only when nothing in it can be lost. */
  dropUnused(copyPath: string): Promise<{ dropped: boolean }> {
    return post<{ dropped: boolean }>('drop-unused', { copy: copyPath })
  },

  /** "Merge into the folder", however long it takes. A refusal rejects in the add-on's words, at once or at its end. */
  async merge(workspaceId: number, name: string, line: string): Promise<CopyMerged> {
    const begun = await post<unknown>('merge', { workspace_id: workspaceId, name, line })

    if (!isRecord(begun) || typeof begun.run !== 'string') {
      throw new Error('the merge was not started')
    }

    return wait(workspaceId, name, begun.run)
  },

  /** The end of a merge that goes on already (`state` says so): the strip was closed since, or the window. */
  follow(workspaceId: number, name: string): Promise<CopyMerged> {
    return wait(workspaceId, name)
  },

  keepFolders(workspaceId: number, name: string, paths: string[]): Promise<{ kept: string[] }> {
    return post<{ kept: string[] }>('keep-folders', { workspace_id: workspaceId, name, paths })
  },

  /** Only after the Owner's own "Yes, throw it away". */
  throwAway(workspaceId: number, name: string): Promise<{ thrown_away: string }> {
    return post<{ thrown_away: string }>('throw-away', { workspace_id: workspaceId, name, yes: true })
  },

  /** What the copy holds: saves not yet merged, whether it has unsaved changes, and `more` when it has anything its saves
   *  leave out (files the history leaves out, a folder with a history of its own); and whether it is being merged now.
   *  Null when it is not listed and no merge of it goes on. */
  async state(workspaceId: number, name: string): Promise<null | { more?: true; unmerged: number; unsaved: boolean | null; merging?: true }> {
    const [{ copies }, merge] = await Promise.all([
      call<{
        copies: { left_out?: boolean | null; name: string; own_history?: null | string[]; unmerged: number; unsaved: boolean | null }[]
      }>('/folders/history/copies/list', {
        method: 'POST',
        body: { workspace_id: workspaceId }
      }),
      // Not known: the strip is as it is with no merge, and a second press is refused in words.
      lastMerge(workspaceId, name).catch(() => null)
    ])

    const found = copies.find(one => one.name === name)
    const merging = merge?.going === true

    const more = found?.left_out === true || Boolean(found?.own_history?.length)

    return found || merging
      ? { ...(more ? { more } : {}), unmerged: found?.unmerged ?? 0, unsaved: found?.unsaved ?? null, ...(merging ? { merging } : {}) }
      : null
  }
}
