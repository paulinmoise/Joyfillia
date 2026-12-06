// JOYBOT: brief 308, slice 1. What main itself saw a person do on one window. Electron tells main of input the browser
// process hands a window (`input-event`, `before-input-event`); a script in the page, a dispatched event or code put
// into the window's process sends none. This module is the one reading of a press. What a press may do stays with its
// user: the Approval window's yes (approval-window.ts) and, from slice 2, the Owner's terminal (terminal-ipc.ts).
// Measured on Windows (7 December 2026, W1): keys sent over the debugging port are not seen here; its mouse is.

/** The parts of an input event main reads. */
export interface SeenInput {
  type?: string
  button?: string
  key?: string
  code?: string
  alt?: boolean
  control?: boolean
  shift?: boolean
  meta?: boolean
  isAutoRepeat?: boolean
  isComposing?: boolean
}

/** A key main saw go down: its facts, when, and whether the key just before it was a dead key (´ then e makes é). */
export interface SeenKey {
  key: string
  code: string
  alt: boolean
  control: boolean
  shift: boolean
  meta: boolean
  isAutoRepeat: boolean
  isComposing: boolean
  afterDead: boolean
  at: number
}

/** How long a key main saw may still be spent. */
export const KEY_MS = 1_000
/** The most keys kept per window: a held key repeats about 30 times a second. */
const KEYS_KEPT = 64

/** A pointer that went down on a window, and when main last saw it let go after that (0 for none, or once spent). */
export interface PointerState {
  down: boolean
  pressedAt: number
}

/** A left button (or a touch) down, then up, on the window: a press, at the moment it comes up. Anything else is not. */
export function pointerStep(state: PointerState, input: SeenInput, at: number): void {
  if (input.type === 'mouseDown' || input.type === 'touchStart') {
    state.down = input.type === 'touchStart' || input.button === 'left'
  } else if (input.type === 'mouseUp' || input.type === 'touchEnd') {
    if (state.down && (input.type === 'touchEnd' || input.button === 'left')) {
      state.pressedAt = at
    }

    state.down = false
  }
}

/** A key going down, as main saw it before the page. A held key's repeats count, marked `isAutoRepeat`. */
export function isKeyDown(input: SeenInput | null | undefined): boolean {
  return input?.type === 'keyDown'
}

/** A button or a touch going down, or the wheel. A move is not activity: it comes with no one pressing anything. */
export function isMouseActivity(input: SeenInput | null | undefined): boolean {
  return input?.type === 'mouseDown' || input?.type === 'mouseWheel' || input?.type === 'touchStart'
}

/** The window's side main listens on. */
export interface PressSource {
  on(name: 'before-input-event' | 'input-event', listener: (event: unknown, input: SeenInput) => void): unknown
}

/** What main saw on one window, kept from its first watch. */
export interface SeenPresses {
  /** When main last saw a key go down (0 for never). */
  lastKeyAt(): number
  /** The keys of the last second not yet spent, oldest first. */
  keys(): SeenKey[]
  /** Spends a key and every key before it: a key is used once, and never out of order. */
  spend(key: SeenKey): void
  /** When main last saw a button, a touch or the wheel (0 for never). */
  lastMouseAt(): number
  /** When main last saw the pointer at all, a move included (0 for never): only for a mouse program's own reports. */
  lastPointerAt(): number
  /** When main last saw the wheel turn (0 for never): each turn lets a full-screen program's arrows through once. */
  lastWheelAt(): number
  /** The last pointer press; its user may spend it by setting `pressedAt` to 0. */
  pointer: PointerState
}

const watched = new WeakMap<object, SeenPresses>()

/** Watch a window once, however many users ask: one listener of each kind per window. */
export function watchPresses(contents: PressSource, now: () => number = Date.now): SeenPresses {
  const known = watched.get(contents)

  if (known) {
    return known
  }

  let keyAt = 0
  let mouseAt = 0
  let pointerAt = 0
  let wheelAt = 0
  let lastWasDead = false
  let kept: SeenKey[] = []

  const fresh = () => {
    const from = now() - KEY_MS

    kept = kept.filter(key => key.at >= from)

    return kept
  }

  const seen: SeenPresses = {
    lastKeyAt: () => keyAt,
    keys: () => [...fresh()],
    spend: key => {
      const at = kept.indexOf(key)

      if (at >= 0) {
        kept = kept.slice(at + 1)
      }
    },
    lastMouseAt: () => mouseAt,
    lastPointerAt: () => pointerAt,
    lastWheelAt: () => wheelAt,
    pointer: { down: false, pressedAt: 0 }
  }

  watched.set(contents, seen)

  // A side with nothing to listen on (a test's stand-in) sees no key and no press: everything that needs one is refused.
  if (typeof contents?.on !== 'function') {
    return seen
  }

  contents.on('before-input-event', (_event, input) => {
    if (!isKeyDown(input)) {
      return
    }

    keyAt = now()
    kept = [
      ...fresh(),
      {
        key: String(input.key ?? ''),
        code: String(input.code ?? ''),
        alt: !!input.alt,
        control: !!input.control,
        shift: !!input.shift,
        meta: !!input.meta,
        isAutoRepeat: !!input.isAutoRepeat,
        isComposing: !!input.isComposing,
        afterDead: lastWasDead,
        at: keyAt
      }
    ].slice(-KEYS_KEPT)
    lastWasDead = input.key === 'Dead'
  })
  contents.on('input-event', (_event, input) => {
    if (!input) {
      return
    }

    if (isMouseActivity(input)) {
      mouseAt = now()
    }

    if (/^(mouse|touch)/.test(String(input.type ?? ''))) {
      pointerAt = now()
    }

    if (input.type === 'mouseWheel') {
      wheelAt = now()
    }

    pointerStep(seen.pointer, input, now())
  })

  return seen
}
