import { describe, expect, it } from 'vitest'

import { nextStep, type SetupState } from './steps'

const state = (over: Partial<SetupState> = {}): SetupState => ({
  company: '',
  owner: '',
  modelReady: false,
  done: false,
  ...over
})

const NAMED = { company: 'Kigali Bakes', owner: 'Moses' }

describe('nextStep', () => {
  it('starts at the first step that is not done', () => {
    expect(nextStep(state())).toBe('you')
    expect(nextStep(state(NAMED))).toBe('model')
    expect(nextStep(state({ ...NAMED, modelReady: true }))).toBe('meet')
  })

  it('asks for both names before anything else, even when a model is connected', () => {
    expect(nextStep(state({ owner: 'Moses', modelReady: true }))).toBe('you')
    expect(nextStep(state({ company: 'Kigali Bakes', modelReady: true }))).toBe('you')
  })

  it('does not take spaces for a name', () => {
    expect(nextStep(state({ company: '   ', owner: ' \t ' }))).toBe('you')
  })

  it('a first run closed at the third step opens again at the third step', () => {
    expect(nextStep(state({ ...NAMED, modelReady: true }))).toBe('meet')
  })

  it('the model step cannot be passed until an Agent can answer', () => {
    expect(nextStep(state({ ...NAMED, modelReady: false }))).toBe('model')
  })

  it('an Owner who already has a Company never sees the welcome', () => {
    expect(nextStep(state({ done: true }))).toBe('done')
    expect(nextStep(state({ ...NAMED, done: true }))).toBe('done')
  })
})
