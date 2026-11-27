// JOYBOT: brief 254. The door key: held for one local engine's exact address, read once through the helper, never
// sent elsewhere, and the renderer never names it.
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, test } from 'vitest'

import {
  configureDoorKeys,
  DOOR_HEADER,
  doorHeaderFor,
  doorRefusalId,
  readDoorKeyWithHelper,
  resetDoorKeys,
  sendWithDoorHeader,
  withDoorHeader,
  withDoorKey
} from './door-key'
import { createLocalGatewayDials } from './local-gateway'
import { applyRemoteRequestHeaders } from './remote-ws-headers'

const ENGINE = 'http://127.0.0.1:47254'
const KEY = 'a1'.repeat(32)
const OTHER_KEY = 'b2'.repeat(32)
const ID = '0123456789abcdef'
const SENTENCE = "Joyfillia's own settings can be changed only from the app."
const made: string[] = []

afterEach(() => {
  resetDoorKeys()

  for (const folder of made.splice(0)) {fs.rmSync(folder, { recursive: true, force: true })}
})

function doorRefused(id = ID) {
  return Object.assign(new Error(`403: ${JSON.stringify({ detail: SENTENCE })}`), { statusCode: 403, doorId: id })
}

async function holdKey(key = KEY, url = `${ENGINE}/api/status`) {
  configureDoorKeys({ read: async () => key })

  return withDoorKey(url, true, async () => { throw doorRefused() }).catch(() => undefined)
}

test('the key goes only to the exact address of the engine whose key was read, never to its main socket', async () => {
  assert.deepEqual(doorHeaderFor(`${ENGINE}/api/status`), {})
  await holdKey()
  assert.deepEqual(doorHeaderFor(`${ENGINE}/api/plugins/joybot/health?x=1`), { [DOOR_HEADER]: KEY })
  assert.deepEqual(doorHeaderFor(`${ENGINE.replace('http', 'ws')}/api/audio/speak-stream`), { [DOOR_HEADER]: KEY })
  assert.deepEqual(doorHeaderFor(`${ENGINE.replace('http', 'ws')}/api/plugins/kanban/events`), { [DOOR_HEADER]: KEY })
  assert.deepEqual(doorHeaderFor(`${ENGINE.replace('http', 'https')}/api/status`), {})
  assert.deepEqual(doorHeaderFor(`${ENGINE.replace('http', 'wss')}/api/audio/speak-stream`), {})
  assert.deepEqual(doorHeaderFor('ws://localhost:47254/api/audio/speak-stream'), {})
  assert.deepEqual(doorHeaderFor(`${ENGINE}/api/ws?native_dial=x`), {})
  assert.deepEqual(doorHeaderFor('http://127.0.0.1:47255/api/status'), {})
  assert.deepEqual(doorHeaderFor('http://localhost:47254/api/status'), {})
  assert.deepEqual(doorHeaderFor('https://engine.example.com/api/status'), {})
  assert.deepEqual(doorHeaderFor('not a url'), {})
})

test('the main socket never carries the key, however its path is written: the engine matches the decoded path', async () => {
  await holdKey()
  const SOCKET = ENGINE.replace('http', 'ws')

  for (const written of ['/api/ws', '/api/ws/', '/api/%77s', '/api/%2577s', '//api/ws', '/api//ws', '/api/./ws', '/api/x/../ws',
    '/api/%2e/ws', '/api/x/%2e%2e/ws', '/API/WS', '/Api/Ws?native_dial=x', '/api%2Fws', '/api/ws/x', '/api\\ws',
    '/api/%252577s', '/api%252Fws', '/api/%77s/%E0', '/api/%E0/../ws']) {
    for (const base of [ENGINE, SOCKET]) {
      assert.deepEqual(doorHeaderFor(`${base}${written}`), {}, `${base}${written}`)
      assert.deepEqual(withDoorHeader(`${base}${written}`, { 'x-joyfillia-door': 'planted' }), {}, `${base}${written}`)
    }
  }

  assert.deepEqual(doorHeaderFor(`${SOCKET}/api/wsx`), { [DOOR_HEADER]: KEY })
  assert.deepEqual(doorHeaderFor(`${ENGINE}/api/sessions/ws`), { [DOOR_HEADER]: KEY })
})

test('a name with a percent sign in its path carries the key: only the main socket, at some depth of decoding, is kept from it', async () => {
  await holdKey()

  for (const named of ['/api/mcp/servers/50%25%20off', '/api/webhooks/100%25', '/api/profiles/%25', '/api/profiles/%25zz',
    '/api/profiles/%2525', '/apps/caf%C3%A9', '/api/profiles/%E0%A4%A', '/api/mcp/servers/a%2Fb']) {
    assert.deepEqual(doorHeaderFor(`${ENGINE}${named}`), { [DOOR_HEADER]: KEY }, named)
  }
})

test('the key is held for its engine\'s own loopback address: the other one, on the same port, gets none', async () => {
  for (const [holder, other] of [[ENGINE, 'http://[::1]:47254'], ['http://[::1]:47254', ENGINE]]) {
    resetDoorKeys()
    await holdKey(KEY, `${holder}/api/status`)
    assert.deepEqual(doorHeaderFor(`${holder}/api/status`), { [DOOR_HEADER]: KEY }, holder)

    for (const url of [`${other}/api/status`, `${other.replace('http', 'ws')}/api/audio/speak-stream`, 'http://localhost:47254/api/status',
      'http://127.0.0.2:47254/api/status', 'http://[::ffff:127.0.0.1]:47254/api/status']) {
      assert.deepEqual(doorHeaderFor(url), {}, url)
      assert.equal(withDoorHeader(url, { Accept: 'a' }), null, url)
    }
  }
})

test('a refusal from an address that is not the engine\'s loopback one, even one called local, reads and holds nothing', async () => {
  for (const url of ['http://localhost:47254/api/status', 'http://engine.example.com:47254/api/status', 'https://127.0.0.1:47254/api/status',
    'http://127.0.0.2:47254/api/status', 'http://127.0.0.1/api/status']) {
    resetDoorKeys()
    let reads = 0
    configureDoorKeys({ read: async () => { reads++

      return KEY } })
    await assert.rejects(withDoorKey(url, true, async () => { throw doorRefused() }), /403/)
    assert.equal(reads, 0, url)
    assert.deepEqual(doorHeaderFor(url), {}, url)
    assert.deepEqual(doorHeaderFor(`${ENGINE}/api/status`), {}, url)
  }
})

test('the request hook, run as main.ts runs it, hands the key on: calls and sockets to the held engine, never the main socket', async () => {
  await holdKey()
  const dials = createLocalGatewayDials()
  const injected = new Map<number, Set<string>>()

  const send = (url: string, requestHeaders: Record<string, string>, resourceType = 'xhr', remote: Record<string, string> = {}) => {
    const sent: Array<{ requestHeaders?: Record<string, string> }> = []
    sendWithDoorHeader({ id: 1, url, requestHeaders, resourceType, webContentsId: 7 }, answer => sent.push(answer), {
      native: seen => dials.headers(seen),
      remote: (seen, callback) => applyRemoteRequestHeaders(seen, callback, () => remote, injected)
    })
    assert.equal(sent.length, 1, url)

    return sent[0]
  }

  const SOCKET = ENGINE.replace('http', 'ws')
  assert.deepEqual(send(`${ENGINE}/api/status`, { Accept: 'a' }), { requestHeaders: { Accept: 'a', [DOOR_HEADER]: KEY } })

  for (const socket of ['/api/audio/speak-stream', '/api/pty', '/api/console', '/api/display/ws']) {
    assert.deepEqual(send(`${SOCKET}${socket}`, { Origin: 'o' }, 'webSocket'), { requestHeaders: { Origin: 'o', [DOOR_HEADER]: KEY } }, socket)
  }

  assert.deepEqual(send(`${SOCKET}/api/ws`, { Origin: 'o', 'x-joyfillia-door': 'planted' }, 'webSocket'), { requestHeaders: { Origin: 'o' } })
  assert.deepEqual(send('ws://[::1]:47254/api/pty', { Origin: 'o' }, 'webSocket'), {})
  assert.deepEqual(send('https://elsewhere.example.com/x', { Accept: 'a', 'x-joyfillia-door': KEY }), { requestHeaders: { Accept: 'a' } })
  // A plugin's socket dialled natively: its grant and the key, from the headers the door left.
  const plugin = dials.preparePlugin(ENGINE, '/api/plugins/kanban/events?board=b', 'grant-1', 7)
  assert.deepEqual(send(plugin, { Origin: 'file://' }, 'webSocket'), { requestHeaders: { [DOOR_HEADER]: KEY, 'X-Hermes-Gateway-Ticket': 'grant-1' } })
  // A remote engine's own headers still win where they apply.
  // JOYBOT: a key still on the request (a redirect hop from the held engine) is taken off before a remote engine's headers go on (review 273).
  assert.deepEqual(send('https://remote.example.com/api/status', { Accept: 'a', 'x-joyfillia-door': KEY }, 'xhr', { Authorization: 'r' }), { requestHeaders: { Accept: 'a', Authorization: 'r' } })
})

test('the request hook puts the key on a voice or plugin socket to the engine whose key is held', async () => {
  await holdKey()
  assert.deepEqual(withDoorHeader(`${ENGINE.replace('http', 'ws')}/api/audio/speak-stream`, { Origin: 'o' }), { Origin: 'o', [DOOR_HEADER]: KEY })
  assert.equal(withDoorHeader('ws://127.0.0.1:47255/api/audio/speak-stream', { Origin: 'o' }), null)
})

test('the request hook takes the key off a redirect to another address and adds it only where it belongs', async () => {
  await holdKey()
  assert.equal(withDoorHeader('https://elsewhere.example.com/x', { Accept: 'a' }), null)
  assert.deepEqual(withDoorHeader('https://elsewhere.example.com/x', { Accept: 'a', 'x-joyfillia-door': KEY }), { Accept: 'a' })
  assert.deepEqual(withDoorHeader(`${ENGINE}/api/ws`, { 'X-JOYFILLIA-DOOR': 'planted' }), {})
  assert.deepEqual(withDoorHeader(`${ENGINE}/api/sessions`, { 'x-joyfillia-door': 'planted', Accept: 'a' }), { Accept: 'a', [DOOR_HEADER]: KEY })
})

test('only the door\'s own refusal naming a well-formed id is taken for one', () => {
  const body = JSON.stringify({ detail: SENTENCE })
  assert.equal(doorRefusalId(403, { 'x-joyfillia-door-id': ID }, body), ID)
  assert.equal(doorRefusalId(403, { 'x-joyfillia-door-id': ID }, JSON.stringify({ detail: 'A route said no.' })), null)
  assert.equal(doorRefusalId(500, { 'x-joyfillia-door-id': ID }, body), null)
  assert.equal(doorRefusalId(403, { 'x-joyfillia-door-id': '../../x' }, body), null)
  assert.equal(doorRefusalId(403, { 'x-joyfillia-door-id': ID.toUpperCase() }, body), null)
  assert.equal(doorRefusalId(403, {}, body), null)
  assert.equal(doorRefusalId(403, { 'x-joyfillia-door-id': ID }, 'not json'), null)
})

test('a refusal with no id writes its reason word to the log, never anything sent', () => {
  const lines: string[] = []
  configureDoorKeys({ read: async () => null, log: line => lines.push(line) })
  assert.equal(doorRefusalId(403, { 'x-joyfillia-door-reason': 'unkept' }, JSON.stringify({ detail: SENTENCE })), null)
  assert.equal(doorRefusalId(403, { 'x-joyfillia-door-reason': 'Bad <words>' }, JSON.stringify({ detail: SENTENCE })), null)
  assert.deepEqual(lines, ['[door] the engine refused the app and keeps no key for it (unkept)'])
})

test('a call the door refused is repeated once after the key is read, and a second refusal is the failure', async () => {
  const reads: Array<[string, number]> = []
  configureDoorKeys({ read: async (id, port) => { reads.push([id, port]);

 return KEY } })
  let calls = 0

  const answer = await withDoorKey(`${ENGINE}/api/status`, true, async () => {
    calls++

    if (calls === 1) {throw doorRefused()}

    return 'ok'
  })

  assert.equal(answer, 'ok')
  assert.deepEqual(reads, [[ID, 47254]])
  assert.equal(calls, 2)

  calls = 0
  await assert.rejects(withDoorKey(`${ENGINE}/api/status`, true, async () => { calls++; throw doorRefused() }), /403/)
  assert.equal(calls, 1) // the same key read again: no repeat
})

test('a refusal while holding a key reads the new id once, then gives up', async () => {
  await holdKey()
  configureDoorKeys({ read: async () => OTHER_KEY })
  let calls = 0
  await assert.rejects(withDoorKey(`${ENGINE}/api/status`, true, async () => { calls++; throw doorRefused('fedcba9876543210') }), /403/)
  assert.equal(calls, 2)
  assert.deepEqual(doorHeaderFor(`${ENGINE}/api/status`), { [DOOR_HEADER]: OTHER_KEY })
})

test('a remote engine, a helper that gives nothing and a malformed key never lead to a key or a repeat', async () => {
  for (const [local, given] of [[false, KEY], [true, null], [true, 'short'], [true, KEY.toUpperCase()]] as const) {
    resetDoorKeys()
    let reads = 0
    configureDoorKeys({ read: async () => { reads++;

 return given } })
    let calls = 0
    await assert.rejects(withDoorKey(`${ENGINE}/api/status`, local, async () => { calls++; throw doorRefused() }), /403/)
    assert.equal(calls, 1)
    assert.equal(reads, local ? 1 : 0)
    assert.deepEqual(doorHeaderFor(`${ENGINE}/api/status`), {})
  }
})

test('refusals that arrive together share one read of the helper', async () => {
  let reads = 0
  configureDoorKeys({ read: async () => { reads++; await new Promise(resolve => setTimeout(resolve, 20));

 return KEY } })
  let first = true

  const call = () => withDoorKey(`${ENGINE}/api/status`, true, async () => {
    if (doorHeaderFor(`${ENGINE}/api/status`)[DOOR_HEADER] === KEY) {return 'ok'}
    first = false
    throw doorRefused()
  })

  assert.deepEqual(await Promise.all([call(), call(), call()]), ['ok', 'ok', 'ok'])
  assert.equal(first, false)
  assert.equal(reads, 1)
})

function python(): string | null {
  for (const candidate of [process.env.__HERMES_TEST_PYTHON, 'python']) {
    if (candidate && spawnSync(candidate, ['-c', 'pass']).status === 0) {return candidate}
  }

  return null
}

const PYTHON = python()

test.skipIf(!PYTHON)('the helper is run isolated, in the folder given, with the id and the port on its standard input only', async () => {
  const data = fs.mkdtempSync(path.join(os.tmpdir(), 'door-key-test-'))
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), 'door-key-cwd-'))
  made.push(data, cwd)
  fs.mkdirSync(path.join(data, 'plugins', 'joybot'), { recursive: true })
  // A stand-in helper: it answers with a key only when it was started as the app must start it.
  fs.writeFileSync(path.join(data, 'plugins', 'joybot', 'door.py'), [
    'import json, os, sys',
    'asked = json.loads(sys.stdin.readline())',
    'checks = [sys.flags.isolated == 1, sys.argv[1:] == [], os.path.samefile(os.getcwd(), ' + JSON.stringify(cwd) + '),',
    // Node (libuv) gives every child on Windows these names of the computer's own, and Python off Windows adds LC_CTYPE
    // to its own (its locale coercion); nothing of the app's goes with them.
    '          set(k.upper() for k in os.environ) <= {"SYSTEMROOT", "HOMEDRIVE", "HOMEPATH", "LOGONSERVER", "PATH", "SYSTEMDRIVE", "TEMP", "USERDOMAIN", "USERNAME", "USERPROFILE", "WINDIR", "LC_CTYPE"},',
    '          "JOYFILLIA_DOOR_TEST_MARK" not in os.environ, asked == {"data_folder": ' + JSON.stringify(data) + ', "id": "' + ID + '", "port": 47254}]',
    'print(json.dumps({"key": "' + KEY + '"} if all(checks) else {"refused": "checks"}), flush=True)'
  ].join('\n'))

  process.env.JOYFILLIA_DOOR_TEST_MARK = '1'
  const key = await readDoorKeyWithHelper({ python: PYTHON!, dataFolder: data, cwd, id: ID, port: 47254 }).finally(() => { delete process.env.JOYFILLIA_DOOR_TEST_MARK })

  assert.equal(key === KEY, true)
})

test.skipIf(!PYTHON)('a helper that answers with something other than a key gives none, and its word goes to the log', async () => {
  const data = fs.mkdtempSync(path.join(os.tmpdir(), 'door-key-test-'))
  made.push(data)
  fs.mkdirSync(path.join(data, 'plugins', 'joybot'), { recursive: true })
  const lines: string[] = []
  configureDoorKeys({ read: async () => null, log: line => lines.push(line) })

  for (const answer of ['{"refused": "listener"}', '{"key": "not-a-key"}', 'garbage', '']) {
    fs.writeFileSync(path.join(data, 'plugins', 'joybot', 'door.py'), `import sys\nsys.stdin.readline()\nprint(${JSON.stringify(answer)})\n`)
    assert.equal(await readDoorKeyWithHelper({ python: PYTHON!, dataFolder: data, cwd: data, id: ID, port: 47254 }), null)
  }

  assert.deepEqual(lines, ["[door] the engine's key was not given (listener)"])
})

test.skipIf(!PYTHON)('the helper\'s error output goes nowhere: not a pipe the app leaves unread, not the app\'s own', async () => {
  const data = fs.mkdtempSync(path.join(os.tmpdir(), 'door-key-test-'))
  made.push(data)
  fs.mkdirSync(path.join(data, 'plugins', 'joybot'), { recursive: true })
  // Much more than a pipe holds, before the answer: an unread pipe would stall it until the read gives up.
  fs.writeFileSync(path.join(data, 'plugins', 'joybot', 'door.py'), [
    'import json, os, stat, sys',
    'sys.stdin.readline()',
    // The null device itself: on Windows NUL is a character device (a pipe or a file is not); elsewhere the same file as
    // os.devnull (Node's pipes there are sockets, so "not a pipe" alone would let the app's own error output pass).
    'st = os.fstat(2)',
    'nowhere = stat.S_ISCHR(st.st_mode) if os.name == "nt" else os.path.samestat(st, os.stat(os.devnull))',
    'os.write(2, b"x" * (1 << 20))',
    'print(json.dumps({"key": "' + KEY + '"} if nowhere else {"refused": "stderr"}), flush=True)'
  ].join('\n'))

  assert.equal(await readDoorKeyWithHelper({ python: PYTHON!, dataFolder: data, cwd: data, id: ID, port: 47254 }) === KEY, true)
}, 30_000)

test('main.ts and local-gateway.ts wire the door: the repeat, the refusal\'s id, the request hook and the helper', () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')
  const gateway = fs.readFileSync(path.join(__dirname, 'local-gateway.ts'), 'utf8')
  const fetchJson = main.slice(main.indexOf('function fetchJson('), main.indexOf('function fetchJsonOnce('))

  assert.match(fetchJson, /return withDoorKey\(url, Boolean\(options\.gatewayDescriptor\), \(\) => fetchJsonOnce\(url, token, options\)\)/)
  assert.match(main, /reject\(Object\.assign\(httpStatusError\([^)]*\), \{ doorId: doorRefusalId\(res\.statusCode, res\.headers, text\) \}\)\)/)
  const hook = main.slice(main.indexOf('sess.webRequest.onBeforeSendHeaders('), main.indexOf('const forgetInjected'))
  // What the hook does is run in the test above (`sendWithDoorHeader`); here, that main.ts hands it the real parts.
  assert.match(hook, /sendWithDoorHeader\(details, callback, \{\s*native: seen => localGatewayDials\.headers\(seen\),\s*remote: \(seen, answer\) => applyRemoteRequestHeaders\(seen, answer, headersForRemoteRequest, injectedByRequest\)\s*\}\)/)
  const wired = main.slice(main.indexOf('configureDoorKeys({'))
  assert.match(wired.slice(0, 600), /readDoorKeyWithHelper\(\{ python: command, dataFolder: HERMES_HOME, cwd: engineClientFolder\.get\(appResourcesFolder\), id, port \}\)/)
  assert.match(wired.slice(0, 600), /log: rememberLog/)
  assert.match(gateway, /'X-Hermes-Gateway-Ticket': [^\n]*\.\.\.doorHeaderFor\(url\) \}/)
})

test('the renderer never names the door\'s key', () => {
  const found: string[] = []

  const walk = (folder: string) => {
    for (const entry of fs.readdirSync(folder, { withFileTypes: true })) {
      const place = path.join(folder, entry.name)

      if (entry.isDirectory()) {
        if (entry.name !== 'node_modules') {walk(place)}
      } else if (/\.(ts|tsx|js|mjs)$/.test(entry.name) && /joyfillia-door/i.test(fs.readFileSync(place, 'utf8'))) {
        found.push(place)
      }
    }
  }

  walk(path.join(__dirname, '..', 'src'))
  assert.deepEqual(found, [])
})
