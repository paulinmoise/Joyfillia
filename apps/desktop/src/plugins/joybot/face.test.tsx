// An Agent wears the character the Owner picked on Hermes's own screens too.
import { act, cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { AgentFace } from './face'
import { setLooks } from './looks'

vi.mock('./ui/mascots/Mascot', () => ({
  Mascot: ({ name }: { name: string }) => <span data-mascot={name} />
}))

const drawn = (container: HTMLElement) => container.querySelector('[data-mascot]')?.getAttribute('data-mascot')

afterEach(() => {
  cleanup()
  setLooks({})
})

describe('AgentFace', () => {
  it('draws the character the Owner picked for that Agent', () => {
    setLooks({ frank: { mascot: 'teta' }, default: { mascot: 'kagabo' } })

    expect(drawn(render(<AgentFace id="frank" size={36} />).container)).toBe('teta')
    expect(drawn(render(<AgentFace id="default" size={36} />).container)).toBe('kagabo')
  })

  it('draws the Agent\'s usual character while nothing was picked', () => {
    expect(drawn(render(<AgentFace id="default" size={36} />).container)).toBe('stella')
  })

  it('changes on screen the moment the Owner saves another character', () => {
    const { container } = render(<AgentFace id="frank" size={36} />)

    act(() => setLooks({ frank: { mascot: 'mutoni' } }))

    expect(drawn(container)).toBe('mutoni')
  })
})
