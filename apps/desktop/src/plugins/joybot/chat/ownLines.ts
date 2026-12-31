// Which lines of an Agent's answer are Joyfillia's own, and so are not drawn: the ones the add-on reads at the
// end of an answer (`read` in joybot-engine/addon/joybot/own_words.py). `words.ts` calls it for every message on
// its way to the screen, so what is drawn, copied and read aloud from the screen is the same. Another such line
// is one more row in OWN_LINES. What the engine keeps of the answer is never changed.
//
// A line goes only when the add-on reads it. Two of those are drawn all the same: in a quote and in a code block,
// where the Agent shows the layout to a person.
import { t } from '../i18n'

interface Found {
  at: number
  said: string
}

interface OwnLine {
  word: string
  /** Whether what stands after the colon is in the layout. */
  whole: (said: string) => boolean
  /** Of all such lines at the end of an answer, in their order, the ones the add-on takes. */
  taken: (lines: Found[]) => Found[]
}

/** As in the add-on (`MOST_FILES`, `_MOST_LINES`). */
const MOST_FILES = 10
const MOST_LINES = 60

const saysSomething = (part: string) => /[^\s*_`"']/.test(part)

const OWN_LINES: readonly OwnLine[] = [
  {
    word: 'CHANGED',
    whole: said => {
      const bar = said.indexOf('|')

      return bar > 0 && saysSomething(said.slice(0, bar)) && saysSomething(said.slice(bar + 1))
    },
    taken: lines => lines.slice(0, MOST_FILES)
  },
  { word: 'SAVE', whole: saysSomething, taken: lines => lines.slice(-1) }
]

const OWN_WORDS = OWN_LINES.map(line => line.word)
/** The split of a job (team/proposal.ts), which may stand among our lines and is drawn. */
const SPLIT_WORDS = ['WORKERS', 'WORKER', 'IN']

/** The marks a model puts before a line. Every pattern here starts at the line's start and reads it once. */
const DRESSING = String.raw`^[\s>#*_\`•\-]*`
const BEFORE = new RegExp(DRESSING)
const ONLY_DRESSING = new RegExp(`${DRESSING}$`)
const OWN = new RegExp(`${DRESSING}(${OWN_WORDS.join('|')})[*_\`]*:([^]*)$`)
const SPLIT = new RegExp(`${DRESSING}(?:${SPLIT_WORDS.join('|')})[*_\`]*:`, 'i')
/** Set in by a tab or four spaces: Markdown draws it as code. */
const SET_IN = /^ {0,3}(?: {4}|\t)/
const FENCE = /^[\s>]*(?:(?:[-*+]|\d{1,9}[.)])\s+)*(`{3,}|~{3,})([^]*)$/

/** Whether a line that is still being written can become one that starts with one of these words and a colon. */
function becoming(line: string, words: readonly string[]): boolean {
  const rest = line.replace(BEFORE, '')

  return words.some(word => word.startsWith(rest) || (rest.startsWith(word) && /^[*_`]*(?::|$)/.test(rest.slice(word.length))))
}

/** For each line, whether it stands in a code block. */
function inCode(lines: readonly string[]): boolean[] {
  let open = ''

  return lines.map(line => {
    const [, fence = '', after = ''] = FENCE.exec(line) ?? []

    if (!open) {
      open = fence.startsWith('`') && after.includes('`') ? '' : fence

      return open !== ''
    }

    if (fence.startsWith(open) && !after.trim()) {
      open = ''
    }

    return true
  })
}

/**
 * The text to draw of an answer. While it is `running` in, a last line that is becoming one of ours is held back,
 * so nothing is drawn and then taken away.
 */
export function textToDraw(text: string, running = false): string {
  const lines = text.split('\n')
  const last = lines.length - 1
  const unfinished = running ? lines[last] : ''
  const found = new Map<string, Found[]>(OWN_WORDS.map(word => [word, []]))

  for (let at = last; at >= 0 && at > last - MOST_LINES; at -= 1) {
    const [, word = '', said = ''] = OWN.exec(lines[at]) ?? []

    if (word) {
      found.get(word)?.unshift({ at, said })
    } else if (
      !ONLY_DRESSING.test(lines[at]) &&
      !SPLIT.test(lines[at]) &&
      !(running && at === last && (becoming(unfinished, OWN_WORDS) || becoming(unfinished.toUpperCase(), SPLIT_WORDS)))
    ) {
      break
    }
  }

  const ours = new Set(OWN_LINES.flatMap(line => line.taken((found.get(line.word) ?? []).filter(one => line.whole(one.said))).map(one => one.at)))

  if (unfinished.trim() && becoming(unfinished, OWN_WORDS)) {
    ours.add(last)
  }

  if (ours.size === 0) {
    return text
  }

  const code = inCode(lines)
  const shownAsItIs = (at: number) => code[at] || SET_IN.test(lines[at]) || BEFORE.exec(lines[at])?.[0].includes('>')

  return lines.filter((_line, at) => !ours.has(at) || shownAsItIs(at)).join('\n')
}

type Part = { type?: unknown; text?: unknown }

interface Message {
  parts?: readonly unknown[]
  pending?: boolean
  interim?: boolean
  interrupted?: boolean
  error?: string
}

/**
 * An Agent's message without our lines: they are looked for in its last text, when no step came after it. An answer
 * that ended well and was only such lines says so in one sentence. The same message when nothing changes.
 */
export function withoutOwnLines<T extends Message>(message: T): T {
  const parts = (message.parts ?? []) as readonly (null | Part)[]
  const at = parts.findLastIndex(part => part?.type === 'tool-call' || (typeof part?.text === 'string' && part.type === 'text' && part.text.trim() !== ''))
  const text = parts[at]?.text

  if (typeof text !== 'string') {
    return message
  }

  const drawn = textToDraw(text, message.pending === true)

  if (drawn === text) {
    return message
  }

  const ended = !message.pending && !message.interim && !message.interrupted && !message.error
  const words = ended && ONLY_DRESSING.test(drawn) ? t.shell.reply.onlyChanges : drawn

  return { ...message, parts: parts.map((part, index) => (index === at ? { ...part, text: words } : part)) }
}
