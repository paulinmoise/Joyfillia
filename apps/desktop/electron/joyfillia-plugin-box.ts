/**
 * Joyfillia's plugin box: the wall around a plugin's page (docs/plan/stage-6-design.md, "The box it runs
 * in"; docs/plan/stage-6-plan.md, phase 1). This file owns every rule of the box; main.ts only starts it
 * and lists its scheme. A plugin is hostile until proved otherwise, the first set included.
 *
 * A plugin runs in a `<webview>` on an in-memory partition of one of two families:
 * `joyfillia-plugin-<id>-<workspace>` (installed) and `joyfillia-draft-<id>-<workspace>` (a draft). For
 * a guest of those families, and for no other, the box:
 *  - overwrites what the embedding page asked for on attach, refuses any `src` but
 *    `joyfillia-plugin://<id>/` of an installed plugin (or a waiting draft), and records who the session
 *    is in a WeakMap: the only source of who is asking;
 *  - refuses every permission but `clipboard-sanitized-write`, every download, pop-up, dialog and
 *    navigation away;
 *  - gives the session a proxy that leads nowhere but its allowed hosts, and holds WebRTC to proxied UDP;
 *  - switches DNS prefetch off in every renderer, since a hint's lookup goes past the proxy (brief 141);
 *  - refuses every request but its own scheme and https on 443 to an allowed host whose address is public;
 *  - serves only the paths its `files.json` lists, with a strict content policy, on that session alone;
 *  - answers the door at `/door/<verb>` with the recorded identity, never the request's, within limits, and
 *    hands each call to the add-on with the door key (phase 3), the kit's own services excepted;
 *  - serves Joyfillia's one copy of `joyfillia.js` at `/kit/joyfillia.js` (joyfillia-plugin-kit.ts);
 *  - opens the app's own file window for `files.pick` and `files.save` (brief 172) only for a plugin whose manifest
 *    declares `reach.files`, never for a draft, only on the Owner's own press in that box (input the main process
 *    saw reach the guest, which a page cannot make) with the app's window shown and in front, and never while the
 *    box holds an Agent's action it has not answered; the kit's rules say which (`filesRefusal`, `answerFiles`);
 *  - hands on a paid plugin's `checkout` with an empty body only, never a draft's (phase 8a);
 *  - adds the Vault's key to an installed account plugin's own fetches to its one declared host, in this process and
 *    out of the page's sight, asking the add-on for it only for a request its own rule passed (phase 8b, brief 215);
 *  - opens nothing while the app runs without its sandbox.
 *
 * The box reads the installed layout and writes nothing (plan, "The installed layout").
 */
import crypto from 'node:crypto'
import fs from 'node:fs'
import net from 'node:net'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { app, BrowserWindow, clipboard, dialog, session as electronSession, type Session, type WebContents } from 'electron'

import {
  answerFiles,
  answerKit,
  type FileDialogs,
  FILES_SAY,
  filesRefusal,
  isFilesVerb,
  isKitVerb,
  KIT_MAX_BODY,
  type KitAnswer,
  kitFile
} from './joyfillia-plugin-kit'
import { alreadyHasNoSandbox } from './windows-sandbox-fallback'

export const JOYFILLIA_PLUGIN_SCHEME = 'joyfillia-plugin'

/** The scheme's entry in main.ts's privileged list: exactly these three, nothing that loosens a page. */
export const JOYFILLIA_PLUGIN_SCHEME_PRIVILEGE = {
  scheme: JOYFILLIA_PLUGIN_SCHEME,
  privileges: { standard: true, secure: true, supportFetchAPI: true }
} as const

/** Who a box is. Fixed when its session is first attached; never read from a request. */
export interface BoxIdentity {
  id: string
  workspace: string
  draft: boolean
}

/**
 * What the box hands the add-on: a door call, whether plugins are paused, or that a draft's box closed. Each
 * carries the add-on's door key (`key`) as this process learned it (`createDoorKeys`); with none learned yet the
 * call goes without it, the add-on refuses it, and the box learns the key from the file the add-on wrote.
 */
export type AddonRequest =
  | {
      method: 'POST'
      path: string
      /** `inputJson` is the plugin's body as text, unparsed: the add-on parses it, off the app's main process. */
      body: { key?: string; plugin: string; workspace: string; draft: boolean; verb: string; inputJson: string }
    }
  | { method: 'POST'; path: string; body: { key?: string; paused: boolean } }
  | { method: 'POST'; path: string; body: { key?: string; plugin: string; workspace: string; draft: true } }
  | { method: 'POST'; path: string; body: { key?: string; plugin: string; workspace: string; address: string } }

export interface PluginBoxOptions {
  /** The data folder all Agents share (main.ts's HERMES_HOME). */
  dataFolder: string
  /** True while the app runs without its sandbox (main.ts's `windowsSandboxFallbackActive`). */
  sandboxOff: () => boolean
  /** The main process's caller of the add-on's web address (main.ts's `handleHermesApiRequest`). */
  callAddon: (request: AddonRequest) => Promise<unknown>
  /** For tests: the clock of the door's limit. */
  now?: () => number
}

const PLUGIN_ID = '[a-z0-9-]{3,40}'
const PARTITION_RE = new RegExp(`^joyfillia-(plugin|draft)-(${PLUGIN_ID})-([1-9][0-9]{0,15})$`)
const PLUGIN_ID_RE = new RegExp(`^${PLUGIN_ID}$`)
const NUMERIC_HOST_RE = /^([0-9]+|0x[0-9a-f]*)$/
const VERSION_RE = /^\d{1,6}\.\d{1,6}\.\d{1,6}$/
const VERB_RE = /^[a-z][a-z0-9_]{0,30}(\.[a-z][a-z0-9_]{0,30})?$/

export const DOOR_PATH = '/door/'
/** Joyfillia's own path in every plugin; `joyfillia.js` is served here from phase 3. */
export const KIT_PATH = '/kit/'
/** The channel on which the window that holds a box hears that the Owner let go of a press in it (brief 195). */
export const BOX_PRESS_CHANNEL = 'joyfillia:plugin-box:press'
export const DOOR_CALLS_PER_SECOND = 30
export const DOOR_MAX_BODY = 2 * 1024 * 1024
export const DOOR_MAX_SAVE_BODY = 25 * 1024 * 1024
/** Calls of one box the add-on may be answering at once, and `files.save` calls a second. */
export const DOOR_MAX_IN_FLIGHT = 2
export const DOOR_SAVES_PER_SECOND = 1
/** How long a call waits for the Owner to let go of the press that armed it, before it is refused (review 176, B1). */
export const FILES_HOLD_MS = 10_000
/** How long an Agent's action a box took is held open at most: the add-on's own wait (plugin_door.WAIT_S). */
export const ACTION_WAIT_MS = 20_000
const ADDON_DOOR_PATH = '/api/plugins/joybot/plugins/door'
const ADDON_ANSWER_PATH = '/api/plugins/joybot/plugins/door/answer'
const ADDON_PAUSED_PATH = '/api/plugins/joybot/plugins/door/paused'
const ADDON_CLOSED_PATH = '/api/plugins/joybot/plugins/door/closed'
const ANSWER_VERB = 'actions.answer'
/**
 * Stage 6, phase 8a (brief 162): a paid plugin asks Joyfillia to show "Pay the maker". It names nothing, so its body
 * is at most an empty object; the address is only ever the installed manifest's, read by the add-on. A draft was never
 * shown to the Owner on a sheet and is refused here, before the add-on, which refuses it too (`plugin_door.py`).
 */
const CHECKOUT_VERB = 'checkout'
export const CHECKOUT_MAX_BODY = 16
export const CHECKOUT_DRAFT_SAYS = 'A draft cannot ask to be paid: only an installed plugin, whose checkout the Owner saw, can.'
/**
 * Stage 6, phase 8b (brief 215): an account plugin's key. The box asks the add-on for it, for one request, and adds it
 * as this one header; the manifest names no header, so every account plugin's service reads it this way (the
 * orchestrator's ruling on the approach). The page never holds it; nothing in this file keeps it past its request.
 */
export const ACCOUNT_HEADER = 'Authorization'
const ACCOUNT_SCHEME = 'Bearer '
/**
 * When the key could not be added, the request still goes without it and its response carries this header, in the
 * kit's error form (`{"ok":false,"error":<sentence>}`), readable by the page: the Vault's or the door's own sentence,
 * which holds no value.
 */
export const ACCOUNT_REFUSED_HEADER = 'Joyfillia-Error'
export const ACCOUNT_UNREACHABLE_SAYS = "Joyfillia could not ask the Vault for your account's key, so this request went without it."
const ADDON_ACCOUNT_PATH = '/api/plugins/joybot/plugins/door/account'
const MOST_KEY_LENGTH = 16_384
const MOST_ACCOUNT_ADDRESS = 2048
/** How often, and how many times, the box tries to tell the add-on whether plugins are paused at its start. */
export const PAUSED_RETRY_MS = 15_000
export const PAUSED_TRIES = 40
const DOOR_KEY_RE = /^[0-9a-f]{64}$/
const GRANTED_PERMISSION = 'clipboard-sanitized-write'

/**
 * A plugin id: lowercase letters, digits and dashes, 3 to 40, and not only digits or a `0x` number, which
 * Chromium reads as an address in a standard scheme's host (`1234` becomes `0.0.4.210`), so the box could
 * never match it to its own id.
 */
export function isPluginId(id: string): boolean {
  return PLUGIN_ID_RE.test(id) && !NUMERIC_HOST_RE.test(id)
}

/** The family a partition belongs to, or null: anything else gets nothing from the box. */
export function parseBoxPartition(partition: unknown): BoxIdentity | null {
  if (typeof partition !== 'string') {
    return null
  }

  const match = PARTITION_RE.exec(partition)

  return match && isPluginId(match[2]) ? { id: match[2], workspace: match[3], draft: match[1] === 'draft' } : null
}

export function boxPartition(identity: BoxIdentity): string {
  return `joyfillia-${identity.draft ? 'draft' : 'plugin'}-${identity.id}-${identity.workspace}`
}

export function boxStartUrl(id: string): string {
  return `${JOYFILLIA_PLUGIN_SCHEME}://${id}/`
}

// ---------------------------------------------------------------------------
// Who a session is
// ---------------------------------------------------------------------------

const identities = new WeakMap<Session, BoxIdentity>()

/** Who is asking, for a session the box attached; undefined for every other session. */
export function boxIdentityOf(session: Session | undefined): BoxIdentity | undefined {
  return session ? identities.get(session) : undefined
}

// ---------------------------------------------------------------------------
// A plugin's page is drawn only in its box (brief 166, fault 2)
// ---------------------------------------------------------------------------
// On the real app the engine's preview pane drew an Agent's draft as a `file:` page in its own session: with the
// network, that session's sign-ins and no wall. Anything that is not a box is refused a document from a plugin's
// folder or a draft, by the file's real path.

const sameCase = (text: string) => (process.platform === 'win32' ? text.toLowerCase() : text)

/** The real path of `file`, resolving links, junctions and short names; a part that does not exist yet is joined on as written. Throws when it cannot be read. */
function realPathOf(file: string): string {
  const missing: string[] = []
  let here = path.resolve(file)

  for (;;) {
    try {
      const real = fs.realpathSync.native(here)

      return path.join(real, ...missing.reverse())
    } catch (error) {
      const parent = path.dirname(here)

      if ((error as NodeJS.ErrnoException).code !== 'ENOENT' || parent === here) {
        throw error
      }

      missing.push(path.basename(here))
      here = parent
    }
  }
}

function within(folder: string, file: string): boolean {
  const relative = path.relative(sameCase(folder), sameCase(file))

  return relative === '' || (!relative.startsWith('..') && !path.isAbsolute(relative))
}

/** Whether `file`, a real path, is in a folder `…/plugins/<a plugin id>/` that holds `plugin.json`: where an Agent builds a plugin. A folder it cannot look in counts as one. */
function inPluginFolder(file: string): boolean {
  for (let folder = path.dirname(file); path.dirname(folder) !== folder; folder = path.dirname(folder)) {
    if (sameCase(path.basename(path.dirname(folder))) === 'plugins' && isPluginId(sameCase(path.basename(folder)))) {
      try {
        if (fs.statSync(path.join(folder, 'plugin.json')).isFile()) {
          return true
        }
      } catch (error) {
        if ((error as NodeJS.ErrnoException).code !== 'ENOENT' && (error as NodeJS.ErrnoException).code !== 'ENOTDIR') {
          return true
        }
      }
    }
  }

  return false
}

/**
 * Whether an address is a page from a plugin's folder or a draft: a `file:` address whose real path is in the add-on's
 * folder of the data folder (installed plugins, `.drafts`, `.staging`, the store's packages) or in a `plugins/<id>/`
 * folder holding `plugin.json`. It fails closed: a `file:` address it cannot read as a real path is one.
 */
export function isPluginPage(address: unknown, dataFolder: string): boolean {
  if (typeof address !== 'string' || !/^\s*file:/i.test(address)) {
    return false
  }

  try {
    let file = fileURLToPath(new URL(address.trim()))

    // The long-path prefix: \\?\C:\… and \\?\UNC\server\share\….
    if (/^\\\\[?.]\\UNC\\/i.test(file)) {
      file = `\\\\${file.slice(8)}`
    } else if (/^\\\\[?.]\\/.test(file)) {
      file = file.slice(4)
    }

    const real = realPathOf(file)
    let joybot = path.join(dataFolder, 'joybot')

    try {
      joybot = realPathOf(joybot)
    } catch {
      // The add-on's folder as written: a data folder that cannot be read holds no page to serve.
    }

    return within(joybot, real) || inPluginFolder(real)
  } catch {
    return true
  }
}

function sameIdentity(a: BoxIdentity, b: BoxIdentity): boolean {
  return a.id === b.id && a.workspace === b.workspace && a.draft === b.draft
}

// ---------------------------------------------------------------------------
// The installed layout: what a box may serve and reach
// ---------------------------------------------------------------------------

interface ListedFile {
  size: number
  sha256: string
}

/** One box's files and reach, read again on every attach (an update between two openings). */
export interface BoxSite {
  dir: string
  files: Map<string, ListedFile>
  start: string
  hosts: string[]
  /** The manifest's `reach.files`: `pick`, `save`, both or neither (brief 172). */
  fileReach: string[]
  /** An installed account plugin's one declared host, one of `hosts`; null for every other box and every draft. */
  accountHost: null | string
}

const WINDOWS_DEVICE = /^(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$)$/i

/** A relative path a box may serve: plain `/`-separated names, nothing Windows reads specially. */
export function isServablePath(relative: string): boolean {
  if (!relative || relative.length > 260 || relative.startsWith('/') || relative.endsWith('/')) {
    return false
  }

  if (/[\\:*?"<>|%]/.test(relative) || [...relative].some(char => char.charCodeAt(0) < 32)) {
    return false
  }

  return relative.split('/').every(segment => {
    if (!segment || segment === '.' || segment === '..') {
      return false
    }

    if (segment.endsWith('.') || segment.endsWith(' ') || segment.startsWith(' ')) {
      return false
    }

    // A short name (`PROGRA~1`) can stand for another file.
    if (/~\d/.test(segment)) {
      return false
    }

    return !WINDOWS_DEVICE.test(segment.split('.')[0])
  })
}

function readJson(file: string): unknown {
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'))
  } catch {
    return null
  }
}

function readFilesList(dir: string): Map<string, ListedFile> | null {
  const parsed = readJson(path.join(dir, 'files.json')) as { files?: unknown } | null

  if (!parsed || !Array.isArray(parsed.files)) {
    return null
  }

  const files = new Map<string, ListedFile>()

  for (const entry of parsed.files as unknown[]) {
    const { path: relative, size, sha256 } = (entry ?? {}) as { path?: unknown; sha256?: unknown; size?: unknown }

    if (typeof relative !== 'string' || typeof size !== 'number' || !Number.isSafeInteger(size) || size < 0) {
      return null
    }

    if (typeof sha256 !== 'string' || !/^[0-9a-f]{64}$/.test(sha256)) {
      return null
    }

    // A listed path the box would never serve, or Joyfillia's own `kit/`, spoils the whole list.
    if (!isServablePath(relative) || relative === 'kit' || relative.startsWith('kit/')) {
      return null
    }

    files.set(relative, { size, sha256 })
  }

  return files
}

function manifestOf(dir: string): { start: string; hosts: string[]; fileReach: string[]; accountHost: null | string } | null {
  const manifest = readJson(path.join(dir, 'plugin.json')) as {
    start?: unknown
    kind?: unknown
    reach?: { account?: unknown; files?: unknown; network?: unknown }
  } | null

  if (!manifest || typeof manifest !== 'object') {
    return null
  }

  const start = typeof manifest.start === 'string' ? manifest.start : 'index.html'
  const network = manifest.reach?.network

  // The shelf checks the hosts at install (phase 2); the box keeps only what that rule allows, again.
  const hosts = Array.isArray(network) ? network.filter(isAllowedHostName) : []

  const files = manifest.reach?.files
  const fileReach = Array.isArray(files) ? ['pick', 'save'].filter(kind => files.includes(kind)) : []

  const kept = hosts.slice(0, 3)
  // The shelf checked it at install against the sheet the Owner saw; the box keeps it only as that rule allows, again.
  const account = manifest.reach?.account as { host?: unknown } | null | undefined

  const accountHost =
    manifest.kind === 'account' && account && typeof account === 'object' && kept.includes(account.host as string)
      ? (account.host as string)
      : null

  // An account plugin reaches its account's host and no other (review 217, finding 2): what its page reads with the
  // key can go only where the key goes, whatever its files say.
  return { start, hosts: manifest.kind === 'account' ? (accountHost ? [accountHost] : []) : kept, fileReach, accountHost }
}

/** A whole host name of two labels or more: no address, `localhost`, one-label or `.local` name, no port. */
export function isAllowedHostName(host: unknown): host is string {
  if (typeof host !== 'string' || host.length > 253 || !/^[a-z0-9.-]+$/.test(host)) {
    return false
  }

  const labels = host.split('.')

  return (
    labels.length >= 2 &&
    labels.every(label => /^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$/.test(label)) &&
    !/^[0-9]+$/.test(labels[labels.length - 1]) &&
    net.isIP(host) === 0 &&
    host !== 'localhost' &&
    !host.endsWith('.localhost') &&
    !host.endsWith('.local')
  )
}

/** What an installed plugin (or a waiting draft) serves, or null when there is none to open. */
export function readBoxSite(dataFolder: string, identity: BoxIdentity): BoxSite | null {
  if (!isPluginId(identity.id)) {
    return null
  }

  const plugins = path.join(dataFolder, 'joybot', 'plugins')
  let dir: string

  if (identity.draft) {
    // A draft is kept per Workspace (brief 136): one Workspace's draft box never serves another's files.
    if (!/^[1-9][0-9]{0,15}$/.test(identity.workspace)) {
      return null
    }

    dir = path.join(plugins, '.drafts', identity.workspace, identity.id)
  } else {
    const current = readJson(path.join(plugins, identity.id, 'current.json')) as { version?: unknown } | null
    const version = current?.version

    if (typeof version !== 'string' || !VERSION_RE.test(version)) {
      return null
    }

    dir = path.join(plugins, identity.id, version)
  }

  const files = readFilesList(dir)
  const manifest = manifestOf(dir)

  if (!files || !manifest || !files.has(manifest.start)) {
    return null
  }

  // A draft has no reach (design, "How an Agent builds one").
  // Its `reach.files` is read for a draft too, and refused by the kit's rule for drafts (brief 172).
  return {
    dir,
    files,
    start: manifest.start,
    hosts: identity.draft ? [] : manifest.hosts,
    fileReach: manifest.fileReach,
    accountHost: identity.draft ? null : manifest.accountHost
  }
}

// ---------------------------------------------------------------------------
// The network wall
// ---------------------------------------------------------------------------

function ipv4Private(address: string): boolean {
  const parts = address.split('.').map(Number)

  if (parts.length !== 4 || parts.some(part => !Number.isInteger(part) || part < 0 || part > 255)) {
    return true
  }

  const [a, b] = parts

  return (
    a === 0 ||
    a === 10 ||
    a === 127 ||
    (a === 100 && b >= 64 && b <= 127) ||
    (a === 169 && b === 254) ||
    (a === 172 && b >= 16 && b <= 31) ||
    (a === 192 && b === 168) ||
    (a === 192 && b === 0 && parts[2] === 0) ||
    (a === 198 && (b === 18 || b === 19)) ||
    a >= 224
  )
}

/** Loopback, private, link-local, unspecified or multicast: anywhere a plugin must not reach. */
export function isPrivateAddress(address: string): boolean {
  const kind = net.isIP(address)

  if (kind === 4) {
    return ipv4Private(address)
  }

  if (kind !== 6) {
    return true
  }

  const lower = address.toLowerCase()
  const mapped = /^(?:::ffff:|::|64:ff9b::)(\d+\.\d+\.\d+\.\d+)$/.exec(lower)

  if (mapped) {
    return ipv4Private(mapped[1])
  }

  if (lower.startsWith('::ffff:') || lower.startsWith('64:ff9b:')) {
    return true
  }

  const first = Number.parseInt(lower.split(':')[0] || '0', 16)

  return (
    lower === '::' ||
    lower === '::1' ||
    (first & 0xfe00) === 0xfc00 ||
    (first & 0xffc0) === 0xfe80 ||
    (first & 0xffc0) === 0xfec0 ||
    (first & 0xff00) === 0xff00 ||
    first === 0
  )
}

export type ResolveHost = (host: string) => Promise<{ endpoints: { address: string }[] }>

export interface WallRequest {
  url: string
  resourceType?: string
}

/** True only for the box's own scheme and id, or https on 443 to an allowed host with a public address. */
export async function wallAllows(
  request: WallRequest,
  identity: BoxIdentity,
  hosts: readonly string[],
  resolveHost: ResolveHost
): Promise<boolean> {
  let url: URL

  try {
    url = new URL(request.url)
  } catch {
    return false
  }

  if (url.protocol === `${JOYFILLIA_PLUGIN_SCHEME}:`) {
    return url.hostname === identity.id && !url.username && !url.password && !url.port
  }

  // Only its own pages are documents: a frame or a navigation to anything else is refused.
  if (request.resourceType === 'mainFrame' || request.resourceType === 'subFrame') {
    return false
  }

  if (url.protocol !== 'https:' || url.username || url.password || (url.port && url.port !== '443')) {
    return false
  }

  const host = url.hostname.toLowerCase()

  if (!hosts.includes(host) || net.isIP(host.replace(/^\[|\]$/g, ''))) {
    return false
  }

  try {
    const { endpoints } = await resolveHost(host)

    return endpoints.length > 0 && endpoints.every(endpoint => !isPrivateAddress(endpoint.address))
  } catch {
    return false
  }
}

// ---------------------------------------------------------------------------
// An account plugin's key (stage 6, phase 8b; brief 215)
// ---------------------------------------------------------------------------
// JOYBOT: the box's own file, beside the engine's app; the key is added here, in the main process, because only here is
// it out of the page's sight (stage-6-design.md, threat "A plugin reads the Owner's keys"). The engine is not touched.

/** What Electron tells of a request before its headers are sent, as far as the account's rule reads it. */
export interface AccountRequest {
  id?: number
  url: string
  resourceType?: string
  webContentsId?: number
  frame?: null | { parent?: unknown }
}

/**
 * Whether this request gets the account's key: only an installed account plugin's own `fetch` or XHR, made by the main
 * frame of a page the box attached to that session, to exactly its declared host over https on 443 with no sign-in
 * name, and never a request that was redirected (its target is not what the page asked for). Not a prefetch, a beacon,
 * a socket, a picture, a script, a frame or a worker's request. The network wall has already passed it.
 */
export function accountGoesWith(
  request: AccountRequest,
  identity: BoxIdentity,
  site: Pick<BoxSite, 'accountHost' | 'hosts'>,
  guests: ReadonlySet<number>,
  redirected: ReadonlySet<number>
): boolean {
  const host = site.accountHost

  if (identity.draft || !host || !site.hosts.includes(host)) {
    return false
  }

  if (request.resourceType !== 'xhr' || typeof request.webContentsId !== 'number' || !guests.has(request.webContentsId)) {
    return false
  }

  if (!request.frame || request.frame.parent !== null) {
    return false
  }

  if (typeof request.id !== 'number' || redirected.has(request.id) || request.url.length > MOST_ACCOUNT_ADDRESS) {
    return false
  }

  let url: URL

  try {
    url = new URL(request.url)
  } catch {
    return false
  }

  return url.protocol === 'https:' && !url.username && !url.password && url.port === '' && url.hostname === host
}

/** A key the add-on handed over that can stand in a header as it is: text, no line break, no control sign. */
function headerSafeKey(value: unknown): null | string {
  return typeof value === 'string' && value.length > 0 && value.length <= MOST_KEY_LENGTH && /^[\x21-\x7e]+$/.test(value)
    ? value
    : null
}

/** The kit's error form as one header value: JSON, every sign past plain ASCII written as a JSON escape. */
export function refusedHeaderValue(sentence: string): string {
  return JSON.stringify({ ok: false, error: sentence.slice(0, 500) }).replace(
    /[\u007f-\uffff]/g,
    char => `\\u${char.charCodeAt(0).toString(16).padStart(4, '0')}`
  )
}

type Headers = Record<string, string | string[]>

function withoutHeader(headers: Headers, name: string): Headers {
  return Object.fromEntries(Object.entries(headers).filter(([key]) => key.toLowerCase() !== name.toLowerCase()))
}

/** The response's headers without any whose name or value holds the key. */
export function headersWithoutKey(headers: Headers, key: string): Headers {
  return Object.fromEntries(
    Object.entries(headers).filter(([name, value]) => !name.includes(key) && !(Array.isArray(value) ? value : [value]).some(one => String(one).includes(key)))
  )
}

/** The response's headers with the refusal in the kit's error form, readable by the page across origins. */
export function headersWithRefusal(headers: Headers, sentence: string): Headers {
  const kept = withoutHeader(withoutHeader(headers, ACCOUNT_REFUSED_HEADER), 'Access-Control-Expose-Headers')

  const exposed = Object.entries(headers)
    .filter(([name]) => name.toLowerCase() === 'access-control-expose-headers')
    .flatMap(([, value]) => (Array.isArray(value) ? value : [value]))
    .filter(value => value.trim() !== '')

  return {
    ...kept,
    [ACCOUNT_REFUSED_HEADER]: [refusedHeaderValue(sentence)],
    'Access-Control-Expose-Headers': [[...exposed, ACCOUNT_REFUSED_HEADER].join(', ')]
  }
}

// ---------------------------------------------------------------------------
// Serving its files
// ---------------------------------------------------------------------------

const CONTENT_TYPES: Record<string, string> = {
  '.css': 'text/css; charset=utf-8',
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.webp': 'image/webp',
  '.woff2': 'font/woff2'
}

/** The content policy every answer of the box carries. */
export function contentPolicy(hosts: readonly string[]): string {
  const connect = ["'self'", ...hosts.map(host => `https://${host}`)].join(' ')

  return [
    "default-src 'none'",
    "script-src 'self'",
    "style-src 'self'",
    "img-src 'self' data:",
    "font-src 'self'",
    "media-src 'self'",
    `connect-src ${connect}`,
    "frame-src 'none'",
    "child-src 'none'",
    "worker-src 'none'",
    "object-src 'none'",
    "manifest-src 'none'",
    "form-action 'none'",
    "base-uri 'none'",
    "webrtc 'block'",
    // Review 192, finding 2: no allow-modals, so print() opens nothing; Electron 44 has no print event to refuse it in.
    'sandbox allow-scripts allow-same-origin allow-forms'
  ].join('; ')
}

function boxHeaders(hosts: readonly string[], contentType: string): Record<string, string> {
  return {
    'Cache-Control': 'no-store',
    'Content-Security-Policy': contentPolicy(hosts),
    'Content-Type': contentType,
    'Cross-Origin-Resource-Policy': 'same-origin',
    'Referrer-Policy': 'no-referrer',
    'X-Content-Type-Options': 'nosniff',
    'X-DNS-Prefetch-Control': 'off'
  }
}

function refused(status: number, hosts: readonly string[] = []): Response {
  return new Response(null, { status, headers: boxHeaders(hosts, 'text/plain; charset=utf-8') })
}

function insideFolder(folder: string, file: string): boolean {
  const relative = path.relative(folder, file)

  return Boolean(relative) && !relative.startsWith('..') && !path.isAbsolute(relative)
}

/** A listed file of the box's folder, or a refusal. The request names a path; only the list decides. */
export async function serveListedFile(site: BoxSite, pathname: string): Promise<Response> {
  let relative: string

  try {
    relative = decodeURIComponent(pathname).replace(/^\//, '')
  } catch {
    return refused(404, site.hosts)
  }

  if (relative === '') {
    relative = site.start
  }

  const listed = site.files.get(relative)

  if (!listed || !isServablePath(relative)) {
    return refused(404, site.hosts)
  }

  const contentType = CONTENT_TYPES[path.extname(relative).toLowerCase()]

  if (!contentType) {
    return refused(404, site.hosts)
  }

  const file = path.join(site.dir, ...relative.split('/'))

  try {
    const stat = await fs.promises.lstat(file)
    const [realDir, realFile] = await Promise.all([fs.promises.realpath(site.dir), fs.promises.realpath(file)])

    if (!stat.isFile() || stat.size !== listed.size || !insideFolder(realDir, realFile)) {
      return refused(404, site.hosts)
    }

    // Read once; the bytes checked are the bytes served.
    const bytes = await fs.promises.readFile(realFile)
    const sha256 = crypto.createHash('sha256').update(bytes).digest('hex')

    if (bytes.length !== listed.size || sha256 !== listed.sha256) {
      return refused(404, site.hosts)
    }

    return new Response(new Uint8Array(bytes), { status: 200, headers: boxHeaders(site.hosts, contentType) })
  } catch {
    return refused(404, site.hosts)
  }
}

// ---------------------------------------------------------------------------
// The door
// ---------------------------------------------------------------------------

/**
 * What the add-on's door-key file says (`<data folder>/joybot/plugins/.door-key`), read with node's own file reading,
 * never through the renderer. Null when it is not there or not a key. The add-on compares against the key it holds
 * in memory, so a file someone overwrote only gets this box refused, never let in (review 116, send back 2).
 */
export function readDoorKey(dataFolder: string): null | string {
  try {
    const key = fs.readFileSync(path.join(dataFolder, 'joybot', 'plugins', '.door-key'), 'ascii').trim()

    return DOOR_KEY_RE.test(key) ? key : null
  } catch {
    return null
  }
}

/** What a plugin, and the Plugins page, are told when the add-on refused the box's key twice. */
export const DOOR_KEY_REFUSED_SAYS =
  'Plugins cannot reach Joyfillia right now. Try again in a minute; if it goes on, close Joyfillia and open it again.'

/** The add-on refused the box's key, and the file offered nothing new to try. */
export class DoorKeyRefused extends Error {
  constructor() {
    super(DOOR_KEY_REFUSED_SAYS)
  }
}

/** The box's hold on the add-on's door key: learned from the file, kept in memory, read again once after a 403. */
export interface DoorKeys {
  /** Whether the box holds a key, reading the file when it has none. */
  known: () => boolean
  send: <T>(call: (key: null | string) => Promise<T>) => Promise<T>
}

function refusedForKey(error: unknown): boolean {
  return Boolean(error && typeof error === 'object' && (error as { statusCode?: unknown }).statusCode === 403)
}

/**
 * The key is read when the box has none, and once more after the add-on refuses it (a new engine, or a file put
 * right after a tamper); if the file then says nothing new, or the add-on refuses again, the box gives up with
 * DoorKeyRefused. It never takes a key from the renderer or a plugin: `read` is the file, nothing else.
 * `renewed` runs when a key it held is replaced by a new one that works: the engine started again.
 */
export function createDoorKeys(read: () => null | string, renewed: () => void = () => undefined): DoorKeys {
  let key: null | string = null

  return {
    known() {
      key ??= read()

      return key !== null
    },
    async send(call) {
      key ??= read()

      try {
        return await call(key)
      } catch (error) {
        if (!refusedForKey(error)) {
          throw error
        }
      }

      const fresh = read()

      if (!fresh || fresh === key) {
        key = fresh

        throw new DoorKeyRefused()
      }

      const held = key
      key = fresh

      try {
        const answer = await call(key)

        if (held) {
          renewed()
        }

        return answer
      } catch (error) {
        throw refusedForKey(error) ? new DoorKeyRefused() : error
      }
    }
  }
}

/** At most `limit` calls in any second, per box. */
export function createDoorLimit(now: () => number, limit = DOOR_CALLS_PER_SECOND): () => boolean {
  const calls: number[] = []

  return () => {
    const at = now()

    while (calls.length > 0 && at - calls[0] >= 1000) {
      calls.shift()
    }

    if (calls.length >= limit) {
      return false
    }

    calls.push(at)

    return true
  }
}

function jsonAnswer(status: number, value: unknown): Response {
  return new Response(JSON.stringify(value ?? null), {
    status,
    headers: boxHeaders([], 'application/json; charset=utf-8')
  })
}

async function readCapped(request: Request, cap: number): Promise<Uint8Array | null> {
  const declared = Number(request.headers.get('content-length') ?? '0')

  if (Number.isFinite(declared) && declared > cap) {
    return null
  }

  if (!request.body) {
    return new Uint8Array()
  }

  const reader = request.body.getReader()
  const chunks: Uint8Array[] = []
  let total = 0

  for (;;) {
    const { done, value } = await reader.read()

    if (done) {
      break
    }

    total += value.byteLength

    if (total > cap) {
      await reader.cancel().catch(() => undefined)

      return null
    }

    chunks.push(value)
  }

  const body = new Uint8Array(total)
  let offset = 0

  for (const chunk of chunks) {
    body.set(chunk, offset)
    offset += chunk.byteLength
  }

  return body
}

/**
 * One box's door limits: calls a second, `files.save` calls a second, and calls in flight; and the Agent's actions it
 * took and has not answered yet, which hold its file window shut (brief 172).
 */
export interface DoorLimits {
  calls: () => boolean
  saves: () => boolean
  inFlight: number
  now: () => number
  actionsOpen: number
  actionsUntil: number
}

export function createDoorLimits(now: () => number): DoorLimits {
  return {
    calls: createDoorLimit(now),
    saves: createDoorLimit(now, DOOR_SAVES_PER_SECOND),
    inFlight: 0,
    now,
    actionsOpen: 0,
    actionsUntil: 0
  }
}

/** Whether the box holds an Agent's action it took and has not answered, within the add-on's wait. */
export function holdsAnAction(limits: DoorLimits): boolean {
  return limits.actionsOpen > 0 && limits.now() < limits.actionsUntil
}

/** What the add-on answered to the box's own `actions.take` and `actions.answer`, counted; never the plugin's body. */
function countActions(limits: DoorLimits, verb: string, answer: unknown): void {
  const reply = answer as null | { ok?: unknown; value?: { calls?: unknown } }

  if (reply?.ok !== true) {
    return
  }

  if (verb === 'actions.take' && Array.isArray(reply.value?.calls) && reply.value.calls.length > 0) {
    limits.actionsOpen = (holdsAnAction(limits) ? limits.actionsOpen : 0) + reply.value.calls.length
    limits.actionsUntil = limits.now() + ACTION_WAIT_MS
  } else if (verb === ANSWER_VERB) {
    limits.actionsOpen = Math.max(0, limits.actionsOpen - 1)
  }
}

/**
 * The box's answer to `files.pick` and `files.save`, judged by what the main process saw (brief 172). `before` refuses
 * what it can before the body is read (a 25 MB `files.save` body is never read for a plugin that may not save).
 */
export interface DoorFiles {
  before: (verb: string) => null | string
  answer: (verb: string, body: Uint8Array) => Promise<KitAnswer>
}

const NO_FILES: DoorFiles = {
  before: () => FILES_SAY.noReach,
  answer: async () => ({ ok: false, error: FILES_SAY.noReach })
}

/**
 * One door call. The plugin, the Workspace and `draft` come from `identity`, never from the request. The body is
 * capped before it is read in full (its declared length first), checked to be UTF-8 text and handed on as text:
 * the main process never parses a plugin's JSON; the add-on's door route parses it, in its own process (phase 3).
 */
export async function answerDoor(
  identity: BoxIdentity,
  request: Request,
  verb: string,
  limits: DoorLimits,
  callAddon: PluginBoxOptions['callAddon'],
  keys: DoorKeys = createDoorKeys(() => null),
  files: DoorFiles = NO_FILES
): Promise<Response> {
  if (!limits.calls()) {
    return jsonAnswer(429, { error: 'too many calls' })
  }

  if (request.method !== 'POST') {
    return jsonAnswer(405, { error: 'POST only' })
  }

  if (!VERB_RE.test(verb)) {
    return jsonAnswer(404, { error: 'no such verb' })
  }

  const saving = verb === 'files.save'
  const checkout = verb === CHECKOUT_VERB

  if (checkout && identity.draft) {
    return jsonAnswer(200, { ok: false, error: CHECKOUT_DRAFT_SAYS })
  }

  if ((saving && !limits.saves()) || limits.inFlight >= DOOR_MAX_IN_FLIGHT) {
    return jsonAnswer(429, { error: 'too many calls' })
  }

  const early = isFilesVerb(verb) ? files.before(verb) : null

  if (early) {
    return jsonAnswer(200, { ok: false, error: early })
  }

  limits.inFlight += 1

  try {
    const kit = isKitVerb(verb)
    const body = await readCapped(request, kit ? KIT_MAX_BODY : saving ? DOOR_MAX_SAVE_BODY : checkout ? CHECKOUT_MAX_BODY : DOOR_MAX_BODY)

    if (!body) {
      return jsonAnswer(413, { error: 'too large' })
    }

    // The kit's two services are Joyfillia's own and answered here; nothing of them reaches the add-on.
    if (kit) {
      return jsonAnswer(200, await answerKit(verb, body))
    }

    // So are the files: a file the Owner picks or saves never passes through the add-on (brief 172).
    if (isFilesVerb(verb)) {
      return jsonAnswer(200, await files.answer(verb, body))
    }

    let inputJson: string

    try {
      inputJson = new TextDecoder('utf-8', { fatal: true }).decode(body)
    } catch {
      return jsonAnswer(400, { error: 'not text' })
    }

    const answer = await keys.send(key =>
      callAddon({
        method: 'POST',
        path: verb === ANSWER_VERB ? ADDON_ANSWER_PATH : ADDON_DOOR_PATH,
        body: { ...(key ? { key } : {}), plugin: identity.id, workspace: identity.workspace, draft: identity.draft, verb, inputJson }
      })
    )

    countActions(limits, verb, answer)

    return jsonAnswer(200, answer)
  } catch (error) {
    if (error instanceof DoorKeyRefused) {
      return jsonAnswer(503, { error: DOOR_KEY_REFUSED_SAYS })
    }

    return jsonAnswer(502, { error: 'Joyfillia could not answer' })
  } finally {
    limits.inFlight -= 1
  }
}

// ---------------------------------------------------------------------------
// The proxy that leads nowhere
// ---------------------------------------------------------------------------

/** A loopback port the box holds and closes every connection on: a proxy that leads nowhere. */
export function startDeadProxy(): Promise<{ port: number; close: () => void }> {
  return new Promise((resolve, reject) => {
    const server = net.createServer(socket => socket.destroy())

    server.on('error', reject)
    server.listen(0, '127.0.0.1', () => {
      const address = server.address()

      if (!address || typeof address === 'string') {
        server.close()
        reject(new Error('dead proxy has no port'))

        return
      }

      server.unref()
      resolve({ port: address.port, close: () => server.close() })
    })
  })
}

/**
 * Everything goes to the dead proxy, an allowed host too, and loopback is not let past it (Chromium skips the
 * proxy for loopback unless told `<-loopback>`). Electron tells no webRequest step that can still cancel a
 * request which address it connected to, so a host is never let past the proxy to a direct connection: WebRTC
 * over TCP to any port of it, or a name that later points at this computer, would go unseen. A plugin with a
 * host reaches nothing until a filtering proxy exists (brief 047, "Not done").
 */
export function proxyConfigFor(port: number) {
  return {
    mode: 'fixed_servers' as const,
    proxyRules: `127.0.0.1:${port}`,
    proxyBypassRules: '<-loopback>'
  }
}

// ---------------------------------------------------------------------------
// Attaching a guest and walling its session
// ---------------------------------------------------------------------------

interface SessionState {
  identity: BoxIdentity
  site: BoxSite
  ready: Promise<void>
  limits: DoorLimits
  /** The Owner's fresh press in a guest of this session that no call has spent yet (brief 172; review 176). */
  press: null | Press
  /** The web contents the box attached to this session and hardened: the only pages whose fetches get a key. */
  guests: Set<number>
  /** Brief 215, by request id, until the request ends: redirected ones, the key added, the refusal to tell. */
  redirected: Set<number>
  keyed: Map<number, string>
  refusals: Map<number, string>
}

/**
 * One press of the Owner's, as the main process saw its input reach the guest. It is armed by a fresh down (never an
 * auto-repeat) made while no file window was open, counts from its release, and is spent by the one call it opens.
 * The box sees input events, not which element of the page they hit: any left click, tap, Enter or Space in the
 * page arms it, and the rule that holds is one press, one call, spent.
 */
interface Press {
  by: 'key' | 'mouse'
  in: WebContents
  /** The file windows closed before this press: a press from before the last one closed is never used. */
  epoch: number
  releasedAt: null | number
  released: Promise<void>
  release: () => void
  claimed: boolean
}

type Input = { type?: unknown; button?: unknown; keyCode?: unknown; key?: unknown; modifiers?: unknown; isAutoRepeat?: unknown }

/** A key held down repeats; a repeat is never a press (review 176, B1). */
export function isAutoRepeat(input: Input): boolean {
  return input.isAutoRepeat === true || (Array.isArray(input.modifiers) && input.modifiers.some(m => String(m).toLowerCase() === 'isautorepeat'))
}

function pressKey(input: Input): boolean {
  const name = typeof input.keyCode === 'string' ? input.keyCode : typeof input.key === 'string' ? input.key : ''

  return /^(enter|return|space| )$/i.test(name)
}

/**
 * What one input is to a press: its fresh start (the left button, Enter or Space going down, or a tap), its release,
 * or nothing. An auto-repeat is nothing. Read from `input-event`, which Electron emits for input the browser process
 * sends the guest; a page's own `dispatchEvent` never reaches it.
 */
export function pressStep(input: Input): null | { by: 'key' | 'mouse' | 'tap'; step: 'down' | 'up' } {
  if (isAutoRepeat(input)) {
    return null
  }

  const left = input.button === undefined || input.button === 'left'

  if (input.type === 'mouseDown' && left) {
    return { by: 'mouse', step: 'down' }
  }

  if (input.type === 'mouseUp' && left) {
    return { by: 'mouse', step: 'up' }
  }

  if (input.type === 'gestureTap') {
    return { by: 'tap', step: 'down' }
  }

  if ((input.type === 'keyDown' || input.type === 'rawKeyDown') && pressKey(input)) {
    return { by: 'key', step: 'down' }
  }

  if (input.type === 'keyUp' && pressKey(input)) {
    return { by: 'key', step: 'up' }
  }

  return null
}

/** Which key or button an input is, for the set of what is down; null for any other input. */
function heldName(input: Input & { code?: unknown }): null | string {
  if (input.type === 'mouseDown' || input.type === 'mouseUp') {
    return 'button:' + String(input.button ?? 'left')
  }

  if (input.type === 'keyDown' || input.type === 'rawKeyDown' || input.type === 'keyUp') {
    const which = [input.code, input.keyCode, input.key].find(value => typeof value === 'string' && value !== '')

    return which ? 'key:' + String(which).toLowerCase() : null
  }

  return null
}

/**
 * A paste key: Ctrl or Cmd with the V key, read by its place on the keyboard (`code` KeyV) as well as by its letter, so
 * a layout without a Latin v is held too; or Shift with Insert.
 */
export function isPasteKey(input: { type?: unknown; key?: unknown; code?: unknown; control?: unknown; meta?: unknown; shift?: unknown }): boolean {
  const key = typeof input.key === 'string' ? input.key.toLowerCase() : ''
  const code = typeof input.code === 'string' ? input.code : ''
  const v = code === 'KeyV' || key === 'v'
  const insert = code === 'Insert' || key === 'insert'

  return input.type === 'keyDown' && (((input.control === true || input.meta === true) && v) || (input.shift === true && insert))
}

const FILE_FORMATS = ['text/uri-list', 'public.file-url', 'filenamew', 'filename', 'cf_hdrop', 'files']

/** Whether the clipboard holds files rather than text, as each system names them. */
export function clipboardHoldsFiles(formats: readonly string[]): boolean {
  return formats.some(format => FILE_FORMATS.includes(format.toLowerCase()))
}

/** The app's window that holds a guest, when it is shown, not minimised and in front; else null. */
function windowInSight(guest: null | WebContents): BrowserWindow | null {
  if (!guest || guest.isDestroyed()) {
    return null
  }

  const window = BrowserWindow.fromWebContents(guest.hostWebContents ?? guest)

  return window && window.isVisible() && !window.isMinimized() && window.isFocused() ? window : null
}

type Prefs = Record<string, unknown>

/** What an embedding page may not choose for a plugin's guest. */
export function overwriteGuestPreferences(webPreferences: Prefs, params: Prefs, partition: string, src: string): void {
  for (const key of ['preload', 'preloadURL', 'session', 'additionalArguments', 'enableBlinkFeatures']) {
    delete webPreferences[key]
  }

  Object.assign(webPreferences, {
    partition,
    sandbox: true,
    contextIsolation: true,
    nodeIntegration: false,
    nodeIntegrationInSubFrames: false,
    nodeIntegrationInWorker: false,
    webSecurity: true,
    allowRunningInsecureContent: false,
    plugins: false,
    experimentalFeatures: false,
    webviewTag: false,
    disableDialogs: true,
    disablePopups: true,
    navigateOnDragDrop: false,
    enableWebSQL: false,
    spellcheck: false,
    javascript: true,
    // Review 192, finding 1: the page's own Save, Open and folder windows and the screen's colour picker are switched
    // off; the box's files go only through the kit's calls (brief 172). Measured on 44.9.3.
    disableBlinkFeatures: 'FileSystemAccessLocal,EyeDropperAPI'
  })

  for (const key of [
    'preload',
    'nodeintegration',
    'nodeintegrationinsubframes',
    'allowpopups',
    'disablewebsecurity',
    'webpreferences',
    'plugins',
    'blinkfeatures',
    'disableblinkfeatures',
    'httpreferrer',
    'useragent'
  ]) {
    delete params[key]
  }

  params.partition = partition
  params.src = src
}

// ---------------------------------------------------------------------------
// DNS prefetch
// ---------------------------------------------------------------------------

const NO_DNS_PREFETCH = 'dnsPrefetchingEnabled=false'

/**
 * JOYBOT: measured on the real app (brief 141), a `<link rel="dns-prefetch">` in a box sent a DNS query for its
 * name: the lookup goes from the renderer's hint straight to the resolver, past the dead proxy, the content
 * policy and X-DNS-Prefetch-Control. A plugin could carry data out in the name. Blink's own setting stops it;
 * there is no such switch per session, so it is off for every renderer started after the box (the app loses a
 * speed hint, nothing else). The other blink settings already asked for are kept.
 */
export function withNoDnsPrefetch(current: string): string {
  const kept = current
    .split(',')
    .map(setting => setting.trim())
    .filter(setting => setting !== '' && !/^dnsPrefetchingEnabled(=|$)/.test(setting))

  return [...kept, NO_DNS_PREFETCH].join(',')
}

export interface PluginBox {
  /** The dead proxy's port, once it is up. */
  ready: Promise<number>
  stop: () => void
}

/** Starts the box. Called once, after the app is ready, by one marked line in main.ts. */
export function startJoyfilliaPluginBox(options: PluginBoxOptions): PluginBox {
  const now = options.now ?? Date.now
  app.commandLine.appendSwitch('blink-settings', withNoDnsPrefetch(app.commandLine.getSwitchValue('blink-settings')))
  const states = new WeakMap<Session, SessionState>()
  const proxy = startDeadProxy()
  // Never an unhandled rejection: each box's `ready` reports it, and the box then opens nothing.
  proxy.catch(() => undefined)

  const sandboxOff = () =>
    options.sandboxOff() || alreadyHasNoSandbox(process.argv, process.env) || app.commandLine.hasSwitch('no-sandbox')

  // A new key is a new engine, and the add-on holds plugins paused until the box has told it (review of brief 112).
  const keys = createDoorKeys(
    () => readDoorKey(options.dataFolder),
    () => tellPaused(1)
  )

  let pausedTimer: null | ReturnType<typeof setTimeout> = null
  let stopped = false

  // At its start the box tells the add-on whether plugins are paused, so the screens can say why; the add-on
  // may start later than the box, so it tries again until it is heard. With no key file at the start it first
  // waits one round for the add-on to write one; after that it calls without a key, the add-on makes its key,
  // writes the file and refuses, and the box learns the key from the file.
  function tellPaused(attempt: number): void {
    if (pausedTimer) {
      clearTimeout(pausedTimer)
      pausedTimer = null
    }

    const told =
      attempt === 0 && !keys.known()
        ? Promise.reject(new Error('no door key yet'))
        : keys.send(key =>
      options.callAddon({ method: 'POST', path: ADDON_PAUSED_PATH, body: { ...(key ? { key } : {}), paused: sandboxOff() } })
    )

    told.catch(() => {
      if (!stopped && attempt + 1 < PAUSED_TRIES) {
        pausedTimer = setTimeout(() => tellPaused(attempt + 1), PAUSED_RETRY_MS)
        pausedTimer.unref?.()
      }
    })
  }

  tellPaused(0)

  const resolveFor =
    (ses: Session): ResolveHost =>
    host =>
      ses.resolveHost(host)

  // One file window for the whole app at a time, and the number of windows closed so far: a press from before the
  // last one closed is never used, so a key held across a window arms nothing (review 176, B1 and S4).
  let dialogOpen = false
  let epoch = 0

  function livePress(state: SessionState): null | Press {
    const press = state.press

    return press && press.epoch === epoch && !press.claimed && !press.in.isDestroyed() ? press : null
  }

  function judge(state: SessionState, verb: string, releasedAt: null | number, windowShown: boolean): null | string {
    return filesRefusal({
      verb,
      reach: state.site.fileReach,
      draft: state.identity.draft,
      releasedAt,
      now: now(),
      windowShown,
      actionsOpen: holdsAnAction(state.limits),
      dialogOpen
    })
  }

  // Before the body is read: every rule but the press's timing, and a live press there must be.
  function filesBefore(state: SessionState, verb: string): null | string {
    return judge(state, verb, now(), true) ?? (livePress(state) ? null : FILES_SAY.noPress)
  }

  // A plugin's `files.pick` or `files.save`. The press is claimed by this one call; the window opens only once the
  // Owner has let go of it (a held key never reaches the window) and within 2 s of that, over the app's window that
  // holds the box, in sight; it is spent then. The kit checks the body's shape before any of this.
  async function filesAnswer(state: SessionState, verb: string, body: Uint8Array): Promise<KitAnswer> {
    let window: BrowserWindow | null = null

    const ready = async (): Promise<null | string> => {
      const press = livePress(state)

      if (!press) {
        return FILES_SAY.noPress
      }

      press.claimed = true
      let timer: ReturnType<typeof setTimeout> | undefined

      await Promise.race([
        press.released,
        new Promise<void>(resolve => {
          timer = setTimeout(resolve, FILES_HOLD_MS)
          timer.unref?.()
        })
      ])
      clearTimeout(timer)

      if (state.press === press) {
        state.press = null
      }

      window = windowInSight(press.in)
      const refusal = press.epoch === epoch ? judge(state, verb, press.releasedAt, window !== null) : FILES_SAY.noPress

      if (refusal || !window) {
        return refusal ?? FILES_SAY.noPress
      }

      dialogOpen = true

      return null
    }

    const close = () => {
      dialogOpen = false
      epoch += 1
    }

    const dialogs: FileDialogs = {
      ready,
      pick: async kinds => {
        try {
          const chosen = await dialog.showOpenDialog(window!, {
            properties: ['openFile'],
            filters: kinds.length > 0 ? [{ name: 'Files', extensions: kinds }] : []
          })

          return chosen.canceled || !chosen.filePaths[0] ? null : chosen.filePaths[0]
        } finally {
          close()
        }
      },
      save: async (name, ending) => {
        try {
          const chosen = await dialog.showSaveDialog(window!, {
            defaultPath: name,
            filters: [{ name: ending.toUpperCase(), extensions: [ending] }],
            properties: ['showOverwriteConfirmation']
          })

          return chosen.canceled || !chosen.filePath ? null : chosen.filePath
        } finally {
          close()
        }
      }
    }

    return answerFiles(verb, body, dialogs)
  }

  // Every key and button down in each guest now. A window opens only once none is down (review 176, round 2, N1).
  const heldIn = new WeakMap<WebContents, Set<string>>()

  function onInput(contents: WebContents, input: Input): void {
    const state = states.get(contents.session)

    if (!state || isAutoRepeat(input)) {
      return
    }

    const held = heldIn.get(contents) ?? new Set<string>()
    heldIn.set(contents, held)
    const name = heldName(input)

    if (name && (input.type === 'keyDown' || input.type === 'rawKeyDown' || input.type === 'mouseDown')) {
      held.add(name)
    } else if (name && (input.type === 'keyUp' || input.type === 'mouseUp')) {
      held.delete(name)
    }

    const step = pressStep(input)

    if (step?.step === 'down') {
      // A press made while a file window is open is of the epoch that window's close ends, so it is never used.
      let release = () => undefined as void
      const released = new Promise<void>(resolve => (release = resolve))
      state.press = { by: step.by === 'key' ? 'key' : 'mouse', in: contents, epoch, releasedAt: null, released, release, claimed: false }
    }

    // The press is released when nothing at all is down in its guest any more: not when one key of its kind comes up.
    const press = state.press

    if (press && press.in === contents && press.releasedAt === null && held.size === 0) {
      press.releasedAt = now()
      press.release()

      if (press.by === 'mouse') {
        tellPress(contents, state.identity)
      }
    }
  }

  // Brief 195, fault 2: the window that holds a box on screen is told that the Owner's own press in it was let go
  // (a click or a tap, never a key, never a draft, which is never on screen). The box on screen hands its guest the
  // keyboard only after such a press (`plugins/Box.tsx`, `handKeyboardToGuest`); a page's script cannot make this input.
  function tellPress(contents: WebContents, identity: BoxIdentity): void {
    if (identity.draft) {
      return
    }

    try {
      contents.hostWebContents?.send(BOX_PRESS_CHANNEL, boxPartition(identity))
    } catch {
      // A window already gone has no box to hand the keyboard to.
    }
  }

  function wallSession(ses: Session): void {
    ses.setPermissionRequestHandler((_contents, permission, callback) => callback(permission === GRANTED_PERMISSION))
    ses.setPermissionCheckHandler((_contents, permission) => permission === GRANTED_PERMISSION)
    ses.setDevicePermissionHandler(() => false)
    ses.setDisplayMediaRequestHandler((_request, callback) => callback(null))
    ses.setBluetoothPairingHandler((_details, callback) => callback({ confirmed: false }))
    ses.on('select-hid-device', (event, _details, callback) => {
      event.preventDefault()
      callback()
    })
    ses.on('select-serial-port', (event, _ports, _contents, callback) => {
      event.preventDefault()
      callback('')
    })
    ses.on('select-usb-device', (event, _details, callback) => {
      event.preventDefault()
      callback()
    })
    ses.on('will-download', event => event.preventDefault())

    ses.webRequest.onBeforeRequest((details, callback) => {
      const current = states.get(ses)

      if (!current) {
        callback({ cancel: true })

        return
      }

      current.ready
        .then(() => wallAllows(details, current.identity, current.site.hosts, resolveFor(ses)))
        .then(
          allowed => callback({ cancel: !allowed }),
          () => callback({ cancel: true })
        )
    })

    // The account's key (brief 215): asked for only when the box's own rule gives this request the key, added here in
    // the main process, and taken off any later leg of a request that was redirected.
    ses.webRequest.onBeforeSendHeaders((details, callback) => {
      const current = states.get(ses)
      const id = (details as { id?: number }).id
      let headers = { ...(details.requestHeaders as Record<string, string>) }

      if (!current) {
        callback({ cancel: true })

        return
      }

      if (typeof id === 'number' && current.redirected.has(id) && current.keyed.has(id)) {
        headers = withoutHeader(headers, ACCOUNT_HEADER) as Record<string, string>
      }

      if (!accountGoesWith(details as AccountRequest, current.identity, current.site, current.guests, current.redirected)) {
        callback({ requestHeaders: headers })

        return
      }

      const send = (key: null | string) =>
        options.callAddon({
          method: 'POST',
          path: ADDON_ACCOUNT_PATH,
          body: { ...(key ? { key } : {}), plugin: current.identity.id, workspace: current.identity.workspace, address: details.url }
        })

      keys.send(send).then(
        answer => {
          const given = answer as { ok?: unknown; value?: unknown; error?: unknown } | null
          const key = given?.ok === true ? headerSafeKey(given.value) : null

          if (key) {
            current.keyed.set(id as number, key)
            callback({ requestHeaders: { ...(withoutHeader(headers, ACCOUNT_HEADER) as Record<string, string>), [ACCOUNT_HEADER]: ACCOUNT_SCHEME + key } })
          } else {
            current.refusals.set(id as number, given?.ok === false && typeof given.error === 'string' ? given.error : ACCOUNT_UNREACHABLE_SAYS)
            callback({ requestHeaders: headers })
          }
        },
        error => {
          current.refusals.set(id as number, error instanceof DoorKeyRefused ? DOOR_KEY_REFUSED_SAYS : ACCOUNT_UNREACHABLE_SAYS)
          callback({ requestHeaders: headers })
        }
      )
    })

    ses.webRequest.onBeforeRedirect(details => {
      const id = (details as { id?: number }).id

      if (typeof id === 'number') {
        states.get(ses)?.redirected.add(id)
      }
    })

    const forget = (details: { id?: number }) => {
      const current = states.get(ses)

      if (current && typeof details.id === 'number') {
        current.redirected.delete(details.id)
        current.keyed.delete(details.id)
        current.refusals.delete(details.id)
      }
    }

    ses.webRequest.onCompleted(details => forget(details as { id?: number }))
    ses.webRequest.onErrorOccurred(details => forget(details as { id?: number }))

    // A redirect is a new request; it is judged here too, before it is followed. A response to a request that carried
    // the key loses every header that holds it; one whose key was refused says why, in the kit's error form.
    ses.webRequest.onHeadersReceived((details, callback) => {
      const location = redirectTarget(details)
      const current = states.get(ses)
      const id = (details as { id?: number }).id
      let responseHeaders = details.responseHeaders as Headers | undefined
      let changed = false

      if (current && typeof id === 'number' && responseHeaders) {
        const key = current.keyed.get(id)
        const refusal = current.refusals.get(id)

        if (key) {
          responseHeaders = headersWithoutKey(responseHeaders, key)
          changed = true
        } else if (refusal && !location) {
          responseHeaders = headersWithRefusal(responseHeaders, refusal)
          changed = true
        }
      }

      const answer = (cancel: boolean) => callback(changed && !cancel ? { cancel, responseHeaders } : { cancel })

      if (!location || !current) {
        answer(!current)

        return
      }

      wallAllows({ url: location, resourceType: details.resourceType }, current.identity, current.site.hosts, resolveFor(ses)).then(
        allowed => answer(!allowed),
        () => answer(true)
      )
    })

    ses.protocol.handle(JOYFILLIA_PLUGIN_SCHEME, async (request: Request) => {
      const current = states.get(ses)

      if (!current) {
        return refused(404)
      }

      try {
        await current.ready
      } catch {
        return refused(503)
      }

      let url: URL

      try {
        url = new URL(request.url)
      } catch {
        return refused(404)
      }

      // The identity is the session's; a URL naming another plugin is refused, never served as it.
      if (url.hostname !== current.identity.id) {
        return refused(404)
      }

      if (url.pathname.startsWith(DOOR_PATH)) {
        return answerDoor(
          current.identity,
          request,
          url.pathname.slice(DOOR_PATH.length),
          current.limits,
          options.callAddon,
          keys,
          { before: verb => filesBefore(current, verb), answer: (verb, body) => filesAnswer(current, verb, body) }
        )
      }

      if (url.pathname.startsWith(KIT_PATH)) {
        const file = request.method === 'GET' ? kitFile(url.pathname) : null

        return file
          ? new Response(file.body, { status: 200, headers: boxHeaders(current.site.hosts, file.contentType) })
          : refused(404, current.site.hosts)
      }

      if (request.method !== 'GET') {
        return refused(405, current.site.hosts)
      }

      return serveListedFile(current.site, url.pathname)
    })
  }

  function attach(event: { preventDefault: () => void }, webPreferences: Prefs, params: Prefs): void {
    const asked = [webPreferences.partition, params.partition].filter(value => value !== undefined && value !== '')

    const mentionsBox =
      asked.some(value => typeof value === 'string' && value.includes('joyfillia-')) ||
      (typeof params.src === 'string' && params.src.toLowerCase().startsWith(`${JOYFILLIA_PLUGIN_SCHEME}:`))

    const identity = parseBoxPartition(webPreferences.partition)

    if (!identity) {
      // Not the box's: left to the engine. A guest that names the box's scheme or family is refused, and so is one
      // that would show a plugin's page outside its box (brief 166, fault 2).
      if (mentionsBox || isPluginPage(params.src, options.dataFolder)) {
        event.preventDefault()
      }

      return
    }

    const partition = boxPartition(identity)
    const src = boxStartUrl(identity.id)

    if (asked.some(value => value !== partition) || params.src !== src || sandboxOff()) {
      event.preventDefault()

      return
    }

    const site = readBoxSite(options.dataFolder, identity)

    if (!site) {
      event.preventDefault()

      return
    }

    const ses = electronSession.fromPartition(partition)
    const recorded = identities.get(ses)

    if (recorded && !sameIdentity(recorded, identity)) {
      event.preventDefault()

      return
    }

    overwriteGuestPreferences(webPreferences, params, partition, src)

    const existing = states.get(ses)

    if (existing) {
      existing.site = site
      existing.ready = proxy.then(({ port }) => ses.setProxy(proxyConfigFor(port)))
      existing.ready.catch(() => undefined)

      return
    }

    identities.set(ses, identity)
    const ready = proxy.then(({ port }) => ses.setProxy(proxyConfigFor(port)))
    ready.catch(() => undefined)

    const state: SessionState = {
      identity,
      site,
      ready,
      limits: createDoorLimits(now),
      press: null,
      guests: new Set(),
      redirected: new Set(),
      keyed: new Map(),
      refusals: new Map()
    }

    states.set(ses, state)
    wallSession(ses)
  }

  function hardenGuest(contents: WebContents): void {
    const identity = identities.get(contents.session)

    if (!identity) {
      return
    }

    const ownPage = (url: string) => {
      try {
        const parsed = new URL(url)

        return parsed.protocol === `${JOYFILLIA_PLUGIN_SCHEME}:` && parsed.hostname === identity.id
      } catch {
        return false
      }
    }

    contents.setWebRTCIPHandlingPolicy('disable_non_proxied_udp')
    contents.setWindowOpenHandler(() => ({ action: 'deny' }))
    // The pages whose own fetches may get an account's key: this guest, while it lives (brief 215).
    const guestState = states.get(contents.session)
    const guestId = (contents as { id?: unknown }).id

    if (guestState && typeof guestId === 'number') {
      guestState.guests.add(guestId)
      contents.once('destroyed', () => guestState.guests.delete(guestId))
    }

    // The Owner's own press, seen as the input reaches the guest: the only thing that opens a file window (brief 172).
    contents.on('input-event', (_event, input) => onInput(contents, input as Input))
    // A net, not a wall (review 176, S5): a paste key that would carry files is kept from the page. Electron's
    // clipboard answers only later, so every paste key is held here, the clipboard is looked at, and a paste with no file
    // in it is made again by the box; if the clipboard cannot be read, nothing is pasted. The Edit menu's Paste is the
    // engine's and goes past it; the box does not change the engine's menu. What a copied file is called on each
    // system is a guess until tried there.
    contents.on('before-input-event', (event, input) => {
      if (!isPasteKey(input)) {
        return
      }

      event.preventDefault()
      void clipboard.read().then(
        items => {
          if (!clipboardHoldsFiles(items.flatMap(item => item.types)) && !contents.isDestroyed()) {
            contents.paste()
          }
        },
        () => undefined
      )
    })
    contents.on('will-frame-navigate', details => {
      if (!details.isMainFrame || !ownPage(details.url)) {
        details.preventDefault()
      }
    })
    contents.on('will-navigate', (event, url) => {
      if (!ownPage(url)) {
        event.preventDefault()
      }
    })
    contents.on('will-redirect', (event, url) => {
      if (!ownPage(url)) {
        event.preventDefault()
      }
    })
    contents.on('select-bluetooth-device', (event, _devices, callback) => {
      event.preventDefault()
      callback('')
    })

    // A draft's data is throwaway: it goes when its box closes. Its partition's own storage (localStorage, IndexedDB,
    // caches) is cleared too, so nothing a draft kept carries over to the next check of the same id in the same
    // Workspace (brief 136, send back 1): the session is taken now, while the guest still has one.
    if (identity.draft) {
      const draftSession = contents.session

      contents.once('destroyed', () => {
        try {
          void draftSession.clearStorageData().catch(() => undefined)
        } catch {
          // A session already gone holds nothing to carry over.
        }

        keys
          .send(key =>
            options.callAddon({
              method: 'POST',
              path: ADDON_CLOSED_PATH,
              body: { ...(key ? { key } : {}), plugin: identity.id, workspace: identity.workspace, draft: true }
            })
          )
          .catch(() => undefined)
      })
    }
  }

  // Brief 166, fault 2: any web contents that is not a box (the engine's preview, a window, a view, a new window) is
  // refused a plugin's page at every navigation, nested frame and redirect it starts, and a load the app starts itself
  // (the preview pane steers its guest with loadURL, which no `will-` event sees) is stopped as it begins, before the
  // page commits. A box's own guest keeps the box's rules, which allow only its own scheme.
  function keepPluginPagesOut(contents: WebContents): void {
    if (identities.get(contents.session)) {
      return
    }

    const pluginPage = (url: unknown) => isPluginPage(url, options.dataFolder)

    contents.on('will-navigate', (event, url) => {
      if (pluginPage(url)) {
        event.preventDefault()
      }
    })
    contents.on('will-frame-navigate', details => {
      if (pluginPage(details.url)) {
        details.preventDefault()
      }
    })
    contents.on('will-redirect', (event, url) => {
      if (pluginPage(url)) {
        event.preventDefault()
      }
    })

    // Chromium does not let a navigation be cancelled from inside its own start: stop() called in this event ended
    // the app's main process on the real app. So it is stopped on the next turn, before the page can commit; a
    // plugin's page that commits all the same is replaced by a blank page at once.
    const later = (step: () => unknown) =>
      setImmediate(() => {
        if (!contents.isDestroyed()) {
          step()
        }
      })

    contents.on('did-start-navigation', details => {
      if (details.isMainFrame && pluginPage(details.url)) {
        later(() => contents.stop())
      }
    })
    contents.on('did-navigate', (_event, url) => {
      if (pluginPage(url)) {
        later(() => contents.loadURL('about:blank').catch(() => undefined))
      }
    })
  }

  const onContents = (_event: unknown, contents: WebContents) => {
    contents.on('will-attach-webview', (event, webPreferences, params) =>
      attach(event, webPreferences as Prefs, params as Prefs)
    )

    if (contents.getType() === 'webview') {
      hardenGuest(contents)
    }

    keepPluginPagesOut(contents)
  }

  app.on('web-contents-created', onContents)

  return {
    ready: proxy.then(({ port }) => port),
    stop: () => {
      stopped = true

      if (pausedTimer) {
        clearTimeout(pausedTimer)
      }

      app.off('web-contents-created', onContents)
      void proxy.then(({ close }) => close(), () => undefined)
    }
  }
}

function redirectTarget(details: {
  url: string
  statusCode: number
  responseHeaders?: Record<string, string[] | string>
}): null | string {
  if (details.statusCode < 300 || details.statusCode > 399) {
    return null
  }

  const header = Object.entries(details.responseHeaders ?? {}).find(([name]) => name.toLowerCase() === 'location')
  const value = Array.isArray(header?.[1]) ? header?.[1][0] : header?.[1]

  if (!value) {
    return null
  }

  try {
    return new URL(value, details.url).href
  } catch {
    return 'invalid:'
  }
}
