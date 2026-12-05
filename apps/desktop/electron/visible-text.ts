// JOYBOT: brief 282, slice 2. What the Approval window shows of a text the Agent wrote (a command, a card's words):
// every sign that is invisible, looks like a space, or turns the text around is shown as a boxed code (U+202E), a tab
// as ⇥ and a new line as ↵. No imports: the main process and the window's own page both read it.

/** The most signs shown before "Show the whole command". */
export const MOST_SHOWN = 2000

/** A run of plain text, or one sign shown as its mark. */
export type Piece = { text: string } | { sign: string }

/** Every sign shown as its code (review 300, finding 1): at least the add-on's own list (joybot-engine/addon/joybot/shown.py
 *  `_unseen`, its test reads that list): Unicode's control, format, surrogate, private-use and unassigned classes, line and
 *  paragraph separators and Default_Ignorable_Code_Point; and more: every space but the plain one (look-alike spaces).
 *  Tab and new line have marks of their own. */
const SHOWN_AS_CODE = /[\p{Cc}\p{Cf}\p{Cs}\p{Co}\p{Cn}\p{Zl}\p{Zp}\p{Zs}\p{Default_Ignorable_Code_Point}]/u
/** shown.py's FILLERS: signs that show nothing which no class names (the blank braille pattern, joiners, blank
 *  hieroglyphs, the Khitan filler, the musical null notehead). */
const FILLERS: ReadonlySet<number> = new Set([0x2800, 0x2D7F, 0x1107F, 0x113D0, 0x11A47, 0x11A99, 0x11F42, 0x13441, 0x13442, 0x16FE4, 0x1D159])

const hidden = (sign: string) => sign !== ' ' && (SHOWN_AS_CODE.test(sign) || FILLERS.has(sign.codePointAt(0) ?? 0))

const markOf = (sign: string) => (sign === '\t' ? '⇥' : sign === '\n' ? '↵'
  : `U+${(sign.codePointAt(0) ?? 0).toString(16).toUpperCase().padStart(4, '0')}`)

/** A combining mark: it draws on the sign before it. */
const COMBINING = /^\p{M}$/u

/** The text as pieces: plain runs as they are, each hidden sign as its mark. As shown.py's `visible()` (review 301,
 *  finding 5): a combining mark standing on nothing (at the start, after a space, a quote, or a sign shown as its code)
 *  is shown as its code too; on a letter it is part of what is seen. */
export function visiblePieces(text: string): Piece[] {
  const pieces: Piece[] = []
  let run = ''
  let base = false

  for (const sign of text) {
    const mark = COMBINING.test(sign)

    if (sign === '\t' || sign === '\n' || hidden(sign) || (mark && !base)) {
      if (run) {pieces.push({ text: run })}
      run = ''
      pieces.push({ sign: markOf(sign) })
      base = false
    } else {
      run += sign
      base = mark ? base : sign !== ' ' && sign !== '"'
    }
  }

  if (run) {pieces.push({ text: run })}

  return pieces
}

/** The text cut to MOST_SHOWN whole signs, and whether it was cut. */
export function showable(text: string): { text: string; cut: boolean } {
  const signs = [...text]

  return signs.length > MOST_SHOWN ? { text: signs.slice(0, MOST_SHOWN).join(''), cut: true } : { text, cut: false }
}
