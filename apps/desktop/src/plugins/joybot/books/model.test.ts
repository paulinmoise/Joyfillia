import { describe, expect, it } from 'vitest'

import type { ApprovalRequest } from './api'
import { agoLabel, budgetReasons, dollars, kindLabel, outcomeLabel, parseBudget, share, spentLabel, unpricedReason } from './model'

const NOW = new Date('2026-11-16T10:00:00Z').getTime()

const request = (over: Partial<ApprovalRequest> = {}): ApprovalRequest => ({
  id: '1',
  callId: 't1',
  agentId: 'frank',
  sessionId: 's1',
  kind: 'email',
  summary: 'Email to anna@example.com: Quote',
  to: 'anna@example.com',
  subject: 'Quote',
  body: 'Dear Anna',
  command: 'agentmail send',
  askedAt: '2026-11-16T09:56:00Z',
  outcome: null,
  decidedAt: null,
  ...over
})

describe('dollars', () => {
  it('writes an amount with a dollar sign and two decimals', () => {
    expect(dollars(0.416)).toBe('$0.42')
    expect(dollars(12)).toBe('$12.00')
    expect(dollars(0)).toBe('$0.00')
    expect(dollars(1250.5)).toBe('$1,250.50')
  })

  it('says "under a cent" for spending too small to show, never $0.00', () => {
    expect(dollars(0.0031)).toBe('under $0.01')
  })
})

describe('agoLabel', () => {
  it.each([
    ['2026-11-16T09:59:40Z', 'just now'],
    ['2026-11-16T09:56:00Z', '4 min ago'],
    ['2026-11-16T09:00:30Z', '59 min ago'],
    ['2026-11-16T08:00:00Z', '2 h ago'],
    ['2026-11-15T09:00:00Z', '25 h ago']
  ])('%s reads as "%s"', (askedAt, label) => {
    expect(agoLabel(askedAt, NOW)).toBe(label)
  })

  it('reads a time from the future, or one it cannot read, as just now', () => {
    expect(agoLabel('2026-11-16T10:05:00Z', NOW)).toBe('just now')
    expect(agoLabel('not a time', NOW)).toBe('just now')
  })
})

describe('labels', () => {
  it('names every kind of send', () => {
    expect((['email', 'message', 'web', 'tool', 'handoff'] as const).map(kindLabel)).toEqual([
      'Email',
      'Message',
      'Web request',
      'Connected app',
      'Hand-off'
    ])
  })

  it('says what became of every request', () => {
    const at = { decidedAt: '2026-11-16T09:58:00Z' }

    expect(outcomeLabel(request({ outcome: 'approved', ...at }), NOW)).toBe('You approved it 2 min ago')
    expect(outcomeLabel(request({ outcome: 'declined', ...at }), NOW)).toBe('You declined it 2 min ago')
    expect(outcomeLabel(request({ outcome: 'timed_out', ...at }), NOW)).toBe('Nobody answered within a day')
    expect(outcomeLabel(request({ outcome: 'cancelled', ...at }), NOW)).toBe('Cancelled before you answered')
    expect(outcomeLabel(request({ outcome: 'lost', ...at }), NOW)).toBe('Lost when the engine restarted. Press Discard in the conversation, then ask again')
    expect(outcomeLabel(request({ outcome: 'unattended', ...at }), NOW)).toBe('Refused: asked from a schedule, where nobody could answer')
    expect(outcomeLabel(request({ outcome: 'in_task', ...at }), NOW)).toBe(
      'Refused: asked from inside a Task. Nothing leaves your Company from a Task'
    )
    expect(outcomeLabel(request(), NOW)).toBe('Waiting for you')
  })
})

describe('parseBudget', () => {
  it('reads what the Owner typed as an amount', () => {
    expect(parseBudget('2.50')).toBe(2.5)
    expect(parseBudget(' $3 ')).toBe(3)
    expect(parseBudget('1,250')).toBe(1250)
  })

  it('reads an empty box as no limit', () => {
    expect(parseBudget('')).toBeNull()
    expect(parseBudget('   ')).toBeNull()
  })

  it('hands anything else to the engine as typed, for the engine to refuse in its own words', () => {
    expect(parseBudget('lots')).toBe('lots')
    expect(parseBudget('-3')).toBe(-3)
  })
})

describe('share', () => {
  it('is how much of a Budget is used, between 0 and 1', () => {
    expect(share(0.5, 2)).toBe(0.25)
    expect(share(3, 2)).toBe(1)
    expect(share(0, 2)).toBe(0)
  })

  it('is nothing to draw when there is no limit', () => {
    expect(share(0.5, null)).toBeNull()
  })
})

describe('budgetReasons', () => {
  const names = { frank: 'Frank', default: 'Stella' }

  const spend = { company: 1, byAgent: {}, unpricedCalls: 0, unpricedModels: [], unpricedByAgent: {},
  onPlanCalls: 0,
  onPlanByAgent: {}, budgets: { companyPerDay: 2, agentPerDay: 1 } }

  it('says nothing while nobody is paused', () => {
    expect(budgetReasons({ ...spend, reached: null, pausedAgents: [] }, names)).toEqual([])
  })

  it('says the Company Budget is used up, once, whoever is paused by it', () => {
    const reached = { which: 'company' as const, budget: 2, spent: 2.03 }

    expect(budgetReasons({ ...spend, reached, pausedAgents: ['default', 'frank'] }, names)).toEqual(["Today's Company Budget is used up."])
  })

  it('names each Agent that used up its own Budget, by the name the Owner knows', () => {
    expect(budgetReasons({ ...spend, reached: null, pausedAgents: ['frank', 'gone'] }, names)).toEqual([
      "Frank has used up today's Budget.",
      "gone has used up today's Budget."
    ])
  })
})

describe('spentLabel', () => {
  it('is the amount when every call had a price', () => {
    expect(spentLabel(0.42, 0)).toBe('$0.42')
    expect(spentLabel(0, 0)).toBe('$0.00')
  })

  it('never shows $0.00 for calls whose price is not known', () => {
    expect(spentLabel(0, 3)).toBe('3 calls not priced')
    expect(spentLabel(0, 1)).toBe('1 call not priced')
  })

  it('says what was counted and what could not be', () => {
    expect(spentLabel(0.42, 2)).toBe('$0.42 + 2 not priced')
  })

  it('names calls made on a plan, and never shows $0.00 beside them', () => {
    expect(spentLabel(0.42, 0, 12)).toBe('$0.42 + 12 on your plan')
    expect(spentLabel(0, 0, 12)).toBe('12 calls on your plan')
    expect(spentLabel(0, 0, 1)).toBe('1 call on your plan')
    expect(spentLabel(0.42, 2, 12)).toBe('$0.42 + 12 on your plan + 2 not priced')
    expect(spentLabel(0, 2, 12)).toBe('12 calls on your plan + 2 not priced')
  })
})

describe('unpricedReason', () => {
  const spend = {
    company: 0,
    byAgent: {},
    unpricedCalls: 0,
    unpricedModels: [],
    unpricedByAgent: {},
  onPlanCalls: 0,
  onPlanByAgent: {},
    budgets: { companyPerDay: 2, agentPerDay: 1 },
    reached: null,
    pausedAgents: []
  }

  it('says nothing while every call has a price', () => {
    expect(unpricedReason(spend)).toBeNull()
  })

  it('tells the Owner that no Budget counts calls without a price', () => {
    expect(unpricedReason({ ...spend, unpricedCalls: 3 })).toBe(
      '3 calls today have no known price, so no Budget counts them.'
    )
    expect(unpricedReason({ ...spend, unpricedCalls: 1 })).toBe('1 call today has no known price, so no Budget counts it.')
  })
})

describe('a send that ran without the Owner being asked', () => {
  it('is said plainly, not shown as waiting', () => {
    expect(outcomeLabel(request({ outcome: 'unasked', decidedAt: '2026-11-16T09:58:00Z' }), NOW)).toBe(
      'Ran without asking you: approvals were switched off at that moment'
    )
  })
})

describe('a send refused because approvals were switched off', () => {
  it('says so', () => {
    expect(outcomeLabel(request({ outcome: 'approvals_off', decidedAt: '2026-11-16T09:58:00Z' }), NOW)).toBe(
      'Refused: approvals were switched off, so you would not have been asked'
    )
  })
})

describe('a card of the wall around a team’s worker', () => {
  it('has its own tag and head, not the hidden history’s', async () => {
    const { historyHead, tagLabel } = await import('./model')
    const wall = request({ kind: 'folder', hold: true, wall: true, summary: "Something changed outside Frank's copy while it worked" })

    expect(tagLabel(wall)).toBe('Outside its copy')
    expect(historyHead(wall, 'Frank')).toBe("Something changed outside Frank's copy while it worked")
    expect(tagLabel(request({ kind: 'folder', hold: true }))).toBe('Hidden history')
  })
})
