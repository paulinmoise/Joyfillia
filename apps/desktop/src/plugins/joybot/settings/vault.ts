// The Vault's doors (joybot-engine/addon/joybot/dashboard/vault_api.py), and the one place in the
// plugin that calls them. The rules are the add-on's (`vault.py`); this module only carries a typed
// value to the add or change door, turns the answers into the shapes the screens use, and refuses
// an answer it cannot read. A value goes in a request's body and nowhere else: it is not kept, not
// logged, not put in an error. A failure carries the door's own refusal (which never holds a value)
// or a fixed sentence, never the bridge's message.
import { call } from '../brain/api'

export const VAULT_KINDS = ['key', 'password', 'login'] as const
export type VaultKind = (typeof VAULT_KINDS)[number]

/** What may be shown of an entry: never its value. */
export interface VaultEntry {
  name: string
  kind: VaultKind
  /** A key's one host, a saved login's site; null for a password and a key for any host. */
  host: null | string
  /** How an Agent names it in a command: `VAULT_…`. */
  commandName: string
  /** The Workspaces whose Agents may use it. */
  workspaceIds: number[]
  /** The Agents that use this saved login without asking (a first-use yes). */
  yesAgents: string[]
  addedAt: string
  changedAt: string
}

/** What the Owner typed. `host` is a key's host or a login's site; `username` a login's only. */
export interface Typed {
  value: string
  host?: string
  username?: string
}

/** The older file of keys (phase 7): how many are still there, all moved, or it cannot tell. */
export type KeysFromBefore = { state: 'left'; count: number } | { state: 'moved' } | { state: 'unknown' }

/** A refused or failed call. `refusal` is the add-on's own sentence, or null when it gave none. */
export class VaultError extends Error {
  readonly refusal: null | string

  constructor(refusal: null | string, fallback = 'the Vault did not answer') {
    super(refusal ?? fallback)
    this.name = 'VaultError'
    this.refusal = refusal
  }
}

const isText = (value: unknown): value is string => typeof value === 'string'
const isKind = (value: unknown): value is VaultKind => VAULT_KINDS.includes(value as VaultKind)

/** One entry of an answer, field by field: anything else on it, a value above all, is dropped. */
function toEntry(wire: unknown): VaultEntry {
  const one = (wire ?? {}) as Record<string, unknown>
  const ids = one.workspace_ids
  const yeses = one.yes_agents

  if (
    !isText(one.name) ||
    !one.name.trim() ||
    !isKind(one.kind) ||
    !(one.host === null || isText(one.host)) ||
    !isText(one.command_name) ||
    !Array.isArray(ids) ||
    !ids.every(id => Number.isInteger(id)) ||
    !Array.isArray(yeses) ||
    !yeses.every(isText)
  ) {
    throw new VaultError(null, "the Vault's answer could not be read")
  }

  return {
    name: one.name,
    kind: one.kind,
    host: one.host,
    commandName: one.command_name,
    workspaceIds: [...(ids as number[])],
    yesAgents: [...yeses],
    addedAt: isText(one.added_at) ? one.added_at : '',
    changedAt: isText(one.changed_at) ? one.changed_at : ''
  }
}

/** The add-on's sentence from a failed call, if it is one the screen may show. The desktop bridge
 *  reports a refusal as an Error whose message ends `<status>: {"detail":"…"}`. */
function refusalOf(error: unknown, sent: null | string): null | string {
  const message = error instanceof Error ? error.message : ''
  const body = /(?:^|\s)(?:404|409|413|415|422): (\{.*\})\s*$/s.exec(message)?.[1]

  if (!body) {
    return null
  }

  try {
    const detail: unknown = (JSON.parse(body) as { detail?: unknown }).detail

    // `vault.py` never writes a value into a refusal; the screen still does not repeat one that would hold it.
    return isText(detail) && detail && !(sent && detail.includes(sent)) ? detail : null
  } catch {
    return null
  }
}

/** One call to a door. A failure is thrown again as a `VaultError` holding nothing of the call. */
async function door<T>(path: string, body?: Record<string, unknown>, sent: null | string = null): Promise<T> {
  try {
    return body === undefined ? await call<T>(path) : await call<T>(path, { method: 'POST', body })
  } catch (error) {
    throw new VaultError(refusalOf(error, sent))
  }
}

async function done(path: string, body: Record<string, unknown>): Promise<void> {
  const answer = await door<{ ok?: unknown }>(path, body)

  if (answer?.ok !== true) {
    throw new VaultError(null)
  }
}

/** The body for the add and change doors: a host only for a key or a login, a username only for a login. */
function details(kind: VaultKind, typed: Typed): Record<string, string> {
  if (!typed.value) {
    throw new VaultError(null, 'nothing was typed')
  }

  const host = typed.host?.trim()
  const shown: Record<string, string> = { value: typed.value }

  if (kind !== 'password' && host) {
    shown.host = host
  }

  if (kind === 'login') {
    shown.username = typed.username?.trim() ?? ''
  }

  return shown
}

export const vaultApi = {
  /** Every entry by name, kind and host, with its Workspaces and first-use yeses. */
  async list(): Promise<VaultEntry[]> {
    const answer = await door<{ entries?: unknown }>('/vault')

    if (!Array.isArray(answer?.entries)) {
      throw new VaultError(null, "the Vault's answer could not be read")
    }

    return answer.entries.map(toEntry)
  },

  /** Keeps a new value under a name. The value is in this call's body and nowhere else. */
  async add(entry: Typed & { name: string; kind: VaultKind }): Promise<VaultEntry> {
    const body = { name: entry.name.trim(), kind: entry.kind, ...details(entry.kind, entry) }
    const answer = await door<{ entry?: unknown }>('/vault/add', body, entry.value)

    return toEntry(answer?.entry)
  },

  /** Replaces the value kept under a name: a value is never read back, only typed again. */
  async change(name: string, kind: VaultKind, typed: Typed): Promise<VaultEntry> {
    const answer = await door<{ entry?: unknown }>('/vault/change', { name, ...details(kind, typed) }, typed.value)

    return toEntry(answer?.entry)
  },

  async remove(name: string): Promise<void> {
    await done('/vault/remove', { name })
  },

  /** The names an Agent working in the Workspace may use, all at once. Returns the names chosen. */
  async choose(workspaceId: number, names: string[]): Promise<string[]> {
    const answer = await door<{ chosen?: unknown }>('/vault/choose', { workspace_id: workspaceId, names })

    if (!Array.isArray(answer?.chosen) || !answer.chosen.every(isText)) {
      throw new VaultError(null, "the Vault's answer could not be read")
    }

    return answer.chosen
  },

  /** The Agent's next use of this saved login asks the Owner again. */
  async takeBack(name: string, agentId: string): Promise<void> {
    await done('/vault/take-back', { name, agent_id: agentId })
  },

  /** Phase 7's older file of keys. Anything it cannot read is "cannot tell", never "all moved". */
  async keysFromBefore(): Promise<KeysFromBefore> {
    try {
      const left = (await call<null | { left?: unknown }>('/vault/keys-from-before'))?.left

      if (!Number.isInteger(left) || (left as number) < 0) {
        return { state: 'unknown' }
      }

      return left === 0 ? { state: 'moved' } : { state: 'left', count: left as number }
    } catch {
      return { state: 'unknown' }
    }
  },

  async moveKeys(): Promise<void> {
    await done('/vault/move', {})
  },

  async putKeysBack(): Promise<void> {
    await done('/vault/put-back', {})
  }
}
