// JOYBOT: `hermes:fs:writeText` never writes inside the data folder (brief 261, from brief 259 part 5): Joyfillia's
// settings, the file that switches Low off and the Vault live there, and no screen of the beta writes there through
// this door. A driven window may ask with any spelling: as written, through a link or a junction, with a long-path
// prefix, in another letter case, or through a hard link to a file in it.
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { describe, expect, it, vi } from 'vitest'

const electron = vi.hoisted(() => ({ handlers: new Map<string, (...args: unknown[]) => unknown>() }))

vi.mock('electron', () => ({
  app: { getPath: () => os.tmpdir() },
  BrowserWindow: { fromWebContents: () => null },
  dialog: { showOpenDialog: vi.fn() },
  ipcMain: {
    handle: (channel: string, handler: (...args: unknown[]) => unknown) => electron.handlers.set(channel, handler)
  },
  shell: { showItemInFolder: vi.fn(), openPath: vi.fn(async () => ''), trashItem: vi.fn(async () => undefined) }
}))

vi.mock('./desktop-plugin-install', () => ({ installDesktopPluginFromGit: vi.fn(), probePluginRepo: vi.fn() }))
vi.mock('./desktop-plugins-root', () => ({
  DESKTOP_PLUGINS_DIR: 'desktop-plugins',
  ensureDir: vi.fn(async (dir: string) => dir),
  migrateProfileScopedDesktopPlugins: vi.fn(),
  reconcileUnifiedDesktopHalves: vi.fn()
}))

import { JOYFILLIA_DATA_BLOCKED, refuseDataFolder, registerFsIpc } from './fs-ipc'

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-write-data-'))
const data = path.join(scratch, 'Company')
const work = path.join(scratch, 'Workspace')
fs.mkdirSync(path.join(data, 'profiles', 'helper'), { recursive: true })
fs.mkdirSync(work)
fs.writeFileSync(path.join(data, 'config.yaml'), 'low: on\n')

registerFsIpc({
  hermesHome: data,
  readActiveDesktopProfile: () => null,
  expandUserPath: value => value,
  resolveRequestedPathForIpc: value => value,
  directoryExists: value => fs.existsSync(value) && fs.statSync(value).isDirectory(),
  resolveGitBinary: () => 'git'
})

const writeText = (target: string, text = 'x') => electron.handlers.get('hermes:fs:writeText')!({}, target, text)

describe('hermes:fs:writeText and the data folder', () => {
  it('refuses the file that switches Low off, settings, and anything deeper, as written', async () => {
    for (const target of [
      path.join(data, 'joybot-low-off'),
      path.join(data, 'config.yaml'),
      path.join(data, 'profiles', 'helper', 'SOUL.md'),
      path.join(work, '..', 'Company', 'joybot-low-off')
    ]) {
      await expect(writeText(target), target).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    }

    expect(fs.existsSync(path.join(data, 'joybot-low-off'))).toBe(false)
    expect(fs.readFileSync(path.join(data, 'config.yaml'), 'utf8')).toBe('low: on\n')
  })

  it('refuses through a link or junction to the folder, and through a link to a file in it', async () => {
    const folderLink = path.join(work, 'shortcut-to-company')
    fs.symlinkSync(data, folderLink, 'junction')
    const fileLink = path.join(work, 'notes.yaml')
    fs.symlinkSync(path.join(data, 'config.yaml'), fileLink)

    await expect(writeText(path.join(folderLink, 'joybot-low-off'))).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    await expect(writeText(fileLink)).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    expect(fs.existsSync(path.join(data, 'joybot-low-off'))).toBe(false)
    expect(fs.readFileSync(path.join(data, 'config.yaml'), 'utf8')).toBe('low: on\n')
  })

  it('refuses a link that leads nowhere, which the write would follow to make its target', async () => {
    const dangling = path.join(work, 'later.txt')
    fs.symlinkSync(path.join(data, 'joybot-low-off'), dangling)

    await expect(writeText(dangling)).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    expect(fs.existsSync(path.join(data, 'joybot-low-off'))).toBe(false)
  })

  it('refuses a hard link to a file, which is the same file under another name', async () => {
    const hard = path.join(work, 'copy.yaml')
    fs.linkSync(path.join(data, 'config.yaml'), hard)

    await expect(writeText(hard)).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    expect(fs.readFileSync(path.join(data, 'config.yaml'), 'utf8')).toBe('low: on\n')
  })

  it('refuses a long-path or device prefix, which names the same folder a second way', async () => {
    for (const prefix of ['\\\\?\\', '\\\\.\\', '\\\\?\\UNC\\localhost\\c$\\']) {
      await expect(refuseDataFolder(`${prefix}${path.join(data, 'joybot-low-off')}`, [data], 'win32')).rejects.toThrow(
        JOYFILLIA_DATA_BLOCKED
      )
    }
  })

  it('refuses another letter case of the data folder', async () => {
    const upper = path.join(scratch, 'COMPANY')
    // Where names are read without case (Windows, a Mac) COMPANY is the data folder itself; elsewhere it is made
    // here as another folder.
    const sameFolder = fs.existsSync(upper)

    if (!sameFolder) {
      fs.mkdirSync(upper)
    }

    const target = path.join(upper, 'joybot-low-off')

    // The rule of a system that reads names without case, shown on any computer.
    await expect(refuseDataFolder(target, [data], 'win32')).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    await expect(refuseDataFolder(target, [data], 'darwin')).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)

    if (sameFolder) {
      // The real case, on Windows: the door itself refuses, and the switch is not made.
      await expect(writeText(target)).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
      expect(fs.existsSync(path.join(data, 'joybot-low-off'))).toBe(false)
    } else {
      // On a system that reads case, COMPANY is another folder.
      await expect(refuseDataFolder(target, [data], 'linux')).resolves.toBeUndefined()
    }
  })

  it('refuses when the folder cannot be resolved', async () => {
    await expect(refuseDataFolder(path.join(work, 'gone', 'x.txt'), [data], 'linux')).rejects.toThrow(
      JOYFILLIA_DATA_BLOCKED
    )
  })

  it('still writes a file in a Workspace, as the file preview saves one', async () => {
    const target = path.join(work, 'IDEA.md')

    await expect(writeText(target, 'hello')).resolves.toEqual({ path: target })
    expect(fs.readFileSync(target, 'utf8')).toBe('hello')
  })
})
