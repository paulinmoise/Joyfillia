// The one place where Joyfillia looks at its Missions by itself while the app is open (brief 039,
// stage 3's plan: "every 10 seconds"). One timer for the whole app: each tick asks once, and hands what
// it saw to every reactor registered with it. The Boss acting on reports is the first; the next thing
// that reacts by itself (problems to the Chief of Staff, stage 5's Loops and Inbox) registers here too,
// rather than starting a timer of its own. The clock is passed in, so tests drive it.
//
// What may be sent, and how often, is not decided here: the add-on's claim decides (`reports.py`).

/** How often the app looks, while it is open. */
export const WATCH_MS = 10_000

export interface WatchClock {
  every: (ms: number, tick: () => void) => () => void
}

export const realClock: WatchClock = {
  every: (ms, tick) => {
    const timer = setInterval(tick, ms)

    return () => clearInterval(timer)
  }
}

export type Reactor<T> = (seen: T) => Promise<void> | void

export interface Watcher<T> {
  /** Adds a reactor; gives back its removal. */
  register: (reactor: Reactor<T>) => () => void
  /** Hears each new look, for the screens. */
  listen: (listener: () => void) => () => void
  /** What the last look saw; null before the first answer. */
  latest: () => null | T
  start: () => void
  stop: () => void
  /** One look now, unless one is already on its way: two looks never run at once. */
  tick: () => Promise<void>
}

export function createWatcher<T>({ look, clock = realClock, ms = WATCH_MS }: { look: () => Promise<T>; clock?: WatchClock; ms?: number }): Watcher<T> {
  const reactors = new Set<Reactor<T>>()
  const listeners = new Set<() => void>()
  let seen: null | T = null
  let running: null | Promise<void> = null
  let stopTimer: (() => void) | null = null

  const once = async () => {
    let found: T

    try {
      found = await look()
    } catch {
      // Not known now: what was seen stays, and nothing reacts to a look that failed.
      return
    }

    seen = found
    listeners.forEach(listener => listener())

    for (const reactor of reactors) {
      try {
        await reactor(found)
      } catch {
        // One reactor that fails never stops the others, nor the next tick.
      }
    }
  }

  const tick = () => {
    if (!running) {
      running = once().finally(() => {
        running = null
      })
    }

    return running
  }

  return {
    register: reactor => {
      reactors.add(reactor)

      return () => reactors.delete(reactor)
    },
    listen: listener => {
      listeners.add(listener)

      return () => listeners.delete(listener)
    },
    latest: () => seen,
    start: () => {
      if (stopTimer === null) {
        stopTimer = clock.every(ms, () => void tick())
        void tick()
      }
    },
    stop: () => {
      stopTimer?.()
      stopTimer = null
    },
    tick
  }
}
