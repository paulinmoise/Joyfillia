import { describe, expect, it } from 'vitest'

import { parseOffer } from '../account/syncApi'

import { toPlugin } from './api'
import { parseLook, SENDER_MOST, wholeSender } from './sheetApi'

/** The reviewer's address (review 157): its start reads like someone the Owner knows; its real domain is the end. */
const PADDED = `maya@greenlend.com.${'a'.repeat(60)}.evil.example`
const FITS = `${'a'.repeat(64)}@examplexxx.test`

const row = (maker: string) => ({
  id: 'jam-jar',
  name: 'Jam jar',
  description: 'Jars.',
  version: '1.0.0',
  start: 'index.html',
  kind: 'simple',
  reach: { network: [], account: null, files: [], checkout: null },
  actions: [],
  maker,
  came_from: 'shared',
  commit: 'f'.repeat(64),
  installed_at: 'a',
  updated_at: 'b'
})

const look = (maker: string) => ({
  plugin: { ...row(maker), actions: [] },
  maker,
  came_from: 'shared',
  commit: 'f'.repeat(64),
  files: 2,
  size: 10,
  fingerprint: 'f'.repeat(64),
  update_of: null,
  new: { network: [], account: [], files: [], checkout: [] },
  removed: { network: [], account: [], files: [], checkout: [] },
  changed_actions: [],
  new_actions: [],
  choices: {},
  staged: 'a1b2c3d4e5f60718293a4b5c6d7e8f90'
})

describe('a sharer’s email: shown whole, or not at all', () => {
  it('has one limit, the add-on’s, and takes an address of that length whole', () => {
    expect(SENDER_MOST).toBe(80)
    expect(FITS).toHaveLength(80)
    expect(wholeSender(FITS)).toBe(FITS)
  })

  it('refuses the padded address everywhere instead of cutting it', () => {
    expect(PADDED.length).toBeGreaterThan(SENDER_MOST)
    expect(wholeSender(PADDED)).toBeNull()
    expect(parseLook(look(PADDED))).toBeNull()
    expect(() => toPlugin(row(PADDED))).toThrow()
    expect(
      parseOffer({
        offer: 'a1b2c3d4e5f60718293a4b5c6d7e8f90',
        kind: 'shared',
        from: PADDED,
        fingerprint: 'f'.repeat(64),
        plugin: row(PADDED)
      })
    ).toBeNull()
  })

  it('shows an address that fits exactly as it came, on the sheet and the Plugins page', () => {
    expect(parseLook(look(FITS))?.maker).toBe(FITS)
    expect(toPlugin(row(FITS)).maker).toBe(FITS)
  })
})
