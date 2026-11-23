import { describe, expect, it } from 'vitest'

import { freeLine, type Licence, limitSentence, mayStart, toLicence, willBeLine } from './model'

// What `GET /licence` answers (joybot-engine/addon/joybot/licence.py, `report`).
const answer = (used: number | null, limit: number | null, may = true, sentence: null | string = null) => ({ used, limit, may, sentence })

const wire = (over: Record<string, unknown> = {}) => ({
  pro: false,
  workspaces: answer(2, 3),
  agents: answer(1, 4),
  sessions: answer(null, 5),
  workers: answer(null, 3),
  ...over
})

const free = (over: Record<string, unknown> = {}): Licence => toLicence(wire(over)) as Licence

describe('toLicence', () => {
  it('reads what the add-on answers', () => {
    expect(toLicence(wire())).toEqual({
      pro: false,
      workspaces: { used: 2, limit: 3, may: true, sentence: null },
      agents: { used: 1, limit: 4, may: true, sentence: null },
      sessions: { used: null, limit: 5, may: true, sentence: null },
      workers: { used: null, limit: 3, may: true, sentence: null }
    })
  })

  it.each([null, 'free', 3, {}, wire({ workspaces: null }), wire({ pro: 'yes' }), wire({ agents: answer(1, 4, 'yes' as never) })])(
    'reads anything else as no answer, never as a licence (%#)',
    bad => {
      expect(toLicence(bad)).toBeNull()
    }
  )

  it('does not take a "no" that has no sentence for a "no" the Owner can read', () => {
    expect(toLicence(wire({ sessions: answer(5, 5, false, null) }))).toBeNull()
  })
})

describe("the Free line under Home's Workspaces", () => {
  it('says where the Owner stands, as drawn on JF-04', () => {
    expect(freeLine(free())).toBe('2 of 3 Workspaces on Free')
  })

  it('reads the same at the limit, and the Workspaces may not be made then', () => {
    const atLimit = free({ workspaces: answer(3, 3, false, 'On Free, you can have 3 Workspaces. Get Pro for more.') })

    expect(freeLine(atLimit)).toBe('3 of 3 Workspaces on Free')
    expect(atLimit.workspaces.may).toBe(false)
  })

  it('keeps a count over the limit as it is, when Pro has ended', () => {
    expect(freeLine(free({ workspaces: answer(11, 3, false, 'x') }))).toBe('11 of 3 Workspaces on Free')
  })

  it('is not shown on Pro, nor before the add-on has answered', () => {
    expect(freeLine(free({ pro: true, workspaces: answer(11, null) }))).toBeNull()
    expect(freeLine(null)).toBeNull()
  })
})

describe('the line in New Workspace, as drawn on JF-05', () => {
  it('counts the Workspace about to be made', () => {
    expect(willBeLine(free())).toBe('This will be 3 of 3 Workspaces on Free')
    expect(willBeLine(free({ workspaces: answer(0, 3) }))).toBe('This will be 1 of 3 Workspaces on Free')
  })

  it('is not shown on Pro, at the limit (the dialog says why instead), or before an answer', () => {
    expect(willBeLine(free({ pro: true, workspaces: answer(5, null) }))).toBeNull()
    expect(willBeLine(free({ workspaces: answer(3, 3, false, 'No.') }))).toBeNull()
    expect(willBeLine(null)).toBeNull()
  })
})

describe('mayStart, the check before a step the plugin runs itself', () => {
  it('lets a step run when the add-on says it may', () => {
    expect(mayStart(free(), 'agents')).toEqual({ may: true })
  })

  it("gives the add-on's own sentence when it does not", () => {
    const sentence = 'On Free, you can have 4 Agents, the Chief of Staff included. Get Pro for more.'

    expect(mayStart(free({ agents: answer(4, 4, false, sentence) }), 'agents')).toEqual({ may: false, sentence })
  })

  it('does not stop a step because the add-on could not be asked: a check, not a wall', () => {
    expect(mayStart(null, 'agents')).toEqual({ may: true })
    expect(mayStart(null, 'sessions')).toEqual({ may: true })
  })
})

describe('limitSentence', () => {
  const refused = (words: string, status = 402) => new Error(`POST /workspaces ${status}: ${JSON.stringify({ detail: words })}`)

  it("takes the add-on's sentence out of a refused door", () => {
    expect(limitSentence(refused('On Free, you can have 3 Workspaces. Get Pro for more.'))).toBe(
      'On Free, you can have 3 Workspaces. Get Pro for more.'
    )
  })

  it('leaves a mistake (422) and anything else to the screen that knows it', () => {
    expect(limitSentence(refused('Give the Workspace a name first.', 422))).toBeNull()
    expect(limitSentence(new Error('network down'))).toBeNull()
    expect(limitSentence('402')).toBeNull()
  })
})
