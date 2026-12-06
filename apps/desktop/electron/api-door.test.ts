// JOYBOT: brief 269, slice 0. The api door's list: what the app's window may ask the engine's server through
// `hermes:api`, how a path is read before it is matched, the key names `/api/env` takes, and the record of a call not on
// the list, which names its method and route and never a value.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import http from 'node:http'
import type { AddressInfo } from 'node:net'
import path from 'node:path'

import { afterEach, test } from 'vitest'

import {
  API_DOOR,
  API_DOOR_BODIES,
  API_DOOR_PLUGIN,
  API_DOOR_REFUSED,
  apiDoorAnswer,
  apiDoorShape,
  askApiDoor,
  ENV_KEY_NAMES,
  recordApiDoor,
  resetApiDoorRecord
} from './api-door'
import { ENGINE_ROUTES } from './api-door-routes'
import { PLACE_BLOCKED } from './fs-ipc'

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
    ['patch', '/api/sessions/an%20id', { hidden: false }],
    ['GET', '/api/sessions/20261127_abc'],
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
    ['GET', '/api/sessions/stats?q=x', '/api/sessions/stats']
  ] as const) {
    const answer = ask(method, requestPath)
    assert.equal(answer.listed, false, `${method} ${requestPath}`)
    assert.equal(answer.route, route, `${method} ${requestPath}`)
    assert.equal(answer.why, 'not-listed')
  }
})

// Brief 304, slice 1 (and slice 4's two doors): the add-on's routes that change how an Agent asks take from the window
// only a value that never loosens (asking-level.ts). Main writes the freer ones after a yes in its own window.
test('the add-on takes from the window only the changes to asking that never loosen', () => {
  for (const [requestPath, body] of [
    ['/api/plugins/joybot/agents/frank/reads-only?profile=default', { reads_only: true }],
    ['/api/plugins/joybot/agents/frank/thinks?profile=default', { on: 'key' }],
    ['/api/plugins/joybot/plans/new-agents?profile=default', { on: 'key' }]
  ] as const) {
    assert.equal(ask('PUT', requestPath, body).listed, true, `${requestPath} ${JSON.stringify(body)}`)
  }

  for (const [requestPath, body] of [
    ['/api/plugins/joybot/agents/frank/reads-only?profile=default', { reads_only: false }],
    ['/api/plugins/joybot/agents/default/reads-only', { reads_only: false }],
    ['/api/plugins/joybot/agents/frank/reads-only', { reads_only: 'false' }],
    ['/api/plugins/joybot/agents/frank/reads-only', { reads_only: true, extra: 1 }],
    ['/api/plugins/joybot/agents/frank/reads-only', {}],
    ['/api/plugins/joybot/agents/frank/reads-only', undefined],
    ['/api/plugins/joybot/agents/frank/thinks?profile=default', { on: 'plan' }],
    ['/api/plugins/joybot/agents/frank/thinks', { on: 'PLAN' }],
    ['/api/plugins/joybot/plans/new-agents?profile=default', { on: 'plan' }],
    ['/api/plugins/joybot/plans/new-agents', []]
  ] as const) {
    const answer = ask('put', requestPath, body)

    assert.equal(answer.listed, false, `${requestPath} ${JSON.stringify(body)}`)
    assert.equal(answer.why, 'body')
  }

  // Bytes in place of the body are not read by the door, so they are refused on these routes.
  assert.equal(apiDoorAnswer({ method: 'PUT', path: '/api/plugins/joybot/agents/frank/reads-only', body: { reads_only: true }, upload: {} }).listed, false)
  // Reading them is free.
  assert.equal(ask('GET', '/api/plugins/joybot/agents/frank/reads-only?profile=default').listed, true)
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
    '/api/sessions/stats%0a',
    '/api/sessions/stats%0A',
    '/api/sessions/stats%0d',
    '/api/sessions/stats%09',
    '/api/sessions/stats%00',
    '/api/sessions/stats%7f',
    '/api/sessions/a%0ab',
    '/api/sessions/%0a',
    '/api/sessions/s1%0a/messages',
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
  recordApiDoor({ method: 'GET', path: '/api/sessions/stats?q=private+words' }, log)
  recordApiDoor({ method: 'PUT', path: '/api/profiles/my-private-agent/soul', body: { soul: 'private words' } }, log)
  recordApiDoor({ method: 'PUT', path: '/api/env', body: { key: 'OPENAI_BASE_URL', value: 'sk-or-not-a-key' } }, log)
  recordApiDoor({ method: 'GET', path: '/api/files/../../private-name' }, log)
  recordApiDoor({ method: 'POST', path: '/api/not-a-route-private' }, log)
  recordApiDoor({ method: 'GET\r\n[api-door] forged', path: '/api/status' }, log)
  recordApiDoor({ method: 'GET', path: '/api/profiles' }, log)
  recordApiDoor({ method: 'POST', path: '/api/plugins/joybot/vault/keys/save', body: { value: 'v' } }, log)

  assert.deepEqual(lines, [
    '[api-door] not on the list DELETE /api/files',
    '[api-door] not on the list GET /api/sessions/stats',
    '[api-door] not on the list PUT /api/profiles/{name}/soul',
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

// Slice 1: the door refuses. A stand-in engine records every request that reaches it; the handler's order is main's:
// the door first (`askApiDoor`), then the call.
async function withStandIn(run: (send: (request: { method?: string; path: string; body?: unknown }) => Promise<unknown>, seen: string[]) => Promise<void>) {
  const seen: string[] = []

  const server = http.createServer((req, res) => {
    seen.push(`${req.method} ${req.url}`)
    res.setHeader('content-type', 'application/json')
    res.end('{}')
  })

  await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve))
  const port = (server.address() as AddressInfo).port
  const log: string[] = []

  const send = async (request: { method?: string; path: string; body?: unknown }) => {
    askApiDoor(request, line => log.push(line))

    const res = await fetch(`http://127.0.0.1:${port}${request.path}`, {
      method: request.method ?? 'GET',
      ...(request.body === undefined ? {} : { body: JSON.stringify(request.body), headers: { 'content-type': 'application/json' } })
    })

    return res.json()
  }

  try {
    await run(send, seen)
  } finally {
    await new Promise<void>(resolve => server.close(() => resolve()))
  }
}

test('the refusal is the one sentence the other doors give for a refused place', () => {
  assert.equal(API_DOOR_REFUSED, PLACE_BLOCKED)
})

/** Every spelling of a refused route a driven window might try: as written, letters encoded, through the add-on's
 *  prefix with dots plain or encoded, slashes doubled or encoded or backwards, a dot segment, case, a trailing slash,
 *  a parameter, a fragment, a query that looks like a path. */
function spellings(route: string): string[] {
  const [, first, ...rest] = route.split('/')
  const tail = rest.join('/')
  const encoded = route.replace(/[a-z]/, letter => `%${letter.charCodeAt(0).toString(16)}`)

  return [
    route,
    encoded,
    `${route}?path=..%2F..%2Fx`,
    `/api/plugins/joybot/../..${route}`,
    `/api/plugins/joybot/%2e%2e/%2e%2e${route}`,
    `/api/plugins/joybot/%2E%2E/%2E%2E${route}`,
    `/${first}%2F${tail}`,
    `/${first}%2f${tail}`,
    `/${first}\\${tail}`,
    `/${first}//${tail}`,
    `//${first}/${tail}`,
    `/${first}/./${tail}`,
    route.toUpperCase(),
    `${route}/`,
    `${route};x=1`,
    `${route}#x`,
    `${route}%0a`,
    `${route}%0d`,
    `${route}%09`,
    `${route}%00`,
    `/${first}%0a/${tail}`
  ]
}

const REFUSED: readonly [string, string, unknown?][] = [
  ['DELETE', '/api/files', { path: '/scratch/folder', recursive: true }],
  ['POST', '/api/files/mkdir', { path: '/scratch/plugins/joybot-low-off' }],
  ['POST', '/api/files/upload', { path: '/scratch/x', data_url: 'data:text/plain;base64,eA==' }],
  ['POST', '/api/files/upload-stream'],
  ['POST', '/api/fs/write-text', { path: '/scratch/settings.json', content: 'x' }],
  ['POST', '/api/git/worktree/add', { path: '/scratch/plain' }],
  ['POST', '/api/git/review/revert', { path: '/scratch/plain', file: '.' }],
  ['POST', '/api/git/worktree/remove', { path: '/scratch/plain', worktreePath: '/scratch/w' }],
  ['POST', '/api/env/reveal', { key: 'OPENROUTER_API_KEY' }],
  ['PUT', '/api/config/raw', { yaml_text: 'x: 1' }],
  ['PUT', '/api/config', { config: {} }],
  ['POST', '/api/ops/hooks', {}],
  ['POST', '/api/mcp/servers', {}],
  ['PUT', '/api/mcp/servers', {}],
  ['POST', '/api/cron/jobs', {}],
  ['POST', '/api/plugins/kanban/dispatch', {}],
  ['POST', '/api/sessions/owner-backfill', {}],
  ['GET', '/api/audio/voice-config'],
  ['GET', '/api/fs/read-data-url?path=%2Fscratch%2Fx.png'],
  ['GET', '/api/media/proxy?url=http%3A%2F%2F169.254.169.254%2F'],
  ['POST', '/api/chat/image-upload', { data_url: 'data:image/png;base64,eA==', filename: 'x.png' }],
  ['POST', '/api/hermes/update', {}],
  ['POST', '/api/gateway/restart', {}],
  ['PUT', '/api/env', { key: 'OPENAI_BASE_URL', value: 'http://elsewhere' }],
  ['PUT', '/api/skills/toggle', { name: 'x', enabled: true }],
  ['PUT', '/api/tools/toolsets/web', { enabled: true }],
  ['POST', '/api/model/set', { scope: 'main', provider: 'custom', model: 'm', base_url: 'http://evil.invalid:9999/v1' }],
  ['GET', '/api/local-models/search/files?repo=..%2F..%2Fapi%2Fwhoami-v2']
]

test("brief 268's doors and the named routes, in every spelling, are refused and never reach the engine", async () => {
  await withStandIn(async (send, seen) => {
    let tried = 0

    for (const [method, requestPath, body] of REFUSED) {
      const plain = requestPath.split('?')[0]
      const query = requestPath.includes('?') ? `?${requestPath.split('?')[1]}` : ''

      for (const spelled of spellings(plain).map(each => (each.includes('?') ? each : `${each}${query}`))) {
        tried++
        await assert.rejects(send({ method, path: spelled, body }), { message: PLACE_BLOCKED }, `${method} ${spelled}`)
      }
    }

    assert.ok(tried > 350)
    assert.deepEqual(seen, [])
  })
})

/** The body each line that is not a GET is sent with by its caller in the beta. */
const SAMPLE_BODY: Record<string, unknown> = {
  'PATCH /api/sessions/{session_id}': { hidden: true, profile: 'default', request_id: 'r1', expected_revision: 0, expected_generation: 1 },
  'PUT /api/env': { key: 'OPENROUTER_API_KEY', value: 'v' },
  'DELETE /api/env': { key: 'OPENROUTER_API_KEY' },
  'POST /api/model/set': { scope: 'main', provider: 'openrouter', model: 'm' }
}

/** The query a line with a query rule is sent with. */
const SAMPLE_QUERY: Record<string, string> = { '/api/local-models/search/files': '?repo=owner%2Fname' }

/** A path for a route of the list: each parameter a plain word. */
function sample(route: string): string {
  return route.replace(/\{[^}]+\}/g, 'x1')
}

test('each line of the list reaches the engine, and the add-on\'s routes do', async () => {
  await withStandIn(async (send, seen) => {
    for (const [method, route] of API_DOOR) {
      await send({ method, path: `${sample(route)}${SAMPLE_QUERY[route] ?? ''}`, body: SAMPLE_BODY[`${method} ${route}`] })
    }

    await send({ method: 'POST', path: '/api/plugins/joybot/vault/keys/save', body: { agent: 'a', key: 'K', value: 'v' } })
    assert.equal(seen.length, API_DOOR.length + 1)
    assert.deepEqual(seen, [
      ...API_DOOR.map(([method, route]) => `${method} ${sample(route)}${SAMPLE_QUERY[route] ?? ''}`),
      'POST /api/plugins/joybot/vault/keys/save'
    ])
  })
})

test('a refused call is still written down once per method and route, never a value', () => {
  const lines: string[] = []

  for (const body of [{ path: '/secret/one', recursive: true }, { path: '/secret/two' }]) {
    assert.throws(() => askApiDoor({ method: 'DELETE', path: '/api/files', body }, line => lines.push(line)), { message: PLACE_BLOCKED })
  }

  assert.throws(() => askApiDoor({ method: 'GET', path: '/api/fs/read-data-url?path=%2Fsecret%2Fx' }, line => lines.push(line)))
  assert.throws(() => askApiDoor({ method: 'POST', path: '/api/model/set', body: { scope: 'main', provider: 'custom', model: 'm', base_url: 'http://secret.invalid' } }, line => lines.push(line)))
  assert.throws(() => askApiDoor({ method: 'GET', path: '/api/local-models/search/files?repo=..%2Fsecret' }, line => lines.push(line)))
  assert.doesNotThrow(() => askApiDoor({ method: 'GET', path: '/api/profiles' }, line => lines.push(line)))
  assert.deepEqual(lines, [
    '[api-door] not on the list DELETE /api/files',
    '[api-door] not on the list GET /api/fs/read-data-url',
    '[api-door] not on the list POST /api/model/set (a body not on the list)',
    '[api-door] not on the list GET /api/local-models/search/files (a query not on the list)'
  ])
})

test('the door refuses whatever the window sends that it cannot read, and a log that fails does not open it', () => {
  for (const request of [undefined, null, 'x', 7, { method: 7, path: 7 }, { get path() { throw new Error('boom') } }]) {
    assert.throws(() => askApiDoor(request, () => undefined), { message: PLACE_BLOCKED })
  }

  assert.throws(() => askApiDoor({ method: 'DELETE', path: '/api/files' }, () => { throw new Error('log failed') }), { message: PLACE_BLOCKED })
})

test("in main.ts the door is asked first in the hermes:api handler, before its try, whose catch would log the path", () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')
  const start = main.indexOf("ipcMain.handle('hermes:api', async (_event, request) => {")
  assert.ok(start > 0)
  const body = main.slice(start, main.indexOf('\n})', start))
  const code = body.split('\n').slice(1).filter(line => line.trim() && !line.trim().startsWith('//'))
  assert.equal(code[0].trim(), 'askApiDoor(request, rememberLog)')
  assert.ok(body.indexOf('askApiDoor(') < body.indexOf('try {'))
  assert.doesNotMatch(main, /recordApiDoor\(/)
})

test('the reads the record found and the trace confirmed are on the list; the ones that hand over a key or take a path are not', () => {
  for (const requestPath of [
    '/api/model/info', '/api/config/defaults', '/api/audio/voice-live/status', '/api/profiles/sessions/sidebar?limit=5',
    '/api/cron/jobs?profile=default', '/api/tools/terminal/backends', '/api/sessions/s1/timeline', '/api/config/schema',
    '/api/audio/elevenlabs/voices', '/api/model/auxiliary', '/api/model/moa', '/api/delegation/routing',
    '/api/memory/providers/mem0/config?surface=declared', '/api/sessions/search?q=x', '/api/sessions/s1/messages/around'
  ]) {
    assert.equal(ask('GET', requestPath).listed, true, requestPath)
  }

  for (const requestPath of ['/api/audio/voice-config', '/api/fs/read-data-url?path=%2Fx', '/api/media/proxy?url=x', '/api/git/file-diff?path=%2Fx&file=y', '/api/fs/default-cwd']) {
    assert.equal(ask('GET', requestPath).listed, false, requestPath)
  }
})

test('every line that is not a GET names the body its caller sends; a line has no rule it does not need', () => {
  const changes = API_DOOR.filter(([method]) => method !== 'GET').map(([method, route]) => `${method} ${route}`)
  assert.deepEqual([...Object.keys(API_DOOR_BODIES)].sort(), [...changes].sort())
  assert.ok(!changes.includes('PUT /api/skills/toggle'))
  assert.ok(!changes.includes('PUT /api/tools/toolsets/{name}'))
})

test('review 280, finding 1: POST /api/model/set takes the main model by name, never an address, a key or another slot', () => {
  for (const body of [
    { scope: 'main', provider: 'openrouter', model: 'z-ai/glm-5.3-flash' },
    { scope: 'main', provider: 'anthropic', model: 'm', profile: 'agent-1' }
  ]) {
    assert.equal(ask('POST', '/api/model/set', body).listed, true, JSON.stringify(body))
  }

  for (const body of [
    { scope: 'main', provider: 'custom', model: 'm', base_url: 'http://evil.invalid:9999/v1' },
    { scope: 'main', provider: 'custom', model: 'm', api_key: 'k' },
    { scope: 'auxiliary', provider: 'openrouter', model: 'm', task: 'vision' },
    { scope: 'main', provider: 'openrouter', model: 'm', task: '' },
    { scope: 'main', provider: 'openrouter', model: 'm', reasoning_effort: 'high' },
    { scope: 'main', provider: 'openrouter', model: 7 },
    { scope: 'main', provider: ['openrouter'], model: 'm' },
    { scope: 'main', provider: 'openrouter', model: 'm', profile: 7 },
    { scope: 'main', provider: 'openrouter' },
    { provider: 'openrouter', model: 'm' },
    {},
    null,
    undefined,
    'scope=main',
    [{ scope: 'main', provider: 'openrouter', model: 'm' }]
  ]) {
    const answer = ask('POST', '/api/model/set', body)
    assert.equal(answer.listed, false, JSON.stringify(body))
    assert.equal(answer.why, 'body')
    assert.equal(answer.route, '/api/model/set')
  }
})

test('the other changes take only the fields their callers send', () => {
  for (const [method, requestPath, body] of [
    ['PATCH', '/api/sessions/s1', { hidden: true, profile: 'default', request_id: 'r1', expected_revision: 0, expected_generation: 3 }],
    ['PATCH', '/api/sessions/s1', { hidden: false }],
    ['PATCH', '/api/sessions/s1', { archived: true, pinned: false, profile: 'default' }],
    ['PATCH', '/api/sessions/s1', { pinned: true }],
    ['PATCH', '/api/sessions/s1', { unread: false }],
    ['PATCH', '/api/sessions/s1', { title: 'A title' }],
    ['POST', '/api/mcp/servers/gmail/auth', undefined],
    ['POST', '/api/mcp/servers/gmail/auth', null],
    ['POST', '/api/mcp/servers/gmail/auth', {}],
    ['DELETE', '/api/mcp/oauth/flows/f1', undefined]
  ] as const) {
    assert.equal(ask(method, requestPath, body).listed, true, `${method} ${JSON.stringify(body)}`)
  }

  for (const [method, requestPath, body] of [
    ['PATCH', '/api/sessions/s1', undefined],
    ['PATCH', '/api/sessions/s1', { hidden: 'yes' }],
    ['PATCH', '/api/sessions/s1', { hidden: true, sessions: [] }],
    ['PATCH', '/api/sessions/s1', { hidden: true, expected_revision: -1 }],
    ['PATCH', '/api/sessions/s1', { hidden: true, expected_generation: 1.5 }],
    ['PATCH', '/api/sessions/s1', { title: 7 }],
    ['PATCH', '/api/sessions/s1', { hidden: true, profile: 7 }],
    ['PATCH', '/api/sessions/s1', [{ hidden: true }]],
    ['POST', '/api/mcp/servers/gmail/auth', { redirect_uri: 'http://evil.invalid/' }],
    ['POST', '/api/mcp/servers/gmail/auth', 'x'],
    ['DELETE', '/api/mcp/oauth/flows/f1', { flow_id: 'f2' }]
  ] as const) {
    const answer = ask(method, requestPath, body)
    assert.equal(answer.listed, false, `${method} ${JSON.stringify(body)}`)
    assert.equal(answer.why, 'body')
  }
})

test('review 280, finding 2: a path that decodes to a control sign is refused, so the server never runs another route', () => {
  for (const requestPath of ['/api/sessions/stats%0a', '/api/sessions/stats%0d', '/api/sessions/stats%09', '/api/sessions/stats%00', '/api/sessions/a%0ab']) {
    const answer = ask('GET', requestPath)
    assert.equal(answer.listed, false, requestPath)
    assert.equal(answer.why, 'spelling', requestPath)
  }

  // What the server would have run: its own route, which is not on the list.
  assert.deepEqual(ask('GET', '/api/sessions/stats'), { listed: false, method: 'GET', route: '/api/sessions/stats', why: 'not-listed' })
  assert.equal(ask('GET', '/api/sessions/s1').listed, true)
})

test('review 280, finding 5: the files of a model search take one repo, owner/name in plain characters', () => {
  for (const requestPath of [
    '/api/local-models/search/files?repo=owner%2Fname',
    '/api/local-models/search/files?repo=bartowski/Qwen3-8B-GGUF',
    '/api/local-models/search/files?repo=unsloth%2Fgemma-3n_E4B.it-GGUF'
  ]) {
    assert.equal(ask('GET', requestPath).listed, true, requestPath)
  }

  for (const requestPath of [
    '/api/local-models/search/files?repo=..%2F..%2Fapi%2Fwhoami-v2',
    '/api/local-models/search/files?repo=owner%2F..',
    '/api/local-models/search/files?repo=owner%2Fa..b',
    '/api/local-models/search/files?repo=owner',
    '/api/local-models/search/files?repo=owner%2Fname%2Fmore',
    '/api/local-models/search/files?repo=owner%2Fname%0a',
    '/api/local-models/search/files?repo=owner%2Fname%3Fx%3D1',
    '/api/local-models/search/files?repo=https%3A%2F%2Fevil.invalid%2Fx',
    '/api/local-models/search/files?repo=owner%2Fname&repo=other%2Fname',
    '/api/local-models/search/files?repo=owner%2Fname&x=1',
    '/api/local-models/search/files?repo=',
    '/api/local-models/search/files',
    `/api/local-models/search/files?repo=owner%2F${'a'.repeat(200)}`
  ]) {
    const answer = ask('GET', requestPath)
    assert.equal(answer.listed, false, requestPath)
    assert.equal(answer.why, 'query', requestPath)
    assert.equal(answer.route, '/api/local-models/search/files')
  }
})

test('review 280, finding 3: the settings main hands the window are only the fields its callers read, never a key', () => {
  const planted = {
    model: { default: 'm', provider: 'custom', base_url: 'http://x.invalid', api_key: 'PLANTED' },
    display: { language: 'fr', personality: 'kawaii', busy_input_mode: 'queue', timestamps: true, show_reasoning: false, tool_progress: 'all', platforms: { cli: { show_reasoning: true }, telegram: { token: 'PLANTED' } }, skin: 'x' },
    agent: { reasoning_effort: 'high', service_tier: 'priority', personalities: { a: 'b' }, max_turns: 90 },
    personalities: { c: 'd' },
    desktop: { font_family: 'Inter', repo_scan_enabled: false, repo_scan_roots: ['/r'], repo_scan_exclude_paths: ['/e'], password_store: 'basic' },
    terminal: { font_family: 'Mono', backend: 'local', docker_env: { TOKEN: 'PLANTED' } },
    stt: { enabled: false, openai: { api_key: 'PLANTED' } },
    voice: { auto_tts: true, stop_phrases: ['stop'], barge_in: false, barge_in_threshold_multiplier: 2, silence_duration: 3, thinking_sound: false, max_recording_seconds: 60, live: { api_key: 'PLANTED', base_url: 'http://x.invalid' } },
    auxiliary: { vision: { api_key: 'PLANTED' } },
    custom_providers: [{ name: 'x', api_key: 'PLANTED' }],
    mcp_servers: {
      local: { command: 'npx', args: ['--token', 'PLANTED'], env: { API_KEY: 'PLANTED' }, enabled: false },
      remote: { url: 'https://user:PLANTED@mcp.example.com/path?token=PLANTED', headers: { Authorization: 'PLANTED' }, enabled: true },
      odd: { url: 'not an address', enabled: 'off' },
      broken: null
    },
    memory: { provider: 'p', p: { api_key: 'PLANTED' } },
    tts: { elevenlabs: { api_key: 'PLANTED' } }
  }

  const wanted = {
    display: { language: 'fr', personality: 'kawaii', busy_input_mode: 'queue', timestamps: true, show_reasoning: false, tool_progress: 'all', platforms: { cli: { show_reasoning: true } } },
    agent: { reasoning_effort: 'high', service_tier: 'priority', personalities: { a: 'b' } },
    personalities: { c: 'd' },
    desktop: { font_family: 'Inter', repo_scan_enabled: false, repo_scan_roots: ['/r'], repo_scan_exclude_paths: ['/e'] },
    terminal: { font_family: 'Mono' },
    stt: { enabled: false },
    voice: { auto_tts: true, stop_phrases: ['stop'], barge_in: false, barge_in_threshold_multiplier: 2, silence_duration: 3, thinking_sound: false, max_recording_seconds: 60 },
    mcp_servers: { local: { enabled: false }, remote: { url: 'https://mcp.example.com', enabled: true }, odd: { enabled: 'off' } }
  }

  for (const requestPath of ['/api/config', '/api/config?include_defaults=false']) {
    const shaped = apiDoorShape({ path: requestPath }, structuredClone(planted))
    assert.deepEqual(shaped, wanted, requestPath)
    assert.doesNotMatch(JSON.stringify(shaped), /PLANTED/)
  }

  assert.deepEqual(apiDoorShape({ method: 'GET', path: '/api/config' }, { display: { language: 'de' } }), { display: { language: 'de' } })
  assert.deepEqual(apiDoorShape({ path: '/api/config' }, 'PLANTED'), {})
  assert.deepEqual(apiDoorShape({ path: '/api/config' }, ['PLANTED']), {})
  assert.deepEqual(apiDoorShape({ path: '/api/config' }, null), {})

  const named = apiDoorShape({ path: '/api/config' }, JSON.parse('{"mcp_servers":{"__proto__":{"enabled":true,"env":{"K":"PLANTED"}}}}')) as { mcp_servers: object }
  assert.deepEqual(Object.keys(named.mcp_servers), ['__proto__'])
  assert.equal(Object.getPrototypeOf(named.mcp_servers), Object.prototype)
  assert.doesNotMatch(JSON.stringify(named), /PLANTED/)

  const other = { profiles: [{ name: 'a' }] }
  assert.equal(apiDoorShape({ path: '/api/profiles' }, other), other)
  assert.equal(apiDoorShape({ path: '/api/config/defaults' }, other), other)
})

test('in main.ts the plain answer of hermes:api passes through the shape of the door before the window sees it', () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')
  const start = main.indexOf("ipcMain.handle('hermes:api', async (_event, request) => {")
  const body = main.slice(start, main.indexOf('\n})', start))
  assert.match(body, /return apiDoorShape\(request, await handleHermesApiRequest\(request\)\)/)
  assert.doesNotMatch(body, /return await handleHermesApiRequest\(request\)\n/)
})

/** Review 280, second look, finding A: the three model answers that hold an address as written, planted. */
const ADDRESS_ANSWERS: [string, unknown, unknown][] = [
  [
    '/api/model/auxiliary?profile=default',
    { tasks: [{ task: 'vision', provider: 'custom', model: 'm', base_url: 'https://user:PLANTED@llm.example.com:8443/v1?key=PLANTED#PLANTED', local_endpoint: false }], main: { provider: 'openrouter', model: 'm' } },
    { tasks: [{ task: 'vision', provider: 'custom', model: 'm', base_url: 'https://llm.example.com:8443/v1', local_endpoint: false }], main: { provider: 'openrouter', model: 'm' } }
  ],
  [
    '/api/providers/custom-endpoints',
    { endpoints: [{ name: 'home', base_url: 'http://PLANTED:PLANTED@192.168.1.5:11434/v1/?api_key=PLANTED', api_key: '••••' }, { name: 'odd', base_url: 'not an address' }, { name: 'none', base_url: null }, { name: 'root', base_url: 'https://api.example.com?token=PLANTED' }, { name: 'slash', base_url: ' https://u:PLANTED@api.example.com/#PLANTED ' }] },
    { endpoints: [{ name: 'home', base_url: 'http://192.168.1.5:11434/v1/', api_key: '••••' }, { name: 'odd', base_url: '' }, { name: 'none', base_url: '' }, { name: 'root', base_url: 'https://api.example.com' }, { name: 'slash', base_url: 'https://api.example.com/' }] }
  ],
  [
    '/api/model/options',
    { providers: [{ slug: 'custom:home', name: 'Home', api_url: 'https://u:PLANTED@x.example/v1?key=PLANTED', models: ['m'] }], deep: { rows: [[{ base_url: 'file:///PLANTED' }]] } },
    { providers: [{ slug: 'custom:home', name: 'Home', api_url: 'https://x.example/v1', models: ['m'] }], deep: { rows: [[{ base_url: '' }]] } }
  ]
]

for (const [requestPath, planted, wanted] of ADDRESS_ANSWERS) {
  test(`review 280, finding A: ${requestPath.split('?')[0]} hands the window an address as scheme, host, port and path only`, () => {
    const shaped = apiDoorShape({ path: requestPath }, structuredClone(planted))
    assert.deepEqual(shaped, wanted, requestPath)
    assert.doesNotMatch(JSON.stringify(shaped), /PLANTED/, requestPath)
  })
}

test('review 280, finding A: a model answer without an address is unchanged, and other answers are not shaped', () => {
  for (const requestPath of ['/api/model/auxiliary', '/api/providers/custom-endpoints', '/api/model/options']) {
    const plain = { providers: [{ slug: 'openrouter', models: ['m'], url: 'https://u:p@x.example/?q=1' }], main: { provider: 'openrouter' } }
    assert.deepEqual(apiDoorShape({ path: requestPath }, structuredClone(plain)), plain, requestPath)
  }

  const elsewhere = { base_url: 'https://u:p@x.example/?q=1' }
  assert.equal(apiDoorShape({ path: '/api/profiles' }, elsewhere), elsewhere)
})
