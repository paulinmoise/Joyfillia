// Calls to the Roadmap in JoyBot's web API (joybot-engine/addon/joybot/dashboard/plugin_api.py),
// and the one place its snake_case shapes become the shapes the screens use.
import { call } from '../brain/api'

/** Idea bank, Backlog, In progress, Testing, Done. */
export const COLUMNS = ['idea', 'backlog', 'progress', 'testing', 'done'] as const
export type Column = (typeof COLUMNS)[number]

/** Must-have, Nice-to-have, Considering, Unlikely. */
export const PRIORITIES = ['must', 'nice', 'considering', 'unlikely'] as const
export type Priority = (typeof PRIORITIES)[number]

export interface Card {
  id: number
  workspaceId: number
  title: string
  text: string
  column: Column
  priority: Priority
  area: string
  /** The Agent on it. Empty: nobody. */
  agent: string
  /** The Session it was handed to. Empty: none. */
  sessionId: string
  createdBy: string
  createdAt: string
  updatedAt: string
}

export interface CardFields {
  title?: string
  text?: string
  column?: Column
  priority?: Priority
  area?: string
  agent?: string
}

interface WireCard {
  id: number
  workspace_id: number
  title: string
  text: string
  column: Column
  priority: Priority
  area: string
  agent: string
  session_id: string
  created_by: string
  created_at: string
  updated_at: string
}

function fromWire(card: WireCard): Card {
  return {
    id: card.id,
    workspaceId: card.workspace_id,
    title: card.title,
    text: card.text,
    column: card.column,
    priority: card.priority,
    area: card.area,
    agent: card.agent,
    sessionId: card.session_id,
    createdBy: card.created_by,
    createdAt: card.created_at,
    updatedAt: card.updated_at
  }
}

export const roadmapApi = {
  async cards(workspaceId: number): Promise<Card[]> {
    return (await call<{ cards: WireCard[] }>(`/roadmap/${workspaceId}`)).cards.map(fromWire)
  },
  async add(workspaceId: number, fields: CardFields & { title: string }): Promise<Card> {
    return fromWire((await call<{ card: WireCard }>(`/roadmap/${workspaceId}/cards`, { method: 'POST', body: fields })).card)
  },
  async change(cardId: number, fields: CardFields): Promise<Card> {
    return fromWire((await call<{ card: WireCard }>(`/roadmap/cards/${cardId}`, { method: 'PATCH', body: fields })).card)
  },
  async remove(cardId: number): Promise<void> {
    await call(`/roadmap/cards/${cardId}`, { method: 'DELETE' })
  },
  async handed(cardId: number, agent: string, sessionId: string): Promise<Card> {
    return fromWire(
      (await call<{ card: WireCard }>(`/roadmap/cards/${cardId}/handed`, { method: 'POST', body: { agent, session_id: sessionId } })).card
    )
  }
}
