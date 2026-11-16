// An Agent's email tools: AgentMail as a connected app in that Agent's own settings
// (gwizabot-engine/addon/gwizabot/attach.py). The settings name the key and never hold it; the
// engine reads it from the Agent's own key file when it connects.
import { call } from '../brain/api'

export const emailApi = {
  /** The ids of the Agents that have their email tools. */
  async connected(): Promise<string[]> {
    return (await call<{ connected?: string[] }>('/agents/email')).connected ?? []
  },

  /** Gives one Agent its email tools, or takes them away. True when its settings changed: a
   *  conversation that is already running then has them only after the engine's next start. */
  async setConnected(agentId: string, connected: boolean): Promise<boolean> {
    const answer = await call<{ changed?: boolean }>(`/agents/${encodeURIComponent(agentId)}/email`, {
      method: 'PUT',
      body: { connected }
    })

    return answer.changed === true
  }
}
