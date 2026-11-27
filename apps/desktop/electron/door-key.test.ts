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
  withDoorHeader,
  withDoorKey
} from './door-key'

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
  assert.deepEqual(doorHeaderFor(`${ENGINE.replace('http', 'ws')}/api/audio/speak-stream`), {})
  assert.deepEqual(doorHeaderFor(`${ENGINE}/api/ws?native_dial=x`), {})
  assert.deepEqual(doorHeaderFor('http://127.0.0.1:47255/api/status'), {})
  assert.deepEqual(doorHeaderFor('http://localhost:47254/api/status'), {})
  assert.deepEqual(doorHeaderFor('https://engine.example.com/api/status'), {})
  assert.deepEqual(doorHeaderFor('not a url'), {})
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
    // Node (libuv) gives every child on Windows these names of the computer's own; nothing of the app's goes with them.
    '          set(k.upper() for k in os.environ) <= {"SYSTEMROOT", "HOMEDRIVE", "HOMEPATH", "LOGONSERVER", "PATH", "SYSTEMDRIVE", "TEMP", "USERDOMAIN", "USERNAME", "USERPROFILE", "WINDIR"},',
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
