// JOYBOT: brief 282, slice 2, send-back 1. What an Agent typed, read back from the line the add-on's launcher runs.
// The one owner of that line is joybot-engine/addon/joybot/low.py `rewrite`: a header, each typed line as a comment,
// then the typed command coded in URL-safe base64 in JOYFILLIA_COMMAND_B64, which the launcher decodes and runs
// (`_command_from_code`). The guard refuses any command an Agent types with "joyfillia_command" in it (guard.py
// `_launcher_held`, Low on or off), so a line of this shape is only ever made by `rewrite`.
//
// The typed command given back is the decoded one: exactly what runs. It is given only when the comment lines are
// exactly what `rewrite` writes for it, so a line whose comments differ from what runs (or whose secret the engine hid
// in the comments) is never shortened: the whole line stays the truth. No imports: plain text in, plain text out.

/** The first line `rewrite` writes (pinned against low.py by the tests). */
export const LAUNCHER_HEADER = "# The command as the Agent typed it. It runs at Low, through Joyfillia's launcher on the last line."

/** All `rewrite` writes after the coded command, each place named (pinned against low.py by the tests; review 300,
 *  finding 4). Each place is one word as Python's `shlex.quote` writes it; `{cwd}` is the same word each time. */
export const LAUNCHER_TAIL = ' JOYFILLIA_LOW_HOME={home} JOYFILLIA_CWD_FILE={cwd} {python} -I {launcher}; __joyfillia=$?; ' +
  'if [ -s {cwd} ]; then builtin cd -- "$(< {cwd})" 2>/dev/null; fi; command rm -f -- {cwd} 2>/dev/null; (exit $__joyfillia)'

/** One word as `shlex.quote` writes it: only its safe signs, bare; or in single quotes, a quote inside written '"'"'. */
const QUOTED_WORD = `(?:[A-Za-z0-9_@%+=:,./-]+|'[^'\\n]*'(?:"'"'[^'\\n]*')*)`

/** The tail as a pattern: its text as it is, each place one quoted word, every {cwd} after the first the same word. */
function tailPattern(): string {
  let cwdSeen = false

  return LAUNCHER_TAIL.split(/(\{(?:home|cwd|python|launcher)\})/).map((part, at) => {
    if (at % 2 === 0) {return part.replace(/[\\^$.*+?()[\]{}|]/g, '\\$&')}

    if (part !== '{cwd}') {return QUOTED_WORD}

    if (cwdSeen) {return '\\k<cwd>'}
    cwdSeen = true

    return `(?<cwd>${QUOTED_WORD})`
  }).join('')
}

/** The last line: the coded command, then exactly the tail, nothing more. */
const LAST_LINE = new RegExp(`\\nJOYFILLIA_COMMAND_B64=([A-Za-z0-9_-]*={0,2})${tailPattern()}$`)

/** The line ends Python's `str.splitlines()` knows, as code points. */
const LINE_ENDS = new Set([0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0x85, 0x2028, 0x2029])

/** Python's `str.splitlines()`: "\r\n" is one end, and a final end leaves no empty last line. */
function splitLines(text: string): string[] {
  const lines: string[] = []
  let run = ''

  for (let at = 0; at < text.length; at += 1) {
    const code = text.charCodeAt(at)

    if (!LINE_ENDS.has(code)) {
      run += text[at]

      continue
    }

    lines.push(run)
    run = ''

    if (code === 0x0d && text.charCodeAt(at + 1) === 0x0a) {at += 1}
  }

  if (run) {lines.push(run)}

  return lines
}

/** Python's `base64.urlsafe_b64encode(...).decode("ascii")`: with its padding. */
function urlsafeCoded(bytes: Uint8Array): string {
  const coded = Buffer.from(bytes).toString('base64url')

  return coded + '='.repeat((4 - (coded.length % 4)) % 4)
}

/** The command the Agent typed, when `line` is exactly what `rewrite` makes of it; otherwise null. */
export function typedCommand(line: string): string | null {
  const last = LAST_LINE.exec(line)

  if (!last) {return null}
  const bytes = Buffer.from(last[1], 'base64url')

  if (urlsafeCoded(bytes) !== last[1]) {return null}
  let typed: string

  try {
    typed = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes)
  } catch {
    return null
  }

  const lines = splitLines(typed)
  const shown = (lines.length ? lines : ['']).map(text => `# ${text}`).join('\n')

  return line.slice(0, last.index) === `${LAUNCHER_HEADER}\n${shown}` ? typed : null
}
