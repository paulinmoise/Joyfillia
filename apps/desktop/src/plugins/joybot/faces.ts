// Brief 282, slice 6a. The face each Agent wears: one rule, read by the app's screens (agents.ts) and by main's
// Approval window (electron/approval-door.ts), so the window shows the mascot the app shows. No imports but the mascot
// names and the Chief of Staff's id, so the main process can read it, as it reads agentName.ts.
import { CHIEF_OF_STAFF_ID } from './agentName'
import { MASCOT_NAMES, type MascotName } from './ui/mascots/names'

/** The Chief of Staff's and the Helper's drawings are never handed out by default. */
const ASSIGNABLE: readonly MascotName[] = MASCOT_NAMES.filter(name => name !== 'stella' && name !== 'helper')

/** Whether `value` is one of the eight drawings, by its exact name. */
export function isMascot(value: unknown): value is MascotName {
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

const record = (value: unknown): Record<string, unknown> => (value && typeof value === 'object' ? (value as Record<string, unknown>) : {})

/** The face Agent `id` wears, given the engine's list of Agents (`profiles.list`): what the Owner saved for each
 *  (`ui_meta.joybot.mascot`), no two alike (`assignFaces`). An Agent the list does not hold wears its stable default. */
export function faceInList(id: string, profiles: unknown): MascotName {
  const rows = Array.isArray(profiles) ? profiles : []

  const agents = rows.filter(row => typeof record(row).name === 'string')
    .map(row => ({ id: record(row).name as string, saved: record(record(record(row).ui_meta).joybot).mascot }))

  return assignFaces(agents)[id] ?? (id === CHIEF_OF_STAFF_ID ? 'stella' : mascotFor(id))
}
