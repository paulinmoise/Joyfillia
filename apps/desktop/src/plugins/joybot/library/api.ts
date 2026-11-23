// Calls to the Library in JoyBot's web API (joybot-engine/addon/joybot/dashboard/plugin_api.py),
// and the one place its snake_case shapes become the shapes the screens use.
import { call } from '../brain/api'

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
  /** Files of the replaced pack left in place. */
  kept: string[]
  already: boolean
}

interface WireAdded {
  item_id: string
  copied?: string[]
  skipped?: string[]
  skills?: string[]
  prompts?: string[]
  replaced?: null | string
  kept?: string[]
  already?: boolean
}

/** Whether the Agents' trust lists could be written again; `failed` is a Member that could not be updated. */
export interface Trust {
  changed: string[]
  failed: { agent: string; reason: string }[]
}

export interface AddResult {
  added: Added
  trust: Trust
}

const NO_TRUST: Trust = { changed: [], failed: [] }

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
  already: wire.already === true
})

/** The add-on's own sentence from a refused call (404, 409 or 422), else null. The desktop bridge
 *  reports a failed call as an Error whose message ends `<status>: {"detail":"…"}`. */
export function sentenceOf(error: unknown, status: 404 | 409 | 422): null | string {
  const message = error instanceof Error ? error.message : ''
  const body = new RegExp(`(?:^|\\s)${status}: (\\{.*\\})\\s*$`, 's').exec(message)?.[1]

  if (!body) {
    return null
  }

  try {
    const detail: unknown = (JSON.parse(body) as { detail?: unknown }).detail

    return typeof detail === 'string' && detail ? detail : null
  } catch {
    return null
  }
}

/** What a guided Session shows and sends (stage 4, phase 8). `instruction` is the shelf's text unchanged. */
export interface Guided {
  id: string
  name: string
  line: string
  steps: string[]
  instruction: string
}

/** The guided parts of an item, only when it is plainly a guided Session: its kind, at least one step,
 *  and an instruction of words. Anything else gives null, and nothing guided is shown or sent. */
export function guidedOf(item: LibraryItem): Guided | null {
  const { instruction, steps } = item

  if (item.kind !== 'guided' || typeof instruction !== 'string' || !instruction.trim()) {
    return null
  }

  if (!Array.isArray(steps) || steps.length === 0 || !steps.every(step => typeof step === 'string')) {
    return null
  }

  return { id: item.id, name: item.name, line: item.line, steps, instruction }
}

/** Adding a second design pack is asked about first: the add-on answers 409 with the question. */
export class AsksToReplace extends Error {}

export const libraryApi = {
  /** The whole shelf, and the ids of what is added to that Workspace. */
  async shelf(workspaceId: null | number): Promise<{ items: LibraryItem[]; added: string[] }> {
    const path = workspaceId === null ? '/library' : `/library?workspace_id=${workspaceId}`
    const wire = await call<{ items: WireItem[]; added?: string[] }>(path)

    return { items: wire.items.map(toItem), added: wire.added ?? [] }
  },
  /** Throws `AsksToReplace` (the question as its message) for a second design pack until asked with `replace`. */
  async add(workspaceId: number, itemId: string, replace = false): Promise<AddResult> {
    try {
      const wire = await call<{ added: WireAdded; trust?: Trust }>('/library/add', {
        method: 'POST',
        body: { workspace_id: workspaceId, item_id: itemId, ...(replace ? { replace: true } : {}) }
      })

      return { added: toAdded(wire.added), trust: wire.trust ?? NO_TRUST }
    } catch (error) {
      const question = sentenceOf(error, 409)

      if (question) {
        throw new AsksToReplace(question)
      }

      throw error
    }
  },
  async remove(workspaceId: number, itemId: string): Promise<Trust> {
    const wire = await call<{ trust?: Trust }>('/library/remove', {
      method: 'POST',
      body: { workspace_id: workspaceId, item_id: itemId }
    })

    return wire.trust ?? NO_TRUST
  }
}
