import { describe, expect, it } from 'vitest'

import { newAgent } from './names'

const STAFF = [
  { id: 'default', name: 'Stella' },
  { id: 'frank', name: '셀린 / Celine' },
  { id: 'shema', name: 'Shema' },
  { id: 'agent-2', name: '분석가' }
]

describe('newAgent', () => {
  it.each([
    ['Ganza', { id: 'ganza', name: 'Ganza' }],
    ['  Market   Researcher ', { id: 'market-researcher', name: 'Market Researcher' }],
    ['Ülkü Öz', { id: 'ulku-oz', name: 'Ülkü Öz' }],
    ['2 Fast', { id: '2-fast', name: '2 Fast' }],
    ['R&D (new)', { id: 'r-d-new', name: 'R&D (new)' }]
  ])('takes %j and makes its id from the Latin letters', (typed, made) => {
    expect(newAgent(typed, STAFF)).toEqual(made)
  })

  it.each(['작가', '🚀', '-_-'])('gives %j, which has no Latin letters, the first free numbered id', typed => {
    expect(newAgent(typed, STAFF)).toEqual({ id: 'agent-3', name: typed })
  })

  it('numbers an id that an Agent renamed since still holds', () => {
    // "frank" is now shown as Celine, so the name Frank is free; its id is not.
    expect(newAgent('Frank', STAFF)).toEqual({ id: 'frank-2', name: 'Frank' })
  })

  it.each(['test', 'Default', 'TMP', 'root', 'sudo'])("numbers %j, an id the engine keeps for itself", typed => {
    expect(newAgent(typed, STAFF)).toEqual({ id: `${typed.toLowerCase()}-2`, name: typed })
  })

  it.each(['Shema', 'shema', ' SHEMA ', 'stella', '셀린 / celine'])('refuses %j, a name an Agent already has', typed => {
    expect(newAgent(typed, STAFF)).toEqual({ refused: expect.stringMatching(/^You already have an Agent called /) })
  })

  it.each(['joybot', 'JoyBot', 'Joyfillia', 'Hermes', 'hermes'])('refuses %j, which belongs to the app', typed => {
    expect(newAgent(typed, STAFF)).toEqual({ refused: 'That name belongs to the app. Pick another.' })
  })

  it.each([
    ['', 'An Agent needs a name.'],
    ['   ', 'An Agent needs a name.'],
    ['x'.repeat(41), 'A name is at most 40 characters.'],
    ['x'.repeat(80), 'A name is at most 40 characters.'],
    ['Ganza\nthe second', 'A name is one line.']
  ])('refuses the name %j', (typed, reason) => {
    expect(newAgent(typed, STAFF)).toEqual({ refused: reason })
  })

  it('keeps an id to 32 characters that begin with a letter or a digit and do not end in a dash', () => {
    const made = newAgent('The Extremely Long Winded Agent Name', STAFF)

    expect(made).toEqual({ id: 'the-extremely-long-winded-agent', name: 'The Extremely Long Winded Agent Name' })
    expect(newAgent('--Ganza--', STAFF)).toEqual({ id: 'ganza', name: '--Ganza--' })
  })

  it('keeps a numbered id inside the limit too', () => {
    const long = 'a'.repeat(32)
    const made = newAgent(long, [{ id: long, name: 'Someone' }])

    expect(made).toEqual({ id: `${'a'.repeat(30)}-2`, name: long })
  })
})
