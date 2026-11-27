// JOYBOT: `hermes:openExternal` with a local path never hands a program or a script to the system to open (brief 261,
// from brief 259 part 5). Opened that way it runs at the app's own level; a command at Low may write one into a
// Workspace, and a driven window could then ask the app to open it. Web addresses and other local files are unchanged.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { pathToFileURL } from 'node:url'

import { test } from 'vitest'

import { type ExternalOpenDeps, openExternalUrl } from './external-open'
import { isProgramOrScriptName } from './hardening'

function makeDeps() {
  const calls = { opened: [] as string[], fileOpened: [] as string[], localOpened: [] as string[], logged: [] as string[] }

  const deps: ExternalOpenDeps = {
    isWsl: false,
    spawn: () => {
      throw new Error('not used')
    },
    openExternal: async url => {
      calls.opened.push(url)
    },
    openFile: async raw => {
      calls.fileOpened.push(raw)
    },
    openLocalPath: async raw => {
      calls.localOpened.push(raw)

      return true
    },
    notifyFailure: () => undefined,
    log: line => calls.logged.push(line)
  }

  return { calls, deps }
}

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-open-programs-'))

function file(name: string) {
  const at = path.join(scratch, name)
  fs.writeFileSync(at, 'x')

  return at
}

test('a program or a script by its extension is refused, in any case, with trailing dots, spaces or a stream', async () => {
  for (const name of ['run.cmd', 'RUN.BAT', 'setup.exe', 'go.ps1', 'x.vbs', 'x.js', 'x.hta', 'x.msi', 'x.lnk', 'x.url', 'x.sh', 'x.py', 'x.jar', 'x.scr', 'x.reg']) {
    const { calls, deps } = makeDeps()
    const at = file(name)

    assert.deepEqual(await openExternalUrl(at, deps), { ok: false, reason: 'invalid' }, name)
    assert.deepEqual(calls.localOpened, [], name)
  }

  for (const spelling of ['run.cmd.', 'run.cmd ', 'run.cmd. .', 'run.cmd::$DATA', 'RUN.Cmd']) {
    const { calls, deps } = makeDeps()

    assert.deepEqual(await openExternalUrl(path.join(scratch, spelling), deps), { ok: false, reason: 'invalid' }, spelling)
    assert.deepEqual(calls.localOpened, [], spelling)
  }
})

test('a link whose name looks harmless but leads to a program is refused', async () => {
  const target = file('payload.cmd')
  const link = path.join(scratch, 'notes.txt')
  fs.symlinkSync(target, link)
  const { calls, deps } = makeDeps()

  assert.deepEqual(await openExternalUrl(link, deps), { ok: false, reason: 'invalid' })
  assert.deepEqual(calls.localOpened, [])
})

test('a link that cannot be followed is refused', async () => {
  const link = path.join(scratch, 'dangling.txt')
  fs.symlinkSync(path.join(scratch, 'loop.txt'), link)
  fs.symlinkSync(link, path.join(scratch, 'loop.txt'))
  const { calls, deps } = makeDeps()

  assert.deepEqual(await openExternalUrl(link, deps), { ok: false, reason: 'invalid' })
  assert.deepEqual(calls.localOpened, [])
})

test('a file: address is judged as the path it names', async () => {
  const program = pathToFileURL(file('other.cmd')).href
  const plain = pathToFileURL(file('plain-for-url.txt')).href
  const { calls, deps } = makeDeps()

  assert.deepEqual(await openExternalUrl(program, deps), { ok: false, reason: 'invalid' })
  assert.deepEqual(calls.fileOpened, [])

  assert.deepEqual(await openExternalUrl(plain, deps), { ok: true })
  assert.deepEqual(calls.fileOpened, [plain])
})

test('other local files and web addresses open as before', async () => {
  const { calls, deps } = makeDeps()
  const plain = file('report.pdf')

  assert.deepEqual(await openExternalUrl(plain, deps), { ok: true })
  assert.deepEqual(calls.localOpened, [plain])

  // A missing file goes on to the opener, which says "File not found" as before.
  const missing = path.join(scratch, 'not-here.docx')
  assert.deepEqual(await openExternalUrl(missing, deps), { ok: true })
  assert.deepEqual(calls.localOpened, [plain, missing])

  assert.deepEqual(await openExternalUrl('https://example.com/setup.exe', deps), { ok: true })
  assert.deepEqual(calls.opened, ['https://example.com/setup.exe'])
})

test('the name rule on its own', () => {
  assert.equal(isProgramOrScriptName('C:\\Users\\o\\Work\\RUN.CMD'), true)
  assert.equal(isProgramOrScriptName('/w/a.txt:hidden.exe'), true)
  assert.equal(isProgramOrScriptName('/w/settings.settingcontent-ms'), true)
  assert.equal(isProgramOrScriptName('/w/report.pdf'), false)
  assert.equal(isProgramOrScriptName('/w/README'), false)
})
