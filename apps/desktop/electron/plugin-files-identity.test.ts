// JOYBOT: `ctx.files` takes a file for the checked one only when its whole identity matches (brief 281). On Windows
// `ino` is often above 2^53, where an ordinary number rounds: a checked file swapped, between the check and the open,
// for one whose `ino` differs only below that would read as the same file and be written or read in its place.
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { createPluginFiles, type PluginFiles } from './plugin-files'

let scratch: string
let vault: string
let files: PluginFiles

beforeEach(() => {
  scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-plugin-files-identity-')))
  vault = path.join(scratch, 'Vault')
  fs.mkdirSync(path.join(scratch, '.hermes'), { recursive: true })
  fs.mkdirSync(path.join(vault, 'notes'), { recursive: true })
  fs.writeFileSync(path.join(vault, 'notes', 'a.md'), '# A\n')
  files = createPluginFiles({
    userDataDir: () => path.join(scratch, 'userData'),
    protectedRoots: () => [path.join(scratch, '.hermes')],
    trashItem: target => fs.promises.rm(target, { recursive: true })
  })
})

afterEach(() => {
  vi.restoreAllMocks()
  fs.rmSync(scratch, { recursive: true, force: true })
})

type Ino = { big: bigint; num: number }

const whole = (stat: fs.BigIntStats) => `${stat.dev}:${stat.ino}`

// Stands in for the disk: the file at `target` answers `checked` until it is opened and `swapped` after, whole when
// asked for whole and rounded as an ordinary number otherwise. The file is known by its real whole identity.
async function swapAtOpen(target: string, checked: Ino, swapped: Ino) {
  const realId = whole(fs.lstatSync(target, { bigint: true }))
  const probe = await fs.promises.open(target, 'r')
  const handles = Object.getPrototypeOf(probe) as fs.promises.FileHandle
  await probe.close()
  let opened = false

  const answer = <T extends object>(stat: T, ino: Ino, options?: fs.StatOptions): T =>
    Object.assign(Object.create(Object.getPrototypeOf(stat)), stat, { ino: options?.bigint ? ino.big : ino.num })

  const lstat = fs.promises.lstat.bind(fs.promises) as (
    target: fs.PathLike,
    options?: fs.StatOptions
  ) => Promise<fs.BigIntStats | fs.Stats>

  vi.spyOn(fs.promises, 'lstat').mockImplementation((async (asked: fs.PathLike, options?: fs.StatOptions) => {
    const stat = await lstat(asked, options)
    const isTarget = whole((await lstat(asked, { bigint: true })) as fs.BigIntStats) === realId

    return isTarget ? answer(stat, opened ? swapped : checked, options) : stat
  }) as never)

  const handleStat = handles.stat as (this: fs.promises.FileHandle, options?: fs.StatOptions) => Promise<object>

  vi.spyOn(handles, 'stat').mockImplementation(async function (this: fs.promises.FileHandle, options?: fs.StatOptions) {
    const stat = await handleStat.call(this, options)
    const isTarget = whole((await handleStat.call(this, { bigint: true })) as fs.BigIntStats) === realId

    if (!isTarget) {
      return stat
    }

    opened = true

    return answer(stat, swapped, options)
  } as never)
}

async function grantVault(): Promise<string> {
  const granted = await files.addGrant('plexus', vault)

  expect(granted.ok).toBe(true)

  return (granted as { folder: { id: string } }).folder.id
}

describe('a file swapped for one with a near identity', () => {
  // 2^60 and 2^60 + 1 are one ordinary number, 2^60.
  const checked = { big: 2n ** 60n, num: 2 ** 60 }
  const swapped = { big: 2n ** 60n + 1n, num: 2 ** 60 }

  it('is not written in place of the checked file', async () => {
    const id = await grantVault()
    const target = path.join(vault, 'notes', 'a.md')
    await swapAtOpen(target, checked, swapped)

    expect(await files.run('plexus', { op: 'writeText', folder: id, path: 'notes/a.md', text: 'x' })).toMatchObject({
      ok: false,
      error: 'outside-folder'
    })
    vi.restoreAllMocks()
    expect(fs.readFileSync(target, 'utf8')).toBe('# A\n')
  })

  it('is not read in place of the checked file', async () => {
    const id = await grantVault()
    await swapAtOpen(path.join(vault, 'notes', 'a.md'), checked, swapped)

    expect(await files.run('plexus', { op: 'readText', folder: id, path: 'notes/a.md' })).toMatchObject({
      ok: false,
      error: 'outside-folder'
    })
  })

  it('the same file, read whole, is still the checked one', async () => {
    const id = await grantVault()
    await swapAtOpen(path.join(vault, 'notes', 'a.md'), checked, checked)

    expect(await files.run('plexus', { op: 'writeText', folder: id, path: 'notes/a.md', text: 'x' })).toMatchObject({
      ok: true
    })
    expect(await files.run('plexus', { op: 'readText', folder: id, path: 'notes/a.md' })).toMatchObject({
      ok: true,
      text: 'x'
    })
  })
})
