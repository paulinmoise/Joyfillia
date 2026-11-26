// JOYBOT: brief 223. The engine's short clients start in an empty, closed folder of their own, replaced when it is not.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, test } from 'vitest'

import { createEngineClientFolder, ENGINE_CLIENT_FOLDER_PREFIX, type EngineClientFolderSystem } from './engine-client-folder'

const made: string[] = []
const POSIX = process.platform !== 'win32' && process.getuid?.() !== 0

function tempRoot(): string {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'engine-client-folder-test-'))
  made.push(root)

  return root
}

function host(root: string, extra: Partial<EngineClientFolderSystem> = {}): EngineClientFolderSystem {
  return { tmp: () => root, platform: process.platform, systemRoot: () => 'C:\\Windows', run: () => undefined, ...extra }
}

function open(folder: string): void {
  fs.chmodSync(folder, 0o700)
}

afterEach(() => {
  for (const root of made.splice(0)) {
    for (const entry of fs.readdirSync(root)) {
      try {
        open(path.join(root, entry))
      } catch {
        // a link, or gone
      }
    }

    fs.rmSync(root, { recursive: true, force: true })
  }
})

test('the client folder is new, random, empty and closed, and the same one while it stays so', () => {
  const root = tempRoot()
  const folder = createEngineClientFolder(undefined, host(root))
  const first = folder.get(() => '/home/person')

  assert.equal(path.dirname(first), root)
  assert.ok(path.basename(first).startsWith(ENGINE_CLIENT_FOLDER_PREFIX) && path.basename(first).length > ENGINE_CLIENT_FOLDER_PREFIX.length)
  assert.deepEqual(fs.readdirSync(first), [])

  if (process.platform !== 'win32') {
    assert.equal(fs.statSync(first).mode & 0o222, 0)
  }

  assert.equal(folder.get(() => '/home/person'), first)
})

test.skipIf(!POSIX)('the same user cannot write into it', () => {
  const root = tempRoot()
  const first = createEngineClientFolder(undefined, host(root)).get(() => '/home/person')

  assert.throws(() => fs.writeFileSync(path.join(first, 'uuid.py'), 'x'))
  assert.deepEqual(fs.readdirSync(first), [])
})

test.skipIf(process.platform === 'win32')('a folder that holds a file, was opened, or became a link is replaced, never reused', () => {
  const root = tempRoot()
  const logged: string[] = []
  const folder = createEngineClientFolder(message => logged.push(message), host(root))
  const first = folder.get(() => '/home/person')

  open(first)
  fs.writeFileSync(path.join(first, 'uuid.py'), 'x')
  const second = folder.get(() => '/home/person')

  assert.notEqual(second, first)
  assert.deepEqual(fs.readdirSync(second), [])

  open(second) // opened but still empty
  const third = folder.get(() => '/home/person')

  assert.notEqual(third, second)

  const elsewhere = fs.mkdtempSync(path.join(root, 'elsewhere-'))

  fs.chmodSync(elsewhere, 0o500)
  fs.rmdirSync(third)
  fs.symlinkSync(elsewhere, third)
  const fourth = folder.get(() => '/home/person')

  assert.ok(![first, second, third, elsewhere].includes(fourth))
  assert.equal(logged.length, 3)
})

test('on Windows it is closed by icacls at its full path, with a deny entry for everyone on adding anything', () => {
  const root = tempRoot()
  const ran: Array<[string, string[]]> = []
  const folder = createEngineClientFolder(undefined, host(root, { platform: 'win32', systemRoot: () => 'D:\\Win', run: (program, args) => ran.push([program, args]) }))
  const first = folder.get(() => '/home/person')

  assert.deepEqual(ran, [['D:\\Win\\System32\\icacls.exe', [first, '/deny', '*S-1-1-0:(WD,AD)']]])
})

test('when the folder cannot be closed the client starts where it started before, and no folder is left', () => {
  const root = tempRoot()
  const logged: string[] = []

  const folder = createEngineClientFolder(message => logged.push(message), host(root, {
    platform: 'win32',
    run: () => {
      throw new Error('icacls failed')
    }
  }))

  assert.equal(folder.get(() => '/home/person'), '/home/person')
  assert.deepEqual(fs.readdirSync(root), [])
  assert.equal(logged.length, 1)
})

test('when no folder can be made the client starts where it started before, and the path is not logged', () => {
  const logged: string[] = []
  const folder = createEngineClientFolder(message => logged.push(message), host(path.join(tempRoot(), 'missing', 'deeper')))

  assert.equal(folder.get(() => '/home/person'), '/home/person')
  assert.equal(logged.length, 1)
  assert.doesNotMatch(logged[0], /missing/)
})

test('at quit an empty folder is removed', () => {
  const root = tempRoot()
  const folder = createEngineClientFolder(undefined, host(root))
  const first = folder.get(() => '/home/person')

  folder.remove()
  assert.equal(fs.existsSync(first), false)
})

test('every engine client main.ts starts outside a session stands in the empty folder', () => {
  const source = fs.readFileSync(new URL('./main.ts', import.meta.url), 'utf8')
  const calls = source.split('runGatewayEnsure(').slice(1)

  // The three gateway starts: a profile's, the restart, the primary's.
  assert.equal(calls.length, 3)

  for (const call of calls) {
    assert.match(call.split('\n').slice(1, 3).join('\n'), /engineClientFolder\.get\(resolveHermesCwd\)/)
  }

  // The browser's sign-in export.
  assert.match(source, /runSigninExport\([^\n]*'export-signins'[^\n]*\), engineClientFolder\.get\(resolveHermesCwd\), HERMES_HOME/)
  assert.match(source, /app\.on\('will-quit', \(\) => \{[^}]*engineClientFolder\.remove\(\)/)
})
