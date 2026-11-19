import { afterEach, describe, expect, it } from 'vitest'

import { mergeLooks, noteSavedLook, PENDING_MS, setLooks, syncLooks } from './looks'

const T0 = 1_800_000_000_000

afterEach(() => setLooks({}))

describe('a look the Owner just saved', () => {
  it('is shown over the engine\'s list until the list agrees', () => {
    noteSavedLook('frank', { name: 'Celine', mascot: 'teta' }, T0)

    // The engine's list is refreshed every few seconds and still has the old look.
    expect(mergeLooks({ frank: { mascot: 'shema' } }, T0 + 1_000)).toEqual({ frank: { name: 'Celine', mascot: 'teta' } })
    // Once it agrees, the list is the truth again.
    expect(mergeLooks({ frank: { name: 'Celine', mascot: 'teta' } }, T0 + 5_000)).toEqual({ frank: { name: 'Celine', mascot: 'teta' } })
    expect(mergeLooks({ frank: { name: 'Renamed elsewhere', mascot: 'teta' } }, T0 + 6_000)).toEqual({
      frank: { name: 'Renamed elsewhere', mascot: 'teta' }
    })
  })

  it('gives way after a while when the engine never took it', () => {
    noteSavedLook('frank', { name: 'Celine' }, T0)

    expect(mergeLooks({ frank: {} }, T0 + PENDING_MS)).toEqual({ frank: {} })
  })

  it('leaves the other Agents as the engine has them', () => {
    noteSavedLook('frank', { name: 'Celine' }, T0)

    expect(syncLooks({ frank: {}, teta: { mascot: 'ganza' } }, T0 + 1)).toEqual({ frank: { name: 'Celine' }, teta: { mascot: 'ganza' } })
  })
})
