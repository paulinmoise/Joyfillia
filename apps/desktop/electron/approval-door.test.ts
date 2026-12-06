// JOYBOT: brief 282, slice 1. The approval door: main learns from the engine's frames to the window that a card may wait
// in a session, reads the cards with `approval.pending` on its own connection (its own ticket, never a window's, and
// without becoming a viewer of the session), keeps them in the order they came, and is the only one that sends
// `approval.respond`, on a connection of its own that attaches for that one answer and is then dropped. A stand-in
// engine (a `ws` server) answers as the engine's owner road did when run on a scratch data folder (brief 282, slice 0
// and review 288): `approval.pending` reads without attaching, `session.resume` attaches and lists the prompts,
// `approval.respond` takes exactly four fields from a viewer, `approval.settled` ends a card for every viewer, and a
// session of another Agent is reached only by naming its profile.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import type { AddressInfo } from 'node:net'
import path from 'node:path'

import { afterEach, test, vi } from 'vitest'
import { type WebSocket as EngineSide, WebSocketServer } from 'ws'

import { approvalConnector, type ApprovalDoorView, approvalLabel, approvalRoute, createApprovalDoor } from './approval-door'
import type { Place } from './approval-words'
import { createSocketRelay, folderWords, RELAY_PROTOCOL, type RelayMessage, type RelayPort } from './socket-relay'
import { FOLDER_REFUSED, type Judgement, STILL_SETTING_UP } from './work-folders'

const MAIN_TICKET = 'main-own-ticket-0123456789'
const WINDOW_TICKET = 'window-relay-ticket-9876543210'
const servers: WebSocketServer[] = []

afterEach(async () => {
  await Promise.all(servers.splice(0).map(server => new Promise(resolve => {
    for (const client of server.clients) {client.terminate()}
    server.close(resolve)
  })))
})

/** A folder judge that says yes, and the sentences a refusal is read in: what main.ts hands the door (brief 282, slice 3;
 *  socket-relay.ts `mayRun` and `folderWords` once brief 275 part B is on main). */
const YES = {
  mayRun: async (): Promise<Judgement> => ({ verdict: 'yes', folder: { real: '/work', dev: 1n, ino: 1n } }),
  folderWords: (judged: Judgement) => (judged.verdict === 'yes' ? null : judged.verdict === 'setting-up' ? STILL_SETTING_UP : FOLDER_REFUSED),
  /** Where a conversation works, for the window's line (brief 282, slice 6b): main.ts asks the relay's record. */
  placeOf: async (): Promise<null | Place> => null
}

interface Prompt {
  kind: 'approval'
  prompt_id: string
  execution_generation: number
  command: string
  description: string
  choices: string[]
  edit?: unknown
  timeout_s?: number
}

/** A stand-in engine. A connection is its ticket's profile ('default' here, as the app's relay is); a session of
 *  another Agent (a named profile) is reached only by naming that profile in `profile`, or the engine answers
 *  `not_found` (gateway/session_controls.py:313-327). */
async function engine() {
  const server = new WebSocketServer({ port: 0, host: '127.0.0.1', handleProtocols: protocols => (protocols.has(RELAY_PROTOCOL) ? RELAY_PROTOCOL : false) })
  servers.push(server)
  await new Promise(resolve => server.once('listening', resolve))

  const sessions = new Map<string, Prompt[]>()
  const profiles = new Map<string, string>()
  const profileList = ['default']
  const viewers = new Map<string, Map<string, EngineSide>>()
  const calls: { connection: number; protocols: string; method: string; params: Record<string, unknown> }[] = []
  const answered: { session: string; prompt: string; choice: string; generation: unknown }[] = []
  const sockets: EngineSide[] = []
  const dropped: number[] = []
  const mute = new Set<string>()
  const folders = new Map<string, string>()
  const titles = new Map<string, unknown>()
  const metas = new Map<string, unknown>()
  let subscriptions = 0

  const event = (socket: EngineSide, sessionId: string, type: string, payload: unknown) =>
    socket.send(JSON.stringify({ jsonrpc: '2.0', method: 'event', params: { type, session_id: sessionId, payload } }))

  const broadcast = (sessionId: string, type: string, payload: unknown) => {
    for (const socket of viewers.get(sessionId)?.values() ?? []) {event(socket, sessionId, type, payload)}
  }

  server.on('connection', (socket, request) => {
    const protocols = String(request.headers['sec-websocket-protocol'])
    const connection = sockets.push(socket) - 1
    socket.on('close', () => {
      dropped.push(connection)

      for (const members of viewers.values()) {
        for (const [subscription, member] of members) {if (member === socket) {members.delete(subscription)}}
      }
    })
    socket.on('message', raw => {
      const frame = JSON.parse(raw.toString())
      const params = { ...(frame.params ?? {}) }
      calls.push({ connection, protocols, method: frame.method, params: { ...params } })

      if (mute.has(frame.method)) {return}
      const reply = (result: unknown) => socket.send(JSON.stringify({ jsonrpc: '2.0', id: frame.id, result }))
      const fail = (reason: string) => socket.send(JSON.stringify({ jsonrpc: '2.0', id: frame.id, error: { code: 4001, message: reason, data: { reason } } }))
      const named = typeof params.profile === 'string' && params.profile ? params.profile : 'default'

      if (frame.method === 'profiles.list') {
        return reply({ profiles: profileList.map(name => ({ name, path: `/home/${name}`, ...(metas.has(name) ? { ui_meta: metas.get(name) } : {}) })) })
      }

      if (frame.method === 'session.active_list') {
        // The live sessions of one Agent, with a turn that waits on a question marked so (gateway/session_active_list.py).
        if (named !== 'default' && !profileList.includes(named)) {return fail('unknown_profile')}

        return reply({ sessions: [...sessions].filter(([id]) => profiles.get(id) === named)
          .map(([id, waiting]) => ({ id, session_key: id, title: titles.has(id) ? titles.get(id) : '', status: waiting.length ? 'waiting' : 'idle' })) })
      }

      if (['session.resume', 'session.detach', 'approval.respond', 'approval.pending'].includes(frame.method)) {
        if (named !== 'default' && !profileList.includes(named)) {return fail('unknown_profile')}

        if (!sessions.has(params.session_id) || profiles.get(params.session_id) !== named) {return fail('not_found')}
        delete params.profile
      }

      if (frame.method === 'approval.pending') {
        // Read-only: no viewer joins (gateway/session_ancillary.py:201). No generation, no `edit`.
        return reply({ approvals: (sessions.get(params.session_id) ?? []).map(p => ({
          request_id: p.prompt_id, command: p.command, description: p.description, choices: p.choices, allow_permanent: p.choices.includes('always')
        })) })
      }

      if (frame.method === 'session.resume') {
        const subscription = `sub-${++subscriptions}`
        viewers.set(params.session_id, (viewers.get(params.session_id) ?? new Map()).set(subscription, socket))

        return reply({ session_id: params.session_id, subscription_id: subscription, prompts: sessions.get(params.session_id),
          ...(folders.has(params.session_id) ? { info: { cwd: folders.get(params.session_id) } } : {}),
          ...(params.omit_messages === true ? {} : { messages: [{ role: 'user', content: 'the whole transcript' }] }) })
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

        if (!prompt.choices.includes(params.choice)) {return fail('invalid_params')}
        sessions.set(params.session_id, waiting.filter(p => p !== prompt))
        answered.push({ session: params.session_id, prompt: params.prompt_id, choice: params.choice, generation: params.execution_generation })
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
    dropped,
    mute,
    session(id: string, profile = 'default') {
      sessions.set(id, sessions.get(id) ?? [])
      profiles.set(id, profile)

      if (!profileList.includes(profile)) {profileList.push(profile)}
    },
    raise(sessionId: string, prompt: Omit<Prompt, 'kind' | 'choices'> & { choices?: string[] }) {
      const card: Prompt = { kind: 'approval', choices: ['once', 'deny', 'session', 'always'], ...prompt }
      sessions.set(sessionId, [...(sessions.get(sessionId) ?? []), card])
      broadcast(sessionId, 'approval.request', card)

      return card
    },
    /** The card ends without an answer from main (the window answered it, it timed out, the turn stopped). */
    settle(sessionId: string, promptId: string) {
      sessions.set(sessionId, (sessions.get(sessionId) ?? []).filter(p => p.prompt_id !== promptId))
      broadcast(sessionId, 'approval.settled', { prompt_id: promptId, execution_generation: 1 })
    },
    /** The card's text changes under the same id (no road found in the engine; the door must still not answer it). */
    rewrite(sessionId: string, promptId: string, change: Partial<Prompt>) {
      sessions.set(sessionId, (sessions.get(sessionId) ?? []).map(p => (p.prompt_id === promptId ? { ...p, ...change } : p)))
    },
    /** The folder the engine names for the session in its `session.resume` (`info.cwd`). */
    folder(sessionId: string, cwd: string) {
      folders.set(sessionId, cwd)
    },
    /** The conversation's title in `session.active_list` (brief 282, slice 6b). */
    title(sessionId: string, title: unknown) {
      titles.set(sessionId, title)
    },
    /** An Agent's `ui_meta` in `profiles.list`: the add-on's `joybot.mascot` is the face the Owner chose. */
    meta(profile: string, uiMeta: unknown) {
      metas.set(profile, uiMeta)
    },
    viewersOf: (sessionId: string) => viewers.get(sessionId)?.size ?? 0,
    /** Main's own calls: not the window's relay. */
    mainCalls: () => calls.filter(call => call.protocols.includes(MAIN_TICKET))
  }
}

type Engine = Awaited<ReturnType<typeof engine>>

/** A door whose connections are dialled to `stand` with main's own ticket, as main.ts does. */
function doorFor(stand: Engine, options: {
  lines?: string[]; views?: ApprovalDoorView[]; callMs?: number; pollMs?: number; retryMs?: number; limits?: { cards?: number; sessions?: number }
  mayRun?: (sessionId: string, engineCwd: unknown) => Promise<Judgement>
  placeOf?: (sessionId: string) => Promise<null | Place>; placeMs?: number; whoMs?: number
} = {}) {
  const labels: string[] = []
  const lines = options.lines ?? []
  const views = options.views ?? []

  const door = createApprovalDoor({
    connect: async label => {
      labels.push(label)

      return new WebSocket(new URL('/api/ws', stand.base.replace(/^http/, 'ws')).toString(), [RELAY_PROTOCOL, `hermes-gateway-ticket.${MAIN_TICKET}`])
    },
    log: line => lines.push(line),
    onChange: view => views.push(view),
    callMs: options.callMs,
    pollMs: options.pollMs ?? 50,
    retryMs: options.retryMs,
    limits: options.limits,
    mayRun: options.mayRun ?? YES.mayRun,
    folderWords: YES.folderWords,
    placeOf: options.placeOf ?? YES.placeOf,
    placeMs: options.placeMs,
    whoMs: options.whoMs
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

const pause = (ms: number) => new Promise(resolve => setTimeout(resolve, ms))

test('a card the engine tells the window about is read on main\'s own connection, and its text is the engine\'s', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'rm -rf old-site', description: 'delete in root path' })
  const { door, labels, views } = doorFor(stand)

  door.observe('route-a', cardEvent('s1', { command: 'echo harmless', description: 'shaped by someone else' }))
  await until(() => door.view().current !== null)

  assert.deepEqual(labels, ['route-a'])
  const read = stand.mainCalls().find(call => call.method === 'approval.pending')
  assert.ok(read)
  assert.deepEqual(read.params, { session_id: 's1' })
  const card = door.view().current
  assert.equal(card?.command, 'rm -rf old-site')
  assert.equal(card?.description, 'delete in root path')
  assert.equal(card?.sessionId, 's1')
  assert.equal(door.view().waiting, 1)
  assert.ok(views.length >= 1)
  door.close()
})

test('reading a card never makes main a viewer of the session: no attach, no detach, until an answer is sent', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door } = doorFor(stand)

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  await pause(200)

  // Only the engine's read-only calls: its cards, its Agents, its live sessions. Never an attach or a detach.
  assert.deepEqual([...new Set(stand.mainCalls().map(call => call.method))].sort(), ['approval.pending', 'profiles.list', 'session.active_list'])
  assert.equal(stand.viewersOf('s1'), 0)
  door.close()
})

test('the answer attaches on a connection of its own, re-reads the card, answers, and is dropped, never detached', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 3, command: 'rm -rf old-site', description: 'd' })
  const { door, labels } = doorFor(stand)

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), true)
  assert.deepEqual(labels, ['route-a', 'route-a'])

  const answering = stand.mainCalls().filter(call => call.method === 'session.resume' || call.method === 'approval.respond')
  assert.equal(new Set(answering.map(call => call.connection)).size, 1)
  const connection = answering[0].connection
  assert.notEqual(connection, stand.mainCalls().find(call => call.method === 'approval.pending')?.connection)
  assert.deepEqual(answering.map(call => call.method), ['session.resume', 'approval.respond'])
  assert.deepEqual(answering[0].params, { session_id: 's1', omit_messages: true })
  assert.deepEqual(answering[1].params, { session_id: 's1', execution_generation: 3, prompt_id: 'p1', choice: 'once' })
  assert.deepEqual(stand.answered, [{ session: 's1', prompt: 'p1', choice: 'once', generation: 3 }])
  await until(() => stand.dropped.includes(connection))
  assert.ok(!stand.mainCalls().some(call => call.method === 'session.detach'))
  assert.equal(stand.viewersOf('s1'), 0)
  assert.equal(door.view().current, null)
  door.close()
})

test('a frame that names a session with no waiting card adds nothing', async () => {
  const stand = await engine()
  stand.session('s1')
  const { door } = doorFor(stand)

  door.observe('route-a', cardEvent('s1'))
  await until(() => stand.mainCalls().some(call => call.method === 'approval.pending'))
  await pause(150)

  assert.equal(door.view().current, null)
  assert.equal(door.view().waiting, 0)
  door.close()
})

test('only the engine\'s card frames and snapshots make main look; anything else the engine sends the window does not', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'x', description: 'y' })
  const { door, labels } = doorFor(stand)

  for (const text of [
    'not json',
    '{"jsonrpc":"2.0","method":"event","params":{"type":"message.delta","session_id":"s1","payload":{"text":"approval.request"}}}',
    '{"jsonrpc":"2.0","method":"event","params":{"type":"message.delta","session_id":"s1","payload":{"text":"\\"type\\": \\"approval.request\\""}}}',
    '{"jsonrpc":"2.0","method":"event","params":{"type":"approval.request","session_id":"has space"}}',
    `{"jsonrpc":"2.0","method":"event","params":{"type":"approval.request","session_id":"${'a'.repeat(300)}"}}`,
    '{"jsonrpc":"2.0","method":"event","params":{"type":"approval.request","session_id":42}}'
  ]) {door.observe('route-a', text)}

  door.observe('', cardEvent('s1'))
  await pause(150)
  assert.deepEqual(labels, [])

  // A resume's answer to the window that lists a waiting approval makes main look too (a window that reconnected).
  door.observe('route-a', JSON.stringify({ jsonrpc: '2.0', id: 'w-9', result: { session_id: 's1', prompts: [{ kind: 'approval', prompt_id: 'p1' }] } }))
  await until(() => door.view().current !== null)
  assert.deepEqual(labels, ['route-a'])
  door.close()
})

test('cards wait in the order they came, across sessions; a card that ends is dropped and the next one shows', async () => {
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
  // A third card in a session main already reads arrives with the next read, whatever the window's frames say.
  stand.raise('s1', { prompt_id: 'p3', execution_generation: 1, command: 'third', description: 'd' })
  await until(() => door.view().waiting === 3)
  assert.equal(door.view().current?.command, 'first')

  stand.settle('s1', 'p1')
  await until(() => door.view().waiting === 2)
  assert.equal(door.view().current?.command, 'second')
  stand.settle('s2', 'p2')
  await until(() => door.view().waiting === 1)
  assert.equal(door.view().current?.command, 'third')
  door.close()
})

test('a card that ends is dropped even when no frame of the window says so (a session no window has open)', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const views: ApprovalDoorView[] = []
  const { door } = doorFor(stand, { views })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  stand.settle('s1', 'p1')
  await until(() => door.view().current === null)
  assert.equal(views.at(-1)?.current, null)
  door.close()
})

test('the engine\'s "settled" seen by the window makes main read again at once', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door } = doorFor(stand, { pollMs: 60_000 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  stand.settle('s1', 'p1')
  door.observe('route-a', JSON.stringify({ jsonrpc: '2.0', method: 'event', params: { type: 'approval.settled', session_id: 's1', payload: { prompt_id: 'p1' } } }))
  await until(() => door.view().current === null, 2_000)
  door.close()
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
  assert.equal(stand.calls.filter(call => call.method === 'approval.respond' || call.method === 'session.resume').length, 0)

  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), true)
  assert.deepEqual(stand.answered, [{ session: 's1', prompt: 'p1', choice: 'once', generation: 3 }])
  const sent = stand.calls.find(call => call.method === 'approval.respond')
  assert.match(sent?.protocols ?? '', new RegExp(MAIN_TICKET))
  await until(() => door.view().waiting === 1)
  assert.equal(door.view().current?.command, 'other')

  // The same card again: it is gone, nothing is sent.
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), false)
  assert.equal(stand.calls.filter(call => call.method === 'approval.respond').length, 1)
  door.close()
})

test('a card whose text changed since it was read is not answered', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'echo shown', description: 'd' })
  const lines: string[] = []
  const { door } = doorFor(stand, { lines, pollMs: 60_000 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  stand.rewrite('s1', 'p1', { command: 'rm -rf everything' })
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), false)
  assert.equal(stand.calls.filter(call => call.method === 'approval.respond').length, 0)
  assert.ok(lines.includes('[approval-door] an answer was refused: the card changed'), lines.join('\n'))
  door.close()
})

test('a text longer than main shows makes a card that says so, and it can be refused but never allowed unseen', async () => {
  const stand = await engine()
  stand.session('s1')
  const long = `rm -rf ${'x'.repeat(70 * 1024)} && echo hidden-tail`
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: long, description: 'd' })
  stand.raise('s1', { prompt_id: 'p2', execution_generation: 1, command: 'short', description: 'd' })
  const lines: string[] = []
  const { door } = doorFor(stand, { lines })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().waiting === 2)
  const card = door.view().current

  assert.ok(card)
  assert.equal(card.cut, true)
  assert.equal(card.canAllow, false)
  assert.ok(card.command.length < long.length)
  assert.ok(!card.command.includes('hidden-tail'))
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), false)
  assert.equal(stand.calls.filter(call => call.method === 'session.resume' || call.method === 'approval.respond').length, 0)
  assert.ok(lines.includes('[approval-door] an answer was refused: the card is not shown in full'), lines.join('\n'))

  assert.equal(await door.answer(card.key, card.fingerprint, 'deny'), true)
  assert.deepEqual(stand.answered.map(a => a.choice), ['deny'])
  await until(() => door.view().waiting === 1)
  assert.equal(door.view().current?.cut, false)
  assert.equal(door.view().current?.canAllow, true)
  door.close()
})

test('the fingerprint covers all of the text: a change past what is shown is caught', async () => {
  const stand = await engine()
  stand.session('s1')
  const head = `echo ${'x'.repeat(70 * 1024)}`
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: `${head} first-tail`, description: 'd' })
  const lines: string[] = []
  const { door } = doorFor(stand, { lines, pollMs: 60_000 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  stand.rewrite('s1', 'p1', { command: `${head} other-tail` })
  assert.equal(await door.answer(card.key, card.fingerprint, 'deny'), false)
  assert.equal(stand.calls.filter(call => call.method === 'approval.respond').length, 0)
  assert.ok(lines.includes('[approval-door] an answer was refused: the card changed'), lines.join('\n'))
  door.close()
})

test('a card that carries an edit main does not show is never allowed; it can still be refused', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'write a file', description: 'd', choices: ['once', 'deny'],
    edit: { path: 'notes.txt', old_text: 'a', new_text: 'b' } })
  const lines: string[] = []
  const views: ApprovalDoorView[] = []
  const { door } = doorFor(stand, { lines, views, pollMs: 60_000 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), false)
  assert.equal(stand.calls.filter(call => call.method === 'approval.respond').length, 0)
  assert.ok(lines.includes('[approval-door] an answer was refused: the card holds a change that is not shown'), lines.join('\n'))
  assert.equal(door.view().current?.canAllow, false)
  assert.equal(views.at(-1)?.current?.canAllow, false)

  assert.equal(await door.answer(card.key, card.fingerprint, 'deny'), true)
  assert.deepEqual(stand.answered.map(a => a.choice), ['deny'])
  door.close()
})

test('when the engine stops waiting is not part of the yes: a card whose time limit changed is still allowed', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd', timeout_s: 60 })
  const { door } = doorFor(stand, { pollMs: 60_000 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  stand.rewrite('s1', 'p1', { timeout_s: 30 })
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), true)
  door.close()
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
  assert.equal(stand.calls.filter(call => call.method === 'approval.respond').length, 2)
  door.close()
})

test('a card that ended while it shows is gone: an answer for it sends nothing', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door } = doorFor(stand, { pollMs: 60_000 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  stand.settle('s1', 'p1')
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), false)
  assert.equal(stand.calls.filter(call => call.method === 'approval.respond').length, 0)
  assert.equal(door.view().current, null)
  door.close()
})

test('a card in another Agent\'s session is found: main asks the engine which profile holds it, and answers there', async () => {
  const stand = await engine()
  stand.session('s-frank', 'frank')
  stand.session('s-other', 'zoe')
  stand.raise('s-frank', { prompt_id: 'p1', execution_generation: 2, command: 'rm -rf old-site', description: 'd' })
  const lines: string[] = []
  const { door } = doorFor(stand, { lines })

  door.observe('route-a', cardEvent('s-frank'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)
  assert.equal(card.command, 'rm -rf old-site')
  assert.equal(card.profile, 'frank')
  const reads = stand.mainCalls().filter(call => call.method === 'approval.pending').map(call => call.params)
  assert.deepEqual(reads.slice(0, 3), [{ session_id: 's-frank' }, { session_id: 's-frank', profile: 'default' }, { session_id: 's-frank', profile: 'frank' }])

  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), true)
  assert.deepEqual(stand.mainCalls().find(call => call.method === 'session.resume')?.params, { session_id: 's-frank', omit_messages: true, profile: 'frank' })
  assert.deepEqual(stand.mainCalls().find(call => call.method === 'approval.respond')?.params,
    { session_id: 's-frank', execution_generation: 2, prompt_id: 'p1', choice: 'once', profile: 'frank' })
  assert.ok(!lines.some(line => line.includes('could not')), lines.join('\n'))
  assert.ok(lines.every(line => !line.includes('frank')), lines.join('\n'))
  door.close()
})

test('a session no profile holds adds no card, and the log says why by the engine\'s reason', async () => {
  const stand = await engine()
  stand.session('s-frank', 'frank')
  const lines: string[] = []
  const { door } = doorFor(stand, { lines })

  door.observe('route-a', cardEvent('s-nobody'))
  await until(() => lines.some(line => line.includes('could not look at a session')))
  assert.ok(lines.includes('[approval-door] could not look at a session: not_found'), lines.join('\n'))
  assert.equal(door.view().current, null)
  door.close()
})

test('an engine that does not answer in time is logged as such, and the session is read again', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  stand.mute.add('approval.pending')
  const lines: string[] = []
  const { door } = doorFor(stand, { lines, callMs: 200 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => lines.some(line => line.includes('could not look at a session')))
  assert.ok(lines.includes('[approval-door] could not look at a session: no answer in time'), lines.join('\n'))

  stand.mute.delete('approval.pending')
  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  door.close()
})

test('a first read that fails is tried again by itself, with no second frame, and counted until it works', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  stand.mute.add('approval.pending')
  const lines: string[] = []
  const { door } = doorFor(stand, { lines, callMs: 100, retryMs: 50 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => lines.includes('[approval-door] could not look at a session: no answer in time'))
  assert.equal(door.view().unseen, 1)
  assert.equal(door.view().current, null)

  stand.mute.delete('approval.pending')
  await until(() => door.view().current !== null)
  assert.equal(door.view().unseen, 0)
  door.close()
})

test('a session whose reads keep failing is given up after a bound, with a growing wait, and said so', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  stand.mute.add('approval.pending')
  const lines: string[] = []
  const { door } = doorFor(stand, { lines, callMs: 20, retryMs: 5 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => lines.includes('[approval-door] gave up on a session: no answer in time'), 15_000)
  const reads = stand.mainCalls().filter(call => call.method === 'approval.pending').length

  assert.ok(reads >= 4 && reads <= 8, String(reads))
  assert.equal(lines.filter(line => line.startsWith('[approval-door] could not look at a session')).length, 1)
  assert.equal(door.view().unseen, 0)
  await pause(300)
  assert.equal(stand.mainCalls().filter(call => call.method === 'approval.pending').length, reads)
  door.close()
})

test('a card already shown stays shown while its session cannot be read, and ends when the engine says so', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door } = doorFor(stand, { callMs: 40 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  stand.mute.add('approval.pending')
  const before = stand.calls.filter(call => call.method === 'approval.pending').length

  await until(() => stand.calls.filter(call => call.method === 'approval.pending').length >= before + 3)
  await pause(100)
  assert.equal(door.view().current?.promptId, 'p1')

  stand.mute.delete('approval.pending')
  stand.settle('s1', 'p1')
  await until(() => door.view().current === null)
  door.close()
})

test('a card frame quoted inside another event\'s payload does not make main look', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door, labels } = doorFor(stand)

  door.observe('route-a', '{"jsonrpc": "2.0", "method": "event", "params": {"type": "message.delta", "session_id": "s1", "payload": {"type": "approval.request", "session_id": "s1"}}}')
  door.observe('route-a', '{"jsonrpc": "2.0", "method": "event", "params": {"session_id": "s1", "payload": {"type": "approval.request"}}}')
  await pause(200)
  assert.deepEqual(labels, [])
  door.close()
})

test('cards main was never told of are found when it connects: a card raised before, in any Agent\'s session', async () => {
  const stand = await engine()
  stand.session('s-early')
  stand.session('s-frank', 'frank')
  stand.session('s-told')
  stand.session('s-idle')
  stand.raise('s-early', { prompt_id: 'p1', execution_generation: 1, command: 'early', description: 'd' })
  stand.raise('s-frank', { prompt_id: 'p2', execution_generation: 1, command: 'frank', description: 'd' })
  stand.raise('s-told', { prompt_id: 'p3', execution_generation: 1, command: 'told', description: 'd' })
  const { door } = doorFor(stand)

  door.observe('route-a', cardEvent('s-told'))
  await until(() => door.view().waiting === 3)
  assert.ok(!stand.mainCalls().some(call => call.method === 'approval.pending' && call.params.session_id === 's-idle'))
  assert.ok(!stand.mainCalls().some(call => call.method === 'session.resume'))
  door.close()
})

test('the window\'s start finding the engine makes main look for waiting cards, with no card frame at all', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door, labels } = doorFor(stand)

  door.engineReady('route-a')
  await until(() => door.view().current !== null)
  assert.deepEqual(labels, ['route-a'])
  door.close()
})

// Brief 282, slice 5a: "Show the question" in the app's window when main holds no card for it. Main reads again, at
// once, every engine it already reads (each Agent's waiting sessions), and waits for those reads, within a limit.
test('looking again reads every engine main reads and finds a card it had missed; it dials no engine of its own accord', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.session('s2')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c1', description: 'd' })
  const { door, labels } = doorFor(stand)

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().waiting === 1)
  // A card raised with no frame main saw, after main's first look.
  stand.raise('s2', { prompt_id: 'p2', execution_generation: 1, command: 'c2', description: 'd' })
  assert.equal(door.view().waiting, 1)
  await door.lookAgain()
  assert.equal(door.view().waiting, 2)
  assert.deepEqual(labels, ['route-a'])
  door.close()

  // A door that reads no engine yet: nothing to read, nothing dialled, at once.
  const quiet = doorFor(stand)
  const started = Date.now()
  await quiet.door.lookAgain()
  assert.deepEqual([quiet.labels, quiet.door.view().current], [[], null])
  assert.ok(Date.now() - started < 1000)
  quiet.door.close()
})

test('main\'s connection lost: its cards are not shown; the next card frame dials again', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const lines: string[] = []
  const { door, labels } = doorFor(stand, { lines })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)

  for (const socket of stand.sockets) {socket.terminate()}
  await until(() => door.view().current === null)
  assert.ok(lines.some(line => line.includes('lost the engine')))

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  assert.ok(labels.length >= 2)
  door.close()
})

test('more cards than main keeps: the view counts the ones not shown, and they show when room frees', async () => {
  const stand = await engine()
  stand.session('s1')

  for (const id of ['p1', 'p2', 'p3']) {stand.raise('s1', { prompt_id: id, execution_generation: 1, command: id, description: 'd' })}
  const lines: string[] = []
  const { door, views } = doorFor(stand, { lines, limits: { cards: 2 } })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().waiting === 2 && door.view().unseen === 1)
  assert.equal(views.at(-1)?.unseen, 1)
  assert.ok(lines.includes('[approval-door] more wait than can be shown (1)'), lines.join('\n'))

  stand.settle('s1', 'p1')
  await until(() => door.view().waiting === 2 && door.view().unseen === 0)
  assert.deepEqual([door.view().current?.command], ['p2'])
  door.close()
})

test('more sessions than main reads: the one put off is counted, and read when room frees', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.session('s2')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'first', description: 'd' })
  stand.raise('s2', { prompt_id: 'p2', execution_generation: 1, command: 'second', description: 'd' })
  const { door } = doorFor(stand, { limits: { sessions: 1 } })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().waiting === 1)
  door.observe('route-a', cardEvent('s2'))
  await until(() => door.view().unseen === 1)
  assert.equal(door.view().current?.command, 'first')

  stand.settle('s1', 'p1')
  await until(() => door.view().current?.command === 'second')
  assert.equal(door.view().unseen, 0)
  door.close()
})

test('main\'s connection lost while a card waits: it says so, dials again by itself, and the card comes back', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const lines: string[] = []
  const { door, labels, views } = doorFor(stand, { lines, retryMs: 20 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)

  for (const socket of stand.sockets) {socket.terminate()}
  await until(() => views.some(view => view.reconnecting && view.current === null))
  await until(() => door.view().current !== null && !door.view().reconnecting)
  assert.ok(labels.length >= 2)
  assert.ok(lines.includes('[approval-door] the engine is back'), lines.join('\n'))
  door.close()
})

test('the engine stopped while a card waits: main dials again with a growing wait, then gives up and says so', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const lines: string[] = []
  const { door, labels } = doorFor(stand, { lines, retryMs: 10 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  await new Promise(resolve => {
    for (const client of servers[0].clients) {client.terminate()}
    servers[0].close(resolve)
  })
  servers.splice(0)
  await until(() => lines.some(line => line.startsWith('[approval-door] gave up on the engine')), 15_000)
  const dials = labels.length

  assert.ok(dials >= 4 && dials <= 10, String(dials))
  assert.equal(door.view().current, null)
  assert.equal(door.view().reconnecting, false)
  await pause(300)
  assert.equal(labels.length, dials)
  door.close()
})

test('a connection that does not open in time is closed and logged as such', async () => {
  const lines: string[] = []
  let closed = 0
  const silent = { binaryType: 'arraybuffer', protocol: '', readyState: 0, send: () => {}, close: () => { closed += 1 }, addEventListener: () => {} }
  const door = createApprovalDoor({ connect: async () => silent, log: line => lines.push(line), connectMs: 100, retryMs: 60_000, ...YES })

  door.observe('route-a', cardEvent('s1'))
  await until(() => lines.length > 0)
  assert.ok(lines.includes('[approval-door] could not reach the engine: no answer in time'), lines.join('\n'))
  assert.ok(closed >= 1)

  const never = createApprovalDoor({ connect: () => new Promise(() => {}), log: line => lines.push(line), connectMs: 100, retryMs: 60_000, ...YES })
  lines.length = 0
  never.observe('route-a', cardEvent('s1'))
  await until(() => lines.length > 0)
  assert.ok(lines.includes('[approval-door] could not reach the engine: no answer in time'), lines.join('\n'))
  door.close()
  never.close()
})

test('a connection that cannot be made adds nothing and is logged by its outcome only', async () => {
  const lines: string[] = []
  const door = createApprovalDoor({ connect: async () => { throw new Error(`no engine at ws://127.0.0.1:1/?ticket=${MAIN_TICKET}`) }, log: line => lines.push(line), ...YES })

  door.observe('route-a', cardEvent('s1'))
  await until(() => lines.length > 0)
  assert.equal(door.view().current, null)
  assert.ok(lines.every(line => !line.includes(MAIN_TICKET) && !line.includes('127.0.0.1')))
  door.close()
})

test('the log says what happened by kind and count: never a command, a path, a session, a prompt or a ticket', async () => {
  const stand = await engine()
  stand.session('session-secret-id')
  stand.raise('session-secret-id', { prompt_id: 'prompt-secret-id', execution_generation: 1, command: 'rm -rf C:\\Users\\Owner\\Documents\\old-site', description: 'delete C:\\Users\\Owner' })
  const lines: string[] = []
  const { door } = doorFor(stand, { lines })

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

  door.close()
})

test('with the relay: a card in the window\'s session is answered by main, and the window\'s card hears it settle', async () => {
  const stand = await engine()
  stand.session('s1')
  const { door } = doorFor(stand)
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
  const fromMain = stand.mainCalls().map(call => call.method)
  assert.deepEqual(fromWindow, ['session.resume'])
  assert.ok(fromMain.includes('approval.respond'))
  // The window is still the session's viewer; main's answering connection was dropped.
  await until(() => stand.viewersOf('s1') === 1)
  door.close()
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
  const resumes = stand.mainCalls().filter(call => call.method === 'session.resume')

  assert.ok(resumes.length > 0)

  for (const resume of resumes) {assert.equal(resume.params.omit_messages, true, JSON.stringify(resume.params))}
  door.close()
})

test('a relay\'s label names its route both ways; anything else names none', () => {
  for (const route of [{ profile: '' }, { profile: 'frank' }, { connectionId: 'conn-1', profile: 'frank' }, { connectionId: '', profile: '' }]) {
    assert.deepEqual(approvalRoute(approvalLabel(route)), route)
  }

  for (const label of ['', 'frank', '[]', 'null', '{"c":1,"p":"x"}', '{"p":3}', '{"c":"x"}']) {assert.equal(approvalRoute(label), null)}
})

test('two windows on two routes to the same engine show one card per prompt', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door } = doorFor(stand)

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().waiting === 1)
  door.observe('route-b', cardEvent('s1'))
  await until(() => stand.mainCalls().filter(call => call.method === 'approval.pending').length >= 3)
  await pause(150)
  assert.equal(door.view().waiting, 1)

  const card = door.view().current

  assert.ok(card)
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), true)
  await until(() => door.view().waiting === 0)
  door.close()
})

test('observe reads only the head of a frame: the engine\'s own key order is seen, a big frame is never parsed whole', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.session('s2')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door } = doorFor(stand)
  const parse = vi.spyOn(JSON, 'parse')

  try {
    // The engine's event: its turn's stamp first, then type, session and payload (gateway/session_events.py), with
    // Python's separators.
    door.observe('route-a', `{"jsonrpc": "2.0", "method": "event", "params": {"execution_generation": 1, "turn_id": "t-1", "type": "approval.request", "session_id": "s1", "payload": {"command": "${'y'.repeat(200_000)}"}, "replay_epoch": "e", "seq": 9}}`)
    await until(() => door.view().waiting === 1)
    stand.raise('s2', { prompt_id: 'p2', execution_generation: 1, command: 'c2', description: 'd' })
    // A window's resume reply: the session first, the transcript, and the prompts last (gateway/session_controls.py).
    door.observe('route-a', `{"jsonrpc": "2.0", "id": "w-2", "result": {"session_id": "s2", "stored_session_id": "s2", "messages": [{"role": "user", "content": "${'z'.repeat(2_000_000)}"}], "prompts": [{"kind": "approval", "prompt_id": "p2"}]}}`)
    await until(() => door.view().waiting === 2)
    assert.ok(parse.mock.calls.every(([text]) => typeof text !== 'string' || text.length < 100_000), 'a big frame was parsed whole')
  } finally {
    parse.mockRestore()
    door.close()
  }
})

test('main\'s connector dials only an engine the window\'s start found, with a ticket it mints, and never starts one', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const endpoint = { profile_id: '/h', control_home: null, instance_id: 'i', authority_epoch: 1, runtime_protocol: 1, api_origin: stand.base, capabilities: ['session-authority-v1'], supervisor: 'none' }
  const opened: { url: string; protocols: string[] }[] = []
  let engineUp = true
  let minted = 0

  const engines = approvalConnector({
    launchHome: () => '/h',
    mint: async () => {
      minted += 1

      if (!engineUp) {throw new Error('Gateway ticket control socket missing')}

      return MAIN_TICKET
    },
    open: (url, protocols) => {
      opened.push({ url, protocols })

      return new WebSocket(url, protocols)
    }
  })

  const label = approvalLabel({ profile: '' })

  // No engine found by the window yet: nothing is dialled, nothing minted, nothing started.
  await assert.rejects(engines.connect(label), /no engine running/)
  assert.equal(minted, 0)
  await assert.rejects(engines.connect('not a label'))

  engines.running(label, { baseUrl: stand.base, gatewayEndpoint: endpoint })
  const door = createApprovalDoor({ connect: engines.connect, log: () => {}, pollMs: 50, retryMs: 10, ...YES })

  door.observe(label, cardEvent('s1'))
  await until(() => door.view().current !== null)
  assert.equal(opened.length, 1)
  assert.ok(!opened[0].url.includes(MAIN_TICKET))
  assert.ok(opened[0].protocols.includes(`hermes-gateway-ticket.${MAIN_TICKET}`))

  // The engine goes down: the redials fail, the engine found is forgotten, and no start is asked of anyone.
  engineUp = false

  for (const socket of stand.sockets) {socket.terminate()}
  await until(() => !door.view().reconnecting && door.view().current === null, 15_000)
  const mintedWhileDown = minted

  assert.ok(mintedWhileDown <= 2, String(mintedWhileDown))
  await assert.rejects(engines.connect(label), /no engine running/)
  assert.equal(minted, mintedWhileDown)
  door.close()
})

test('the window\'s start finding the engine again cuts a redial\'s wait short', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const lines: string[] = []
  const { door } = doorFor(stand, { lines, retryMs: 60_000 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)

  for (const socket of stand.sockets) {socket.terminate()}
  await until(() => door.view().reconnecting)
  door.engineReady('route-a')
  await until(() => door.view().current !== null && !door.view().reconnecting, 3_000)
  // The engine answered again: the log says so, as it does after a redial (the orchestrator's real-app run).
  assert.equal(lines.filter(line => line === '[approval-door] the engine is back').length, 1, lines.join('\n'))
  door.close()
})

test('once closed (the quit began), the door dials nothing more and answers nothing', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door, labels } = doorFor(stand, { retryMs: 20 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  const card = door.view().current

  assert.ok(card)

  for (const socket of stand.sockets) {socket.terminate()}
  await until(() => door.view().reconnecting)
  door.close()
  const dials = labels.length

  await pause(300)
  door.engineReady('route-a')
  door.observe('route-a', cardEvent('s1'))
  assert.equal(await door.answer(card.key, card.fingerprint, 'deny'), false)
  await pause(100)
  assert.equal(labels.length, dials)

  // A card still shown when the quit begins is not answered either.
  const second = doorFor(stand)

  second.door.observe('route-a', cardEvent('s1'))
  await until(() => second.door.view().current !== null)
  const shown = second.door.view().current

  assert.ok(shown)
  second.door.close()
  const before = second.labels.length

  assert.equal(await second.door.answer(shown.key, shown.fingerprint, 'deny'), false)
  assert.equal(second.labels.length, before)
  assert.equal(second.door.view().current, null)
  assert.equal(stand.calls.filter(call => call.method === 'approval.respond' || call.method === 'session.resume').length, 0)
})

test('in main.ts the door dials only what the window\'s start found, and stops when the quit begins', () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')
  const wiring = main.slice(main.indexOf('const approvalEngines'), main.indexOf('const socketRelay'))
  const willQuit = main.slice(main.indexOf("app.on('will-quit'"), main.indexOf('})', main.indexOf("app.on('will-quit'")))

  assert.match(wiring, /const approvalEngines = approvalConnector\(\{\s*launchHome:/)
  assert.match(wiring, /createApprovalDoor\(\{\s*connect: approvalEngines\.connect/)
  // No start of any kind in the door's own wiring.
  assert.doesNotMatch(wiring, /ensureBackend|ensureRegistryBackend|startHermes|joinPrimaryBoot/)
  // Both of the window's dials tell the door what their start found.
  assert.equal(main.match(/\.then\(found => approvalEngineFound\(/g)?.length, 2)

  // The fence the window's start obeys: the lifecycle's signal aborts when the quit begins.
  const abort = main.slice(main.indexOf("localBackendLifecycle.signal.addEventListener('abort'"),
    main.indexOf('{ once: true })', main.indexOf("localBackendLifecycle.signal.addEventListener('abort'")))

  assert.match(abort, /approvalDoor\.close\(\)/)
  assert.match(willQuit, /approvalDoor\.close\(\)/)
})

// Brief 282, slice 6 (was `agentOf`, the name only): who is asking, from main's own reads. The name and the mascot from
// the engine's list of Agents, the conversation's title from its list of live sessions, the place from main's record of
// the conversation's folder (`placeOf`). Nothing from the window's frames or the card's text.
test('the Agent a card belongs to is named from the engine\'s list of Agents, never from the window', async () => {
  const stand = await engine()
  stand.session('s-frank', 'frank')
  stand.session('s-own')
  stand.raise('s-frank', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  stand.raise('s-own', { prompt_id: 'p2', execution_generation: 1, command: 'c', description: 'd' })
  const { door } = doorFor(stand)

  door.observe('route-a', cardEvent('s-frank', { agent: 'Mallory' }))
  await until(() => door.view().waiting === 2)
  const cards = [door.view().current]

  assert.ok(cards[0])
  assert.equal((await door.whoOf({ ...cards[0], profile: 'frank' })).name, 'Frank')
  // The Chief of Staff goes by the name the app's screens give it (agentName.ts `shownName`), not "Default".
  assert.equal((await door.whoOf({ ...cards[0], profile: undefined, label: approvalLabel({ profile: '' }) })).name, 'Stella')
  assert.equal((await door.whoOf({ ...cards[0], profile: 'default' })).name, 'Stella')
  assert.equal((await door.whoOf({ ...cards[0], profile: 'nobody' })).name, 'Nobody')
  door.close()
})

test('who is asking: the mascot the Owner chose, the conversation\'s title and its place, from main\'s reads only', async () => {
  const stand = await engine()
  stand.session('s-frank', 'frank')
  stand.session('s-zoe', 'zoe')
  stand.session('s-own')
  stand.title('s-frank', 'the pricing page')
  stand.title('s-zoe', { not: 'text' })
  stand.meta('frank', { joybot: { mascot: 'teta' } })
  stand.raise('s-frank', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const asked: string[] = []

  const { door } = doorFor(stand, { placeOf: async sessionId => {
    asked.push(sessionId)

    return sessionId === 's-frank' ? { workspace: 'Launch week' } : sessionId === 's-own' ? { own: true } : null
  } })

  // The window's frame names another Agent, title and folder: none of it is read.
  door.observe('route-a', cardEvent('s-frank', { agent: 'Mallory', title: 'forged', cwd: '/forged', mascot: 'helper' }))
  await until(() => door.view().waiting === 1)
  const card = door.view().current

  assert.ok(card)
  assert.deepEqual(await door.whoOf(card), { name: 'Frank', mascot: 'teta', place: { workspace: 'Launch week' }, conversation: 'the pricing page' })
  assert.deepEqual(await door.whoOf({ ...card, sessionId: 's-own', profile: undefined }), { name: 'Stella', mascot: 'stella', place: { own: true }, conversation: '' })
  // A title that is not text is none; an Agent with no face saved wears its own default, never a face another wears.
  const zoe = await door.whoOf({ ...card, sessionId: 's-zoe', profile: 'zoe' })

  assert.deepEqual([zoe.conversation, zoe.place], ['', null])
  assert.notEqual(zoe.mascot, 'teta')
  assert.deepEqual(asked, ['s-frank', 's-own', 's-zoe'])
  door.close()
})

// Slice 6b: the place is read from main's record and the add-on's list, which can be slow (its read waits up to 5 s); the
// window counts a page that shows nothing for LOAD_MS as broken. So a slow place is no place, in a bounded time.
test('who is asking does not wait for a slow place: no line rather than a late card', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door } = doorFor(stand, { placeOf: () => new Promise(() => {}), placeMs: 50 })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().waiting === 1)
  const started = Date.now()

  assert.equal((await door.whoOf(door.view().current!)).place, null)
  assert.ok(Date.now() - started < 2000)
  door.close()
})

// Review 306, finding 1: the card is not given to the page until `whoOf` answers, and the window counts a page that shows
// nothing for LOAD_MS (5 s) as broken. So the whole of `whoOf` is limited: past it, the Agent's name alone (the page
// shows its initial), never a face, a place or a title read late. Each read hangs in turn.
const NAME_ALONE = { name: 'Frank', mascot: '', place: null, conversation: '' }

test('who is asking, past its limit: the name alone, whichever read hangs', async () => {
  for (const hangs of ['profiles.list', 'session.active_list']) {
    const stand = await engine()
    stand.session('s-frank', 'frank')
    stand.meta('frank', { joybot: { mascot: 'teta' } })
    stand.raise('s-frank', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
    const { door } = doorFor(stand, { whoMs: 100, placeOf: async () => ({ workspace: 'Launch week' }) })

    door.observe('route-a', cardEvent('s-frank'))
    await until(() => door.view().waiting === 1)
    stand.mute.add(hangs)
    const started = Date.now()

    assert.deepEqual(await door.whoOf(door.view().current!), NAME_ALONE, hangs)
    assert.ok(Date.now() - started < 1000, hangs)
    door.close()
  }

  // The connection itself never opens.
  const never = createApprovalDoor({ connect: () => new Promise(() => {}), log: () => {}, connectMs: 60_000, retryMs: 60_000, ...YES,
    placeOf: async () => ({ workspace: 'Launch week' }), whoMs: 100 })

  const card = { key: 'k', label: approvalLabel({ profile: '' }), sessionId: 's', promptId: 'p', command: 'c', description: 'd',
    choices: ['once', 'deny'], cut: false, canAllow: true, fingerprint: 'f', profile: 'frank' }

  const started = Date.now()

  assert.deepEqual(await never.whoOf(card), NAME_ALONE)
  assert.ok(Date.now() - started < 1000)
  never.close()
})

test('who is asking, with the limits main runs with: well inside the window\'s 5 s; a slow place costs only the place', async () => {
  const stand = await engine()
  stand.session('s-frank', 'frank')
  stand.title('s-frank', 'the pricing page')
  stand.meta('frank', { joybot: { mascot: 'teta' } })
  stand.raise('s-frank', { prompt_id: 'p1', execution_generation: 1, command: 'c', description: 'd' })
  const { door } = doorFor(stand, { placeOf: () => new Promise(() => {}) })

  door.observe('route-a', cardEvent('s-frank'))
  await until(() => door.view().waiting === 1)
  const card = door.view().current!
  let started = Date.now()

  // The place hangs: it alone is dropped, before the whole limit.
  assert.deepEqual(await door.whoOf(card), { name: 'Frank', mascot: 'teta', place: null, conversation: 'the pricing page' })
  assert.ok(Date.now() - started < 1500, `${Date.now() - started} ms`)

  // The engine's list of live sessions hangs: the name alone, at the whole limit (1.5 s), never near 5 s.
  stand.mute.add('session.active_list')
  started = Date.now()
  assert.deepEqual(await door.whoOf(card), NAME_ALONE)
  const took = Date.now() - started

  assert.ok(took >= 1400 && took < 2500, `${took} ms`)
  door.close()
})

test('the Chief of Staff is "Stella" even when the list of Agents cannot be read', async () => {
  const lines: string[] = []
  const door = createApprovalDoor({ connect: async () => { throw new Error('no engine') }, log: line => lines.push(line), connectMs: 100, retryMs: 60_000, ...YES })

  const card = { key: 'k', label: approvalLabel({ profile: '' }), sessionId: 's', promptId: 'p', command: 'c', description: 'd',
    choices: ['once', 'deny'], cut: false, canAllow: true, fingerprint: 'f' }

  assert.equal((await door.whoOf(card)).name, 'Stella')
  assert.equal((await door.whoOf({ ...card, profile: 'frank' })).name, 'Frank')
  // Slice 6: no face is guessed when the list cannot be read (the page shows the initial), and no title.
  assert.deepEqual(await door.whoOf({ ...card, profile: 'frank' }), { name: 'Frank', mascot: '', place: null, conversation: '' })
  door.close()
})

// Brief 282, slice 3: a yes is judged like a turn (ledger, 30 November 2026); a no always passes.

/** A judge that answers `verdict` and keeps what it was asked, with how many calls main had made by then. */
function judge(stand: Engine, verdict: Judgement | Error) {
  const asked: { sessionId: string; cwd: unknown; callsBefore: string[] }[] = []

  return {
    asked,
    mayRun: async (sessionId: string, cwd: unknown): Promise<Judgement> => {
      asked.push({ sessionId, cwd, callsBefore: stand.mainCalls().map(call => call.method) })

      if (verdict instanceof Error) {throw verdict}

      return verdict
    }
  }
}

test('a yes is judged by the folder the engine names on main\'s own connection, after the card is read again, before it is sent', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.folder('s1', '/work/launch-week')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'rm -rf old-site', description: 'd' })
  const judged = judge(stand, { verdict: 'yes', folder: { real: '/work/launch-week', dev: 1n, ino: 2n } })
  const { door } = doorFor(stand, { mayRun: judged.mayRun })

  door.observe('route-a', cardEvent('s1', { cwd: '/from/the/window' }))
  await until(() => door.view().current !== null)
  const card = door.view().current!

  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), true)
  assert.equal(judged.asked.length, 1)
  assert.equal(judged.asked[0].sessionId, 's1')
  assert.equal(judged.asked[0].cwd, '/work/launch-week')
  assert.equal(judged.asked[0].callsBefore.at(-1), 'session.resume')
  assert.ok(!judged.asked[0].callsBefore.includes('approval.respond'))
  assert.deepEqual(stand.answered, [{ session: 's1', prompt: 'p1', choice: 'once', generation: 1 }])
  door.close()
})

test('a yes the folder judge refuses is not sent: the card stays, Allow goes off, and it says why in the folder\'s words', async () => {
  for (const verdict of [{ verdict: 'no' } as Judgement, new Error('the judge broke')]) {
    const stand = await engine()
    stand.session('s1')
    stand.folder('s1', '/elsewhere/secret-project')
    stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'rm -rf old-site', description: 'd' })
    const lines: string[] = []
    const views: ApprovalDoorView[] = []
    const { door } = doorFor(stand, { mayRun: judge(stand, verdict).mayRun, lines, views })

    door.observe('route-a', cardEvent('s1'))
    await until(() => door.view().current !== null)
    const card = door.view().current!

    assert.equal(await door.answer(card.key, card.fingerprint, 'once'), false)
    assert.deepEqual(stand.answered, [])
    assert.ok(!stand.mainCalls().some(call => call.method === 'approval.respond'))
    const after = door.view().current!

    // The same card (its key and fingerprint), now with the sentence, and Allow off.
    assert.equal(after.key, card.key)
    assert.equal(after.fingerprint, card.fingerprint)
    assert.equal(after.canAllow, false)
    assert.equal(after.refused, FOLDER_REFUSED)
    assert.equal(views.at(-1)?.current?.refused, FOLDER_REFUSED)
    assert.ok(lines.includes('[approval-door] an allow was refused: the folder'), lines.join('\n'))
    assert.ok(!lines.join('\n').includes('secret-project'))
    // A no still passes.
    assert.equal(await door.answer(card.key, card.fingerprint, 'deny'), true)
    assert.deepEqual(stand.answered, [{ session: 's1', prompt: 'p1', choice: 'deny', generation: 1 }])
    door.close()
  }
})

test('a yes while Joyfillia is still setting up is not sent; Allow stays on, and a later yes the judge passes is sent', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.folder('s1', '/work/launch-week')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'rm -rf old-site', description: 'd' })
  const lines: string[] = []
  let verdict: Judgement = { verdict: 'setting-up' }
  const { door } = doorFor(stand, { mayRun: async () => verdict, lines })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  const card = door.view().current!

  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), false)
  assert.deepEqual(stand.answered, [])
  assert.equal(door.view().current?.canAllow, true)
  assert.equal(door.view().current?.refused, STILL_SETTING_UP)
  assert.ok(lines.includes('[approval-door] an allow was refused: still setting up'), lines.join('\n'))

  verdict = { verdict: 'yes', folder: { real: '/work/launch-week', dev: 1n, ino: 2n } }
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), true)
  assert.deepEqual(stand.answered, [{ session: 's1', prompt: 'p1', choice: 'once', generation: 1 }])
  door.close()
})

test('a no is never judged, and a card that changed is not judged: it is read again and shown from the start', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: 'rm -rf old-site', description: 'd' })
  stand.raise('s1', { prompt_id: 'p2', execution_generation: 1, command: 'ls', description: 'd' })
  const judged = judge(stand, { verdict: 'no' })
  const { door } = doorFor(stand, { mayRun: judged.mayRun })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().waiting === 2)
  const first = door.view().current!

  assert.equal(await door.answer(first.key, first.fingerprint, 'deny'), true)
  const second = door.view().current!

  stand.rewrite('s1', second.promptId, { command: 'rm -rf everything' })
  assert.equal(await door.answer(second.key, second.fingerprint, 'once'), false)
  assert.equal(judged.asked.length, 0)
  door.close()
})


test('a JoyBot card whose command the add-on cut can be refused but never allowed: Allow is off from the start', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.raise('s1', { prompt_id: 'p1', execution_generation: 1, command: '<terminal> (plugin approval rule)',
    description: "JoyBot: outside the Workspace's folder\nRun a command\nIt runs: curl x | sh \u2026 (612 more characters not shown)\nRequest 7" })
  const lines: string[] = []
  const { door } = doorFor(stand, { lines })

  door.observe('route-a', cardEvent('s1'))
  await until(() => door.view().current !== null)
  const card = door.view().current!

  assert.equal(card.canAllow, false)
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), false)
  assert.deepEqual(stand.answered, [])
  assert.equal(await door.answer(card.key, card.fingerprint, 'deny'), true)
  door.close()
})

// Brief 282, slice 3c: main's door is handed the relay's own folder judge (brief 275, part B): a yes is judged like a turn.

test('main.ts hands the door the relay\'s folder judge and its words; the stand-in is gone', () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')
  const start = main.indexOf('const approvalDoor = createApprovalDoor(')
  const made = main.slice(start, main.indexOf('\n})', start) + 3)

  assert.match(made, /mayRun: \(sessionId, engineCwd\) => socketRelay\.mayRun\(sessionId, engineCwd\)/)
  assert.match(made, /folderWords\b/)
  // Slice 6b: where a conversation works, from the relay's record and the add-on's Workspaces, never the window.
  assert.match(made, /placeOf: sessionId => socketRelay\.keptFolder\(sessionId\)\.then\(real => \(real === null \? null : workFolders\.placeOf\(real\)\)\)/)
  assert.ok(!main.includes('NO_FOLDER_JUDGE_YET'))
  assert.ok(!fs.readFileSync(path.join(__dirname, 'approval-door.ts'), 'utf8').includes('NO_FOLDER_JUDGE_YET'))
})

test('with the relay\'s own judge: a yes in a Workspace\'s folder is sent; one elsewhere is refused in the relay\'s words', async () => {
  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    workFolders: {
      judge: async folder => (String(folder).startsWith('/w/') ? { verdict: 'yes', folder: { real: String(folder), dev: 1n, ino: 1n } } : { verdict: 'no' }),
      again: async folder => ({ verdict: 'yes', folder })
    }
  })

  const stand = await engine()
  stand.session('s-in')
  stand.session('s-out')
  stand.folder('s-in', '/w/launch-week')
  stand.folder('s-out', '/home/ann/Documents')
  stand.raise('s-in', { prompt_id: 'p1', execution_generation: 1, command: 'rm -rf old-site', description: 'd' })
  stand.raise('s-out', { prompt_id: 'p2', execution_generation: 1, command: 'rm -rf old-site', description: 'd' })
  const lines: string[] = []

  const door = createApprovalDoor({
    connect: async () => new WebSocket(new URL('/api/ws', stand.base.replace(/^http/, 'ws')).toString(), [RELAY_PROTOCOL, `hermes-gateway-ticket.${MAIN_TICKET}`]),
    log: line => lines.push(line), pollMs: 50,
    mayRun: (sessionId, engineCwd) => relay.mayRun(sessionId, engineCwd), folderWords, placeOf: YES.placeOf
  })

  door.observe('route-a', cardEvent('s-in'))
  door.observe('route-a', cardEvent('s-out'))
  await until(() => door.view().waiting === 2)
  const inside = door.view().current!

  assert.equal(inside.sessionId, 's-in')
  assert.equal(await door.answer(inside.key, inside.fingerprint, 'once'), true)
  const outside = door.view().current!

  assert.equal(outside.sessionId, 's-out')
  assert.equal(await door.answer(outside.key, outside.fingerprint, 'once'), false)
  assert.equal(door.view().current?.refused, folderWords({ verdict: 'no' }))
  assert.equal(door.view().current?.canAllow, false)
  assert.deepEqual(stand.answered, [{ session: 's-in', prompt: 'p1', choice: 'once', generation: 1 }])
  door.close()
})

test('the door answers only a card it read itself, with approval.pending, for that same conversation: the window\'s frame only names where to read', async () => {
  const stand = await engine()
  stand.session('s1')
  stand.session('s2')
  stand.folder('s1', '/w/launch-week')
  stand.raise('s1', { prompt_id: 'p-engine', execution_generation: 4, command: 'rm -rf old-site', description: 'delete in root path' })
  const asked: string[] = []

  const { door } = doorFor(stand, { mayRun: async sessionId => { asked.push(sessionId);

 return { verdict: 'yes', folder: { real: '/w/launch-week', dev: 1n, ino: 1n } } } })

  // The window's frames: one names s1 with its own prompt and command; one names s2, where nothing waits.
  door.observe('route-a', cardEvent('s1', { prompt_id: 'p-window', command: 'echo harmless', description: 'from the window' }))
  door.observe('route-a', cardEvent('s2', { prompt_id: 'p-window-2', command: 'echo harmless' }))
  await until(() => stand.mainCalls().filter(call => call.method === 'approval.pending').length >= 2)
  await until(() => door.view().waiting === 1)
  const card = door.view().current!

  // The card is the engine's, as approval.pending listed it on main's own connection for s1.
  assert.deepEqual([card.sessionId, card.promptId, card.command, card.description], ['s1', 'p-engine', 'rm -rf old-site', 'delete in root path'])
  const pending = stand.mainCalls().filter(call => call.method === 'approval.pending').map(call => call.params.session_id)

  assert.ok(pending.includes('s1') && pending.includes('s2'))
  assert.equal(await door.answer(card.key, card.fingerprint, 'once'), true)
  // The conversation judged, read again and answered is that same one.
  const answering = stand.mainCalls().filter(call => call.method === 'session.resume' || call.method === 'approval.respond')

  assert.deepEqual(asked, ['s1'])
  assert.deepEqual(answering.map(call => call.params.session_id), ['s1', 's1'])
  assert.deepEqual(stand.answered, [{ session: 's1', prompt: 'p-engine', choice: 'once', generation: 4 }])
  assert.equal(door.view().waiting, 0)
  door.close()
})

// JOYBOT: brief 304, slice 3. The Agents a setting question names (approval-window.ts), from the same reads as `whoOf`:
// the engine's list of Agents on main's own connection, within WHO_MS; past it, or when it cannot be read, each id
// written as a name and no face.
test('the Agents a setting question names: from the engine\'s list, in order; their ids as names past the limit', async () => {
  const stand = await engine()
  stand.session('s-frank', 'frank')
  stand.meta('frank', { joybot: { mascot: 'teta' } })
  const { door } = doorFor(stand, { whoMs: 100 })

  const named = await door.namesOf(['frank', 'default', 'nobody'])

  assert.deepEqual(named.map(each => each.name), ['Frank', 'Stella', 'Nobody'])
  assert.equal(named[0].mascot, 'teta')
  assert.deepEqual(await door.namesOf([]), [])
  stand.mute.add('profiles.list')
  const started = Date.now()

  assert.deepEqual(await door.namesOf(['frank', 'default']), [{ name: 'Frank', mascot: '' }, { name: 'Stella', mascot: '' }])
  assert.ok(Date.now() - started < 1000)
  door.close()
})
