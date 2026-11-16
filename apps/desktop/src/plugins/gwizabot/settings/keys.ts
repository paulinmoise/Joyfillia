// An Agent's AgentMail key. GwizaBot never keeps it: the key goes from the Settings field straight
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
    throw new Error(`the engine did not ${what} the email key`)
  }
}

export const keysApi = {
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
      'save'
    )
  },

  async removeAgentMail(agentId: string): Promise<void> {
    await change(
      { path: KEYS_PATH, method: 'DELETE', body: { key: AGENTMAIL_KEY }, profile: agentId, priority: 'foreground' },
      'remove'
    )
  }
}
