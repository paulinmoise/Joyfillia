/**
 * Joyfillia's kit for plugins (docs/plan/stage-6-design.md, "The one door"; stage-6-plan.md, phase 3): the one
 * copy of `joyfillia.js`, which the box serves to every plugin at `/kit/joyfillia.js` (never copied into a
 * plugin, so a fix reaches every plugin at once and must stay backward-compatible), and the kit's two services,
 * `kit.qr` and `kit.icons`, answered here in the main process from the installed `qrcode` and `@tabler/icons`
 * (both MIT, read from their installed licence files on 23 November 2026).
 *
 * The box owns who is asking and the door's limits; this file only answers. Its two verbs are the only door
 * calls the main process reads: each body is at most KIT_MAX_BODY bytes and exactly its shape, or refused.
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
    // Stage 6, phase 8a: asks Joyfillia to show "Pay the maker". It takes nothing and tells the plugin nothing of the answer.
    checkout: () => door('checkout', {}).then(() => undefined),
    kit: Object.freeze({
      qr: text => door('kit.qr', { text }).then(answer => answer.svg),
      icons: words => door('kit.icons', { words }).then(answer => answer.icons)
    })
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
