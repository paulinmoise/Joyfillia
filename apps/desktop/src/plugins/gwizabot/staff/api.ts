// Calls to the web API for the Company's names and what each Agent is told about itself
// (gwizabot-engine/addon/gwizabot/dashboard/plugin_api.py).
import { call } from '../brain/api'

export interface Company {
  name: string
  /** The Owner's own name. */
  owner: string
  /** Where the Agents email the Owner. */
  ownerEmail: string
}

/** What an Agent is to be told about itself, and whether it may be written. */
export interface Soul {
  text: string
  /** False when the text the Agent has now is the Owner's own writing. */
  replace: boolean
  /** True when the Agent already has exactly this text. */
  current: boolean
}

interface WireCompany {
  name: string
  owner: string
  owner_email: string
}

const toCompany = (wire: WireCompany): Company => ({ name: wire.name, owner: wire.owner, ownerEmail: wire.owner_email })

export const staffApi = {
  async company(): Promise<Company> {
    return toCompany((await call<{ company: WireCompany }>('/company')).company)
  },

  /** Changes the names that are given. The engine refuses a bad one in words and then keeps none. */
  async setCompany(change: Partial<Company>): Promise<Company> {
    const body = {
      ...(change.name === undefined ? {} : { name: change.name }),
      ...(change.owner === undefined ? {} : { owner: change.owner }),
      ...(change.ownerEmail === undefined ? {} : { owner_email: change.ownerEmail })
    }

    return toCompany((await call<{ company: WireCompany }>('/company', { method: 'PUT', body })).company)
  },

  /** The text for an Agent about to be hired, so it has it before its first message. */
  async soulFor(name: string, role: string): Promise<string> {
    return (await call<{ text: string }>('/staff/soul', { method: 'POST', body: { name, role } })).text
  },

  soul(agentId: string): Promise<Soul> {
    return call<Soul>(`/staff/${encodeURIComponent(agentId)}/soul`)
  },

  /** Whether the Owner has been through the first run. A Company in use before it existed counts as through it. */
  async setup(): Promise<boolean> {
    return (await call<{ done?: boolean }>('/setup')).done === true
  },

  async setSetupDone(done: boolean): Promise<boolean> {
    return (await call<{ done?: boolean }>('/setup', { method: 'PUT', body: { done } })).done === true
  }
}
