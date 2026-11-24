// Published links, through the add-on's doors under `/online/links` (phase 10). The screens never call
// the online service: `publish.py` packs and checks the files, holds the pack, and sends exactly it.
import { call } from '../brain/api'

/** One finding of the key check, as the add-on shows it: never the value. */
export interface Finding {
  id: string
  path: string
  inside: string
  /** 0 when the finding is about the whole file. */
  line: number
  kind: string
  waivable: boolean
  sentence: string
}

/** What the check door answers: what was packed and what stands in the way. */
export interface Checked {
  check: string
  ok: boolean
  files: number
  size: number
  leftOut: string[]
  names: string[]
  findings: Finding[]
  /** Why it cannot be sent, in the add-on's words, or ''. */
  sentence: string
}

export interface Link {
  id: string
  title: string
  url: string
  files: number
  size: number
  /** The Workspace it was published from, as kept on this computer; null when not known. */
  workspaceId: null | number
}

export interface Links {
  links: Link[]
  /** Free's limit of published links; null on Pro. */
  publishedLimit: null | number
}

const text = (value: unknown): string => (typeof value === 'string' ? value : '')
const count = (value: unknown): number => (typeof value === 'number' && Number.isFinite(value) && value >= 0 ? value : 0)
const texts = (value: unknown): string[] => (Array.isArray(value) ? value.filter((one): one is string => typeof one === 'string') : [])

function toFinding(wire: Record<string, unknown>): Finding {
  return {
    id: text(wire.id),
    path: text(wire.path),
    inside: text(wire.inside),
    line: count(wire.line),
    kind: text(wire.kind),
    waivable: wire.waivable === true,
    sentence: text(wire.sentence)
  }
}

/** Reads the check door's answer. Anything not of its shape cannot be published: `ok` only when the add-on said so. */
export function toChecked(wire: Record<string, unknown>): Checked {
  const findings = Array.isArray(wire.findings)
    ? wire.findings.filter((one): one is Record<string, unknown> => typeof one === 'object' && one !== null).map(toFinding)
    : []

  const names = texts(wire.names)

  return {
    check: text(wire.check),
    ok: wire.ok === true && typeof wire.check === 'string' && findings.length === 0 && names.length === 0,
    files: count(wire.files),
    size: count(wire.size),
    leftOut: texts(wire.left_out),
    names,
    findings,
    sentence: text(wire.sentence)
  }
}

export function toLink(wire: Record<string, unknown>): Link {
  return {
    id: text(wire.id),
    title: text(wire.title),
    url: text(wire.url),
    files: count(wire.files),
    size: count(wire.size),
    workspaceId: typeof wire.workspace_id === 'number' ? wire.workspace_id : null
  }
}

const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null

// Live links (phase 11), through the add-on's doors under `/online/live`: `live.py` passes a visitor only
// to the one program on the one loopback port named here, and decides every refusal.

/** What a live link on a port would show, as the add-on read it from this computer, and a password made up. */
export interface LiveTarget {
  /** "localhost:5173". */
  address: string
  port: number
  /** The program listening there, by name ("node"). */
  program: string
  /** That program's full path, shown beside its name. */
  path: string
  password: string
}

/** A live link running from this computer. */
export interface LiveLink {
  id: string
  url: string
  /** Seconds since 1970, UTC. */
  endsAt: number
  hours: number
  title: string
  address: string
  port: number
  program: string
  path: string
  /** '' when the Owner opened it; the Agent's name when an Agent did. */
  by: string
  /** '' when it was not opened from this screen's engine: it is never written down. */
  password: string
}

export const LIVE_HOURS = [1, 2, 4, 8] as const

export function toLiveTarget(wire: Record<string, unknown>): LiveTarget {
  return { address: text(wire.address), port: count(wire.port), program: text(wire.program), path: text(wire.path), password: text(wire.password) }
}

export function toLiveLink(wire: Record<string, unknown>): LiveLink {
  return {
    id: text(wire.id),
    url: text(wire.url),
    endsAt: count(wire.ends_at),
    hours: count(wire.hours),
    title: text(wire.title),
    address: text(wire.address),
    port: count(wire.port),
    program: text(wire.program),
    path: text(wire.path),
    by: text(wire.by),
    password: text(wire.password)
  }
}

export const shareApi = {
  /** Packs and checks the files; nothing is let through. */
  async check(workspaceId: number, chosen: null | string[]): Promise<Checked> {
    const body: Record<string, unknown> = { workspace_id: workspaceId }

    if (chosen) {
      body.chosen = chosen
    }

    return toChecked(await call<Record<string, unknown>>('/online/links/check', { method: 'POST', body, timeoutMs: 60_000 }))
  },

  /** The same files checked again, keeping what that check let through, and with `waive` one more finding:
   *  the add-on takes one per call, and only one that check showed. */
  async checkAgain(check: string, waive?: string): Promise<Checked> {
    const body: Record<string, unknown> = waive === undefined ? { check } : { check, waive }

    return toChecked(await call<Record<string, unknown>>('/online/links/check/again', { method: 'POST', body, timeoutMs: 60_000 }))
  },

  async publish(check: string, title: string): Promise<Link> {
    const answer = await call<{ link?: unknown }>('/online/links/publish', { method: 'POST', body: { check, title }, timeoutMs: 120_000 })

    return toLink(isRecord(answer.link) ? answer.link : {})
  },

  async update(linkId: string, check: string): Promise<Link> {
    const answer = await call<{ link?: unknown }>(`/online/links/${encodeURIComponent(linkId)}`, {
      method: 'PUT',
      body: { check },
      timeoutMs: 120_000
    })

    return toLink(isRecord(answer.link) ? answer.link : {})
  },

  async takeDown(linkId: string): Promise<void> {
    await call(`/online/links/${encodeURIComponent(linkId)}`, { method: 'DELETE' })
  },

  async links(): Promise<Links> {
    const answer = await call<{ links?: unknown; published_limit?: unknown }>('/online/links')

    return {
      links: Array.isArray(answer.links) ? answer.links.filter(isRecord).map(toLink) : [],
      publishedLimit: typeof answer.published_limit === 'number' ? answer.published_limit : null
    }
  },

  async liveTarget(port: number): Promise<LiveTarget> {
    return toLiveTarget(await call<Record<string, unknown>>(`/online/live/target?port=${encodeURIComponent(String(port))}`))
  },

  async liveStart(fields: { port: number; program: string; path: string; hours: number; password: string; title?: string }): Promise<LiveLink> {
    const answer = await call<{ live?: unknown }>('/online/live/start', { method: 'POST', body: fields, timeoutMs: 60_000 })

    return toLiveLink(isRecord(answer.live) ? answer.live : {})
  },

  async liveStop(linkId: string): Promise<void> {
    await call(`/online/live/${encodeURIComponent(linkId)}/stop`, { method: 'POST' })
  },

  async liveRunning(): Promise<LiveLink[]> {
    const answer = await call<{ live?: unknown }>('/online/live')

    return Array.isArray(answer.live) ? answer.live.filter(isRecord).map(toLiveLink) : []
  }
}
