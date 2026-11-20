import { describe, expect, it } from 'vitest'

import { onPlan } from './planRuns'

const list = [
  { id: 'u1', role: 'user', timestamp: 1000 },
  { id: 'a1', role: 'assistant', timestamp: 1040 },
  { id: 'u2', role: 'user', timestamp: 2000 },
  { id: 'a2', role: 'assistant', timestamp: 2030 },
  { id: 'a3', role: 'assistant', timestamp: 2060 }
]

describe('whether a reply was thought on the plan', () => {
  it('is yes when a run started between the Owner\'s message and the reply', () => {
    expect(onPlan(list, 'a1', [1002])).toBe(true)
  })

  it('is no for a reply of another turn, before or after the run', () => {
    expect(onPlan(list, 'a2', [1002])).toBe(false)
    expect(onPlan(list, 'a1', [2001])).toBe(false)
  })

  it('holds for every message of the same reply', () => {
    expect(onPlan(list, 'a2', [2001])).toBe(true)
    expect(onPlan(list, 'a3', [2001])).toBe(true)
  })

  it('allows the few seconds between the two clocks', () => {
    expect(onPlan(list, 'a1', [997])).toBe(true)
    expect(onPlan(list, 'a1', [990])).toBe(false)
  })

  it('is no when nothing is known: no runs, no such message, no time', () => {
    expect(onPlan(list, 'a1', [])).toBe(false)
    expect(onPlan(list, 'nobody', [1002])).toBe(false)
    expect(onPlan([{ id: 'a0', role: 'assistant', timestamp: 500 }], 'a0', [499])).toBe(false)
  })
})
