// JOYBOT: brief 282, slice 2. The Approval window's words for one card: drawing JF-31, plus the words the Owner gave
// on 30 November 2026 (the ledger's "sixteen answers", 2 and 5). Built by main from the engine's card, the Agent's name
// and the count; the window only shows them, each as text.

import type { ApprovalCard } from './approval-door'
import { typedCommand } from './launcher-line'

/** The first lines JoyBot's guard puts on its cards (src/plugins/joybot/cardMarks.ts, the add-on's `CARD_MARKS`). */
const JOYBOT_MARK = /^JoyBot: /
/** The guard's last line names its request (the add-on's `REQUEST_LINE`): not for the person. */
const REQUEST_LINE = /^Request \d+$/
/** The guard's command line (actions.py `card_text`): the last before the request, after all the Agent wrote. */
const RUNS = 'It runs: '
/** The verbs the guard's headlines start with ("Delete 214 files in Launch week"): read as "Frank asks to delete …".
 *  Any other headline ("Email to bob@…") is shown as it is written. */
const VERBS = new Set(['Add', 'Change', 'Delete', 'Install', 'Pay', 'Publish', 'Run', 'Send', 'Sign', 'Stop'])

/** Brief 282, slice 3d, proposed for the Owner: a yes the window held back because it was not the window in front, or
 *  was fully covered, at the press. Allow stays on; the card shows again from the start. */
export const NOT_IN_FRONT = 'Nothing was allowed: this window was not in front. Read the command again, then allow it.'

export interface DialogWords {
  badge: string
  title: string
  plain: string
  /** Who is asking: the Agent's name. */
  who: string
  whatTitle: string
  whatDetail: string
  commandLabel: string
  /** The command as the Agent wrote it; empty when the card has none. */
  command: string
  /** The whole line that runs, when `command` is only the Agent's part of it (launcher-line.ts); otherwise empty. */
  whole: string
  /** The words above `whole` once it is shown. */
  wholeLabel: string
  /** "2 more are waiting", or empty. */
  more: string
  /** Why Allow cannot be pressed, or empty. */
  cannotAllow: string
  /** Why the last yes was not sent while Allow stays on ("still setting up"), or empty (brief 282, slice 3). */
  refusal: string
  note: string
  deny: string
  allow: string
  allowKey: string
  showWhole: string
}

const firstUpper = (text: string) => (/^[a-z]/.test(text) ? text[0].toUpperCase() + text.slice(1) : text)

/** The words for `card` of the Agent named `agent`, with `waiting` cards in all (this one included), and the window's own
 *  `notice` of a yes it held back (NOT_IN_FRONT), if any. */
export function dialogWords(card: ApprovalCard, agent: string, waiting: number, notice = ''): DialogWords {
  let title = `${agent} asks to run a command`
  let whatTitle = firstUpper(card.description)
  let whatDetail = ''
  // A command at Low runs through the launcher: the Agent's own words are only what it typed, and the whole line
  // is one press away. Read only from the line the add-on makes, and only when its two copies agree.
  const typed = typedCommand(card.command)
  let command = typed || card.command
  let whole = typed ? card.command : ''

  if (JOYBOT_MARK.test(card.description)) {
    const lines = card.description.split('\n').slice(1)

    if (lines.length && REQUEST_LINE.test(lines[lines.length - 1])) {lines.pop()}
    whole = ''
    command = lines.length > 1 && lines[lines.length - 1].startsWith(RUNS) ? (lines.pop() ?? '').slice(RUNS.length) : ''
    const headline = lines.shift() ?? ''
    const verb = headline.split(' ', 1)[0]

    title = VERBS.has(verb) ? `${agent} asks to ${headline[0].toLowerCase()}${headline.slice(1)}` : headline
    whatTitle = headline
    whatDetail = lines.join('\n')
  }

  const more = waiting - 1

  return {
    badge: 'Needs your answer',
    title,
    plain: `${agent} is waiting. Nothing happens until you choose.`,
    who: agent,
    whatTitle,
    whatDetail,
    commandLabel: `The command, as ${agent} wrote it`,
    command,
    whole,
    wholeLabel: 'The whole command, as it runs',
    more: more > 1 ? `${more} more are waiting` : more === 1 ? '1 more is waiting' : '',
    cannotAllow: card.canAllow ? '' : card.refused || 'Joyfillia does not allow this from its window.',
    refusal: card.canAllow ? notice || card.refused || '' : '',
    note: 'This window is Joyfillia\'s own. An Agent cannot press it.',
    deny: 'Don\'t allow',
    allow: 'Allow this once',
    allowKey: 'Alt+A',
    showWhole: 'Show the whole command'
  }
}
