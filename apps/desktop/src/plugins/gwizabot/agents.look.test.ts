// The name and the character the Owner gives an Agent. Nothing about an Agent's look is fixed.
import { describe, expect, it } from 'vitest'

import { asChiefOfStaff, checkedLook, CHIEF_OF_STAFF_ID, faceOf, type ProfileRow, toAgent } from './agents'
import { t } from './i18n'

const agent = (row: ProfileRow) => toAgent(row, { now: 0, waiting: new Set() })
const own = (look: Record<string, unknown>) => ({ gwizabot: look })

describe('the name the Owner gave an Agent', () => {
  it('is the Agent\'s name, in any script', () => {
    expect(agent({ name: 'keza', display_name: 'Keza', ui_meta: own({ name: '셀린 / Celine' }) }).name).toBe('셀린 / Celine')
  })

  it('gives way to the older names when it is blank or not text', () => {
    expect(agent({ name: 'keza', display_name: 'Keza', ui_meta: own({ name: '  ' }) }).name).toBe('Keza')
    expect(agent({ name: 'keza', ui_meta: own({ name: 7 }) }).name).toBe('keza')
  })

  it('is kept for the Chief of Staff too', () => {
    const chief = asChiefOfStaff(agent({ name: CHIEF_OF_STAFF_ID, ui_meta: own({ name: 'Imena' }) }), t.shell.roster.chiefOfStaff)

    expect(chief.name).toBe('Imena')
  })

  it('leaves the Chief of Staff as Gwiza until the Owner chooses', () => {
    expect(asChiefOfStaff(agent({ name: CHIEF_OF_STAFF_ID }), t.shell.roster.chiefOfStaff).name).toBe('Gwiza')
  })
})

describe('the character the Owner gave an Agent', () => {
  it('is worn by any Agent, the Chief of Staff included', () => {
    expect(faceOf('keza', 'teta')).toBe('teta')
    expect(faceOf(CHIEF_OF_STAFF_ID, 'teta')).toBe('teta')
    expect(asChiefOfStaff(agent({ name: CHIEF_OF_STAFF_ID, ui_meta: own({ mascot: 'kagabo' }) }), t.shell.roster.chiefOfStaff).mascot).toBe(
      'kagabo'
    )
  })

  it('is Gwiza for the Chief of Staff until the Owner picks another', () => {
    expect(faceOf(CHIEF_OF_STAFF_ID)).toBe('gwiza')
    expect(faceOf(CHIEF_OF_STAFF_ID, 'unicorn')).toBe('gwiza')
  })
})

describe('checkedLook', () => {
  it('takes a name in any script and one of the characters', () => {
    expect(checkedLook({ name: '  셀린 / Celine ', mascot: 'keza' })).toEqual({ name: '셀린 / Celine', mascot: 'keza' })
  })

  it.each([
    ['', 'An Agent needs a name.'],
    ['   ', 'An Agent needs a name.'],
    ['x'.repeat(41), 'A name is at most 40 characters.'],
    ['Celine\nthe second', 'A name is one line.']
  ])('refuses the name %j', (name, reason) => {
    expect(checkedLook({ name, mascot: 'keza' })).toEqual({ refused: reason })
  })

  it('refuses a character that is not one of ours', () => {
    expect(checkedLook({ name: 'Celine', mascot: 'unicorn' })).toEqual({ refused: 'Pick one of the characters.' })
  })
})
