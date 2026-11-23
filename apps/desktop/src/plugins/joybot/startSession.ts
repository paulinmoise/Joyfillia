// Start a Session (stage 7's limit on open Sessions included). Kept out of `hermes.tsx` so a screen that
// starts Sessions, like the chip under a new Session's box (brief 040), need not load the whole app.
import { host } from '@hermes/plugin-sdk'

import { standingIds } from './conversations'
import { setDraftSession } from './draft'
import { refusalBefore } from './licence/useLicence'
import { type ConversationRow, sessionsIn } from './sessions'

/** Start a Session: a new conversation with this Agent, in this folder. It opens on screen,
 *  empty, and becomes a conversation the engine keeps with the Owner's first message.
 *
 *  Every new Session comes through here, so Free's limit on open Sessions (stage 7) is checked here and
 *  nowhere else: the add-on says whether there is room, given how many the folder has open. When there is
 *  none, nothing starts, the Owner is told in the add-on's words, and the sentence is given back for a
 *  caller that has a place to show it (with Get Pro). Resolves null once the Session has been started. */
export async function startSession(agentId: string, folder: string, words?: string): Promise<null | string> {
  const open = sessionsIn(folder, host.state.sessions.get() as ConversationRow[], { live: {}, standing: standingIds() }).length
  const full = await refusalBefore('sessions', { openSessions: open })

  if (full) {
    host.notify({ kind: 'error', message: full })

    return full
  }

  setDraftSession({ agentId, folder })
  host.newChatInFolder(folder, { connectionId: host.state.connectionId.get() ?? 'local', profile: agentId }, words)

  return null
}
