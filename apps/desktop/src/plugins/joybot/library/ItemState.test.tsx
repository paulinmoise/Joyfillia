import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { type ItemState, WHYS } from './api'
import { NotUsed } from './ItemState'

const state = (over: Partial<ItemState>): ItemState => ({ usedBy: [], why: null, names: [], more: 0, skill: '.agents/skills/plain', seen: null, ...over })

afterEach(cleanup)

const said = (over: Partial<ItemState>) => {
  render(<NotUsed state={state(over)} workspace="Bakery" />)

  return screen.getByTestId('not-used').textContent ?? ''
}

describe('why no Agent uses a skill, on its page', () => {
  it('names the skill that is in the way and says what to do', () => {
    expect(said({ why: 'others', names: ['.agents/skills/menu-words'] })).toBe(
      'Not usedAgents use a skill from the Library only when the folder holds no other skills. This one also holds .agents/skills/menu-words. Move it out of the folder, and Agents use this skill from their next conversation.'
    )
    expect(screen.getByText('.agents/skills/menu-words').tagName).toBe('CODE')
  })

  it('counts those it does not name', () => {
    expect(said({ why: 'others', names: ['a', 'b', 'c'], more: 2 })).toContain('This one also holds a, b, c and 2 more. Move them out of the folder')
  })

  it('says a changed skill is put right by removing it and adding it again', () => {
    expect(said({ why: 'changed', seen: 'x' })).toContain(
      'It was changed after it was added, so no Agent uses it. Remove it and add it again to have it as Joyfillia wrote it.'
    )
  })

  it('names the buttons to press, as they stand on the screen, when the folder keeps no history', () => {
    expect(said({ why: 'no-history' })).toContain(
      'Agents find skills only in a folder that keeps its history. Open a Session, and in the Files tool press “See what changed”, then “Start keeping its history”.'
    )
  })

  it('has a sentence for every reason, never a way round the trust', () => {
    for (const why of WHYS) {
      const words = said({ why, names: ['Plain'] })

      expect(words.length).toBeGreaterThan('Not used'.length + 20)
      expect(words).not.toMatch(/trust|settings/i)
      cleanup()
    }
  })

  it('says nothing when Agents use it', () => {
    render(<NotUsed state={state({ usedBy: ['frank'] })} workspace="Bakery" />)
    expect(screen.queryByTestId('not-used')).toBeNull()
  })
})
