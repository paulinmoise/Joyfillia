// Calls to the saved prompts in JoyBot's web API (joybot-engine/addon/joybot/dashboard/plugin_api.py),
// and the one place its snake_case shapes become the shapes the screens use. The Owner's alone:
// no tool of an Agent reaches them.
import { call } from '../brain/api'

export interface Prompt {
  id: number
  workspaceId: number
  name: string
  words: string
  /** UTC. */
  createdAt: string
  updatedAt: string
}

interface WirePrompt {
  id: number
  workspace_id: number
  name: string
  words: string
  created_at: string
  updated_at: string
}

function fromWire(prompt: WirePrompt): Prompt {
  return {
    id: prompt.id,
    workspaceId: prompt.workspace_id,
    name: prompt.name,
    words: prompt.words,
    createdAt: prompt.created_at,
    updatedAt: prompt.updated_at
  }
}

export const promptsApi = {
  async list(workspaceId: number): Promise<Prompt[]> {
    return (await call<{ prompts: WirePrompt[] }>(`/prompts/${workspaceId}`)).prompts.map(fromWire)
  },
  /** Refused in words, as a 422, when the Workspace already has 50. */
  async save(workspaceId: number, name: string, words: string): Promise<Prompt> {
    return fromWire((await call<{ prompt: WirePrompt }>(`/prompts/${workspaceId}`, { method: 'POST', body: { name, words } })).prompt)
  },
  async rename(promptId: number, name: string): Promise<Prompt> {
    return fromWire((await call<{ prompt: WirePrompt }>(`/prompts/item/${promptId}`, { method: 'PATCH', body: { name } })).prompt)
  },
  async remove(promptId: number): Promise<void> {
    await call(`/prompts/item/${promptId}`, { method: 'DELETE' })
  }
}
