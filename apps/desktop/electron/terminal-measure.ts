// JOYBOT: brief 308, slice 0. A development-only measure of the Owner's terminal, taken before main judges its writes:
// every write the terminal's page sends with no key main saw on that window in the second before it, and every query
// or mode the shell sends. It logs by kind and length only: digits become `n`, text becomes `text`, so no command,
// path or answer reaches the log. Off by default; a packaged build ignores the switch (`terminalMeasureEnabled`).

/** The switch: `1` turns the measure on in an unpackaged build. */
export const TERMINAL_MEASURE_ENV = 'JOYFILLIA_TERMINAL_MEASURE'

/** How long a key main saw still counts as "before" a write. */
const KEY_MS = 1_000
/** Lines one session may log before it stops logging. */
const LINES_PER_SESSION = 300
/** The longest unfinished escape sequence kept from one output chunk for the next. */
const TAIL_MAX = 256

const PREFIX = '[terminal-measure]'

export function terminalMeasureEnabled({
  env,
  isPackaged
}: {
  env: Record<string, string | undefined>
  isPackaged: boolean
}): boolean {
  // Packaged wins over everything, as in dev-cdp.ts: no environment can turn this on in a shipped build.
  if (isPackaged) {
    return false
  }

  return (env[TERMINAL_MEASURE_ENV] ?? '').trim() === '1'
}

/** What main uses of a window: its id and the two input events Electron gives main. */
export interface MeasuredWindow {
  id: number
  on(name: 'before-input-event' | 'input-event', listener: (event: unknown, input: { type?: string }) => void): unknown
}

export interface TerminalMeasure {
  watch(window: MeasuredWindow): void
  started(sessionId: string, windowId: number, shell: string): void
  write(sessionId: string, windowId: number, data: string): void
  output(sessionId: string, data: string): void
  ended(sessionId: string): void
}

// CSI: ESC [ <private> <params> <intermediates> <final>.
// eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
const CSI = /^\x1b\[([<=>?]?)([0-9;:]*)([ -/]*)([@-~])/
// eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
const OSC = /^\x1b\](\d*)(?:;([^\x07\x1b]*))?(?:\x07|\x1b\\)/
// eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
const DCS = /^\x1bP([^\x1b]*)\x1b\\/
// eslint-disable-next-line no-control-regex -- terminal escape sequences start with ESC and C0 bytes on purpose
const SS3 = /^\x1bO([ -~])/

/** The shape of a write: its tokens with digits as `n` and text as `text`, then its length. Never its content. */
export function writeShape(data: string): string {
  const tokens: string[] = []
  let rest = data

  const push = (token: string) => {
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

/** Modes whose turning on or off decides what the terminal may write with no key (mouse, focus, paste, keys). */
const MODES = new Set(['1', '9', '66', '1000', '1002', '1003', '1004', '1005', '1006', '1015', '1016', '2004'])

function csiAsked(privateMark: string, params: string, intermediates: string, final: string): null | string {
  const shape = `csi ${privateMark}${params}${intermediates}${final}`

  if (intermediates === '$' && final === 'p') {
    return `mode query (csi ${privateMark}${params.replace(/\d+/g, 'n')}$p)`
  }

  if (intermediates) {
    return null
  }

  if (!privateMark && final === 'n' && /^[56]$/.test(params)) {
    return `${params === '6' ? 'cursor position' : 'status'} (${shape})`
  }

  if (privateMark === '?' && final === 'n' && params === '6') {
    return `cursor position (${shape})`
  }

  if (final === 'c' && /^0?$/.test(params)) {
    if (!privateMark) {
      return `device attributes (${shape})`
    }

    if (privateMark === '>') {
      return `secondary device attributes (${shape})`
    }

    if (privateMark === '=') {
      return `tertiary device attributes (${shape})`
    }
  }

  if (privateMark === '>' && final === 'q') {
    return `terminal version (${shape})`
  }

  if (!privateMark && final === 't' && /^(1[13-9]|2[01])$/.test(params)) {
    return `window report (${shape})`
  }

  if (privateMark === '?' && final === 'u' && !params) {
    return `keyboard protocol query (${shape})`
  }

  if (privateMark === '?' && (final === 'h' || final === 'l')) {
    const on = final === 'h' ? 'on' : 'off'
    const named = params.split(';').filter(mode => MODES.has(mode))

    return named.length ? named.map(mode => `mode ?${mode} ${on}`).join(', ') : null
  }

  return null
}

/** What the shell asked the terminal, or switched, in this text. Plain output, colours and cursor moves are not named. */
export function shellAsked(text: string): string[] {
  const asked: string[] = []

  for (let at = text.indexOf('\x1b'); at >= 0; at = text.indexOf('\x1b', at + 1)) {
    const rest = text.slice(at)
    let match: null | RegExpExecArray

    if ((match = CSI.exec(rest))) {
      const named = csiAsked(match[1], match[2], match[3], match[4])

      if (named) {
        asked.push(...named.split(', '))
      }
    } else if ((match = OSC.exec(rest))) {
      // A colour query ends in `?`: OSC 4;n;? (the palette), 10, 11, 12 and the like.
      if ((match[2] ?? '').split(';').at(-1) === '?') {
        asked.push(`colour query (osc ${match[1]})`)
      }
    } else if ((match = DCS.exec(rest))) {
      if (match[1].startsWith('$q')) {
        asked.push('setting query (dcs $q)')
      } else if (match[1].startsWith('+q')) {
        asked.push('termcap query (dcs +q)')
      }
    }
  }

  return asked
}

/** The end of a chunk that may be the start of a sequence the next chunk finishes. */
function unfinishedTail(text: string): string {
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

interface Session {
  label: string
  windowId: number
  startedAt: number
  tail: string
  lines: number
  stopped: boolean
  keyed: number
  unkeyed: number
}

export function createTerminalMeasure({
  log,
  now = Date.now
}: {
  log: (line: string) => void
  now?: () => number
}): TerminalMeasure {
  const watched = new WeakSet<object>()
  const lastKey = new Map<number, number>()
  const lastMouse = new Map<number, number>()
  const sessions = new Map<string, Session>()
  let made = 0

  const say = (session: Session, text: string) => {
    if (session.stopped) {
      return
    }

    if (session.lines >= LINES_PER_SESSION) {
      session.stopped = true
      log(`${PREFIX} ${session.label} stops logging: ${LINES_PER_SESSION} lines`)

      return
    }

    session.lines += 1
    log(`${PREFIX} ${session.label} +${now() - session.startedAt} ms: ${text}`)
  }

  return {
    watch(window) {
      if (watched.has(window)) {
        return
      }

      watched.add(window)
      window.on('before-input-event', (_event, input) => {
        if (input?.type === 'keyDown') {
          lastKey.set(window.id, now())
        }
      })
      window.on('input-event', (_event, input) => {
        if (input?.type === 'mouseDown' || input?.type === 'mouseWheel' || input?.type === 'touchStart') {
          lastMouse.set(window.id, now())
        }
      })
    },

    started(sessionId, windowId, shell) {
      made += 1

      const session: Session = {
        label: `T${made}`,
        windowId,
        startedAt: now(),
        tail: '',
        lines: 0,
        stopped: false,
        keyed: 0,
        unkeyed: 0
      }

      sessions.set(sessionId, session)
      log(`${PREFIX} ${session.label} started (${shell})`)
    },

    write(sessionId, windowId, data) {
      const session = sessions.get(sessionId)

      if (!session) {
        return
      }

      const at = now()
      const key = lastKey.get(windowId)

      if (key !== undefined && at - key <= KEY_MS) {
        session.keyed += 1

        return
      }

      session.unkeyed += 1

      const mouse = lastMouse.get(windowId)
      const keyNote = key === undefined ? 'no key yet' : `last key ${at - key} ms before`
      const mouseNote = mouse !== undefined && at - mouse <= KEY_MS ? 'a mouse in the last second' : 'no mouse in the last second'

      say(session, `a write with no key before it: ${writeShape(data)} (${keyNote}, ${mouseNote})`)
    },

    output(sessionId, data) {
      const session = sessions.get(sessionId)

      if (!session) {
        return
      }

      const text = session.tail + data

      session.tail = unfinishedTail(text)

      const complete = session.tail ? text.slice(0, text.length - session.tail.length) : text

      for (const asked of shellAsked(complete)) {
        say(session, `the shell asked: ${asked}`)
      }
    },

    ended(sessionId) {
      const session = sessions.get(sessionId)

      if (!session) {
        return
      }

      sessions.delete(sessionId)
      log(`${PREFIX} ${session.label} ended: ${session.keyed} writes after a key, ${session.unkeyed} with no key before it`)
    }
  }
}
