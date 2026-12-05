// JOYBOT: brief 282, slice 2. What the Approval window shows of a text the Agent wrote (a command, a card's words):
// every sign that is invisible, looks like a space, or turns the text around is shown as a boxed code (U+202E), a tab
// as ⇥ and a new line as ↵. No imports: the main process and the window's own page both read it.

/** The most signs shown before "Show the whole command". */
export const MOST_SHOWN = 2000

/** A run of plain text, or one sign shown as its mark. */
export type Piece = { text: string } | { sign: string }

/** Control signs (C0, DEL, C1), direction signs, zero-width signs, look-alike spaces, line and paragraph separators,
 *  the soft hyphen and the invisible tag signs. Tab and new line have marks of their own. */
const HIDDEN: readonly [number, number][] = [
  [0x0000, 0x0008], [0x000B, 0x001F], [0x007F, 0x00A0], [0x00AD, 0x00AD], [0x061C, 0x061C], [0x2000, 0x200F], [0x2028, 0x202F],
  [0x205F, 0x2069], [0x3000, 0x3000], [0xFEFF, 0xFEFF], [0xE0000, 0xE007F]
]

const hidden = (sign: string) => {
  const code = sign.codePointAt(0) ?? 0

  return HIDDEN.some(([from, to]) => code >= from && code <= to)
}

const markOf = (sign: string) => (sign === '\t' ? '⇥' : sign === '\n' ? '↵'
  : `U+${(sign.codePointAt(0) ?? 0).toString(16).toUpperCase().padStart(4, '0')}`)

/** The text as pieces: plain runs as they are, each hidden sign as its mark. */
export function visiblePieces(text: string): Piece[] {
  const pieces: Piece[] = []
  let run = ''

  for (const sign of text) {
    if (sign === '\t' || sign === '\n' || hidden(sign)) {
      if (run) {pieces.push({ text: run })}
      run = ''
      pieces.push({ sign: markOf(sign) })
    } else {
      run += sign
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
