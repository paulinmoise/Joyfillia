// JOYBOT: brief 269, slice 0. The api door's list: what the app's window may ask the engine's server through
// `hermes:api`, how a path is read before it is matched, the key names `/api/env` takes, and the record of a call not on
// the list, which names its method and route and never a value.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import { afterEach, test } from 'vitest'

import { API_DOOR, API_DOOR_PLUGIN, apiDoorAnswer, ENV_KEY_NAMES, recordApiDoor, resetApiDoorRecord } from './api-door'
import { ENGINE_ROUTES } from './api-door-routes'

const REPO = path.resolve(__dirname, '../../..')
const SRC = path.join(REPO, 'apps/desktop/src')

afterEach(() => resetApiDoorRecord())

const ask = (method: string, requestPath: unknown, body?: unknown) => apiDoorAnswer({ method, path: requestPath, body })

test('the lines the beta asks are on the list', () => {
  for (const [method, requestPath, body] of [
    ['GET', '/api/profiles'],
    ['GET', '/api/profiles/sessions?limit=50&offset=0&min_messages=1'],
    ['GET', '/api/sessions/20261127_abc/mutation-snapshot?profile=default'],
    ['PATCH', '/api/sessions/20261127_abc', { hidden: true, profile: 'default' }],
    ['patch', '/api/sessions/an%20id'],
    ['GET', '/api/sessions/20261127_abc'],
    ['PUT', '/api/skills/toggle', { name: 'x', enabled: true }],
    ['PUT', '/api/tools/toolsets/web', { enabled: false }],
    ['POST', '/api/model/set', { scope: 'main', provider: 'openrouter', model: 'm' }],
    ['GET', '/api/model/options'],
    ['POST', '/api/mcp/servers/gmail/auth'],
    ['GET', '/api/mcp/oauth/flows/f1'],
    ['DELETE', '/api/mcp/oauth/flows/f1'],
    ['GET', '/api/status'],
    ['GET', '/api/hermes/update/check?force=true'],
    ['GET', '/api/plugins/joybot/brain'],
    ['POST', '/api/plugins/joybot/vault/keys/save', { agent: 'a', key: 'K', value: 'v' }],
    ['DELETE', '/api/plugins/joybot/roadmap/cards/c1'],
    ['GET', '/api/env'],
    ['PUT', '/api/env', { key: 'OPENROUTER_API_KEY', value: 'v' }],
    ['DELETE', '/api/env', { key: 'AGENTMAIL_API_KEY' }]
  ] as const) {
    const answer = ask(method, requestPath, body)
    assert.equal(answer.listed, true, `${method} ${requestPath}`)
  }
})

test("brief 268's doors and the others that undo Low are not on the list, named by their route", () => {
  for (const [method, requestPath, route] of [
    ['DELETE', '/api/files', '/api/files'],
    ['POST', '/api/files/mkdir', '/api/files/mkdir'],
    ['POST', '/api/files/upload', '/api/files/upload'],
    ['POST', '/api/fs/write-text', '/api/fs/write-text'],
    ['POST', '/api/git/worktree/add', '/api/git/worktree/add'],
    ['POST', '/api/git/review/revert', '/api/git/review/revert'],
    ['POST', '/api/env/reveal', '/api/env/reveal'],
    ['PUT', '/api/config/raw', '/api/config/raw'],
    ['PUT', '/api/config', '/api/config'],
    ['POST', '/api/ops/hooks', '/api/ops/hooks'],
    ['POST', '/api/mcp/servers', '/api/mcp/servers'],
    ['POST', '/api/cron/jobs', '/api/cron/jobs'],
    ['POST', '/api/plugins/kanban/dispatch', '/api/plugins/kanban/dispatch'],
    ['POST', '/api/plugins/other/run', '/api/plugins/{name}/{path:path}'],
    ['DELETE', '/api/sessions/20261127_abc', '/api/sessions/{session_id}'],
    ['GET', '/api/sessions/search?q=x', '/api/sessions/search']
  ] as const) {
    const answer = ask(method, requestPath)
    assert.equal(answer.listed, false, `${method} ${requestPath}`)
    assert.equal(answer.route, route, `${method} ${requestPath}`)
    assert.equal(answer.why, 'not-listed')
  }
})

test('the route is the one the server runs: the first in its order with the path and the method', () => {
  // `/api/sessions/empty` is declared for DELETE only, so a GET of it is the session called "empty".
  assert.deepEqual(ask('GET', '/api/sessions/empty'), { listed: true, method: 'GET', route: '/api/sessions/{session_id}' })
  assert.equal(ask('DELETE', '/api/sessions/empty').route, '/api/sessions/empty')
})

test('a path is read as it will be sent; any other spelling is not on the list', () => {
  for (const requestPath of [
    'api/profiles',
    'http://127.0.0.1:9/api/profiles',
    '//api/profiles',
    '/api//profiles',
    '/api/profiles/',
    '/api\\profiles',
    '/api/%2fprofiles',
    '/api/%2Fprofiles',
    '/api/sessions/a%2Fb',
    '/api/sessions/a%5cb',
    '/api/plugins/joybot/%2e%2e/%2e%2e/files',
    '/api/plugins/joybot/%2E%2E/%2E%2E/files',
    '/api/plugins/joybot/../../files',
    '/api/plugins/joybot/./brain',
    '/api/./profiles',
    '/api/profiles#x',
    '/api/profiles\n',
    '/api/pro\u0000files',
    '/api/pro files',
    '/api/profilés',
    '/api/sessions/%E0%A4%A',
    '/api/profiles?',
    '',
    `/api/sessions/${'a'.repeat(5000)}`
  ]) {
    const answer = ask('GET', requestPath)
    assert.equal(answer.listed, false, JSON.stringify(requestPath))
    assert.equal(answer.why, 'spelling', JSON.stringify(requestPath))
  }

  for (const odd of [undefined, null, 7, { toString: () => '/api/profiles' }, ['/api/profiles']]) {
    assert.equal(ask('GET', odd).why, 'spelling')
  }
})

test('case is kept as written: the server matches it exactly', () => {
  const answer = ask('GET', '/API/PROFILES')
  assert.equal(answer.listed, false)
  assert.equal(answer.why, 'not-listed')
})

test('a path no route of the engine answers has no route to name', () => {
  for (const requestPath of ['/api/profiles;x', '/api/nothing-here', '/api/plugins/joybot']) {
    const answer = ask('POST', requestPath)
    assert.equal(answer.listed, false, requestPath)
    assert.equal(answer.route, null, requestPath)
  }
})

test('the query is kept and only read: a path inside it changes nothing', () => {
  assert.equal(ask('GET', '/api/profiles/sessions?path=..%2F..%2Fsecret&x=%00').listed, true)
})

test('a method not known to the server is not on the list', () => {
  for (const method of ['FETCH', 'GET\r\nX: y', 'TRACE']) {
    const answer = ask(method, '/api/profiles')
    assert.equal(answer.listed, false, method)
  }
})

test('a request with no method is a GET, as main sends it', () => {
  assert.equal(apiDoorAnswer({ path: '/api/profiles' }).listed, true)
  assert.equal(apiDoorAnswer(null).listed, false)
})

test('/api/env takes only the key names the Keys screen writes, and only its fields', () => {
  for (const name of ENV_KEY_NAMES) {
    assert.equal(ask('PUT', '/api/env', { key: name, value: 'v' }).listed, true, name)
    assert.equal(ask('PUT', '/api/env', { key: name, value: 'v', profile: 'a' }).listed, true, name)
    assert.equal(ask('DELETE', '/api/env', { key: name }).listed, true, name)
  }

  for (const [method, body] of [
    ['PUT', { key: 'OPENAI_BASE_URL', value: 'http://elsewhere' }],
    ['PUT', { key: 'TERMINAL_ENV', value: 'local' }],
    ['PUT', { key: 'openrouter_api_key', value: 'v' }],
    ['PUT', { key: 'OPENROUTER_API_KEY', value: 7 }],
    ['PUT', { key: 'OPENROUTER_API_KEY' }],
    ['PUT', { key: 'OPENROUTER_API_KEY', value: 'v', base_url: 'http://elsewhere' }],
    ['PUT', { key: ['OPENROUTER_API_KEY'], value: 'v' }],
    ['PUT', 'key=OPENROUTER_API_KEY'],
    ['PUT', null],
    ['PUT', undefined],
    ['DELETE', { key: 'HERMES_HOME' }],
    ['DELETE', { key: 'AGENTMAIL_API_KEY', value: 'v' }],
    ['DELETE', [{ key: 'AGENTMAIL_API_KEY' }]]
  ] as const) {
    const answer = ask(method, '/api/env', body)
    assert.equal(answer.listed, false, `${method} ${JSON.stringify(body)}`)
    assert.equal(answer.why, 'key-name')
    assert.equal(answer.route, '/api/env')
  }
})

test('the key names are the ones the Keys screen writes: its mail key and the first name of each provider the add-on knows', () => {
  const keys = fs.readFileSync(path.join(SRC, 'plugins/joybot/settings/keys.ts'), 'utf8')
  const mail = /const AGENTMAIL_KEY = '([A-Z_]+)'/.exec(keys)?.[1]
  const keycheck = fs.readFileSync(path.join(REPO, 'joybot-engine/addon/joybot/keycheck.py'), 'utf8')
  // `plugin_api.py` gives the Keys screen `key_names[0]` of each provider (`"key_name": value.key_names[0]`).
  const first = [...keycheck.matchAll(/Provider\(\s*"[^"]+",\s*\("([A-Z_]+)"/g)].map(match => match[1])
  assert.ok(mail)
  assert.equal(first.length, 4)
  assert.deepEqual([...ENV_KEY_NAMES].sort(), [mail!, ...first].sort())
})

test("every line of the list is a route the engine declares, and the engine's routes are the ones written down", () => {
  const declared = new Set(ENGINE_ROUTES)

  for (const [method, route] of API_DOOR) {
    assert.ok(declared.has(`${method} ${route}`), `${method} ${route}`)
  }

  const doc = fs.readFileSync(path.join(REPO, 'docs/engineering/the-api-door-routes.md'), 'utf8')
  const listed = doc.split('## Every route, by family (run)')[1] ?? ''

  const written = [...listed.matchAll(/`([A-Z]+) (\S+) \(/g)]
    .map(match => `${match[1]} ${match[2]}`)
    .filter(line => !line.split(' ')[1].startsWith(API_DOOR_PLUGIN))

  assert.equal(written.length, 421)
  assert.deepEqual([...ENGINE_ROUTES], written)
})

test("each line names its caller in the beta's code, at a line that exists", () => {
  for (const [method, route, caller] of API_DOOR) {
    const [file, line] = caller.split(' ')[0].split(':')
    const text = fs.readFileSync(path.join(SRC, file), 'utf8')
    assert.ok(Number(line) > 0 && Number(line) <= text.split('\n').length, `${method} ${route}: ${caller}`)
  }
})

test('the record names a call not on the list once, by its method and route, never by a value', () => {
  const lines: string[] = []
  const log = (line: string) => lines.push(line)

  recordApiDoor({ method: 'DELETE', path: '/api/files', body: { path: '/secret/place', recursive: true } }, log)
  recordApiDoor({ method: 'DELETE', path: '/api/files', body: { path: '/other/place' } }, log)
  recordApiDoor({ method: 'GET', path: '/api/sessions/search?q=private+words' }, log)
  recordApiDoor({ method: 'GET', path: '/api/profiles/my-private-agent/soul' }, log)
  recordApiDoor({ method: 'PUT', path: '/api/env', body: { key: 'OPENAI_BASE_URL', value: 'sk-or-not-a-key' } }, log)
  recordApiDoor({ method: 'GET', path: '/api/files/../../private-name' }, log)
  recordApiDoor({ method: 'POST', path: '/api/not-a-route-private' }, log)
  recordApiDoor({ method: 'GET\r\n[api-door] forged', path: '/api/status' }, log)
  recordApiDoor({ method: 'GET', path: '/api/profiles' }, log)
  recordApiDoor({ method: 'POST', path: '/api/plugins/joybot/vault/keys/save', body: { value: 'v' } }, log)

  assert.deepEqual(lines, [
    '[api-door] not on the list DELETE /api/files',
    '[api-door] not on the list GET /api/sessions/search',
    '[api-door] not on the list GET /api/profiles/{name}/soul',
    '[api-door] not on the list PUT /api/env (a key name not on the list)',
    '[api-door] not on the list GET (a path written another way)',
    '[api-door] not on the list POST (no route of the engine)',
    '[api-door] not on the list (a method the server does not know)'
  ])

  for (const line of lines) {
    assert.doesNotMatch(line, /secret|private|place|sk-or|OPENAI_BASE_URL|forged|\.\./)
  }
})

test('the record never throws, whatever the window sends', () => {
  const odd = [undefined, null, 'x', 7, { method: 7, path: 7 }, { get path() { throw new Error('boom') } }]

  for (const request of odd) {
    assert.doesNotThrow(() => recordApiDoor(request, () => undefined))
  }

  assert.doesNotThrow(() => recordApiDoor({ method: 'DELETE', path: '/api/files' }, () => { throw new Error('log failed') }))
})
