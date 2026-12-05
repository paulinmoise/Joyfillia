// The conversation on screen, and the folder it was started in: one owner (brief 275, part B; the orchestrator's walk of
// 5 December 2026). A Workspace's Session is in the list of conversations the app holds, with its folder. An Agent's own
// chat is hidden, so it is never in that list: its folder is the engine's own record of it, read by its stored id in the
// Agent's profile (hermes.tsx `useStoredConversation`). The sidebar decides from this whether the conversation can only
// be read (JF-32), and "New Session" starts from the same fact (afresh.ts). Null while it is not known.
import { useAgents, useConversationRows, useStoredConversation } from './hermes'
import { type ConversationRow } from './sessions'

export function useConversationOnScreen(openId: null | string): ConversationRow | null {
  const rows = useConversationRows()
  const { agents } = useAgents()
  const listed = openId ? rows.find(row => row.id === openId) : undefined
  const agent = openId ? agents.find(one => one.chatSessionId === openId) : undefined
  const stored = useStoredConversation(openId, agent?.id ?? null, openId !== null && !listed)

  if (listed || !openId || !stored) {
    return listed ?? null
  }

  return { ...stored, id: openId, profile: stored.profile ?? agent?.id ?? null }
}
