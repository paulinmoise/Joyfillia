// JOYBOT: every door of the bridge that makes, moves, removes or writes a path refuses the data folder through the
// one check, refuseDataFolder (brief 262). Low is switched off by a regular file named `joybot-low-off` there; before
// this brief a folder of that name did it too, and `openDir` made one in one step. `rename` could turn any file there
// into the switch and `trash` could bin Joyfillia's settings. Reading and showing are not refused.
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { beforeEach, describe, expect, it, vi } from 'vitest'

const electron = vi.hoisted(() => ({
  handlers: new Map<string, (...args: unknown[]) => unknown>(),
  showItemInFolder: vi.fn(),
  openPath: vi.fn(async (_target: string) => ''),
  trashItem: vi.fn(async (_target: string) => undefined)
}))

vi.mock('electron', () => ({
  app: { getPath: () => os.tmpdir() },
  BrowserWindow: { fromWebContents: () => null },
  dialog: { showOpenDialog: vi.fn() },
  ipcMain: {
    handle: (channel: string, handler: (...args: unknown[]) => unknown) => electron.handlers.set(channel, handler)
  },
  shell: { showItemInFolder: electron.showItemInFolder, openPath: electron.openPath, trashItem: electron.trashItem }
}))

vi.mock('./desktop-plugin-install', () => ({ installDesktopPluginFromGit: vi.fn(), probePluginRepo: vi.fn() }))
vi.mock('./desktop-plugins-root', () => ({
  DESKTOP_PLUGINS_DIR: 'desktop-plugins',
  ensureDir: vi.fn(async (dir: string) => dir),
  migrateProfileScopedDesktopPlugins: vi.fn(),
  reconcileUnifiedDesktopHalves: vi.fn()
}))

import { JOYFILLIA_DATA_BLOCKED, registerFsIpc } from './fs-ipc'

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-own-places-'))
const above = path.join(scratch, 'Local')
const data = path.join(above, 'Company')
const work = path.join(scratch, 'Workspace')
fs.mkdirSync(path.join(data, 'logs'), { recursive: true })
fs.mkdirSync(work)
fs.writeFileSync(path.join(data, 'config.yaml'), 'low: on\n')

const { refusePlace } = registerFsIpc({
  hermesHome: data,
  readActiveDesktopProfile: () => null,
  expandUserPath: value => value,
  resolveRequestedPathForIpc: value => value,
  directoryExists: value => fs.existsSync(value) && fs.statSync(value).isDirectory(),
  resolveGitBinary: () => 'git'
})

const call = (channel: string, ...args: unknown[]) => electron.handlers.get(channel)!({}, ...args)
const rename = (target: string, name: string) => call('hermes:fs:rename', target, name)
const trash = (target: string) => call('hermes:fs:trash', target)
const openDir = (target: string) => call('hermes:fs:openDir', target) as Promise<{ ok: boolean; error?: string }>
const off = path.join(data, 'joybot-low-off')

beforeEach(() => {
  electron.showItemInFolder.mockClear()
  electron.openPath.mockClear()
  electron.trashItem.mockClear()
})

describe('rename and the data folder', () => {
  it('refuses to turn a file of the data folder into the switch, and to rename one at all', async () => {
    await expect(rename(path.join(data, 'config.yaml'), 'joybot-low-off')).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    await expect(rename(path.join(data, 'logs'), 'old-logs')).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    expect(fs.existsSync(off)).toBe(false)
    expect(fs.readFileSync(path.join(data, 'config.yaml'), 'utf8')).toBe('low: on\n')
  })

  it('refuses through a link to the data folder', async () => {
    const link = path.join(work, 'to-company')
    fs.symlinkSync(data, link, 'junction')

    await expect(rename(path.join(link, 'config.yaml'), 'joybot-low-off')).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    expect(fs.existsSync(off)).toBe(false)
  })

  it('refuses to rename the data folder or a folder that holds it, so a copy built elsewhere cannot take its place', async () => {
    await expect(rename(data, 'Company-old')).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    await expect(rename(above, 'Local-old')).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)

    // A folder made beside the data folder, given the data folder's name: refused by the name it would take.
    const copy = path.join(above, 'Company2')
    fs.mkdirSync(copy)
    await expect(rename(copy, 'Company')).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    expect(fs.existsSync(data)).toBe(true)
  })

  it('still renames a file in a Workspace', async () => {
    const before = path.join(work, 'draft.md')
    fs.writeFileSync(before, 'x')

    await expect(rename(before, 'final.md')).resolves.toEqual({ path: path.join(work, 'final.md') })
  })
})

describe('trash and the data folder', () => {
  it('refuses to bin a file of the data folder, the data folder, or a folder that holds it', async () => {
    for (const target of [path.join(data, 'config.yaml'), data, above]) {
      await expect(trash(target), target).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    }

    expect(electron.trashItem).not.toHaveBeenCalled()
  })

  it('still bins a file in a Workspace', async () => {
    const target = path.join(work, 'old.md')
    fs.writeFileSync(target, 'x')

    await expect(trash(target)).resolves.toBe(true)
    expect(electron.trashItem).toHaveBeenCalledWith(target)
  })
})

describe('openDir and the data folder', () => {
  it('refuses to make a folder in the data folder: the switch, or anything deeper', async () => {
    for (const target of [off, path.join(data, 'new', 'deeper'), path.join(work, '..', 'Local', 'Company', 'x')]) {
      const result = await openDir(target)

      expect(result.ok, target).toBe(false)
      expect(result.error, target).toBe(JOYFILLIA_DATA_BLOCKED)
    }

    expect(fs.existsSync(off)).toBe(false)
    expect(fs.existsSync(path.join(data, 'new'))).toBe(false)
    expect(electron.openPath).not.toHaveBeenCalled()
    expect(electron.showItemInFolder).not.toHaveBeenCalled()
  })

  it('refuses to make one through a link to the data folder', async () => {
    const link = path.join(work, 'company-link')
    fs.symlinkSync(data, link, 'junction')

    expect((await openDir(path.join(link, 'joybot-low-off'))).ok).toBe(false)
    expect(fs.existsSync(off)).toBe(false)
  })

  it('still shows a folder that is already in the data folder, as "Open logs" asks: nothing is made', async () => {
    await expect(openDir(path.join(data, 'logs'))).resolves.toEqual({ ok: true })
    expect(electron.showItemInFolder).toHaveBeenCalledWith(path.join(data, 'logs'))
  })

  // Point 4: the folder is shown in the file manager, never opened by its name, so a folder swapped for `x.bat` between
  // the making and the showing starts nothing.
  it('makes a folder in a Workspace and shows it, never opens it, whatever its name', async () => {
    for (const name of ['new-folder', 'x.bat']) {
      const target = path.join(work, name)

      await expect(openDir(target), name).resolves.toEqual({ ok: true })
      expect(fs.statSync(target).isDirectory(), name).toBe(true)
      expect(electron.showItemInFolder, name).toHaveBeenCalledWith(target)
    }

    expect(electron.openPath).not.toHaveBeenCalled()
  })
})

describe('the default project folder', () => {
  it('is refused inside the data folder by the same check main.ts calls', async () => {
    await expect(refusePlace(path.join(data, 'joybot-low-off'), 'make')).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    await expect(refusePlace(path.join(work, 'Projects'), 'make')).resolves.toBeUndefined()
  })
})
