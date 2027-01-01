// Where a person lands when Joyfillia closes the Session they are in: a new Session with the same Agent in the
// same folder, with one line that says what happened. Home when a new Session may not start. Nothing new when
// the close failed. Closing a Session that is not on screen moves nobody. Called by the strip of a Session on
// a copy (chat/OnACopy.tsx), a finished team (team/CloseAllKeeper.tsx) and the list of Sessions (shell/Sessions.tsx).

import { host } from '@hermes/plugin-sdk'

import { closeSession, goHome, startSession } from './hermes'
import { t } from './i18n'
import type { ConversationRow } from './sessions'

export interface Landing {
  /** The Session to close. */
  conversationId: string
  /** Who the new Session is with, and the folder it works in. */
  agentId: string
  folder: string
  /** What has just happened, in one line. */
  line: string
}

export async function closeAndLand({ conversationId, agentId, folder, line }: Landing): Promise<void> {
  if (!(await closed(conversationId))) {
    host.notify({ kind: 'error', message: t.shell.landing.notClosed(line) })

    return
  }

  await land(agentId, folder, line)
}

/**
 * The Owner's "Close" in the list of Sessions: the open one lands as above, another moves nobody, and each says
 * "Closed". False when it did not close: nothing is said here, the row says it.
 */
export async function closeFromList({ onScreen, ...session }: Omit<Landing, 'line'> & { onScreen: boolean }): Promise<boolean> {
  if (!(await closed(session.conversationId))) {
    return false
  }

  if (onScreen) {
    await land(session.agentId, session.folder, t.shell.landing.closed)
  } else {
    sayClosed()
  }

  return true
}

/** The one message for a Session closed from Joyfillia's screens that moved nobody. */
export function sayClosed(): void {
  host.notify({ kind: 'success', message: t.shell.landing.closed })
}

async function land(agentId: string, folder: string, line: string): Promise<void> {
  // It gives back a sentence, which it has told the person itself, when Free has no room.
  if (await startSession(agentId, folder)) {
    goHome()
  }

  // A new Session's opening clears the app's messages a moment from now: this one has to stay.
  host.notify({ kind: 'success', message: line, persistent: true })
}

/** Close the Session, and say whether it is closed. No message comes with it. The engine's close resolves when
 *  it failed too, and then puts the Session back on the list of open ones: that list is what tells. */
export async function closed(conversationId: string): Promise<boolean> {
  try {
    await closeSession(conversationId)
  } catch {
    // Said to the person by the caller, as for a close that resolved and did not close.
    return false
  }

  return !(host.state.sessions.get() as ConversationRow[]).some(row => row.id === conversationId)
}
