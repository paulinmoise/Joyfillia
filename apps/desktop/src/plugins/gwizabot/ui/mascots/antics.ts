// The moves a mascot makes of its own accord, and who decides when.
//
// A mood (mascot.css) is what a mascot does all the time: it breathes, or bops. On top of
// that, every few seconds, it makes one move picked by chance from what suits its mood, so a
// row of mascots never all do the same thing. A click makes it show off.
//
// One clock serves every mascot on screen. It writes `data-act` straight onto the drawing for
// as long as the move lasts, and the stylesheet does the moving: nothing is rendered again.

/** What the mascot is doing, shown as how it moves. Without one it stays still. */
export type MascotMood = 'idle' | 'working' | 'waiting'

/** Every move there is. Each has an animation of the same name in mascot.css.
 *  All of them face the front: the drawings are flat, so nothing turns round, spins or goes head over heels. */
export const ACTS = [
  'hop',
  'jump',
  'dance',
  'look-down',
  'look-around',
  'nod',
  'shake',
  'stretch',
  'wiggle',
  'lean'
] as const

export type MascotAct = (typeof ACTS)[number]

/** What a mascot in each mood may do. A move listed twice is twice as likely. */
export const REPERTOIRE: Record<MascotMood, readonly MascotAct[]> = {
  // Nothing to do: it looks about, stretches, and now and then amuses itself.
  idle: ['look-around', 'look-around', 'look-down', 'stretch', 'lean', 'nod', 'wiggle', 'dance'],
  // Busy: head down over the work, nodding along, a dance when it goes well.
  working: ['look-down', 'look-down', 'nod', 'nod', 'dance', 'dance', 'wiggle', 'stretch'],
  // Needs the Owner: it tries to be seen.
  waiting: ['hop', 'hop', 'jump', 'wiggle', 'wiggle', 'look-around', 'shake']
}

/** What it does when clicked: the showy ones. */
export const ON_CLICK: readonly MascotAct[] = ['dance', 'jump', 'wiggle', 'hop']

/** Seconds a mascot rests between two moves: the shortest and the longest. */
const REST: Record<MascotMood, readonly [number, number]> = { idle: [5, 11], working: [3, 7], waiting: [2.5, 5] }

/** How often the clock looks at the mascots. */
const TICK_MS = 500
/** A move that has not ended by now never started (the drawing is hidden, say): its mark is taken off. */
const GIVE_UP_MS = 4_000

export function pick<T>(from: readonly T[], random: () => number = Math.random): T {
  return from[Math.min(from.length - 1, Math.floor(random() * from.length))]
}

function restFor(mood: MascotMood, random: () => number = Math.random): number {
  const [shortest, longest] = REST[mood]

  return (shortest + random() * (longest - shortest)) * 1000
}

/** True while nothing should move: the window is hidden or minimised, or the Owner asked Windows for less motion. */
function quiet(): boolean {
  return (
    document.hidden ||
    document.documentElement.hasAttribute('data-renderer-animations-paused') ||
    window.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true
  )
}

/** Has one mascot make one move. A mascot already in the middle of a move finishes it first. */
export function perform(drawing: Element, act: MascotAct): void {
  if (quiet() || drawing.hasAttribute('data-act')) {
    return
  }

  const done = (event?: AnimationEvent) => {
    // The blink and the eyes' own part of a move end too, and their ends pass through here.
    if (event && (event.target !== drawing || !event.animationName.startsWith('mascot-act-'))) {
      return
    }

    clearTimeout(givingUp)
    drawing.removeEventListener('animationend', done as EventListener)
    drawing.removeAttribute('data-act')
  }

  const givingUp = setTimeout(done, GIVE_UP_MS)

  drawing.addEventListener('animationend', done as EventListener)
  drawing.setAttribute('data-act', act)
}

const due = new Map<Element, number>()
let clock: ReturnType<typeof setInterval> | undefined

function tick(): void {
  if (quiet()) {
    return
  }

  const now = Date.now()

  for (const [drawing, at] of due) {
    // Read each time, not kept: an Agent's mood changes while its mascot stays on screen.
    const mood = drawing.getAttribute('data-mood') as MascotMood | null

    if (!mood || now < at) {
      continue
    }

    due.set(drawing, now + restFor(mood))
    perform(drawing, pick(REPERTOIRE[mood]))
  }
}

/**
 * Puts a mascot under the clock for as long as it is on screen, and makes it answer a click on
 * itself or on the button it sits in. Returns how to take it off again.
 */
export function join(drawing: Element): () => void {
  const mood = drawing.getAttribute('data-mood') as MascotMood | null
  const clickable = drawing.closest('button, a, [role="button"]') ?? drawing
  const showOff = () => perform(drawing, pick(ON_CLICK))

  // Its first move comes somewhere inside its first rest, so mascots that appear together do not start together.
  due.set(drawing, Date.now() + Math.random() * restFor(mood ?? 'idle'))
  clickable.addEventListener('click', showOff)
  clock ??= setInterval(tick, TICK_MS)

  return () => {
    due.delete(drawing)
    clickable.removeEventListener('click', showOff)

    if (due.size === 0) {
      clearInterval(clock)
      clock = undefined
    }
  }
}
