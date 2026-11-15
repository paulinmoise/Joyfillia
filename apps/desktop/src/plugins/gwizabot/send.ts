// Delivers what the Owner typed on Mission Control to a conversation. The
// engine calls are passed in, so the rules here can be tested without it.

export interface SenderDeps {
  /** Opens the conversation and gives its id, or null when it would not open. */
  open: () => Promise<{ openedId: string } | null>
  /** Sends through that conversation's own message box. False while the box is not on screen yet. */
  submit: (conversationId: string, text: string) => boolean
  /** Leaves the words in that conversation's message box, unsent. */
  saveDraft: (conversationId: string, text: string) => Promise<unknown> | void
  /** Tells the Owner the message did not go. Mission Control is no longer on screen by then. */
  notifyFailure: () => void
  now: () => number
  sleep: (ms: number) => Promise<void>
}

const WAIT_MS = 8_000
const RETRY_MS = 150

/** Returns a `send(text)` that delivers one message at a time. It rejects when the
 *  message did not go; by then the Owner has been told and the words are kept. */
export function createSender(deps: SenderDeps): (text: string) => Promise<void> {
  let inFlight = false

  const deliver = async (text: string): Promise<void> => {
    const opened = await deps.open()

    if (!opened) {
      throw new Error('the conversation did not open')
    }

    const deadline = deps.now() + WAIT_MS

    // The message box appears a moment after the conversation is opened. The send is
    // addressed to that conversation by id, so it can never land in another one.
    while (!deps.submit(opened.openedId, text)) {
      if (deps.now() >= deadline) {
        await deps.saveDraft(opened.openedId, text)

        throw new Error('the message box did not take the message in time')
      }

      await deps.sleep(RETRY_MS)
    }
  }

  return async text => {
    if (inFlight) {
      throw new Error('a message is already on its way')
    }

    inFlight = true

    try {
      await deliver(text)
    } catch (error) {
      deps.notifyFailure()

      throw error
    } finally {
      inFlight = false
    }
  }
}
