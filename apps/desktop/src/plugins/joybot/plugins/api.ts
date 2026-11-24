// The shelf of plugins, as the screens call it: the add-on's doors under `/plugins`
// (joybot-engine/addon/joybot/dashboard/plugin_api.py, owned by plugin_shelf.py), one function per door,
// and the one place their snake_case shapes become the shapes the screens use.
//
// A plugin's name, its maker, its description and what its actions say come from someone else's
// manifest. Here they are cut to a length and cleaned of characters that hide or reorder text; the
// screens draw them as text and never as markup. A row that cannot be read whole is refused, not shown
// half read (`toPlugin` throws; `list` counts what it left out).
import { call } from '../brain/api'

import { type Look, parseLook, wholeSender } from './sheetApi'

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
  /** "Joyfillia", "Made in <Workspace>", the host and owner of its link, or the maker the store names: kept by the shelf, never the plugin's claim. */
  maker: string
  cameFrom: 'first_set' | 'link' | 'shared' | 'store' | 'sync' | 'workspace'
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

const CAME_FROM = ['first_set', 'link', 'store', 'workspace', 'sync', 'shared'] as const

/** Reads one installed plugin of the add-on. Throws for anything that is not of its shape. */
export function toPlugin(wire: unknown): Plugin {
  const manifest = toManifest(wire)
  const row = wire as Record<string, unknown>
  const cameFrom = (CAME_FROM as readonly unknown[]).includes(row.came_from) ? (row.came_from as Plugin['cameFrom']) : fail('came_from')

  // A sharer's email is shown whole on the Plugins page and the tab, or the plugin is not read: never cut.
  if (cameFrom === 'shared' && wholeSender(row.maker) === null) {
    fail('maker')
  }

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

  if (cameFrom === 'shared' && wholeSender(wire.maker) === null) {
    fail('maker')
  }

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

    // Stage 6, phase 5a (brief 125): the tabs and the boxes go by what the shelf last said.
    listedNow(plugins, (wire as { paused?: unknown }).paused)

    return { plugins, unreadable: wire.plugins.length - plugins.length }
  },

  /** Which plugins have an Agent's action waiting, in which Workspace (phase 5a). Never what is asked. A row that cannot be read is left out. */
  async waiting(): Promise<Waiting[]> {
    const wire = await call<{ waiting?: unknown }>('/plugins/waiting')

    if (!Array.isArray(wire.waiting)) {
      throw new Error('the door did not answer with a list of waiting plugins')
    }

    return wire.waiting.flatMap(row =>
      isRecord(row) && typeof row.plugin === 'string' && isPluginId(row.plugin) && isWorkspaceId(row.workspace) && typeof row.draft === 'boolean'
        ? [{ plugin: row.plugin, workspace: row.workspace, draft: row.draft }]
        : []
    )
  },

  /** The plugins the Owner stopped (brief 166, fault 4): each in one Workspace, or in every one (`workspace` null). */
  async stopped(rows: { plugin: string; workspace: null | number; draft: boolean }[]): Promise<void> {
    await call('/plugins/stopped', { method: 'POST', body: { stopped: rows } })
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
  },

  // Stage 6, phase 7 (brief 137): a plugin from a link. The add-on checks the address before anything reaches
  // out, fetches one commit into the shelf's own place and stages it; the yes is `install`, which fetches nothing.

  /** Install from a link, up to the sheet: one commit of `address` (and of `folder` inside it), staged. Null: the answer cannot be read whole. */
  async lookAtLink(address: string, folder: string): Promise<Look | null> {
    return parseLook(await call<unknown>('/plugins/link/look', { method: 'POST', body: { address, folder } }))
  },

  /** Look for an update of a plugin installed from a link: up to date (with the commit), or the sheet of the newest commit, staged. */
  async lookForUpdate(pluginId: string): Promise<{ upToDate: true; commit: string } | { upToDate: false; look: Look | null }> {
    const wire = await call<unknown>(`${here(pluginId)}/update/look`, { method: 'POST' })

    if (isRecord(wire) && wire.up_to_date === true) {
      return { upToDate: true, commit: typeof wire.commit === 'string' ? cut(wire.commit, 64) : '' }
    }

    return { upToDate: false, look: parseLook(wire) }
  }
}

// ── Stage 6, phase 5a (brief 125): which plugins are open ─────────────────
// One small store the bar, the tool panel and the Plugins page share: the tabs (plugin ids, one list for every
// Workspace: each box's partition is the Workspace of the Session on screen), the one shown, the boxes opened
// out of sight for an Agent's waiting action, and whether plugins are paused. The main process's box
// (`electron/joyfillia-plugin-box.ts`) is the wall; this only decides what the renderer asks it to open, and
// asks for nothing it cannot read as the box would accept it.

/** A plugin with an Agent's action waiting, as `GET /plugins/waiting` says it. */
export interface Waiting {
  plugin: string
  workspace: number
  draft: boolean
}

/** A box opened out of sight to answer an Agent's action. Times are the clock's milliseconds. */
export interface OutOfSight {
  id: string
  workspace: number
  openedAt: number
  /** When its plugin was last listed as waiting. */
  lastWaiting: number
}

export interface PluginsOpen {
  tabs: readonly string[]
  shown: null | string
  outOfSight: readonly OutOfSight[]
  /** Null until the shelf has answered once: then no box is opened, and nothing is said. */
  paused: boolean | null
  /** What the shelf last said of each installed plugin, by id: the tab's name and maker come only from here. */
  plugins: ReadonlyMap<string, Plugin>
  /** Draft boxes opened out of sight for an Agent's `plugin_check` (phase 6): the draft family, never a tab. */
  drafts: readonly OutOfSight[]
}

/**
 * How often the waiting list is read, when a box out of sight closes (design, choice 23), how long one stopped or
 * closed at the limit stays closed (send back 1 of brief 125), and how many may run at once.
 */
export const OUT_OF_SIGHT = { lookEveryMs: 2_000, idleMs: 60_000, longestMs: 10 * 60_000, stoppedMs: 10 * 60_000, most: 3 } as const

// The box's own rules (`isPluginId` and `PARTITION_RE` of electron/joyfillia-plugin-box.ts), copied because the
// renderer cannot import the main process's file. A name the box would refuse is never asked for.
const PLUGIN_ID_RE = /^[a-z0-9-]{3,40}$/
const NUMERIC_HOST_RE = /^([0-9]+|0x[0-9a-f]*)$/
const WORKSPACE_RE = /^[1-9][0-9]{0,15}$/
const PLUGIN_SCHEME = 'joyfillia-plugin'

export function isPluginId(id: unknown): id is string {
  return typeof id === 'string' && PLUGIN_ID_RE.test(id) && !NUMERIC_HOST_RE.test(id)
}

function isWorkspaceId(workspace: unknown): workspace is number {
  return typeof workspace === 'number' && Number.isSafeInteger(workspace) && WORKSPACE_RE.test(String(workspace))
}

/**
 * The partition of a plugin's box in a Workspace (in memory: no `persist:`), or null for anything the box would refuse.
 * A draft's box is of the draft family (phase 6), so it never shares a session, a stamp or data with the installed plugin.
 */
export function pluginPartition(id: string, workspace: number, draft = false): null | string {
  return isPluginId(id) && isWorkspaceId(workspace) ? `joyfillia-${draft ? 'draft' : 'plugin'}-${id}-${workspace}` : null
}

/** The only page a box is opened on. */
export function pluginStartUrl(id: string): string {
  return `${PLUGIN_SCHEME}://${id}/`
}

let open: PluginsOpen = { tabs: [], shown: null, outOfSight: [], paused: null, plugins: new Map(), drafts: [] }
let asked = false
const inTabs = new Map<string, number>()
// Stopped until: by plugin and Workspace (`boxKey`), or by plugin in every Workspace (`anyWorkspace`). Set by Stop
// (a tab's or one out of sight's) and by the 10-minute close; ended by the Owner opening the plugin himself. While
// it holds, no box opens out of sight for it. A stop that is the Owner's own press (`owner`) is told to the add-on, at
// the press and again for each call that comes while it holds, so the Agent hears that the Owner stopped it at once,
// not after 20 seconds (brief 166, fault 4); one at the 10-minute limit is not his, and is not said to be.
const stoppedUntil = new Map<string, { until: number; owner: boolean }>()
const anyWorkspace = (id: string) => `${id} *`
const watchers = new Set<() => void>()

const boxKey = (id: string, workspace: number) => `${id} ${workspace}`

function change(next: Partial<PluginsOpen>): void {
  open = { ...open, ...next }
  watchers.forEach(watcher => watcher())
}

/** For `useSyncExternalStore`. */
export function watchPluginsOpen(watcher: () => void): () => void {
  watchers.add(watcher)

  return () => void watchers.delete(watcher)
}

/** What is open now. The same object until something changes. */
export function pluginsOpen(): PluginsOpen {
  return open
}

/** Closes every box and forgets what the shelf said (a test's fresh start). */
export function closeAllPlugins(): void {
  asked = false
  inTabs.clear()
  stoppedUntil.clear()
  change({ tabs: [], shown: null, outOfSight: [], paused: null, plugins: new Map(), drafts: [] })
}

function listedNow(plugins: Plugin[], paused: unknown): void {
  const known = new Map(plugins.map(plugin => [plugin.id, plugin]))
  // Anything but true or false is not known: no box opens, and nothing is said.
  const nowPaused = typeof paused === 'boolean' ? paused : null
  const tabs = open.tabs.filter(id => known.has(id))

  change({
    plugins: known,
    paused: nowPaused,
    tabs,
    shown: open.shown !== null && tabs.includes(open.shown) ? open.shown : (tabs.at(-1) ?? null),
    outOfSight: nowPaused !== false ? [] : open.outOfSight.filter(box => known.has(box.id)),
    drafts: nowPaused !== false ? [] : open.drafts
  })
}

/** Open a plugin as a tab in the tool panel and show it. An id the box would refuse opens nothing. */
export function openPlugin(id: string): void {
  if (!isPluginId(id)) {
    return
  }

  asked = true

  // The Owner opening it himself ends any stop of it.
  for (const key of [...stoppedUntil.keys()]) {
    if (key.startsWith(`${id} `)) {
      stoppedUntil.delete(key)
    }
  }

  change({ tabs: open.tabs.includes(id) ? open.tabs : [...open.tabs, id], shown: id })
}

/** True once after `openPlugin`: the bar then shows the panel's plugin tool. */
export function takeAsked(): boolean {
  const was = asked

  asked = false

  return was
}

export function showPlugin(id: string): void {
  if (open.tabs.includes(id)) {
    change({ shown: id })
  }
}

function stopFor(id: string, workspace: number | undefined, now: number, owner = false): void {
  stoppedUntil.set(workspace === undefined ? anyWorkspace(id) : boxKey(id, workspace), { until: now + OUT_OF_SIGHT.stoppedMs, owner })
}

/** The stop holding under `key` at `now`, if any; one that has run out is forgotten. */
function stopHeld(key: string, now: number): { until: number; owner: boolean } | undefined {
  const held = stoppedUntil.get(key)

  if (held !== undefined && now >= held.until) {
    stoppedUntil.delete(key)

    return undefined
  }

  return held
}

function isStopped(id: string, workspace: number, now: number): boolean {
  return [boxKey(id, workspace), anyWorkspace(id)].some(key => stopHeld(key, now) !== undefined)
}

/** The Owner stopped these: the add-on ends their calls at once with its own sentence. A failure is left: the call then waits out its 20 seconds. */
function tellOwnerStopped(rows: { plugin: string; workspace: null | number; draft: boolean }[]): void {
  if (rows.length > 0) {
    void pluginsApi.stopped(rows).catch(() => undefined)
  }
}

/** Of the waiting list, the rows the Owner's own Stop holds (not the 10-minute limit's): told to the add-on on each look. */
export function heldByOwner(waiting: readonly Waiting[], now: number): Waiting[] {
  return waiting.filter(row =>
    row.draft
      ? stopHeld(draftKey(row.plugin, row.workspace), now)?.owner === true
      : [boxKey(row.plugin, row.workspace), anyWorkspace(row.plugin)].some(key => stopHeld(key, now)?.owner === true)
  )
}

/**
 * Stop: the tab and its box close at once; its neighbour is shown. No box opens out of sight for it in `workspace`
 * (in every Workspace when none is given) for 10 minutes, unless the Owner opens it again.
 */
export function stopPlugin(id: string, workspace?: number, now = Date.now()): void {
  const at = open.tabs.indexOf(id)

  if (at < 0) {
    return
  }

  stopFor(id, workspace, now, true)
  tellOwnerStopped([{ plugin: id, workspace: workspace ?? null, draft: false }])

  const tabs = open.tabs.filter(found => found !== id)

  change({ tabs, shown: open.shown === id ? (tabs[at] ?? tabs.at(-1) ?? null) : open.shown })
}

/** A tab's box is on screen for a plugin in a Workspace; the returned function says it is gone. One out of sight for the same is closed. */
export function boxInTab(id: string, workspace: number): () => void {
  const key = boxKey(id, workspace)

  inTabs.set(key, (inTabs.get(key) ?? 0) + 1)

  if (open.outOfSight.some(box => boxKey(box.id, box.workspace) === key)) {
    change({ outOfSight: open.outOfSight.filter(box => boxKey(box.id, box.workspace) !== key) })
  }

  return () => {
    const left = (inTabs.get(key) ?? 1) - 1

    if (left > 0) {
      inTabs.set(key, left)
    } else {
      inTabs.delete(key)
    }
  }
}

/** The boxes out of sight with those idle for a minute or open for 10 minutes closed; one closed at the limit stays stopped. */
function closeByAge(boxes: readonly OutOfSight[], now: number): OutOfSight[] {
  return boxes.filter(box => {
    if (now - box.openedAt >= OUT_OF_SIGHT.longestMs) {
      stopFor(box.id, box.workspace, now)

      return false
    }

    return now - box.lastWaiting < OUT_OF_SIGHT.idleMs
  })
}

function setOutOfSight(next: OutOfSight[]): void {
  const same = next.length === open.outOfSight.length && next.every((box, at) => sameBox(box, open.outOfSight[at]))

  if (!same) {
    change({ outOfSight: next })
  }
}

/** The close by age alone, run on every tick whatever the waiting list's request is doing. */
export function closeOldOutOfSight(now: number): void {
  setOutOfSight(closeByAge(open.outOfSight, now))
  setDrafts(closeDraftsByAge(open.drafts, now))
}

/**
 * What the waiting list says at `now`: a box out of sight for each plugin the shelf lists as installed and Workspace
 * with an action waiting, no box of its own and no stop holding (drafts are phase 6's), at most 3 at once (the rest
 * wait their turn); one idle for a minute, or open for 10 minutes, closes. Nothing opens while plugins are paused or
 * before the shelf has said they are not.
 */
export function lookAtWaiting(waiting: readonly Waiting[], now: number): void {
  const listed = new Set(waiting.filter(row => !row.draft).map(row => boxKey(row.plugin, row.workspace)))

  const kept = closeByAge(
    open.outOfSight.map(box => (listed.has(boxKey(box.id, box.workspace)) ? { ...box, lastWaiting: now } : box)),
    now
  )

  const next = [...kept]

  if (open.paused === false) {
    for (const row of waiting) {
      const key = boxKey(row.plugin, row.workspace)

      if (
        next.length < OUT_OF_SIGHT.most &&
        !row.draft &&
        open.plugins.has(row.plugin) &&
        pluginPartition(row.plugin, row.workspace) !== null &&
        !inTabs.has(key) &&
        !isStopped(row.plugin, row.workspace, now) &&
        !next.some(box => boxKey(box.id, box.workspace) === key)
      ) {
        next.push({ id: row.plugin, workspace: row.workspace, openedAt: now, lastWaiting: now })
      }
    }
  }

  setOutOfSight(next)
  lookAtDrafts(waiting, now)
}

function sameBox(a: OutOfSight, b: OutOfSight | undefined): boolean {
  return b !== undefined && a.id === b.id && a.workspace === b.workspace && a.openedAt === b.openedAt && a.lastWaiting === b.lastWaiting
}

/** Stop, from the Plugins sign: a box out of sight closes at once, and stays closed for 10 minutes unless the Owner opens it. */
export function stopOutOfSight(id: string, workspace: number, now = Date.now(), draft = false): void {
  tellOwnerStopped([{ plugin: id, workspace, draft }])

  if (draft) {
    stoppedUntil.set(draftKey(id, workspace), { until: now + OUT_OF_SIGHT.stoppedMs, owner: true })
    change({ drafts: open.drafts.filter(box => box.id !== id || box.workspace !== workspace) })

    return
  }

  stopFor(id, workspace, now, true)
  change({ outOfSight: open.outOfSight.filter(box => box.id !== id || box.workspace !== workspace) })
}

/**
 * Whether the app runs without its sandbox, when no plugin opens (design, choice 18), as the shelf's list last
 * said it. False until it has said so; the box itself opens nothing while the flag is set, whatever this says.
 */
export function pluginsPaused(): boolean {
  return open.paused === true
}

// ── Stage 6, phase 6 (brief 136): draft boxes ─────────────────────────────
// An Agent's `plugin_check` puts each action of its draft on the door's list with the draft stamp. A draft box opens
// out of sight on the draft family's partition, by the same rules as one for an installed plugin (the list every 2
// seconds, idle a minute, 10 minutes at most, at most 3, none while paused), but in a list of its own: it is never a
// tab, needs no installed plugin of its id, and a stop of it is not a stop of the installed plugin.

const draftKey = (id: string, workspace: number) => `${id} ${workspace} draft`

function closeDraftsByAge(boxes: readonly OutOfSight[], now: number): OutOfSight[] {
  return boxes.filter(box => {
    if (now - box.openedAt >= OUT_OF_SIGHT.longestMs) {
      stoppedUntil.set(draftKey(box.id, box.workspace), { until: now + OUT_OF_SIGHT.stoppedMs, owner: false })

      return false
    }

    return now - box.lastWaiting < OUT_OF_SIGHT.idleMs
  })
}

function draftStopped(id: string, workspace: number, now: number): boolean {
  return stopHeld(draftKey(id, workspace), now) !== undefined
}

function setDrafts(next: OutOfSight[]): void {
  const same = next.length === open.drafts.length && next.every((box, at) => sameBox(box, open.drafts[at]))

  if (!same) {
    change({ drafts: next })
  }
}

function lookAtDrafts(waiting: readonly Waiting[], now: number): void {
  const listed = new Set(waiting.filter(row => row.draft).map(row => boxKey(row.plugin, row.workspace)))

  // A draft's box closes at the first look that no longer lists it: the add-on lists a draft while its box holds a
  // call it has not answered, so its check is over, and the next check starts on a fresh page with none of this one's
  // storage (brief 166, fault 1). A box closed too early costs nothing: the add-on gives its calls to the next box.
  const next = closeDraftsByAge(
    open.drafts.filter(box => listed.has(boxKey(box.id, box.workspace))).map(box => ({ ...box, lastWaiting: now })),
    now
  )

  if (open.paused === false) {
    for (const row of waiting) {
      if (
        row.draft &&
        next.length < OUT_OF_SIGHT.most &&
        pluginPartition(row.plugin, row.workspace, true) !== null &&
        !draftStopped(row.plugin, row.workspace, now) &&
        !next.some(box => box.id === row.plugin && box.workspace === row.workspace)
      ) {
        next.push({ id: row.plugin, workspace: row.workspace, openedAt: now, lastWaiting: now })
      }
    }
  }

  setDrafts(next)
}
