// GWIZABOT: an Agent wears one mascot on every screen, Hermes's own screens included.
import { cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { BotFace } from './avatar'

afterEach(cleanup)

/** GwizaBot's mascots are drawn in a 120 x 128 box; none of Hermes's faces are. */
const MASCOT_BOX = '0 0 120 128'

describe("BotFace in GwizaBot", () => {
  it("draws GwizaBot's mascot for the Agent, at the size asked for", () => {
    const { container } = render(<BotFace color="#8b5cf6" name="keza" shape="cloud" size={56} />)
    const face = container.querySelector('svg')

    expect(face?.getAttribute('viewBox')).toBe(MASCOT_BOX)
    expect(face?.getAttribute('width')).toBe('56')
    expect(container.querySelectorAll('svg')).toHaveLength(1)
  })

  it('draws the same mascot whatever shape, colour or picture Hermes holds for the Agent', () => {
    const plain = render(<BotFace color="#8b5cf6" name="keza" shape="cloud" />).container.innerHTML.replace(/m[a-zA-Z0-9]+-/g, '')

    cleanup()

    const dressed = render(
      <BotFace color="#111111" image="data:image/png;base64,AAAA" name="keza" shape="sigil-3" />
    ).container

    expect(dressed.querySelector('img')).toBeNull()
    expect(dressed.innerHTML.replace(/m[a-zA-Z0-9]+-/g, '')).toBe(plain)
  })

  it('gives the first Agent the Chief of Staff mascot and other Agents theirs', () => {
    const chief = render(<BotFace color="#000" name="default" shape="squircle" />).container.innerHTML

    cleanup()

    const keza = render(<BotFace color="#000" name="keza" shape="squircle" />).container.innerHTML

    expect(chief).not.toBe(keza)
  })
})
