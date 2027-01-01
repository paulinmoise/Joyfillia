// Calls to the store's doors in JoyBot's web API (`/online/store`, joybot-engine/addon/joybot/shelf.py),
// and the one place their snake_case shapes become the shapes the screens use. The add-on has already
// read every word of the store failing closed; this file reads its answer again the same way, so a
// card, a page or a look that is not plainly what the add-on gives is left out or refused, never guessed.
// Every word is handed on as text: the screens show it as text, never as HTML.
import { call } from '../brain/api'
import { type Look, parseLook, plain } from '../plugins/sheetApi'

import { type AddResult, type LibraryItem, questionOf, sentenceOf, yesTo } from './api'

export const STORE_KINDS = ['plugin', 'starter-kit', 'design-pack', 'guided-session', 'prompt'] as const
export type StoreKind = (typeof STORE_KINDS)[number]

export type Price = { kind: 'free' } | { kind: 'maker_site'; url: string; host: string }

export interface StoreCard {
  id: string
  makerId: string
  kind: StoreKind
  name: string
  line: string
  reaches: string[]
  price: Price
}

export interface StorePage extends StoreCard {
  makerName: string
  sha256: string
  versions: number[]
}

export interface StoreMaker {
  id: string
  name: string
  about: string
  items: StoreCard[]
  leftOut: number
}

/** What the Owner looks at before saying yes: the install sheet's look for a plugin (null when it
 *  cannot be read: nothing can then be installed), what a Library item adds for anything else. */
export type StoreLook =
  | { kind: 'plugin'; item: StorePage; look: Look | null }
  | { kind: Exclude<StoreKind, 'plugin'>; item: StorePage; staged: string; adds: LibraryItem; follows: Followed[] }

/** A file an Agent reads as instructions, whole, as text (a skill's files): shown before the press (review 133). */
export interface Followed {
  path: string
  text: string
}

/** A refusal in the add-on's own words, with the key check's findings when there are any. */
export interface Refusal {
  sentence: string
  findings: { path: string; line: number; sentence: string }[]
}

const ID = /^[A-Za-z0-9_-]{1,64}$/
const SHA256 = /^[0-9a-f]{64}$/
const TOKEN = /^[0-9a-f]{32}$/

const LIBRARY_KIND: Record<Exclude<StoreKind, 'plugin'>, LibraryItem['kind']> = {
  'starter-kit': 'starter-kit',
  'design-pack': 'design-pack',
  'guided-session': 'guided',
  prompt: 'prompt'
}

const LONGEST = { name: 80, line: 200, reach: 80, about: 500, url: 300, host: 253, path: 400, sentence: 300 } as const

type Raw = Record<string, unknown>

const isObject = (value: unknown): value is Raw => typeof value === 'object' && value !== null && !Array.isArray(value)

/** Text of at most `longest` characters, cleaned as the sheet cleans it; null when it is not text or is empty. */
function words(value: unknown, longest: number, empty = false): null | string {
  if (typeof value !== 'string' || value.length > longest) {
    return null
  }

  const shown = plain(value, longest)

  return shown || empty ? shown : null
}

function price(raw: unknown): null | Price {
  if (!isObject(raw)) {
    return null
  }

  if (raw.kind === 'free') {
    return { kind: 'free' }
  }

  const url =
    typeof raw.url === 'string' && raw.url.length <= LONGEST.url && raw.url.startsWith('https://') ? raw.url : null

  const host = words(raw.host, LONGEST.host)

  return raw.kind === 'maker_site' && url && host ? { kind: 'maker_site', url, host } : null
}

function card(raw: unknown): null | StoreCard {
  if (!isObject(raw) || raw.checked !== true || typeof raw.id !== 'string' || !ID.test(raw.id)) {
    return null
  }

  if (
    typeof raw.maker_id !== 'string' ||
    !ID.test(raw.maker_id) ||
    !(STORE_KINDS as readonly unknown[]).includes(raw.kind)
  ) {
    return null
  }

  const name = words(raw.name, LONGEST.name)
  const line = words(raw.line, LONGEST.line)
  const shownPrice = price(raw.price)

  const reaches =
    Array.isArray(raw.reaches) && raw.reaches.length <= 20
      ? raw.reaches.map(reach => words(reach, LONGEST.reach))
      : null

  if (!name || !line || !shownPrice || !reaches || reaches.some(reach => reach === null)) {
    return null
  }

  return {
    id: raw.id,
    makerId: raw.maker_id,
    kind: raw.kind as StoreKind,
    name,
    line,
    reaches: reaches as string[],
    price: shownPrice
  }
}

function cards(raw: unknown): { items: StoreCard[]; leftOut: number } {
  const listed = Array.isArray(raw) ? raw : []
  const items = listed.map(card).filter((one): one is StoreCard => one !== null)

  return { items, leftOut: listed.length - items.length }
}

/** An item's page, or null when it is not plainly one. */
export function parsePage(raw: unknown): null | StorePage {
  const shown = card(raw)

  if (
    !shown ||
    !isObject(raw) ||
    typeof raw.sha256 !== 'string' ||
    !SHA256.test(raw.sha256) ||
    !Array.isArray(raw.versions)
  ) {
    return null
  }

  const makerName = words(raw.maker_name, LONGEST.name)

  const versions = raw.versions.map(one =>
    isObject(one) && Number.isInteger(one.version) && (one.version as number) >= 1 ? (one.version as number) : null
  )

  if (!makerName || versions.length === 0 || versions.some(one => one === null)) {
    return null
  }

  return { ...shown, makerName, sha256: raw.sha256, versions: versions as number[] }
}

function libraryItem(raw: unknown, kind: LibraryItem['kind']): LibraryItem | null {
  if (!isObject(raw) || raw.kind !== kind || typeof raw.id !== 'string') {
    return null
  }

  const list = (value: unknown) =>
    Array.isArray(value) && value.every(one => typeof one === 'string') ? (value as string[]) : null

  const adds = list(raw.adds)
  const skills = list(raw.skills)
  const steps = raw.steps === undefined ? [] : list(raw.steps)

  const prompts =
    Array.isArray(raw.prompts) &&
    raw.prompts.every(one => isObject(one) && typeof one.name === 'string' && typeof one.words === 'string')
      ? (raw.prompts as { name: string; words: string }[])
      : null

  const name = typeof raw.name === 'string' ? raw.name : null
  const line = typeof raw.line === 'string' ? raw.line : null

  if (!adds || !skills || !steps || !prompts || name === null || line === null) {
    return null
  }

  return {
    id: raw.id,
    kind,
    name,
    line,
    adds,
    skills,
    prompts,
    steps,
    instruction: typeof raw.instruction === 'string' ? raw.instruction : null
  }
}

// Control characters and the marks that turn text round or hide it, as the sheet takes them out (`sheetApi.ts`),
// but line breaks and tabs kept: a whole text an Agent will follow is shown with its lines.
const HIDDEN: readonly (readonly [number, number])[] = [
  [0x0000, 0x0008],
  [0x000b, 0x001f],
  [0x007f, 0x009f],
  [0x00ad, 0x00ad],
  [0x200b, 0x200f],
  [0x2028, 0x202e],
  [0x2060, 0x206f],
  [0xfeff, 0xfeff]
]

const hidden = (character: string) => {
  const code = character.codePointAt(0) ?? 0

  return HIDDEN.some(([low, high]) => code >= low && code <= high)
}

/** A whole text, with nothing that hides or turns its letters, and its lines kept. */
export const whole = (text: string): string =>
  Array.from(text)
    .filter(character => !hidden(character))
    .join('')

function followed(raw: unknown): Followed | null {
  const path = isObject(raw) ? words(raw.path, LONGEST.path) : null

  return isObject(raw) && path && typeof raw.text === 'string' ? { path, text: whole(raw.text) } : null
}

/** What `/online/store/look` answered, or null when it is not plainly a look. */
export function parseStoreLook(raw: unknown): null | StoreLook {
  if (!isObject(raw)) {
    return null
  }

  const item = parsePage(raw.item)

  if (!item || raw.kind !== item.kind) {
    return null
  }

  if (item.kind === 'plugin') {
    return { kind: 'plugin', item, look: parseLook(raw.look) }
  }

  const adds = libraryItem(raw.adds, LIBRARY_KIND[item.kind])
  const follows = Array.isArray(raw.follows) ? raw.follows.map(followed) : null

  if (!follows || follows.some(one => one === null)) {
    return null
  }

  return adds && typeof raw.staged === 'string' && TOKEN.test(raw.staged)
    ? {
        kind: item.kind,
        item,
        staged: raw.staged,
        adds: { ...adds, instruction: adds.instruction === null ? null : whole(adds.instruction) },
        follows: follows as Followed[]
      }
    : null
}

/** The add-on's own words from a refused call (422 or 404), with the key check's findings; null for any other failure. */
export function refusalOf(error: unknown): null | Refusal {
  const simple = sentenceOf(error, 422) ?? sentenceOf(error, 404)

  if (simple) {
    return { sentence: simple, findings: [] }
  }

  const message = error instanceof Error ? error.message : ''
  const body = /(?:^|\s)422: (\{.*\})\s*$/s.exec(message)?.[1]

  try {
    const detail: unknown = body ? (JSON.parse(body) as { detail?: unknown }).detail : null
    const sentence = isObject(detail) ? words(detail.message, LONGEST.sentence) : null

    if (!isObject(detail) || !sentence || !Array.isArray(detail.findings)) {
      return null
    }

    const findings = detail.findings.flatMap(one => {
      const path = isObject(one) ? words(one.path, LONGEST.path) : null
      const said = isObject(one) ? words(one.sentence, LONGEST.sentence) : null

      return isObject(one) && path && said && Number.isInteger(one.line)
        ? [{ path, line: one.line as number, sentence: said }]
        : []
    })

    return { sentence, findings }
  } catch {
    return null
  }
}

export const storeApi = {
  async items(query: string, kind: null | StoreKind): Promise<{ items: StoreCard[]; leftOut: number }> {
    const asked = new URLSearchParams()

    if (query.trim()) {
      asked.set('q', query.trim().slice(0, 100))
    }

    if (kind) {
      asked.set('kind', kind)
    }

    const wire = await call<{ items?: unknown; left_out?: unknown }>(
      `/online/store/items${asked.size ? `?${asked}` : ''}`
    )

    const shown = cards(wire?.items)

    return {
      items: shown.items,
      leftOut: shown.leftOut + (Number.isInteger(wire?.left_out) ? (wire.left_out as number) : 0)
    }
  },
  async item(id: string): Promise<null | StorePage> {
    return ID.test(id) ? parsePage(await call<unknown>(`/online/store/items/${id}`)) : null
  },
  async maker(id: string): Promise<null | StoreMaker> {
    if (!ID.test(id)) {
      return null
    }

    const wire = await call<unknown>(`/online/store/makers/${id}`)
    const name = isObject(wire) ? words(wire.name, LONGEST.name) : null
    const about = isObject(wire) ? words(wire.about, LONGEST.about, true) : null

    if (!isObject(wire) || wire.id !== id || !name || about === null) {
      return null
    }

    const shown = cards(wire.items)

    return {
      id,
      name,
      about,
      items: shown.items,
      leftOut: shown.leftOut + (Number.isInteger(wire.left_out) ? (wire.left_out as number) : 0)
    }
  },
  /** Report it: the item's id and the Owner's reason, nothing else. */
  async report(id: string, reason: string): Promise<void> {
    await call('/online/store/report', { method: 'POST', body: { item_id: id, reason } })
  },
  async look(id: string): Promise<null | StoreLook> {
    return parseStoreLook(await call<unknown>('/online/store/look', { method: 'POST', body: { item_id: id } }))
  },
  /** The Owner's press "Add to" a Workspace for a Library item he looked at. Throws the two questions of
   *  `libraryApi.add`, until asked with their yes. */
  async add(staged: string, workspaceId: number, replace: boolean | string = false, firstSave = false): Promise<AddResult> {
    const { body, wait } = yesTo({ replace, firstSave })

    try {
      const wire = await call<{ added?: Raw; trust?: AddResult['trust'] }>('/online/store/add', {
        method: 'POST',
        body: { staged, workspace_id: workspaceId, ...body },
        ...wait
      })

      const added = isObject(wire?.added) ? wire.added : {}

      const strings = (value: unknown) =>
        Array.isArray(value) ? value.filter((one): one is string => typeof one === 'string') : []

      return {
        added: {
          itemId: typeof added.item_id === 'string' ? added.item_id : '',
          copied: strings(added.copied),
          skipped: strings(added.skipped),
          skills: strings(added.skills),
          prompts: strings(added.prompts),
          replaced: typeof added.replaced === 'string' ? added.replaced : null,
          kept: strings(added.kept),
          yours: strings(added.yours),
          stuck: strings(added.stuck),
          left: typeof added.left === 'string' ? added.left : null,
          already: added.already === true,
          history: added.history === true
        },
        trust: wire?.trust ?? { changed: [], failed: [] }
      }
    } catch (error) {
      throw questionOf(error) ?? error
    }
  }
}
