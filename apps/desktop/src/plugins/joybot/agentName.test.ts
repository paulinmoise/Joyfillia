import { describe, expect, it } from 'vitest'

import { agentName } from './agentName'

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
