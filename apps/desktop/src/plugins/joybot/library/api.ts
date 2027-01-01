// Calls to the Library in JoyBot's web API (joybot-engine/addon/joybot/dashboard/plugin_api.py),
// and the one place its snake_case shapes become the shapes the screens use.
import { call, LONG_WAIT_MS } from '../brain/api'

export const KINDS = ['skill', 'starter-kit', 'design-pack', 'guided', 'prompt'] as const
export type Kind = (typeof KINDS)[number]

export interface LibraryItem {
  id: string
  kind: Kind
  name: string
  /** What it does, in one sentence. */
  line: string
  /** Files it writes, as the item has them. */
  adds: string[]
  /** Ids of the skills it also adds. */
  skills: string[]
  prompts: { name: string; words: string }[]
  /** Guided Sessions only. */
  steps: string[]
  instruction: null | string
}

interface WireItem {
  id: string
  kind: Kind
  name: string
  line: string
  adds: string[]
  skills: string[]
  prompts: { name: string; words: string }[]
  steps?: string[]
  instruction?: null | string
}

/** What adding did, for the Owner: what was written, what was left because he has it, what was kept. */
export interface Added {
  itemId: string
  copied: string[]
  /** Files left alone because something of that name is there already. */
  skipped: string[]
  skills: string[]
  prompts: string[]
  /** The design pack this one replaced. */
  replaced: null | string
  /** Files of the design pack before it left in place. */
  kept: string[]
  /** Those of `kept` that were there before that pack. */
  yours: string[]
  /** Those of `kept` that nobody changed and that could not be deleted. */
  stuck: string[]
  /** Where what is left of the replaced pack's skill is, when it could not be deleted whole. */
  left: null | string
  already: boolean
  /** Whether the folder's history was started for it, with a first save. */
  history: boolean
}

interface WireAdded {
  item_id: string
  copied?: string[]
  skipped?: string[]
  skills?: string[]
  prompts?: string[]
  replaced?: null | string
  kept?: string[]
  yours?: string[]
  stuck?: string[]
  left?: null | string
  already?: boolean
  history?: boolean
}

/** Whether the Agents' trust lists could be written again; `failed` is a Member that could not be updated. */
export interface Trust {
  changed: string[]
  failed: { agent: string; reason: string }[]
}

/** Why no Agent uses an added item's skill, or that its saved prompt is gone. The add-on decides (`library_state.py`, `WHYS`); each has its words. */
export const WHYS = [
  'no-folder',
  'gone',
  'changed',
  'unreadable',
  'others',
  'neighbour',
  'not-added',
  'no-members',
  'no-history',
  'inside-history',
  'prompt-gone'
] as const
export type Why = (typeof WHYS)[number]

/** What is so about one added item: who uses its skill, or why nobody does. */
export interface ItemState {
  /** The Agents that use its skill from their next conversation; none for an item that has no skill. */
  usedBy: readonly string[]
  why: null | Why
  /** What is in the way, a few of them, as it can be shown; `more` counts the rest. */
  names: readonly string[]
  more: number
  /** The item's own skill folder in the Workspace's folder; null when it has none of its own. */
  skill: null | string
  /** The fingerprint of its skill when that was changed: what a yes to remove it must bring back. */
  seen: null | string
}

export interface AddResult {
  added: Added
  trust: Trust
  state?: ItemState | null
}

const NO_TRUST: Trust = { changed: [], failed: [] }

const texts = (value: unknown): string[] => (Array.isArray(value) ? value.filter(one => typeof one === 'string') : [])

/** One item's state as the add-on told it. A reason this version has no words for is never taken for "used". */
export function toState(wire: unknown): ItemState | null {
  if (typeof wire !== 'object' || wire === null) {
    return null
  }

  const { used_by, why, names, more, skill, seen } = wire as Record<string, unknown>

  return {
    usedBy: texts(used_by),
    why: why === null ? null : (WHYS.find(known => known === why) ?? 'unreadable'),
    names: texts(names),
    more: typeof more === 'number' && more > 0 ? more : 0,
    skill: typeof skill === 'string' ? skill : null,
    seen: typeof seen === 'string' ? seen : null
  }
}

const toItem = (wire: WireItem): LibraryItem => ({
  id: wire.id,
  kind: wire.kind,
  name: wire.name,
  line: wire.line,
  adds: wire.adds ?? [],
  skills: wire.skills ?? [],
  prompts: wire.prompts ?? [],
  steps: wire.steps ?? [],
  instruction: wire.instruction ?? null
})

const toAdded = (wire: WireAdded): Added => ({
  itemId: wire.item_id,
  copied: wire.copied ?? [],
  skipped: wire.skipped ?? [],
  skills: wire.skills ?? [],
  prompts: wire.prompts ?? [],
  replaced: wire.replaced ?? null,
  kept: wire.kept ?? [],
  yours: wire.yours ?? [],
  stuck: wire.stuck ?? [],
  left: wire.left ?? null,
  already: wire.already === true,
  history: wire.history === true
})

/** The add-on's own sentence from a refused call (404, 409 or 422), else null. The desktop bridge
 *  reports a failed call as an Error whose message ends `<status>: {"detail":"…"}`. */
export function sentenceOf(error: unknown, status: 404 | 409 | 422): null | string {
  return textIn(error, status, 'detail')
}

function textIn(error: unknown, status: number, field: 'asks' | 'detail' | 'seen'): null | string {
  const message = error instanceof Error ? error.message : ''
  const body = new RegExp(`(?:^|\\s)${status}: (\\{.*\\})\\s*$`, 's').exec(message)?.[1]

  if (!body) {
    return null
  }

  try {
    const found: unknown = (JSON.parse(body) as Partial<Record<typeof field, unknown>>)[field]

    return typeof found === 'string' && found ? found : null
  } catch {
    return null
  }
}

/** What a guided Session shows and sends (stage 4, phase 8). `instruction` is the shelf's text as the app sends it (`asSent`). */
export interface Guided {
  id: string
  name: string
  line: string
  steps: string[]
  instruction: string
}

// What the engine's app and the engine do to a first message (review 191, finding 10), each a reason the
// words sent would not be the words shown. `GuidedSession.test.tsx` models the app's steps line by line.
const ATTACHMENT_LINE = /^@[a-z][a-z0-9-]*:[^\n]*\n?/i // lib/chat-runtime.ts:328
const COMMAND = /^\/[^\s/]*(?:\s|$)/ // packages/shared/src/slash.ts:11
const PASTE_MARKS = /\^\[\[|\[20[01]~|0[01]~|~\[\[e$/ // lib/composer-input-sanitize.ts:8-13
const REFERENCE = /(?<![\w/])@(?:diff|staged)\b|(?<![\w/])@[a-zA-Z][a-zA-Z0-9_-]*:\S/ // the engine's agent/context_references.py:101-108

/**
 * An instruction as the engine's app sends it as a first message: with the spaces at its ends trimmed
 * (`requestComposerSubmit`, app/chat/composer/focus.ts:611), every other character as it is. Null when
 * what would reach the Agent is not that: a `/word` at its start is run as a command
 * (app/session/hooks/use-prompt-actions/index.ts:702), paste markers are taken out
 * (lib/composer-input-sanitize.ts:68), and an `@file:`, `@url:`, `@terminal:`, `@diff`… is replaced by
 * what it names (submit.ts:260 and the engine). Such an instruction is not offered, so "Show the exact
 * instruction" always shows exactly what is sent. A rule that cannot tell refuses.
 */
export function asSent(instruction: string): null | string {
  const trimmed = instruction.trim()
  let head = trimmed

  for (let next = head.replace(ATTACHMENT_LINE, ''); next !== head; next = head.replace(ATTACHMENT_LINE, '')) {
    head = next
  }

  if (!trimmed || COMMAND.test(head.trimStart()) || trimmed.includes('\u001b') || PASTE_MARKS.test(trimmed) || REFERENCE.test(trimmed)) {
    return null
  }

  return trimmed
}

/** The guided parts of an item, only when it is plainly a guided Session: its kind, at least one step,
 *  and an instruction of words the app sends as they are shown (`asSent`). Anything else gives null,
 *  and nothing guided is shown or sent. */
export function guidedOf(item: LibraryItem): Guided | null {
  const { steps } = item
  const instruction = typeof item.instruction === 'string' ? asSent(item.instruction) : null

  if (item.kind !== 'guided' || instruction === null) {
    return null
  }

  if (!Array.isArray(steps) || steps.length === 0 || !steps.every(step => typeof step === 'string')) {
    return null
  }

  return { id: item.id, name: item.name, line: item.line, steps, instruction }
}

/** Adding a second design pack is asked about first: the add-on answers 409 with the question. `seen`: the fingerprint
 *  of the first pack's skill when it was changed, which the yes brings back. */
export class AsksToReplace extends Error {
  constructor(
    question: string,
    readonly seen: null | string = null
  ) {
    super(question)
  }
}

/** The item brings a skill and the folder keeps no history: the add-on starts one, with a first save of the person's
 *  files, only on a yes to a question that says so (`AddQuestion`). */
export class AsksForHistory extends Error {}

/** The question of a failed "add", or null when it failed for another reason. */
export function questionOf(error: unknown): AsksForHistory | AsksToReplace | null {
  const question = sentenceOf(error, 409)

  if (!question) {
    return null
  }

  return textIn(error, 409, 'asks') === 'history'
    ? new AsksForHistory(question)
    : new AsksToReplace(question, textIn(error, 409, 'seen'))
}

/** What the person said yes to before an item is added: `replace` is true, or the fingerprint its question brought. */
export interface Yes {
  replace: boolean | string
  firstSave: boolean
}

export const NO_YES: Yes = { replace: false, firstSave: false }

/** One question before an item is added. `yes`: what a yes to it sends, with every yes said before it. */
export interface Question {
  about: 'history' | 'replace'
  sentence: string
  yes: Yes
}

/** What an "add" that was asked with `said` must ask next, or null when it failed for another reason. */
export function nextQuestion(error: unknown, said: Yes): null | Question {
  if (error instanceof AsksForHistory) {
    return { about: 'history', sentence: error.message, yes: { ...said, firstSave: true } }
  }

  return error instanceof AsksToReplace
    ? { about: 'replace', sentence: error.message, yes: { ...said, replace: error.seen ?? true } }
    : null
}

/** How those yeses are sent. A first save of a large folder takes longer than another call. */
export const yesTo = ({ replace, firstSave }: Yes) => ({
  body: {
    ...(replace ? { replace: true, ...(typeof replace === 'string' ? { seen: replace } : {}) } : {}),
    ...(firstSave ? { first_save: true } : {})
  },
  wait: firstSave ? { timeoutMs: LONG_WAIT_MS } : {}
})

/** The skill to remove was changed since its question was drawn: nothing was removed, and it is asked again. */
export class AsksAgain extends Error {}

export interface Shelf {
  items: LibraryItem[]
  added: string[]
  states: Record<string, ItemState | undefined>
  /** Why the Workspace's folder keeps no history; null when it does, or when no Workspace is asked for. */
  history: 'inside-history' | 'no-history' | null
}

export const libraryApi = {
  /** The whole shelf, the ids of what is added to that Workspace, and what is so about each of them. */
  async shelf(workspaceId: null | number): Promise<Shelf> {
    const path = workspaceId === null ? '/library' : `/library?workspace_id=${workspaceId}`
    const wire = await call<{ items: WireItem[]; added?: string[]; states?: Record<string, unknown>; history?: unknown }>(path)
    const states: Shelf['states'] = {}

    for (const [id, told] of Object.entries(wire.states ?? {})) {
      const state = toState(told)

      if (state) {
        states[id] = state
      }
    }

    const history = wire.history === 'no-history' || wire.history === 'inside-history' ? wire.history : null

    return { items: wire.items.map(toItem), added: wire.added ?? [], states, history }
  },
  /** Throws `AsksToReplace` (the question as its message) for a second design pack until asked with `replace`, and
   *  `AsksForHistory` for a skill in a folder that keeps no history until asked with `firstSave`. */
  async add(workspaceId: number, itemId: string, replace: boolean | string = false, firstSave = false): Promise<AddResult> {
    const { body, wait } = yesTo({ replace, firstSave })

    try {
      const wire = await call<{ added: WireAdded; trust?: Trust; state?: unknown }>('/library/add', {
        method: 'POST',
        body: { workspace_id: workspaceId, item_id: itemId, ...body },
        ...wait
      })

      return { added: toAdded(wire.added), trust: wire.trust ?? NO_TRUST, state: toState(wire.state) }
    } catch (error) {
      throw questionOf(error) ?? error
    }
  },
  /** `seen`: the fingerprint of a changed skill, from the state its question was drawn from. Throws `AsksAgain`
   *  when the skill is not what the question showed. `left`: where what could not be deleted is. */
  async remove(workspaceId: number, itemId: string, seen: null | string = null): Promise<Trust & { left?: string }> {
    try {
      const wire = await call<{ trust?: Trust; left?: unknown }>('/library/remove', {
        method: 'POST',
        body: { workspace_id: workspaceId, item_id: itemId, ...(seen ? { seen } : {}) }
      })

      return { ...(wire.trust ?? NO_TRUST), ...(typeof wire.left === 'string' ? { left: wire.left } : {}) }
    } catch (error) {
      const changed = sentenceOf(error, 409)

      throw changed ? new AsksAgain(changed) : error
    }
  }
}
