// JOYBOT: brief 304, slice 1. Whether a change makes an Agent ask less, and that the app's window may write only what
// never does, from any level.
import assert from 'node:assert/strict'

import { test } from 'vitest'

import { type AgentAsking, applied, type AskingChange, freedom, loosens, WINDOW_MAY_WRITE, windowMayWrite } from './asking-level'
import { socketDoorAnswer } from './socket-door'

const EVERY_LEVEL: AgentAsking[] = (['manual', 'smart'] as const).flatMap(engine =>
  [false, true].flatMap(readsOnly => [false, true].map(onPlan => ({ engine, readsOnly, onPlan }))))

const EVERY_CHANGE: AskingChange[] = [
  { kind: 'engine', to: 'manual' },
  { kind: 'engine', to: 'smart' },
  { kind: 'reads-only', to: true },
  { kind: 'reads-only', to: false },
  { kind: 'thinks', to: 'key' },
  { kind: 'thinks', to: 'plan' }
]

const at = (engine: 'manual' | 'smart', readsOnly = false, onPlan = false): AgentAsking => ({ engine, readsOnly, onPlan })

test('from the most careful: reads only, asks first, changes freely, on the plan', () => {
  assert.deepEqual(
    [at('smart', true, true), at('manual'), at('smart'), at('manual', false, true)].map(freedom),
    [0, 1, 2, 3]
  )
})

test('the freer changes of the chips loosen', () => {
  assert.equal(loosens(at('manual'), { kind: 'engine', to: 'smart' }), true)
  assert.equal(loosens(at('manual', true), { kind: 'reads-only', to: false }), true)
  // On the plan, from reads only to "Works in its folder".
  assert.equal(loosens(at('manual', true, true), { kind: 'reads-only', to: false }), true)
  assert.equal(loosens(at('manual'), { kind: 'thinks', to: 'plan' }), true)
  assert.equal(loosens(at('smart'), { kind: 'thinks', to: 'plan' }), true)
})

test('a more careful change, or one that leaves the Agent where it is, does not loosen', () => {
  assert.equal(loosens(at('smart'), { kind: 'engine', to: 'manual' }), false)
  assert.equal(loosens(at('manual'), { kind: 'reads-only', to: true }), false)
  assert.equal(loosens(at('manual', false, true), { kind: 'thinks', to: 'key' }), false)
  // While it reads only, the engine's setting and where it thinks change nothing it may do now.
  assert.equal(loosens(at('manual', true), { kind: 'engine', to: 'smart' }), false)
  assert.equal(loosens(at('manual', true), { kind: 'thinks', to: 'plan' }), false)
  assert.equal(loosens(at('smart'), { kind: 'engine', to: 'smart' }), false)
})

test('what the window may write never loosens, from any level', () => {
  for (const change of EVERY_CHANGE.filter(windowMayWrite)) {
    for (const level of EVERY_LEVEL) {
      assert.equal(loosens(level, change), false, `${JSON.stringify(change)} from ${JSON.stringify(level)}`)
    }
  }
})

test('every other value loosens some Agent, so the window may not write it', () => {
  for (const change of EVERY_CHANGE.filter(change => !windowMayWrite(change))) {
    assert.ok(EVERY_LEVEL.some(level => loosens(level, change)), JSON.stringify(change))
  }

  assert.deepEqual(EVERY_CHANGE.filter(windowMayWrite), [
    { kind: 'engine', to: 'manual' },
    { kind: 'reads-only', to: true },
    { kind: 'thinks', to: 'key' }
  ])
})

test('a new Agent starts at the engine\'s careful setting, so starting new Agents on the plan loosens and on a key does not', () => {
  const hired = (onPlan: boolean) => at('manual', false, onPlan)

  assert.deepEqual(WINDOW_MAY_WRITE.newAgents, ['key'])
  assert.ok(freedom(hired(true)) > freedom(hired(false)))
})

test('a change touches only its own part', () => {
  assert.deepEqual(applied(at('manual', true, false), { kind: 'engine', to: 'smart' }), at('smart', true, false))
  assert.deepEqual(applied(at('smart', true, false), { kind: 'reads-only', to: false }), at('smart', false, false))
  assert.deepEqual(applied(at('smart', false, false), { kind: 'thinks', to: 'plan' }), at('smart', false, true))
})

test('the main socket\'s door takes for the engine\'s setting exactly the values the window may write', () => {
  const taken = (value: string) =>
    socketDoorAnswer(JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'config.set', params: { key: 'approvals.mode', value } })).listed

  assert.deepEqual(['manual', 'smart', 'off'].filter(taken), [...WINDOW_MAY_WRITE.engine])
})
