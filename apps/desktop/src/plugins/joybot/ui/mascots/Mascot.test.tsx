import { cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { Mascot } from './Mascot'
import { MASCOT_NAMES } from './names'

afterEach(cleanup)

const drawn = (container: HTMLElement) => container.querySelector('svg') as SVGSVGElement

describe('how a mascot moves', () => {
  it('stays still when it is given no mood', () => {
    const { container } = render(<Mascot name="frank" />)

    expect(drawn(container).hasAttribute('data-mood')).toBe(false)
    expect(drawn(container).style.getPropertyValue('--mascot-phase')).toBe('')
  })

  it.each(['idle', 'working', 'waiting'] as const)('says it is %s, for the stylesheet to move it', mood => {
    const { container } = render(<Mascot mood={mood} name="frank" />)

    expect(drawn(container).getAttribute('data-mood')).toBe(mood)
  })

  it('starts its loop within the first 3.6 seconds, and never ahead of time', () => {
    const { container } = render(<Mascot mood="idle" name="frank" />)
    const phase = parseFloat(drawn(container).style.getPropertyValue('--mascot-phase'))

    expect(phase).toBeLessThanOrEqual(0)
    expect(phase).toBeGreaterThanOrEqual(-3.6)
  })

  it('does not move in step with the mascot next to it', () => {
    const { container } = render(
      <>
        <Mascot mood="idle" name="frank" />
        <Mascot mood="idle" name="frank" />
        <Mascot mood="idle" name="frank" />
        <Mascot mood="idle" name="frank" />
      </>
    )

    const phases = [...container.querySelectorAll('svg')].map(svg => svg.style.getPropertyValue('--mascot-phase'))

    expect(new Set(phases).size).toBeGreaterThan(1)
  })

  it.each(['small', 'full'] as const)('has something to look down and about with in the %s drawing', detail => {
    for (const name of MASCOT_NAMES) {
      const { container, unmount } = render(<Mascot detail={detail} name={name} />)

      expect(container.querySelectorAll('.mascot-eyes, .mascot-face').length, name).toBeGreaterThan(0)
      unmount()
    }
  })

  it.each(['small', 'full'] as const)('can blink in the %s drawing, where its eyes are drawn open', detail => {
    const open = ['frank', 'shema', 'ganza', 'kagabo', 'helper']

    for (const name of MASCOT_NAMES) {
      const { container, unmount } = render(<Mascot detail={detail} name={name} />)

      expect(container.querySelectorAll('.mascot-eyes').length > 0, name).toBe(open.includes(name))
      unmount()
    }
  })
})
