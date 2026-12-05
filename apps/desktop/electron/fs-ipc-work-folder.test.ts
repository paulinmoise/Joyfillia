// JOYBOT: brief 275, slice 3, step 1 (the orchestrator's yes of 30 November 2026, on the Owner's four answers). The
// folder a conversation works in is refused when it is inside Joyfillia's own folders or the places beside them the
// doors protect, and also when it HOLDS one, by name or by identity: a conversation in the home folder reaches the data
// folder by a relative path (`@file:.hermes/...`). The one refusal the doors use (fs-ipc.ts refusePlace), asked as
// `work`. Scratch folders only.
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { describe, expect, it, vi } from 'vitest'

vi.mock('electron', () => ({
  app: { getPath: () => os.tmpdir() },
  BrowserWindow: { fromWebContents: () => null, getAllWindows: () => [] },
  dialog: { showOpenDialog: vi.fn() },
  ipcMain: { handle: vi.fn() },
  shell: { showItemInFolder: vi.fn(), openPath: vi.fn(async () => ''), trashItem: vi.fn(async () => undefined) }
}))

vi.mock('./desktop-plugin-install', () => ({ installDesktopPluginFromGit: vi.fn(), probePluginRepo: vi.fn() }))
vi.mock('./desktop-plugins-root', () => ({
  DESKTOP_PLUGINS_DIR: 'desktop-plugins',
  ensureDir: vi.fn(async (dir: string) => dir),
  migrateProfileScopedDesktopPlugins: vi.fn(),
  reconcileUnifiedDesktopHalves: vi.fn()
}))

import { HOLDS_OWN_FILES, JOYFILLIA_DATA_BLOCKED, PLACE_BLOCKED, refuseDataFolder, registerFsIpc } from './fs-ipc'

const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-work-folder-')))
const home = path.join(scratch, 'home')
const data = path.join(home, 'Company')
const state = path.join(scratch, 'AppState')
const ssh = path.join(home, '.ssh')
const work = path.join(home, 'Projects', 'Workspace')

for (const folder of [data, state, ssh, work]) {fs.mkdirSync(folder, { recursive: true })}

const { refuseWorkFolder } = registerFsIpc({
  hermesHome: data,
  readActiveDesktopProfile: () => null,
  expandUserPath: value => value,
  resolveRequestedPathForIpc: value => value,
  directoryExists: value => fs.existsSync(value) && fs.statSync(value).isDirectory(),
  resolveGitBinary: () => 'git',
  ownerPlaces: () => ({ own: [state], others: [ssh] })
})

const refusal = (target: string) => refuseWorkFolder(target).then(() => null, (error: Error) => error.message)

describe('the folder a conversation works in', () => {
  it('passes when it is an ordinary folder: a Workspace inside the home folder', async () => {
    expect(await refusal(work)).toBe(null)
    expect(await refusal(path.join(home, 'Projects'))).toBe(null)
  })

  it('is refused inside the data folder, the app\'s own places and the places beside them', async () => {
    expect(await refusal(data)).toBe(JOYFILLIA_DATA_BLOCKED)
    expect(await refusal(path.join(data, 'profiles'))).toBe(JOYFILLIA_DATA_BLOCKED)
    expect(await refusal(state)).toBe(JOYFILLIA_DATA_BLOCKED)
    expect(await refusal(ssh)).toBe(PLACE_BLOCKED)
  })

  it('is refused when it holds one of them: the home folder, and every folder above it', async () => {
    expect(await refusal(home)).toBe(JOYFILLIA_DATA_BLOCKED)
    expect(await refusal(scratch)).toBe(JOYFILLIA_DATA_BLOCKED)
    expect(await refusal(path.parse(scratch).root)).not.toBe(null)
  })

  it('is refused when it holds one by identity only: a link to the data folder named otherwise is still the data folder', async () => {
    const elsewhere = path.join(scratch, 'elsewhere')
    fs.mkdirSync(elsewhere, { recursive: true })
    fs.symlinkSync(data, path.join(elsewhere, 'innocent'), 'junction')

    try {
      expect(await refusal(path.join(elsewhere, 'innocent'))).toBe(JOYFILLIA_DATA_BLOCKED)
    } finally {
      fs.rmSync(elsewhere, { recursive: true, force: true })
    }
  })

  it('holding is asked only of `work` and `move`: a file written beside the data folder is not refused for it', async () => {
    const beside = path.join(home, 'notes.txt')

    await expect(refuseDataFolder(home, [data], 'linux', { how: 'work' })).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    await expect(refuseDataFolder(home, [data], 'linux', { how: 'move' })).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    await expect(refuseDataFolder(beside, [data], 'linux', { how: 'write' })).resolves.toBeUndefined()
  })

  // Re-review 293, N8: the refusal says when the folder holds Joyfillia's own files, and only then, so the person reads
  // "A Workspace cannot be a folder that holds Joyfillia's own files" only when it is true (work-folders.ts).
  it('says when the folder holds Joyfillia\'s own files, and only then', async () => {
    const holds = (target: string, places = { own: [data], others: [] as string[] }) =>
      refuseDataFolder(target, places.own, 'linux', { how: 'work', others: places.others }).then(
        () => 'passes',
        (error: Record<string, unknown>) => error[HOLDS_OWN_FILES] === true
      )

    expect(await holds(home)).toBe(true)
    expect(await holds(scratch)).toBe(true)
    expect(await holds(data)).toBe(false)
    expect(await holds(path.join(data, 'profiles'))).toBe(false)
    expect(await holds(home, { own: [], others: [ssh] })).toBe(false)
    expect(await holds(work)).toBe('passes')
    expect(await refuseWorkFolder(home).catch((error: Record<string, unknown>) => error[HOLDS_OWN_FILES])).toBe(true)
  })
})
