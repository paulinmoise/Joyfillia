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
}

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
  /** When main last saw a button, a touch or the wheel (0 for never). */
  lastMouseAt(): number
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

  const seen: SeenPresses = {
    lastKeyAt: () => keyAt,
    lastMouseAt: () => mouseAt,
    pointer: { down: false, pressedAt: 0 }
  }

  watched.set(contents, seen)
  contents.on('before-input-event', (_event, input) => {
    if (isKeyDown(input)) {
      keyAt = now()
    }
  })
  contents.on('input-event', (_event, input) => {
    if (!input) {
      return
    }

    if (isMouseActivity(input)) {
      mouseAt = now()
    }

    pointerStep(seen.pointer, input, now())
  })

  return seen
}
