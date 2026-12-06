// JOYBOT: brief 304, slice 2. Main's setting door: a freer level of "Asks first" is a question main keeps and answers
// only from its own window (here a stand-in: the tests call `answer` as the Approval window will after its press rules),
// read and written by main itself, never taken from the app's window.
import assert from 'node:assert/strict'

import { test } from 'vitest'

import type { AgentAsking, AskingChange } from './asking-level'
import { askEngineOnce, createSettingDoor, engineAsking, type SettingDoorView } from './setting-door'

const at = (engine: AgentAsking['engine'], readsOnly = false, onPlan = false): AgentAsking => ({ engine, readsOnly, onPlan })

const APP_FRAME = { url: 'app://joyfillia/index.html' }
const APP_WINDOW = { webContents: { mainFrame: APP_FRAME } }
const APP_SENDER = APP_WINDOW.webContents
const fromApp = { sender: APP_SENDER, senderFrame: APP_FRAME }

function world(start: Record<string, AgentAsking> = { frank: at('manual') }, opts: { newAgents?: 'key' | 'plan' } = {}) {
  const levels = new Map(Object.entries(start))
  let newAgents = opts.newAgents ?? 'key'
  let clock = 10_000
  const writes: [string, AskingChange][] = []
  const newAgentWrites: string[] = []
  const lines: string[] = []
  const views: SettingDoorView[] = []
  const waits: number[] = []
  let failOn: null | AskingChange['kind'] = null
  let failFor: null | string = null
  let failRead = false
  const partly: [string[], string[]][] = []

  const door = createSettingDoor({
    appWindowOf: sender => (sender === APP_SENDER ? APP_WINDOW : null),
    read: async agentId => {
      if (failRead) {throw new Error('engine away')}
      const level = levels.get(agentId)

      if (!level) {throw new Error('no such Agent')}

      return { ...level }
    },
    write: async (agentId, change) => {
      if (failOn === change.kind || failFor === agentId) {throw new Error('not written')}
      writes.push([agentId, change])
      const level = levels.get(agentId) as AgentAsking

      levels.set(agentId, change.kind === 'engine' ? { ...level, engine: change.to } : change.kind === 'reads-only' ? { ...level, readsOnly: change.to } : { ...level, onPlan: change.to === 'plan' })
    },
    readNewAgents: async () => newAgents,
    writeNewAgents: async on => {
      newAgentWrites.push(on)
      newAgents = on
    },
    log: line => lines.push(line),
    onChange: view => views.push(view),
    partlyChanged: (changed, unchanged) => { partly.push([changed, unchanged]) },
    now: () => clock,
    wait: async ms => {
      waits.push(ms)
      clock += ms
    }
  })

  return {
    door,
    writes,
    newAgentWrites,
    lines,
    views,
    levels,
    waits,
    tick: (ms = 1_000) => { clock += ms },
    failOn: (kind: AskingChange['kind']) => { failOn = kind },
    failFor: (agentId: string) => { failFor = agentId },
    partly,
    failRead: () => { failRead = true }
  }
}

/** Lets the door's reads finish. */
const settle = () => new Promise(resolve => setTimeout(resolve, 0))

test('a freer level asked from the app\'s window waits as a question and writes nothing', async () => {
  const w = world()
  let answered: unknown = null

  void w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' }).then(answer => { answered = answer })
  await settle()

  const shown = w.door.view().current

  assert.equal(w.door.view().waiting, 1)
  assert.equal(shown?.agentId, 'frank')
  assert.equal(shown?.kind, 'level')
  assert.deepEqual(shown?.from, at('manual'))
  assert.deepEqual(shown?.to, at('smart'))
  assert.deepEqual(w.writes, [])
  assert.equal(answered, null)
  assert.equal(w.views.at(-1)?.current?.key, shown?.key)
})

test('a yes reads the level again and writes it careful-first: the engine\'s setting, then read only taken back last', async () => {
  const w = world({ frank: at('manual', true) })
  const answer = w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' })

  await settle()
  const key = w.door.view().current?.key as string

  assert.equal(await w.door.answer(key, 'once'), true)
  assert.equal(await answer, 'changed')
  assert.deepEqual(w.writes, [['frank', { kind: 'engine', to: 'smart' }], ['frank', { kind: 'reads-only', to: false }]])
  assert.deepEqual(w.levels.get('frank'), at('smart'))
  assert.equal(w.door.view().current, null)
  assert.equal(w.views.at(-1)?.current, null)
})

test('a no, Escape or the close box keeps the level and writes nothing', async () => {
  const w = world()
  const answer = w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' })

  await settle()
  assert.equal(await w.door.answer(w.door.view().current?.key as string, 'deny'), true)
  assert.equal(await answer, 'kept')
  assert.deepEqual(w.writes, [])
})

// Review 310, finding 4: was answered 'kept', and the chip said nothing after "Change it".
test('a level that moved since the question was shown is not written, and the answer says so: moved', async () => {
  const w = world()
  const answer = w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' })

  await settle()
  w.levels.set('frank', at('manual', true))
  assert.equal(await w.door.answer(w.door.view().current?.key as string, 'once'), true)
  assert.equal(await answer, 'moved')
  assert.deepEqual(w.writes, [])
})

test('a write that fails half-way leaves the careful part: read only is never taken back after a failure', async () => {
  const w = world({ frank: at('manual', true) })

  w.failOn('engine')
  const answer = w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' })

  await settle()
  await w.door.answer(w.door.view().current?.key as string, 'once')
  assert.equal(await answer, 'failed')
  assert.deepEqual(w.writes, [])
  assert.deepEqual(w.levels.get('frank'), at('manual', true))
})

test('a change that does not loosen is not asked: main writes it at once, or says there is nothing to write', async () => {
  const w = world({ frank: at('smart'), mia: at('manual') })

  assert.equal(await w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' }), 'not-needed')
  assert.equal(await w.door.ask(fromApp, { kind: 'level', agentId: 'mia', to: 'works' }), 'not-needed')
  assert.deepEqual(w.writes, [])
  assert.equal(await w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'manual' }), 'changed')
  assert.deepEqual(w.writes, [['frank', { kind: 'engine', to: 'manual' }]])
  assert.equal(w.door.view().current, null)
  assert.equal(w.views.length, 0)
})

test('from read only to asks first is a question too, and writes the careful setting under it', async () => {
  const w = world({ frank: at('smart', true) })
  const answer = w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'manual' })

  await settle()
  assert.deepEqual(w.door.view().current?.to, at('manual'))
  await w.door.answer(w.door.view().current?.key as string, 'once')
  assert.equal(await answer, 'changed')
  assert.deepEqual(w.writes, [['frank', { kind: 'engine', to: 'manual' }], ['frank', { kind: 'reads-only', to: false }]])
})

test('on the plan, "Works in its folder" takes read only back and leaves the engine\'s setting as it is', async () => {
  const w = world({ frank: at('manual', true, true) })
  const answer = w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'works' })

  await settle()
  assert.deepEqual(w.door.view().current?.to, at('manual', false, true))
  await w.door.answer(w.door.view().current?.key as string, 'once')
  assert.equal(await answer, 'changed')
  assert.deepEqual(w.writes, [['frank', { kind: 'reads-only', to: false }]])
})

test('only a main frame of one of the app\'s own windows is heard; nothing is read for anyone else', async () => {
  const w = world()

  for (const caller of [
    { sender: {}, senderFrame: APP_FRAME },
    { sender: APP_SENDER, senderFrame: { url: APP_FRAME.url } },
    { sender: APP_SENDER, senderFrame: null },
    null,
    undefined
  ]) {
    assert.equal(await w.door.ask(caller as never, { kind: 'level', agentId: 'frank', to: 'smart' }), 'refused')
  }

  assert.equal(w.door.view().current, null)
  assert.ok(w.lines.every(line => !line.includes('frank')))
})

test('a request it cannot read is refused: an unknown kind or level, an Agent named another way, a field more', async () => {
  const w = world()

  for (const request of [
    null,
    'smart',
    [],
    { kind: 'level', agentId: 'frank', to: 'off' },
    { kind: 'level', agentId: 'frank', to: 'reads' },
    { kind: 'level', agentId: 'Frank', to: 'smart' },
    { kind: 'level', agentId: '../frank', to: 'smart' },
    { kind: 'level', agentId: 'frank', to: 'smart', from: 'reads' },
    { kind: 'level', to: 'smart' },
    { kind: 'thinks', agentId: 'frank', to: 'key' },
    { kind: 'new-agents', agentId: 'frank' },
    { kind: 'yolo', agentId: 'frank' }
  ]) {
    assert.equal(await w.door.ask(fromApp, request), 'refused', JSON.stringify(request))
  }

  assert.equal(w.door.view().current, null)
})

test('one question per Agent: the same ask again waits on the first, another one is refused; no second question', async () => {
  const w = world()
  const first = w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' })

  await settle()
  w.tick(5_000)
  const again = w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' })

  assert.equal(await w.door.ask(fromApp, { kind: 'thinks', agentId: 'frank' }), 'refused')
  await settle()
  assert.equal(w.door.view().waiting, 1)
  await w.door.answer(w.door.view().current?.key as string, 'once')
  assert.deepEqual([await first, await again], ['changed', 'changed'])
  assert.equal(w.writes.length, 1)
})

// Replaces "at most one new question a second, and eight waiting…" (a question within the second was refused): it now
// waits for its second, so nothing a person asked for fails for the limit (the orchestrator's decision 2).
test('a new question waits for its second after the last one, never refused for it; eight wait at most; the oldest is shown', async () => {
  const agents = Object.fromEntries(Array.from({ length: 10 }, (_, index) => [`a${index}`, at('manual')]))
  const w = world(agents)
  const answers: Promise<unknown>[] = []

  for (let index = 0; index < 10; index += 1) {
    answers.push(w.door.ask(fromApp, { kind: 'level', agentId: `a${index}`, to: 'smart' }))
    await settle()
  }

  assert.equal(await answers[8], 'refused')
  assert.equal(await answers[9], 'refused')
  assert.deepEqual(w.waits, [1_000, 1_000, 1_000, 1_000, 1_000, 1_000, 1_000])
  assert.equal(w.door.view().waiting, 8)
  assert.equal(w.door.view().current?.agentId, 'a0')
})

test('an answer names its question: an unknown key, or a second answer to the same one, is not taken', async () => {
  const w = world()

  void w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' })
  await settle()
  const key = w.door.view().current?.key as string

  assert.equal(await w.door.answer('not-a-question', 'once'), false)
  assert.equal(await w.door.answer(key, 'maybe' as never), false)
  assert.equal(await w.door.answer(key, 'deny'), true)
  assert.equal(await w.door.answer(key, 'once'), false)
  assert.deepEqual(w.writes, [])
})

test('a level main cannot read is not asked about: nothing changes', async () => {
  const w = world()

  w.failRead()
  assert.equal(await w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' }), 'failed')
  assert.equal(w.door.view().current, null)
})

test('the app quits: every question waiting keeps its level', async () => {
  const w = world({ frank: at('manual'), mia: at('manual') })
  const one = w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' })

  await settle()
  w.tick()
  const two = w.door.ask(fromApp, { kind: 'level', agentId: 'mia', to: 'smart' })

  await settle()
  w.door.close()
  assert.deepEqual([await one, await two], ['kept', 'kept'])
  assert.deepEqual(w.writes, [])
  assert.equal(await w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' }), 'refused')
})

// Send-back 1 (review 310, finding 2: the whole level, part by part). Replaces "an Agent onto the plan is a question when it
// does not read only": an Agent that reads only was put on the plan by main with no question; the plan is a part of its
// level of its own, which comes out when read only is taken back.
test('slice 4: an Agent onto the plan is a question, also one that reads only; it writes where it thinks', async () => {
  const w = world({ frank: at('manual'), mia: at('manual', true) })
  const answer = w.door.ask(fromApp, { kind: 'thinks', agentId: 'frank' })

  await settle()
  assert.deepEqual(w.door.view().current?.to, at('manual', false, true))
  await w.door.answer(w.door.view().current?.key as string, 'once')
  assert.equal(await answer, 'changed')
  assert.deepEqual(w.writes, [['frank', { kind: 'thinks', to: 'plan' }]])
  w.tick()
  void w.door.ask(fromApp, { kind: 'thinks', agentId: 'mia' })
  await settle()
  assert.deepEqual(w.door.view().current?.to, at('manual', true, true))
  assert.equal(w.writes.length, 1)
})

test('slice 4: new Agents on the plan is a question; once they are, it is not asked again', async () => {
  const w = world()
  const answer = w.door.ask(fromApp, { kind: 'new-agents' })

  await settle()
  const shown = w.door.view().current

  assert.equal(shown?.kind, 'new-agents')
  assert.equal(shown?.agentId, null)
  await w.door.answer(shown?.key as string, 'once')
  assert.equal(await answer, 'changed')
  assert.deepEqual(w.newAgentWrites, ['plan'])
  w.tick()
  assert.equal(await w.door.ask(fromApp, { kind: 'new-agents' }), 'not-needed')
})

test('the log says what happened by kind and count, never an Agent', async () => {
  const w = world({ 'secret-agent': at('manual') })
  const answer = w.door.ask(fromApp, { kind: 'level', agentId: 'secret-agent', to: 'smart' })

  await settle()
  await w.door.answer(w.door.view().current?.key as string, 'once')
  await answer
  assert.ok(w.lines.length >= 2)
  assert.ok(w.lines.every(line => line.startsWith('[setting-door] ') && !line.includes('secret')), w.lines.join('\n'))
})

/** A stand-in for the engine's socket: what was sent, and the engine's answer. */
function engineSocket(reply: (frame: { id: string; method: string; params: unknown }) => unknown) {
  const listeners = new Map<string, ((event: unknown) => void)[]>()
  const sent: unknown[] = []
  let closed = false

  const socket = {
    binaryType: 'arraybuffer',
    protocol: '',
    readyState: 0,
    send(data: string) {
      const frame = JSON.parse(data)

      sent.push(frame)
      const answer = reply(frame)

      if (answer !== undefined) {setTimeout(() => listeners.get('message')?.forEach(listener => listener({ data: JSON.stringify(answer) })), 0)}
    },
    close() { closed = true },
    addEventListener(type: string, listener: (event: unknown) => void) {
      listeners.set(type, [...(listeners.get(type) ?? []), listener])
    }
  }

  setTimeout(() => {
    socket.readyState = 1
    listeners.get('open')?.forEach(listener => listener({}))
  }, 0)

  return { socket, sent, closed: () => closed }
}

test('main asks the engine once on a connection of its own, then drops it', async () => {
  const engine = engineSocket(frame => ({ jsonrpc: '2.0', id: frame.id, result: { value: 'smart' } }))

  assert.deepEqual(await askEngineOnce(async () => engine.socket, 'config.get', { key: 'approvals.mode', profile: 'frank' }), { value: 'smart' })
  assert.deepEqual(engine.sent.map(frame => ({ ...(frame as object), id: 'x' })), [{ jsonrpc: '2.0', id: 'x', method: 'config.get', params: { key: 'approvals.mode', profile: 'frank' } }])
  assert.equal(engine.closed(), true)
})

test('an engine that refuses, answers late or never opens is a failure, and the connection is dropped', async () => {
  const refusing = engineSocket(frame => ({ jsonrpc: '2.0', id: frame.id, error: { code: 1, message: 'no' } }))

  await assert.rejects(askEngineOnce(async () => refusing.socket, 'config.set', { key: 'approvals.mode', value: 'smart' }))
  assert.equal(refusing.closed(), true)

  const silent = engineSocket(() => undefined)

  await assert.rejects(askEngineOnce(async () => silent.socket, 'config.get', { key: 'approvals.mode' }, 20))
  assert.equal(silent.closed(), true)

  await assert.rejects(askEngineOnce(async () => { throw new Error('no engine running') }, 'config.get', { key: 'approvals.mode' }))
})

/** Main's own reads and writes, against stand-ins for the engine's socket and its server. */
function engineWorld(answers: { mode?: unknown; readsOnly?: unknown; plans?: unknown; profiles?: unknown } = {}) {
  const frames: { method: string; params: unknown }[] = []
  const calls: { method: string; path: string; body?: unknown }[] = []
  const profiles: string[] = []

  const asking = engineAsking({
    connect: async agentId => {
      profiles.push(agentId)

      return engineSocket(frame => {
        frames.push({ method: frame.method, params: frame.params })

        if (frame.method === 'profiles.list') {return { jsonrpc: '2.0', id: frame.id, result: { profiles: answers.profiles ?? [] } }}

        return { jsonrpc: '2.0', id: frame.id, result: frame.method === 'config.get' ? ('mode' in answers ? { value: answers.mode } : { value: 'manual' }) : { key: 'approvals.mode' } }
      }).socket
    },
    rest: async request => {
      calls.push(request)

      if (request.method === 'GET' && request.path.includes('/reads-only')) {return { reads_only: answers.readsOnly ?? false }}

      if (request.method === 'GET') {return answers.plans ?? { agents: { frank: { on: 'key' } }, new_agents: 'key' }}

      return { ok: true }
    },
    todayFrom: () => '2026-12-05T23:00:00.000Z'
  })

  return { asking, frames, calls, profiles }
}

test('main reads an Agent\'s level itself: the engine\'s setting on its own connection, read only and the plan from the add-on', async () => {
  const w = engineWorld({ mode: 'smart', readsOnly: true, plans: { agents: { frank: { on: 'plan' } }, new_agents: 'key' } })

  assert.deepEqual(await w.asking.read('frank'), { engine: 'smart', readsOnly: true, onPlan: true })
  assert.deepEqual(w.frames, [{ method: 'config.get', params: { key: 'approvals.mode', profile: 'frank' } }])
  assert.deepEqual(w.profiles, ['frank'])
  assert.deepEqual(w.calls.map(call => `${call.method} ${call.path}`).sort(), [
    'GET /api/plugins/joybot/agents/frank/reads-only?profile=default',
    'GET /api/plugins/joybot/plans?today_from=2026-12-05T23%3A00%3A00.000Z&profile=default'
  ])
})

// Review 310, finding 3. Replaces "anything but 'smart' is read as the careful setting" ('off' was read as Asks first).
test('the first Agent is not named to the engine; anything but "manual" or "smart", exactly, is read as freer than both', async () => {
  const w = engineWorld({ mode: 'manual' })

  assert.deepEqual(await w.asking.read('default'), { engine: 'manual', readsOnly: false, onPlan: false })
  assert.deepEqual(w.frames, [{ method: 'config.get', params: { key: 'approvals.mode' } }])

  for (const mode of ['off', 'SMART', 'Manual', ' manual', '', null, undefined, 0, false, {}]) {
    assert.equal((await engineWorld({ mode }).asking.read('frank')).engine, 'other', JSON.stringify(mode))
  }

  assert.equal((await engineWorld({ mode: 'smart' }).asking.read('frank')).engine, 'smart')
})

// JOYBOT: brief 304, send-back 1, item 6. The names a question shows are read on the same connection as the levels
// (before, on a connection to the first engine only, which main may not have dialled: the letter for Stella).
test('the Agents a question names: read from the engine\'s list on main\'s own connection, with their faces', async () => {
  const w = engineWorld({ profiles: [{ name: 'default' }, { name: 'frank', display_name: 'Frank', ui_meta: { joybot: { mascot: 'teta' } } }] })

  assert.deepEqual(await w.asking.names(['default', 'frank']), [{ name: 'Stella', mascot: 'stella' }, { name: 'Frank', mascot: 'teta' }])
  assert.deepEqual(w.frames, [{ method: 'profiles.list', params: {} }])
  assert.deepEqual(w.profiles, ['default'])
  assert.deepEqual(await w.asking.names([]), [])
})

test('an answer of another shape is a failure, never read as a level', async () => {
  await assert.rejects(engineWorld({ readsOnly: 'yes' }).asking.read('frank'))
  await assert.rejects(engineWorld({ plans: { agents: [] } }).asking.read('frank'))
})

test('main writes each change itself: the engine\'s setting on its own connection, read only, the plan and new Agents to the add-on', async () => {
  const w = engineWorld()

  await w.asking.write('frank', { kind: 'engine', to: 'smart' })
  await w.asking.write('frank', { kind: 'reads-only', to: false })
  await w.asking.write('frank', { kind: 'thinks', to: 'plan' })
  await w.asking.writeNewAgents('plan')

  assert.deepEqual(w.frames, [{ method: 'config.set', params: { key: 'approvals.mode', value: 'smart', profile: 'frank' } }])
  assert.deepEqual(w.calls, [
    { method: 'PUT', path: '/api/plugins/joybot/agents/frank/reads-only?profile=default', body: { reads_only: false } },
    { method: 'PUT', path: '/api/plugins/joybot/agents/frank/thinks?profile=default', body: { on: 'plan' } },
    { method: 'PUT', path: '/api/plugins/joybot/plans/new-agents?profile=default', body: { on: 'plan' } }
  ])
  assert.equal(await w.asking.readNewAgents(), 'key')
})

const NEW = at('manual')

test('an Agent the engine just created, while new Agents start on the plan, goes on the plan with no second question', async () => {
  const w = world({ frank: NEW }, { newAgents: 'plan' })

  w.door.hired('frank')
  w.tick(60_000)
  assert.equal(await w.door.ask(fromApp, { kind: 'thinks', agentId: 'frank' }), 'changed')
  assert.deepEqual(w.writes, [['frank', { kind: 'thinks', to: 'plan' }]])
  assert.equal(w.views.length, 0)
})

test('the hire is used once: the same Agent onto the plan again is asked', async () => {
  const w = world({ frank: NEW }, { newAgents: 'plan' })

  w.door.hired('frank')
  await w.door.ask(fromApp, { kind: 'thinks', agentId: 'frank' })
  w.levels.set('frank', NEW)
  void w.door.ask(fromApp, { kind: 'thinks', agentId: 'frank' })
  await settle()
  assert.equal(w.door.view().current?.kind, 'thinks')
})

test('anything else onto the plan asks: an old Agent, new Agents on a key, a hire long ago, an Agent no longer at its start', async () => {
  for (const [start, newAgents, hire, after] of [
    [NEW, 'plan', false, 0],
    [NEW, 'key', true, 0],
    [NEW, 'plan', true, 11 * 60_000],
    [at('smart'), 'plan', true, 0]
  ] as const) {
    const w = world({ frank: start }, { newAgents })

    if (hire) {w.door.hired('frank')}
    w.tick(after)
    void w.door.ask(fromApp, { kind: 'thinks', agentId: 'frank' })
    await settle()
    assert.equal(w.door.view().current?.kind, 'thinks', JSON.stringify({ start, newAgents, hire, after }))
    assert.deepEqual(w.writes, [])
  }
})

test('a hire of another Agent, or a name the engine would not have made, makes no Agent new', async () => {
  const w = world({ frank: NEW }, { newAgents: 'plan' })

  w.door.hired('mia')
  w.door.hired('Frank')
  w.door.hired('../frank')
  void w.door.ask(fromApp, { kind: 'thinks', agentId: 'frank' })
  await settle()
  assert.equal(w.door.view().current?.kind, 'thinks')
})

const team = (lead: string, agentIds: string[]) => ({ kind: 'team', lead, agentIds })

test('a team start asks one question for all the workers that would go past their lead, and writes them at a yes', async () => {
  const w = world({ boss: at('manual'), w1: at('manual'), w2: at('smart') })
  const answer = w.door.ask(fromApp, team('boss', ['w1', 'w2']))

  await settle()
  const shown = w.door.view().current

  assert.equal(w.door.view().waiting, 1)
  assert.equal(shown?.kind, 'team')
  assert.equal(shown?.agentId, 'boss')
  assert.deepEqual(shown?.agentIds, ['w1', 'w2'])
  assert.deepEqual(w.writes, [])
  await w.door.answer(shown?.key as string, 'once')
  assert.equal(await answer, 'changed')
  assert.deepEqual(w.writes, [['w1', { kind: 'thinks', to: 'plan' }], ['w2', { kind: 'thinks', to: 'plan' }]])
})

// Review 310, finding 1 (block). Replaces "a worker that only takes what its lead already has goes on the plan with no
// question", which fixed as wanted a free pass past a lead the page names: any Agent on the plan put every other on it.
test('the lead a page names gives no free pass: every worker going onto the plan is in the one question; nothing is written before the yes', async () => {
  const w = world({ boss: at('manual', false, true), w1: at('manual'), w2: at('smart'), w3: at('manual', false, true) })
  const answer = w.door.ask(fromApp, team('boss', ['w1', 'w2', 'w3']))

  await settle()
  assert.deepEqual(w.door.view().current?.agentIds, ['w1', 'w2'])
  assert.deepEqual(w.writes, [])
  await w.door.answer(w.door.view().current?.key as string, 'deny')
  assert.equal(await answer, 'kept')
  assert.deepEqual(w.writes, [], 'a no leaves nobody moved')
})

// Replaces "a lead that reads only gives its workers nothing: they are asked; a worker that reads only is written at
// once": a worker that reads only goes onto the plan only with a yes too (the plan is a part of its level of its own).
test('a worker that reads only is in the question too; a worker already on the plan is left out', async () => {
  const w = world({ boss: at('manual', true, true), w1: at('manual'), w2: at('manual', true), w3: at('smart', true, true) })

  void w.door.ask(fromApp, team('boss', ['w1', 'w2', 'w3']))
  await settle()
  assert.deepEqual(w.door.view().current?.agentIds, ['w1', 'w2'])
  assert.deepEqual(w.writes, [])
  // While that ask waits, each Agent it named is in it, w3 too: one ask per Agent at a time.
  assert.equal(await w.door.ask(fromApp, team('boss', ['w3'])), 'refused')
  assert.equal(await world({ boss: at('manual'), w3: at('smart', true, true) }).door.ask(fromApp, team('boss', ['w3'])), 'not-needed')
})

test('a team\'s write that fails half-way: the answer is a failure, and main is told who was changed and who was not', async () => {
  const w = world({ boss: at('manual'), w1: at('manual'), w2: at('manual'), w3: at('manual') })
  const answer = w.door.ask(fromApp, team('boss', ['w1', 'w2', 'w3']))

  await settle()
  w.failFor('w2')
  await w.door.answer(w.door.view().current?.key as string, 'once')
  assert.equal(await answer, 'failed')
  assert.deepEqual(w.writes, [['w1', { kind: 'thinks', to: 'plan' }]])
  assert.deepEqual(w.partly, [[['w1'], ['w2', 'w3']]])
})

test('a team\'s write that fails at its first worker changed nobody, and says nothing more', async () => {
  const w = world({ boss: at('manual'), w1: at('manual'), w2: at('manual') })
  const answer = w.door.ask(fromApp, team('boss', ['w1', 'w2']))

  await settle()
  w.failFor('w1')
  await w.door.answer(w.door.view().current?.key as string, 'once')
  assert.equal(await answer, 'failed')
  assert.deepEqual(w.partly, [])
})

test('a team\'s yes writes nothing when any worker it named moved since the question was shown', async () => {
  const w = world({ boss: at('manual'), w1: at('manual'), w2: at('manual') })
  const answer = w.door.ask(fromApp, team('boss', ['w1', 'w2']))

  await settle()
  w.levels.set('w2', at('manual', true))
  await w.door.answer(w.door.view().current?.key as string, 'once')
  assert.equal(await answer, 'moved')
  assert.deepEqual(w.writes, [])
})

test('a team start is refused when it names its lead, an Agent twice, nobody, too many, or one named another way', async () => {
  const w = world({ boss: at('manual'), w1: at('manual') })

  for (const request of [
    team('boss', ['boss']),
    team('boss', ['w1', 'w1']),
    team('boss', []),
    team('boss', Array.from({ length: 17 }, (_, index) => `w${index}`)),
    team('boss', ['W1']),
    team('Boss', ['w1']),
    { kind: 'team', lead: 'boss', agentIds: ['w1'], more: true },
    { kind: 'team', lead: 'boss', agentIds: 'w1' }
  ]) {
    assert.equal(await w.door.ask(fromApp, request), 'refused', JSON.stringify(request))
  }
})

test('a worker with a question of its own waiting is not asked about again in a team start', async () => {
  const w = world({ boss: at('manual'), w1: at('manual') })

  void w.door.ask(fromApp, { kind: 'level', agentId: 'w1', to: 'smart' })
  await settle()
  assert.equal(await w.door.ask(fromApp, team('boss', ['w1'])), 'refused')
  assert.equal(w.door.view().waiting, 1)
})

test('a lead that changes freely on a key gives its workers no more: onto the plan is past it, and asked', async () => {
  const w = world({ boss: at('smart'), w1: at('manual') })

  void w.door.ask(fromApp, team('boss', ['w1']))
  await settle()
  assert.deepEqual(w.door.view().current?.agentIds, ['w1'])
  assert.deepEqual(w.writes, [])
})

// JOYBOT: brief 304, slice 3. The Approval window could not show a question: it is dropped, its level kept.
test('a question the window could not show is dropped: it keeps its level, the next one is shown, and a later answer is not taken', async () => {
  const w = world({ frank: at('manual'), mia: at('manual') })
  const one = w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' })

  await settle()
  w.tick()
  const two = w.door.ask(fromApp, { kind: 'level', agentId: 'mia', to: 'smart' })

  await settle()
  const key = w.door.view().current?.key as string

  w.door.drop(key)
  assert.equal(await one, 'kept')
  assert.equal(w.door.view().current?.agentId, 'mia')
  assert.equal(w.views.at(-1)?.current?.agentId, 'mia')
  assert.equal(await w.door.answer(key, 'once'), false)
  w.door.drop('no-such-key')
  assert.equal(w.door.view().waiting, 1)
  assert.deepEqual(w.writes, [])
  assert.ok(w.lines.includes('[setting-door] a question was dropped: kept (1 waiting)'), w.lines.join('\n'))
  w.door.close()
  assert.equal(await two, 'kept')
})

// Review 310, finding 2 (block). The plan hid the engine's setting: "Changes freely" was written with no question for an
// Agent on the plan, which the window could then put back on a key.
test('a rise of the engine\'s setting for an Agent on the plan is a question, and is written only at a yes', async () => {
  const w = world({ frank: at('manual', false, true) })
  const answer = w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'smart' })

  await settle()
  assert.equal(w.door.view().waiting, 1)
  assert.deepEqual(w.door.view().current?.to, at('smart', false, true))
  assert.deepEqual(w.writes, [])
  await w.door.answer(w.door.view().current?.key as string, 'once')
  assert.equal(await answer, 'changed')
  assert.deepEqual(w.writes, [['frank', { kind: 'engine', to: 'smart' }]])
})

// Review 310, finding 3. An engine that asks the least of all: leaving it for manual or smart tightens and is written at
// once; an ask that would leave it as it is, or reach it, is refused; nothing shows it as "Asks first".
test('an Agent whose engine is "off": manual or smart is written at once; an ask that keeps it is refused', async () => {
  const w = world({ frank: at('other'), mia: at('other'), zoe: at('other', true, true), boss: at('manual'), w1: at('other') })

  assert.equal(await w.door.ask(fromApp, { kind: 'level', agentId: 'frank', to: 'manual' }), 'changed')
  assert.equal(await w.door.ask(fromApp, { kind: 'level', agentId: 'mia', to: 'smart' }), 'changed')
  assert.deepEqual(w.writes, [['frank', { kind: 'engine', to: 'manual' }], ['mia', { kind: 'engine', to: 'smart' }]])
  w.levels.set('frank', at('other'))
  assert.equal(await w.door.ask(fromApp, { kind: 'thinks', agentId: 'frank' }), 'refused')
  assert.equal(await w.door.ask(fromApp, { kind: 'level', agentId: 'zoe', to: 'works' }), 'refused')
  assert.equal(await w.door.ask(fromApp, team('boss', ['w1'])), 'refused')
  assert.equal(w.door.view().waiting, 0)
  assert.equal(w.writes.length, 2)
})
