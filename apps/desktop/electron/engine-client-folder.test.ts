// JOYBOT: brief 223. The engine's short clients start in an empty, closed folder of their own, replaced when it is not.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterAll, afterEach, test } from 'vitest'

import {
  createEngineClientFolder,
  ENGINE_CLIENT_FOLDER_PREFIX,
  type EngineClientFolderSystem,
  EngineClientFolderUnavailable
} from './engine-client-folder'

const made: string[] = []
const POSIX = process.platform !== 'win32' && process.getuid?.() !== 0

function tempRoot(): string {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'engine-client-folder-test-'))
  made.push(root)

  return root
}

const WINDOWS = process.platform === 'win32'
const ICACLS = path.win32.join(process.env.SystemRoot || 'C:\\Windows', 'System32', 'icacls.exe')

// On Windows itself a mode closes nothing, so the tests run the real icacls there: the deny entry is what is tested.
function realIcacls(args: string[]): void {
  execFileSync(ICACLS, args, { stdio: 'ignore', windowsHide: true, timeout: 60_000 })
}

function host(root: string, extra: Partial<EngineClientFolderSystem> = {}): EngineClientFolderSystem {
  return {
    tmp: () => root,
    platform: process.platform,
    systemRoot: () => process.env.SystemRoot || 'C:\\Windows',
    run: WINDOWS ? (_program, args) => realIcacls(args) : () => undefined,
    ...extra
  }
}

// The app's own install folder's resources, as the fallback: read-only here as on an installed app.
let appResources = ''

function appFolder(): string {
  if (!appResources) {
    appResources = fs.mkdtempSync(path.join(os.tmpdir(), 'engine-client-folder-app-'))
    fs.chmodSync(appResources, 0o500)
  }

  return appResources
}

function open(folder: string): void {
  if (WINDOWS) {
    realIcacls([folder, '/remove:d', '*S-1-1-0'])

    return
  }

  fs.chmodSync(folder, 0o700)
}

afterAll(() => {
  if (appResources) {
    open(appResources)
    fs.rmSync(appResources, { recursive: true, force: true })
  }
})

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
  const first = folder.get(appFolder)

  assert.equal(path.dirname(first), root)
  assert.ok(path.basename(first).startsWith(ENGINE_CLIENT_FOLDER_PREFIX) && path.basename(first).length > ENGINE_CLIENT_FOLDER_PREFIX.length)
  assert.deepEqual(fs.readdirSync(first), [])

  if (process.platform !== 'win32') {
    assert.equal(fs.statSync(first).mode & 0o222, 0)
  }

  assert.equal(folder.get(appFolder), first)
})

test.skipIf(!POSIX && !WINDOWS)('the same user cannot write into it', () => {
  const root = tempRoot()
  const first = createEngineClientFolder(undefined, host(root)).get(appFolder)

  assert.throws(() => fs.writeFileSync(path.join(first, 'uuid.py'), 'x'))
  assert.deepEqual(fs.readdirSync(first), [])
})

test.skipIf(process.platform === 'win32')('a folder that holds a file, was opened, or became a link is replaced, never reused', () => {
  const root = tempRoot()
  const logged: string[] = []
  const folder = createEngineClientFolder(message => logged.push(message), host(root))
  const first = folder.get(appFolder)

  open(first)
  fs.writeFileSync(path.join(first, 'uuid.py'), 'x')
  const second = folder.get(appFolder)

  assert.notEqual(second, first)
  assert.deepEqual(fs.readdirSync(second), [])

  open(second) // opened but still empty
  const third = folder.get(appFolder)

  assert.notEqual(third, second)

  const elsewhere = fs.mkdtempSync(path.join(root, 'elsewhere-'))

  fs.chmodSync(elsewhere, 0o500)
  fs.rmdirSync(third)
  fs.symlinkSync(elsewhere, third)
  const fourth = folder.get(appFolder)

  assert.ok(![first, second, third, elsewhere].includes(fourth))
  assert.equal(logged.length, 3)
})

test('on Windows it is closed by icacls at its full path, with a deny entry for everyone on adding anything', () => {
  const root = tempRoot()
  const ran: Array<[string, string[]]> = []

  const folder = createEngineClientFolder(undefined, host(root, {
    platform: 'win32',
    systemRoot: () => 'D:\\Win',
    run: (program, args) => {
      ran.push([program, args])

      if (WINDOWS) {
        realIcacls(args) // the real deny entry, so the read-back at each use finds it closed
      } else {
        fs.chmodSync(args[0], 0o500) // what the deny entry does, so the read-back at each use finds it closed
      }
    }
  }))

  const first = folder.get(appFolder)

  assert.deepEqual(ran, [['D:\\Win\\System32\\icacls.exe', [first, '/deny', '*S-1-1-0:(WD,AD)']]])
  assert.equal(folder.get(appFolder), first)
})

test.skipIf(!POSIX && !WINDOWS)('on Windows too, a folder whose closing was lifted is found open at its next use and replaced', () => {
  const root = tempRoot()
  const folder = createEngineClientFolder(undefined, host(root, { platform: 'win32', run: (_program, args) => (WINDOWS ? realIcacls(args) : fs.chmodSync(args[0], 0o500)) }))
  const first = folder.get(appFolder)

  open(first) // `icacls … /remove:d` by an ordinary program of the same user
  const second = folder.get(appFolder)

  assert.notEqual(second, first)
  assert.deepEqual(fs.readdirSync(first), []) // the read-back left nothing behind
})

test.skipIf(!POSIX)('when no closed folder can be made the client starts in the app\'s own read-only folder, logged', () => {
  const root = tempRoot()
  const resources = fs.mkdtempSync(path.join(root, 'resources-'))

  fs.chmodSync(resources, 0o500)
  const logged: string[] = []
  const folder = createEngineClientFolder(message => logged.push(message), host(root, { platform: 'win32', run: () => undefined }))

  assert.equal(folder.get(() => resources), resources)
  assert.deepEqual(fs.readdirSync(root).filter(name => name.startsWith(ENGINE_CLIENT_FOLDER_PREFIX)), [])
  assert.equal(logged.length, 1)
  assert.doesNotMatch(logged[0], new RegExp(root.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')))
})

test('when not even the app\'s own folder is safe the command is not started, and that is logged', () => {
  const root = tempRoot()
  const writable = fs.mkdtempSync(path.join(root, 'resources-'))
  const logged: string[] = []
  const folder = createEngineClientFolder(message => logged.push(message), host(path.join(root, 'missing', 'deeper')))

  assert.throws(() => folder.get(() => writable), EngineClientFolderUnavailable)
  assert.deepEqual(fs.readdirSync(writable), []) // the read-back left nothing behind
  assert.equal(logged.length, 2)
})

test('at quit an empty folder is removed', () => {
  const root = tempRoot()
  const folder = createEngineClientFolder(undefined, host(root))
  const first = folder.get(appFolder)

  folder.remove()
  assert.equal(fs.existsSync(first), false)
})

test('every engine client main.ts starts outside a session stands in the empty folder', () => {
  const source = fs.readFileSync(new URL('./main.ts', import.meta.url), 'utf8')
  const calls = source.split('runGatewayEnsure(').slice(1)

  // The three gateway starts: a profile's, the restart, the primary's.
  assert.equal(calls.length, 3)

  for (const call of calls) {
    assert.match(call.split('\n').slice(1, 3).join('\n'), /engineClientFolder\.get\(appResourcesFolder\)/)
  }

  // The browser's sign-in export.
  assert.match(source, /runSigninExport\([^\n]*'export-signins'[^\n]*\), engineClientFolder\.get\(appResourcesFolder\), HERMES_HOME/)
  // The fallback is the app's own read-only folder, never the person's; failures go to desktop.log.
  assert.match(source, /function appResourcesFolder\(\): string \{\s*return process\.resourcesPath\s*\}/)
  assert.match(source, /const engineClientFolder = createEngineClientFolder\(rememberLog\)/)
  assert.doesNotMatch(source, /engineClientFolder\.get\(resolveHermesCwd\)/)
  assert.match(source, /app\.on\('will-quit', \(\) => \{[^}]*engineClientFolder\.remove\(\)/)
})
