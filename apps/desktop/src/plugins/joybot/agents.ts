// Turns what the engine knows about a profile into what JoyBot shows as an
// Agent. Pure functions only: no engine calls, no clock, no React.
import { t } from './i18n'
import type { Look } from './looks'
import { MASCOT_NAMES, type MascotName } from './ui/mascots/names'

/** A background worker counts as alive while its last report is younger than this.
 *  The engine's workers report at least every 60 s; 150 s bridges one missed report. */
export const WORKING_WINDOW_MS = 150_000

export type AgentState = 'working' | 'needs-owner' | 'idle'

/** One profile as `hermes.ts` hands it over, already converted to milliseconds. */
export interface ProfileRow {
  name: string
  display_name?: string | null
  ui_meta?: Record<string, unknown> | null
  /** When it last did anything, in milliseconds since 1970. Only feeds the "2h" label. */
  lastActiveAt?: number | null
  /** When a background worker of this Agent last reported in, in milliseconds since 1970. */
  workerActiveAt?: number | null
  /** One of its conversations is mid-reply right now. */
  busy?: boolean
  lastMessagePreview?: string | null
  chatSessionId?: string | null
}

export interface JoyAgent {
  /** The profile name. Used to address the Agent; never shown. */
  id: string
  name: string
  /** Empty when none is set. */
  role: string
  mascot: MascotName
  workspace: string | null
  /** One short line; empty when nothing is known. */
  status: string
  state: AgentState
  /** 'now', '52m', '2h', '3d', or empty. */
  lastActive: string
  chatSessionId: string | null
  /** Set only while hiring this Agent broke off half-way: it exists and is not ready. It
   *  carries the Workspace it was meant for, so the hire can be finished. */
  hiring?: { workspaceId: null | number }
}

/** The engine's first profile, which JoyBot presents as the Chief of Staff. */
export const CHIEF_OF_STAFF_ID = 'default'

/** Where the roster plugin keeps a profile's title and folder. */
const ROSTER_KEY = 'hermes-bots'
/** Where JoyBot keeps an Agent's mascot. Its Workspaces are in the Brain's register. */
const JOYBOT_KEY = 'joybot'

/** The Chief of Staff's and the Helper's drawings are never handed out by default. */
const ASSIGNABLE: readonly MascotName[] = MASCOT_NAMES.filter(name => name !== 'stella' && name !== 'helper')

const MINUTE = 60_000
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR

const STATE_ORDER: Record<AgentState, number> = { 'needs-owner': 0, working: 1, idle: 2 }

function record(value: unknown): Record<string, unknown> {
  return value && typeof value === 'object' ? (value as Record<string, unknown>) : {}
}

function text(value: unknown): string {
  return typeof value === 'string' ? value.trim() : ''
}

function isMascot(value: unknown): value is MascotName {
  return typeof value === 'string' && (MASCOT_NAMES as readonly string[]).includes(value)
}

/** A stable default mascot for an Agent that has none saved, when nothing is known of the other
 *  Agents. An Agent named like one of the characters wears that character. */
export function mascotFor(id: string): MascotName {
  const own = ASSIGNABLE.find(name => name === id.trim().toLowerCase())

  if (own) {
    return own
  }

  let sum = 0

  for (const char of id) {
    sum += char.codePointAt(0) ?? 0
  }

  return ASSIGNABLE[sum % ASSIGNABLE.length]
}

/**
 * One character for each Agent, no two alike while there are characters left. What the Owner chose
 * is kept; where two Agents were given the same one, the first by id keeps it. An Agent with none
 * gets its stable default if that is free, else the first character nobody wears. Only when there
 * are more Agents than characters do two share one.
 */
export function assignFaces(agents: readonly { id: string; saved?: unknown }[]): Record<string, MascotName> {
  const faces: Record<string, MascotName> = {}
  const worn = new Set<MascotName>()
  const sorted = [...agents].sort((a, b) => a.id.localeCompare(b.id))
  const later: string[] = []

  const wear = (id: string, face: MascotName) => {
    faces[id] = face
    worn.add(face)
  }

  if (sorted.some(agent => agent.id === CHIEF_OF_STAFF_ID && !isMascot(agent.saved))) {
    wear(CHIEF_OF_STAFF_ID, 'stella')
  }

  for (const { id, saved } of sorted) {
    if (faces[id]) {
      continue
    }

    if (isMascot(saved) && !worn.has(saved)) {
      wear(id, saved)
    } else {
      later.push(id)
    }
  }

  // Those named like a character first, so that nobody else is given their own one.
  for (const id of [...later.filter(id => mascotFor(id) === id.toLowerCase()), ...later.filter(id => mascotFor(id) !== id.toLowerCase())]) {
    const wanted = mascotFor(id)
    const free = ASSIGNABLE.find(name => !worn.has(name)) ?? MASCOT_NAMES.find(name => !worn.has(name))

    wear(id, worn.has(wanted) ? (free ?? wanted) : wanted)
  }

  return faces
}

/** The characters the Agents on this PC wear now, as `assignFaces` gave them. */
let faces: Record<string, MascotName> = {}

/** Called by the one place that knows every Agent, whenever the list changes. */
export function setFaces(next: Record<string, MascotName>): void {
  faces = next
}

/** The one mascot an Agent wears on every screen: the one it was given among all the Agents, so
 *  that no two wear the same. Before the Agents are known, `saved` (what the Owner chose) or a
 *  stable default. */
export function faceOf(id: string, saved?: unknown): MascotName {
  if (faces[id]) {
    return faces[id]
  }

  if (isMascot(saved)) {
    return saved
  }

  return id === CHIEF_OF_STAFF_ID ? 'stella' : mascotFor(id)
}

/** The colour a Workspace's badge borrows: that of its first Agent in name order, so it stays put
 *  as states change. None while the Workspace has no Agent. */
export function workspaceTint(agents: Pick<JoyAgent, 'mascot' | 'name'>[]): MascotName | undefined {
  return [...agents].sort((a, b) => a.name.localeCompare(b.name))[0]?.mascot
}

/** The longest name an Agent can be given. */
export const NAME_MAX = 40

/** What the Owner typed and picked for an Agent, checked. The name may be in any script. */
export function checkedLook(typed: { name: string; mascot: unknown }): { name: string; mascot: MascotName } | { refused: string } {
  const refusals = t.shell.look.refused
  const name = typed.name.trim()

  if (!name) {
    return { refused: refusals.noName }
  }

  if (/[\r\n]/.test(name)) {
    return { refused: refusals.oneLine }
  }

  if ([...name].length > NAME_MAX) {
    return { refused: refusals.tooLong(NAME_MAX) }
  }

  return isMascot(typed.mascot) ? { name, mascot: typed.mascot } : { refused: refusals.noMascot }
}

/** The longest role an Agent can be given: one sentence. */
export const ROLE_MAX = 200

/** The role the Owner typed for an Agent, checked. It may be left empty. */
export function checkedRole(typed: string): string | { refused: string } {
  const refusals = t.shell.look.refused
  const role = typed.trim()

  if (/[\r\n]/.test(role)) {
    return { refused: refusals.roleOneLine }
  }

  return [...role].length > ROLE_MAX ? { refused: refusals.roleTooLong(ROLE_MAX) } : role
}

/** The look in an Agent's own record: only a real name and a real character count. */
export function lookFrom(uiMeta: unknown): Look {
  const own = ownRecord(uiMeta)
  const name = text(own.name)

  return { ...(name ? { name } : {}), ...(isMascot(own.mascot) ? { mascot: own.mascot } : {}) }
}

/** What JoyBot keeps about an Agent in the Agent's own record: the look the Owner gave it. */
export function ownRecord(uiMeta: unknown): Record<string, unknown> {
  return record(record(uiMeta)[JOYBOT_KEY])
}

export function relativeAge(lastActiveAt: number | null | undefined, now: number): string {
  if (lastActiveAt == null || lastActiveAt > now) {
    return ''
  }

  const age = now - lastActiveAt

  if (age < MINUTE) {
    return 'now'
  }

  if (age < HOUR) {
    return `${Math.floor(age / MINUTE)}m`
  }

  if (age < DAY) {
    return `${Math.floor(age / HOUR)}h`
  }

  return `${Math.floor(age / DAY)}d`
}

/** An Agent nobody named goes by its id, written as a name: "frank" as "Frank". The engine tells
 *  the Agent the same (`member` in joybot-engine/addon/joybot/staff.py). */
function asName(id: string): string {
  return id.replace(/\b\w/g, letter => letter.toUpperCase())
}

export function toAgent(row: ProfileRow, ctx: { now: number; waiting: ReadonlySet<string> }): JoyAgent {
  const meta = record(row.ui_meta)
  const roster = record(meta[ROSTER_KEY])
  const own = record(meta[JOYBOT_KEY])
  const lastActiveAt = row.lastActiveAt ?? null
  const workerActiveAt = row.workerActiveAt ?? null
  // A reply that ended a minute ago is finished work: only a reply in progress or a live worker counts.
  const working = row.busy === true || (workerActiveAt !== null && ctx.now - workerActiveAt < WORKING_WINDOW_MS)

  return {
    id: row.name,
    // The name and role the Owner gave it in JoyBot come first; older ones are kept as fallbacks.
    name: text(own.name) || text(row.display_name) || asName(row.name),
    role: text(own.role) || text(roster.title),
    mascot: faceOf(row.name, own.mascot),
    // Set by `placeInWorkspaces` from the Brain's register, the one record of who is where.
    workspace: null,
    status: text(row.lastMessagePreview).split('\n')[0].trim(),
    state: ctx.waiting.has(row.name) ? 'needs-owner' : working ? 'working' : 'idle',
    lastActive: relativeAge(lastActiveAt, ctx.now),
    chatSessionId: row.chatSessionId ?? null,
    ...(own.finished === false ? { hiring: { workspaceId: meantFor(own.hiring) } } : {})
  }
}

/** The Workspace a half-hired Agent was meant for, from its own record. */
function meantFor(hiring: unknown): null | number {
  const workspaceId = record(hiring).workspaceId

  return typeof workspaceId === 'number' ? workspaceId : null
}

/** Puts each Agent under the first listed Workspace it is a Member of (the list comes oldest
 *  first), or under none. The Chief of Staff belongs to the whole Company and is never moved. */
export function placeInWorkspaces(agents: JoyAgent[], workspaces: { name: string; memberIds: string[] }[]): JoyAgent[] {
  return agents.map(agent => {
    if (agent.id === CHIEF_OF_STAFF_ID) {
      return agent
    }

    return { ...agent, workspace: workspaces.find(workspace => workspace.memberIds.includes(agent.id))?.name ?? null }
  })
}

/** Agents with no Workspace first, then Workspaces by name. Inside a group:
 *  whoever needs the Owner, then whoever is working, then by name. */
export function groupByWorkspace(agents: JoyAgent[]): { workspace: string | null; agents: JoyAgent[] }[] {
  const groups = new Map<string | null, JoyAgent[]>()

  for (const agent of agents) {
    const members = groups.get(agent.workspace)

    if (members) {
      members.push(agent)
    } else {
      groups.set(agent.workspace, [agent])
    }
  }

  return [...groups.entries()]
    .sort(([a], [b]) => (a === null ? -1 : b === null ? 1 : a.localeCompare(b)))
    .map(([workspace, members]) => ({
      workspace,
      agents: members.sort((a, b) => STATE_ORDER[a.state] - STATE_ORDER[b.state] || a.name.localeCompare(b.name))
    }))
}

/** The Company's first Agent is its Chief of Staff: it belongs to no single Workspace, and
 *  takes the given name and role until the Owner chooses others. Its mascot is Stella unless
 *  the Owner picked another (`faceOf`). */
export function asChiefOfStaff(agent: JoyAgent, labels: { name: string; role: string }): JoyAgent {
  return {
    ...agent,
    name: [agent.id, asName(agent.id)].includes(agent.name) ? labels.name : agent.name,
    role: agent.role || labels.role,
    workspace: null
  }
}

/** Who wears each character, by the Agent's name: for the picker, which does not offer a character twice.
 *  `except` is the Agent whose character is being chosen. */
export function wornBy(agents: readonly Pick<JoyAgent, 'id' | 'mascot' | 'name'>[], except?: string): Partial<Record<MascotName, string>> {
  return Object.fromEntries(agents.filter(agent => agent.id !== except).map(agent => [agent.mascot, agent.name]))
}
