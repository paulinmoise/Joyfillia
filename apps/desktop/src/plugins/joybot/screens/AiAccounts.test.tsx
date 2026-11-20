import { describe, expect, it } from 'vitest'

import type { Program } from '../plans/api'

import { stateOf } from './AiAccounts'

const program = (over: Partial<Program> = {}): Program => ({ installed: true, version: '1.0', signedIn: true, off: false, handoffsToday: 0, ...over })

describe('what the page says of a program', () => {
  it('works when it is on this computer, signed in and not switched off', () => {
    expect(stateOf(program())).toBe('working')
  })

  it('says it is not on this computer before anything else', () => {
    expect(stateOf(program({ installed: false, signedIn: false, off: true }), 'waiting')).toBe('notInstalled')
  })

  it('waits for the Owner while the sign-in page is open, whatever was known before', () => {
    expect(stateOf(program({ signedIn: false }), 'waiting')).toBe('waiting')
    expect(stateOf(program({ signedIn: null }), 'waiting')).toBe('waiting')
  })

  it('does not call a program signed out when it could not be asked', () => {
    expect(stateOf(program({ signedIn: null }))).toBe('unknown')
  })

  it('is not signed in, switched off or not', () => {
    expect(stateOf(program({ signedIn: false, off: true }))).toBe('notSignedIn')
  })

  it('is switched off only when it could work', () => {
    expect(stateOf(program({ off: true }))).toBe('off')
  })

  it('a sign-in that failed leaves it not signed in', () => {
    expect(stateOf(program({ signedIn: false }), 'failed')).toBe('notSignedIn')
  })
})
