// JOYBOT: brief 275, slice 3, step 1 (the orchestrator's yes of 30 November 2026, on the Owner's four answers). Main
// decides which folder a conversation may work in, whoever proposes it: a Workspace's own folder or one of its copies,
// read by main from the add-on, each through main's own refusal, compared as a whole identity. Scratch folders only.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, test } from 'vitest'

import { createWorkFolders, STILL_SETTING_UP, typedWorkFolder } from './work-folders'

const made: string[] = []

afterEach(() => {
  for (const folder of made.splice(0)) {fs.rmSync(folder, { recursive: true, force: true })}
})

/** A scratch place: a Workspace `w` with a copy, a subfolder, and a folder that is no Workspace. */
function scratch() {
  const root = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'work-folders-')))
  made.push(root)
  const w = path.join(root, 'w')
  const copy = path.join(w, '.worktrees', 'session-0123abcd')
  const sub = path.join(w, 'src')
  const other = path.join(root, 'other')
  const data = path.join(root, 'data')

  for (const folder of [copy, sub, other, data]) {fs.mkdirSync(folder, { recursive: true })}

  return { root, w, copy, sub, other, data }
}

const summary = (...folders: (null | string)[]) => ({
  reachable: true,
  workspaces: folders.map((folder, index) => ({ id: index + 1, name: `W${index}`, folder }))
})

function judgeWith(answer: () => Promise<unknown>, refuse: (folder: string) => Promise<void> = async () => {}, now = () => 0) {
  let reads = 0

  const folders = createWorkFolders({
    readWorkspaces: () => {
      reads++

      return answer()
    },
    refuse,
    platform: 'linux',
    now
  })

  return { judge: folders.judge, reads: () => reads }
}

test('a Workspace\'s own folder and its copies pass; a subfolder, another folder or a copy\'s subfolder do not', async () => {
  const { w, copy, sub, other } = scratch()
  const { judge } = judgeWith(async () => summary(w, null))

  assert.equal(await judge(w), 'yes')
  assert.equal(await judge(`${w}/`), 'yes', 'the same folder, written with its last slash')
  assert.equal(await judge(copy), 'yes')
  assert.equal(await judge(sub), 'no', 'a subfolder is not a Workspace\'s folder')
  assert.equal(await judge(path.join(copy, 'x')), 'no')
  assert.equal(await judge(other), 'no')

  for (const name of ['session-0123abc', 'session-0123ABCD', 'session-0123abcde', 'team-0123abcd']) {
    const near = path.join(w, '.worktrees', name)
    fs.mkdirSync(near, { recursive: true })
    assert.equal(await judge(near), 'no', name)
  }

  const deeper = path.join(sub, '.worktrees', 'session-0123abcd')
  fs.mkdirSync(deeper, { recursive: true })
  assert.equal(await judge(deeper), 'no', 'a copy is the Workspace\'s own, not a subfolder\'s')
})

test('the folder is compared by what it is: a link to a Workspace is it; a copy that leads elsewhere is not', async () => {
  const { root, w, other } = scratch()
  const { judge } = judgeWith(async () => summary(w))

  const link = path.join(root, 'link-to-w')
  fs.symlinkSync(w, link)
  assert.equal(await judge(link), 'yes', 'the same folder by another name')

  // A copy swapped for a link (a junction on Windows) to a folder outside the Workspace.
  const swapped = path.join(w, '.worktrees', 'session-feedbeef')
  fs.symlinkSync(other, swapped)
  assert.equal(await judge(swapped), 'no')
})

test('every folder passes main\'s own refusal, whoever listed it: a Workspace that is Joyfillia\'s folder or holds it is refused', async () => {
  const { root, w, data } = scratch()
  const asked: string[] = []

  const { judge } = judgeWith(async () => summary(w, data, root), async folder => {
    asked.push(folder)

    if (folder === data || folder === root) {throw new Error('refused')}
  })

  assert.equal(await judge(data), 'no')
  assert.equal(await judge(root), 'no', 'the folder that holds the data folder')
  assert.equal(await judge(w), 'yes')
  assert.deepEqual(asked, [data, root, w], 'the refusal is asked of the folder as it is, every time')
})

test('a folder that is missing, a file, or swapped while it is judged is refused', async () => {
  const { root, w } = scratch()
  const file = path.join(root, 'file.txt')
  fs.writeFileSync(file, 'x')
  const { judge } = judgeWith(async () => summary(w, file, path.join(root, 'gone')))

  assert.equal(await judge(path.join(root, 'gone')), 'no')
  assert.equal(await judge(file), 'no')

  // While main's refusal is asked, the Workspace's folder is moved away and another put in its place.
  const swapping = judgeWith(async () => summary(w), async () => {
    fs.renameSync(w, `${w}-moved`)
    fs.mkdirSync(w)
  })

  assert.equal(await swapping.judge(w), 'no', 'the folder sent is not the one judged')
})

test('main asks for an absolute folder as typed: nothing the engine would read another way', async () => {
  const { w } = scratch()
  const { judge, reads } = judgeWith(async () => summary(w))

  for (const typed of ['', ' ', 'w', './w', '~', '~/w', `${w}/../w`, `${w}/./`, ` ${w}`, `${w} `, `${w}\n`, `${w}\u0000`, 3, null, undefined, {}]) {
    assert.equal(await judge(typed), 'no', JSON.stringify(typed))
  }

  assert.equal(reads(), 0, 'a folder refused as typed asks the add-on nothing')

  for (const [typed, passes] of [
    ['C:\\Users\\a\\W', true],
    ['C:/Users/a/W', true],
    ['c:\\W\\', true],
    ['C:W', false],
    ['\\\\server\\share\\W', false],
    ['\\\\?\\C:\\W', false],
    ['\\\\.\\C:\\W', false],
    ['C:\\W\\..\\X', false],
    ['C:\\W\\.\\X', false],
    ['~\\W', false],
    ['/W', false]
  ] as const) {
    assert.equal(typedWorkFolder(typed, 'win32'), passes, typed)
  }

  assert.equal(typedWorkFolder('/home/a/W', 'linux'), true)
  assert.equal(typedWorkFolder('C:\\W', 'linux'), false)
})

test('when main cannot read the add-on\'s Workspaces, nothing passes, and the person reads that Joyfillia is still setting up', async () => {
  const { w } = scratch()

  assert.equal(STILL_SETTING_UP, 'Joyfillia is still setting up. Try again in a moment.')

  for (const answer of [
    async () => { throw new Error('ECONNREFUSED') },
    async () => ({ reachable: false }),
    async () => ({ reachable: true }),
    async () => ({ reachable: true, workspaces: 'x' }),
    async () => null,
    async () => 'html'
  ]) {
    assert.equal(await judgeWith(answer).judge(w), 'setting-up')
  }

  // A Workspace row that is not one is left out; the others still count.
  const { judge } = judgeWith(async () => ({ reachable: true, workspaces: [null, { id: 2 }, { folder: 7 }, { id: 3, folder: w }] }))
  assert.equal(await judge(w), 'yes')
})

test('the add-on is read at most once in two seconds, and again at once after a failed read', async () => {
  const { w } = scratch()
  let clock = 0
  let fail = true

  const { judge, reads } = judgeWith(async () => {
    if (fail) {throw new Error('not yet')}

    return summary(w)
  }, undefined, () => clock)

  assert.equal(await judge(w), 'setting-up')
  fail = false
  assert.equal(await judge(w), 'yes')
  assert.equal(await judge(w), 'yes')
  assert.equal(reads(), 2, 'a failed read is not kept')

  clock = 1999
  assert.equal(await judge(w), 'yes')
  assert.equal(reads(), 2)

  clock = 2000
  assert.equal(await judge(w), 'yes')
  assert.equal(reads(), 3)

  // Two judged at once share one read.
  clock = 5000
  await Promise.all([judge(w), judge(w)])
  assert.equal(reads(), 4)
})
