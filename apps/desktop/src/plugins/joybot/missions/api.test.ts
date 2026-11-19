import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindBrainApi, type Rest } from '../brain/api'

import { missionsApi, saidWhy } from './api'

const WIRE_MISSION = {
  id: 3,
  sentence: 'Compare two cake-box suppliers and recommend one',
  workspace_id: 1,
  lead: 'default',
  model: '',
  state: 'working',
  finish_line: 'A one-page recommendation with sources.',
  reviewer: 'teta',
  started_at: '2026-11-17T09:00:00Z',
  planned_at: '2026-11-17T09:02:00Z',
  ended_at: null,
  owners_call: null,
  plan_refusal: '',
  plan_refusals: 2,
  round: 2
}

const MISSION = {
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
  planRefusals: 2,
  round: 2
}

const WIRE_STATE = {
  status: 'done',
  started_at: '2026-11-17T09:03:00Z',
  ended_at: '2026-11-17T09:09:00Z',
  result: 'Three suppliers found.',
  summary: 'Found three, all with prices.',
  files: ['D:/data/kanban/attachments/t_1/report.md'],
  failed_reason: null,
  paused_for: null
}

const wireTask = (over: Record<string, unknown> = {}) => ({
  position: 1,
  title: 'Find three suppliers',
  agent: 'frank',
  kind: 'task',
  what: 'Search for cake-box suppliers in Kigali.',
  finish_line: 'Three suppliers with prices.',
  after: [],
  state: WIRE_STATE,
  ...over
})

const WIRE_COST = {
  company: 0.42,
  by_agent: { frank: 0.42 },
  unpriced_calls: 1,
  unpriced_models: ['new-model'],
  unpriced_by_agent: { teta: 1 },
  on_plan_calls: 2,
  on_plan_by_agent: { shema: 2 }
}

const WIRE_PAGE = {
  mission: WIRE_MISSION,
  board: true,
  waiting_reason: 'budget',
  tasks: [wireTask(), wireTask({ position: 2, title: 'Compare the prices', agent: 'shema', after: [1], state: null })],
  review: wireTask({ position: 3, title: 'Review', agent: 'teta', kind: 'review', what: '', after: [1, 2], state: null }),
  verdict: { passes: false, reasons: 'Two prices have no source.' },
  cost: WIRE_COST,
  earlier: [
    {
      round: 1,
      tasks: [wireTask()],
      review: wireTask({ position: 2, title: 'Review', agent: 'teta', kind: 'review', what: '', after: [1] }),
      verdict: { passes: false, reasons: 'No sources at all.' }
    }
  ]
}

let rest: ReturnType<typeof vi.fn>

beforeEach(() => {
  rest = vi.fn()
  bindBrainApi(rest as unknown as Rest)
})

describe('missionsApi', () => {
  it("reads one Mission's page into the screen's shape", async () => {
    rest.mockResolvedValue(WIRE_PAGE)

    const page = await missionsApi.page(3)

    expect(rest).toHaveBeenCalledWith('/missions/3?profile=default', undefined)
    expect(page.mission).toEqual(MISSION)
    expect(page.board).toBe(true)
    expect(page.waitingReason).toBe('budget')
    expect(page.tasks[0]).toEqual({
      position: 1,
      title: 'Find three suppliers',
      agent: 'frank',
      kind: 'task',
      what: 'Search for cake-box suppliers in Kigali.',
      finishLine: 'Three suppliers with prices.',
      after: [],
      now: {
        status: 'done',
        startedAt: '2026-11-17T09:03:00Z',
        endedAt: '2026-11-17T09:09:00Z',
        result: 'Three suppliers found.',
        summary: 'Found three, all with prices.',
        files: ['D:/data/kanban/attachments/t_1/report.md'],
        failedReason: null,
        pausedFor: null
      }
    })
    // A Task the task board could not be read for has no state at all: never a guess.
    expect(page.tasks[1].now).toBeNull()
    expect(page.review).toMatchObject({ kind: 'review', agent: 'teta', after: [1, 2], now: null })
    expect(page.verdict).toEqual({ passes: false, reasons: 'Two prices have no source.' })
    expect(page.cost).toEqual({
      company: 0.42,
      byAgent: { frank: 0.42 },
      unpricedCalls: 1,
      unpricedModels: ['new-model'],
      unpricedByAgent: { teta: 1 },
      onPlanCalls: 2,
      onPlanByAgent: { shema: 2 }
    })
  })

  it('reads the rounds before this one of a Mission that was sent back', async () => {
    rest.mockResolvedValue(WIRE_PAGE)

    const page = await missionsApi.page(3)

    expect(page.mission.round).toBe(2)
    expect(page.earlier).toHaveLength(1)
    expect(page.earlier[0]).toMatchObject({ round: 1, verdict: { passes: false, reasons: 'No sources at all.' } })
    expect(page.earlier[0].tasks[0]).toMatchObject({ title: 'Find three suppliers', now: { status: 'done' } })
    expect(page.earlier[0].review).toMatchObject({ kind: 'review', agent: 'teta' })
  })

  it('reads a Mission that has no Plan yet', async () => {
    rest.mockResolvedValue({ ...WIRE_PAGE, tasks: [], review: null, verdict: null, waiting_reason: null })

    const page = await missionsApi.page(3)

    expect([page.tasks, page.review, page.verdict, page.waitingReason]).toEqual([[], null, null, null])
  })

  it('lists the Missions, each in one line, from the start of the Owner\'s own day', async () => {
    rest.mockResolvedValue({
      board: true,
      missions: [
        {
          mission: WIRE_MISSION,
          board: true,
          waiting_reason: null,
          tasks_total: 3,
          tasks_done: 2,
          working: ['frank'],
          reviewer: 'teta'
        }
      ]
    })

    const listed = await missionsApi.list('2026-11-16T22:00:00Z')

    expect(rest).toHaveBeenCalledWith('/missions?today_from=2026-11-16T22%3A00%3A00Z&profile=default', undefined)
    expect(listed).toEqual({
      board: true,
      missions: [{ mission: MISSION, board: true, waitingReason: null, tasksTotal: 3, tasksDone: 2, working: ['frank'], reviewer: 'teta' }]
    })
  })

  it('states a Mission and hands back the brief for its Lead', async () => {
    rest.mockResolvedValue({ mission: { ...WIRE_MISSION, state: 'planning' }, brief: 'JoyBot: the Owner gives you Mission 3…' })

    const started = await missionsApi.start({ sentence: 'Compare two suppliers', workspaceId: 1, lead: 'frank' })

    expect(rest).toHaveBeenCalledWith('/missions?profile=default', {
      method: 'POST',
      body: { sentence: 'Compare two suppliers', workspace_id: 1, lead: 'frank' }
    })
    expect(started.mission.state).toBe('planning')
    expect(started.brief).toBe('JoyBot: the Owner gives you Mission 3…')
  })

  it('names a model for every Task only when one was chosen', async () => {
    rest.mockResolvedValue({ mission: WIRE_MISSION, brief: 'b' })

    await missionsApi.start({ sentence: 'Compare', workspaceId: 1, lead: 'default', model: 'strong/model' })

    expect(rest.mock.calls[0][1].body).toEqual({ sentence: 'Compare', workspace_id: 1, lead: 'default', model: 'strong/model' })
  })

  it('stops a Mission and gives the page as it is afterwards', async () => {
    rest.mockResolvedValue({ ...WIRE_PAGE, mission: { ...WIRE_MISSION, state: 'stopped' } })

    const page = await missionsApi.stop(3)

    expect(rest).toHaveBeenCalledWith('/missions/3/stop?profile=default', { method: 'POST' })
    expect(page.mission.state).toBe('stopped')
  })

  it("gives the Owner's call and hands back the brief for the Lead", async () => {
    rest.mockResolvedValue({ mission: { ...WIRE_MISSION, state: 'accepted' }, brief: 'The Owner accepted Mission 3…' })

    const accepted = await missionsApi.accept(3)

    expect(rest).toHaveBeenCalledWith('/missions/3/accept?profile=default', { method: 'POST' })
    expect([accepted.mission.state, accepted.brief]).toEqual(['accepted', 'The Owner accepted Mission 3…'])

    rest.mockResolvedValue({ mission: { ...WIRE_MISSION, state: 'sent_back' }, brief: 'The Owner sent Mission 3 back…' })
    const sentBack = await missionsApi.sendBack(3)

    expect(rest).toHaveBeenLastCalledWith('/missions/3/send-back?profile=default', { method: 'POST' })
    expect(sentBack.brief).toBe('The Owner sent Mission 3 back…')
  })

  it('reads a Mission from an add-on that did not count refused Plans yet', async () => {
    const { plan_refusals: _left_out, round: _nor_this, ...older } = WIRE_MISSION
    const { earlier: _nor_these, ...olderPage } = WIRE_PAGE

    rest.mockResolvedValue({ ...olderPage, mission: older })

    const page = await missionsApi.page(3)

    expect([page.mission.planRefusals, page.mission.round, page.earlier]).toEqual([0, 1, []])
  })
})

describe('saidWhy', () => {
  it("gives the engine's own sentence for something it refused or could not find", () => {
    expect(saidWhy(new Error('422: {"detail":"A Mission is stated in 1 to 2,000 characters."}'))).toBe(
      'A Mission is stated in 1 to 2,000 characters.'
    )
    expect(saidWhy(new Error(`Error invoking remote method 'hermes:api': Error: 409: {"detail":"Mission 3 was already accepted."}`))).toBe(
      'Mission 3 was already accepted.'
    )
    expect(saidWhy(new Error('404: {"detail":"There is no Mission 9."}'))).toBe('There is no Mission 9.')
  })

  it('gives null for anything else, so the screen says it in its own words', () => {
    expect(saidWhy(new Error('503: {"detail":"The Brain could not be reached."}'))).toBeNull()
    expect(saidWhy(new Error('500: Internal Server Error'))).toBeNull()
    expect(saidWhy(new Error('422: {"detail":[{"msg":"field required"}]}'))).toBeNull()
    expect(saidWhy(null)).toBeNull()
  })
})
