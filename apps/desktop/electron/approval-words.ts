// JOYBOT: brief 282, slice 2. The Approval window's words for one card: drawing JF-31, plus the words the Owner gave
// on 30 November 2026 (the ledger's "sixteen answers", 2 and 5). Built by main from the engine's card, the Agent's name
// and the count; the window only shows them, each as text.

import { MASCOT_NAMES } from '../src/plugins/joybot/ui/mascots/names'

import type { ApprovalCard } from './approval-door'
import { type AgentAsking, freedom } from './asking-level'
import { typedCommand } from './launcher-line'
import type { SettingQuestion } from './setting-door'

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
/** Review 302, finding 2: the window could not show the card, after loading it once more. Main says so in a box of its
 *  own, with the button "OK". The Owner's words of 6 December 2026 (the ledger, item 9). */
export const PAGE_NOT_SHOWN = 'Joyfillia could not show the question in its own window. Nothing was allowed. Try "Show the question" again.'

/** Where the conversation's folder is, as main read it (work-folders.ts `placeOf`): a Workspace, by its name, or one
 *  of the Agents' own folders. */
export type Place = { workspace: string } | { own: true }

/** Who is asking, from main's own reads (approval-door.ts `whoOf`): the Agent's name, the mascot it wears, where it
 *  works and the conversation's title ('' when it has none). Never from the window. */
export interface Who {
  name: string
  mascot: string
  place: null | Place
  conversation: string
}

/** Brief 282, slice 6: a name or a title is cut at this many signs, with "…", so the line stays one line. */
const LONGEST = 60

const cut = (text: string) => {
  const signs = [...text.trim()]

  return signs.length > LONGEST ? `${signs.slice(0, LONGEST).join('')}\u2026` : signs.join('')
}

/** The line under the Agent's name, in the forms the Owner gave on 6 December 2026 (the ledger, item 6); no line for
 *  anything else, a title with no place among them. */
export function workingLine({ place, conversation }: Pick<Who, 'conversation' | 'place'>): string {
  const title = cut(conversation)

  if (place && 'workspace' in place) {
    const workspace = cut(place.workspace)

    if (!workspace) {return ''}

    return title ? `Working in ${workspace}, on ${title}` : `Working in ${workspace}`
  }

  return place && 'own' in place && title ? `Working in its own folder, on ${title}` : ''
}

export interface DialogWords {
  badge: string
  title: string
  plain: string
  /** The label over who: "Who is asking" for a card, "Which Agent" for a setting (brief 304, slice 3). */
  whoLabel: string
  /** The label over what: "What will happen" for a card, "What will change" for a setting. */
  whatLabel: string
  /** Who is asking: the Agent's name; empty for a question about no one Agent, and the page hides the section. */
  who: string
  /** The mascot it wears: a name on the fixed list (names.ts), shown as the page's own `mascots/<name>.svg`; or empty,
   *  and the page shows the name's first letter. */
  mascot: string
  /** "Working in Launch week, on the pricing page" (workingLine), or empty. */
  working: string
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
  /** The mark under a command not yet shown to its end; Allow is off until it is (slice 3e, proposed for the Owner). */
  moreBelow: string
  note: string
  deny: string
  allow: string
  allowKey: string
  showWhole: string
}

/** The add-on's words at the end of a command it cut on its card (actions.py `_shown_command`). */
const CUT_BY_ADD_ON = / \u2026 \(\d+ more characters not shown\)$/

/** Brief 282, slice 3e, proposed for the Owner: why Allow is off for a command the add-on cut on its card. */
export const TOO_LONG_TO_SHOW = 'This command is too long to show here in full, so Joyfillia does not allow it from this window.'

/** A JoyBot card's parts: its headline, what will happen, and the command (its last "It runs:" line), or null when
 *  the card is not one of the guard's. The one reading, for these words and for the door's Allow. */
function guardParts(description: string): null | { headline: string; detail: string; command: string } {
  if (!JOYBOT_MARK.test(description)) {return null}
  // Spaces and line ends after a line, or after the card's last line, are not part of it (review 301, finding 4).
  const lines = description.trimEnd().split('\n').slice(1).map(line => line.trimEnd())

  if (lines.length && REQUEST_LINE.test(lines[lines.length - 1])) {lines.pop()}
  const command = lines.length > 1 && lines[lines.length - 1].startsWith(RUNS) ? (lines.pop() ?? '').slice(RUNS.length) : ''
  const headline = lines.shift() ?? ''

  return { headline, detail: lines.join('\n'), command }
}

/** Whether the add-on cut the command on this card: the window cannot show the rest, so it cannot allow it (review
 *  300, finding 2). The door turns Allow off for such a card (approval-door.ts `add`). */
export function cutOnCard(card: Pick<ApprovalCard, 'description'>): boolean {
  return CUT_BY_ADD_ON.test(guardParts(card.description)?.command ?? '')
}

const NOTE = 'This window is Joyfillia\'s own. An Agent cannot press it.'

const firstUpper = (text: string) => (/^[a-z]/.test(text) ? text[0].toUpperCase() + text.slice(1) : text)

/** The words for `card` of the Agent `asking` (or only its name), with `waiting` cards in all (this one included), and the
 *  window's own `notice` of a yes it held back (NOT_IN_FRONT), if any. */
export function dialogWords(card: ApprovalCard, asking: string | Who, waiting: number, notice = ''): DialogWords {
  const who: Who = typeof asking === 'string' ? { name: asking, mascot: '', place: null, conversation: '' } : asking
  const agent = who.name
  let title = `${agent} asks to run a command`
  let whatTitle = firstUpper(card.description)
  let whatDetail = ''
  // A command at Low runs through the launcher: the Agent's own words are only what it typed, and the whole line
  // is one press away. Read only from the line the add-on makes, and only when its two copies agree.
  const typed = typedCommand(card.command)
  let command = typed || card.command
  let whole = typed ? card.command : ''

  const guard = guardParts(card.description)

  if (guard) {
    const { headline } = guard
    const verb = headline.split(' ', 1)[0]

    whole = ''
    command = guard.command
    title = VERBS.has(verb) ? `${agent} asks to ${headline[0].toLowerCase()}${headline.slice(1)}` : headline
    whatTitle = headline
    whatDetail = guard.detail
  }

  const more = waiting - 1

  return {
    badge: 'Needs your answer',
    title,
    plain: `${agent} is waiting. Nothing happens until you choose.`,
    whoLabel: 'Who is asking',
    whatLabel: 'What will happen',
    who: agent,
    mascot: (MASCOT_NAMES as readonly string[]).includes(who.mascot) ? who.mascot : '',
    working: workingLine(who),
    whatTitle,
    whatDetail,
    commandLabel: `The command, as ${agent} wrote it`,
    command,
    whole,
    wholeLabel: 'The whole command, as it runs',
    more: more > 1 ? `${more} more are waiting` : more === 1 ? '1 more is waiting' : '',
    cannotAllow: card.canAllow ? '' : card.refused || (cutOnCard(card) ? TOO_LONG_TO_SHOW : 'Joyfillia does not allow this from its window.'),
    refusal: card.canAllow ? notice || card.refused || '' : '',
    moreBelow: 'More below. Scroll to the end of the command to allow it.',
    note: NOTE,
    deny: 'Don\'t allow',
    allow: 'Allow this once',
    allowKey: 'Alt+A',
    showWhole: 'Show the whole command'
  }
}

// JOYBOT: brief 304, slice 3. A setting question's words: drawing JF-33 and its words, approved by the Owner on 7 December
// 2026 (the ledger, item 3). The question is main's own (setting-door.ts); the names are main's reads, data, cut at
// LONGEST signs.

/** Brief 304, slice 3, proposed for the Owner: a yes the window held back because it was not in front (NOT_IN_FRONT's
 *  twin), starting with the ledger's "Nothing was changed". */
export const NOT_CHANGED_NOT_IN_FRONT = 'Nothing was changed: this window was not in front. Read the question again, then change it.'
/** The window could not show a setting question after loading it once more: the question is dropped, its level kept. */
export const SETTING_NOT_SHOWN = 'Joyfillia could not show the question in its own window. Nothing was changed.'

/** An Agent named in a question, from main's reads: its name, and the mascot it wears ('' for none). */
export interface Named { name: string; mascot: string }

/** The chip's words for each level, from the most careful (asking-level.ts `freedom`). */
const LEVELS = ['Reads only', 'Asks first', 'Changes freely', 'Works in its folder']
const ON_PLAN_THEY = 'On your plan they change files and run commands in the Workspace\'s folder without asking you. They cannot send anything.'

/** What the Agent `agent` will do at the level it goes to. */
const goesTo = (agent: string, to: AgentAsking): string => [
  '',
  `${agent} will be able to change files and run commands. It asks you before a command that looks risky or that leaves its folder.`,
  `${agent} will ask you before it sends something or works outside its folder. Other commands that look risky are judged by its model, without you.`,
  `${agent} will change files and run commands in its Workspace's folder without asking you. It cannot send anything.`
][freedom(to)] ?? ''

/** The chip's word for a level; an engine that asks nothing has none of its own and is named as the chip names it. */
const levelWord = (asking: AgentAsking) => LEVELS[freedom(asking) > 3 ? 2 : freedom(asking)] ?? ''

const CHANGES_FREELY = 'will ask you before it sends something or works outside its folder. Other commands that look risky are judged by its model, without you.'

/** Brief 304, send-back 2 (review 311): what will change when one Agent goes from `from` to `to`, naming each part that
 *  loosens (asking-level.ts `looser`): read only taken back and the plan by the chip's levels, the engine's setting by
 *  its own when the chip's levels do not say it. The two sentences marked "proposed" are the Owner's to change. */
function levelChange(agent: string, from: AgentAsking, to: AgentAsking): [string, string] {
  const engineRises = from.engine === 'manual' && to.engine === 'smart'
  let title: string
  let detail: string

  if (!from.onPlan && to.onPlan && to.readsOnly) {
    // Proposed: onto the plan while it still reads only.
    title = fromTo('On a key', 'On your plan')
    detail = `${agent} still reads only. Once it may change files, on your plan it changes them and runs commands in its Workspace's folder without asking you. It cannot send anything.`
  } else if (levelWord(from) !== levelWord(to)) {
    title = fromTo(levelWord(from), levelWord(to))
    detail = goesTo(agent, to)
  } else {
    // Only the engine's setting rises, under the plan or read only: named by the engine's own levels.
    title = fromTo('Asks first', 'Changes freely')
    detail = `${agent} ${CHANGES_FREELY}`
  }

  if (engineRises && !detail.includes(CHANGES_FREELY)) {
    // Proposed: the engine's setting rises under the level the chip names.
    const when = to.onPlan ? 'off your plan, ' : to.readsOnly ? 'once it no longer reads only, ' : ''

    detail = `${detail} Its own setting also goes from \u201cAsks first\u201d to \u201cChanges freely\u201d: ${when}${agent} ${CHANGES_FREELY}`
  }

  return [title, detail]
}

/** "Ann", "Ann and Bo", "Ann, Bo and Cleo". */
const listed = (names: string[]) => (names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}` : names[0] ?? '')

const fromTo = (from: string, to: string) => `From \u201c${from}\u201d to \u201c${to}\u201d`

/** The words for the setting `question`, naming `names` (the Agent for one Agent; a team's workers in `agentIds`' order;
 *  none for new Agents), with `waiting` questions and cards in all and the window's own `notice`. */
export function settingWords(question: SettingQuestion, names: Named[], waiting: number, notice = ''): DialogWords {
  const more = waiting - 1
  const one = question.kind === 'level' || question.kind === 'thinks'
  const agent = one ? cut(names[0]?.name ?? '') : ''
  let title = 'Start new Agents on your plan?'
  let whatTitle = fromTo('On a key', 'On your plan')
  let whatDetail = ON_PLAN_THEY

  if (one && question.from && question.to) {
    title = `Let ${agent} change things more freely?`
    ;[whatTitle, whatDetail] = levelChange(agent, question.from, question.to)
  } else if (question.kind === 'team') {
    title = `Let ${listed(names.map(named => cut(named.name)))} work on your plan for this team?`
  }

  return {
    badge: 'Needs your answer',
    title,
    plain: 'You chose this in Joyfillia. Nothing changes until you answer here.',
    whoLabel: 'Which Agent',
    whatLabel: 'What will change',
    who: agent,
    mascot: one && (MASCOT_NAMES as readonly string[]).includes(names[0]?.mascot ?? '') ? names[0].mascot : '',
    working: agent ? `In all of ${agent}'s conversations` : '',
    whatTitle,
    whatDetail,
    commandLabel: '',
    command: '',
    whole: '',
    wholeLabel: '',
    more: more > 1 ? `${more} more are waiting` : more === 1 ? '1 more is waiting' : '',
    cannotAllow: '',
    refusal: notice,
    moreBelow: '',
    note: NOTE,
    deny: 'Don\'t change',
    allow: 'Change it',
    allowKey: '',
    showWhole: ''
  }
}

/** Send-back 1 (review 310, finding 1), proposed for the Owner: a team's yes whose writes failed half-way, in main's own
 *  box. `changed`: the workers now on the plan; `unchanged`: those whose level was not changed. */
export function partlyChangedWords(changed: Named[], unchanged: Named[]): string {
  const names = (named: Named[]) => listed(named.map(each => cut(each.name)))

  return `Joyfillia could not put the whole team on your plan. On your plan now: ${names(changed)}. Not changed: ${names(unchanged)}.`
}
