/**
 * Joyfillia's kit for plugins (docs/plan/stage-6-design.md, "The one door"; stage-6-plan.md, phase 3): the one
 * copy of `joyfillia.js`, which the box serves to every plugin at `/kit/joyfillia.js` (never copied into a
 * plugin, so a fix reaches every plugin at once and must stay backward-compatible), and the kit's two services,
 * `kit.qr` and `kit.icons`, answered here in the main process from the installed `qrcode` and `@tabler/icons`
 * (both MIT, read from their installed licence files on 23 November 2026).
 *
 * The box owns who is asking and the door's limits; this file only answers. Its verbs are the only door calls the
 * main process reads: each body is at most its cap and exactly its shape, or refused.
 *
 * Brief 172 adds the kit's other two parts of the design's table: `files.pick(kinds)` and `files.save(name, bytes)`
 * for a plugin whose manifest declares `reach.files`, through the app's own file window only, on the Owner's own
 * press (the rules are `filesRefusal` and `answerFiles`; the box gives them who is asking and what it saw), and
 * `look()`, the app's colours, type and radii from its tokens, which the script also sets on the page as `--joy-*`.
 */
import fs from 'node:fs'
import { createRequire as nodeCreateRequire } from 'node:module'
import path from 'node:path'

import QRCode from 'qrcode'

export const KIT_SCRIPT_PATH = '/kit/joyfillia.js'
export const KIT_VERBS = ['kit.qr', 'kit.icons'] as const
export const KIT_MAX_BODY = 4 * 1024
export const KIT_MOST_QR_TEXT = 1000
export const KIT_MOST_WORDS = 100
export const KIT_MOST_ICONS = 24

export type KitAnswer = { ok: true; value: unknown } | { ok: false; error: string }

/**
 * The app's look, as its design tokens give it (`design/kit/src/styles/tokens.css`, the one source; a test holds the two equal). Colours
 * by name, the three type families (`fonts`), the type sizes with their line heights (`type`), and the radii.
 * The app's own font files are not served to a plugin: a page shows its system font where it has not the app's.
 */
export const LOOK = {
  colours: {
    canvas: '#eae4da',
    ink: '#17141f',
    inkSoft: '#2e2b44',
    inkMid: '#3b3654',
    muted: '#5e587a',
    placeholder: '#6e6888',
    onInk: '#ffffff',
    white: '#ffffff',
    signal: '#ffc400',
    signalDeep: '#d69e00',
    ok: '#2fbf71',
    okInk: '#0e6b3a',
    info: '#3d8bff',
    infoDeep: '#1a55e0',
    infoInk: '#0f3cb4',
    stopInk: '#8a1e44',
    line: '#e6e1d8',
    lineStrong: '#e0dad0',
    track: '#e2deec',
    screen: '#eceaf2',
    screenBar: '#f1f0f5'
  },
  fonts: {
    sans: "'Figtree Variable', 'Figtree', system-ui, sans-serif",
    display: "'Outfit Variable', 'Outfit', system-ui, sans-serif",
    mono: "'JetBrains Mono Variable', 'JetBrains Mono', ui-monospace, monospace"
  },
  type: {
    label: { size: '11px', line: '16px' },
    caption: { size: '12px', line: '16px' },
    small: { size: '13px', line: '18px' },
    body: { size: '14px', line: '20px' },
    strong: { size: '16px', line: '22px' },
    title: { size: '20px', line: '26px' },
    heading: { size: '26px', line: '32px' },
    display: { size: '46px', line: '54px' }
  },
  radius: {
    tag: '6px',
    key: '8px',
    tile: '9px',
    chip: '10px',
    field: '14px',
    row: '16px',
    group: '18px',
    card: '20px'
  }
} as const

function kebab(name: string): string {
  return name.replace(/[A-Z]/g, letter => '-' + letter.toLowerCase())
}

/** The look as the page's custom properties: `--joy-ink`, `--joy-font-sans`, `--joy-text-body(-line)`, `--joy-radius-field`. */
export function lookProperties(): Record<string, string> {
  const properties: Record<string, string> = {}

  for (const [name, value] of Object.entries(LOOK.colours)) {
    properties[`--joy-${kebab(name)}`] = value
  }

  for (const [name, value] of Object.entries(LOOK.fonts)) {
    properties[`--joy-font-${name}`] = value
  }

  for (const [name, value] of Object.entries(LOOK.type)) {
    properties[`--joy-text-${kebab(name)}`] = value.size
    properties[`--joy-text-${kebab(name)}-line`] = value.line
  }

  for (const [name, value] of Object.entries(LOOK.radius)) {
    properties[`--joy-radius-${kebab(name)}`] = value
  }

  return properties
}

export function isKitVerb(verb: string): boolean {
  return (KIT_VERBS as readonly string[]).includes(verb)
}

/**
 * `joyfillia.js`: what a plugin's page uses to reach Joyfillia. Every call goes to the box's door on the
 * plugin's own scheme; the box answers who is asking from the session, never from what this script sends.
 */
export const KIT_SCRIPT = `/* Joyfillia's kit for plugins. Served by Joyfillia at /kit/joyfillia.js; one copy for every plugin. */
(() => {
  'use strict'

  async function door(verb, body) {
    const response = await fetch('/door/' + verb, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body === undefined ? {} : body)
    })
    let answer = null
    try {
      answer = await response.json()
    } catch (_) {
      answer = null
    }
    if (!response.ok || !answer || answer.ok !== true) {
      throw new Error(answer && typeof answer.error === 'string' ? answer.error : 'Joyfillia could not answer.')
    }
    return answer.value
  }

  const LOOK = ${JSON.stringify(LOOK)}
  const LOOK_PROPERTIES = ${JSON.stringify(lookProperties())}

  // The app's look on the page's root, before it paints, so a style.css reads var(--joy-ink) and the like.
  if (typeof document !== 'undefined' && document.documentElement && document.documentElement.style) {
    for (const name of Object.keys(LOOK_PROPERTIES)) document.documentElement.style.setProperty(name, LOOK_PROPERTIES[name])
  }

  function toBase64(bytes) {
    let text = ''
    for (let at = 0; at < bytes.length; at += 0x8000) text += String.fromCharCode.apply(null, bytes.subarray(at, at + 0x8000))
    return btoa(text)
  }

  function fromBase64(text) {
    const binary = atob(text)
    const bytes = new Uint8Array(binary.length)
    for (let at = 0; at < binary.length; at += 1) bytes[at] = binary.charCodeAt(at)
    return bytes
  }

  function asBytes(value) {
    if (typeof value === 'string') return new TextEncoder().encode(value)
    if (value instanceof Uint8Array) return value
    if (value instanceof ArrayBuffer) return new Uint8Array(value)
    throw new TypeError('files.save takes a name and the bytes: a Uint8Array, an ArrayBuffer or a text.')
  }

  // One file window at a time (brief 195): a key held on a button clicks it again with every repeat, and the box opens
  // no window for a repeat; a call made while one waits answers at once, as a closed window does, and asks nothing.
  let fileWindow = false

  function oneFileWindow(open, closed) {
    if (fileWindow) return Promise.resolve(closed)
    fileWindow = true
    return Promise.resolve()
      .then(open)
      .finally(() => {
        fileWindow = false
      })
  }

  const handlers = new Map()
  let polling = false

  async function poll() {
    if (polling) return
    polling = true
    try {
      while (handlers.size > 0) {
        let calls = []
        try {
          calls = (await door('actions.take', {})).calls || []
        } catch (_) {
          calls = []
        }
        for (const call of calls) {
          const handler = handlers.get(call.action)
          try {
            if (!handler) throw new Error('This plugin does not answer ' + call.action + '.')
            const output = await handler(call.input)
            await door('actions.answer', { call: call.call, output: output === undefined ? {} : output })
          } catch (error) {
            const words = error && typeof error.message === 'string' ? error.message : String(error)
            await door('actions.answer', { call: call.call, error: words.slice(0, 500) }).catch(() => undefined)
          }
        }
        await new Promise(resolve => setTimeout(resolve, calls.length > 0 ? 50 : 1000))
      }
    } finally {
      polling = false
    }
  }

  const joyfillia = {
    data: Object.freeze({
      get: key => door('data.get', { key }).then(answer => answer.value),
      set: (key, value) => door('data.set', { key, value }).then(() => undefined),
      list: () => door('data.list', {}).then(answer => answer.keys),
      remove: key => door('data.remove', { key }).then(answer => answer.removed)
    }),
    actions: Object.freeze({
      on(name, handler) {
        if (typeof name !== 'string' || typeof handler !== 'function') {
          throw new TypeError('actions.on takes the action\\'s name and a function.')
        }
        handlers.set(name, handler)
        void poll()
      }
    }),
    files: Object.freeze({
      pick: kinds =>
        oneFileWindow(
          () =>
            door('files.pick', { kinds: kinds === undefined ? [] : kinds }).then(answer =>
              answer.bytes === null ? null : fromBase64(answer.bytes)
            ),
          null
        ),
      save: (name, bytes) =>
        oneFileWindow(
          () => door('files.save', { name, bytes: toBase64(asBytes(bytes)) }).then(answer => answer.saved === true),
          false
        )
    }),
    // Stage 6, phase 8a: asks Joyfillia to show "Pay the maker". It takes nothing and tells the plugin nothing of the answer.
    checkout: () => door('checkout', {}).then(() => undefined),
    kit: Object.freeze({
      qr: text => door('kit.qr', { text }).then(answer => answer.svg),
      icons: words => door('kit.icons', { words }).then(answer => answer.icons)
    }),
    look: () => JSON.parse(JSON.stringify(LOOK))
  }

  Object.defineProperty(window, 'joyfillia', { value: Object.freeze(joyfillia), enumerable: true })
})()
`

/** The kit's files: `joyfillia.js`, the same bytes for every plugin; any other `/kit/` path is null. */
export function kitFile(pathname: string): null | { body: string; contentType: string } {
  return pathname === KIT_SCRIPT_PATH ? { body: KIT_SCRIPT, contentType: 'text/javascript; charset=utf-8' } : null
}

// ---------------------------------------------------------------------------
// The services
// ---------------------------------------------------------------------------

type IconNode = [string, Record<string, unknown>]

export interface IconSet {
  nodes: Record<string, IconNode[]>
  tags: Record<string, string[]>
}

let iconSet: IconSet | null | undefined

/**
 * The installed outline icons and their tags, read once. `@tabler/icons` comes with `@tabler/icons-react`, a
 * dependency of the app; it is reached through that package, so nothing new is added. Null when it cannot be read.
 */
export function loadIconSet(): IconSet | null {
  if (iconSet !== undefined) {
    return iconSet
  }

  try {
    const fromApp = nodeCreateRequire(import.meta.url)
    const fromReact = nodeCreateRequire(fromApp.resolve('@tabler/icons-react/package.json'))
    // Its `exports` lets out only `icons/*`; the package's folder is found from one icon it does let out.
    const folder = path.resolve(path.dirname(fromReact.resolve('@tabler/icons/outline/home.svg')), '..', '..')
    const read = (name: string) => JSON.parse(fs.readFileSync(path.join(folder, name), 'utf8')) as unknown
    const nodes = read('tabler-nodes-outline.json') as Record<string, IconNode[]>
    const listed = read('icons.json') as Record<string, { tags?: unknown[] }>
    const tags: Record<string, string[]> = {}

    for (const [name, icon] of Object.entries(listed)) {
      tags[name] = Array.isArray(icon?.tags) ? icon.tags.filter((tag): tag is string => typeof tag === 'string') : []
    }

    iconSet = { nodes, tags }
  } catch {
    iconSet = null
  }

  return iconSet
}

const SVG_TAGS = new Set(['path', 'circle', 'rect', 'line', 'polyline', 'polygon', 'ellipse'])
const SVG_ATTRIBUTE = /^[a-z][a-z-]{0,30}$/

function escapeAttribute(value: string): string {
  return value.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}

/** One icon as a drawing, built only of the shapes and attributes an icon has; anything else is left out. */
export function iconSvg(nodes: IconNode[]): string {
  const children = nodes
    .filter(node => Array.isArray(node) && SVG_TAGS.has(node[0]) && node[1] && typeof node[1] === 'object')
    .map(([tag, attributes]) => {
      const kept = Object.entries(attributes)
        .filter(([name, value]) => SVG_ATTRIBUTE.test(name) && name !== 'key' && (typeof value === 'string' || typeof value === 'number'))
        .map(([name, value]) => `${name}="${escapeAttribute(String(value))}"`)

      return `<${tag} ${kept.join(' ')}/>`
    })
    .join('')

  return (
    '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" ' +
    `stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${children}</svg>`
  )
}

function wordsOf(text: string): string[] {
  return text
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .filter(word => word.length >= 2)
    .slice(0, 8)
}

/** Icons whose name or tags match every word: a whole name part first, then the start of a part or a tag. */
export function findIcons(set: IconSet, text: string): { name: string; svg: string }[] {
  const words = wordsOf(text)

  if (words.length === 0) {
    return []
  }

  const found: { name: string; rank: number }[] = []

  for (const name of Object.keys(set.nodes)) {
    const parts = name.split('-')
    const tags = (set.tags[name] ?? []).map(tag => tag.toLowerCase())
    let rank = 0

    for (const word of words) {
      if (parts.includes(word)) {
        rank += 0
      } else if (parts.some(part => part.startsWith(word))) {
        rank += 1
      } else if (tags.some(tag => tag === word || tag.startsWith(word))) {
        rank += 2
      } else {
        rank = -1

        break
      }
    }

    if (rank >= 0) {
      found.push({ name, rank: rank * 100 + parts.length })
    }
  }

  return found
    .sort((a, b) => a.rank - b.rank || a.name.localeCompare(b.name))
    .slice(0, KIT_MOST_ICONS)
    .map(({ name }) => ({ name, svg: iconSvg(set.nodes[name]) }))
}

function refused(error: string): KitAnswer {
  return { ok: false, error }
}

function readBody(bytes: Uint8Array): null | Record<string, unknown> {
  if (bytes.byteLength > KIT_MAX_BODY) {
    return null
  }

  try {
    const value = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes)) as unknown

    return value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : null
  } catch {
    return null
  }
}

function onlyField(body: Record<string, unknown>, name: string): boolean {
  const keys = Object.keys(body)

  return keys.length === 1 && keys[0] === name
}

/** One of the kit's services: a QR drawing for a text, icons for words; nothing for an empty one. */
export async function answerKit(verb: string, bytes: Uint8Array, icons: () => IconSet | null = loadIconSet): Promise<KitAnswer> {
  const body = readBody(bytes)

  if (verb === 'kit.qr') {
    if (!body || !onlyField(body, 'text') || typeof body.text !== 'string') {
      return refused('kit.qr takes { text }, a text of at most 1000 characters.')
    }

    if (body.text.length > KIT_MOST_QR_TEXT) {
      return refused(`A QR code holds at most ${KIT_MOST_QR_TEXT} characters.`)
    }

    if (body.text.trim() === '') {
      return { ok: true, value: { svg: null } }
    }

    try {
      const svg = await QRCode.toString(body.text, { type: 'svg', errorCorrectionLevel: 'M', margin: 1 })

      return { ok: true, value: { svg } }
    } catch {
      return refused('That text is too long for a QR code.')
    }
  }

  if (verb === 'kit.icons') {
    if (!body || !onlyField(body, 'words') || typeof body.words !== 'string' || body.words.length > KIT_MOST_WORDS) {
      return refused(`kit.icons takes { words }, a text of at most ${KIT_MOST_WORDS} characters.`)
    }

    const set = icons()

    return { ok: true, value: { icons: set ? findIcons(set, body.words) : [] } }
  }

  return refused('The kit has no such service.')
}

// ---------------------------------------------------------------------------
// Files the Owner picks or saves (brief 172)
// ---------------------------------------------------------------------------

export const FILES_VERBS = ['files.pick', 'files.save'] as const
/**
 * A file is at most this, both ways (review 176, S3): the manifest has no place to ask for more (the design's
 * `reach.files` holds only `pick` and `save`), so one flat limit; as base64 it is far under the door's 25 MB body.
 */
export const FILES_MOST_BYTES = 5 * 1024 * 1024
/** The door's cap on a `files.save` body (the box's DOOR_MAX_SAVE_BODY, the design's 25 MB). */
export const FILES_MAX_SAVE_BODY = 25 * 1024 * 1024
/** How soon after the Owner released his press in the box the call must come for it to open the app's file window. */
export const FILES_PRESS_MS = 2000
export const FILES_MOST_KINDS = 10
const FILE_KIND_RE = /^[a-z0-9]{1,10}$/
// One flat character class, never a repeated group: a group repeated over 24 MB overflows the regex engine's stack.
const BASE64_RE = /^[A-Za-z0-9+/]*={0,2}$/
const MOST_NAME = 80
/** A name is cut to this before anything else is done with it (review 176, S1). */
const MOST_NAME_READ = 255
/**
 * The endings a saved file may have (review 176, B2). The design's `reach.files` names no kinds, so every plugin with
 * `save` has this one short list; any other ending gets `.txt` added, so a plugin never saves a file that runs. No `svg`:
 * a saved drawing runs script when a browser opens it, and no plugin of the first set saves one (review 176, round 2).
 */
export const FILES_SAVE_ENDINGS = ['csv', 'txt', 'json', 'png', 'jpg', 'jpeg', 'webp'] as const

/** Every refusal of the files, in words that name nothing the plugin wrote. */
export const FILES_SAY = {
  noReach: 'This plugin did not ask to reach your files that way.',
  draft: 'A draft cannot open or save files; it can once it is installed.',
  noPress: "A file window opens only on your own press in the plugin's tab.",
  agent: "An Agent's action cannot open or save files.",
  busy: 'A file window is already open.',
  tooBig: `A file is at most ${FILES_MOST_BYTES / (1024 * 1024)} MB here.`,
  notAFile: 'That is not a file Joyfillia can open.',
  pickShape: 'files.pick takes { kinds }: a list of at most 10 file endings such as "csv".',
  saveShape: 'files.save takes { name, bytes }: a file name and its bytes.',
  failed: 'Joyfillia could not open or save that file.'
} as const

export function isFilesVerb(verb: string): boolean {
  return (FILES_VERBS as readonly string[]).includes(verb)
}

/** What the box knows when a plugin asks for the app's file window; never anything the request says. */
export interface FilesAsk {
  verb: string
  /** The plugin's `reach.files`, from its installed manifest. */
  reach: readonly string[]
  draft: boolean
  /**
   * When the Owner released a fresh press in this box that no call has spent yet, as the main process saw the input
   * reach the guest; null for none.
   */
  releasedAt: null | number
  now: number
  /** The app's window that holds the box is shown, not minimised, and in front. */
  windowShown: boolean
  /** The box took an Agent's action and has not answered it yet. */
  actionsOpen: boolean
  /** A file window this box asked for is open now. */
  dialogOpen: boolean
}

/** Why this call may not open the app's file window now, or null when it may. */
export function filesRefusal(ask: FilesAsk): null | string {
  const wanted = ask.verb === 'files.save' ? 'save' : 'pick'

  if (!isFilesVerb(ask.verb) || !ask.reach.includes(wanted)) {
    return FILES_SAY.noReach
  }

  if (ask.draft) {
    return FILES_SAY.draft
  }

  if (ask.actionsOpen) {
    return FILES_SAY.agent
  }

  if (ask.dialogOpen) {
    return FILES_SAY.busy
  }

  const pressed = ask.releasedAt !== null && ask.releasedAt <= ask.now && ask.now - ask.releasedAt <= FILES_PRESS_MS

  return pressed && ask.windowShown ? null : FILES_SAY.noPress
}

/** The app's own file windows, opened by the box over its window. Each gives the path the Owner chose, or null. */
export interface FileDialogs {
  /**
   * Called once the body's shape is right and before any window: the box waits here for the Owner to let go of his
   * press and judges again; a sentence refuses the call, null opens the window.
   */
  ready?: () => Promise<null | string>
  pick: (kinds: string[]) => Promise<null | string>
  /** `ending` is the one kind the window's filter offers, so the system adds no other. */
  save: (name: string, ending: string) => Promise<null | string>
}

const WINDOWS_DEVICE_NAME = /^(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$)$/i
// Every control (Cc) and format (Cf) character: a right-to-left mark among them would make `fdp.exe` read `exe.pdf`.
const UNSEEN = /[\p{Cc}\p{Cf}]/gu

/**
 * The name the app's save window offers, from the one the plugin suggests (review 176, B2), and its one ending. Cut to
 * 255 characters first; every control and format character taken out; no folder; no character Windows refuses; no
 * device name, with or without spaces, dots or an ending; the ending one of FILES_SAVE_ENDINGS, or `.txt` added.
 */
export function saveName(given: string): { name: string; ending: string } {
  const last = (given.slice(0, MOST_NAME_READ).replace(UNSEEN, '').split(/[\\/]/).pop() ?? '')
    .replace(/[<>:"|?*]/g, '-')
    .replace(/^[-.\s]+|[.\s]+$/g, '')

  let plain = last === '' ? 'file' : last

  if (WINDOWS_DEVICE_NAME.test(plain.split('.')[0].replace(/[\s.]+$/, ''))) {
    plain = 'file-' + plain
  }

  const dot = plain.lastIndexOf('.')
  const asked = dot > 0 ? plain.slice(dot + 1).toLowerCase() : ''
  const known = (FILES_SAVE_ENDINGS as readonly string[]).includes(asked)
  const ending = known ? asked : 'txt'
  const tail = known ? plain.slice(dot) : '.txt'
  const stem = known ? plain.slice(0, dot) : plain

  return { name: stem.slice(0, MOST_NAME - tail.length) + tail, ending }
}

function readFilesBody(bytes: Uint8Array, cap: number): null | Record<string, unknown> {
  if (bytes.byteLength > cap) {
    return null
  }

  try {
    const value = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes)) as unknown

    return value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : null
  } catch {
    return null
  }
}

async function readPicked(file: string): Promise<KitAnswer> {
  // A FIFO or a device would hold the read open: only a plain file is opened, and its size is read before and after.
  const before = await fs.promises.stat(file)

  if (!before.isFile()) {
    return refused(FILES_SAY.notAFile)
  }

  if (before.size > FILES_MOST_BYTES) {
    return refused(FILES_SAY.tooBig)
  }

  const handle = await fs.promises.open(file, 'r')

  try {
    const opened = await handle.stat()

    if (!opened.isFile()) {
      return refused(FILES_SAY.notAFile)
    }

    const buffer = Buffer.alloc(FILES_MOST_BYTES + 1)
    let total = 0

    for (;;) {
      const { bytesRead } = await handle.read(buffer, total, buffer.length - total, null)

      if (bytesRead === 0) {
        break
      }

      total += bytesRead

      if (total > FILES_MOST_BYTES) {
        return refused(FILES_SAY.tooBig)
      }
    }

    return { ok: true, value: { bytes: buffer.subarray(0, total).toString('base64') } }
  } finally {
    await handle.close()
  }
}

/**
 * A plugin's `files.pick` or `files.save`, once the box has found it may (`filesRefusal`). The shape is checked
 * before any window opens. A pick answers only the bytes of the file the Owner picked (never its name, path or
 * folder), or null when he closed the window; a save writes the bytes where he chose and answers only whether it did.
 */
export async function answerFiles(verb: string, bytes: Uint8Array, dialogs: FileDialogs): Promise<KitAnswer> {
  if (verb === 'files.pick') {
    const body = readFilesBody(bytes, KIT_MAX_BODY)
    const kinds = body?.kinds

    if (
      !body ||
      !onlyField(body, 'kinds') ||
      !Array.isArray(kinds) ||
      kinds.length > FILES_MOST_KINDS ||
      !kinds.every(kind => typeof kind === 'string' && FILE_KIND_RE.test(kind))
    ) {
      return refused(FILES_SAY.pickShape)
    }

    const refusal = dialogs.ready ? await dialogs.ready() : null

    if (refusal) {
      return refused(refusal)
    }

    try {
      const picked = await dialogs.pick(kinds as string[])

      return picked === null ? { ok: true, value: { bytes: null } } : await readPicked(picked)
    } catch {
      return refused(FILES_SAY.failed)
    }
  }

  if (verb === 'files.save') {
    const body = readFilesBody(bytes, FILES_MAX_SAVE_BODY)
    const keys = body ? Object.keys(body).sort() : []

    if (
      !body ||
      keys.length !== 2 ||
      keys[0] !== 'bytes' ||
      keys[1] !== 'name' ||
      typeof body.name !== 'string' ||
      typeof body.bytes !== 'string' ||
      body.bytes.length % 4 !== 0 ||
      !BASE64_RE.test(body.bytes)
    ) {
      return refused(FILES_SAY.saveShape)
    }

    const data = Buffer.from(body.bytes, 'base64')

    if (data.byteLength > FILES_MOST_BYTES) {
      return refused(FILES_SAY.tooBig)
    }

    const refusal = dialogs.ready ? await dialogs.ready() : null

    if (refusal) {
      return refused(refusal)
    }

    try {
      const offered = saveName(body.name)
      const chosen = await dialogs.save(offered.name, offered.ending)

      if (chosen === null) {
        return { ok: true, value: { saved: false } }
      }

      await fs.promises.writeFile(chosen, data)

      return { ok: true, value: { saved: true } }
    } catch {
      return refused(FILES_SAY.failed)
    }
  }

  return refused('The kit has no such service.')
}
