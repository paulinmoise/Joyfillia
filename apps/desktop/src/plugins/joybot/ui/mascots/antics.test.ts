import { readFileSync } from 'node:fs'
import { dirname, join as joinPath } from 'node:path'
import { fileURLToPath } from 'node:url'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ACTS, join, ON_CLICK, perform, pick, REPERTOIRE } from './antics'

const STYLES = readFileSync(joinPath(dirname(fileURLToPath(import.meta.url)), 'mascot.css'), 'utf8')

/** A mascot's drawing as the clock sees it: an element with, perhaps, a mood. */
function drawing(mood?: string, inside: HTMLElement = document.body): HTMLElement {
  const element = document.createElement('span')

  if (mood) {
    element.setAttribute('data-mood', mood)
  }

  inside.append(element)

  return element
}

/** The end of an animation, as the browser reports it. */
function ended(name: string): Event {
  return Object.assign(new Event('animationend', { bubbles: true }), { animationName: name })
}

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  document.body.replaceChildren()
  document.documentElement.removeAttribute('data-renderer-animations-paused')
})

describe("the mascots' moves", () => {
  it.each(ACTS)('has an animation for "%s"', act => {
    expect(STYLES).toContain(`@keyframes mascot-act-${act} {`)
    expect(STYLES).toContain(`.mascot.mascot[data-act='${act}']`)
  })

  it('offers each mood, and a click, only moves that exist, and more than one', () => {
    for (const moves of [...Object.values(REPERTOIRE), ON_CLICK]) {
      expect(new Set(moves).size).toBeGreaterThan(3)
      expect(moves.every(move => ACTS.includes(move))).toBe(true)
    }
  })

  it('keeps every move facing the front: nothing turns round, spins, goes head over heels or tips in depth', () => {
    // The drawings are flat, with no back, so a turn shows a mirror image and a tilt shows a card.
    expect(STYLES).not.toMatch(/rotate[XY3]|perspective|scale[XY]?\(\s*-/)

    const leans = [...STYLES.matchAll(/rotate\((-?[\d.]+)deg\)/g)].map(found => Math.abs(Number(found[1])))

    expect(leans.length).toBeGreaterThan(0)
    expect(Math.max(...leans)).toBeLessThanOrEqual(20)
  })

  it('picks from the whole list and never past its end', () => {
    expect(pick(['a', 'b', 'c'], () => 0)).toBe('a')
    expect(pick(['a', 'b', 'c'], () => 0.5)).toBe('b')
    expect(pick(['a', 'b', 'c'], () => 1)).toBe('c')
  })
})

describe('one move', () => {
  it('marks the drawing while it lasts and takes the mark off when it ends', () => {
    const mascot = drawing('idle')

    perform(mascot, 'dance')
    expect(mascot.getAttribute('data-act')).toBe('dance')

    mascot.dispatchEvent(ended('mascot-act-dance'))
    expect(mascot.hasAttribute('data-act')).toBe(false)
  })

  it('is not cut short by the eyes finishing their part, or by a blink', () => {
    const mascot = drawing('idle')
    const eyes = document.createElement('i')

    mascot.append(eyes)
    perform(mascot, 'look-down')
    eyes.dispatchEvent(ended('mascot-gaze-down'))
    mascot.dispatchEvent(ended('mascot-blink'))

    expect(mascot.getAttribute('data-act')).toBe('look-down')
  })

  it('finishes before another begins', () => {
    const mascot = drawing('idle')

    perform(mascot, 'dance')
    perform(mascot, 'jump')

    expect(mascot.getAttribute('data-act')).toBe('dance')
  })

  it('does not leave its mark for ever on a drawing that never moved', () => {
    const mascot = drawing('idle')

    perform(mascot, 'jump')
    vi.advanceTimersByTime(5_000)

    expect(mascot.hasAttribute('data-act')).toBe(false)
  })

  it('is not made while the window is hidden or minimised', () => {
    const mascot = drawing('idle')

    document.documentElement.setAttribute('data-renderer-animations-paused', '')
    perform(mascot, 'dance')

    expect(mascot.hasAttribute('data-act')).toBe(false)
  })
})

describe('a mascot on screen', () => {
  it('makes a move of its own, one that suits its mood, within its longest rest', () => {
    const mascot = drawing('waiting')
    const leave = join(mascot)
    let move: null | string = null

    // A waiting mascot rests five seconds at most, and its first move comes sooner.
    for (let step = 0; step < 12 && !move; step++) {
      vi.advanceTimersByTime(500)
      move = mascot.getAttribute('data-act')
    }

    leave()
    expect(REPERTOIRE.waiting).toContain(move)
  })

  it('goes on to another move after the first', () => {
    const mascot = drawing('working')
    const leave = join(mascot)
    let moves = 0

    for (let second = 0; second < 30; second++) {
      vi.advanceTimersByTime(1_000)

      if (mascot.hasAttribute('data-act')) {
        moves += 1
        mascot.dispatchEvent(ended(`mascot-act-${mascot.getAttribute('data-act')}`))
      }
    }

    leave()
    // A working mascot rests seven seconds at most, so thirty seconds hold at least four moves.
    expect(moves).toBeGreaterThanOrEqual(4)
  })

  it('stays still when it has no mood', () => {
    const mascot = drawing()
    const leave = join(mascot)

    vi.advanceTimersByTime(60_000)

    expect(mascot.hasAttribute('data-act')).toBe(false)
    leave()
  })

  it('shows off when the button it sits in is clicked, mood or no mood', () => {
    const button = document.createElement('button')

    document.body.append(button)

    const mascot = drawing(undefined, button)
    const leave = join(mascot)

    button.click()

    expect(ON_CLICK).toContain(mascot.getAttribute('data-act'))
    leave()
  })

  it('no longer moves or answers once it has left the screen', () => {
    const button = document.createElement('button')

    document.body.append(button)

    const mascot = drawing('waiting', button)

    join(mascot)()
    button.click()
    vi.advanceTimersByTime(60_000)

    expect(mascot.hasAttribute('data-act')).toBe(false)
  })
})
