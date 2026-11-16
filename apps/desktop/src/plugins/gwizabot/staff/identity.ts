// Telling an Agent who it is: its name, its role, whose Company it works in. The engine
// builds the text and says whether it may be written; this hands it to Hermes.
import type { Soul } from './api'

export interface IdentityDeps {
  /** What the Agent is to be told, from GwizaBot's web API. */
  soul: (agentId: string) => Promise<Soul>
  /** Asks the Agent's standing conversations to take up new instructions on their next turn. */
  refresh: (agentId: string) => Promise<boolean>
  /** Writes the text as the Agent's own. False when the engine did not take it. */
  write: (agentId: string, text: string) => Promise<boolean>
}

/** 'owners-own': the Agent's text is the Owner's writing and was left as it is. */
export type Told = 'already' | 'failed' | 'owners-own' | 'told'

/** Gives one Agent the text about itself. Never throws.
 *
 *  A standing conversation keeps the instructions it started with until it is asked to
 *  rebuild them, so that is asked first and the text written second: if either step fails,
 *  nothing is half-done and the whole can be tried again. */
export async function tellAgent(agentId: string, deps: IdentityDeps): Promise<Told> {
  try {
    const soul = await deps.soul(agentId)

    if (!soul.replace) {
      return 'owners-own'
    }

    if (soul.current) {
      return 'already'
    }

    return (await deps.refresh(agentId)) && (await deps.write(agentId, soul.text)) ? 'told' : 'failed'
  } catch {
    return 'failed'
  }
}

/** Tells every one of those Agents, and reports each by its id. One failing does not stop the rest. */
export async function tellEveryAgent(agentIds: string[], deps: IdentityDeps): Promise<Record<string, Told>> {
  const told = await Promise.all(agentIds.map(agentId => tellAgent(agentId, deps)))

  return Object.fromEntries(agentIds.map((agentId, index) => [agentId, told[index]]))
}
