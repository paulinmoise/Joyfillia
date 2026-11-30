// JOYBOT: brief 282, slice 1. The approval door: main learns from the engine's frames to the window that a card may wait
// in a session, looks at that session on its own connection (its own ticket, never a window's), keeps the cards in the
// order they came, and is the only one that sends `approval.respond`. A stand-in engine (a `ws` server) answers as the
// engine's owner road did when run on a scratch data folder (brief 282, slice 0): `session.resume` subscribes and lists
// the waiting prompts, `approval.respond` takes exactly four fields, `approval.settled` ends a card for every viewer.
import assert from 'node:assert/strict'
import type { AddressInfo } from 'node:net'

import { afterEach, test } from 'vitest'
import { type WebSocket as EngineSide, WebSocketServer } from 'ws'

import { type ApprovalDoorView, approvalLabel, approvalRoute, createApprovalDoor } from './approval-door'
import { createSocketRelay, RELAY_PROTOCOL, type RelayMessage, type RelayPort } from './socket-relay'

const MAIN_TICKET = 'main-own-ticket-0123456789'
const WINDOW_TICKET = 'window-relay-ticket-9876543210'
const servers: WebSocketServer[] = []

afterEach(async () => {
  await Promise.all(servers.splice(0).map(server => new Promise(resolve => {
    for (const client of server.clients) {client.terminate()}
    server.close(resolve)
  })))
})

interface Prompt { kind: 'approval'; prompt_id: string; execution_generation: number; command: string; description: string; choices: string[] }

/** A stand-in engine: sessions with waiting prompts, viewers that subscribe, and the owner road's answer. A connection
 *  is its ticket's profile ('default' here, as the app's relay is); a session of another Agent (a named profile) is
 *  reached only by naming that profile in `profile`, or the engine answers `not_found` (gateway/session_controls.py:313-327,
 *  run on the engine on a scratch data folder, brief 282's send-back). */
async function engine() {
  const server = new WebSocketServer({ port: 0, host: '127.0.0.1', handleProtocols: protocols => (protocols.has(RELAY_PROTOCOL) ? RELAY_PROTOCOL : false) })
  servers.push(server)
  await new Promise(resolve => server.once('listening', resolve))

  const sessions = new Map<string, Prompt[]>()
  const profiles = new Map<string, string>()
  const profileList = ['default']
  const mute = new Set<string>()
  const viewers = new Map<string, Map<string, EngineSide>>()
  const calls: { protocols: string; method: string; params: Record<string, unknown> }[] = []
  const answered: { session: string; prompt: string; choice: string }[] = []
  const sockets: EngineSide[] = []
  let subscriptions = 0

  const event = (socket: EngineSide, sessionId: string, type: string, payload: unknown) =>
    socket.send(JSON.stringify({ jsonrpc: '2.0', method: 'event', params: { type, session_id: sessionId, payload } }))

  const broadcast = (sessionId: string, type: string, payload: unknown) => {
    for (const socket of viewers.get(sessionId)?.values() ?? []) {event(socket, sessionId, type, payload)}
  }

  server.on('connection', (socket, request) => {
    const protocols = String(request.headers['sec-websocket-protocol'])
    sockets.push(socket)
    socket.on('message', raw => {
      const frame = JSON.parse(raw.toString())
      const params = frame.params ?? {}
      calls.push({ protocols, method: frame.method, params: { ...params } })

      if (mute.has(frame.method)) {return}
      const reply = (result: unknown) => socket.send(JSON.stringify({ jsonrpc: '2.0', id: frame.id, result }))
      const fail = (reason: string) => socket.send(JSON.stringify({ jsonrpc: '2.0', id: frame.id, error: { code: 4001, message: reason, data: { reason } } }))
      const named = typeof params.profile === 'string' && params.profile ? params.profile : 'default'

      if (frame.method === 'profiles.list') {return reply({ profiles: profileList.map(name => ({ name, path: `/home/${name}` })) })}

      if (frame.method === 'session.resume' || frame.method === 'session.detach' || frame.method === 'approval.respond') {
        if (named !== 'default' && !profileList.includes(named)) {return fail('unknown_profile')}

        if (sessions.has(params.session_id) && profiles.get(params.session_id) !== named) {return fail('not_found')}
        delete params.profile
      }

      if (frame.method === 'session.resume') {
        if (!sessions.has(params.session_id)) {return fail('not_found')}
        const subscription = `sub-${++subscriptions}`
        viewers.set(params.session_id, (viewers.get(params.session_id) ?? new Map()).set(subscription, socket))

        return reply({ session_id: params.session_id, subscription_id: subscription, messages: [], prompts: sessions.get(params.session_id) })
      }

      if (frame.method === 'session.detach') {
        viewers.get(params.session_id)?.delete(params.subscription_id)

        return reply({ ok: true })
      }

      if (frame.method === 'approval.respond') {
        const keys = Object.keys(params).sort().join(',')

        if (keys !== 'choice,execution_generation,prompt_id,session_id') {return fail('invalid_params')}

        if (![...(viewers.get(params.session_id)?.values() ?? [])].includes(socket)) {return fail('permission_denied')}
        const waiting = sessions.get(params.session_id) ?? []
        const prompt = waiting.find(p => p.prompt_id === params.prompt_id && p.execution_generation === params.execution_generation)

        if (!prompt) {return reply({ status: 'already_resolved', prompt_id: params.prompt_id })}
        sessions.set(params.session_id, waiting.filter(p => p !== prompt))
        answered.push({ session: params.session_id, prompt: params.prompt_id, choice: params.choice })
        reply({ status: 'resolved', prompt_id: params.prompt_id })
        broadcast(params.session_id, 'approval.settled', { prompt_id: params.prompt_id, execution_generation: params.execution_generation })

        return
      }

      reply({})
    })
  })

  return {
    base: `http://127.0.0.1:${(server.address() as AddressInfo).port}`,
    calls,
    answered,
    sockets,
    session(id: string, profile = 'default') {
      sessions.set(id, sessions.get(id) ?? [])
      profiles.set(id, profile)

      if (!profileList.includes(profile)) {profileList.push(profile)}
    },
    /** Methods the engine leaves unanswered, to stand for an engine that does not answer in time. */
    mute,
    raise(sessionId: string, prompt: Omit<Prompt, 'kind' | 'choices'> & { choices?: string[] }) {
      const card: Prompt = { kind: 'approval', choices: ['once', 'deny', 'session', 'always'], ...prompt }
      sessions.set(sessionId, [...(sessions.get(sessionId) ?? []), card])
      broadcast(sessionId, 'approval.request', card)

      return card
    },
    settle(sessionId: string, promptId: string) {
      sessions.set(sessionId, (sessions.get(sessionId) ?? []).filter(p => p.prompt_id !== promptId))
      broadcast(sessionId, 'approval.settled', { prompt_id: promptId, execution_generation: 1 })
    },
    viewersOf: (sessionId: string) => viewers.get(sessionId)?.size ?? 0
  }
}

type Engine = Awaited<ReturnType<typeof engine>>

/** A door whose own connection is dialled to `stand` with main's own ticket, as main.ts does. */
function doorFor(stand: Engine, lines: string[] = [], views: ApprovalDoorView[] = [], callMs?: number) {
  const labels: string[] = []

  const door = createApprovalDoor({
    connect: async label => {
      labels.push(label)

      return new WebSocket(new URL('/api/ws', stand.base.replace(/^http/, 'ws')).toString(), [RELAY_PROTOCOL, `hermes-gateway-ticket.${MAIN_TICKET}`])
    },
    log: line => lines.push(line),
    onChange: view => views.push(view),
    callMs
  })

  return { door, labels, lines, views }
}

/** The engine's frame that tells the window a card waits in `sessionId`. */
const cardEvent = (sessionId: string, extra: Record<string, unknown> = {}) =>
  JSON.stringify({ jsonrpc: '2.0', method: 'event', params: { type: 'approval.request', session_id: sessionId, payload: { kind: 'approval', prompt_id: 'from-window-frame', execution_generation: 1, command: 'echo shown', description: 'from the window\'s frame', ...extra } } })

async function until(check: () => boolean, ms = 10_000) {
  const end = Date.now() + ms

  while (!check()) {
    if (Date.now() > end) {throw new Error('timed out')}
    await new Promise(resolve => setTimeout(resolve, 10))
  }
}

test('a card the engine tells the window about is looked at on main\'s own connection, and its text is the engine\'s', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'rm -rf old-site', description: 'delete in root path' })
  const { door, labels, views } = doorFor(stand)

  door.observe('route-a', cardEvent('s1', { command: 'echo harmless', description: 'shaped by someone else' }))
  await until(() => door.view().current !== null)

  assert.deepEqual(labels, ['route-a'])
  const resume = stand.calls.find(call => call.method === 'session.resume')
  assert.ok(resume)
  assert.match(resume.protocols, new RegExp(MAIN_TICKET))
  assert.deepEqual(resume.params, { session_id: 's1', omit_messages: true })
  const card = door.view().current
  assert.equal(card?.command, 'rm -rf old-site')
  assert.equal(card?.description, 'delete in root path')
  assert.equal(card?.sessionId, 's1')
  assert.equal(door.view().waiting, 1)
  assert.ok(views.length >= 1)
})

test('a frame that names a session with no waiting card adds nothing, and main stops watching that session', async () => {
  const stand = await engine()
  stand.session('s1')
  const { door } = doorFor(stand)

  door.observe('route-a', cardEvent('s1'))
  await until(() => stand.calls.some(call => call.method === 'session.detach'))

  assert.equal(door.view().current, null)
  assert.equal(door.view().waiting, 0)
  assert.equal(stand.viewersOf('s1'), 0)
})

test('only the engine\'s card frames and snapshots make main look; anything else the engine sends the window does not', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'x', description: 'y' })
  const { door, labels } = doorFor(stand)

  for (const text of [
    'not json',
    '{"jsonrpc":"2.0","method":"event","params":{"type":"message.delta","session_id":"s1","payload":{"text":"approval.request"}}}',
    '{"jsonrpc":"2.0","method":"event","params":{"type":"approval.settled","session_id":"s1","payload":{}}}',
    '{"jsonrpc":"2.0","method":"event","params":{"type":"approval.request","session_id":"has space"}}',
    `{"jsonrpc":"2.0","method":"event","params":{"type":"approval.request","session_id":"${'a'.repeat(300)}"}}`,
    '{"jsonrpc":"2.0","method":"event","params":{"type":"approval.request","session_id":42}}',
    '[{"jsonrpc":"2.0","method":"event","params":{"type":"approval.request","session_id":"s1"}}]'
  ]) {door.observe('route-a', text)}

  door.observe('', cardEvent('s1'))
  await new Promise(resolve => setTimeout(resolve, 100))
  assert.deepEqual(labels, [])

  // A resume's answer to the window that lists a waiting approval makes main look too (a window that reconnected).
  door.observe('route-a', JSON.stringify({ jsonrpc: '2.0', id: 'w-9', result: { session_id: 's1', prompts: [{ kind: 'approval', prompt_id: 'p1' }] } }))
  await until(() => door.view().current !== null)
  assert.deepEqual(labels, ['route-a'])
})

test('cards wait in the order they came, across sessions; an end on the engine drops the card and the next one shows', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.session('s2')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'first', description: 'd' })
  const { door } = doorFor(stand)

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().waiting === 1)
  stand.raise('s2', { prompt_id: 'p2', execution_generation: 1, command: 'second', description: 'd' })
  door.observe('route-a', cardEvent('s2'))
  await until(() => door.view().waiting === 2)
  // A third card in a session main already watches arrives on main's own connection.
  stand.raise('s1', { prompt_id: 'p3', execution_generation: 1, command: 'third', description: 'd' })
  await until(() => door.view().waiting === 3)
  assert.equal(door.view().current?.command, 'first')

  stand.settle('s1', 'p1')
  await until(() => door.view().waiting === 2)
  assert.equal(door.view().current?.command, 'second')
  stand.settle('s2', 'p2')
  await until(() => door.view().waiting === 1)
  assert.equal(door.view().current?.command, 'third')
  // s2 has no card left: main stops watching it; s1 still has one.
  await until(() => stand.viewersOf('s2') === 0)
  assert.equal(stand.viewersOf('s1'), 1)
})

test('the answer goes for that one card, by its id, with exactly the engine\'s four fields, and only once or deny', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 3, command: 'rm -rf old-site', description: 'd' })
  stand.raise('s1', { prompt_id: 'p2', execution_generation: 3, command: 'other', description: 'd' })
  const { door } = doorFor(stand)

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().waiting === 2)
  const card = door.view().current

  assert.ok(card)

  for (const choice of ['always', 'session', 'all', '', 'ONCE', undefined, 1]) {
    assert.equal(await door.answer(card.key, card.fingerprint, choice as never), false)
  }

  assert.equal(await door.answer('no-such-card', card.fingerprint, 'once'), false)
  assert.equal(await door.answer(card.key, 'another-fingerprint', 'once'), false)
  assert.equal(stand.calls.filter(call => call.method === 'approval.respond').length, 0)

  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), true)
  assert.deepEqual(stand.answered, [{ session: 's1', prompt: 'p1', choice: 'once' }])
  const sent = stand.calls.find(call => call.method === 'approval.respond')
  assert.deepEqual(sent?.params, { session_id: 's1', execution_generation: 3, prompt_id: 'p1', choice: 'once' })
  assert.match(sent?.protocols ?? '', new RegExp(MAIN_TICKET))
  await until(() => door.view().waiting === 1)
  assert.equal(door.view().current?.command, 'other')

  // The same card again: it is gone, nothing is sent.
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), false)
  assert.equal(stand.calls.filter(call => call.method === 'approval.respond').length, 1)
})

test('a choice the card does not offer is not sent; two answers at once send one', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd', choices: ['deny'] })
  stand.raise('s1', { prompt_id: 'p2', execution_generation: 1, command: 'c2', description: 'd' })
  const { door } = doorFor(stand)

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().waiting === 2)
  const onlyDeny = door.view().current

  assert.ok(onlyDeny)
  assert.equal(await door.answer(onlyDeny.key, onlyDeny.fingerprint, 'once'), false)
  assert.equal(await door.answer(onlyDeny.key, onlyDeny.fingerprint, 'deny'), true)
  await until(() => door.view().waiting === 1)

  const next = door.view().current

  assert.ok(next)
  const both = await Promise.all([door.answer(next.key, next.fingerprint, 'deny'), door.answer(next.key, next.fingerprint, 'once')])
  assert.deepEqual(both, [true, false])
  assert.deepEqual(stand.answered.map(a => a.choice), ['deny', 'deny'])
})

test('a card that ends while it shows is gone: an answer for it sends nothing', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const views: ApprovalDoorView[] = []
  const { door } = doorFor(stand, [], views)

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  stand.settle('s1', 'p1')
  await until(() => door.view().current === null)
  assert.equal(views.at(-1)?.current, null)
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), false)
  assert.equal(stand.calls.filter(call => call.method === 'approval.respond').length, 0)
})

test('main\'s connection lost drops its cards; the next card frame dials again', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const lines: string[] = []
  const { door, labels } = doorFor(stand, lines)

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)

  for (const socket of stand.sockets) {socket.terminate()}
  await until(() => door.view().current === null)
  assert.ok(lines.some(line => line.includes('lost the engine')))

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  assert.deepEqual(labels, ['route-a', 'route-a'])
})

test('a connection that cannot be made adds nothing and is logged by its outcome only', async () => {
  const lines: string[] = []
  const door = createApprovalDoor({ connect: async () => { throw new Error(`no engine at ws://127.0.0.1:1/?ticket=${MAIN_TICKET}`) }, log: line => lines.push(line) })

  door.observe('route-a', cardEvent('s1'))
  await until(() => lines.length > 0)
  assert.equal(door.view().current, null)
  assert.ok(lines.every(line => !line.includes(MAIN_TICKET) && !line.includes('127.0.0.1')))
})

test('the log says what happened by kind and count: never a command, a path, a session, a prompt or a ticket', async () => {
  const stand = await engine()
  stand.session('session-secret-id')
  stand.raise('session-secret-id', { prompt_id: 'prompt-secret-id', execution_generation: 1, command: 'rm -rf C:\\Users\\Owner\\Documents\\old-site', description: 'delete C:\\Users\\Owner' })
  const lines: string[] = []
  const { door } = doorFor(stand, lines)

  door.observe('route-a', cardEvent('session-secret-id'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  await door.answer(card.key, card.fingerprint, 'deny')
  await door.answer(card.key, card.fingerprint, 'once')
  await until(() => door.view().current === null)

  assert.ok(lines.length >= 2)

  for (const line of lines) {
    assert.match(line, /^\[approval-door\] /)

    for (const secret of ['session-secret-id', 'prompt-secret-id', 'old-site', 'Owner', 'rm -rf', MAIN_TICKET, 'route-a', card.key, card.fingerprint]) {
      assert.ok(!line.includes(secret), `${line} holds ${secret}`)
    }
  }
})

test('with the relay: a card in the window\'s session is answered by main, and the window\'s card hears it settle', async () => {
  const stand = await engine()
  stand.session('s1')
  const door = doorFor(stand).door
  const relay = createSocketRelay({ dial: (url, protocols) => new WebSocket(url, protocols), log: () => {}, observe: (label, text) => door.observe(label, text) })
  const posted: RelayMessage[] = []

  let toMain: (message: unknown) => void = () => {}

  const port: RelayPort = { post: message => posted.push(message), onMessage: listener => { toMain = listener }, onClose: () => {}, close: () => {} }
  const nonce = new URL(relay.reserve(stand.base, WINDOW_TICKET, 7, 'route-a')).searchParams.get('native_dial')

  relay.open(nonce, 7, port)
  await until(() => posted.some(m => m.t === 'open'))
  // The window watches its session, as its client does.
  toMain({ t: 'send', data: JSON.stringify({ jsonrpc: '2.0', id: 'w-1', method: 'session.resume', params: { session_id: 's1' } }) })
  await until(() => stand.viewersOf('s1') === 1)

  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'rm -rf old-site', description: 'd' })
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), true)
  await until(() => posted.some(m => m.t === 'message' && String(m.data).includes('approval.settled')))

  const fromWindow = stand.calls.filter(call => call.protocols.includes(WINDOW_TICKET)).map(call => call.method)
  const fromMain = stand.calls.filter(call => call.protocols.includes(MAIN_TICKET)).map(call => call.method)
  assert.deepEqual(fromWindow, ['session.resume'])
  assert.ok(fromMain.includes('approval.respond'))
})

test('a relay\'s label names its route both ways; anything else names none', () => {
  for (const route of [{ profile: '' }, { profile: 'frank' }, { connectionId: 'conn-1', profile: 'frank' }, { connectionId: '', profile: '' }]) {
    assert.deepEqual(approvalRoute(approvalLabel(route)), route)
  }

  for (const label of ['', 'frank', '[]', 'null', '{"c":1,"p":"x"}', '{"p":3}', '{"c":"x"}']) {assert.equal(approvalRoute(label), null)}
})

test('a card in another Agent\'s session is found: main asks the engine which profile holds it, then answers and stops watching there', async () => {
  const stand = await engine()
  stand.session('s-frank', 'frank')
  stand.session('s-other', 'zoe')
  stand.raise('s-frank', { prompt_id: 'p1', execution_generation: 2, command: 'rm -rf old-site', description: 'd' })
  const lines: string[] = []
  const { door } = doorFor(stand, lines)

  door.observe('route-a', cardEvent('s-frank'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  assert.equal(card.command, 'rm -rf old-site')
  assert.equal(card.profile, 'frank')
  const resumes = stand.calls.filter(call => call.method === 'session.resume').map(call => call.params)
  assert.deepEqual(resumes, [{ session_id: 's-frank', omit_messages: true }, { session_id: 's-frank', omit_messages: true, profile: 'default' }, { session_id: 's-frank', omit_messages: true, profile: 'frank' }])

  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), true)
  assert.deepEqual(stand.calls.find(call => call.method === 'approval.respond')?.params,
    { session_id: 's-frank', execution_generation: 2, prompt_id: 'p1', choice: 'once', profile: 'frank' })
  await until(() => stand.calls.some(call => call.method === 'session.detach'))
  assert.equal(stand.calls.find(call => call.method === 'session.detach')?.params.profile, 'frank')
  assert.equal(stand.viewersOf('s-frank'), 0)
  assert.ok(!lines.some(line => line.includes('could not')), lines.join('\n'))
  assert.ok(lines.every(line => !line.includes('frank') && !line.includes('s-frank')), lines.join('\n'))
})

test('a session no profile holds is not watched, and the log says why by the engine\'s reason', async () => {
  const stand = await engine()
  stand.session('s-frank', 'frank')
  const lines: string[] = []
  const { door } = doorFor(stand, lines)

  door.observe('route-a', cardEvent('s-nobody'))
  await until(() => lines.some(line => line.includes('could not look at a session')))
  assert.ok(lines.includes('[approval-door] could not look at a session: not_found'), lines.join('\n'))
  assert.equal(door.view().current, null)
})

test('an engine that does not answer in time is logged as such, and the session can be looked at again', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  stand.mute.add('session.resume')
  const lines: string[] = []
  const { door } = doorFor(stand, lines, [], 200)

  door.observe('route-a', cardEvent('s1'))
  await until(() => lines.some(line => line.includes('could not look at a session')))
  assert.ok(lines.includes('[approval-door] could not look at a session: no answer in time'), lines.join('\n'))

  stand.mute.delete('session.resume')
  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
})

test('main never asks the engine for a conversation\'s transcript: every session.resume it sends omits the messages', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door } = doorFor(stand)

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  await door.answer(card.key, card.fingerprint, 'deny')
  const resumes = stand.calls.filter(call => call.method === 'session.resume' && !call.protocols.includes(WINDOW_TICKET))

  assert.ok(resumes.length > 0)
  for (const resume of resumes) {assert.equal(resume.params.omit_messages, true, JSON.stringify(resume.params))}
})
