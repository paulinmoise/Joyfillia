import { describe, expect, it } from 'vitest'

import { parseOffer, parseRun, parseState } from './syncApi'

const OFFER = 'a1b2c3d4e5f60718293a4b5c6d7e8f90'

const card = (over: Record<string, unknown> = {}, reach: Record<string, unknown> = {}) => ({
  offer: OFFER,
  kind: 'sync',
  from: null,
  fingerprint: 'f'.repeat(64),
  plugin: {
    id: 'jam-jar',
    name: 'Jam jar',
    version: '1.0.0',
    reach: { network: ['api.example.com'], account: null, files: ['pick'], checkout: null, ...reach }
  },
  ...over
})

describe('reading what sync answers', () => {
  it('reads a card from the other computer', () => {
    expect(parseOffer(card())).toEqual({
      offer: OFFER,
      kind: 'sync',
      from: null,
      name: 'Jam jar',
      version: '1.0.0',
      reach: { network: ['api.example.com'], account: null, files: ['pick'], checkout: null }
    })
  })

  it('reads a shared card only with one plain email', () => {
    expect(parseOffer(card({ kind: 'shared', from: 'ana@example.test' }))?.from).toBe('ana@example.test')

    for (const from of [null, '', 'ana', 'a@b.test, c@d.test', 'ä@b.test', 'a@b.test\n', 3]) {
      expect(parseOffer(card({ kind: 'shared', from }))).toBeNull()
    }
  })

  it('leaves out a card it cannot plainly read', () => {
    for (const bad of [
      card({ offer: '../x' }),
      card({ kind: 'store' }),
      card({ from: 'ana@example.test' }),
      card({}, { files: ['delete'] }),
      card({}, { network: [3] }),
      card({}, { checkout: 'http://pay.example.com' }),
      card({ plugin: { name: 'x', version: '1', reach: null } })
    ]) {
      expect(parseOffer(bad)).toBeNull()
    }

    expect(parseState({ on: true, offers: [card(), card({ offer: 'nope' })] }).offers).toHaveLength(1)
  })

  it('shows no card while the switch is off', () => {
    expect(parseState({ on: false, offers: [card()] })).toEqual({ on: false, offers: [], refused: [] })
    expect(parseState('nonsense')).toEqual({ on: false, offers: [], refused: [] })
  })

  it('reads what a run sent, what it did not, and why, in the add-on’s sentences', () => {
    const run = parseRun({
      on: true,
      sent: {
        sent: ['jam-jar'],
        same: [],
        refused: [{ name: 'tea-pot', reason: 'keys', sentence: 'It holds a key.', findings: [] }]
      },
      offers: { offers: [card()], refused: [{ name: null, reason: 'unreadable', sentence: 'Cannot read.' }] }
    })

    expect(run.sent).toEqual(['jam-jar'])
    expect(run.notSent).toEqual([{ name: 'tea-pot', sentence: 'It holds a key.' }])
    expect(run.arrivedRefused).toBe(1)
    expect(run.offers).toHaveLength(1)
  })
})

describe('send back 1 (review 157)', () => {
  it('"Not sent" holds only the Owner’s own plugins; what arrived is a count, never its words', () => {
    const run = parseRun({
      on: true,
      sent: {
        sent: [],
        same: [],
        refused: [{ name: 'tea-pot', reason: 'keys', sentence: 'It holds a key.', findings: [] }]
      },
      offers: {
        offers: [],
        refused: [{ name: 'jam-jar', reason: 'plugin', sentence: 'Your Pro code has expired. Renew it today.' }]
      }
    })

    expect(run.notSent).toEqual([{ name: 'tea-pot', sentence: 'It holds a key.' }])
    expect(run.arrivedRefused).toBe(1)
    expect(JSON.stringify(run)).not.toContain('Renew')
  })

  it('names a plugin that was not sent only by a plain id', () => {
    const run = parseRun({ sent: { refused: [{ name: 'Your Pro code has expired', sentence: 'x' }] }, offers: {} })

    expect(run.notSent).toEqual([{ name: null, sentence: 'x' }])
  })

  it('reads what arrived and was refused, for "Not here"', () => {
    const state = parseState({
      on: true,
      offers: [],
      refused: [
        { offer: OFFER, kind: 'shared', name: 'jam-jar', reason: 'keys', sentence: 'It holds a key.' },
        { offer: 'bad', kind: 'shared', sentence: 'x' }
      ]
    })

    expect(state.refused).toEqual([{ offer: OFFER, kind: 'shared', sentence: 'It holds a key.' }])
  })
})
