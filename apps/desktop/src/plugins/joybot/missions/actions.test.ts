import { beforeEach, describe, expect, it, type Mock, vi } from 'vitest'

import { decideMission, type MissionDeps, startMission } from './actions'
import type { Mission } from './api'

const mission = (over: Partial<Mission> = {}): Mission => ({
  id: 3,
  sentence: 'Compare two suppliers',
  workspaceId: 1,
  lead: 'frank',
  model: '',
  state: 'planning',
  finishLine: '',
  reviewer: '',
  startedAt: '2026-11-17T09:00:00Z',
  plannedAt: null,
  endedAt: null,
  ownersCall: null,
  planRefusal: '',
  planRefusals: 0,
  round: 1,
  ...over
})

let deps: { [K in keyof MissionDeps]: Mock<MissionDeps[K]> }
let order: string[]

const ASKED = { sentence: '  Compare two suppliers ', workspaceId: 1, lead: 'frank', leadName: 'Frank' }

beforeEach(() => {
  order = []
  deps = {
    start: vi.fn(async () => (order.push('start'), { mission: mission(), brief: 'JoyBot: the Owner gives you Mission 3…' })),
    accept: vi.fn(async () => (order.push('accept'), { mission: mission({ state: 'accepted' }), brief: 'The Owner accepted Mission 3…' })),
    sendBack: vi.fn(async () => (order.push('sendBack'), { mission: mission({ state: 'sent_back' }), brief: 'The Owner sent Mission 3 back…' })),
    send: vi.fn(async () => void order.push('send')),
    canAnswer: vi.fn(async () => (order.push('canAnswer'), true)),
    tell: vi.fn()
  }
})

describe('startMission', () => {
  it('opens the Mission, then sends its brief to the Lead, once', async () => {
    const started = await startMission(ASKED, deps)

    expect(order).toEqual(['canAnswer', 'start', 'send'])
    expect(deps.canAnswer).toHaveBeenCalledWith('frank')
    expect(deps.start).toHaveBeenCalledWith({ sentence: 'Compare two suppliers', workspaceId: 1, lead: 'frank' })
    expect(deps.send).toHaveBeenCalledTimes(1)
    expect(deps.send).toHaveBeenCalledWith('frank', 'JoyBot: the Owner gives you Mission 3…')
    expect(started).toEqual({ ok: true, mission: mission(), delivered: true })
    expect(deps.tell).not.toHaveBeenCalled()
  })

  it('sends nothing to anyone when the engine refuses the Mission, and says why in its words', async () => {
    deps.start.mockRejectedValue(new Error('422: {"detail":"A Mission needs its Lead and at least one other Agent. Add a Member to Bakery on the Brain screen first."}'))

    const started = await startMission(ASKED, deps)

    expect(started).toEqual({
      ok: false,
      refused: 'A Mission needs its Lead and at least one other Agent. Add a Member to Bakery on the Brain screen first.'
    })
    expect(deps.send).not.toHaveBeenCalled()
  })

  it('sends nothing when the engine cannot be reached, and has no sentence of its own for it', async () => {
    deps.start.mockRejectedValue(new Error('503: {"detail":"The Brain could not be reached."}'))

    expect(await startMission(ASKED, deps)).toEqual({ ok: false, refused: null })
    expect(deps.send).not.toHaveBeenCalled()
  })

  it('tells the Owner when the brief did not reach the Lead: the Mission exists and nobody is planning it', async () => {
    deps.send.mockRejectedValue(new Error('the conversation did not open'))

    const started = await startMission(ASKED, deps)

    expect(started).toEqual({ ok: true, mission: mission(), delivered: false })
    expect(deps.tell).toHaveBeenCalledWith(
      "Mission 3 was created, but the request to plan it may not have reached Frank. Look in Frank's conversation first: if it is not there, it is waiting in the message box for you to send. Or stop the Mission."
    )
    expect(deps.send).toHaveBeenCalledTimes(1) // never sent a second time: that would be a second paid call
  })

  it('opens no Mission while its Lead cannot answer: no model is connected', async () => {
    deps.canAnswer.mockResolvedValue(false)

    expect(await startMission(ASKED, deps)).toEqual({ ok: false, refused: null, noModel: true })
    expect(deps.start).not.toHaveBeenCalled()
    expect(deps.send).not.toHaveBeenCalled()
  })

  it('opens no Mission when it cannot be told whether the Lead can answer', async () => {
    deps.canAnswer.mockRejectedValue(new Error('the engine did not answer'))

    expect(await startMission(ASKED, deps)).toEqual({ ok: false, refused: null })
    expect(deps.start).not.toHaveBeenCalled()
  })

  it('names a model for every Task only when one was chosen', async () => {
    await startMission({ ...ASKED, model: ' strong/model ' }, deps)

    expect(deps.start).toHaveBeenCalledWith({ sentence: 'Compare two suppliers', workspaceId: 1, lead: 'frank', model: 'strong/model' })
  })
})

describe('decideMission', () => {
  it('accepts, then asks the Lead once to email the result', async () => {
    const decided = await decideMission(mission({ state: 'for_owner' }), 'accept', 'Frank', deps)

    expect(order).toEqual(['accept', 'send']) // the Lead planned this Mission: it is not asked again whether it can answer
    expect(deps.accept).toHaveBeenCalledWith(3)
    expect(deps.send).toHaveBeenCalledWith('frank', 'The Owner accepted Mission 3…')
    expect(decided).toEqual({ ok: true, mission: mission({ state: 'accepted' }), delivered: true })
  })

  it("sends back, then gives the Lead the reviewer's reasons", async () => {
    const decided = await decideMission(mission({ state: 'for_owner' }), 'send-back', 'Frank', deps)

    expect(order).toEqual(['sendBack', 'send'])
    expect(deps.send).toHaveBeenCalledWith('frank', 'The Owner sent Mission 3 back…')
    expect(decided).toMatchObject({ ok: true, delivered: true })
    expect(deps.accept).not.toHaveBeenCalled()
  })

  it('sends the Lead nothing when the engine says it is not the Owner\'s to decide', async () => {
    deps.accept.mockRejectedValue(new Error('409: {"detail":"Mission 3 was already accepted."}'))

    expect(await decideMission(mission(), 'accept', 'Frank', deps)).toEqual({ ok: false, refused: 'Mission 3 was already accepted.' })
    expect(deps.send).not.toHaveBeenCalled()
  })

  it('tells the Owner when the decision was kept but the Lead was not reached', async () => {
    deps.send.mockRejectedValue(new Error('the message box did not take the message in time'))

    const decided = await decideMission(mission({ state: 'for_owner' }), 'accept', 'Frank', deps)

    expect(decided).toMatchObject({ ok: true, delivered: false })
    expect(deps.tell).toHaveBeenCalledWith(
      "Done, but the message may not have reached Frank. Look in Frank's conversation first: if it is not there, it is waiting in the message box for you to send."
    )
  })
})
