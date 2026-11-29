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

import { HARD_LINK_BLOCKED, JOYFILLIA_DATA_BLOCKED, refuseDataFolder, registerFsIpc } from './fs-ipc'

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

  // Review 264, finding 6: a file with a second name outside the data folder is still refused, since its other names
  // cannot be asked, but in words of its own. Seen by a name inside the data folder, it is the data folder's refusal.
  it('refuses a file with a second hard link, in its own words unless a name in the data folder shows', async () => {
    const hard = path.join(work, 'copy.yaml')
    fs.linkSync(path.join(data, 'config.yaml'), hard)
    const twice = path.join(work, 'twice.md')
    fs.writeFileSync(twice, 'x')
    fs.linkSync(twice, path.join(work, 'twice-again.md'))
    const viaLink = path.join(work, 'via-link.md')
    fs.symlinkSync(twice, viaLink)

    for (const target of [hard, twice, viaLink]) {
      const refusal = writeText(target)

      await expect(refusal, target).rejects.toThrow(HARD_LINK_BLOCKED)
      await expect(refusal, target).rejects.not.toThrow(JOYFILLIA_DATA_BLOCKED)
    }

    await expect(writeText(path.join(data, 'config.yaml'))).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    expect(fs.readFileSync(path.join(data, 'config.yaml'), 'utf8')).toBe('low: on\n')
    expect(fs.readFileSync(twice, 'utf8')).toBe('x')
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

  // Brief 281: on Windows a folder's `ino` is often above 2^53, where an ordinary number rounds, so two folders side
  // by side could read as one and a Workspace beside the data folder was refused. Read whole, they differ; a folder
  // with the data folder's own identity (a mount, a junction, another spelling) is still the data folder.
  it('tells folders apart by their whole identity, and still knows the data folder under another name', async () => {
    const mirror = path.join(scratch, 'mirror')
    fs.mkdirSync(mirror)
    // The data folder's `dev` as each reading gives it, and the whole `ino` beside what an ordinary number reads of
    // it: 2^60 and 2^60 + 1 are one number, 2^60.
    const dev = { big: fs.statSync(data, { bigint: true }).dev, num: fs.statSync(data).dev }
    const near = { big: 2n ** 60n, num: 2 ** 60 }
    const beside = { big: 2n ** 60n + 1n, num: 2 ** 60 }
    // Each folder is known by its real whole identity, not by a spelling: the guard asks under whichever spelling it
    // resolved (on Windows a short name such as RUNNER~1 and its long name are one folder).
    const real = (stat: fs.BigIntStats) => `${stat.dev}:${stat.ino}`
    const ids = new Map<string, typeof near>()

    for (const [folder, ino] of [
      [data, near],
      [mirror, near],
      [work, beside]
    ] as const) {
      ids.set(real(fs.statSync(folder, { bigint: true })), ino)
    }

    const original = fs.promises.stat.bind(fs.promises) as (
      target: fs.PathLike,
      options?: fs.StatOptions
    ) => Promise<fs.BigIntStats | fs.Stats>

    const spy = vi.spyOn(fs.promises, 'stat').mockImplementation((async (
      target: fs.PathLike,
      options?: fs.StatOptions
    ) => {
      const asked = await original(target, options)
      const ino = ids.get(real((await original(target, { bigint: true })) as fs.BigIntStats))

      if (!ino) {
        return asked
      }

      // What the disk answers: whole when asked for whole, rounded as an ordinary number otherwise.
      const answer = options?.bigint ? { dev: dev.big, ino: ino.big } : { dev: dev.num, ino: ino.num }

      return Object.assign(Object.create(Object.getPrototypeOf(asked)), asked, answer)
    }) as never)

    try {
      const target = path.join(work, 'BESIDE.md')

      await expect(writeText(target, 'beside')).resolves.toEqual({ path: target })
      expect(fs.readFileSync(target, 'utf8')).toBe('beside')
      await expect(writeText(path.join(mirror, 'joybot-low-off'))).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
      await expect(writeText(path.join(data, 'joybot-low-off'))).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
      expect(fs.existsSync(path.join(mirror, 'joybot-low-off'))).toBe(false)
      expect(fs.existsSync(path.join(data, 'joybot-low-off'))).toBe(false)
    } finally {
      spy.mockRestore()
    }
  })

  it('still writes a file in a Workspace, as the file preview saves one', async () => {
    const target = path.join(work, 'IDEA.md')

    await expect(writeText(target, 'hello')).resolves.toEqual({ path: target })
    expect(fs.readFileSync(target, 'utf8')).toBe('hello')
  })
})
