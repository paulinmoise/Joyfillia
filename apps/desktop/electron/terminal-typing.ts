// JOYBOT: brief 308, slice 2. The Owner's terminal takes typing only from a person (the Owner's yes of 7 December
// 2026, ledger item 5). Main judges each write the terminal's page asks for; the page is never trusted to say where
// its bytes came from. A write is taken when it is:
//   - the bytes xterm.js 6 writes for a key main itself saw go down on that window in the last second (real-press.ts);
//     it spends that key and every older one, so a key is used once and nothing is reordered;
//   - a reply to a question the shell asked (cursor position, device attributes, a colour, a mode, a setting), once
//     per question, in that reply's own shape;
//   - a focus report (`ESC [ I`, `ESC [ O`) while the shell has focus reporting on;
//   - mouse reports while the shell has a mouse mode on and main saw the pointer in the last second; or arrows from
//     the wheel on the alternate screen. A mouse never lets text through (W1, 7 December: the debugging port's mouse
//     is seen as real).
// Everything else is refused: it fails closed for what it does not know (another shell may ask more). A refusal is
// logged by kind and length only (`createRefusalLog`), never by content.

import { KEY_MS, type SeenKey, type SeenPresses } from './real-press'

/** The longest unfinished escape sequence kept from one output chunk for the next. */
const TAIL_MAX = 256
/** Review 312, F8: the longest write main judges; longer is refused before it is read (typing is a few bytes). */
export const WRITE_MAX = 4_096
/** How much of a write its log shape reads, and how long one token of it may be. */
const SHAPE_READ = 512
const TOKEN_MAX = 24

/** Review 312, F4: signs that can break a line, reorder what is shown, or hide: line and paragraph separators, NEL
 *  (U+0085, also C1), bidi embeddings, overrides and isolates, the bidi marks, and the zero-width signs. With C0, DEL
 *  and C1 they never reach the shell from an input method, a dead key or a paste. */
// eslint-disable-next-line no-control-regex -- the point is to find control characters
const HIDDEN = /[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069\u200e\u200f\u200b-\u200d\u2060\ufeff]/

// CSI: ESC [ <private> <params> <intermediates> <final>.
// eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
export const CSI = /^\x1b\[([<=>?]?)([0-9;:]*)([ -/]*)([@-~])/
// eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
export const OSC = /^\x1b\](\d*)(?:;([^\x07\x1b]*))?(?:\x07|\x1b\\)/
// eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
export const DCS = /^\x1bP([^\x1b]*)\x1b\\/
// eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
export const SS3 = /^\x1bO([ -~])/

/** The shape of a write: its tokens with digits as `n` and text as `text`, then its length. Never its content. */
export function writeShape(data: string): string {
  const tokens: string[] = []
  // Review 312, F8: only a bounded prefix is read, and each token is clipped, so a line stays short and cheap.
  let rest = data.slice(0, SHAPE_READ)

  const push = (raw: string) => {
    const token = raw.length > TOKEN_MAX ? `${raw.slice(0, TOKEN_MAX)}…` : raw

    if (tokens.at(-1) !== token) {
      tokens.push(token)
    }
  }

  while (rest) {
    let match: null | RegExpExecArray

    if ((match = CSI.exec(rest))) {
      push(`csi ${match[1]}${match[2].replace(/\d+/g, 'n')}${match[3]}${match[4]}`)
    } else if ((match = OSC.exec(rest))) {
      push(`osc ${match[1] || '?'}`)
    } else if ((match = DCS.exec(rest))) {
      push('dcs')
    } else if ((match = SS3.exec(rest))) {
      // The SS3 final is a key's name (A for up, P for F1): not content.
      push(`ss3 ${match[1]}`)
    } else if (rest[0] === '\x1b' && rest.length > 1 && rest[1] >= ' ' && rest[1] !== '\x7f') {
      // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
      match = /^\x1b[\s\S]/u.exec(rest)!
      push('esc+printable')
    // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
    } else if (/^[\x00-\x1f\x7f]/.test(rest)) {
      // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
      match = /^[\x00-\x1f\x7f]/.exec(rest)!
      push(`c0 0x${rest.charCodeAt(0).toString(16).padStart(2, '0')}`)
    } else {
      // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
      match = /^[^\x00-\x1f\x7f]+/.exec(rest)!
      push('text')
    }

    rest = rest.slice(match[0].length)
  }

  const shown = tokens.length > 8 ? [...tokens.slice(0, 8), '…'] : tokens

  return `${shown.join(' + ')}, ${data.length} chars`
}


/** The end of a chunk that may be the start of a sequence the next chunk finishes. */
export function unfinishedTail(text: string): string {
  const at = text.lastIndexOf('\x1b')

  if (at < 0) {
    return ''
  }

  const rest = text.slice(at)

  if (rest.length > TAIL_MAX || CSI.test(rest) || OSC.test(rest) || DCS.test(rest) || SS3.test(rest)) {
    return ''
  }

  // ESC with one plain character after it is complete (ESC 7, ESC =): only a lone ESC, or ESC [ ] P O still open, waits.
  // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
  return rest.length === 1 || /^\x1b[[\]PO]/.test(rest) ? rest : ''
}

// --- Keys -----------------------------------------------------------------------------------------------------------

const ESC = '\x1b'

/** xterm.js's own table for Alt with a digit or a symbol key (Keyboard.ts, KEYCODE_KEY_MAPPINGS), by physical key. */
const US_KEYS: Record<string, [string, string]> = {
  Digit0: ['0', ')'], Digit1: ['1', '!'], Digit2: ['2', '@'], Digit3: ['3', '#'], Digit4: ['4', '$'],
  Digit5: ['5', '%'], Digit6: ['6', '^'], Digit7: ['7', '&'], Digit8: ['8', '*'], Digit9: ['9', '('],
  Semicolon: [';', ':'], Equal: ['=', '+'], Comma: [',', '<'], Minus: ['-', '_'], Period: ['.', '>'],
  Slash: ['/', '?'], Backquote: ['`', '~'], BracketLeft: ['[', '{'], Backslash: ['\\', '|'],
  BracketRight: [']', '}'], Quote: ["'", '"']
}

const CURSOR_FINALS: Record<string, string> = { ArrowUp: 'A', ArrowDown: 'B', ArrowRight: 'C', ArrowLeft: 'D', Home: 'H', End: 'F' }
const SS3_FUNCTIONS: Record<string, string> = { F1: 'P', F2: 'Q', F3: 'R', F4: 'S' }
const TILDE_FUNCTIONS: Record<string, number> = { F5: 15, F6: 17, F7: 18, F8: 19, F9: 20, F10: 21, F11: 23, F12: 24 }

/** One character (one code point) the layout made, as opposed to a key's name ("Enter", "F5"). */
function isCharacter(key: string): boolean {
  return [...key].length === 1
}

/** A letter A to Z behind this key: by the character, else by the physical key. */
function letterOf(key: SeenKey): null | string {
  if (/^[a-z]$/i.test(key.key)) {
    return key.key.toUpperCase()
  }

  const match = /^Key([A-Z])$/.exec(key.code)

  return match ? match[1] : null
}

/** Ctrl with one key and no other modifier (Keyboard.ts, the default branch). */
function controlWrites(key: SeenKey): string[] {
  const out: string[] = []
  const letter = letterOf(key)

  if (letter) {
    out.push(String.fromCharCode(letter.charCodeAt(0) - 64))
  }

  if (key.key === ' ' || key.code === 'Space') {
    out.push('\x00')
  }

  const digit = /^Digit([3-8])$/.exec(key.code)?.[1] ?? (/^[3-8]$/.test(key.key) ? key.key : null)

  if (digit) {
    out.push(digit === '8' ? '\x7f' : String.fromCharCode(Number(digit) - 3 + 27))
  }

  if (key.code === 'BracketLeft' || key.key === '[') {
    out.push(ESC)
  }

  if (key.code === 'Backslash' || key.key === '\\') {
    out.push('\x1c')
  }

  if (key.code === 'BracketRight' || key.key === ']') {
    out.push('\x1d')
  }

  return out
}

/** Alt (or Ctrl+Alt) with one key: ESC and what the key gives (Keyboard.ts, the Alt branch). */
function altWrites(key: SeenKey): string[] {
  const out: string[] = []
  const us = US_KEYS[key.code]?.[key.shift ? 1 : 0]

  if (us) {
    out.push(ESC + us)
  }

  const letter = letterOf(key)

  if (letter) {
    out.push(ESC + (key.control ? String.fromCharCode(letter.charCodeAt(0) - 64) : key.shift ? letter : letter.toLowerCase()))
  }

  if (key.key === ' ' || key.code === 'Space') {
    out.push(ESC + (key.control ? '\x00' : ' '))
  }

  // Another layout's symbol key: xterm.js reads its Windows key code, which follows the layout, not the US table.
  if (isCharacter(key.key) && !key.control) {
    out.push(ESC + key.key)
  }

  return out
}

/** Every write xterm.js 6 may make for this key, in either cursor mode. Empty: the key writes nothing as a key. */
export function keyWrites(key: SeenKey): string[] {
  const modifiers = (key.shift ? 1 : 0) | (key.alt ? 2 : 0) | (key.control ? 4 : 0) | (key.meta ? 8 : 0)
  const withModifiers = (number: number | string, final: string) => `${ESC}[${number};${modifiers + 1}${final}`

  switch (key.key) {
    case 'Backspace': {
      const base = key.control ? '\b' : '\x7f'

      return [key.alt ? ESC + base : base]
    }

    case 'Tab':
      return [key.shift ? `${ESC}[Z` : '\t']

    case 'Enter':
      return [key.alt ? `${ESC}\r` : '\r']

    case 'Escape':
      return [key.alt ? ESC + ESC : ESC]

    case 'Insert':
      return key.shift || key.control ? [] : [`${ESC}[2~`]

    case 'Delete':
      return [modifiers ? withModifiers(3, '~') : `${ESC}[3~`]

    case 'PageUp':
    case 'PageDown': {
      const number = key.key === 'PageUp' ? 5 : 6

      if (key.shift) {
        return []
      }

      return [key.control ? withModifiers(number, '~') : `${ESC}[${number}~`]
    }

    case 'Dead': {
      // Alt with a letter that starts a composition on a US layout (xterm.js issue 3725).
      const letter = /^Key([A-Z])$/.exec(key.code)?.[1]

      return key.alt && !key.meta && letter ? [ESC + (key.shift ? letter : letter.toLowerCase())] : []
    }
  }

  const cursor = CURSOR_FINALS[key.key]

  if (cursor) {
    if (key.meta && key.key.startsWith('Arrow')) {
      return []
    }

    return modifiers ? [withModifiers(1, cursor)] : [`${ESC}[${cursor}`, `${ESC}O${cursor}`]
  }

  if (SS3_FUNCTIONS[key.key]) {
    return [modifiers ? withModifiers(1, SS3_FUNCTIONS[key.key]) : `${ESC}O${SS3_FUNCTIONS[key.key]}`]
  }

  if (TILDE_FUNCTIONS[key.key]) {
    return [modifiers ? withModifiers(TILDE_FUNCTIONS[key.key], '~') : `${ESC}[${TILDE_FUNCTIONS[key.key]}~`]
  }

  if (!isCharacter(key.key)) {
    return []
  }

  const out: string[] = []

  if (key.control && !key.shift && !key.alt && !key.meta) {
    out.push(...controlWrites(key))
  } else if (key.control && !key.alt && !key.meta && (key.key === '_' || key.key === '@')) {
    out.push(key.key === '_' ? '\x1f' : '\x00')
  } else if (key.alt && !key.meta) {
    out.push(...altWrites(key))

    // Ctrl+Alt is AltGr on Windows: xterm.js lets the character the layout made through (the third-level shift).
    if (key.control) {
      out.push(key.key)
    }
  } else if (!key.control && !key.alt && !key.meta) {
    out.push(key.key)
  }

  return [...new Set(out)]
}

/** Printable text: no C0 or C1 control character, no DEL. */
function isPrintable(text: string): boolean {
  return text.length > 0 && !HIDDEN.test(text)
}

/** The most an input method may write for one key it took. */
const COMPOSED_MAX = 32

function fits(data: string, key: SeenKey): boolean {
  // An input method (Windows names the key `Process`): xterm.js writes the composed text, or a delete as it replaces it.
  if (key.key === 'Process' || key.isComposing) {
    return data === '\x7f' || (isPrintable(data) && [...data].length <= COMPOSED_MAX)
  }

  if (keyWrites(key).includes(data)) {
    return true
  }

  // After a dead key the layout makes one character (é), or both when they do not compose (´x).
  return key.afterDead && isCharacter(key.key) && isPrintable(data) && [...data].length <= 2
}

/** Key names the log may print (review 312, F8: any other multi-character `key` is not printed: it could be text). */
const NAMED_KEYS =
  /^(Enter|Backspace|Tab|Escape|Insert|Delete|PageUp|PageDown|Home|End|Arrow(Up|Down|Left|Right)|F([1-9]|1\d|2[0-4])|Shift|Control|Alt|AltGraph|Meta|CapsLock|NumLock|ScrollLock|ContextMenu|Pause|PrintScreen|Unidentified)$/

/** What a key is, for the log: its name, or "printable" with its modifiers; never the character. */
export function keyKind(key: SeenKey): string {
  const named =
    key.key === 'Process' ? 'input method'
    : key.key === 'Dead' ? 'dead key'
    : isCharacter(key.key) ? 'printable'
    : NAMED_KEYS.test(key.key) ? key.key
    : 'other key'

  const modifiers = [key.control && 'Ctrl', key.alt && 'Alt', key.shift && 'Shift', key.meta && 'Meta'].filter(Boolean)
  const numpad = key.code.startsWith('Numpad') ? ' (numpad)' : ''

  return `${[...modifiers, named].join('+')}${numpad}${key.isAutoRepeat ? ', held' : ''}`
}

// --- What the shell asked and switched ----------------------------------------------------------------------------

type Question = 'cursor' | 'status' | 'da1' | 'da2' | 'mode' | 'window' | 'keyboard' | 'colour' | 'setting'

/** The reply each question takes, whole. */
const REPLIES: Record<Question, RegExp> = {
  // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC on purpose
  cursor: /^\x1b\[\??\d{1,5};\d{1,5}R$/,
  // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC on purpose
  status: /^\x1b\[0n$/,
  // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC on purpose
  da1: /^\x1b\[\?[\d;]{1,32}c$/,
  // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC on purpose
  da2: /^\x1b\[>[\d;]{1,32}c$/,
  // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC on purpose
  mode: /^\x1b\[\??\d{1,5};\d\$y$/,
  // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC on purpose
  window: /^\x1b\[\d{1,2}(;\d{1,6}){0,2}t$/,
  // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC on purpose
  keyboard: /^\x1b\[\?\d{1,3}u$/,
  // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC on purpose
  colour: /^\x1b\]\d{1,3}(;\d{1,3})?;rgb:[0-9a-f]{1,4}\/[0-9a-f]{1,4}\/[0-9a-f]{1,4}(\x07|\x1b\\)$/i,
  // Only the six replies xterm.js 6 sends (InputHandler.ts, DECRQSS), each with its own final byte (review 313, N4):
  // `0"q`/`1"q`, `61;1"p`, `top;bottom r`, `0m`, `N q`, and `0$r` for any other setting.
  // eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC on purpose
  setting: /^\x1bP(?:0\$r|1\$r(?:[01]"q|61;1"p|\d{1,5};\d{1,5}r|0m|\d q))\x1b\\$/
}

/** A question waits this long for its reply, and at most this many of a kind wait. */
const QUESTION_MS = 10_000
const QUESTIONS_KEPT = 16

const MOUSE_MODES = new Set(['9', '1000', '1002', '1003'])
const ALT_SCREEN_MODES = new Set(['47', '1047', '1049'])

function questionOf(privateMark: string, params: string, intermediates: string, final: string): null | Question {
  if (intermediates === '$' && final === 'p') {
    return 'mode'
  }

  if (intermediates) {
    return null
  }

  if (final === 'n' && params === '6' && (!privateMark || privateMark === '?')) {
    return 'cursor'
  }

  if (final === 'n' && params === '5' && !privateMark) {
    return 'status'
  }

  if (final === 'c' && /^0?$/.test(params)) {
    return !privateMark ? 'da1' : privateMark === '>' ? 'da2' : null
  }

  if (final === 't' && !privateMark && /^(1[13-9]|2[01])$/.test(params)) {
    return 'window'
  }

  if (final === 'u' && privateMark === '?' && !params) {
    return 'keyboard'
  }

  return null
}

// Review 312, F1: only the SGR form, digits only and bounded. The X10 form (`ESC [ M` and 3 free bytes), and the UTF-8
// and URXVT forms, are refused: a program that speaks only those gets no mouse.
// eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC on purpose
const MOUSE_REPORT = /^\x1b\[<\d{1,3};\d{1,5};\d{1,5}[Mm]/
// eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC on purpose
const WHEEL_ARROWS = /^(?:\x1b\[[AB]|\x1bO[AB]){1,100}$/

/** Mouse reports only, one or more, and nothing else. */
function isMouseReports(data: string): boolean {
  let rest = data

  for (let count = 0; rest && count < 64; count += 1) {
    const match = MOUSE_REPORT.exec(rest)

    if (!match) {
      return false
    }

    rest = rest.slice(match[0].length)
  }

  return data.length > 0 && rest === ''
}

/** Why a write was taken, or why not. */
export type Verdict = { taken: true; as: string } | { taken: false; keySeen: boolean; reason: string }

export interface TypingJudge {
  /** The shell's output, as it passes through main: its questions and modes. */
  output(data: string): void
  /** Whether the page's write may reach the shell. Spends the key or question it uses. */
  take(data: string, seen: SeenPresses): Verdict
}

export function createTypingJudge({ now = Date.now }: { now?: () => number } = {}): TypingJudge {
  const modes = new Set<string>()
  let asked: { question: Question; at: number }[] = []
  let tail = ''
  /** The wheel turn whose arrows were taken, or that a change of screen dropped (review 312, F6). */
  let wheelSpent = 0

  const fresh = () => {
    const from = now() - QUESTION_MS

    asked = asked.filter(entry => entry.at >= from)

    return asked
  }

  const ask = (question: Question) => {
    const waiting = fresh().filter(entry => entry.question === question)

    if (waiting.length < QUESTIONS_KEPT) {
      asked.push({ question, at: now() })
    }
  }

  const read = (text: string) => {
    for (let at = text.indexOf(ESC); at >= 0; at = text.indexOf(ESC, at + 1)) {
      const rest = text.slice(at)
      let match: null | RegExpExecArray

      if (rest.startsWith(`${ESC}c`)) {
        // A full reset: every mode goes back off.
        modes.clear()
      } else if ((match = CSI.exec(rest))) {
        const [, privateMark, params, intermediates, final] = match

        if (privateMark === '?' && !intermediates && (final === 'h' || final === 'l')) {
          // A change of screen drops wheel arrows not yet taken: they were meant for the screen that went.
          // (Main's clock counts milliseconds: a turn in the change's own millisecond counts as after it.)
          if (params.split(';').some(mode => ALT_SCREEN_MODES.has(mode))) {
            wheelSpent = Math.max(wheelSpent, now() - 1)
          }

          for (const mode of params.split(';')) {
            if (final === 'h') {
              modes.add(mode)
            } else {
              modes.delete(mode)
            }
          }
        } else {
          const question = questionOf(privateMark, params, intermediates, final)

          if (question) {
            ask(question)
          }
        }
      } else if ((match = OSC.exec(rest))) {
        if ((match[2] ?? '').split(';').at(-1) === '?') {
          ask('colour')
        }
      } else if ((match = DCS.exec(rest))) {
        if (match[1].startsWith('$q')) {
          ask('setting')
        }
      }
    }
  }

  const answer = (data: string): null | string => {
    for (const entry of fresh()) {
      if (REPLIES[entry.question].test(data)) {
        asked.splice(asked.indexOf(entry), 1)

        return `the reply to a ${entry.question} question`
      }
    }

    return null
  }

  return {
    output(data) {
      const text = tail + data

      tail = unfinishedTail(text)
      read(tail ? text.slice(0, text.length - tail.length) : text)
    },

    take(data, seen) {
      if (data.length > WRITE_MAX) {
        return { taken: false, keySeen: false, reason: `longer than ${WRITE_MAX} chars` }
      }

      const at = now()
      const keys = seen.keys()

      for (const key of keys) {
        if (fits(data, key)) {
          seen.spend(key)

          return { taken: true, as: 'a key main saw' }
        }
      }

      const reply = answer(data)

      if (reply) {
        return { taken: true, as: reply }
      }

      if ((data === `${ESC}[I` || data === `${ESC}[O`) && modes.has('1004')) {
        return { taken: true, as: 'a focus report' }
      }

      const pointer = seen.lastPointerAt()
      const pointerHere = pointer > 0 && at - pointer <= KEY_MS

      // The SGR form is what xterm.js sends with ?1006 (or ?1016, in pixels): without it, no mouse report is taken.
      const sgr = modes.has('1006') || modes.has('1016')

      if (pointerHere && sgr && [...MOUSE_MODES].some(mode => modes.has(mode)) && isMouseReports(data)) {
        return { taken: true, as: 'a mouse report' }
      }

      // One write of arrows per wheel turn main saw, on the alternate screen only.
      const wheel = seen.lastWheelAt()

      if (
        wheel > wheelSpent &&
        at - wheel <= KEY_MS &&
        [...ALT_SCREEN_MODES].some(mode => modes.has(mode)) &&
        WHEEL_ARROWS.test(data)
      ) {
        wheelSpent = wheel

        return { taken: true, as: 'arrows from the wheel' }
      }

      if (!keys.length) {
        return { taken: false, keySeen: false, reason: 'no key in the last second' }
      }

      return {
        taken: false,
        keySeen: true,
        reason: `${keys.length} key${keys.length === 1 ? '' : 's'} seen, none matching (last: ${keyKind(keys.at(-1)!)})`
      }
    }
  }
}

// --- Paste (slice 3) ----------------------------------------------------------------------------------------------

/** The keys that paste: Ctrl+V, Ctrl+Shift+V, Shift+Insert, and Cmd+V on a Mac. AltGr+V (Ctrl+Alt) is a character. */
export function isPasteKey(key: SeenKey): boolean {
  const v = key.code === 'KeyV' || key.key === 'v' || key.key === 'V'

  return (
    (key.control && !key.alt && !key.meta && v) ||
    (key.meta && !key.control && !key.alt && v) ||
    (key.key === 'Insert' && key.shift && !key.control && !key.alt && !key.meta)
  )
}

/** The most one paste writes. */
export const PASTE_MAX = 65_536

 
const LINE_END = /\r\n?|\n/g
// A sign that is neither a space nor hidden: a line holding one has something in it.
const CONTENT = new RegExp(`[^\\s${HIDDEN.source.slice(1, -1)}]`)
const PASTE_MARKERS = /\[20[01]~/g

/** One line, cleaned in one pass over its signs: every control character and hidden sign goes (`HIDDEN`; a tab becomes
 *  a space), and each paste marker as text (`[200~`, `[201~`) as soon as its last sign arrives, so a nested one
 *  (`[20[201~0~`) goes too, with no second pass (review 313, N1). */
function cleanLine(line: string): string {
  const out: string[] = []

  for (const sign of line) {
    if (sign === '\t') {
      out.push(' ')
    } else if (!HIDDEN.test(sign)) {
      out.push(sign)

      const n = out.length

      if (sign === '~' && n >= 5 && out[n - 5] === '[' && out[n - 4] === '2' && out[n - 3] === '0' && (out[n - 2] === '0' || out[n - 2] === '1')) {
        out.length = n - 5
      }
    }
  }

  return out.join('')
}

/** What main writes for the clipboard's text: always one line (review 312, F2, and the orchestrator's ruling of
 *  7 December 2026: "bracketed paste on" is never trusted for anything that adds a line end). The paste is the first
 *  line with something in it (review 313, N3), cut to `PASTE_MAX` before it is cleaned (N1), so nothing pasted
 *  presses Enter, starts an escape sequence or shows other text than it holds. `cut` when a later line had something
 *  in it, or the line was longer; `lines` counts the lines with something in them. */
export function preparePaste(raw: string): { text: string; cut: boolean; lines: number } {
  const all = String(raw ?? '')
  const ends = new RegExp(LINE_END.source, 'g')
  let text = ''
  let cut = false
  let lines = 0

  for (let start = 0; ; ) {
    const match = ends.exec(all)
    const end = match ? match.index : all.length

    if (!lines) {
      const line = cleanLine(all.slice(start, Math.min(end, start + PASTE_MAX)))

      if (line.trim()) {
        text = line
        lines = 1
        cut = end - start > PASTE_MAX
      }
    } else if (CONTENT.test(all.slice(start, end).replace(PASTE_MARKERS, ''))) {
      lines += 1
      cut = true
    }

    if (!match) {
      return { text, cut, lines }
    }

    start = ends.lastIndex
  }
}

// --- The log --------------------------------------------------------------------------------------------------------

const LOG_LINES = 20
const LOG_WINDOW_MS = 10_000
/** Review 312, F8: no reason in a log line is longer than this. */
const REASON_MAX = 120

const clip = (text: string) => (text.length > REASON_MAX ? `${text.slice(0, REASON_MAX)}…` : text)

/** Each refusal, by kind and length only, at most 20 lines per terminal in 10 seconds; and a count at the end. */
export function createRefusalLog({ log, now = Date.now }: { log: (line: string) => void; now?: () => number }) {
  const terminals = new Map<string, { since: number; lines: number; left: number; refused: number; withKey: number }>()

  /** One refusal: counted, and logged unless this terminal already logged 20 lines in the last 10 seconds. */
  const refusal = (label: string, keySeen: boolean, line: (left: string) => string) => {
    const at = now()
    const terminal = terminals.get(label) ?? { since: at, lines: 0, left: 0, refused: 0, withKey: 0 }

    terminals.set(label, terminal)
    terminal.refused += 1
    terminal.withKey += keySeen ? 1 : 0

    if (at - terminal.since > LOG_WINDOW_MS) {
      terminal.since = at
      terminal.lines = 0
    }

    if (terminal.lines >= LOG_LINES) {
      terminal.left += 1

      return
    }

    terminal.lines += 1

    const left = terminal.left ? `; ${terminal.left} more not logged` : ''

    terminal.left = 0
    log(`[terminal-typing] #${label}: ${line(left)}`)
  }

  return {
    refused(label: string, data: string, verdict: Verdict) {
      if (!('reason' in verdict)) {
        return
      }

      refusal(label, verdict.keySeen, left => `a write was refused: ${writeShape(data)} (${clip(verdict.reason)}${left})`)
    },

    /** A paste main did not take: why, never what the clipboard held. */
    refusedPaste(label: string, reason: string) {
      refusal(label, false, left => `a paste was refused: ${clip(reason)}${left}`)
    },

    /** A paste main wrote: its length and how many lines, never its text. */
    pasted(label: string, chars: number, lines: number, cut: boolean) {
      const how = cut ? `the first of ${lines} lines` : 'one line'

      log(`[terminal-typing] #${label}: pasted ${chars} chars (${how})`)
    },

    ended(label: string) {
      const terminal = terminals.get(label)

      if (!terminal) {
        return
      }

      terminals.delete(label)
      log(`[terminal-typing] #${label} ended: ${terminal.refused} writes refused, ${terminal.withKey} of them with a key seen`)
    }
  }
}
