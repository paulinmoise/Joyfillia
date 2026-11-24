import { describe, expect, it } from 'vitest'

import { toPlugin } from './api'

// Stage 7, phase 14a (brief 131): a plugin installed from the store is listed on the Plugins page like any other.
const installed = {
  id: 'booking',
  name: 'Booking calendar',
  description: 'Bookings.',
  version: '1.0.0',
  start: 'index.html',
  kind: 'simple',
  reach: { network: [], account: null, files: [], checkout: null },
  actions: [],
  maker: 'Kagabo Studio',
  came_from: 'store',
  link: '',
  commit: 'a'.repeat(64),
  installed_at: '2026-11-24T00:00:00Z',
  updated_at: '2026-11-24T00:00:00Z'
}

describe('a plugin from the store, on the Plugins page', () => {
  it('is read with its source and the maker the store gave', () => {
    expect(toPlugin(installed)).toMatchObject({ cameFrom: 'store', maker: 'Kagabo Studio' })
  })

  it('still refuses a source the add-on does not have', () => {
    expect(() => toPlugin({ ...installed, came_from: 'elsewhere' })).toThrow()
  })
})
