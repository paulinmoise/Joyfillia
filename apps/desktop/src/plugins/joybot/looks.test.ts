import { afterEach, describe, expect, it } from 'vitest'

import { mergeLooks, noteSavedLook, PENDING_MS, setLooks, syncLooks } from './looks'

const T0 = 1_800_000_000_000

afterEach(() => setLooks({}))

describe('a look the Owner just saved', () => {
  it('is shown over the engine\'s list until the list agrees', () => {
    noteSavedLook('keza', { name: 'Celine', mascot: 'teta' }, T0)

    // The engine's list is refreshed every few seconds and still has the old look.
    expect(mergeLooks({ keza: { mascot: 'shema' } }, T0 + 1_000)).toEqual({ keza: { name: 'Celine', mascot: 'teta' } })
    // Once it agrees, the list is the truth again.
    expect(mergeLooks({ keza: { name: 'Celine', mascot: 'teta' } }, T0 + 5_000)).toEqual({ keza: { name: 'Celine', mascot: 'teta' } })
    expect(mergeLooks({ keza: { name: 'Renamed elsewhere', mascot: 'teta' } }, T0 + 6_000)).toEqual({
      keza: { name: 'Renamed elsewhere', mascot: 'teta' }
    })
  })

  it('gives way after a while when the engine never took it', () => {
    noteSavedLook('keza', { name: 'Celine' }, T0)

    expect(mergeLooks({ keza: {} }, T0 + PENDING_MS)).toEqual({ keza: {} })
  })

  it('leaves the other Agents as the engine has them', () => {
    noteSavedLook('keza', { name: 'Celine' }, T0)

    expect(syncLooks({ keza: {}, teta: { mascot: 'ganza' } }, T0 + 1)).toEqual({ keza: { name: 'Celine' }, teta: { mascot: 'ganza' } })
  })
})
