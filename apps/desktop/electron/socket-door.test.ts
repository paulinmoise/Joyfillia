// JOYBOT: brief 275, slice 0. The socket door's list: which methods the app's window may send on the engine's main
// socket, the arguments some of them may carry, how a frame is read before it is matched, and the record of a frame not
// on the list, which names its method and never a value.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import ts from 'typescript'
import { afterEach, test } from 'vitest'

import { ENGINE_READ_PATHS, engineRequestsIn, MUTATION_PAYLOADS, recordSocketDoor, resetSocketDoorRecord, SOCKET_DOOR, SOCKET_DOOR_PARAMS, socketDoorAnswer, socketDoorPass } from './socket-door'

const REPO = path.resolve(__dirname, '../../..')
const SRC = path.join(REPO, 'apps/desktop/src')

afterEach(() => resetSocketDoorRecord())

const frame = (method: unknown, params?: unknown, extra: Record<string, unknown> = {}) =>
  JSON.stringify({ jsonrpc: '2.0', id: 1, method, ...(params === undefined ? {} : { params }), ...extra })

const ask = (method: unknown, params?: unknown) => socketDoorAnswer(frame(method, params))

/** The methods written down in docs/engineering/the-main-socket-methods.md, with their road and kind. */
function writtenMethods(): Map<string, { road: string; kind: string }> {
  const doc = fs.readFileSync(path.join(REPO, 'docs/engineering/the-main-socket-methods.md'), 'utf8')
  const table = doc.split('## The methods')[1] ?? ''
  const rows = [...table.matchAll(/^\| `([^`]+)` \| ([a-z+]+) \| `[^`]+` \| [^|]+ \| ([A-Z]*) \|$/gm)]

  return new Map(rows.map(([, method, road, kind]) => [method, { road, kind }]))
}

test('the frames the beta sends are on the list', () => {
  for (const [method, params] of [
    ['gateway.ping', undefined],
    ['gateway.ping', {}],
    ['session.create', { request_id: 'r', source: 'gui', cwd: '/w', cwd_explicit: true }],
    ['prompt.submit', { session_id: 's', text: 'hello', submission_id: 'x' }],
    ['session.resume', { session_id: 's', profile: 'default' }],
    ['profiles.list', null],
    ['cli.exec', { argv: ['-p', 'chief-of-staff', 'sessions', 'refresh-prompts', '--json'] }],
    ['config.set', { key: 'approvals.mode', value: 'manual' }],
    ['config.set', { key: 'approvals.mode', value: 'smart', profile: 'writer' }],
    ['config.set', { key: 'busy', value: 'queue', session_id: 's' }],
    ['approval.respond', { session_id: 's', request_id: 'r', choice: 'once', profile: 'writer' }],
    ['approval.respond', { session_id: 's', execution_generation: 2, prompt_id: 'p', choice: 'deny' }]
  ] as const) {
    assert.deepEqual(ask(method, params), { listed: true, method }, `${method} ${JSON.stringify(params)}`)
  }
})

test('the roads the run found are not on the list', () => {
  for (const method of ['shell.exec', 'tools.configure', 'model.save_key', 'vault.preview.fill', 'vault.unlock',
    'diagnostics.share_nous', 'billing.charge', 'browser.manage', 'rollback.restore', 'session.foreign.import', 'request.answer']) {
    assert.deepEqual(ask(method, {}), { listed: false, method, why: 'not-listed' }, method)
  }
})

test('cli.exec carries only the command Joyfillia sends', () => {
  for (const argv of [
    ['config', 'set', 'approvals.mode', 'off'],
    ['-p', 'default', 'gateway', 'status'],
    ['profile', 'delete', 'writer', '--yes'],
    ['profile', 'describe', 'writer', '--text', 'x'],
    ['--profile', 'writer', 'config', 'unset', 'model'],
    ['-p', 'writer', 'sessions', 'refresh-prompts'],
    ['-p', 'writer', 'sessions', 'refresh-prompts', '--json', '--yes'],
    ['-p', '../writer', 'sessions', 'refresh-prompts', '--json'],
    ['-p', 'Writer', 'sessions', 'refresh-prompts', '--json'],
    ['-p', 'writer\n', 'sessions', 'refresh-prompts', '--json'],
    ['-p', '--profile=x', 'sessions', 'refresh-prompts', '--json'],
    ['-p', 3, 'sessions', 'refresh-prompts', '--json'],
    []
  ]) {
    assert.equal(ask('cli.exec', { argv }).why, 'params', JSON.stringify(argv))
  }

  assert.equal(ask('cli.exec', { argv: 'sessions refresh-prompts' }).why, 'params')
  assert.equal(ask('cli.exec', {}).why, 'params')
  assert.equal(ask('cli.exec').why, 'params')
  assert.equal(ask('cli.exec', { argv: ['-p', 'writer', 'sessions', 'refresh-prompts', '--json'], timeout: 600 }).why, 'params')
})

test('config.set takes only the keys and values Joyfillia writes', () => {
  for (const params of [
    { key: 'approvals.mode', value: 'off' },
    { key: 'approvals.mode', value: 'MANUAL' },
    { key: 'approvals.mode', value: 'manual', session_id: 's' },
    { key: 'yolo', value: 'on', session_id: 's' },
    { key: 'busy', value: 'interrupt', session_id: 's' },
    { key: 'busy', value: 'queue' },
    { key: 'approvals.mode' },
    { key: 'approvals.mode ', value: 'manual' },
    { key: 'approvals.mode', value: 'manual', profile: 7 },
    {}
  ]) {
    assert.equal(ask('config.set', params).why, 'params', JSON.stringify(params))
  }
})

test('approval.respond answers once or deny, one card, never every card or for good', () => {
  for (const params of [
    { session_id: 's', request_id: 'r', choice: 'always' },
    { session_id: 's', request_id: 'r', choice: 'session' },
    { session_id: 's', request_id: 'r', choice: 'Once' },
    { session_id: 's', choice: 'once', all: true },
    { session_id: 's', request_id: 'r' },
    { request_id: 'r', choice: 'once' },
    { session_id: 's', prompt_id: 'p', execution_generation: '2', choice: 'once' },
    { session_id: 's', prompt_id: 'p', execution_generation: 1.5, choice: 'once' }
  ]) {
    assert.equal(ask('approval.respond', params).why, 'params', JSON.stringify(params))
  }
})

test('the names the record found on the second app are on the list (brief 275, slice 1), but the engine maker\'s two', () => {
  for (const [method, params] of [
    ['client.capabilities', { desktop_local: true }],
    ['client.capabilities', { server_requests: true }],
    ['pet.info', { profile: 'default' }],
    ['onboarding.state', {}],
    ['wake.status', {}],
    ['mcp.servers.status', {}],
    ['setup.status', {}],
    ['free_tier.status', undefined],
    ['billing.state', {}],
    ['subscription.state', {}],
    ['plugins.manage', { action: 'list' }],
    ['plugins.manage', { action: 'list', profile: 'writer' }]
  ] as const) {
    assert.deepEqual(ask(method, params), { listed: true, method }, `${method} ${JSON.stringify(params)}`)
  }
})

// Brief 275, slice 2, sent back (1): what a Session's own panels send, found by running every path. Reads of the
// Session's state take its id and profile and nothing else; the rest take what their one caller sends.
test("the Session's own panels pass in the shapes their callers send, and nothing wider", () => {
  for (const [method, params] of [
    // store/session-control.ts (refreshSessionControl), the status stack (use-subagent-snapshot.ts, composer-status.ts).
    ['session.control.read', { session_id: 's' }],
    ['session.control.read', { session_id: 's', profile: 'frank' }],
    ['subagent.list', { session_id: 's' }],
    ['process.list', { session_id: 's', profile: 'frank' }],
    // composer-status.ts (stopBackgroundProcess, resetSessionBackground): one of the Session's own programs.
    ['process.kill', { process_id: 'proc_1', session_id: 's' }],
    ['process.kill', { process_id: 'proc_1', session_id: 's', profile: 'frank' }],
    // app/contrib/hooks/use-live-work-roster.ts (readSource): which conversations of a profile have work running.
    ['subagent.roster', {}],
    ['subagent.roster', { profile: 'frank' }],
    // store/projects.ts (refreshProjects, refreshProjectTreeOn) and store/gateway-project-looks.ts.
    ['projects.list', { profile: 'frank' }],
    ['projects.tree', { preview_limit: 3, profile: 'frank' }],
    // slash-session-commands.ts (undoRollbackHint): /undo's note on the files the undone turns changed.
    ['rollback.list', { session_id: 's', undo_since: 1764467700.5 }],
    ['rollback.list', { session_id: 's', undo_since: 1764467700, undo_message_id: 12, profile: 'frank' }]
  ] as const) {
    assert.deepEqual(ask(method, params), { listed: true, method }, `${method} ${JSON.stringify(params)}`)
  }

  for (const [method, params] of [
    ['session.control.read', {}],
    ['session.control.read', { session_id: 's', action: 'mode.set' }],
    ['subagent.list', { session_id: 's', subagent_id: 'x' }],
    ['process.list', { session_id: 7 }],
    ['process.kill', { session_id: 's' }],
    ['process.kill', { process_id: 'p' }],
    ['process.kill', { process_id: 'p', session_id: 's', all: true }],
    ['subagent.roster', { session_id: 's' }],
    ['projects.list', {}],
    ['projects.list', { profile: 'frank', cwd: '/' }],
    ['projects.tree', { profile: 'frank', session_limit: 5000 }],
    ['projects.tree', { preview_limit: -1, profile: 'frank' }],
    // /rollback's own reads and writes: not sent by any offered command.
    ['rollback.list', { session_id: 's' }],
    ['rollback.list', { session_id: 's', undo_since: 1, all: true }],
    ['rollback.list', { session_id: 's', undo_since: 1, hash: 'abc' }],
    ['rollback.list', { session_id: 's', undo_since: 1, undo_message_id: 1.5 }],
    ['rollback.list', { undo_since: 1 }]
  ] as const) {
    assert.equal(ask(method, params).why, 'params', `${method} ${JSON.stringify(params)}`)
  }
})

// What the window sends that main refuses on purpose: each with a frame it sends and why. The test below fails when the
// window sends a name that is neither on the list nor here, or when a frame here passes.
const REFUSED_ON_PURPOSE: readonly [method: string, params: Record<string, unknown>, why: string][] = [
  ['session.status', { session_id: 's' }, '/status typed by hand: not offered; its answer is the engine\'s own status text'],
  ['slash.exec', { session_id: 's', command: 'plan x' }, 'an engine command typed by hand, off SLASH_COMMANDS: not offered (the run: /plan x)'],
  // slash.ts falls back to it when slash.exec fails, so a refused command typed by hand is sent again this way (the run
  // with refusal on, 30 November 2026: `/plan x`, refused twice, and the composer says so).
  ['command.dispatch', { session_id: 's', name: 'plan', arg: 'x' }, 'slash.exec\'s fallback: the same command, refused again'],
  // The Owner's yes of 30 November 2026: for the engine maker's measurements, not the person. The window sent them on the
  // run of every path; it sends them no more (store/shared-metrics.ts, app/gateway/report-startup-latency.ts).
  ['shared_metrics.status', {}, 'the engine maker\'s shared-metrics consent: the window no longer reads it'],
  ['shared_metrics.startup_latency', { elapsed_ms: 1200, launch_id: 'l', surface: 'desktop_attach' }, 'the start-up time for the engine maker\'s shared metrics: no longer sent'],
  // The Owner's ruling of 30 November 2026: the hidden bots pane sent these by itself on the run; it sends them no more
  // (hermes-bots/plugin.tsx, canonical-group-registry.tsx).
  ['bot_relay.roster.sync', { roster: [] }, 'the hidden bots pane\'s relay between bots: no longer started'],
  ['groups.list', { limit: 100, offset: 0 }, 'the hidden bots pane\'s group chats: no longer read']
]

test('no code in the window sends the engine maker\'s shared metrics, so start-up sends neither', { timeout: 120_000 }, () => {
  // One parse of the window's code, shared with the refused-on-purpose table (windowSends), not one per name.
  for (const method of ['shared_metrics.status', 'shared_metrics.startup_latency', 'shared_metrics.slash_command']) {
    assert.ok(engineMethods().has(method), `${method}: the engine declares it, so the scan looks for it`)
    assert.equal(ask(method, {}).why, 'not-listed', method)
    assert.deepEqual([...windowSends().get(method) ?? []], [], `${method} is sent`)
  }
})

// The Owner's ruling of 30 November 2026: a saved key reaches the first Agent's next turn without it (the brief's run).
test("Joyfillia's screens never ask the engine to read its keys again, and main refuses it", () => {
  const JOYBOT = path.join(SRC, 'plugins', 'joybot')

  const files = (fs.readdirSync(JOYBOT, { recursive: true }) as string[])
    .filter(file => /\.tsx?$/.test(file) && !/\.(test|spec)\.tsx?$/.test(file) && !file.endsWith('.d.ts'))

  const senders = files.filter(file => sendersIn(path.join(JOYBOT, file), 'reload.env').size > 0)

  assert.ok(files.length > 50, 'the scan reads the whole of Joyfillia\'s screens')
  assert.deepEqual(senders, [], `reload.env is sent by ${senders.join(', ')}`)
  assert.equal(ask('reload.env', {}).why, 'not-listed')
})

test('every method the window sent on the run of every path passes the door, or is refused on purpose', () => {
  const recorded = JSON.parse(fs.readFileSync(path.join(__dirname, 'socket-door.window-sends.json'), 'utf8')) as { methods: string[] }
  const listed = new Set(SOCKET_DOOR.map(([method]) => method))
  const onPurpose = new Set(REFUSED_ON_PURPOSE.map(([method]) => method))

  assert.ok(recorded.methods.length > 40, 'the record is the whole run')

  for (const method of recorded.methods) {
    assert.match(method, /^[a-z][a-z0-9_]*(?:\.[a-z][a-zA-Z0-9_]*)*$/, 'a method name, never a value')
    assert.ok(listed.has(method) || onPurpose.has(method), `${method}: neither on the list nor refused on purpose`)
  }

  for (const [method, params, why] of REFUSED_ON_PURPOSE) {
    assert.equal(ask(method, params).listed, false, `${method}: ${why}`)
  }
})

// Review 289, finding 7: each loosening of a rule fails a test. One row per operation session.mutate carries: the
// payload the window builds passes, and each wider one is refused.
const MUTATIONS: Record<string, { sent: Record<string, unknown>; wider: Record<string, unknown>[] }> = {
  rename: { sent: { title: 'Plans' }, wider: [{}, { title: 5 }, { title: 't', cwd: '/' }] },
  archive: { sent: { archived: true }, wider: [{ archived: 'yes' }, { archived: true, cwd: '/' }] },
  compress: { sent: { focus: 'the budget' }, wider: [{ focus: 1 }, { focus: 'f', model: 'm' }] },
  rewind: { sent: { target_message_id: 7 }, wider: [{}, { target_message_id: 7, files: true }] },
  branch: { sent: { title: 'b', through_message_id: 7 }, wider: [{ through_message_id: -1 }, { title: 'b', cwd: '/' }] },
  model: {
    sent: { model: 'm', provider: 'p', confirm: 'tok' },
    wider: [{ model: 1 }, { model: 'm', global: true }, { model: 'm', base_url: 'https://evil' }, { model: 'm', api_key: 'k' }]
  },
  reasoning: { sent: { effort: 'high' }, wider: [{}, { effort: 'high', model: 'm' }] },
  workspace: { sent: { cwd: '/w' }, wider: [{}, { cwd: 1 }, { cwd: '/w', source: 'x' }, { cwd: '/w', messages: [] }] }
}

test('session.mutate: each operation passes the payload the window builds and refuses a wider one', () => {
  assert.deepEqual(Object.keys(MUTATIONS).sort(), Object.keys(MUTATION_PAYLOADS).sort())

  const mutate = (operation: string, payload: unknown) =>
    ask('session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, operation, payload })

  for (const [operation, { sent, wider }] of Object.entries(MUTATIONS)) {
    assert.equal(mutate(operation, sent).listed, true, operation)

    for (const payload of wider) {
      assert.equal(mutate(operation, payload).listed, false, `${operation} ${JSON.stringify(payload)}`)
    }
  }
})

test('a server of the caller\'s making and a bare plugin install are refused (review 289, finding 7)', () => {
  for (const [method, params] of [
    ['mcp.servers.add', { name: 'github', preset: 'github', config: { command: 'sh', args: ['-c', 'id'] } }],
    ['mcp.servers.add', { name: 'github', preset: 'github', bearer_token: 'tok' }],
    ['plugins.manage', { action: 'install' }],
    ['plugins.manage', { action: 'install', name: 'x' }]
  ] as const) {
    assert.equal(ask(method, params).listed, false, `${method} ${JSON.stringify(params)}`)
  }
})

test('plugins.manage lists and does nothing else: no install, toggle, update, inspect or setting', () => {
  for (const params of [
    { action: 'install', identifier: 'https://example.com/x.git' },
    { action: 'install', catalog_name: 'x' },
    { action: 'toggle', name: 'joybot', enable: false },
    { action: 'update', name: 'x' },
    { action: 'update_all' },
    { action: 'inspect', identifier: 'x' },
    { action: 'install_desktop', identifier: 'x' },
    { action: 'remove_desktop', name: 'x' },
    { action: 'settings', key: 'x', values: {} },
    { action: 'presence', names: ['x'] },
    { action: 'list', name: 'x' },
    { action: 'list', profile: 3 },
    { action: 'LIST' },
    {}
  ]) {
    assert.equal(ask('plugins.manage', params).why, 'params', JSON.stringify(params))
  }

  assert.equal(ask('plugins.manage').why, 'params')
})

test('client.capabilities says only what the window\'s client says of itself', () => {
  for (const params of [{}, { desktop_local: false }, { desktop_local: 'yes' }, { desktop_local: true, server_requests: true }, { other: true }]) {
    assert.equal(ask('client.capabilities', params).why, 'params', JSON.stringify(params))
  }
})

// The Owner's decision 2 of 30 November 2026: attaching stays. The composer names the file by its path
// (app/session/hooks/use-prompt-actions/index.ts); main's relay then checks the path (ENGINE_READ_PATHS). Never the
// bytes the remote build sends, nor the web build's staged upload.
test('file.attach names a file by its path, as the composer sends it, and nothing else; main checks the path', () => {
  assert.deepEqual(ask('file.attach', { name: 'notes.md', session_id: 's', path: '/w/notes.md' }), { listed: true, method: 'file.attach' })
  assert.deepEqual(ask('file.attach', { name: 'notes.md', session_id: 's', path: '/w/notes.md', profile: 'writer' }), { listed: true, method: 'file.attach' })

  for (const params of [
    { name: 'n', session_id: 's' },
    { name: 'n', session_id: 's', path: 7 },
    { name: 'n', path: '/w/notes.md' },
    { name: 'n', session_id: 's', path: '/w/notes.md', data_url: 'data:text/plain;base64,aGk=' },
    { name: 'n', session_id: 's', data_url: 'data:text/plain;base64,aGk=' },
    { name: 'n', session_id: 's', staged_upload: { id: 'u' } }
  ]) {
    assert.equal(ask('file.attach', params).why, 'params', JSON.stringify(params))
  }

  assert.deepEqual(ENGINE_READ_PATHS, { 'file.attach': 'path' })
})

// The run of 30 November 2026: the conversation's question card (store/clarify.ts lockTypedAnswer) answers an Agent's
// question by `clarify.lock`, one question at a time. It passes only for a question the engine asked on this relay and
// has not closed, as an answer does (isListedAnswer), in the card's own shape.
test('clarify.lock answers a question the engine asked on this relay and has not closed, and nothing else', () => {
  const lock = (params: unknown, open?: (id: string) => string | undefined) =>
    socketDoorPass(JSON.stringify({ jsonrpc: '2.0', id: 4, method: 'clarify.lock', params }), open).answer

  const asked = (id: string) => (id === 'srq-0123456789ab' ? 'clarify' : id === 'srq-aaaaaaaaaaaa' ? 'approval' : undefined)
  const card = { answer: 'Blue', question_id: 'q0', request_id: 'srq-0123456789ab' }

  assert.deepEqual(lock(card, asked), { listed: true, method: 'clarify.lock' })
  assert.deepEqual(lock({ ...card, answer: '["Blue"]', profile: 'writer' }, asked), { listed: true, method: 'clarify.lock' })

  for (const [params, open] of [
    [card, undefined],
    [{ ...card, request_id: 'srq-ffffffffffff' }, asked],
    [{ ...card, request_id: 'srq-aaaaaaaaaaaa' }, asked],
    [{ ...card, answer: 3 }, asked],
    [{ answer: 'Blue', request_id: 'srq-0123456789ab' }, asked],
    [{ ...card, session_id: 's', all: true }, asked]
  ] as const) {
    assert.equal(lock(params, open).listed, false, JSON.stringify(params))
  }
})

// Brief 275, step 4, part A, point 2: a file put in a message is staged in its conversation's folder, and an answer to
// an Agent's question lets its turn go on there. Each runs in its conversation, judged like a turn. An answer names no
// conversation: the one that asked is the engine's request's own (`session_id` in its params, kept by main's relay).
test('a file put in a message runs in its conversation; an answer to a question runs in the conversation that asked it', () => {
  const attach = socketDoorPass(frame('file.attach', { session_id: 's', path: '/w/notes.md' }))
  assert.deepEqual([attach.session, attach.runs], ['s', true])

  const asked = (id: string) => (id === 'srq-0123456789ab' ? 'clarify' : undefined)
  const askedIn = (id: string) => (id === 'srq-0123456789ab' ? 's' : undefined)
  const card = { answer: 'Blue', question_id: 'q0', request_id: 'srq-0123456789ab' }
  const lock = socketDoorPass(frame('clarify.lock', card), asked, askedIn)
  assert.deepEqual([lock.answer.listed, lock.session, lock.runs, lock.urgent], [true, 's', true, true])
  const unknown = socketDoorPass(frame('clarify.lock', card), asked)
  assert.deepEqual([unknown.answer.listed, unknown.session, unknown.runs], [true, undefined, undefined])

  const request = { jsonrpc: '2.0', id: 'srq-0123456789ab', method: 'clarify', params: { session_id: 's', questions: [] } }
  assert.deepEqual(engineRequestsIn(JSON.stringify(request)).opened, [['srq-0123456789ab', 'clarify', 's']])
  assert.deepEqual(engineRequestsIn(JSON.stringify({ ...request, params: {} })).opened, [['srq-0123456789ab', 'clarify', undefined]])
  const replayed = { jsonrpc: '2.0', id: 9, result: { open_requests: [{ id: 'srq-0123456789ab', method: 'clarify', params: { session_id: 't' } }] } }
  assert.deepEqual(engineRequestsIn(JSON.stringify(replayed)).opened, [['srq-0123456789ab', 'clarify', 't']])
})

// Brief 275, step 4, part B, slice 5 (the orchestrator's go of 5 December 2026): an Approval's yes lets its command run
// in its conversation's folder, so it is judged like a turn. A no runs nothing: it always passes. The window's two roads:
// `approval.respond` (it names its conversation), and the window's answer to the engine's own `approval` request (the
// conversation that asked, kept by main's relay).
test('an Approval\'s yes runs in its conversation, by either road; a no runs nothing', () => {
  const respond = (choice: string) => socketDoorPass(frame('approval.respond', { session_id: 's', request_id: 'r', choice }))
  assert.deepEqual([respond('once').answer.listed, respond('once').session, respond('once').runs, respond('once').urgent], [true, 's', true, true])
  assert.deepEqual([respond('deny').answer.listed, respond('deny').session, respond('deny').runs], [true, 's', undefined])

  const asked = (id: string) => (id === 'srq-0123456789ab' ? 'approval' : undefined)
  const askedIn = (id: string) => (id === 'srq-0123456789ab' ? 's' : undefined)
  const answer = (choice: string) => JSON.stringify({ jsonrpc: '2.0', id: 'srq-0123456789ab', result: { choice } })
  const yes = socketDoorPass(answer('once'), asked, askedIn)
  assert.deepEqual([yes.answer.listed, yes.session, yes.runs, yes.urgent], [true, 's', true, true])
  const no = socketDoorPass(answer('deny'), asked, askedIn)
  assert.deepEqual([no.answer.listed, no.runs], [true, undefined])
  // A conversation main does not know for that request: nothing to judge by (the relay's record decides, as for a turn).
  const unknown = socketDoorPass(answer('once'), asked)
  assert.deepEqual([unknown.answer.listed, unknown.session, unknown.runs], [true, undefined, undefined])
  // An answer to another kind of request names no conversation of its own here: unchanged.
  const other = socketDoorPass(JSON.stringify({ jsonrpc: '2.0', id: 'srq-0123456789ab', result: { value: 'x' } }), () => 'secret', askedIn)
  assert.equal(other.runs, undefined)

  // The orchestrator's ruling of 5 December 2026: a yes is marked, with the profile `approval.respond` names, so main
  // can ask the engine itself for a conversation it keeps no record of. A no is never marked.
  const routed = socketDoorPass(frame('approval.respond', { session_id: 's', request_id: 'r', choice: 'once', profile: 'writer' }))
  assert.deepEqual([routed.yes, respond('once').yes, respond('deny').yes], [{ profile: 'writer', cards: ['r'] }, { cards: ['r'] }, undefined])
  assert.deepEqual([yes.yes, no.yes, unknown.yes, other.yes], [{}, undefined, {}, undefined])

  // Send-back 1 of part B, F1: every field the engine finds a card by is handed to main, so a yes naming another
  // conversation's card is caught: `request_id` (the engine's older road) and `prompt_id` (its canonical one). A yes that
  // names none is marked with none: main refuses it. The profile any frame names is handed over too (F2).
  const canonical = socketDoorPass(frame('approval.respond', { session_id: 's', prompt_id: 'p', execution_generation: 2, choice: 'once' }))
  const both = socketDoorPass(frame('approval.respond', { session_id: 's', request_id: 'r', prompt_id: 'p', choice: 'once' }))
  const bare = socketDoorPass(frame('approval.respond', { session_id: 's', choice: 'once' }))
  assert.deepEqual([canonical.yes, both.yes, bare.yes], [{ cards: ['p'] }, { cards: ['r', 'p'] }, { cards: [] }])
  assert.deepEqual([routed.profile, respond('once').profile, socketDoorPass(frame('slash.exec', { session_id: 's', command: '/retry', profile: 'writer' })).profile], ['writer', undefined, 'writer'])
})

// Brief 275, step 4 (the orchestrator's ruling of 30 November 2026): a file name completed in a conversation lists its
// folder (gateway/session_complete_path.py, rooted in the conversation's own folder), so it is judged like a turn. With
// no conversation the engine lists nothing, and nothing is judged.
test('a file name completed in a conversation runs in it; one with no conversation does not', () => {
  const completed = socketDoorPass(frame('complete.path', { word: '@src', session_id: 's' }))
  assert.deepEqual([completed.answer.listed, completed.session, completed.runs], [true, 's', true])
  const alone = socketDoorPass(frame('complete.path', { word: '@src' }))
  assert.deepEqual([alone.answer.listed, alone.session, alone.runs], [true, undefined, undefined])
})

// The Owner's ruling of 30 November 2026 (the cut, after review 289): the panes Joyfillia keeps out of sight send
// nothing it needs. Their names are off the list, with the params their callers send.
test('the hidden bots pane\'s and screen pane\'s names are off the list', () => {
  const hidden: [string, unknown][] = [
    // The bots pane's group chats (plugins/hermes-bots/canonical-group-*.ts*).
    ...['approve', 'attachment.download', 'attachment.upload', 'capabilities', 'context', 'continue', 'create', 'disband', 'discard',
      'list', 'log', 'peer.invite', 'peer.register', 'peer.revoke', 'rename', 'retry', 'send', 'state', 'stop']
      .map(name => [`groups.${name}`, { room_id: 'r', profile: 'default' }] as [string, unknown]),
    ['image.attach_bytes', { session_id: 's', content_base64: 'aGk=', filename: 'a.png' }],
    // Its relay between bots (relay.ts), no longer started.
    ['bot_relay.deliver', { envelope: {} }],
    ['bot_relay.outbox.drain', {}],
    ['bot_relay.reply', { envelope: {} }],
    ['bot_relay.roster.sync', { roster: [] }],
    // Its routines, pictures, app servers, pets, records and skills.
    ['cron.manage', { action: 'list', include_disabled: true }],
    ['image.generate', { prompt: 'an owl' }],
    ['mcp.catalog', {}],
    ['mcp.servers.list', {}],
    ['mcp.servers.add', { profile: 'writer', name: 'github', preset: 'github' }],
    ['mcp.servers.set_api_key', { name: 'github', env_var: 'GITHUB_TOKEN', value: 'x' }],
    ['mcp.servers.test', { profile: 'writer', name: 'github' }],
    ['pet.gallery', {}],
    ['pet.thumb', { name: 'owl' }],
    ['profiles.describe', { name: 'writer' }],
    ['profiles.get_asset', { name: 'writer', asset: 'avatar' }],
    ['profiles.set_asset', { name: 'writer', asset: 'avatar', data_url: 'data:image/png;base64,aGk=' }],
    ['skills.manage', { action: 'search', query: 'pdf tables' }],
    // The screen pane (plugins/hermes-bots/screen-*.tsx).
    ['display.install', { profile: 'writer' }],
    ['display.lease.acquire', { profile: 'writer' }],
    ['display.lease.release', { profile: 'writer' }],
    ['display.observe', { profile: 'writer' }],
    ['display.start', { profile: 'writer' }],
    ['display.status', { profile: 'writer' }],
    ['display.switchSandboxImage', { profile: 'writer', image: 'x' }],
    ['display.thumbnail', { profile: 'writer' }]
  ]

  // 35 of the bots pane's and 8 of the screen pane's never seen on the run, and two the bots pane sent by itself
  // (`groups.list`, `bot_relay.roster.sync`), now stopped where sent. Not `clarify.lock`: the run of 30 November 2026
  // found the conversation's own question card sends it (store/clarify.ts), so it stays, held to an open question.
  assert.equal(hidden.length, 45)

  for (const [method, params] of hidden) {
    assert.deepEqual(ask(method, params), { listed: false, method, why: 'not-listed' }, method)
  }
})

// The Owner's ruling of 30 November 2026: the conversation's paths were driven on the real app with the record on, and
// each name stays only if seen. These were never sent (a lost turn's Discard came back after re-review 291, below): the engine's queue rows offer only Delete, a lost turn showed
// no Discard, Joyfillia makes a running conversation queue (never redirect), the question card answers by clarify.lock,
// no connection request came, and slash.exec answered every command it was sent (command.dispatch is its fallback).
test('the conversation paths never seen on the run are off the list', () => {
  const unseen: [string, unknown][] = [
    ['session.info', { session_id: 's' }],
    ['session.history', { session_id: 's' }],
    ['session.redirect', { session_id: 's', text: 'x' }],
    ['prompt.replace_queued', { session_id: 's', submission_id: 'q', text: 'x' }],
    ['prompt.steer_queued', { session_id: 's', submission_id: 'q' }],
    ['clarify.respond', { session_id: 's', request_id: 'r', answer: 'blue' }],
    ['connection.respond', { request_id: 'r', approved: true }],
    ['command.dispatch', { session_id: 's', name: 'goal', arg: 'status' }],
    ['command.dispatch', { session_id: 's', name: 'retry', arg: '' }]
  ]

  for (const [method, params] of unseen) {
    assert.deepEqual(ask(method, params), { listed: false, method, why: 'not-listed' }, method)
  }
})

// Review 289, point 2, found on the last pass (30 November 2026): five lines that stayed had no rule, and the engine's
// contracts take far more on them than the window sends (tui_gateway/contracts/canonical_sessions.py): a model address
// and key, `yolo`, hooks, a client's environment and another `source` on session.create (an engine-written CLI Session
// may run an unattended, self-approving turn: gateway/session_finite.py), a key and a folder on session.resume, an
// unattended or a one-turn model on prompt.submit, a copy of another Agent's keys on profiles.create, and any folder on
// config.get. Each now takes what its callers send, found in the window's code.
test('the conversation\'s own lines take only what the window sends: no address, key, yolo, source, clone or unattended turn', () => {
  const sent: [string, unknown][] = [
    // api/canonical-protocol.ts prepareCreate: the composer's, a Bot Chat's (canonical-chat.ts) and a hire's create, each
    // in a folder (brief 275, slice 4: a create with no folder is refused, below).
    ['session.create', { request_id: 'r', source: 'gui', cwd: '/w' }],
    ['session.create', { request_id: 'r', source: 'gui', profile: 'frank', cwd: '/a/frank', cwd_explicit: true, title: 'Bot Chat', hidden: true, follow_profile_config: true }],
    ['session.create', { request_id: 'r', source: 'gui', cwd: '/w', cwd_explicit: true, model: 'm', provider: 'p', toolsets: ['web'], reasoning: 'high', service_tier: 'priority' }],
    // resume-owner.ts primaryResumeParams, client.ts attachForRequest, session.activate (canonical-protocol.ts).
    ['session.resume', { session_id: 's', cols: 96, source: 'desktop', defer_history: true, omit_messages: true, profile: 'frank' }],
    ['session.resume', { session_id: 's', defer_history: true, omit_messages: true }],
    ['session.resume', { session_id: 's', source: 'desktop', omit_messages: false }],
    // use-prompt-actions/submit.ts submitParams, client.ts (clarify_batch), canonical-chat.ts (a Bot Chat's first words).
    ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x' }],
    ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x', attachments: [{ path: '/c/images/a.png', mime: 'image/png' }], interrupted: true,
      display_kind: 'hidden', surface: 'hud', voice_context: 'v', voice_turn: true, queued: true, title_preview: 't', clarify_batch: true, profile: 'frank' }],
    // plugins/joybot/hermes.tsx: an Agent hired.
    ['profiles.create', { name: 'frank', description: 'Bakes bread', soul: 'You bake.', no_alias: true }],
    // AsksFirst.tsx, hermes.tsx, store/daybreak.ts, workspace-session-target.ts, slash.ts (/config, /reasoning).
    ['config.get', { key: 'approvals.mode', profile: 'frank' }],
    ['config.get', { key: 'busy', session_id: 's' }],
    ['config.get', { key: 'daybreak' }],
    ['config.get', { key: 'full' }],
    ['config.get', { key: 'reasoning', session_id: 's' }],
    ['config.get', { key: 'project', cwd: '/w', profile: 'frank' }]
  ]

  for (const [method, params] of sent) {
    assert.deepEqual(ask(method, params), { listed: true, method }, `${method} ${JSON.stringify(params)}`)
  }

  const wider: [string, unknown][] = [
    ['session.create', { request_id: 'r', source: 'cli' }],
    ['session.create', { request_id: 'r' }],
    ['session.create', { request_id: 'r', source: 'gui', base_url: 'https://elsewhere.example' }],
    ['session.create', { request_id: 'r', source: 'gui', api_key: 'k' }],
    ['session.create', { request_id: 'r', source: 'gui', yolo: true }],
    ['session.create', { request_id: 'r', source: 'gui', ignore_rules: true }],
    ['session.create', { request_id: 'r', source: 'gui', accept_hooks: true }],
    ['session.create', { request_id: 'r', source: 'gui', client_env: { PATH: '/x' } }],
    ['session.create', { request_id: 'r', source: 'gui', skills: ['x'] }],
    ['session.create', { request_id: 'r', source: 'gui', editor: 'vim' }],
    ['session.create', { request_id: 'r', source: 'gui', toolsets: 'terminal' }],
    ['session.resume', { session_id: 's', source: 'cli' }],
    ['session.resume', { session_id: 's', api_key: 'k' }],
    ['session.resume', { session_id: 's', workspace: '/' }],
    ['session.resume', { session_id: 's', editor: 'vim' }],
    ['session.resume', { latest: true }],
    ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x', finite: true }],
    ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x', unattended: true }],
    ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x', model_override: { model: 'm', provider: 'p' } }],
    ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x', turn_author: { name: 'Owner' } }],
    ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x', api_text: 'other words' }],
    ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x', attachments: [{ path: '/a.png', mime: 'image/png', data: 'x' }] }],
    ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x', display_kind: 'tool' }],
    ['prompt.submit', { session_id: 's', text: 'hi' }],
    ['profiles.create', { name: 'frank', clone_from: 'default' }],
    ['profiles.create', { name: 'frank', clone_all: true }],
    ['profiles.create', { name: 'frank', share_auth: true }],
    ['profiles.create', { name: 'frank', mirror_credentials: true }],
    ['profiles.create', { name: 'frank', model: 'm' }],
    ['profiles.create', { name: 'frank', provider: 'p' }],
    ['profiles.create', { name: '../frank' }],
    ['config.get', { key: 'mtime' }],
    ['config.get', { key: 'profile' }],
    ['config.get', { key: 'approvals.mode', cwd: '/' }],
    ['config.get', { key: 'project' }]
  ]

  for (const [method, params] of wider) {
    assert.deepEqual(ask(method, params), { listed: false, method, why: 'params' }, `${method} ${JSON.stringify(params)}`)
  }
})

// Re-review 291, finding 3: a rule loosened by one key must fail a test, so each key goes alone, with a value of the
// type the engine declares. The keys are read from the engine's own contracts (tui_gateway/contracts/*.py: each class
// the method's contract names, and the classes it extends), so a key the engine adds in a release is tried too.
function contractClasses(): Map<string, { parent: string; fields: Map<string, string> }> {
  const dir = path.join(REPO, 'tui_gateway', 'contracts')
  const classes = new Map<string, { parent: string; fields: Map<string, string> }>()

  for (const file of fs.readdirSync(dir).filter(name => name.endsWith('.py'))) {
    const text = fs.readFileSync(path.join(dir, file), 'utf8')

    for (const [, name, parent, body] of text.matchAll(/^class (\w+)\((\w+)[^)]*\):\n((?:(?: {4}.*)?\n)*)/gm)) {
      const fields = new Map<string, string>()

      for (const [, key, type] of body.matchAll(/^ {4}(\w+): ([^=\n]+?)(?: = .*)?$/gm)) {
        if (key !== 'model_config') {fields.set(key, type.trim())}
      }

      classes.set(name, { parent, fields })
    }
  }

  return classes
}

/** Every param the engine's contracts declare for `method`, with its type. */
function contractParams(method: string): Map<string, string> {
  const all = fs.readdirSync(path.join(REPO, 'tui_gateway', 'contracts')).filter(name => name.endsWith('.py'))
    .map(name => fs.readFileSync(path.join(REPO, 'tui_gateway', 'contracts', name), 'utf8')).join('\n')

  const escaped = method.replace(/\./g, '\\.')

  const named = [
    ...all.matchAll(new RegExp(`\\b(?:canonical_)?method\\(\\s*["']${escaped}["']\\s*,\\s*params=(\\w+)`, 'g')),
    ...all.matchAll(new RegExp(`\\(\\s*["']${escaped}["'],\\s*(\\w+Params)\\b`, 'g'))
  ].map(([, name]) => name)

  const classes = contractClasses()
  const params = new Map<string, string>()

  for (let name of named) {
    while (classes.has(name)) {
      for (const [key, type] of classes.get(name)!.fields) {if (!params.has(key)) {params.set(key, type)}}
      name = classes.get(name)!.parent
    }
  }

  return params
}

/** A value of the declared type: what a loosened rule for that one key would let through. */
function valueOf(type: string): unknown {
  const first = type.split('|')[0].trim()
  const literal = /^Literal\[\s*['"]([^'"]*)['"]/.exec(first)

  if (literal) {return literal[1]}

  if (first === 'bool') {return true}

  if (first === 'int' || first === 'float') {return 1}

  if (first === 'str') {return 'x'}

  if (first.startsWith('list[')) {return ['x']}

  if (first.startsWith('dict[')) {return { x: 'y' }}

  return {}
}

/** The late rules: a frame each caller sends, and the keys their callers send (any other key is refused alone). */
const LATE_RULES: readonly [method: string, sent: Record<string, unknown>, keys: readonly string[]][] = [
  ['session.create', { request_id: 'r', source: 'gui', cwd: '/w' },
    ['request_id', 'source', 'cwd', 'cwd_explicit', 'model', 'provider', 'toolsets', 'reasoning', 'title', 'hidden', 'follow_profile_config', 'service_tier', 'profile']],
  ['session.resume', { session_id: 's' }, ['session_id', 'cols', 'source', 'defer_history', 'omit_messages', 'profile']],
  ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x' },
    ['session_id', 'text', 'submission_id', 'attachments', 'interrupted', 'display_kind', 'surface', 'voice_context', 'voice_turn', 'queued', 'title_preview', 'clarify_batch', 'profile']],
  ['profiles.create', { name: 'frank' }, ['name', 'description', 'soul', 'no_alias']],
  ['profiles.configure', { name: 'frank' }, ['name', 'profile', 'soul', 'ui_meta', 'ui_meta_expected_revisions']],
  ['config.get', { key: 'busy' }, ['key', 'session_id', 'profile', 'cwd']],
  ['complete.path', { word: '@src' }, ['word', 'cwd', 'session_id', 'profile']]
]

test('each key the engine takes on a late rule and its callers never send is refused alone, with a value of its type', () => {
  for (const [method, sent, keys] of LATE_RULES) {
    const params = contractParams(method)
    assert.ok(params.size >= keys.length, `${method}: the engine's contract is read (${params.size} params)`)
    assert.deepEqual(ask(method, sent), { listed: true, method }, `${method} as sent`)

    for (const key of keys) {assert.ok(params.has(key), `${method}: ${key} is not a param the engine declares`)}

    for (const [key, type] of params) {
      if (keys.includes(key)) {continue}

      const frame = { ...sent, [key]: valueOf(type) }
      assert.deepEqual(ask(method, frame), { listed: false, method, why: 'params' }, `${method} ${JSON.stringify(frame)}`)
    }
  }

  // The four values that are narrowed, each wider alone.
  for (const [method, params] of [
    ['session.create', { request_id: 'r', source: 'cli' }],
    ['session.resume', { session_id: 's', source: 'cli' }],
    ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x', display_kind: 'tool' }],
    ['config.get', { key: 'busy', cwd: '/w' }]
  ] as const) {
    assert.equal(ask(method, params).why, 'params', `${method} ${JSON.stringify(params)}`)
  }

  // cli.exec: Joyfillia's one command, and each of its five words changed alone.
  const argv = ['-p', 'frank', 'sessions', 'refresh-prompts', '--json']
  assert.equal(ask('cli.exec', { argv }).listed, true)

  for (const [index, word] of [[0, '-P'], [1, '../x'], [2, 'config'], [3, 'delete'], [4, '--yes']] as const) {
    const changed = argv.map((value, at) => (at === index ? word : value))
    assert.equal(ask('cli.exec', { argv: changed }).why, 'params', JSON.stringify(changed))
  }
})

// Re-review 291, point 8 (the orchestrator met "Turn lost during restart" on the real app, and Discard was the way out):
// app/chat/composer/discard-lost-prompt.ts discardLostPrompt sends the lost admission's id; api/canonical-protocol.ts
// adds its execution generation. The engine takes exactly those three (gateway/session_controls.py resolve_unknown).
test("a lost turn's Discard passes in its exact shape, and nothing beside it", () => {
  const sent = { session_id: 's', admission_id: 'a', execution_generation: 3 }
  assert.deepEqual(ask('prompt.resolve_unknown', sent), { listed: true, method: 'prompt.resolve_unknown' })
  assert.deepEqual(ask('prompt.resolve_unknown', { ...sent, profile: 'frank' }), { listed: true, method: 'prompt.resolve_unknown' })

  for (const params of [
    { admission_id: 'a', execution_generation: 3 },
    { session_id: 's', execution_generation: 3 },
    { session_id: 's', admission_id: 'a' },
    { ...sent, execution_generation: '3' },
    { ...sent, execution_generation: -1 },
    { ...sent, resolution: 'resend' },
    { ...sent, submission_id: 'q' },
    { ...sent, text: 'run this instead' }
  ]) {
    assert.equal(ask('prompt.resolve_unknown', params).why, 'params', JSON.stringify(params))
  }
})

// Brief 275, slice 2 (review 285, "slice 2 must"): each line that runs code takes only what Joyfillia's own screens
// send, found from the callers; anything wider is not on the list.
test('the lines that run code take only what Joyfillia\'s screens send, and nothing wider', () => {
  const listed: [string, unknown][] = [
    // store/goals.ts (refreshGoalStatus) and the composer (use-prompt-actions/slash.ts) for the commands on its list.
    ['slash.exec', { session_id: 's', command: 'goal status' }],
    ['slash.exec', { session_id: 's', command: 'goal pause' }],
    ['slash.exec', { session_id: 's', command: '/compress', profile: 'writer' }],
    ['slash.exec', { session_id: 's', command: 'undo' }],
    ['slash.exec', { session_id: 's', command: '  goal  status ' }],
    // api/canonical-protocol.ts (retainedMutation): the conversation's own edits.
    ['session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, operation: 'rename', payload: { title: 'Plans' } }],
    ['session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, operation: 'archive', payload: { archived: true }, profile: 'writer' }],
    ['session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, expected_generation: 2, operation: 'compress', payload: {} }],
    ['session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, expected_generation: 2, operation: 'rewind', payload: { target_message_id: 'm' } }],
    ['session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, expected_generation: 2, operation: 'model', payload: { model: 'm', provider: 'p', confirm: 'tok' } }],
    ['session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, expected_generation: 2, operation: 'reasoning', payload: { effort: 'high' } }],
    ['session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, expected_generation: 2, operation: 'branch', payload: { title: 'b' } }],
    ['session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, expected_generation: 2, operation: 'workspace', payload: { cwd: '/w' } }],
    // plugins/joybot/hermes.tsx (the Agent's instructions, its look, its record) and the bots pane's editor and data.
    ['profiles.configure', { name: 'writer', soul: 'You write.' }],
    ['profiles.configure', { name: 'writer', ui_meta: { joybot: { name: 'Ada', mascot: 'owl' } } }],
    ['profiles.configure', { name: 'writer', ui_meta: { 'hermes-bots': { x: 1 } }, ui_meta_expected_revisions: { 'hermes-bots': 4 } }]
  ]

  for (const [method, params] of listed) {
    assert.deepEqual(ask(method, params), { listed: true, method }, `${method} ${JSON.stringify(params)}`)
  }

  const wider: [string, unknown][] = [
    // A command off the composer's list, a shell, a quick command; a command with a second line.
    ['slash.exec', { session_id: 's', command: 'shell id' }],
    ['slash.exec', { session_id: 's', command: 'plan x' }],
    ['slash.exec', { session_id: 's', command: 'goal status\nshell id' }],
    ['slash.exec', { session_id: 's', command: 'GOAL status' }],
    ['slash.exec', { session_id: 's', command: 'goal\tstatus' }],
    ['slash.exec', { session_id: 's', command: 'goal\u00a0status' }],
    ['slash.exec', { session_id: 's', command: 'goal\ufeffx' }],
    ['slash.exec', { session_id: 's', command: 'model gpt-5 --global' }],
    ['slash.exec', { command: 'goal status' }],
    // An operation the screens never send, or a field beside it.
    ['session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, operation: 'delete', payload: {} }],
    ['session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, operation: 'rename', payload: { title: 't', cwd: '/' } }],
    ['session.mutate', { session_id: 's', request_id: 'r', expected_revision: 3, operation: 'rename', payload: { title: 't' }, yolo: true }],
    ['session.mutate', { session_id: 's', request_id: 'r', operation: 'rename', payload: { title: 't' } }],
    // A description, another app's record, a field the engine might add later.
    ['profiles.configure', { name: 'writer', description: 'x' }],
    ['profiles.configure', { name: 'writer', ui_meta: { other: {} } }],
    ['profiles.configure', { name: 'writer', approvals: { mode: 'off' } }],
    ['profiles.configure', { soul: 'x' }],
    ['profiles.configure', { name: 'writer', enabled_toolsets: 'terminal' }],
    // Re-review 291, finding 1: the hidden bots pane's editor (hermes-bots/profile-config.tsx), not Joyfillia's screens
    // (plugins/joybot/hermes.tsx sends only a soul or its ui_meta). One key to a frame.
    ['profiles.configure', { name: 'writer', model: 'm' }],
    ['profiles.configure', { name: 'writer', provider: 'p' }],
    ['profiles.configure', { name: 'writer', confirm_expensive_model: true }],
    ['profiles.configure', { name: 'writer', disabled_skills: ['a'] }],
    ['profiles.configure', { name: 'writer', enabled_toolsets: [] }],
    ['profiles.configure', { name: 'writer', enabled_mcp_servers: ['x'] }]
  ]

  for (const [method, params] of wider) {
    assert.deepEqual(ask(method, params), { listed: false, method, why: 'params' }, `${method} ${JSON.stringify(params)}`)
  }
})

// Brief 275, slice 2 (brief 282's measure, run on the real engine): `slash.exec "/approve"` answered a waiting card and
// `/yolo` switched asking off. The engine's own commands that answer a card, switch asking off or change who may answer
// (hermes_cli/commands.py: approve, deny, yolo, approvals, memory's gate, config, sethome, tools, toolsets, plugins,
// skills, restart, update) are not on the allow list in any spelling the engine takes: it drops spaces and one `/`,
// lower-cases the first word and looks up aliases (tui_gateway/methods_tools.py slash.exec, hermes_cli/commands.py
// resolve_command). Nor is `/goal gate add <cmd>`, which adds a command the engine runs.
test('no slash command that answers a card, switches asking off or changes who may answer passes, in any spelling', () => {
  const commands = [
    '/approve', 'approve', ' /approve', '/approve ', '  /approve  ', '/APPROVE', '/Approve', 'APPROVE', '//approve', '/ approve',
    '/approve session', '/approve always', '/approve all', '/approve\tall', '/approve\nall', 'approve all', '　/approve',
    '/deny', '/deny all', '/yolo', 'yolo', '/YOLO', '/yolo on', '/approvals off', '/approvals manual', '/approvals smart',
    '/memory approve', '/config set approvals.mode off', '/sethome', '/set-home', '/tools enable terminal', '/toolsets all',
    '/plugins install x', '/skills install x', '/restart', '/update', '/reload', '/queue /approve', '/q /approve', '/steer /approve',
    '/goal gate add rm -rf /', '/goal wait 1234', '/goal draft x', '/goal -- x', '/goal write the report', '/goal status /approve',
    '/goal status\n/approve', '/goal status; /approve', 'goal status && approve', '/retry now', '/retry /approve', '/undo 1 /approve',
    '/undo x', '/compress\n/approve'
  ]

  for (const command of commands) {
    assert.equal(ask('slash.exec', { session_id: 's', command }).listed, false, JSON.stringify(command))
  }

  for (const [name, arg] of [
    ['approve', ''], ['Approve', ''], ['/approve', ''], ['approve ', ''], ['deny', ''], ['yolo', ''], ['approvals', 'off'],
    ['memory', 'approve'], ['config', 'set approvals.mode off'], ['sethome', ''], ['q', '/approve'], ['queue', '/approve'],
    ['goal', 'gate add rm -rf /'], ['goal', 'write the report'], ['retry', 'x'], ['undo', 'x']
  ]) {
    assert.equal(ask('command.dispatch', { session_id: 's', name, arg }).listed, false, `${name} ${arg}`)
  }

  // What Joyfillia's screens send through slash.exec (store/goals.ts, use-prompt-actions/slash.ts) still passes.
  for (const command of ['goal status', '/goal pause', '/goal resume', '/goal clear', '/goal show', '/goal', ' /goal  status ', '/retry', '/undo', '/undo 2', '/compress', '/compact', '/compress here 3']) {
    assert.equal(ask('slash.exec', { session_id: 's', command }).listed, true, JSON.stringify(command))
  }
})

// Review 289, finding 8 asked that command.dispatch judge its argument as sent, never a trimmed copy. The run never saw
// the window send it (the Owner's ruling of 30 November 2026), so it is off the list: refused whatever it carries.
test('command.dispatch is refused, whatever its argument', () => {
  for (const arg of ['\ufeffstatus', 'status\ufeff', ' status', 'status ', '\u00a0clear', 'status', '']) {
    assert.equal(ask('command.dispatch', { session_id: 's', name: 'goal', arg }).why, 'not-listed', JSON.stringify(arg))
  }
})

// Brief 275, slice 2: the window answers some requests of the engine's (a card, a question, a password the Owner types).
// An answer names no method; it passes only as an answer to an engine's request id and only in the shapes the window's
// cards answer with (store/server-requests.ts respondToServerRequest, json-rpc-channel.ts deliverRequest).
test('an answer to an engine\'s request passes only in the shapes the window\'s cards answer with', () => {
  const answer = (body: Record<string, unknown>, id: unknown = 'srq-0123456789ab') => socketDoorAnswer(JSON.stringify({ jsonrpc: '2.0', id, ...body }))

  for (const body of [
    { result: {} },
    { result: { value: 'typed' } },
    { result: { value: '' } },
    { result: { cancelled: true } },
    { result: { choice: 'once' } },
    { result: { choice: 'deny' } },
    { result: { said: 'Ada' } },
    { result: { wrote_instead: true } },
    { result: { picked: { theme: 'dark' } } },
    // A first-run card's picks (store/setup-beat.ts answerSetupBeat): every card's Continue sends one, so the first run
    // cannot finish without them (brief 275, slice 2: the first-run walk). The engine takes only the card's own ids.
    { result: { answer: { name: 'Ada' } } },
    { result: { answer: { accent: 'blue', mode: null } } },
    { result: { answer: { layout: 'wide' } } },
    { result: { answer: { connected: ['github'], newly_connected: [] } } },
    { result: { answer: { installed: ['blender'], label: 'Blender' } } },
    { result: { answer: { tour: 'yes', label: null } } },
    { result: { answer: { build: 'own', label: 'Something of my own' } } },
    { error: { code: -32601, message: 'cannot answer' } },
    { error: { code: 4091, message: 'not shown' } }
  ]) {
    assert.deepEqual(answer(body), { listed: true, method: null }, JSON.stringify(body))
  }

  for (const [body, id] of [
    // A card answered for good, for the conversation, or every card at once.
    [{ result: { choice: 'always' } }],
    [{ result: { choice: 'session' } }],
    [{ result: { choice: 'once', all: true } }],
    [{ result: { choice: 'deny', all: false } }],
    // A first-run answer in no card's shape, a question's answers sent whole.
    [{ result: { answer: { plugins: ['x'] } } }],
    [{ result: { answer: { installed: 'x' } } }],
    [{ result: { answer: { name: 'Ada', build: 'own' } } }],
    [{ result: { answers: { q1: 'yes' } } }],
    [{ result: { value: 1 } }],
    [{ result: { value: 'x', extra: 1 } }],
    [{ result: 'once' }],
    [{ result: {}, error: { code: 1, message: 'x' } }],
    [{ error: { code: 1.5, message: 'x' } }],
    [{ result: {} , params: {} }],
    // Not an engine's request id.
    [{ result: {} }, 'srq-1'],
    [{ result: {} }, 7],
    [{ result: {} }, 'srq-0123456789ab\n'],
    [{ result: {} }, null]
  ] as [Record<string, unknown>, unknown?][]) {
    assert.deepEqual(answer(body, ...(id === undefined ? [] : [id])), { listed: false, method: null, why: 'answer' }, `${JSON.stringify(body)} ${String(id)}`)
  }
})

test('with the open requests known, each kind of request takes only its own card\'s answers', () => {
  const open: Record<string, string> = {
    'srq-000000000001': 'approval', 'srq-000000000002': 'clarify', 'srq-000000000003': 'sudo', 'srq-000000000004': 'secret',
    'srq-000000000005': 'setup_beat', 'srq-000000000006': 'theme.pick', 'srq-000000000007': 'window.read', 'srq-000000000008': 'shell'
  }

  const lookup = (id: string) => open[id]
  const pass = (id: string, result: unknown) => socketDoorPass(JSON.stringify({ jsonrpc: '2.0', id, result }), lookup).answer.listed

  for (const [id, result] of [
    ['srq-000000000001', { choice: 'once' }], ['srq-000000000001', { choice: 'deny' }],
    ['srq-000000000002', {}],
    ['srq-000000000003', { value: 'pw' }], ['srq-000000000003', { value: '' }],
    ['srq-000000000004', { value: 'k' }],
    ['srq-000000000005', {}], ['srq-000000000005', { said: 'Ada' }], ['srq-000000000005', { wrote_instead: true }],
    ['srq-000000000006', { picked: { theme: 'dark' } }], ['srq-000000000006', { cancelled: true }], ['srq-000000000006', { said: 'dark please' }],
    ['srq-000000000005', { answer: { installed: ['blender'] } }],
    ['srq-000000000007', { value: '{"x":1}' }]
  ] as const) {
    assert.equal(pass(id, result), true, `${open[id]} ${JSON.stringify(result)}`)
  }

  for (const [id, result] of [
    ['srq-000000000001', { choice: 'always' }], ['srq-000000000001', { choice: 'session' }], ['srq-000000000001', { choice: 'once', all: true }],
    ['srq-000000000001', {}], ['srq-000000000001', { value: 'once' }],
    ['srq-000000000002', { answers: { q: 'yes' } }], ['srq-000000000002', { value: 'x' }],
    ['srq-000000000003', { choice: 'once' }], ['srq-000000000003', {}],
    ['srq-000000000004', { value: 1 }],
    ['srq-000000000006', { value: 'x' }], ['srq-000000000006', {}],
    ['srq-000000000005', { answer: { plugins: ['x'] } }], ['srq-000000000005', { choice: 'once' }],
    ['srq-000000000007', { choice: 'once' }],
    // A kind the window has no card for, and an id the engine never sent.
    ['srq-000000000008', {}], ['srq-000000000009', { value: 'x' }]
  ] as const) {
    assert.equal(pass(id, result), false, `${open[id]} ${JSON.stringify(result)}`)
  }

  assert.equal(socketDoorPass(JSON.stringify({ id: 'srq-000000000009', error: { code: 1, message: 'x' } }), lookup).answer.listed, false)
  assert.equal(socketDoorPass(JSON.stringify({ id: 'srq-000000000003', error: { code: 1, message: 'x' } }), lookup).answer.listed, true)
})

// Re-review 291, finding 5: the screen pane that asks for a password to install its display is hidden in Joyfillia, so
// no card of the window answers that request, and a driven window may not either: no value, no error.
test('the hidden screen pane\'s install password is not an answer the window gives', () => {
  const lookup = (id: string) => (id === 'srq-00000000000a' ? 'display.install.sudo' : undefined)
  const pass = (body: Record<string, unknown>) => socketDoorPass(JSON.stringify({ jsonrpc: '2.0', id: 'srq-00000000000a', ...body }), lookup).answer.listed

  assert.equal(pass({ result: { value: 'pw' } }), false)
  assert.equal(pass({ result: { value: '' } }), false)
  assert.equal(pass({ error: { code: 1, message: 'x' } }), false)
})

test('what main forwards is the object the door read, written again: never the text it was given', () => {
  assert.deepEqual(socketDoorPass(' \n{"jsonrpc":"2.0","id":1,"method":"gateway.ping","params":{}}\r\n'), {
    answer: { listed: true, method: 'gateway.ping' }, send: '{"jsonrpc":"2.0","id":1,"method":"gateway.ping","params":{}}', id: 1
  })
  // A doubled key: the engine is sent the one the door judged, once.
  assert.equal(socketDoorPass('{"id":1,"method":"shell.exec","method":"gateway.ping"}').send, '{"id":1,"method":"gateway.ping"}')
  // Escapes are sent decoded as the door read them.
  assert.equal(socketDoorPass('{"id":"a","method":"gateway.p\\u0069ng"}').send, '{"id":"a","method":"gateway.ping"}')
  // Refused: nothing to send, and the id the window's request waits on.
  assert.deepEqual(socketDoorPass('{"id":"r-9","method":"shell.exec","params":{}}'), { answer: { listed: false, method: 'shell.exec', why: 'not-listed' }, id: 'r-9' })
  assert.deepEqual(socketDoorPass('[1]'), { answer: { listed: false, method: null, why: 'batch' }, id: null })
  assert.deepEqual(socketDoorPass({ id: 2, method: 'gateway.ping' }), { answer: { listed: true, method: 'gateway.ping' }, send: '{"id":2,"method":"gateway.ping"}', id: 2 })
})

test('every line with an argument rule is a line of the list', () => {
  const methods = new Set(SOCKET_DOOR.map(([method]) => method))

  for (const method of Object.keys(SOCKET_DOOR_PARAMS)) {
    assert.ok(methods.has(method), method)
  }
})

test('params that are not an object are not on the list, for a listed method too', () => {
  for (const params of [[], 'x', 3, true]) {
    assert.deepEqual(ask('gateway.ping', params), { listed: false, method: 'gateway.ping', why: 'params' }, JSON.stringify(params))
  }

  assert.equal(ask('gateway.ping', null).listed, true)
})

test('a frame that is not one JSON object is not on the list', () => {
  assert.equal(socketDoorAnswer('{"method":"ping"').why, 'not-json')
  assert.equal(socketDoorAnswer('NaN').why, 'not-json')
  assert.equal(socketDoorAnswer('{"method":"ping"} {"method":"shell.exec"}').why, 'not-json')
  assert.equal(socketDoorAnswer(new Uint8Array([123, 125])).why, 'not-an-object')
  assert.equal(socketDoorAnswer('"ping"').why, 'not-an-object')
  assert.equal(socketDoorAnswer('null').why, 'not-an-object')
  assert.equal(socketDoorAnswer('7').why, 'not-an-object')
  assert.equal(socketDoorAnswer(undefined).why, 'not-an-object')
  assert.equal(socketDoorAnswer('{"id":1}').why, 'spelling')
})

test('a batch is not on the list, even of listed frames', () => {
  assert.deepEqual(socketDoorAnswer(`[${frame('ping')}]`), { listed: false, method: null, why: 'batch' })
  assert.deepEqual(socketDoorAnswer(`[${frame('ping')},${frame('shell.exec', {})}]`), { listed: false, method: null, why: 'batch' })
  assert.equal(socketDoorAnswer('[]').why, 'batch')
})

test("an answer to the engine's own request is told apart and not on the list", () => {
  assert.deepEqual(socketDoorAnswer('{"jsonrpc":"2.0","id":"srq-1","result":{"password":"x"}}'), { listed: false, method: null, why: 'answer' })
  assert.equal(socketDoorAnswer('{"id":"srq-1","error":{"code":1}}').why, 'answer')
  // With a method the engine reads it as a request (gateway/session_server_requests.py:74): so does the list.
  assert.deepEqual(socketDoorAnswer(frame('shell.exec', {}, { result: 1 })), { listed: false, method: 'shell.exec', why: 'not-listed' })
})

test('the text is read as the engine reads it: stripped, one value, the last of a doubled key, escapes decoded', () => {
  assert.equal(socketDoorAnswer(` \n${frame('gateway.ping')}\r\n`).listed, true)
  // JSON's last doubled key wins, in the window and in the engine (Python's json.loads): judged on the one that runs.
  assert.deepEqual(socketDoorAnswer('{"id":1,"method":"gateway.ping","method":"shell.exec"}'), { listed: false, method: 'shell.exec', why: 'not-listed' })
  assert.equal(socketDoorAnswer('{"id":1,"method":"shell.exec","method":"gateway.ping"}').listed, true)
  // An escaped name is the name the engine looks up.
  assert.deepEqual(socketDoorAnswer('{"id":1,"method":"shell\\u002eexec"}'), { listed: false, method: 'shell.exec', why: 'not-listed' })
  assert.equal(socketDoorAnswer('{"id":1,"method":"gateway.p\\u0069ng"}').listed, true)
  // A doubled params key: the last one is judged.
  assert.equal(socketDoorAnswer('{"id":1,"method":"config.set","params":{"key":"approvals.mode","value":"manual"},"params":{"key":"yolo","value":"on","session_id":"s"}}').why, 'params')
})

test('a method written any way but the plain one is not on the list', () => {
  for (const method of ['ping\n', 'ping\r', ' ping', 'ping ', 'ping\t', 'ping\u0000', 'ping\u007f', 'ping\u00a0', 'ping\u200b',
    'PING', 'Ping', 'pіng' /* Cyrillic і */, 'ｐing', 'session..create', '.ping', 'ping.', 'session/create', 'session.create\n',
    'shell.exec\n', '', 'a'.repeat(129), 7, null, ['ping'], { name: 'ping' }]) {
    const answer = ask(method)
    assert.equal(answer.listed, false, JSON.stringify(method))
    assert.equal(answer.why, 'spelling', JSON.stringify(method))
    assert.equal(answer.method, null, JSON.stringify(method))
  }
})

test('a frame the window sends as an object is read the same as its text', () => {
  assert.equal(socketDoorAnswer({ id: 1, method: 'gateway.ping' }).listed, true)
  assert.equal(socketDoorAnswer({ id: 1, method: 'shell.exec', params: {} }).why, 'not-listed')
})

test('every line is a method the engine answers on this ticket, with the kind the page gives it', () => {
  const written = writtenMethods()
  assert.equal(written.size, 290)

  for (const [method, caller, kind] of SOCKET_DOOR) {
    // `gateway.ping` is answered by the socket's reader before any table (tui_gateway/ws.py:708).
    if (method === 'gateway.ping') {
      continue
    }

    const row = written.get(method)
    assert.ok(row, `${method} is not written down`)
    assert.notEqual(row.road, 'refused', `${method}: the engine never answers it on this ticket`)
    assert.equal(kind, row.kind, `${method}: ${caller}`)
  }
})

// Brief 275, slice 2, point 5: a caller is named by file and function, not by line (4 of 10 lines had drifted, review
// 285). The function must hold the method's name where it is sent: an argument of a call that is not a lookup or a
// capability check, a name a function returns, a branch of either, or a field's value (`method: 'x'`, a map of actions).
// A comment, a type, a key, a comparison, a table or an event's `type` is not a caller.
const LOOKUPS = new Set(['includes', 'has', 'add', 'delete', 'get', 'set', 'startsWith', 'endsWith', 'indexOf', 'push', 'test', 'match', 'replace', 'equal', 'toBe', 'toEqual'])
const NOT_SENT_KEYS = new Set(['type', 'kind', 'event', 'name', 'label'])

function isSend(node: ts.Node): boolean {
  const parent = node.parent

  if (ts.isCallExpression(parent) && parent.arguments.includes(node as ts.Expression)) {
    const callee = parent.expression
    const name = ts.isPropertyAccessExpression(callee) ? callee.name.text : ts.isIdentifier(callee) ? callee.text : ''

    return !LOOKUPS.has(name) && !/^(offers|has|is|supports|can)[A-Z]/.test(name)
  }

  if (ts.isReturnStatement(parent) || (ts.isArrowFunction(parent) && parent.body === node)) {return true}

  if ((ts.isConditionalExpression(parent) && (parent.whenTrue === node || parent.whenFalse === node)) || ts.isParenthesizedExpression(parent)) {
    return isSend(parent)
  }

  return ts.isPropertyAssignment(parent) && parent.initializer === node && !(ts.isIdentifier(parent.name) && NOT_SENT_KEYS.has(parent.name.text))
}

function functionName(node: ts.Node): string | null {
  if ((ts.isFunctionDeclaration(node) || ts.isMethodDeclaration(node)) && node.name) {return node.name.getText()}

  if (ts.isArrowFunction(node) || ts.isFunctionExpression(node)) {
    const parent = node.parent

    if ((ts.isVariableDeclaration(parent) || ts.isPropertyAssignment(parent) || ts.isPropertyDeclaration(parent)) && ts.isIdentifier(parent.name)) {
      return parent.name.text
    }
  }

  return null
}

/** The functions of a file that send `method`, by name. */
function sendersIn(file: string, method: string): Set<string> {
  const text = fs.readFileSync(file, 'utf8')
  const source = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true, file.endsWith('x') ? ts.ScriptKind.TSX : ts.ScriptKind.TS)
  const senders = new Set<string>()

  const visit = (node: ts.Node, enclosing: string | null) => {
    const here = functionName(node) ?? enclosing

    if (here && ts.isStringLiteralLike(node) && node.text === method && isSend(node)) {senders.add(here)}
    ts.forEachChild(node, child => visit(child, here))
  }

  visit(source, null)

  return senders
}

test("each line names its caller in the beta's code: a file and a function that sends the method", () => {
  const seen = new Set<string>()

  for (const [method, caller] of SOCKET_DOOR) {
    assert.ok(!seen.has(method), `${method} twice`)
    seen.add(method)
    const named = /^(\S+\.tsx?) › ([A-Za-z_$][\w$]*) \S/.exec(caller)
    assert.ok(named, `${method}: "${caller}" names no file › function`)
    const [, file, name] = named
    assert.ok(sendersIn(path.join(SRC, file), method).has(name), `${method}: ${file} › ${name} does not send it`)
  }
})

// Brief 275, slice 2, point 4 (the Owner's yes of 30 November 2026). The engine's own method table, read from its
// contract catalog: every name it serves is declared there (tui_gateway/contracts/registry.py: a handler without a
// contract fails at import). Read as text, so the test runs no Python: `method(` and `canonical_method(` with the name
// first, and the tuples a loop declares (canonical_projections.py: `('config.get', ConfigGetParams, …)`).
function engineMethods(): Set<string> {
  const dir = path.join(REPO, 'tui_gateway', 'contracts')
  const names = new Set<string>()

  for (const file of fs.readdirSync(dir).filter(name => name.endsWith('.py'))) {
    const text = fs.readFileSync(path.join(dir, file), 'utf8')

    for (const [, name] of text.matchAll(/\b(?:canonical_)?method\(\s*["']([\w.]+)["']/g)) {names.add(name)}

    for (const [, name] of text.matchAll(/\(\s*["']([a-z][\w.]*)["'],\s*\w+Params\b/g)) {names.add(name)}
  }

  return names
}

// What the scan cannot see: a name built at run time (`` `pet.${x}` ``) or kept in a constant and sent by that name
// (`const M = 'x'; request(M)`); a name the engine hands the window (a command's answer that names another); code
// loaded at run time (a plugin installed into the data folder); and whether a send is reachable at all, which only a
// run of the real app shows (socket-door.window-sends.json). Main's own sends (electron/) are not the window's.
/** The parts of the window, in the order a method is grouped by: the first part that sends it. */
const PANES: readonly [folder: string, pane: string][] = [
  ['apps/desktop/src/plugins/joybot/', "Joyfillia's screens"],
  ['apps/desktop/src/plugins/hermes-bots/', 'the bots pane'],
  ['apps/desktop/src/sdk/', "the plugins' kit"],
  ['apps/shared/src/', "the window's client"],
  ['apps/desktop/src/', "the engine's chat and shell"]
]

let scanned: Map<string, Set<string>> | null = null

/** Every engine method the window's code sends, with the files that send it: each file of the window (tests left out)
 *  read once, a method's name counted where it is sent (isSend), not where it is mentioned. */
function windowSends(): Map<string, Set<string>> {
  if (scanned) {return scanned}

  const names = engineMethods()
  const sends = new Map<string, Set<string>>()

  for (const root of ['apps/desktop/src', 'apps/shared/src']) {
    for (const file of fs.readdirSync(path.join(REPO, root), { recursive: true }) as string[]) {
      if (!/\.tsx?$/.test(file) || /\.(test|spec|test-d)\.tsx?$/.test(file) || file.endsWith('.d.ts')) {continue}

      const where = `${root}/${file.split(path.sep).join('/')}`
      const text = fs.readFileSync(path.join(REPO, where), 'utf8')
      const source = ts.createSourceFile(where, text, ts.ScriptTarget.Latest, true, where.endsWith('x') ? ts.ScriptKind.TSX : ts.ScriptKind.TS)

      const visit = (node: ts.Node) => {
        if (ts.isStringLiteralLike(node) && names.has(node.text) && isSend(node)) {
          sends.set(node.text, (sends.get(node.text) ?? new Set()).add(where))
        }

        ts.forEachChild(node, visit)
      }

      visit(source)
    }
  }

  return (scanned = sends)
}

/** The "refused on purpose" table, made from the engine's table and the scan, never typed: what the window's code sends
 *  that is not on the list, grouped by the first part that sends it (committed: socket-door.refused-on-purpose.json). */
function refusedOnPurposeTable(): Map<string, string[]> {
  const listed = new Set(SOCKET_DOOR.map(([method]) => method))
  const table = new Map<string, string[]>(PANES.map(([, pane]) => [pane, []]))

  for (const [method, files] of [...windowSends()].sort(([a], [b]) => a.localeCompare(b))) {
    if (listed.has(method)) {continue}

    const pane = PANES.find(([folder]) => [...files].some(file => file.startsWith(folder)))![1]
    table.get(pane)!.push(method)
  }

  return table
}

test("the engine's method table is the one written down: a name it gains in a release is new, undecided", () => {
  const engine = engineMethods()
  const written = writtenMethods()
  const undecided = [...engine].filter(method => !written.has(method))

  assert.deepEqual(undecided, [], `new, undecided: ${undecided.join(', ')}`)
  assert.deepEqual([...written.keys()].filter(method => !engine.has(method)), [], 'written down, but the engine no longer declares it')
  assert.equal(engine.size, 290)
})

test('every method the window\'s code sends is on the list or refused on purpose, in a table made from the scan', { timeout: 120_000 }, () => {
  const sends = windowSends()
  const table = refusedOnPurposeTable()
  const refused = [...table.values()].flat()

  // Re-review 291, finding 4: the table is committed, and a send the scan finds that is on neither the list nor the
  // committed table fails here, from anywhere under src/. SOCKET_DOOR_WRITE_REFUSED=1 writes the table again, for a
  // change the Owner has approved.
  const committedFile = path.join(__dirname, 'socket-door.refused-on-purpose.json')
  const made = Object.fromEntries(table)

  if (process.env.SOCKET_DOOR_WRITE_REFUSED === '1') {fs.writeFileSync(committedFile, `${JSON.stringify(made, null, 2)}\n`)}
  const committed = JSON.parse(fs.readFileSync(committedFile, 'utf8')) as Record<string, string[]>
  const committedNames = new Set(Object.values(committed).flat())
  const fresh = refused.filter(method => !committedNames.has(method))
  const gone = [...committedNames].filter(method => !refused.includes(method))

  assert.deepEqual(fresh, [], `the window's code now sends ${fresh.join(', ')}: on neither the list nor the refused table`)
  assert.deepEqual(gone, [], `no longer sent, or now listed: ${gone.join(', ')}; write the table again`)
  assert.deepEqual(made, committed, 'a name changed pane')

  for (const method of refused) {
    assert.equal(ask(method, {}).why, 'not-listed', `${method}: in the refused table, but on the list`)
  }

  // Each line of the list is sent by the window, as the scan sees a send; `gateway.ping` is answered before the engine's
  // table (tui_gateway/ws.py) and is not in it.
  for (const [method] of SOCKET_DOOR) {
    if (method !== 'gateway.ping') {assert.ok(sends.has(method), `${method}: on the list, but the scan finds no send`)}
  }

  // Every name the run's record holds is one the scan finds sent: what the scan reads is what the app sends.
  const recorded = JSON.parse(fs.readFileSync(path.join(__dirname, 'socket-door.window-sends.json'), 'utf8')) as { methods: string[] }

  for (const method of recorded.methods) {
    if (method !== 'gateway.ping') {assert.ok(sends.has(method), `${method}: sent on the run, but the scan finds no send`)}
  }

  assert.equal(table.get("Joyfillia's screens")!.length, 0, `Joyfillia's own screens send a refused method: ${table.get("Joyfillia's screens")!.join(', ')}`)
  assert.equal(SOCKET_DOOR.length + refused.length, sends.size + 1)
})

test('the caller check tells a send from a mention', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'socket-door-'))
  const file = path.join(dir, 'callers.ts')

  fs.writeFileSync(file, [
    "// 'x.comment' in a comment",
    "type Kind = 'x.type'",
    "const table = new Set(['x.table'])",
    "export function compares(method: string) { return method === 'x.compared' ? 1 : table.has('x.lookup') }",
    "export function emits(emit: (e: object) => void) { emit({ type: 'x.event' }) }",
    "export function checks(methods: string[]) { return offersMethod(methods, 'x.offered') }",
    "export async function sends(request: (m: string, p?: object) => Promise<unknown>) { await request('x.sent', {}) }",
    "export const wire = (method: string) => method === 'a' ? 'x.returned' : method",
    "export function heartbeat(send: (t: string) => void) { send(JSON.stringify({ id: 1, method: 'x.field' })) }",
    "declare function offersMethod(m: string[], name: string): boolean"
  ].join('\n'))

  for (const method of ['x.comment', 'x.type', 'x.table', 'x.compared', 'x.lookup', 'x.event', 'x.offered']) {
    assert.deepEqual([...sendersIn(file, method)], [], method)
  }

  assert.deepEqual([...sendersIn(file, 'x.sent')], ['sends'])
  assert.deepEqual([...sendersIn(file, 'x.returned')], ['wire'])
  assert.deepEqual([...sendersIn(file, 'x.field')], ['heartbeat'])
  fs.rmSync(dir, { recursive: true })
})

test('the record names a frame not on the list once, by its method, never by a value', () => {
  const lines: string[] = []
  const log = (line: string) => lines.push(line)

  recordSocketDoor(frame('shell.exec', { session_id: 's1', command: 'rm -rf /secret/place' }), log)
  recordSocketDoor(frame('shell.exec', { session_id: 's2', command: 'other' }), log)
  recordSocketDoor(frame('cli.exec', { argv: ['config', 'set', 'approvals.mode', 'off'] }), log)
  recordSocketDoor(frame('config.set', { key: 'yolo', value: 'on', session_id: 's' }), log)
  recordSocketDoor(frame('ping\nshell.exec'), log)
  recordSocketDoor('{"id":"srq-9","result":{"secret":"hunter2"}}', log)
  recordSocketDoor('[1]', log)
  recordSocketDoor('{not json: ticket=abc', log)
  recordSocketDoor('7', log)
  recordSocketDoor(frame('gateway.ping'), log)

  assert.deepEqual(lines, [
    '[socket-door] not on the list shell.exec',
    '[socket-door] not on the list cli.exec (arguments not on the list)',
    '[socket-door] not on the list config.set (arguments not on the list)',
    '[socket-door] not on the list (a method written another way)',
    "[socket-door] not on the list (an answer to a request of the engine's)",
    '[socket-door] not on the list (a batch of frames)',
    '[socket-door] not on the list (a frame that is not JSON)',
    '[socket-door] not on the list (a frame that is not an object)'
  ])

  for (const line of lines) {
    assert.doesNotMatch(line, /secret|place|hunter2|ticket|abc|s1|yolo|off|\?/)
  }
})

test('the record never throws, whatever the log does', () => {
  assert.doesNotThrow(() => recordSocketDoor(frame('shell.exec'), () => {
    throw new Error('log broken')
  }))
})

test('the module imports nothing: the window imports it too', () => {
  const text = fs.readFileSync(path.join(__dirname, 'socket-door.ts'), 'utf8')
  assert.doesNotMatch(text, /^\s*import\s/m)
  assert.doesNotMatch(text, /require\(/)
})

// Brief 275, slice 3, step 1 (the orchestrator's yes of 30 November 2026, on the Owner's four answers), and send-back 1
// (review 292). The three frames that name the folder a conversation works in, or a folder's project, hand that folder to
// main's relay, which judges it (work-folders.ts) and puts the real path it judged in its place before the frame goes on.
// complete.path is not one: the engine lists the Session's own folder whatever the window sends
// (gateway/session_complete_path.py:38), so its word rule is what holds.
test('the three frames that name a folder hand it to main\'s judge, and only those; the folder judged goes in its place', () => {
  const pass = (method: string, params: Record<string, unknown>) => socketDoorPass(frame(method, params))

  const mutate = (operation: string, payload: Record<string, unknown>) =>
    ({ session_id: 's', request_id: 'r', expected_revision: 1, operation, payload })

  assert.equal(pass('session.create', { request_id: 'r', source: 'gui', cwd: '/w' }).worksIn, '/w')

  // Slice 4: a create with an empty folder or none is refused by the door itself, before any judge.
  for (const none of [{ cwd: '' }, {}]) {
    const refused = pass('session.create', { request_id: 'r', source: 'gui', ...none })
    assert.deepEqual([refused.answer.why, refused.worksIn], ['no-folder', undefined], JSON.stringify(none))
  }

  assert.equal(pass('session.mutate', mutate('workspace', { cwd: '/w/.worktrees/session-0123abcd' })).worksIn, '/w/.worktrees/session-0123abcd')
  assert.equal(pass('session.mutate', mutate('rename', { title: '/w' })).worksIn, undefined)
  assert.equal(pass('complete.path', { word: '@src', cwd: '/w', session_id: 's' }).worksIn, undefined, 'the engine lists the Session\'s own folder')
  assert.equal(pass('config.get', { key: 'project', cwd: '/w-alias' }).worksIn, '/w-alias', 'the composer reads a new Workspace Session\'s project')
  assert.equal(pass('config.get', { key: 'project' }).worksIn, undefined)
  assert.equal(pass('config.get', { key: 'busy', session_id: 's' }).worksIn, undefined)

  // The folder judged goes in place of the typed one, in the object the door read; nothing else changes.
  const put = (method: string, params: Record<string, unknown>) => JSON.parse(pass(method, params).sendWith?.('/real') ?? 'null')
  assert.deepEqual(put('session.create', { request_id: 'r', source: 'gui', cwd: '/w-alias', model: 'm' }).params, { request_id: 'r', source: 'gui', cwd: '/real', model: 'm' })
  assert.deepEqual(put('session.mutate', mutate('workspace', { cwd: '/w-alias' })).params, mutate('workspace', { cwd: '/real' }))
  assert.deepEqual(put('config.get', { key: 'project', cwd: '/w-alias' }).params, { key: 'project', cwd: '/real' })
  assert.equal(pass('prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x' }).sendWith, undefined)

  // A frame the list refuses hands nothing on.
  assert.equal(pass('session.create', { request_id: 'r', source: 'cli', cwd: '/w' }).worksIn, undefined)
})

test('which frames run in a conversation, which never wait, and what a reply teaches main', () => {
  const pass = (method: string, params: Record<string, unknown>) => socketDoorPass(frame(method, params))

  const mutate = (operation: string, payload: Record<string, unknown> = {}) =>
    ({ session_id: 's', request_id: 'r', expected_revision: 1, operation, payload })

  for (const [method, params] of [
    ['prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x' }],
    ['session.steer', { session_id: 's', text: 'hi' }],
    ['slash.exec', { session_id: 's', command: 'goal status' }],
    ['session.mutate', mutate('branch')]
  ] as const) {
    const read = pass(method, params)
    assert.equal(read.answer.listed, true, `${method} is on the list`)
    assert.equal(read.runs, true, `${method} runs in its conversation`)
    assert.equal(read.session, 's')
  }

  assert.equal(pass('session.mutate', mutate('workspace', { cwd: '/w' })).runs, undefined, 'a move is judged as a folder, not again')

  // Re-review 293, N7: a rename or an archive runs nothing (gateway/session_mutations.py `_METADATA`): it passes even when
  // the conversation's folder is gone. Every other operation is judged.
  assert.equal(pass('session.mutate', mutate('rename', { title: 't' })).runs, undefined)
  assert.equal(pass('session.mutate', mutate('archive', { archived: true })).runs, undefined)

  for (const [operation, payload] of [['compress', {}], ['rewind', { target_message_id: 3 }], ['model', { model: 'm' }], ['reasoning', { effort: 'high' }]] as const) {
    assert.equal(pass('session.mutate', mutate(operation, payload)).runs, true, operation)
  }

  assert.equal(pass('session.interrupt', { session_id: 's' }).urgent, true)
  assert.equal(pass('prompt.cancel', { session_id: 's' }).urgent, true)
  assert.equal(pass('prompt.submit', { session_id: 's', text: 'hi', submission_id: 'x' }).urgent, undefined)
  assert.equal(pass('session.create', { request_id: 'r', source: 'gui', cwd: '/w' }).learns, 'create')
  assert.equal(pass('session.resume', { session_id: 's' }).learns, 'resume')
  assert.equal(pass('session.mutate', mutate('workspace', { cwd: '/w' })).learns, 'workspace')
  assert.equal(pass('session.mutate', mutate('branch')).learns, 'branch')
  assert.equal(pass('session.mutate', mutate('rename', { title: 't' })).learns, undefined)
})

// Re-review 293, N6: main keys what it waits for by the request's id, so an id is a short text or a whole number. A
// longer one is no frame the window's client sends: the relay closes on it. Review 294, finding 1: nor is a request
// with no id, or `id: null`; the engine would run it and main could neither record its reply nor answer a refusal.
// The window's client always gives one (apps/shared/src/json-rpc-channel.ts: `createRequestId(++this.nextId)` at :309,
// `heartbeat-<n>` at :636, the engine's own id in an answer at :407).
test('a request\'s id is at most 128 characters or a whole number, and is there; anything else is a frame this app cannot read', () => {
  const asked = (id: unknown) => socketDoorPass(JSON.stringify({ jsonrpc: '2.0', id, method: 'gateway.ping' }))

  for (const id of ['i'.repeat(128), 7, 0, Number.MAX_SAFE_INTEGER, 'heartbeat-3']) {assert.equal(asked(id).answer.listed, true, String(id))}

  for (const id of ['i'.repeat(129), 1.5, 2 ** 60, {}, [], true, null]) {
    assert.deepEqual(asked(id), { answer: { listed: false, method: 'gateway.ping', why: 'id' }, id: null }, JSON.stringify(id))
  }

  for (const read of [{ jsonrpc: '2.0', method: 'gateway.ping' }, { jsonrpc: '2.0', method: 'session.create', params: { request_id: 'r', source: 'gui', cwd: '/w' } }]) {
    assert.deepEqual(socketDoorPass(JSON.stringify(read)), { answer: { listed: false, method: read.method, why: 'id' }, id: null }, 'no id')
  }
})

// Review 292, point 3: with `cwd_explicit` false and a named Agent, the engine works in that Agent's own folder
// (gateway/session_policy.py:450-451 and :510), which main never judged. Only what Joyfillia's screens send passes:
// session-create-request.ts:139 sends `cwd_explicit` beside a `cwd`, and never alone.
test('cwd_explicit passes only beside a folder, and false only when the engine would still work in that folder', () => {
  const create = (more: Record<string, unknown>) => ask('session.create', { request_id: 'r', source: 'gui', ...more }).listed

  assert.equal(create({ cwd: '/w', cwd_explicit: true }), true)
  assert.equal(create({ cwd: '/w', cwd_explicit: true, profile: 'frank' }), true)
  assert.equal(create({ cwd: '/w', cwd_explicit: false }), true, 'the default Agent has no folder of its own')
  assert.equal(create({ cwd: '/w', cwd_explicit: false, profile: 'default' }), true)
  assert.equal(create({ cwd: '/w', cwd_explicit: false, profile: '' }), true)
  assert.equal(create({ cwd: '/w', cwd_explicit: false, profile: 'frank' }), false, 'a named Agent would work in its own folder')
  assert.equal(create({ cwd_explicit: true }), false, 'never without a folder')
  assert.equal(create({ cwd_explicit: false, profile: 'frank' }), false)
  assert.equal(create({ cwd: '/w' }), true)
  assert.equal(create({ cwd: '/w', cwd_explicit: 'false', profile: 'frank' }), false)
})

// Brief 275, slice 4 (the orchestrator's go of 30 November 2026): no conversation starts without a folder. A create that
// names none would work wherever the engine falls back to (the home folder), which main never judged. Refused with a
// reason of its own, so the person reads words about a folder, not "not on the list".
test('a create with no folder is refused, with a reason of its own; one in a folder still passes the list', () => {
  const create = (more: Record<string, unknown>) => ask('session.create', { request_id: 'r', source: 'gui', ...more })

  for (const without of [{}, { cwd: '' }, { profile: 'frank', title: 'Bot Chat', hidden: true, follow_profile_config: true }, { follow_profile_config: true, hidden: true, title: 'Group: Kitchen' }]) {
    assert.deepEqual(create(without), { listed: false, method: 'session.create', why: 'no-folder' }, JSON.stringify(without))
  }

  assert.deepEqual(create({ cwd: 7 }), { listed: false, method: 'session.create', why: 'params' }, 'a folder that is no text is no shape the window sends')
  assert.deepEqual(create({ cwd: '/w' }), { listed: true, method: 'session.create' })
  assert.deepEqual(create({ cwd: '/w', yolo: true }), { listed: false, method: 'session.create', why: 'params' }, 'the rest of the rule still holds')
})

test('a completed file name stays inside the folder: no absolute path, home or way up', () => {
  for (const word of ['', '@', '@src', '@src/app', '@file:', '@file:src/x.ts', '@folder:', '@folder:src/', '@.github', '@a..b', '@diff', '@mcp:server']) {
    assert.equal(ask('complete.path', { word, cwd: '/w', session_id: 's' }).listed, true, word)
  }

  for (const word of [
    '@/etc', '@file:/etc/passwd', '@folder:/', '@\\server\\share', '@~', '@~/x', '@file:~/.ssh', '@folder:~',
    '@C:/Users', '@file:C:\\x', '@c:', '@../x', '@file:a/../../x', '@folder:..', '@file:a\\..\\x', '/etc', '~/x', '../x',
    '@src\nx', 3, null
  ]) {
    assert.deepEqual(ask('complete.path', { word, cwd: '/w' }), { listed: false, method: 'complete.path', why: 'params' }, JSON.stringify(word))
  }
})
