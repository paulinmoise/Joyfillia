// JOYBOT: brief 275, slice 2, the Owner's decision 2 of 30 November 2026. A file the window asks the engine to attach
// (`file.attach`) is read by the engine at the Owner's level, so main lets it pass only when its path resolves, as a
// whole identity, outside the data folder and every place the app's own file doors protect, through the one refusal
// those doors use (fs-ipc.ts refusePlace). A path main cannot resolve, or one the engine would read as another file,
// is refused.
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, describe, expect, it, vi } from 'vitest'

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

import { registerFsIpc } from './fs-ipc'

const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-engine-read-')))
const data = path.join(scratch, 'Company')
const state = path.join(scratch, 'AppState')
const ssh = path.join(scratch, 'home', '.ssh')
const work = path.join(scratch, 'Workspace')

for (const folder of [path.join(data, 'profiles', 'helper'), state, ssh, work]) {fs.mkdirSync(folder, { recursive: true })}
fs.writeFileSync(path.join(data, '.env'), 'MADE_UP=1\n')
fs.writeFileSync(path.join(data, 'profiles', 'helper', '.env'), 'MADE_UP=2\n')
fs.writeFileSync(path.join(state, 'connection.json'), '{}')
fs.writeFileSync(path.join(ssh, 'id_made_up'), 'not a key\n')
fs.writeFileSync(path.join(work, 'notes.md'), 'notes\n')
fs.writeFileSync(path.join(work, 'plan for May.md'), 'plan\n')

const { refuseEngineRead } = registerFsIpc({
  hermesHome: data,
  readActiveDesktopProfile: () => null,
  expandUserPath: value => value,
  resolveRequestedPathForIpc: value => value,
  directoryExists: value => fs.existsSync(value) && fs.statSync(value).isDirectory(),
  resolveGitBinary: () => 'git',
  ownerPlaces: () => ({ own: [state], others: [ssh] })
})

const passes = (target: string) => refuseEngineRead(target).then(() => true, () => false)

afterEach(() => {
  vi.restoreAllMocks()
})

describe('a file the engine is asked to attach', () => {
  it('passes from a Workspace, a name with spaces too', async () => {
    expect(await passes(path.join(work, 'notes.md'))).toBe(true)
    expect(await passes(path.join(work, 'plan for May.md'))).toBe(true)
  })

  it('is refused in the data folder by its name, as written or through `..`', async () => {
    for (const target of [path.join(data, '.env'), path.join(data, 'profiles', 'helper', '.env'), path.join(work, '..', 'Company', '.env')]) {
      expect(await passes(target), target).toBe(false)
    }
  })

  it('is refused through a link or junction to the data folder, and through a link to a file in it', async () => {
    const folderLink = path.join(work, 'company-link')
    const fileLink = path.join(work, 'env-link')
    fs.symlinkSync(data, folderLink, 'junction')
    fs.symlinkSync(path.join(data, '.env'), fileLink)

    try {
      expect(await passes(path.join(folderLink, '.env'))).toBe(false)
      expect(await passes(fileLink)).toBe(false)
    } finally {
      fs.rmSync(folderLink)
      fs.rmSync(fileLink)
    }
  })

  it('is refused by a short name, which the system resolves to the data folder (on Windows, COMPAN~1)', async () => {
    const short = path.join(scratch, 'COMPAN~1')
    const real = fs.promises.realpath.bind(fs.promises)

    vi.spyOn(fs.promises, 'realpath').mockImplementation((async (target: fs.PathLike) => {
      const asked = String(target)

      return asked === short || asked.startsWith(short + path.sep) ? real(data + asked.slice(short.length)) : real(asked)
    }) as never)

    expect(await passes(path.join(short, '.env'))).toBe(false)
  })

  it('is refused when it is a second name (a hard link) of a file in the data folder', async () => {
    const hard = path.join(work, 'hard-env')
    fs.linkSync(path.join(data, '.env'), hard)

    try {
      expect(await passes(hard)).toBe(false)
    } finally {
      fs.rmSync(hard)
    }
  })

  it('is refused in the app\'s own places and the places beside them the doors protect', async () => {
    expect(await passes(path.join(state, 'connection.json'))).toBe(false)
    expect(await passes(path.join(ssh, 'id_made_up'))).toBe(false)
    expect(await passes(path.join(work, '.door-key'))).toBe(false)
  })

  it('is refused when main cannot resolve it, or the engine would read it as another file', async () => {
    const notes = path.join(work, 'notes.md')

    for (const target of [
      'notes.md',
      path.join('.', 'Workspace', 'notes.md'),
      '~/notes.md',
      `$HOME${path.sep}notes.md`,
      `file://${notes}`,
      `"${notes}"`,
      `'${notes}'`,
      ` ${notes}`,
      `${notes} `,
      path.join(work, 'gone.md'),
      work,
      '',
      'x'.repeat(5000)
    ]) {
      expect(await passes(target), JSON.stringify(target.slice(0, 80))).toBe(false)
    }
  })

  // The engine reads the longest leading part that is a file when the whole is not (hermes_cli/cli_terminal_input.py
  // _detect_file_drop): if the asked file goes, a part before a space is read instead. Every such part is judged too.
  it('is refused when a part of it before a space is a protected file the engine could read instead', async () => {
    const lead = path.join(work, 'lead')
    fs.symlinkSync(path.join(data, '.env'), lead)
    fs.writeFileSync(`${lead} notes.md`, 'x')

    try {
      expect(await passes(`${lead} notes.md`)).toBe(false)
    } finally {
      fs.rmSync(lead)
      fs.rmSync(`${lead} notes.md`)
    }
  })

  it.runIf(process.platform === 'linux')('is refused in the kernel\'s own views (/proc)', async () => {
    expect(await passes('/proc/self/environ')).toBe(false)
  })
})
