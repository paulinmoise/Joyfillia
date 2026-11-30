// The name an Agent goes by, from what the engine lists of its profile (`profiles.list`). No imports: the app's
// screens (agents.ts) and its main process (the Approval window, brief 282) both read it, so the rule has one owner.

/** What the engine lists of one profile, as far as its name goes. */
export interface NamedProfile {
  name: string
  display_name?: string | null
  ui_meta?: Record<string, unknown> | null
}

const text = (value: unknown) => (typeof value === 'string' ? value.trim() : '')
const record = (value: unknown): Record<string, unknown> => (value && typeof value === 'object' ? (value as Record<string, unknown>) : {})

/** An Agent nobody named goes by its id, written as a name: "frank" as "Frank". The engine tells the Agent the same
 *  (`member` in joybot-engine/addon/joybot/staff.py). */
export function nameFromId(id: string): string {
  return id.replace(/\b\w/g, letter => letter.toUpperCase())
}

/** The name the Owner gave the Agent in JoyBot, else the engine's display name, else its id written as a name. */
export function agentName(row: NamedProfile): string {
  return text(record(record(row.ui_meta).joybot).name) || text(row.display_name) || nameFromId(row.name)
}
