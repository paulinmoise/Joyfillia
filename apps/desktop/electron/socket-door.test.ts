// JOYBOT: brief 275, slice 0. The socket door's list: which methods the app's window may send on the engine's main
// socket, the arguments some of them may carry, how a frame is read before it is matched, and the record of a frame not
// on the list, which names its method and never a value.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import { afterEach, test } from 'vitest'

import { recordSocketDoor, resetSocketDoorRecord, SOCKET_DOOR, SOCKET_DOOR_PARAMS, socketDoorAnswer } from './socket-door'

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
    ['ping', undefined],
    ['gateway.ping', {}],
    ['session.create', { cwd: '/w', cwd_explicit: true }],
    ['prompt.submit', { session_id: 's', text: 'hello', submission_id: 'x' }],
    ['session.resume', { session_id: 's', profile: 'default' }],
    ['profiles.list', null],
    ['cli.exec', { argv: ['-p', 'chief-of-staff', 'sessions', 'refresh-prompts', '--json'] }],
    ['config.set', { key: 'approvals.mode', value: 'manual' }],
    ['config.set', { key: 'approvals.mode', value: 'smart', profile: 'writer' }],
    ['config.set', { key: 'busy', value: 'queue', session_id: 's' }],
    ['approval.respond', { session_id: 's', request_id: 'r', choice: 'once', profile: 'writer' }],
    ['approval.respond', { session_id: 's', execution_generation: 2, prompt_id: 'p', choice: 'deny' }],
    ['display.switchSandboxImage', {}]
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

test('the twelve names the record found on the second app are on the list (brief 275, slice 1)', () => {
  for (const [method, params] of [
    ['client.capabilities', { desktop_local: true }],
    ['client.capabilities', { server_requests: true }],
    ['pet.info', { profile: 'default' }],
    ['onboarding.state', {}],
    ['wake.status', {}],
    ['mcp.servers.status', {}],
    ['shared_metrics.status', undefined],
    ['shared_metrics.startup_latency', { ms: 1200 }],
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

test('every line with an argument rule is a line of the list', () => {
  const methods = new Set(SOCKET_DOOR.map(([method]) => method))

  for (const method of Object.keys(SOCKET_DOOR_PARAMS)) {
    assert.ok(methods.has(method), method)
  }
})

test('params that are not an object are not on the list, for a listed method too', () => {
  for (const params of [[], 'x', 3, true]) {
    assert.deepEqual(ask('ping', params), { listed: false, method: 'ping', why: 'params' }, JSON.stringify(params))
  }

  assert.equal(ask('ping', null).listed, true)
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
  assert.equal(socketDoorAnswer(` \n${frame('ping')}\r\n`).listed, true)
  // JSON's last doubled key wins, in the window and in the engine (Python's json.loads): judged on the one that runs.
  assert.deepEqual(socketDoorAnswer('{"id":1,"method":"ping","method":"shell.exec"}'), { listed: false, method: 'shell.exec', why: 'not-listed' })
  assert.equal(socketDoorAnswer('{"id":1,"method":"shell.exec","method":"ping"}').listed, true)
  // An escaped name is the name the engine looks up.
  assert.deepEqual(socketDoorAnswer('{"id":1,"method":"shell\\u002eexec"}'), { listed: false, method: 'shell.exec', why: 'not-listed' })
  assert.equal(socketDoorAnswer('{"id":1,"method":"p\\u0069ng"}').listed, true)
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
  assert.equal(socketDoorAnswer({ id: 1, method: 'ping' }).listed, true)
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

test("each line names its caller in the beta's code, at a line that names the method", () => {
  const seen = new Set<string>()

  for (const [method, caller] of SOCKET_DOOR) {
    assert.ok(!seen.has(method), `${method} twice`)
    seen.add(method)
    const [file, line] = caller.split(' ')[0].split(':')
    const lines = fs.readFileSync(path.join(SRC, file), 'utf8').split('\n')
    const quoted = new RegExp(`['"\`]${method.replace(/\./g, '\\.')}['"\`]`)
    assert.ok(quoted.test(lines[Number(line) - 1] ?? ''), `${method}: ${caller}`)
  }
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
  recordSocketDoor(frame('ping'), log)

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
