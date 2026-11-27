// JOYBOT: "would opening this run something" has one answer, `openVerdict` (brief 262): open, show it in its folder,
// or refuse. Showing (the file manager opens on the folder that holds it) never starts a program. A file on a Windows
// share is shown, never opened: its long name cannot be asked without the network (review 265, finding 1). A path the
// rules cannot read is refused (finding 2). A folder named like a listed kind (`node.js`) is shown, not opened: opened
// by its name, it could be swapped for a script of that name between the check and the open.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { test } from 'vitest'

import { type ExternalOpenDeps, openExternalUrl, openOrShow } from './external-open'
import { openVerdict, refusesToOpen } from './hardening'

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-open-verdict-'))

const neverFollowed = {
  realpathSync: {
    native: (p: string): string => {
      throw new Error(`followed ${p}`)
    }
  },
  lstatSync: (p: string): { isSymbolicLink: () => boolean } => {
    throw new Error(`followed ${p}`)
  }
}

function makeDeps() {
  const calls = { localOpened: [] as string[] }

  const deps: ExternalOpenDeps = {
    isWsl: false,
    spawn: () => {
      throw new Error('not used')
    },
    openExternal: async () => undefined,
    openFile: async () => undefined,
    openLocalPath: async raw => {
      calls.localOpened.push(raw)

      return true
    },
    notifyFailure: () => undefined,
    log: () => undefined
  }

  return { calls, deps }
}

test('on a share a file is shown, never opened; a program there is refused; nothing is followed', () => {
  for (const share of [
    '\\\\nas\\photos\\IMG_20240101_120000~2.jpg',
    '\\\\nas\\share\\X0ABCD~K.THE',
    '//nas/share/notes.txt'
  ]) {
    assert.equal(openVerdict(share, { platform: 'win32', fs: neverFollowed }), 'show', share)
  }

  assert.equal(openVerdict('\\\\nas\\share\\run.cmd', { platform: 'win32', fs: neverFollowed }), 'refuse')
})

test('a path the rules cannot read is refused', () => {
  for (const raw of ['C:\\ws\\a\0.md', '/w/a\0.md']) {
    assert.equal(openVerdict(raw, { platform: 'win32' }), 'refuse', JSON.stringify(raw))
    assert.equal(refusesToOpen(raw, { platform: 'win32' }), true, JSON.stringify(raw))
  }
})

test('a folder named like a listed kind is shown, not opened; a file of that name is refused', async () => {
  const folder = path.join(scratch, 'node.js')
  fs.mkdirSync(folder)
  const script = path.join(scratch, 'build.js')
  fs.writeFileSync(script, 'x')

  assert.equal(openVerdict(folder), 'show')
  assert.equal(openVerdict(script), 'refuse')

  // The route lets the folder through to the opener, which shows it.
  const { calls, deps } = makeDeps()
  assert.deepEqual(await openExternalUrl(folder, deps), { ok: true })
  assert.deepEqual(calls.localOpened, [folder])
})

test('other local files and folders open as before', () => {
  const note = path.join(scratch, 'note.md')
  fs.writeFileSync(note, 'x')
  fs.mkdirSync(path.join(scratch, 'photos'))

  assert.equal(openVerdict(note), 'open')
  assert.equal(openVerdict(path.join(scratch, 'photos')), 'open')
})

function opener() {
  const calls = { opened: [] as string[], shown: [] as string[] }

  return {
    calls,
    deps: {
      openPath: async (p: string) => {
        calls.opened.push(p)

        return ''
      },
      showItemInFolder: (p: string) => {
        calls.shown.push(p)
      }
    }
  }
}

test('the opener shows what the answer says to show, opens what it may open, and neither for a refusal', async () => {
  {
    const { calls, deps } = opener()
    assert.equal(await openOrShow('\\\\nas\\share\\a.md', { ...deps, platform: 'win32' }), '')
    assert.deepEqual(calls, { opened: [], shown: ['\\\\nas\\share\\a.md'] })
  }

  {
    const note = path.join(scratch, 'open-me.md')
    fs.writeFileSync(note, 'x')
    const { calls, deps } = opener()
    assert.equal(await openOrShow(note, deps), '')
    assert.deepEqual(calls, { opened: [note], shown: [] })
  }

  {
    const script = path.join(scratch, 'late.cmd')
    fs.writeFileSync(script, 'x')
    const { calls, deps } = opener()
    assert.notEqual(await openOrShow(script, deps), '')
    assert.deepEqual(calls, { opened: [], shown: [] })
  }
})
