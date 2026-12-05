import { describe, expect, it } from 'vitest'

import { agentName, CHIEF_OF_STAFF_ID, nameFromId, shownName } from './agentName'

describe('agentName', () => {
  it('takes the name the Owner gave in JoyBot first, then the engine\'s display name, then the id written as a name', () => {
    expect(agentName({ name: 'frank', display_name: 'Frank F.', ui_meta: { joybot: { name: ' Céline ' } } })).toBe('Céline')
    expect(agentName({ name: 'frank', display_name: ' Frank F. ', ui_meta: { joybot: { name: '  ' } } })).toBe('Frank F.')
    expect(agentName({ name: 'frank', display_name: null })).toBe('Frank')
    expect(agentName({ name: 'sales-lead' })).toBe('Sales-Lead')
  })

  it('reads anything else as nothing', () => {
    expect(agentName({ name: 'frank', ui_meta: { joybot: 'Céline' } as never })).toBe('Frank')
    expect(agentName({ name: 'frank', display_name: 3 as never })).toBe('Frank')
  })
})

describe('shownName', () => {
  // Brief 282, slice 3a: the app's screens and the Approval window read the Chief of Staff's name by this one rule.
  it('gives the Chief of Staff its label while its name is still its id, in either spelling', () => {
    expect(CHIEF_OF_STAFF_ID).toBe('default')
    expect(shownName('default', 'default', 'Stella')).toBe('Stella')
    expect(shownName('default', nameFromId('default'), 'Stella')).toBe('Stella')
  })

  it('keeps a name the Owner gave the Chief of Staff, and every other Agent\'s name', () => {
    expect(shownName('default', 'Imena', 'Stella')).toBe('Imena')
    expect(shownName('frank', 'Frank', 'Stella')).toBe('Frank')
    expect(shownName('frank', 'frank', 'Stella')).toBe('frank')
  })
})
