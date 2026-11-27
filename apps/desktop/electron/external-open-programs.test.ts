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
import { isProgramOrScriptName, openVerdict, refusesToOpen } from './hardening'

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

// The file system as `refusesToOpen` sees it, so a Windows share and each way of failing to follow a path can be shown
// on any computer. `followed` records every path the check tried to follow.
function fakeFs(realpath: (p: string) => string, lstat: (p: string) => { isSymbolicLink: () => boolean }) {
  const followed: string[] = []

  return {
    followed,
    fs: {
      realpathSync: {
        native: (p: string) => {
          followed.push(p)

          return realpath(p)
        }
      },
      lstatSync: (p: string) => {
        followed.push(p)

        return lstat(p)
      }
    }
  }
}

const fails = (code: string) => () => {
  throw Object.assign(new Error(code), { code })
}

const plainFile = () => ({ isSymbolicLink: () => false })
const aLink = () => ({ isSymbolicLink: () => true })

test('a path on a Windows share is judged by its name and never followed, so the check does not wait on the network', () => {
  const { followed, fs } = fakeFs(fails('UNKNOWN'), fails('UNKNOWN'))

  for (const share of ['\\\\server\\share\\a.md', '//server/share/a.md']) {
    assert.equal(refusesToOpen(share, { platform: 'win32', fs }), false, share)
  }

  for (const share of ['\\\\server\\share\\run.cmd', '//server/share/RUN.CMD.']) {
    assert.equal(refusesToOpen(share, { platform: 'win32', fs }), true, share)
  }

  assert.deepEqual(followed, [])
})

test('a local path that cannot be followed for another reason goes on to the opener, judged by its name', () => {
  for (const code of ['EACCES', 'EPERM', 'UNKNOWN', 'EIO', 'ENOENT', 'ENOTDIR']) {
    for (const platform of ['win32', 'linux'] as const) {
      const { fs } = fakeFs(fails(code), plainFile)

      assert.equal(refusesToOpen(path.join(scratch, 'locked.md'), { platform, fs }), false, `${platform} ${code}`)
      assert.equal(refusesToOpen(path.join(scratch, 'locked.cmd'), { platform, fs }), true, `${platform} ${code}`)
    }
  }

  // Not there at all: the opener says "not found", as before.
  const { fs } = fakeFs(fails('ENOENT'), fails('ENOENT'))
  assert.equal(refusesToOpen(path.join(scratch, 'gone.md'), { platform: 'win32', fs }), false)
})

test('a local link that cannot be followed is refused, whatever the system calls the failure', () => {
  for (const code of ['ENOENT', 'ELOOP', 'UNKNOWN', 'EACCES']) {
    for (const platform of ['win32', 'linux'] as const) {
      const { fs } = fakeFs(fails(code), aLink)

      assert.equal(refusesToOpen(path.join(scratch, 'notes.md'), { platform, fs }), true, `${platform} ${code}`)
    }
  }
})

test('a local link is followed on Windows too, and judged by where it leads (a short name is expanded the same way)', () => {
  const { fs } = fakeFs(() => 'C:\\Work\\x.settingcontent-ms', plainFile)

  assert.equal(refusesToOpen('C:\\Work\\XSETTI~1.SET', { platform: 'win32', fs }), true)
})

test('a file named only by its extension is refused (review 264, finding 1)', async () => {
  for (const name of ['.bat', '.cmd', '.exe', '.vbs', '.lnk', '.BAT', '.cmd.']) {
    assert.equal(isProgramOrScriptName(`C:\\ws\\${name}`), true, name)
  }

  for (const name of ['.bat', '.cmd', '.exe', '.vbs', '.lnk']) {
    const { calls, deps } = makeDeps()
    const at = file(name)

    assert.deepEqual(await openExternalUrl(at, deps), { ok: false, reason: 'invalid' }, name)
    assert.deepEqual(calls.localOpened, [], name)
  }

  assert.equal(isProgramOrScriptName('/w/.gitignore'), false)
})

test('the kinds review 264 found missing are on the list; a disk image is not', () => {
  for (const kind of [
    'appinstaller', 'rdp', 'themepack', 'deskthemepack',
    'docm', 'dotm', 'xlsm', 'xlam', 'xltm', 'pptm', 'potm', 'ppam', 'ppsm', 'sldm', 'wll', 'xll',
    'accdb', 'accde', 'accda', 'mdb', 'mde',
    'ahk', 'au3', 'rb', 'rbw', 'tcl', 'lua', 'php'
  ]) {
    assert.equal(isProgramOrScriptName(`C:\\ws\\x.${kind}`), true, kind)
  }

  assert.equal(isProgramOrScriptName('C:\\ws\\disk.iso'), false)
  assert.equal(isProgramOrScriptName('C:\\ws\\disk.img'), false)
})

// JOYBOT: brief 262 replaces the short-name rule (review 265, finding 1): on a share every file is shown in its folder
// and never opened, so a short name there is shown too. Approved by the orchestrator (brief 262, Q2).
test('on a share, a last part with a short name is shown in its folder, never opened: it cannot be expanded without the network', () => {
  const { followed, fs } = fakeFs(fails('UNKNOWN'), fails('UNKNOWN'))

  for (const share of ['\\\\server\\share\\X~1.THE', '//server/share/notes~2.txt', '\\\\server\\share\\DOC~10']) {
    assert.equal(openVerdict(share, { platform: 'win32', fs }), 'show', share)
  }

  for (const share of ['\\\\server\\share\\notes~draft.md', '\\\\server\\X~1\\a.md']) {
    assert.equal(openVerdict(share, { platform: 'win32', fs }), 'show', share)
  }

  assert.deepEqual(followed, [])
})

test('a device or long-path prefix that cannot be resolved is refused by the check itself', async () => {
  for (const raw of ['\\\\?\\C:\\ws\\a.md', '\\\\.\\C:\\ws\\a.md', '\\\\?\\UNC\\server\\share\\a.md', '//?/C:/ws/a.md']) {
    assert.equal(refusesToOpen(raw, { platform: 'win32' }), true, raw)

    const { calls, deps } = makeDeps()
    assert.deepEqual(await openExternalUrl(raw, deps), { ok: false, reason: 'invalid' }, raw)
    assert.deepEqual(calls.localOpened, [], raw)
  }
})
