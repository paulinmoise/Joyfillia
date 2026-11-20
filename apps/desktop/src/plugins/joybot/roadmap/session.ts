// The Roadmap's two actions that reach an Agent: a card handed to a new Session, and "Tidy".
// The engine calls are passed in, so the rules can be tested without it.
import { host } from '@hermes/plugin-sdk'

import { sendToChiefOfStaff, startSession } from '../hermes'
import { roadmap as words } from '../i18n/en/roadmap'
import { createSender } from '../send'

import { type Card, roadmapApi } from './api'

/** The new Session's message box, before the Session exists (`host.composer`'s own address for it). */
const NEW = 'new'

export interface HandDeps {
  /** Opens a new, empty Session with that Agent in that folder. */
  start: (agentId: string, folder: string) => void
  /** Sends the words as its first message. Rejects when they did not go; they are then left in its box. */
  send: (text: string) => Promise<void>
  /** The Session now on screen, once it exists. */
  sessionId: () => null | string
  handed: (cardId: number, agentId: string, sessionId: string) => Promise<Card>
}

/** Hands the card to a new Session in the Workspace's folder: the card's title and text are its first
 *  message, and the card is In progress with that Agent on it, whether or not the words went.
 *  Resolves with the card as kept and whether the words went. */
export async function handToSession(
  card: Card,
  agentId: string,
  folder: string,
  deps: HandDeps = defaultHandDeps()
): Promise<{ card: Card; sent: boolean }> {
  deps.start(agentId, folder)
  let sent = true

  try {
    await deps.send(words.handMessage(card.title, card.text))
  } catch {
    sent = false
  }

  return { card: await deps.handed(card.id, agentId, sent ? (deps.sessionId() ?? '') : ''), sent }
}

/** Asks the Chief of Staff to tidy the board. It changes no card by itself. */
export function tidy(workspaceName: string, send: (text: string) => Promise<void> = sendToChiefOfStaff): Promise<void> {
  return send(words.tidyRequest(workspaceName))
}

function defaultHandDeps(): HandDeps {
  return {
    start: (agentId, folder) => startSession(agentId, folder),
    send: createSender({
      open: async () => ({ openedId: NEW }),
      ready: () => true,
      // False while the new Session's box is not on screen yet; the sender then asks again.
      submit: (_id, text) => host.composer.submit(NEW, text),
      watch: () => {
        // A brand-new Session is given its id the moment its first message goes out.
        let taken = false

        const check = () => {
          if (host.state.focusedStoredSessionId.get() && (host.state.busy.get() || host.state.awaitingResponse.get())) {
            taken = true
          }
        }

        const stops = [host.state.busy.listen(check), host.state.awaitingResponse.listen(check), host.state.focusedStoredSessionId.listen(check)]

        return { taken: () => taken, stop: () => stops.forEach(stop => stop()) }
      },
      saveDraft: (_id, text) => host.composer.setDraft(NEW, text),
      notifyFailure: () => host.notify({ kind: 'error', message: words.dialog.handFailed }),
      now: () => Date.now(),
      sleep: ms => new Promise(resolve => setTimeout(resolve, ms))
    }),
    sessionId: () => host.state.focusedStoredSessionId.get() ?? null,
    handed: (cardId, agentId, sessionId) => roadmapApi.handed(cardId, agentId, sessionId)
  }
}
