// JOYBOT: places outside the data folder where a written text file runs at the Owner's level (brief 262, from review
// 264): the Start-up folders, the Owner's shell profiles (PowerShell, Git's shell), Git's own settings, the app's state
// folder and the app's install folder. `writeText`, `rename` and `openDir` refuse them. Every path is a parameter, so
// the Windows list runs on any computer; these tests use throwaway folders, never a person's own.
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { describe, expect, it, vi } from 'vitest'

const electron = vi.hoisted(() => ({
  handlers: new Map<string, (...args: unknown[]) => unknown>(),
  openPath: vi.fn(async (_target: string) => '')
}))

vi.mock('electron', () => ({
  app: { getPath: () => os.tmpdir() },
  BrowserWindow: { fromWebContents: () => null },
  dialog: { showOpenDialog: vi.fn() },
  ipcMain: {
    handle: (channel: string, handler: (...args: unknown[]) => unknown) => electron.handlers.set(channel, handler)
  },
  shell: { showItemInFolder: vi.fn(), openPath: electron.openPath, trashItem: vi.fn(async () => undefined) }
}))

vi.mock('./desktop-plugin-install', () => ({ installDesktopPluginFromGit: vi.fn(), probePluginRepo: vi.fn() }))
vi.mock('./desktop-plugins-root', () => ({
  DESKTOP_PLUGINS_DIR: 'desktop-plugins',
  ensureDir: vi.fn(async (dir: string) => dir),
  migrateProfileScopedDesktopPlugins: vi.fn(),
  reconcileUnifiedDesktopHalves: vi.fn()
}))

import { JOYFILLIA_DATA_BLOCKED, ownerPlaces, PLACE_BLOCKED, registerFsIpc } from './fs-ipc'

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-owner-places-'))
const home = path.join(scratch, 'home')
const appData = path.join(home, 'AppData', 'Roaming')
const documents = path.join(home, 'Documents')
const programData = path.join(scratch, 'ProgramData')
const userData = path.join(appData, 'Joyfillia')
const exe = path.join(scratch, 'Programs', 'Joyfillia', 'Joyfillia.exe')
const work = path.join(home, 'Workspace')
const data = path.join(home, 'Company')
const startup = path.join(appData, 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup')

for (const folder of [startup, path.join(documents, 'WindowsPowerShell'), userData, path.dirname(exe), work, data]) {
  fs.mkdirSync(folder, { recursive: true })
}

const where = { home, appData, documents, programData, userData, exe }

describe('the list of places', () => {
  it('on Windows: Start-up, PowerShell, Git shell profiles, Git settings, the state and install folders', () => {
    const places = ownerPlaces({ ...where, platform: 'win32' })

    expect(places.own).toEqual([userData, path.dirname(exe)])
    expect(places.others).toEqual(
      expect.arrayContaining([
        startup,
        path.join(programData, 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'StartUp'),
        path.join(documents, 'PowerShell'),
        path.join(documents, 'WindowsPowerShell'),
        ...['.bashrc', '.bash_profile', '.bash_login', '.profile', '.bash_logout', '.gitconfig'].map(name =>
          path.join(home, name)
        ),
        path.join(home, '.config', 'git')
      ])
    )
  })

  it('elsewhere: the shell profiles and Git settings, not the Windows folders', () => {
    const places = ownerPlaces({ ...where, platform: 'linux' })

    expect(places.others).toContain(path.join(home, '.bashrc'))
    expect(places.others).toContain(path.join(home, '.gitconfig'))
    expect(places.others).not.toContain(startup)
    expect(places.others).not.toContain(path.join(documents, 'WindowsPowerShell'))
  })

  it('leaves out a place the system did not give', () => {
    expect(ownerPlaces({ ...where, programData: undefined, platform: 'win32' }).others.join('\n')).not.toContain(
      'StartUp'
    )
  })
})

describe('the doors and those places', () => {
  registerFsIpc({
    hermesHome: data,
    readActiveDesktopProfile: () => null,
    expandUserPath: value => value,
    resolveRequestedPathForIpc: value => value,
    directoryExists: value => fs.existsSync(value) && fs.statSync(value).isDirectory(),
    resolveGitBinary: () => 'git',
    // The Windows list, on any computer.
    ownerPlaces: () => ownerPlaces({ ...where, platform: 'win32' })
  })

  const call = (channel: string, ...args: unknown[]) => electron.handlers.get(channel)!({}, ...args)
  const writeText = (target: string) => call('hermes:fs:writeText', target, 'echo ran')
  const rename = (target: string, name: string) => call('hermes:fs:rename', target, name)
  const openDir = (target: string) => call('hermes:fs:openDir', target) as Promise<{ ok: boolean; error?: string }>

  it('writeText refuses a script in Start-up, a PowerShell profile, a shell profile and Git settings', async () => {
    for (const target of [
      path.join(startup, 'run.bat'),
      path.join(documents, 'WindowsPowerShell', 'profile.ps1'),
      path.join(home, '.bashrc'),
      path.join(home, '.gitconfig')
    ]) {
      await expect(writeText(target), target).rejects.toThrow(PLACE_BLOCKED)
      expect(fs.existsSync(target), target).toBe(false)
    }
  })

  it("writeText refuses the app's state folder and install folder in Joyfillia's own words", async () => {
    for (const target of [path.join(userData, 'connection.json'), path.join(path.dirname(exe), 'resources.js')]) {
      await expect(writeText(target), target).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    }
  })

  it('rename refuses to give a Workspace file a profile name, or to move the Start-up folder', async () => {
    const homeFile = path.join(home, 'notes.txt')
    fs.writeFileSync(homeFile, 'echo ran')

    await expect(rename(homeFile, '.bashrc')).rejects.toThrow(PLACE_BLOCKED)
    await expect(rename(startup, 'Startup-old')).rejects.toThrow(PLACE_BLOCKED)
    await expect(rename(path.dirname(startup), 'Programs-old')).rejects.toThrow(PLACE_BLOCKED)
    expect(fs.existsSync(path.join(home, '.bashrc'))).toBe(false)
  })

  it('openDir refuses to make a PowerShell folder or a folder in Start-up', async () => {
    for (const target of [path.join(documents, 'PowerShell'), path.join(startup, 'x')]) {
      expect(await openDir(target), target).toEqual({ ok: false, error: PLACE_BLOCKED })
      expect(fs.existsSync(target), target).toBe(false)
    }
  })

  it('still writes and renames in a Workspace', async () => {
    await expect(writeText(path.join(work, 'IDEA.md'))).resolves.toEqual({ path: path.join(work, 'IDEA.md') })
    await expect(rename(path.join(work, 'IDEA.md'), 'IDEA-1.md')).resolves.toEqual({
      path: path.join(work, 'IDEA-1.md')
    })
  })
})
