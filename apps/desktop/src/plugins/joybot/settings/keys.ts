// An Agent's AgentMail key. JoyBot never keeps it: the key goes from the Settings field straight
// to Hermes's own "save a key" call, which writes it to that Agent's key file. Hermes's list of
// keys says only whether one is set, so nothing here can read a key back.

/** Hermes's own bridge to the engine's web API (`window.hermesDesktop.api`). */
export type EngineApi = <T>(request: {
  path: string
  method?: string
  body?: unknown
  /** The Agent the call is for, as the engine names it. */
  profile?: string
  priority?: 'foreground'
}) => Promise<T>

/** The name the AgentMail skill reads its key from. */
const AGENTMAIL_KEY = 'AGENTMAIL_API_KEY'
const KEYS_PATH = '/api/env'

let api: EngineApi | null = null

/** Called once, from the plugin's `register`. */
export function bindKeysApi(next: EngineApi | null): void {
  api = next
}

function engine(): EngineApi {
  if (!api) {
    throw new Error("the engine's key store was used before the plugin had started")
  }

  return api
}

/** Runs one change. A failure is rethrown without the engine's own message, which could quote the key. */
async function change(request: Parameters<EngineApi>[0], what: string): Promise<void> {
  let saved = false

  try {
    saved = (await engine()<{ ok?: boolean }>(request))?.ok === true
  } catch {
    saved = false
  }

  if (!saved) {
    throw new Error(`the engine did not ${what}`)
  }
}

/** The provider JoyBot's first run connects by itself, and the low-cost model every Agent starts
 *  on. One key, pay as you go; the Owner changes the model later in the engine's own settings. */
export const STARTER_MODEL = {
  provider: 'openrouter',
  keyName: 'OPENROUTER_API_KEY',
  model: 'z-ai/glm-5.3-flash',
  keysPage: 'https://openrouter.ai/keys'
} as const

/** What the provider said of a key: it knows it, it does not, or it could not be asked. */
export type KeyCheck = 'ok' | 'refused' | 'unchecked'

/** Asks JoyBot's own web API to ask the provider. Set once, from the plugin's `register`. */
let checker: ((key: string) => Promise<KeyCheck>) | null = null

export function bindKeyCheck(next: ((key: string) => Promise<KeyCheck>) | null): void {
  checker = next
}

/** The first Agent, as the engine names it: new Agents get its model and keys. */
const FIRST_AGENT = 'default'

export const keysApi = {
  /** Whether the starter provider knows this key. 'unchecked' when it could not be asked. */
  async checkStarterKey(key: string): Promise<KeyCheck> {
    if (!checker) {
      return 'unchecked'
    }

    try {
      return await checker(key.trim())
    } catch {
      return 'unchecked'
    }
  },

  /** Hands the Owner's model key to the engine and starts the Company on the starter model.
   *  Rejects, without ever repeating the key, when either was not taken. */
  async connectStarterModel(key: string): Promise<void> {
    const value = key.trim()

    if (!value) {
      throw new Error('the model key is empty')
    }

    const { keyName, model, provider } = STARTER_MODEL

    await change(
      { path: KEYS_PATH, method: 'PUT', body: { key: keyName, value }, profile: FIRST_AGENT, priority: 'foreground' },
      'save the model key'
    )
    await change(
      { path: '/api/model/set', method: 'POST', body: { scope: 'main', provider, model }, profile: FIRST_AGENT, priority: 'foreground' },
      'take the starter model'
    )
  },

  /** Hands a model key to the engine, for the whole Company. Rejects without repeating the key. */
  async saveModelKey(keyName: string, key: string): Promise<void> {
    const value = key.trim()

    if (!value) {
      throw new Error('the model key is empty')
    }

    await change({ path: KEYS_PATH, method: 'PUT', body: { key: keyName, value }, profile: FIRST_AGENT, priority: 'foreground' }, 'save the model key')
  },

  async removeModelKey(keyName: string): Promise<void> {
    await change({ path: KEYS_PATH, method: 'DELETE', body: { key: keyName }, profile: FIRST_AGENT, priority: 'foreground' }, 'remove the model key')
  },

  /** The providers the Company can use, each with the models it offers, as the engine lists them for that Agent. */
  async modelOptions(agentId: string): Promise<{ slug: string; name: string; authenticated?: boolean; models?: string[] }[]> {
    const answer = await engine()<{ providers?: { slug: string; name: string; authenticated?: boolean; models?: string[] }[] }>({
      path: '/api/model/options',
      profile: agentId
    })

    return answer?.providers ?? []
  },

  /** Gives that Agent another model on a key. It takes effect with the Agent's next Session. */
  async setModel(agentId: string, provider: string, model: string): Promise<void> {
    await change(
      { path: '/api/model/set', method: 'POST', body: { scope: 'main', provider, model }, profile: agentId, priority: 'foreground' },
      'take the model'
    )
  },

  /** Whether that Agent has an AgentMail key. The key itself never comes back. */
  async agentMail(agentId: string): Promise<boolean> {
    const listed = await engine()<null | Record<string, { is_set?: boolean }>>({ path: KEYS_PATH, profile: agentId })

    return listed?.[AGENTMAIL_KEY]?.is_set === true
  },

  /** Hands the key to the engine for that Agent only. */
  async setAgentMail(agentId: string, key: string): Promise<void> {
    const value = key.trim()

    if (!value) {
      throw new Error('the email key is empty')
    }

    await change(
      { path: KEYS_PATH, method: 'PUT', body: { key: AGENTMAIL_KEY, value }, profile: agentId, priority: 'foreground' },
      'save the email key'
    )
  },

  async removeAgentMail(agentId: string): Promise<void> {
    await change(
      { path: KEYS_PATH, method: 'DELETE', body: { key: AGENTMAIL_KEY }, profile: agentId, priority: 'foreground' },
      'remove the email key'
    )
  }
}
