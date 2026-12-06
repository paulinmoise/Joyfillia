// Calls to the AI accounts part of JoyBot's web API (joybot-engine/addon/joybot/dashboard/plugin_api.py):
// the vendors' programs on this computer, and which Agent thinks on a plan and which on a key.
import { call, withQuery } from '../brain/api'
import { askToLoosen, type LoosenAnswer, loosened } from '../loosen'

/** One vendor's program as it is on this computer. */
export interface Program {
  installed: boolean
  version: string
  /** Null when the program could not be asked. */
  signedIn: boolean | null
  /** Switched off by the Owner for the whole Company. */
  off: boolean
  /** Hand-offs to it that were started today. */
  handoffsToday: number
}

/** The ChatGPT plan, which a whole Agent can think on through its program. */
export interface ChatPlan extends Program {
  /** 'waiting': the program's sign-in page is open in the Owner's browser. */
  signingIn: 'failed' | 'none' | 'waiting'
  /** The Agents that think on it, by id. */
  agents: string[]
  runsToday: number
  runsByAgent: Record<string, number>
}

export type ThinksOn = 'key' | 'plan'

export interface Thinking {
  on: ThinksOn
  model: string
  /** The engine's name for where the model is reached. */
  provider: string
}

export interface Plans {
  chat: ChatPlan
  /** The Claude plan, which is only handed single Tasks. */
  claude: Program
  /** How each Agent thinks, by its id. */
  agents: Record<string, Thinking>
  newAgents: ThinksOn
}

interface WireProgram {
  installed: boolean
  version: string
  signed_in: boolean | null
  off: boolean
  handoffs_today: number
}

interface WirePlans {
  codex: WireProgram & {
    signing_in: ChatPlan['signingIn']
    agents: string[]
    runs_today: number
    runs_by_agent: Record<string, number>
  }
  claude: WireProgram
  agents: Record<string, Thinking>
  new_agents: ThinksOn
}

const toProgram = (wire: WireProgram): Program => ({
  installed: wire.installed,
  version: wire.version,
  signedIn: wire.signed_in,
  off: wire.off,
  handoffsToday: wire.handoffs_today
})

/** A model provider the Company has a key for. The key itself is never sent to the screens. */
export interface KeyProvider {
  id: string
  name: string
  /** Whether its provider still knows the key; 'unchecked' when it could not be asked. */
  state: 'ok' | 'refused' | 'unchecked'
  /** The Agents that think on it, by id. */
  agents: string[]
  /** Dollars today, priced calls only. */
  spentToday: number
}

/** A provider a key can be added for, with the name the engine reads its key from. */
export interface KnownProvider {
  id: string
  name: string
  keyName: string
}

export interface ModelKeys {
  providers: KeyProvider[]
  known: KnownProvider[]
}

interface WireKeys {
  providers: (Omit<KeyProvider, 'spentToday'> & { spent_today: number })[]
  known: { id: string; name: string; key_name: string }[]
}

export const plansApi = {
  /** `fresh` asks each provider again about its key. */
  async keys(todayFrom: string, fresh = false): Promise<ModelKeys> {
    const wire = await call<WireKeys>(withQuery('/keys', { today_from: todayFrom, fresh: fresh ? 'true' : undefined }))

    return {
      providers: wire.providers.map(({ spent_today, ...provider }) => ({ ...provider, spentToday: spent_today })),
      known: wire.known.map(known => ({ id: known.id, name: known.name, keyName: known.key_name }))
    }
  },

  /** Asks the provider whether it knows a key that was typed, before it is kept. */
  async checkKey(provider: string, key: string): Promise<'ok' | 'refused' | 'unchecked'> {
    return (await call<{ result: 'ok' | 'refused' | 'unchecked' }>('/keys/check', { method: 'POST', body: { provider, key } })).result
  },

  /** `todayFrom` is local midnight as a UTC time. `fresh` asks the programs again and not from memory. */
  async plans(todayFrom: string, fresh = false): Promise<Plans> {
    const wire = await call<WirePlans>(withQuery('/plans', { today_from: todayFrom, fresh: fresh ? 'true' : undefined }))

    return {
      chat: {
        ...toProgram(wire.codex),
        signingIn: wire.codex.signing_in,
        agents: wire.codex.agents,
        runsToday: wire.codex.runs_today,
        runsByAgent: wire.codex.runs_by_agent
      },
      claude: toProgram(wire.claude),
      agents: wire.agents,
      newAgents: wire.new_agents
    }
  },

  /** Starts the program's own sign-in: its page opens in the Owner's browser. */
  async signIn(): Promise<void> {
    await call('/plans/codex/sign-in', { method: 'POST' })
  },

  async cancelSignIn(): Promise<void> {
    await call('/plans/codex/sign-in/cancel', { method: 'POST' })
  },

  /** Signs out of the plan's program and removes Joyfillia's own folder for it. */
  async takeOut(): Promise<void> {
    await call('/plans/codex/take-out', { method: 'POST' })
  },

  async switchOff(program: 'claude' | 'codex', off: boolean): Promise<void> {
    await call(`/plans/${program}/off`, { method: 'PUT', body: { off } })
  },

  /** Takes effect with the Agent's next Session. JOYBOT: brief 304, slice 4. On the plan an Agent is asked nothing inside
   *  its folder: "plan" is asked of main (loosen.ts), which may ask the person first; "key" is written here. Resolves
   *  with main's answer ('kept': the person said no); rejects when nothing could be changed, or a level moved
   *  meanwhile (`NotLoosened`, with main's answer). */
  async setThinks(agentId: string, on: ThinksOn): Promise<LoosenAnswer> {
    if (on === 'plan') {
      return loosened(askToLoosen({ kind: 'thinks', agentId }))
    }

    await call(`/agents/${encodeURIComponent(agentId)}/thinks`, { method: 'PUT', body: { on } })

    return 'changed'
  },

  /** JOYBOT: brief 304, slice 4. New Agents on the plan is asked of main, as an Agent onto the plan is. */
  async setNewAgents(on: ThinksOn): Promise<LoosenAnswer> {
    if (on === 'plan') {
      return loosened(askToLoosen({ kind: 'new-agents' }))
    }

    await call('/plans/new-agents', { method: 'PUT', body: { on } })

    return 'changed'
  },

  /** JOYBOT: brief 304, slice 4. A team's workers onto the plan as its lead starts it: one ask, one question at most. */
  async putTeamOnPlan(lead: string, agentIds: string[]): Promise<LoosenAnswer> {
    return loosened(askToLoosen({ kind: 'team', lead, agentIds }))
  }
}
