// An Agent's AgentMail key. JoyBot never keeps it: the key goes from the Settings field straight
// to Hermes's own "save a key" call, which writes it to that Agent's key file. Hermes's list of
// keys says only whether one is set, so nothing here can read a key back.
// Stage 5, phase 7: once that Agent's keys are moved into the Vault, a typed key goes into the Vault
// through JoyBot's own door instead (`bindKeysVault`), and the old file is not written.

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

/** Where JoyBot's own web API kept a key the Owner typed: in the Vault, or, when that Agent's keys were never
 *  moved into it, nowhere yet, and the key goes to the engine's key file as before. */
export type KeptIn = 'vault' | 'file'

/** JoyBot's own doors for an Agent's keys once they are moved into the Vault (stage 5, phase 7). The rule of
 *  which place keeps a key is the add-on's (`vault_keys.py`); this page only asks it first. */
export interface VaultKeys {
  save(agentId: string, keyName: string, value: string): Promise<KeptIn>
  remove(agentId: string, keyName: string): Promise<KeptIn>
  /** The names of that Agent's keys the Vault holds. Never a value. */
  held(agentId: string): Promise<string[]>
}

let vault: VaultKeys | null = null

/** Called once, from the plugin's `register`. Unbound, every key goes to the engine's key file. */
export function bindKeysVault(next: VaultKeys | null): void {
  vault = next
}

/** Asks the Vault first. A Vault that could not be asked is a failure, never a reason to write the old file: a
 *  key written there after a move would be a second copy the Vault's own key beats. */
async function viaVault(ask: (keys: VaultKeys) => Promise<KeptIn>, what: string): Promise<KeptIn> {
  if (!vault) {
    return 'file'
  }

  let kept: KeptIn | undefined

  try {
    kept = await ask(vault)
  } catch {
    kept = undefined
  }

  if (kept !== 'vault' && kept !== 'file') {
    throw new Error(`the Vault did not ${what}`)
  }

  return kept
}

async function saveKey(agentId: string, keyName: string, value: string, what: string): Promise<void> {
  if ((await viaVault(keys => keys.save(agentId, keyName, value), what)) === 'vault') {
    return
  }

  await change({ path: KEYS_PATH, method: 'PUT', body: { key: keyName, value }, profile: agentId, priority: 'foreground' }, what)
}

async function removeKey(agentId: string, keyName: string, what: string): Promise<void> {
  if ((await viaVault(keys => keys.remove(agentId, keyName), what)) === 'vault') {
    return
  }

  await change({ path: KEYS_PATH, method: 'DELETE', body: { key: keyName }, profile: agentId, priority: 'foreground' }, what)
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

    await saveKey(FIRST_AGENT, keyName, value, 'save the model key')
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

    await saveKey(FIRST_AGENT, keyName, value, 'save the model key')
  },

  async removeModelKey(keyName: string): Promise<void> {
    await removeKey(FIRST_AGENT, keyName, 'remove the model key')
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

    if (listed?.[AGENTMAIL_KEY]?.is_set === true) {
      return true
    }

    if (!vault) {
      return false
    }

    try {
      return (await vault.held(agentId)).includes(AGENTMAIL_KEY)
    } catch {
      return false
    }
  },

  /** Hands the key to the engine for that Agent only. */
  async setAgentMail(agentId: string, key: string): Promise<void> {
    const value = key.trim()

    if (!value) {
      throw new Error('the email key is empty')
    }

    await saveKey(agentId, AGENTMAIL_KEY, value, 'save the email key')
  },

  async removeAgentMail(agentId: string): Promise<void> {
    await removeKey(agentId, AGENTMAIL_KEY, 'remove the email key')
  }
}
