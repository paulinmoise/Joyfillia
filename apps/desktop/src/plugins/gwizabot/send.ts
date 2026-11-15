// Delivers what the Owner typed on Mission Control to a conversation. The
// engine calls are passed in, so the rules here can be tested without it.

export interface SenderDeps {
  /** Opens the conversation and gives its id, or null when it would not open. */
  open: () => Promise<{ openedId: string } | null>
  /** True once that conversation is on screen and connected to the engine. A conversation
   *  that was only just created is on screen first, and its message box says yes to a
   *  send in that gap and then drops it. */
  ready: (conversationId: string) => boolean
  /** Sends through that conversation's own message box. False while the box is not on screen yet.
   *  True means the box was asked, not that the message went. */
  submit: (conversationId: string, text: string) => boolean
  /** Starts watching that conversation. `taken()` is true once it has shown a message going out. */
  watch: (conversationId: string) => { taken: () => boolean; stop: () => void }
  /** Leaves the words in that conversation's message box, unsent. */
  saveDraft: (conversationId: string, text: string) => Promise<unknown> | void
  /** Tells the Owner the message did not go. Mission Control is no longer on screen by then. */
  notifyFailure: () => void
  now: () => number
  sleep: (ms: number) => Promise<void>
}

/** A first conversation on a slow laptop can take this long to connect. */
const WAIT_MS = 45_000
/** A connected conversation shows a send within a few milliseconds. */
const CONFIRM_MS = 5_000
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

    const id = opened.openedId

    const waitFor = async (done: () => boolean, ms: number, failure: string) => {
      const deadline = deps.now() + ms

      while (!done()) {
        if (deps.now() >= deadline) {
          await deps.saveDraft(id, text)

          throw new Error(failure)
        }

        await deps.sleep(RETRY_MS)
      }
    }

    // Watching starts before the send, so a turn that is over in a moment still counts.
    const watch = deps.watch(id)

    try {
      // The send is addressed to that conversation by id, so it can never land in another one.
      await waitFor(
        () => deps.ready(id) && deps.submit(id, text),
        WAIT_MS,
        'the message box did not take the message in time'
      )
      // Asked once only: asking again could deliver the same words twice.
      await waitFor(watch.taken, CONFIRM_MS, 'the conversation did not show the message going out')
    } finally {
      watch.stop()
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
