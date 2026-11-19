// The queue above the message box, in JoyBot's skin: what waits its turn is shown as rows, the
// next one marked "NEXT", as on the Session drawing. The queue itself is Hermes's: its panel asks
// here how to look, and gets nothing under any other skin.
import { t } from '../i18n'

const text = t.shell.queue

export interface QueueLook {
  /** The word in front of the message that goes next. */
  next: string
  /** What the heading says for this many waiting messages. */
  label: (count: number, held: boolean) => string
}

const LOOK: QueueLook = {
  next: text.next,
  label: (count, held) => (held ? text.held(count) : text.waiting(count))
}

/** JoyBot's look for the queue, or null when another skin is on. */
export function queueLook(): null | QueueLook {
  return typeof document !== 'undefined' && document.documentElement.dataset.hermesTheme === 'joybot' ? LOOK : null
}
