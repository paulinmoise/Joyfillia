// The Roadmap's two actions that reach an Agent: a card handed to a new Session, and "Tidy".
// The engine calls are passed in, so the rules can be tested without it.
import { host } from '@hermes/plugin-sdk'

import { sendToChiefOfStaff, startSession } from '../hermes'
import { roadmap as words } from '../i18n/en/roadmap'
import { LimitMet } from '../licence/model'
import { createSender } from '../send'

import { type Card, roadmapApi } from './api'

/** The new Session's message box, before the Session exists (`host.composer`'s own address for it). */
const NEW = 'new'
/** How long the card waits to learn the new Session's id after its first message went. The engine
 *  gives a brand-new Session its id only once it has made it, which can take a while. */
const ID_WAIT_MS = 30_000
const ID_RETRY_MS = 250

export interface HandDeps {
  /** Opens a new, empty Session with that Agent in that folder. Gives Free's sentence back when there was
   *  no room for one more, and then nothing was opened. */
  start: (agentId: string, folder: string) => Promise<null | string | void> | null | string | void
  /** Sends the words as its first message. Rejects when they did not go; they are then left in its box. */
  send: (text: string) => Promise<void>
  /** The new Session's id once the engine has given it one, or '' when it has not in time. */
  sessionId: () => Promise<string>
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
  const full = await deps.start(agentId, folder)

  if (full) {
    throw new LimitMet(full)
  }

  let sent = true

  try {
    await deps.send(words.handMessage(card.title, card.text))
  } catch {
    sent = false
  }

  return { card: await deps.handed(card.id, agentId, sent ? await deps.sessionId() : ''), sent }
}

/** Asks the Chief of Staff to tidy the board. It changes no card by itself. */
export function tidy(workspaceName: string, send: (text: string) => Promise<void> = sendToChiefOfStaff): Promise<void> {
  return send(words.tidyRequest(workspaceName))
}

/** One of the app's values that can be read and listened to. */
export interface Watched<T> {
  get: () => T
  listen: (listener: () => void) => () => void
}

/** What the sender into a brand-new Session needs of the app. */
export interface SessionApp {
  /** The Session on screen. Null while it is the new one, which has no id yet. */
  focused: Watched<null | string>
  /** Whether the Session on screen is at work. While the new one has no id, this is its own. */
  busy: Watched<boolean>
  awaiting: Watched<boolean>
  /** Sends through the new Session's message box. False while that box is not on screen yet. */
  submit: (text: string) => boolean
  setDraft: (text: string) => Promise<unknown> | void
  notify: () => void
}

/** A `send(text)` into the brand-new Session on screen. It went when that Session starts its turn:
 *  either still without an id (the engine gives one only once it has made the Session, often after
 *  the turn began) or under a new id. Another Session already at work does not count. When it did
 *  not go, the words are left in the new Session's box and the Owner is told. */
export function newSessionSender(
  app: SessionApp,
  clock: { now: () => number; sleep: (ms: number) => Promise<void> } = {
    now: () => Date.now(),
    sleep: ms => new Promise(resolve => setTimeout(resolve, ms))
  }
): (text: string) => Promise<void> {
  return createSender({
    open: async () => ({ openedId: NEW }),
    ready: () => true,
    submit: (_id, text) => app.submit(text),
    watch: () => {
      const before = app.focused.get()
      let taken = false

      const check = () => {
        const focused = app.focused.get()
        const thisOne = focused === null || focused !== before

        if (thisOne && (app.busy.get() || app.awaiting.get())) {
          taken = true
        }
      }

      const stops = [app.busy.listen(check), app.awaiting.listen(check), app.focused.listen(check)]

      return { taken: () => taken, stop: () => stops.forEach(stop => stop()) }
    },
    saveDraft: (_id, text) => app.setDraft(text),
    notifyFailure: app.notify,
    now: clock.now,
    sleep: clock.sleep
  })
}

/** Waits for the new Session on screen to be given its id. '' when it is not in time. */
async function newSessionId(before: null | string): Promise<string> {
  const deadline = Date.now() + ID_WAIT_MS

  while (Date.now() < deadline) {
    const focused = host.state.focusedStoredSessionId.get()

    if (focused && focused !== before) {
      return focused
    }

    await new Promise(resolve => setTimeout(resolve, ID_RETRY_MS))
  }

  return ''
}

function defaultHandDeps(): HandDeps {
  // The Session on screen before the new one opened: the new one's id is any other.
  const before = host.state.focusedStoredSessionId.get() ?? null

  return {
    start: (agentId, folder) => startSession(agentId, folder),
    send: newSessionSender({
      focused: host.state.focusedStoredSessionId,
      busy: host.state.busy,
      awaiting: host.state.awaitingResponse,
      submit: text => host.composer.submit(NEW, text),
      setDraft: text => host.composer.setDraft(NEW, text),
      notify: () => host.notify({ kind: 'error', message: words.dialog.handFailed })
    }),
    sessionId: () => newSessionId(before),
    handed: (cardId, agentId, sessionId) => roadmapApi.handed(cardId, agentId, sessionId)
  }
}
