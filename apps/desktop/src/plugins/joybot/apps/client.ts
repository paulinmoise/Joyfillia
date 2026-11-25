// Connected apps (stage 5, phase 10b): the one place in the plugin that calls the apps doors
// (joybot-engine/addon/joybot/dashboard/apps_api.py) and the engine's own sign-in routes
// (`/api/mcp/servers/{name}/auth`, `/api/mcp/oauth/flows/{id}`). The rules are `apps.py`'s: which entry name an
// app gets, whether its address is taken, what an action does. Writing an app into an Agent's settings is the
// add-on's too (one save, `trust: untrusted` with it; review 207): this module carries the Owner's press to the
// doors, in order, takes back what a failed press wrote, and refuses an answer it cannot read.
// No token, header or key passes through here; an engine failure is never repeated in its own words.
import { call } from '../brain/api'
import type { EngineApi } from '../settings/keys'
import { shown } from '../settings/vault'

export const LEVELS = ['read', 'write', 'everything'] as const
export type Level = (typeof LEVELS)[number]

/** One action on the Owner's saved list. `shown` is its name as the add-on drew it (hidden signs by their code). */
export interface AppAction {
  tool: string
  shown: string
  readOnly: boolean
  reads: boolean
  /** `apps.py` says it spends: "asks" is never taken off it. */
  spends: boolean
  on: boolean
  asks: boolean
}

export interface ConnectedApp {
  entry: string
  kind: string
  name: string
  address: null | string
  level: Level
  askChanges: boolean
  agents: string[]
  actions: AppAction[]
  /** Per Agent allowed: signed in, not signed in, or cannot tell (null; Mail, which signs in through the Vault). */
  signedIn: Record<string, boolean | null>
  addedAt: string
  savedAt: string
}

/** One app of the engine's catalogue that can be added here. */
export interface CatalogApp {
  name: string
  description: string
  address: string
  signsIn: boolean
}

/** What an app offers now, in one Agent's settings. */
export interface OfferedTool {
  tool: string
  shown: string
  description: string
  readOnly: boolean
  reads: boolean
  spends: boolean
  /** On now, by `apps.py`: off when new or re-marked since the Owner's last save. */
  on: boolean
}

/** One call in "What was done". Never an argument: who, which action, when and how it went. */
export interface AppCall {
  tool: string
  shown: string
  agent: string
  at: string
  outcome: string
}

/** A sign-in begun: the address the engine gave, its host to show first, and the flow to watch. */
export interface SignIn {
  flowId: string
  url: string
  host: string
}

export type SignInState = 'waiting' | 'done' | 'failed'

/** A refused or failed call. `refusal` is the add-on's own sentence, or null when it gave none. */
export class AppsError extends Error {
  readonly refusal: null | string

  constructor(refusal: null | string, fallback = 'Connected apps did not answer') {
    super(refusal ?? fallback)
    this.name = 'AppsError'
    this.refusal = refusal
  }
}

let engineApi: EngineApi | null = null

/** Called once, from the plugin's `register`, with the engine's own bridge. */
export function bindAppsEngine(next: EngineApi | null): void {
  engineApi = next
}

function engine(): EngineApi {
  if (!engineApi) {
    throw new AppsError(null, "the engine's settings were used before the plugin had started")
  }

  return engineApi
}

const isText = (value: unknown): value is string => typeof value === 'string'
const isFlag = (value: unknown): value is boolean => typeof value === 'boolean'
const unreadable = () => new AppsError(null, "the answer about apps could not be read")
const record = (value: unknown) => (value && typeof value === 'object' ? (value as Record<string, unknown>) : {})

/** The add-on's sentence from a refused call (the bridge's message ends `<status>: {"detail":"…"}`), when it is
 *  one the screen may show. */
function refusalOf(error: unknown): null | string {
  const message = error instanceof Error ? error.message : ''
  const body = /(?:^|\s)(?:404|409|422|502|503): (\{.*\})\s*$/s.exec(message)?.[1]

  if (!body) {
    return null
  }

  try {
    const detail: unknown = (JSON.parse(body) as { detail?: unknown }).detail

    return isText(detail) && detail && shown(detail) === detail ? detail : null
  } catch {
    return null
  }
}

async function door<T>(path: string, opts?: { method: string; body?: Record<string, unknown> }): Promise<T> {
  try {
    return opts ? await call<T>(path, opts) : await call<T>(path)
  } catch (error) {
    throw new AppsError(refusalOf(error))
  }
}

/** One call to the engine's own routes, for one Agent. Its failure is never repeated in the engine's words. */
async function inEngine<T>(request: Parameters<EngineApi>[0]): Promise<T> {
  try {
    return await engine()<T>({ priority: 'foreground', ...request })
  } catch {
    throw new AppsError(null, "the engine did not take the change")
  }
}

function toApp(wire: unknown): ConnectedApp {
  const one = record(wire)
  const spending = one.spends
  const drawn = record(one.shown)
  const signed = record(one.signed_in)

  if (
    !isText(one.entry) ||
    !/^joybot_[a-z][a-z0-9]{0,19}_[1-9][0-9]{0,17}$/.test(one.entry) ||
    !isText(one.kind) ||
    !isText(one.name) ||
    !(one.address === null || isText(one.address)) ||
    !LEVELS.includes(one.level as Level) ||
    !isFlag(one.ask_changes) ||
    !Array.isArray(one.agents) ||
    !one.agents.every(isText) ||
    !Array.isArray(one.actions) ||
    !Array.isArray(spending) ||
    !spending.every(isText)
  ) {
    throw unreadable()
  }

  const actions = one.actions.map((item: unknown): AppAction => {
    const action = record(item)

    if (!isText(action.tool) || !isFlag(action.read_only) || !isFlag(action.reads) || !isFlag(action.on) || !isFlag(action.asks)) {
      throw unreadable()
    }

    const named = drawn[action.tool]

    return {
      tool: action.tool,
      shown: isText(named) ? named : shown(action.tool),
      readOnly: action.read_only,
      reads: action.reads,
      spends: spending.includes(action.tool),
      on: action.on,
      asks: action.asks
    }
  })

  const agents = [...(one.agents as string[])]

  return {
    entry: one.entry,
    kind: one.kind,
    name: one.name,
    address: one.address as null | string,
    level: one.level as Level,
    askChanges: one.ask_changes,
    agents,
    actions,
    signedIn: Object.fromEntries(agents.map(agent => [agent, isFlag(signed[agent]) ? (signed[agent] as boolean) : null])),
    addedAt: isText(one.added_at) ? one.added_at : '',
    savedAt: isText(one.saved_at) ? one.saved_at : ''
  }
}

/** An address the engine gave for a sign-in, parsed: only https, with no name or password in it. What is opened is
 *  this parsed address, the one whose host is shown, never the raw string. Null for anything else. */
export function httpsAddress(address: unknown): null | { href: string; host: string } {
  if (!isText(address)) {
    return null
  }

  try {
    const parsed = new URL(address)

    return parsed.protocol === 'https:' && parsed.hostname && !parsed.username && !parsed.password ? { href: parsed.href, host: parsed.host } : null
  } catch {
    return null
  }
}

/** The host of an https address; null otherwise. */
export const httpsHost = (address: unknown): null | string => httpsAddress(address)?.host ?? null

/** The add-on writes the app into one Agent's settings, whole, in one save, `trust: untrusted` with it
 *  (`apps_api.py`, `connect`); it takes back what it wrote when that fails. The address is the add-on's own. */
async function writeConnector(entry: string, agent: string, signsIn?: boolean): Promise<void> {
  await door(`/apps/${encodeURIComponent(entry)}/connectors`, { method: 'POST', body: signsIn === undefined ? { agent } : { agent, signs_in: signsIn } })
}

/** The add-on takes the app out of one Agent's settings. One already gone is fine. */
async function removeConnector(entry: string, agent: string): Promise<void> {
  await door(`/apps/${encodeURIComponent(entry)}/connectors/remove`, { method: 'POST', body: { agent } })
}

/** Whether an app connects through a connector in each Agent's settings. Mail runs inside Joyfillia (brief 186). */
const connects = (app: ConnectedApp) => app.kind !== 'mail' && app.address !== null

export interface Saved {
  name?: string
  level?: Level
  askChanges?: boolean
  agents?: string[]
  actions?: { tool: string; readOnly: boolean; on: boolean; asks: boolean }[]
}

export const appsApi = {
  async list(): Promise<ConnectedApp[]> {
    const answer = record(await door<unknown>('/apps'))

    if (!Array.isArray(answer.apps)) {
      throw unreadable()
    }

    return answer.apps.map(toApp)
  },

  async catalog(): Promise<CatalogApp[]> {
    const answer = record(await door<unknown>('/apps/catalog'))

    if (!Array.isArray(answer.entries)) {
      throw unreadable()
    }

    return answer.entries.map((item: unknown) => {
      const one = record(item)

      if (!isText(one.name) || !isText(one.description) || !isText(one.address) || !isFlag(one.signs_in)) {
        throw unreadable()
      }

      return { name: one.name, description: one.description, address: one.address, signsIn: one.signs_in }
    })
  },

  /** A new app at its address (typed, or the catalogue's), its connector written for each Agent allowed. When
   *  any write fails, what was written is taken back and the app removed, and the failure is thrown. */
  async add(added: { name: string; address: string; agents: string[]; signsIn: boolean }): Promise<ConnectedApp> {
    const body = { kind: 'address', name: added.name.trim(), address: added.address.trim(), agents: added.agents }
    const app = toApp(record(await door<unknown>('/apps', { method: 'POST', body })).app)
    const written: string[] = []

    try {
      for (const agent of app.agents) {
        written.push(agent)
        await writeConnector(app.entry, agent, added.signsIn)
      }
    } catch (error) {
      await Promise.allSettled(written.map(agent => removeConnector(app.entry, agent)))
      await door('/apps/' + encodeURIComponent(app.entry), { method: 'DELETE' }).catch(() => undefined)
      throw error
    }

    return app
  },

  /** The Owner's save of the dialog. The rules change first (a narrowing holds at once), then each Agent taken off
   *  loses the connector and each one newly allowed gets it (the add-on reads how it signs in). When a write fails,
   *  the connectors written by this save are taken back, the app is put back as it was (but for an Agent taken
   *  off, who stays off), and it throws. */
  async save(app: ConnectedApp, saved: Saved): Promise<ConnectedApp> {
    const body: Record<string, unknown> = {}

    if (saved.name !== undefined) {
      body.name = saved.name.trim()
    }

    if (saved.level !== undefined) {
      body.level = saved.level
    }

    if (saved.askChanges !== undefined) {
      body.ask_changes = saved.askChanges
    }

    if (saved.agents !== undefined) {
      body.agents = saved.agents
    }

    if (saved.actions !== undefined) {
      body.actions = saved.actions.map(one => ({ tool: one.tool, read_only: one.readOnly, on: one.on, asks: one.asks }))
    }

    const after = toApp(record(await door<unknown>('/apps/' + encodeURIComponent(app.entry), { method: 'PUT', body })).app)

    if (connects(after)) {
      for (const agent of app.agents.filter(one => !after.agents.includes(one))) {
        await removeConnector(app.entry, agent)
      }

      const added = after.agents.filter(one => !app.agents.includes(one))
      const written: string[] = []

      try {
        for (const agent of added) {
          written.push(agent)
          await writeConnector(after.entry, agent)
        }
      } catch (error) {
        await Promise.allSettled(written.map(agent => removeConnector(after.entry, agent)))

        // Everything this press widened goes back as it was: the name, the level, the switch, the actions, and the
        // Agents it added. An Agent it took off stays off (that only narrows), so "That didn't work" is true.
        const back = {
          name: app.name,
          level: app.level,
          ask_changes: app.askChanges,
          agents: after.agents.filter(one => !added.includes(one)),
          actions: app.actions.map(one => ({ tool: one.tool, read_only: one.readOnly, on: one.on, asks: one.asks }))
        }

        await door('/apps/' + encodeURIComponent(after.entry), { method: 'PUT', body: back }).catch(() => undefined)
        throw error
      }
    }

    return after
  },

  /** The connector out of every Agent's settings first, then the app and all kept of it. A connector that could
   *  not be taken out leaves the app in place, so the Owner can try again; the rules still hold it meanwhile. */
  async remove(app: ConnectedApp): Promise<void> {
    if (connects(app)) {
      for (const agent of app.agents) {
        await removeConnector(app.entry, agent)
      }
    }

    await door('/apps/' + encodeURIComponent(app.entry), { method: 'DELETE' })
  },

  async offered(entry: string, agent: string): Promise<OfferedTool[]> {
    const answer = record(await door<unknown>(`/apps/${encodeURIComponent(entry)}/offered`, { method: 'POST', body: { agent } }))

    if (!Array.isArray(answer.tools)) {
      throw unreadable()
    }

    return answer.tools.map((item: unknown) => {
      const one = record(item)

      if (
        !isText(one.tool) ||
        !isText(one.shown) ||
        !isText(one.description) ||
        !isFlag(one.read_only) ||
        !isFlag(one.reads) ||
        !isFlag(one.spends) ||
        !isFlag(one.on)
      ) {
        throw unreadable()
      }

      return { tool: one.tool, shown: one.shown, description: one.description, readOnly: one.read_only, reads: one.reads, spends: one.spends, on: one.on }
    })
  },

  async calls(entry: string): Promise<AppCall[]> {
    const answer = record(await door<unknown>(`/apps/${encodeURIComponent(entry)}/calls?most=50`))

    if (!Array.isArray(answer.calls)) {
      throw unreadable()
    }

    return answer.calls.map((item: unknown) => {
      const one = record(item)

      if (!isText(one.tool) || !isText(one.shown) || !isText(one.agent) || !isText(one.at) || !isText(one.outcome)) {
        throw unreadable()
      }

      return { tool: one.tool, shown: one.shown, agent: one.agent, at: one.at, outcome: one.outcome }
    })
  },

  /** Starts the engine's sign-in for this app in one Agent's settings. Only an https address is handed on, with
   *  its host to show first; anything else is refused and the flow cancelled. */
  async signIn(entry: string, agent: string): Promise<SignIn> {
    const flow = record(await inEngine<unknown>({ path: `/api/mcp/servers/${encodeURIComponent(entry)}/auth`, method: 'POST', profile: agent }))
    const parsed = httpsAddress(flow.authorization_url)

    if (!isText(flow.flow_id) || !flow.flow_id || flow.status !== 'authorization_required' || !parsed) {
      if (isText(flow.flow_id) && flow.flow_id) {
        await appsApi.cancelSignIn(flow.flow_id)
      }

      throw new AppsError(null, 'the sign-in could not start')
    }

    return { flowId: flow.flow_id, url: parsed.href, host: parsed.host }
  },

  async signInState(flowId: string): Promise<SignInState> {
    const flow = record(await inEngine<unknown>({ path: `/api/mcp/oauth/flows/${encodeURIComponent(flowId)}` }))

    return flow.status === 'approved' ? 'done' : flow.status === 'error' ? 'failed' : 'waiting'
  },

  async cancelSignIn(flowId: string): Promise<void> {
    await inEngine({ path: `/api/mcp/oauth/flows/${encodeURIComponent(flowId)}`, method: 'DELETE' }).catch(() => undefined)
  }
}
