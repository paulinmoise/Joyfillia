/**
 * `hermes:fs:reveal` answers what it did (#115167). `shell.showItemInFolder`
 * selects an existing item and silently no-ops on a missing one, and a remote
 * backend's paths are missing on this computer by construction — a `true` for
 * them left the renderer nothing to say.
 */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, describe, expect, it, vi } from 'vitest'

const electron = vi.hoisted(() => ({
  handlers: new Map<string, (...args: unknown[]) => unknown>(),
  showItemInFolder: vi.fn(),
  trashItem: vi.fn(async (_target: string) => undefined)
}))

vi.mock('electron', () => ({
  app: { getPath: () => os.tmpdir() },
  BrowserWindow: { fromWebContents: () => null },
  dialog: { showOpenDialog: vi.fn() },
  ipcMain: {
    handle: (channel: string, handler: (...args: unknown[]) => unknown) => electron.handlers.set(channel, handler)
  },
  shell: {
    showItemInFolder: electron.showItemInFolder,
    openPath: vi.fn(async () => ''),
    trashItem: electron.trashItem
  }
}))

vi.mock('./desktop-plugin-install', () => ({ installDesktopPluginFromGit: vi.fn(), probePluginRepo: vi.fn() }))
vi.mock('./desktop-plugins-root', () => ({
  DESKTOP_PLUGINS_DIR: 'desktop-plugins',
  ensureDir: vi.fn(async (dir: string) => dir),
  migrateProfileScopedDesktopPlugins: vi.fn(),
  reconcileUnifiedDesktopHalves: vi.fn()
}))

import { registerFsIpc } from './fs-ipc'

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'hermes-fs-ipc-'))

registerFsIpc({
  hermesHome: scratch,
  readActiveDesktopProfile: () => 'launch-profile',
  // `~/` resolves under the scratch dir so tilde paths can be exercised.
  expandUserPath: value => (value.startsWith('~/') ? path.join(scratch, value.slice(2)) : value),
  resolveRequestedPathForIpc: value => value,
  directoryExists: value => fs.existsSync(value),
  resolveGitBinary: () => 'git'
})

const reveal = (target: string) => electron.handlers.get('hermes:fs:reveal')!({}, target)

afterEach(() => {
  electron.showItemInFolder.mockClear()
})

describe('hermes:fs:reveal', () => {
  it('reveals a path that exists on this computer', async () => {
    const file = path.join(scratch, 'workspace')
    fs.mkdirSync(file)

    await expect(reveal(file)).resolves.toBe(true)
    expect(electron.showItemInFolder).toHaveBeenCalledWith(file)
  })

  // A remote backend's workspace is not on this machine: showItemInFolder
  // would silently no-op, so the door must report the miss instead of success.
  it('reports false without touching the file manager when the path is missing', async () => {
    await expect(reveal(path.join(scratch, 'not-here'))).resolves.toBe(false)
    expect(electron.showItemInFolder).not.toHaveBeenCalled()
  })

  // The renderer may hand over a tilde path; the existence check runs on the
  // expanded path, and the expanded path is what the file manager is shown.
  it('expands a tilde path before checking and revealing it', async () => {
    const here = path.join(scratch, 'tilde.md')

    fs.writeFileSync(here, 'x')

    await expect(reveal('~/tilde.md')).resolves.toBe(true)
    expect(electron.showItemInFolder).toHaveBeenCalledWith(here)
  })
})

// A pooled backend serves several profile homes; the active Desktop profile
// is the LAUNCH one, so the error card names the profile owning the failing
// session and the root resolves under THAT home (#119080).
describe('hermes:fs:logsRoot', () => {
  const logsRoot = (profile?: string) => electron.handlers.get('hermes:fs:logsRoot')!({}, profile)

  it('resolves the logs dir of the profile that owns the session', async () => {
    await expect(logsRoot('finex')).resolves.toBe(path.join(scratch, 'profiles', 'finex', 'logs'))
    await expect(logsRoot('default')).resolves.toBe(path.join(scratch, 'logs'))
  })

  it('falls back to the active Desktop profile when no owner is named', async () => {
    await expect(logsRoot()).resolves.toBe(path.join(scratch, 'profiles', 'launch-profile', 'logs'))
  })

  // The owner is renderer data (from a remote backend in remote mode): a
  // traversal or absolute value must never leave hermesHome, let alone be
  // created and revealed. Bad names route like an unnamed owner.
  it('never leaves hermesHome for an owner that is not a profile name', async () => {
    for (const bad of ['../../x', '/etc', 'a/b', 'Upper', '.hidden']) {
      const root = (await logsRoot(bad)) as string

      expect(path.relative(scratch, root).startsWith('..')).toBe(false)
      expect(root).toBe(path.join(scratch, 'profiles', 'launch-profile', 'logs'))
    }
  })
})

// JOYBOT: Joyfillia's plugin door key is for the main process's plugin box alone (brief 112, review 116). The read
// doors refuse it in hardening.ts; these doors refuse its name too, so the renderer cannot move it, trash it, or
// write one, under any spelling Windows opens as the same file, or through a link to it.
describe("the plugin door key's name at the doors that change a file", () => {
  const rename = (target: string, name: string) => electron.handlers.get('hermes:fs:rename')!({}, target, name)
  const writeText = (target: string, text: string) => electron.handlers.get('hermes:fs:writeText')!({}, target, text)
  const trash = (target: string) => electron.handlers.get('hermes:fs:trash')!({}, target)
  const blocked = "Joyfillia's plugin door key is blocked."

  function keyFolder() {
    const folder = fs.mkdtempSync(path.join(scratch, 'plugins-'))
    const key = path.join(folder, '.door-key')
    fs.writeFileSync(key, 'a'.repeat(64))

    return { folder, key }
  }

  it('hermes:fs:rename refuses to move the key, or to give anything its name', async () => {
    const { folder, key } = keyFolder()
    const other = path.join(folder, 'notes.txt')
    fs.writeFileSync(other, 'x')

    await expect(rename(key, 'old-key')).rejects.toThrow(blocked)
    await expect(rename(path.join(folder, '.door-key. '), 'old-key')).rejects.toThrow(blocked)

    for (const name of ['.door-key', '.DOOR-KEY', '.door-key.', '.door-key ', '.door-key::$DATA', `.door-key.${'0'.repeat(32)}`]) {
      await expect(rename(other, name), name).rejects.toThrow(blocked)
    }

    expect(fs.readFileSync(key, 'utf8')).toBe('a'.repeat(64))
    expect(fs.existsSync(other)).toBe(true)

    {
      // JOYBOT: the plain file sits outside the data folder (brief 262: rename refuses the data folder; this line is about an ordinary rename).
      const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'hermes-fs-ipc-plain-'))
      const other = path.join(folder, 'notes.txt')
      fs.writeFileSync(other, 'x')

      await expect(rename(other, 'plain.txt')).resolves.toEqual({ path: path.join(folder, 'plain.txt') })
    }
  })

  it('hermes:fs:writeText refuses to write the key, under its name or through a link to it', async () => {
    const { folder, key } = keyFolder()
    const link = path.join(folder, 'innocent.txt')
    fs.symlinkSync(key, link)

    await expect(writeText(key, 'b'.repeat(64))).rejects.toThrow(blocked)
    await expect(writeText(path.join(folder, '.Door-Key'), 'b'.repeat(64))).rejects.toThrow(blocked)
    await expect(writeText(link, 'b'.repeat(64))).rejects.toThrow(blocked)
    expect(fs.readFileSync(key, 'utf8')).toBe('a'.repeat(64))

    {
      // JOYBOT: the plain file sits outside the data folder (brief 261: writeText refuses the data folder; this line is about an ordinary write).
      const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'hermes-fs-ipc-plain-'))

      await expect(writeText(path.join(folder, 'plain.txt'), 'hello')).resolves.toEqual({ path: path.join(folder, 'plain.txt') })
    }
  })

  it('hermes:fs:trash refuses to trash the key, under its name or its real name behind a link', async () => {
    const { folder, key } = keyFolder()
    electron.trashItem.mockClear()

    await expect(trash(key)).rejects.toThrow(blocked)
    await expect(trash(path.join(folder, '.door-key::$DATA'))).rejects.toThrow(blocked)
    expect(electron.trashItem).not.toHaveBeenCalled()

    {
      // JOYBOT: the plain file sits outside the data folder (brief 262: trash refuses the data folder; this line is about an ordinary bin).
      const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'hermes-fs-ipc-plain-'))

      const other = path.join(folder, 'plain.txt')
      fs.writeFileSync(other, 'x')
      await expect(trash(other)).resolves.toBe(true)
      expect(electron.trashItem).toHaveBeenCalledWith(other)
    }
  })
})
