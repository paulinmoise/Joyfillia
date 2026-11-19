import { describe, expect, it } from 'vitest'

import type { Mission, MissionCost, MissionLine, MissionPage, MissionState, MissionTask, TaskNow } from './api'
import {
  canDecide,
  canStop,
  costLabel,
  handedBack,
  isFinished,
  lineLabel,
  needsOwner,
  pageLine,
  planningStopped,
  planOverdue,
  REFUSALS_MOST,
  taskLabel,
  verdictLabel
} from './model'

const NAMES = { default: 'Stella', frank: 'Frank', shema: 'Shema', teta: 'Teta' }

const mission = (over: Partial<Mission> = {}): Mission => ({
  id: 3,
  sentence: 'Compare two cake-box suppliers and recommend one',
  workspaceId: 1,
  lead: 'default',
  model: '',
  state: 'working',
  finishLine: 'A one-page recommendation with sources.',
  reviewer: 'teta',
  startedAt: '2026-11-17T09:00:00Z',
  plannedAt: '2026-11-17T09:02:00Z',
  endedAt: null,
  ownersCall: null,
  planRefusal: '',
  planRefusals: 0,
  round: 1,
  ...over
})

const line = (state: MissionState, over: Partial<MissionLine> = {}, of: Partial<Mission> = {}): MissionLine => ({
  mission: mission({ state, ...of }),
  board: true,
  waitingReason: null,
  tasksTotal: 3,
  tasksDone: 2,
  working: [],
  reviewer: 'teta',
  ...over
})

const now = (over: Partial<TaskNow> = {}): TaskNow => ({
  status: 'running',
  startedAt: null,
  endedAt: null,
  result: '',
  summary: '',
  files: [],
  failedReason: null,
  pausedFor: null,
  ...over
})

const task = (state: null | Partial<TaskNow>): MissionTask => ({
  position: 1,
  title: 'Find three suppliers',
  agent: 'frank',
  kind: 'task',
  what: 'Search.',
  finishLine: 'Three found.',
  after: [],
  now: state && now(state)
})

const cost = (over: Partial<MissionCost> = {}): MissionCost => ({
  company: 0,
  byAgent: {},
  unpricedCalls: 0,
  unpricedModels: [],
  unpricedByAgent: {},
  onPlanCalls: 0,
  onPlanByAgent: {},
  ...over
})

const page = (state: MissionState, over: Partial<MissionPage> = {}, of: Partial<Mission> = {}): MissionPage => ({
  mission: mission({ state, ...of }),
  board: true,
  waitingReason: null,
  tasks: [],
  review: null,
  verdict: null,
  cost: cost(),
  earlier: [],
  ...over
})

describe('lineLabel', () => {
  it('says each state of a Mission in one line', () => {
    expect(lineLabel(line('planning', { tasksTotal: 0, tasksDone: 0 }), NAMES)).toBe('Planning')
    expect(lineLabel(line('working', { working: ['frank'] }), NAMES)).toBe('2 of 3 Tasks done · Frank is working')
    expect(lineLabel(line('working', { working: ['frank', 'shema'] }), NAMES)).toBe('2 of 3 Tasks done · 2 Agents are working')
    expect(lineLabel(line('working'), NAMES)).toBe('2 of 3 Tasks done')
    expect(lineLabel(line('in_review'), NAMES)).toBe('In Review with Teta')
    expect(lineLabel(line('for_owner'), NAMES)).toBe('Yours to decide')
    expect(lineLabel(line('accepted'), NAMES)).toBe('Accepted')
    expect(lineLabel(line('sent_back'), NAMES)).toBe('Sent back to Stella')
    expect(lineLabel(line('stopped'), NAMES)).toBe('Stopped')
    expect(lineLabel(line('failed'), NAMES)).toBe('A Task failed')
  })

  it('says what a Mission waits for instead of how far it is', () => {
    expect(lineLabel(line('working', { waitingReason: 'budget', working: ['frank'] }), NAMES)).toBe('Waiting for a Budget')
    expect(lineLabel(line('in_review', { waitingReason: 'budget' }), NAMES)).toBe('Waiting for a Budget')
    expect(lineLabel(line('working', { waitingReason: 'approvals_off' }), NAMES)).toBe('Waiting: approvals are switched off')
  })

  it('never shows a Mission as working when one of its Tasks failed', () => {
    const failed = lineLabel(line('failed', { working: ['frank'], tasksDone: 1 }), NAMES)

    expect(failed).toBe('A Task failed')
    expect(failed).not.toMatch(/working|Tasks done/)
  })

  it('names an Agent that has left by its id', () => {
    expect(lineLabel(line('in_review', { reviewer: 'ganza' }), NAMES)).toBe('In Review with ganza')
    expect(lineLabel(line('working', { working: ['ganza'] }), NAMES)).toBe('2 of 3 Tasks done · ganza is working')
  })

  it('says so when the task board could not be read', () => {
    expect(lineLabel(line('in_review', { board: false }), NAMES)).toBe('In Review with Teta (as last seen)')
    // What is finished, or not on the board yet, needs no board to be known.
    expect(lineLabel(line('stopped', { board: false }), NAMES)).toBe('Stopped')
    expect(lineLabel(line('accepted', { board: false }), NAMES)).toBe('Accepted')
  })

  it('says planning stopped once five Plans were refused', () => {
    expect(lineLabel(line('planning', {}, { planRefusals: REFUSALS_MOST }), NAMES)).toBe('Planning stopped')
    expect(lineLabel(line('planning', {}, { planRefusals: REFUSALS_MOST - 1 }), NAMES)).toBe('Planning')
    expect(planningStopped(mission({ state: 'working', planRefusals: REFUSALS_MOST }))).toBe(false)
    // A Mission that was sent back is planned again, and that can stop the same way.
    expect(lineLabel(line('sent_back', {}, { planRefusals: REFUSALS_MOST }), NAMES)).toBe('Planning stopped')
    expect(needsOwner(line('sent_back', {}, { planRefusals: REFUSALS_MOST }))).toBe(true)
  })
})

describe('needsOwner', () => {
  it('is true for a Mission only the Owner can move on', () => {
    expect(needsOwner(line('for_owner'))).toBe(true)
    expect(needsOwner(line('failed'))).toBe(true)
    expect(needsOwner(line('planning', {}, { planRefusals: REFUSALS_MOST }))).toBe(true)

    for (const state of ['planning', 'working', 'in_review', 'accepted', 'sent_back', 'stopped'] as const) {
      expect(needsOwner(line(state))).toBe(false)
    }
  })
})

describe('taskLabel', () => {
  it('says each state of a Task', () => {
    expect(taskLabel(task({ status: 'waiting' }))).toBe('Waiting for earlier Tasks')
    expect(taskLabel(task({ status: 'ready' }))).toBe('Ready to start')
    expect(taskLabel(task({ status: 'running' }))).toBe('Working')
    expect(taskLabel(task({ status: 'done' }))).toBe('Done')
    expect(taskLabel(task({ status: 'stopped' }))).toBe('Stopped')
  })

  it('says why a Task failed', () => {
    expect(taskLabel(task({ status: 'failed', failedReason: 'crashed' }))).toBe('Failed: it broke off and was not finished')
    expect(taskLabel(task({ status: 'failed', failedReason: 'timed_out' }))).toBe('Failed: it ran too long')
    expect(taskLabel(task({ status: 'failed', failedReason: 'could_not_start' }))).toBe('Failed: it could not start')
    expect(taskLabel(task({ status: 'failed', failedReason: 'asked_for_help' }))).toBe('Stopped: the Agent asked for help')
    expect(taskLabel(task({ status: 'failed', failedReason: 'missing' }))).toBe('Failed: it is no longer on the task board')
    expect(taskLabel(task({ status: 'failed', failedReason: 'parked' }))).toBe('Failed')
    expect(taskLabel(task({ status: 'failed', failedReason: null }))).toBe('Failed')
  })

  it('says a paused Task is paused and for what, never that it failed', () => {
    expect(taskLabel(task({ status: 'paused', pausedFor: 'budget' }))).toBe('Paused: waiting for a Budget')
    expect(taskLabel(task({ status: 'paused', pausedFor: 'approvals_off' }))).toBe('Paused: approvals are switched off')
    expect(taskLabel(task({ status: 'paused', pausedFor: null }))).toBe('Paused: waiting for a Budget')
  })

  it('gives a Task the task board could not be read for no state at all', () => {
    expect(taskLabel(task(null))).toBe('Cannot be read right now')
  })
})

describe('handedBack', () => {
  it("is the Task's summary, else its result, else nothing", () => {
    expect(handedBack(task({ summary: 'Found three.', result: 'A long result.' }))).toBe('Found three.')
    expect(handedBack(task({ summary: ' ', result: 'A long result.' }))).toBe('A long result.')
    expect(handedBack(task({}))).toBe('')
    expect(handedBack(task(null))).toBe('')
  })
})

describe('costLabel', () => {
  it('says each kind of cost, and never $0.00 for calls that have no amount', () => {
    expect(costLabel(cost({ company: 0.42 }))).toBe('$0.42')
    expect(costLabel(cost({ company: 0.42, onPlanCalls: 12 }))).toBe('$0.42 + 12 on your plan')
    expect(costLabel(cost({ company: 0.42, unpricedCalls: 2 }))).toBe('$0.42 + 2 not priced')
    expect(costLabel(cost({ onPlanCalls: 12 }))).toBe('12 calls on your plan')
    expect(costLabel(cost({ unpricedCalls: 1 }))).toBe('1 call not priced')
    expect(costLabel(cost({ onPlanCalls: 3, unpricedCalls: 2 }))).toBe('3 calls on your plan + 2 not priced')
    expect(costLabel(cost({ company: 0.001 }))).toBe('under $0.01')
  })

  it('says nothing was spent yet, not $0.00, while no call was made', () => {
    expect(costLabel(cost())).toBe('Nothing spent yet')
  })
})

describe('verdictLabel', () => {
  it('says pass, changes, or that there is no clear verdict', () => {
    expect(verdictLabel({ passes: true, reasons: '' })).toBe('Passes')
    expect(verdictLabel({ passes: false, reasons: '' })).toBe('Needs changes')
    expect(verdictLabel({ passes: null, reasons: 'It seems fine.' })).toBe('The reviewer gave no clear verdict')
  })
})

describe("what the Owner can do with a Mission", () => {
  it("offers the Owner's call only when it is the Owner's to decide and the task board answers", () => {
    expect(canDecide(page('for_owner'))).toBe(true)
    expect(canDecide(page('for_owner', { board: false }))).toBe(false)

    for (const state of ['planning', 'working', 'in_review', 'accepted', 'sent_back', 'stopped', 'failed'] as const) {
      expect(canDecide(page(state))).toBe(false)
    }
  })

  it('offers Stop until the Mission is finished', () => {
    for (const state of ['planning', 'working', 'in_review', 'for_owner', 'sent_back', 'failed'] as const) {
      expect(canStop(page(state))).toBe(true)
    }

    expect(canStop(page('accepted'))).toBe(false)
    expect(canStop(page('stopped'))).toBe(false)
    expect([isFinished('accepted'), isFinished('stopped'), isFinished('failed'), isFinished('sent_back')]).toEqual([true, true, false, false])
  })
})

describe('pageLine', () => {
  it("gives a Mission's page the same one line the list has", () => {
    const tasks = [
      task({ status: 'done' }),
      { ...task({ status: 'running' }), position: 2, agent: 'shema' },
      { ...task({ status: 'running' }), position: 3, agent: 'shema' }
    ]

    const review = { ...task({ status: 'waiting' }), position: 4, agent: 'teta', kind: 'review' as const }
    const shown = pageLine(page('working', { tasks, review }))

    expect(shown).toMatchObject({ tasksTotal: 3, tasksDone: 1, working: ['shema'], reviewer: 'teta', board: true, waitingReason: null })
    expect(lineLabel(shown, NAMES)).toBe('1 of 3 Tasks done · Shema is working')
  })

  it('counts nothing as done or working while the task board could not be read', () => {
    const shown = pageLine(page('in_review', { board: false, tasks: [task(null), task(null)], review: task(null) }))

    expect(shown).toMatchObject({ tasksTotal: 2, tasksDone: 0, working: [], board: false })
    expect(lineLabel(shown, NAMES)).toBe('In Review with Teta (as last seen)')
  })
})

describe('a Mission that has no Plan after five minutes', () => {
  const STATED = Date.parse('2026-11-17T09:00:00Z')

  it('needs the Owner, and says so in its line', () => {
    const late = STATED + 5 * 60_000 + 1

    expect(planOverdue(mission({ state: 'planning' }), late)).toBe(true)
    expect(needsOwner(line('planning'), late)).toBe(true)
    expect(lineLabel(line('planning'), NAMES, late)).toBe('No Plan yet')
  })

  it('is given its first five minutes', () => {
    const soon = STATED + 5 * 60_000 - 1

    expect(planOverdue(mission({ state: 'planning' }), soon)).toBe(false)
    expect(needsOwner(line('planning'), soon)).toBe(false)
    expect(lineLabel(line('planning'), NAMES, soon)).toBe('Planning')
  })

  it('is only said of a Mission that is being planned for the first time, and never without a clock', () => {
    const late = STATED + 60 * 60_000

    for (const state of ['working', 'in_review', 'for_owner', 'accepted', 'sent_back', 'stopped', 'failed'] as const) {
      expect(planOverdue(mission({ state }), late)).toBe(false)
    }

    expect(planOverdue(mission({ state: 'planning', planRefusals: REFUSALS_MOST }), late)).toBe(false)
    expect(planOverdue(mission({ state: 'planning', startedAt: 'not a date' }), late)).toBe(false)
    expect(needsOwner(line('planning'))).toBe(false)
    expect(lineLabel(line('planning'), NAMES)).toBe('Planning')
  })

  it('reads its cost as not counted yet, since the calls of a Boss that has not answered are not known', () => {
    expect(costLabel(cost(), 'planning')).toBe('Not counted yet')
    expect(costLabel(cost({ company: 0.02 }), 'planning')).toBe('$0.02')
    expect(costLabel(cost(), 'working')).toBe('Nothing spent yet')
  })
})
