// JOYBOT: brief 223. The engine's `gateway ensure` and `gateway restart` clients start in an empty folder of their own.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, test } from 'vitest'

import { createEngineClientFolder, ENGINE_CLIENT_FOLDER_PREFIX } from './engine-client-folder'

const made: string[] = []

function tempRoot(): string {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'engine-client-folder-test-'))
  made.push(root)

  return root
}

afterEach(() => {
  for (const root of made.splice(0)) {
    fs.rmSync(root, { recursive: true, force: true })
  }
})

test('the client folder is a new empty folder in the temp folder, the same one for the whole app run', () => {
  const root = tempRoot()
  const folder = createEngineClientFolder(() => root)
  const first = folder.get(() => '/home/person')

  assert.equal(path.dirname(first), root)
  assert.ok(path.basename(first).startsWith(ENGINE_CLIENT_FOLDER_PREFIX))
  assert.deepEqual(fs.readdirSync(first), [])
  assert.equal(folder.get(() => '/home/person'), first)
})

test('at quit an empty folder is removed, and one that holds a file is left', () => {
  const root = tempRoot()
  const folder = createEngineClientFolder(() => root)
  const empty = folder.get(() => '/home/person')

  folder.remove()
  assert.equal(fs.existsSync(empty), false)

  const full = folder.get(() => '/home/person')

  assert.notEqual(full, empty)
  fs.writeFileSync(path.join(full, 'x'), 'x')
  folder.remove()
  assert.equal(fs.existsSync(path.join(full, 'x')), true)
})

test('when no folder can be made the client starts where it started before, and the reason is logged', () => {
  const logged: string[] = []
  const folder = createEngineClientFolder(() => path.join(tempRoot(), 'missing', 'deeper'), message => logged.push(message))

  assert.equal(folder.get(() => '/home/person'), '/home/person')
  assert.equal(logged.length, 1)
  assert.doesNotMatch(logged[0], /missing/) // the path is not written to the log
})

test('every `gateway ensure` and `gateway restart` client main.ts starts stands in the empty folder', () => {
  const source = fs.readFileSync(new URL('./main.ts', import.meta.url), 'utf8')
  const calls = source.split('runGatewayEnsure(').slice(1)

  // The three starts: a profile's, the restart, the primary's.
  assert.equal(calls.length, 3)

  for (const call of calls) {
    const cwd = call.split('\n').slice(1, 3).join('\n')

    assert.match(cwd, /engineClientFolder\.get\(resolveHermesCwd\)/)
  }

  assert.match(source, /app\.on\('will-quit', \(\) => \{[^}]*engineClientFolder\.remove\(\)/)
})
