import { describe, expect, it } from 'vitest'

import { keyLine } from './AccountKeys'

describe('the line under a key', () => {
  it('says it works and how many Agents think on it', () => {
    expect(keyLine({ state: 'ok', agents: ['frank'] })).toBe('Working · 1 Agent')
    expect(keyLine({ state: 'ok', agents: ['frank', 'shema'] })).toBe('Working · 2 Agents')
  })

  it('says plainly when the provider no longer knows the key', () => {
    expect(keyLine({ state: 'refused', agents: ['frank'] })).toBe('The key does not answer. Check it.')
  })

  it('never calls a key bad when its provider could not be asked', () => {
    expect(keyLine({ state: 'unchecked', agents: [] })).toBe('Could not be asked right now · 0 Agents')
  })
})
