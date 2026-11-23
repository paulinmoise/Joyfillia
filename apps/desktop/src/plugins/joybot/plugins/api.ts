// The shelf of plugins, as the screens call it: the add-on's doors under `/plugins`
// (joybot-engine/addon/joybot/dashboard/plugin_api.py, owned by plugin_shelf.py), one function per door,
// and the one place their snake_case shapes become the shapes the screens use.
//
// A plugin's name, its maker, its description and what its actions say come from someone else's
// manifest. Here they are cut to a length and cleaned of characters that hide or reorder text; the
// screens draw them as text and never as markup. A row that cannot be read whole is refused, not shown
// half read (`toPlugin` throws; `list` counts what it left out).
import { call } from '../brain/api'

export const CHOICES = ['allowed', 'asks_first', 'not_allowed'] as const
export type Choice = (typeof CHOICES)[number]

/** The most characters of each kind of someone else's words that is shown. */
export const MAX = { name: 60, maker: 80, description: 240, says: 160, host: 100, id: 40, version: 20 } as const

// Control characters, and every character that reverses, isolates or hides text (Unicode's controls, formats and line and paragraph separators).
const HIDDEN = /[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]/gu

/** Someone else's words as text for the screen: one line, nothing that hides or reorders, at most `max` characters. */
export function cut(words: string, max: number): string {
  const clean = words.replace(/[\n\r\t]+/g, ' ').replace(HIDDEN, '').trim()
  const characters = Array.from(clean)

  return characters.length <= max ? clean : `${characters.slice(0, Math.max(0, max - 1)).join('').trimEnd()}…`
}

export interface Reach {
  /** Hosts it may talk to. */
  network: string[]
  /** The one host and the Vault's name of the key it uses; the key itself is never here. */
  account: { host: string; key: string } | null
  /** Why it may touch files: each is the Owner's own press. */
  files: string[]
  /** The host of its checkout. */
  checkout: null | string
}

/** One action of a manifest. */
export interface ManifestAction {
  name: string
  /** What it does, in a plain sentence of the maker's. */
  says: string
  /** True when it changes something. */
  changes: boolean
}

export interface PluginAction extends ManifestAction {
  /** What the Owner chose for all Agents. */
  choice: Choice
}

/** What a plugin's manifest says, read: nothing of the Owner's or the shelf's yet. */
export interface Manifest {
  id: string
  name: string
  description: string
  version: string
  kind: string
  reach: Reach
  actions: ManifestAction[]
}

/** An installed plugin, as the page shows it. */
export interface Plugin extends Manifest {
  actions: PluginAction[]
  /** "Joyfillia", "Made in <Workspace>", or the host and owner of its link: kept by the shelf, never the plugin's claim. */
  maker: string
  cameFrom: 'first_set' | 'link' | 'workspace'
  /** The https address it came from; empty unless it came from a link. */
  link: string
  commit: string
  installedAt: string
  updatedAt: string
}

const fail = (what: string): never => {
  throw new Error(`the shelf answered with a plugin that cannot be read (${what})`)
}

const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null && !Array.isArray(value)

const text = (value: unknown, what: string, max: number): string => (typeof value === 'string' ? cut(value, max) : fail(what))

function textList(value: unknown, what: string): string[] {
  return Array.isArray(value) ? value.map(item => text(item, what, MAX.host)) : fail(what)
}

/** A choice the add-on gives that is not one of the three is read as the careful one. */
export const toChoice = (value: unknown): Choice => (CHOICES as readonly unknown[]).includes(value) ? (value as Choice) : 'not_allowed'

function toReach(wire: unknown): Reach {
  if (!isRecord(wire)) {
    return fail('reach')
  }

  const account = wire.account

  if (account !== null && account !== undefined && !(isRecord(account) && typeof account.host === 'string' && typeof account.key === 'string')) {
    return fail('reach.account')
  }

  const checkout = wire.checkout

  if (checkout !== null && checkout !== undefined && typeof checkout !== 'string') {
    return fail('reach.checkout')
  }

  return {
    network: textList(wire.network, 'reach.network'),
    account: isRecord(account) ? { host: cut(String(account.host), MAX.host), key: cut(String(account.key), MAX.host) } : null,
    files: textList(wire.files, 'reach.files'),
    checkout: typeof checkout === 'string' ? cut(checkout, MAX.host) : null
  }
}

function toAction(wire: unknown): ManifestAction {
  if (!isRecord(wire) || typeof wire.changes !== 'boolean') {
    return fail('action')
  }

  return { name: text(wire.name, 'action name', MAX.id), says: text(wire.says, 'action says', MAX.says), changes: wire.changes }
}

/** Reads a manifest as the add-on gives it. Throws for anything that is not of its shape. */
export function toManifest(wire: unknown): Manifest {
  if (!isRecord(wire)) {
    return fail('not an object')
  }

  return {
    // The id is not shown as words: it is the shelf's own, and is kept whole so that a path made of it is the shelf's.
    id: typeof wire.id === 'string' && wire.id.length > 0 && wire.id.length <= MAX.id ? wire.id : fail('id'),
    name: text(wire.name, 'name', MAX.name),
    description: text(wire.description, 'description', MAX.description),
    version: text(wire.version, 'version', MAX.version),
    kind: text(wire.kind, 'kind', MAX.id),
    reach: toReach(wire.reach),
    actions: Array.isArray(wire.actions) ? wire.actions.map(toAction) : fail('actions')
  }
}

const CAME_FROM = ['first_set', 'link', 'workspace'] as const

/** Reads one installed plugin of the add-on. Throws for anything that is not of its shape. */
export function toPlugin(wire: unknown): Plugin {
  const manifest = toManifest(wire)
  const row = wire as Record<string, unknown>
  const cameFrom = (CAME_FROM as readonly unknown[]).includes(row.came_from) ? (row.came_from as Plugin['cameFrom']) : fail('came_from')

  return {
    ...manifest,
    actions: manifest.actions.map((action, at) => ({ ...action, choice: toChoice((row.actions as { choice?: unknown }[])[at]?.choice) })),
    maker: text(row.maker, 'maker', MAX.maker),
    cameFrom,
    link: typeof row.link === 'string' ? cut(row.link, 200) : '',
    commit: typeof row.commit === 'string' ? cut(row.commit, 64) : '',
    installedAt: typeof row.installed_at === 'string' ? row.installed_at : '',
    updatedAt: typeof row.updated_at === 'string' ? row.updated_at : ''
  }
}

/** The reach that is new, or gone, between two versions, by kind. */
export interface ReachChange {
  network: string[]
  account: { host: string; key: string }[]
  files: string[]
  checkout: string[]
}

function toReachChange(wire: unknown): ReachChange {
  if (!isRecord(wire) || !Array.isArray(wire.account)) {
    return fail('reach difference')
  }

  return {
    network: textList(wire.network, 'new network'),
    account: wire.account.map(item => (isRecord(item) ? { host: text(item.host, 'account host', MAX.host), key: text(item.key, 'account key', MAX.host) } : fail('account'))),
    files: textList(wire.files, 'new files'),
    checkout: textList(wire.checkout, 'new checkout')
  }
}

/** What the install sheet shows for a folder the shelf copied and checked: the facts, and the token of that copy. */
export interface Looked {
  /** The manifest of the copy; its actions carry no choice yet (`choices` has them). */
  plugin: Manifest
  maker: string
  cameFrom: Plugin['cameFrom']
  commit: string
  files: number
  size: number
  /** What the Owner was shown. Sent back with the yes: another copy is refused. */
  fingerprint: string
  /** The version installed now, when this is an update. */
  updateOf: null | string
  new: ReachChange
  removed: ReachChange
  changedActions: string[]
  newActions: string[]
  /** The choice each action will start with. */
  choices: Record<string, Choice>
  /** The copy to install. */
  staged: string
}

const toChoices = (wire: unknown): Record<string, Choice> => (isRecord(wire) ? Object.fromEntries(Object.entries(wire).map(([name, choice]) => [name, toChoice(choice)])) : fail('choices'))

function toLooked(wire: unknown): Looked {
  if (!isRecord(wire) || typeof wire.staged !== 'string' || typeof wire.fingerprint !== 'string' || typeof wire.files !== 'number' || typeof wire.size !== 'number') {
    return fail('look')
  }

  const cameFrom = (CAME_FROM as readonly unknown[]).includes(wire.came_from) ? (wire.came_from as Plugin['cameFrom']) : fail('came_from')

  return {
    plugin: toManifest(wire.plugin),
    maker: text(wire.maker, 'maker', MAX.maker),
    cameFrom,
    commit: typeof wire.commit === 'string' ? cut(wire.commit, 64) : '',
    files: wire.files,
    size: wire.size,
    fingerprint: wire.fingerprint,
    updateOf: typeof wire.update_of === 'string' ? cut(wire.update_of, MAX.version) : null,
    new: toReachChange(wire.new),
    removed: toReachChange(wire.removed),
    changedActions: textList(wire.changed_actions, 'changed actions'),
    newActions: textList(wire.new_actions, 'new actions'),
    choices: toChoices(wire.choices),
    staged: wire.staged
  }
}

/**
 * The add-on's own sentence for a refusal (422) or for something it cannot find (404), else null. The
 * sentence may carry a plugin's name, so it is cut like any other words of someone else's.
 */
export function why(error: unknown): null | string {
  const message = error instanceof Error ? error.message : ''
  const body = /(?:^|\s)(?:404|422): (\{.*\})\s*$/s.exec(message)?.[1]

  if (!body) {
    return null
  }

  try {
    const detail: unknown = (JSON.parse(body) as { detail?: unknown }).detail

    return typeof detail === 'string' && detail ? cut(detail, 240) : null
  } catch {
    return null
  }
}

const here = (id: string) => `/plugins/${encodeURIComponent(id)}`

export const pluginsApi = {
  /** Every installed plugin. A row that cannot be read is left out and counted. */
  async list(): Promise<{ plugins: Plugin[]; unreadable: number }> {
    const wire = await call<{ plugins?: unknown }>('/plugins')

    if (!Array.isArray(wire.plugins)) {
      throw new Error('the shelf did not answer with a list of plugins')
    }

    const plugins: Plugin[] = []

    for (const row of wire.plugins) {
      try {
        plugins.push(toPlugin(row))
      } catch {
        // Counted below: never shown half read.
      }
    }

    return { plugins, unreadable: wire.plugins.length - plugins.length }
  },

  /** The Owner's choice for one action. Returns the choices of that plugin as the add-on now keeps them. */
  async setChoice(pluginId: string, action: string, choice: Choice): Promise<Record<string, Choice>> {
    const wire = await call<{ choices?: unknown }>(`${here(pluginId)}/actions/${encodeURIComponent(action)}`, { method: 'PUT', body: { choice } })

    return toChoices(wire.choices)
  },

  /** Copy to change it: the plugin's files into a Workspace's folder, under a new id. `path` is from that folder. */
  async copy(pluginId: string, workspaceId: number): Promise<{ id: string; path: string }> {
    const wire = await call<{ id?: unknown; path?: unknown }>(`${here(pluginId)}/copy`, { method: 'POST', body: { workspace_id: workspaceId } })

    if (typeof wire.id !== 'string' || typeof wire.path !== 'string') {
      throw new Error('the shelf did not say where the copy is')
    }

    return { id: wire.id, path: wire.path }
  },

  /** Remove a plugin; its data is kept unless `keepData` is false. */
  async remove(pluginId: string, keepData: boolean): Promise<void> {
    await call(`${here(pluginId)}/remove`, { method: 'POST', body: { keep_data: keepData } })
  },

  /** Look at a plugin in a Workspace's folder (`path` from that folder): the shelf copies it where no Agent can write. */
  async look(workspaceId: number, path: string): Promise<Looked> {
    return toLooked(await call('/plugins/look', { method: 'POST', body: { workspace_id: workspaceId, path } }))
  },

  /** The Owner's yes on the install sheet: installs the copy `staged` names, if it is still the one `seen` fingerprints. */
  async install(staged: string, seen: string): Promise<{ plugin: Plugin; new: ReachChange; removed: ReachChange }> {
    const wire = await call<{ plugin?: unknown; new?: unknown; removed?: unknown }>('/plugins/install', { method: 'POST', body: { staged, seen } })

    return { plugin: toPlugin(wire.plugin), new: toReachChange(wire.new), removed: toReachChange(wire.removed) }
  }
}

/**
 * Open a plugin in the tool panel. A stub until phase 5a, which builds the tab and the box and fills this
 * in; the page calls it and does nothing else to open one.
 */
export function openPlugin(_id: string): void {}

/**
 * Whether the app runs without its sandbox, when no plugin opens (design, choice 18). False until phase 5a
 * gives the renderer the box's flag; the box itself opens nothing while the flag is set, whatever this says.
 */
export function pluginsPaused(): boolean {
  return false
}
