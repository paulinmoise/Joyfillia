// JOYBOT: brief 275, slice 3, step 1 (the orchestrator's yes of 30 November 2026, on the Owner's four answers). Main
// decides which folder a conversation may work in, whoever proposes it: a Workspace's own folder or one of its copies,
// read by main from the add-on, each through main's own refusal, compared as a whole identity. Scratch folders only.
// Send-back 1 (the orchestrator's Windows run, review 292): the judge runs on real folders as the host it is on, so the
// Windows rules run on Windows; the rules on a typed path run as both systems on every machine; links are made as
// junctions, which Windows makes without a right (on other systems the kind is ignored: a symbolic link).
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, test } from 'vitest'

import { AGENT_FOLDER_MISSING, createWorkFolders, type Judgement, samePlace, STILL_SETTING_UP, typedWorkFolder, WORKSPACE_HOLDS_OWN } from './work-folders'

const made: string[] = []
const WINDOWS = process.platform === 'win32'

afterEach(() => {
  for (const folder of made.splice(0)) {fs.rmSync(folder, { recursive: true, force: true })}
})

/** A scratch place: a Workspace `w` with a copy, a subfolder, and a folder that is no Workspace. */
function scratch() {
  const root = fs.realpathSync.native(fs.mkdtempSync(path.join(os.tmpdir(), 'work-folders-')))
  made.push(root)
  const w = path.join(root, 'w')
  const copy = path.join(w, '.worktrees', 'session-0123abcd')
  const sub = path.join(w, 'src')
  const other = path.join(root, 'other')
  const data = path.join(root, 'data')

  for (const folder of [copy, sub, other, data]) {fs.mkdirSync(folder, { recursive: true })}

  return { root, w, copy, sub, other, data }
}

/** A junction on Windows (no right needed), a symbolic link elsewhere. */
const junction = (target: string, link: string) => fs.symlinkSync(target, link, 'junction')

const summary = (...folders: (null | string)[]) => ({
  reachable: true,
  workspaces: folders.map((folder, index) => ({ id: index + 1, name: `W${index}`, folder }))
})

const verdictOf = (judged: Judgement) => judged.verdict

function judgeWith(answer: () => Promise<unknown>, refuse: (folder: string) => Promise<void> = async () => {}, now = () => 0) {
  let reads = 0

  const folders = createWorkFolders({
    readWorkspaces: () => {
      reads++

      return answer()
    },
    refuse,
    platform: process.platform,
    now
  })

  return { judge: (cwd: unknown) => folders.judge(cwd).then(verdictOf), judged: folders.judge, again: folders.again, reads: () => reads }
}

test('a Workspace\'s own folder and its copies pass; a subfolder, another folder or a copy\'s subfolder do not', async () => {
  const { w, copy, sub, other } = scratch()
  const { judge } = judgeWith(async () => summary(w, null))

  assert.equal(await judge(w), 'yes')
  assert.equal(await judge(`${w}${path.sep}`), 'yes', 'the same folder, written with its last separator')
  assert.equal(await judge(copy), 'yes')
  assert.equal(await judge(sub), 'no', 'a subfolder is not a Workspace\'s folder')
  assert.equal(await judge(path.join(copy, 'x')), 'no')
  assert.equal(await judge(other), 'no')

  for (const name of ['session-0123abc', 'session-0123abcde', 'team-0123abcd', ...(WINDOWS ? [] : ['session-0123ABCD'])]) {
    const near = path.join(w, '.worktrees', name)
    fs.mkdirSync(near, { recursive: true })
    assert.equal(await judge(near), 'no', name)
  }

  const deeper = path.join(sub, '.worktrees', 'session-0123abcd')
  fs.mkdirSync(deeper, { recursive: true })
  assert.equal(await judge(deeper), 'no', 'a copy is the Workspace\'s own, not a subfolder\'s')
})

test('on Windows the folder is compared without regard to case, as the disk does', async () => {
  const { w } = scratch()
  const { judge } = judgeWith(async () => summary(w.toUpperCase()))

  assert.equal(await judge(WINDOWS ? w.toLowerCase() : w), WINDOWS ? 'yes' : 'no', 'elsewhere another case is another folder')

  for (const [a, b, platform, same] of [
    ['C:\\Users\\A\\W', 'c:\\users\\a\\w', 'win32', true],
    ['C:\\Users\\A\\W', 'C:\\Users\\A\\W2', 'win32', false],
    ['/home/a/W', '/home/a/w', 'linux', false],
    ['/home/a/W', '/home/a/W', 'darwin', true]
  ] as const) {
    assert.equal(samePlace(a, b, platform), same, `${a} ${b} ${platform}`)
  }
})

test('the engine is handed the real path judged: an alias to a Workspace hands on the Workspace\'s own folder', async () => {
  const { root, w } = scratch()
  const { judged } = judgeWith(async () => summary(w))

  const alias = path.join(root, 'alias-to-w')
  junction(w, alias)
  const answer = await judged(alias)
  assert.equal(answer.verdict, 'yes')
  assert.equal(answer.verdict === 'yes' && answer.folder.real, fs.realpathSync.native(w), 'never the alias')
})

test('a copy that leads elsewhere is refused, whether swapped before the check or after the conversation started', async () => {
  const { w, other, copy } = scratch()
  const { judge, judged, again } = judgeWith(async () => summary(w))

  // Swapped before: the copy is a junction to a folder outside the Workspace.
  const swapped = path.join(w, '.worktrees', 'session-feedbeef')
  junction(other, swapped)
  assert.equal(await judge(swapped), 'no')

  // Swapped after: the conversation started in the real copy; then the copy is replaced by a junction to another folder.
  const first = await judged(copy)
  assert.equal(first.verdict, 'yes')
  assert.equal(first.verdict === 'yes' && (await again(first.folder)).verdict, 'yes', 'unchanged, it passes again')
  // The real copy is moved aside, not deleted: a disk may give a deleted folder's number to the next one made.
  fs.renameSync(copy, `${copy}-aside`)
  junction(other, copy)
  assert.equal(first.verdict === 'yes' && (await again(first.folder)).verdict, 'no', 'the copy is no longer the folder judged')

  // A copy put back as a new folder at the same path is another folder too.
  fs.rmSync(copy, { recursive: true, force: true })
  fs.mkdirSync(copy)
  assert.equal(first.verdict === 'yes' && (await again(first.folder)).verdict, 'no')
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

// The orchestrator, after send-back 1: a listed Workspace that main's refusal turns down (the home folder made a
// Workspace before the add-on refused it) reads the add-on's own sentence for it (ledger, 30 November 2026, answer 4).
// Any other folder refused reads FOLDER_REFUSED; a copy of a Workspace is not the Workspace.
// Re-review 293, N8: and only when it is true, when main's refusal says the folder holds Joyfillia's own files
// (fs-ipc.ts HOLDS_OWN_FILES). A listed Workspace refused for anything else reads the general words.
test('a listed Workspace that main\'s refusal turns down says why in the add-on\'s words; any other refused folder does not', async () => {
  const { root, w, copy, other, data } = scratch()
  const holding = new Set([root, copy, other])

  const { judged } = judgeWith(async () => summary(w, root, data), async folder => {
    if (holding.has(folder)) {throw Object.assign(new Error('refused'), { holdsJoyfilliaOwnFiles: true })}

    if (folder === data) {throw new Error('refused for another reason')}
  })

  assert.deepEqual(await judged(root), { verdict: 'no', because: 'workspace-holds-own' })
  assert.deepEqual(await judged(data), { verdict: 'no' }, 'a listed Workspace refused for another reason')
  assert.deepEqual(await judged(copy), { verdict: 'no' }, 'a copy is not the Workspace')
  assert.deepEqual(await judged(other), { verdict: 'no' }, 'no Workspace')
  assert.equal(WORKSPACE_HOLDS_OWN, "A Workspace cannot be a folder that holds Joyfillia's own files. Choose another folder.")
})

test('a folder that is missing, a file, swapped while it is judged, or without a file id is refused', async () => {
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

  // A disk that gives every folder the file id 0 gives no identity to compare.
  fs.rmSync(w, { recursive: true })
  fs.mkdirSync(w)
  const realStat = fs.promises.stat
  const zero = judgeWith(async () => summary(w))

  fs.promises.stat = (async (target: fs.PathLike, options?: fs.StatOptions) => {
    const found = await realStat(target, options as never)

    return Object.assign(Object.create(Object.getPrototypeOf(found)), found, { ino: typeof found.ino === 'bigint' ? 0n : 0 })
  }) as typeof fs.promises.stat

  try {
    assert.equal(await zero.judge(w), 'no')
  } finally {
    fs.promises.stat = realStat
  }

  assert.equal(await zero.judge(w), 'yes', 'with its file id, the same folder passes')
})

test('main asks for an absolute folder as typed: the rules for Windows and for other systems, run on every machine', async () => {
  const { w } = scratch()
  const { judge, reads } = judgeWith(async () => summary(w))

  for (const typed of ['', ' ', 'w', `.${path.sep}w`, '~', `~${path.sep}w`, path.join(w, '..') + `${path.sep}..${path.sep}w`, ` ${w}`, `${w} `, `${w}\n`, `${w}\u0000`, 3, null, undefined, {}]) {
    assert.equal(await judge(typed), 'no', JSON.stringify(typed))
  }

  assert.equal(reads(), 0, 'a folder refused as typed asks the add-on nothing')

  const WINDOWS_TABLE: readonly (readonly [string, boolean])[] = [
    ['C:\\Users\\a\\W', true],
    ['C:/Users/a/W', true],
    ['c:\\W\\', true],
    ['C:W', false],
    ['C:', false],
    ['\\W', false],
    ['/W', false],
    ['\\\\server\\share\\W', false],
    ['//server/share/W', false],
    ['\\\\?\\C:\\W', false],
    ['\\\\.\\C:\\W', false],
    ['C:\\W\\..\\X', false],
    ['C:\\W\\.\\X', false],
    ['C:\\W/../X', false],
    ['~\\W', false],
    ['C:\\~a\\W', false],
    ['C:\\W ', false],
    [' C:\\W', false]
  ]

  const POSIX_TABLE: readonly (readonly [string, boolean])[] = [
    ['/home/a/W', true],
    ['/home/a/W/', true],
    ['home/a/W', false],
    ['C:\\W', false],
    ['~/W', false],
    ['/home/a/../W', false],
    ['/home/./W', false],
    ['/home/a/W ', false]
  ]

  for (const [typed, passes] of WINDOWS_TABLE) {assert.equal(typedWorkFolder(typed, 'win32'), passes, `win32 ${typed}`)}

  for (const platform of ['linux', 'darwin'] as const) {
    for (const [typed, passes] of POSIX_TABLE) {assert.equal(typedWorkFolder(typed, platform), passes, `${platform} ${typed}`)}
  }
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

test('the add-on is read at most once in two seconds, again at once after a failed read, and fresh once on a miss', async () => {
  const { w, other } = scratch()
  let clock = 0
  let fail = true
  let listedNow: string[] = [w]

  const { judge, reads } = judgeWith(async () => {
    if (fail) {throw new Error('not yet')}

    return summary(...listedNow)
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

  // A Workspace made a moment ago: the list kept does not have it, so one fresh read is made before "no".
  listedNow = [w, other]
  assert.equal(await judge(other), 'yes')
  assert.equal(reads(), 5)
  // A folder that is no Workspace costs one fresh read, and is refused.
  assert.equal(await judge(path.join(w, 'src')), 'no')
  assert.equal(reads(), 6)
})

// Brief 275, slice 3, step 3, slice 2 (the orchestrator's go of 30 November 2026): an Agent's own chat works in its own
// folder, which the add-on lists in `/summary` `agents` (agent_folders.py). It passes exactly as itself: never a
// subfolder, never a copy, never `Agents` itself; the real path is handed on; it is judged again when something runs.
const withAgents = (workspaces: (null | string)[], agents: Record<string, null | string>) => ({
  ...summary(...workspaces),
  agents: Object.entries(agents).map(([id, folder]) => ({ id, folder }))
})

/** `<root>/home/Joyfillia/Agents/<names>` as the add-on makes them. */
function agentsIn(root: string, ...names: string[]) {
  const agents = path.join(root, 'home', 'Joyfillia', 'Agents')

  for (const name of names) {fs.mkdirSync(path.join(agents, name), { recursive: true })}

  return agents
}

test('an Agent\'s own folder passes exactly as itself: not a subfolder, a copy, `Agents` itself, or an Agent listed without one', async () => {
  const { root, w } = scratch()
  const agents = agentsIn(root, 'default', 'frank', 'con (Agent)', 'shema')
  const frank = path.join(agents, 'frank')
  const copy = path.join(frank, '.worktrees', 'session-0123abcd')
  fs.mkdirSync(copy, { recursive: true })
  fs.mkdirSync(path.join(frank, 'src'))

  const { judge, judged, again } = judgeWith(async () =>
    withAgents([w], { default: path.join(agents, 'default'), frank, con: path.join(agents, 'con (Agent)'), shema: null }))

  assert.equal(await judge(path.join(agents, 'default')), 'yes')
  assert.equal(await judge(frank), 'yes')
  assert.equal(await judge(`${frank}${path.sep}`), 'yes', 'the same folder, written with its last separator')
  assert.equal(await judge(path.join(agents, 'con (Agent)')), 'yes')
  assert.equal(await judge(path.join(frank, 'src')), 'no', 'a subfolder is not the Agent\'s folder')
  assert.equal(await judge(copy), 'no', 'an Agent\'s folder has no copies')
  assert.equal(await judge(agents), 'no', '`Agents` itself is no Agent\'s folder')
  assert.equal(await judge(path.join(agents, 'shema')), 'no', 'an Agent listed without a folder lists none')
  assert.equal(await judge(w), 'yes', 'the Workspaces still pass beside the Agents')

  // The real path is handed on, never an alias; and it is judged again when something runs in it.
  const alias = path.join(root, 'alias-to-frank')
  junction(frank, alias)
  const first = await judged(alias)
  assert.equal(first.verdict === 'yes' && first.folder.real, fs.realpathSync.native(frank))
  assert.equal(first.verdict === 'yes' && (await again(first.folder)).verdict, 'yes', 'unchanged, it passes again')
  fs.renameSync(frank, `${frank}-aside`)
  junction(w, frank)
  assert.equal(first.verdict === 'yes' && (await again(first.folder)).verdict, 'no', 'swapped for a junction after it started')
})

test('an Agent\'s listed folder whose real path is not itself is refused: `Agents` turned into a junction leads nowhere', async () => {
  const { root, w } = scratch()
  // The home folder as a Workspace would be: the folder `Agents` is turned into a junction to.
  const home = path.join(root, 'home')
  fs.mkdirSync(path.join(home, 'Joyfillia'), { recursive: true })
  fs.mkdirSync(path.join(home, 'frank'))
  const agents = path.join(home, 'Joyfillia', 'Agents')
  junction(home, agents)
  const frank = path.join(agents, 'frank')

  const { judge } = judgeWith(async () => withAgents([w], { frank }))

  assert.equal(await judge(frank), 'no', 'listed through a junction')
  assert.deepEqual(await judgeWith(async () => withAgents([w], { frank })).judged(frank), { verdict: 'no', because: 'agent-folder' })
  assert.equal(await judge(path.join(home, 'frank')), 'no', 'nor where the junction leads')
})

test('an Agent\'s folder passes main\'s own refusal too, and is never read as a Workspace that holds Joyfillia\'s own files', async () => {
  const { root, w } = scratch()
  const agents = agentsIn(root, 'frank', 'shema')
  const frank = path.join(agents, 'frank')
  const shema = path.join(agents, 'shema')
  const asked: string[] = []

  const { judged } = judgeWith(async () => withAgents([w], { frank, shema }), async folder => {
    asked.push(folder)

    if (folder === frank) {throw Object.assign(new Error('refused'), { holdsJoyfilliaOwnFiles: true })}
  })

  assert.deepEqual(await judged(frank), { verdict: 'no', because: 'agent-folder' }, 'the Workspace sentence is not about an Agent')
  assert.equal((await judged(shema)).verdict, 'yes')
  assert.deepEqual(asked, [frank, shema])
})

test('an answer without Agents, or with Agents written wrong, still judges the Workspaces and lets no Agent\'s folder pass', async () => {
  const { root, w } = scratch()
  const agents = agentsIn(root, 'frank')
  const frank = path.join(agents, 'frank')

  for (const wrong of [undefined, null, 'frank', { frank }, { id: 'frank', folder: frank }, [frank], [{ id: 'frank' }], [{ id: 'frank', folder: 7 }], [{ id: 'frank', folder: '' }]]) {
    const { judge } = judgeWith(async () => ({ ...summary(w), agents: wrong }))
    assert.equal(await judge(w), 'yes', JSON.stringify(wrong))
    assert.equal(await judge(frank), 'no', JSON.stringify(wrong))
  }
})

// Review 295, point 4: an Agent's own folder that main turns down (gone, swapped, refused) reads the folder sentence
// proposed for step 3, never FOLDER_REFUSED, which speaks of Workspaces. Only a folder the add-on lists for an Agent.
test('an Agent\'s listed folder that is gone or no longer the one judged is refused with the Agent folder\'s words', async () => {
  const { root, w } = scratch()
  const agents = agentsIn(root, 'frank')
  const frank = path.join(agents, 'frank')
  const { judged, again } = judgeWith(async () => withAgents([w], { frank, gone: path.join(agents, 'gone') }))

  assert.deepEqual(await judged(path.join(agents, 'gone')), { verdict: 'no', because: 'agent-folder' }, 'never made, or deleted')
  assert.deepEqual(await judged(`${path.join(agents, 'gone')}${path.sep}`), { verdict: 'no', because: 'agent-folder' })
  assert.deepEqual(await judged(path.join(frank, 'src')), { verdict: 'no' }, 'a subfolder is no Agent\'s folder')
  assert.deepEqual(await judged(path.join(root, 'other')), { verdict: 'no' })

  const first = await judged(frank)
  assert.equal(first.verdict, 'yes')
  fs.renameSync(frank, path.join(root, 'aside'))
  assert.deepEqual(first.verdict === 'yes' && (await again(first.folder)), { verdict: 'no', because: 'agent-folder' }, 'deleted')
  fs.mkdirSync(frank)
  assert.deepEqual(first.verdict === 'yes' && (await again(first.folder)), { verdict: 'no', because: 'agent-folder' }, 'made again: another folder')
  assert.equal(AGENT_FOLDER_MISSING, 'Joyfillia could not make a folder for this Agent. Check that your home folder has room, then try again.')
})


// Brief 275, step 4, part A (the orchestrator's go of 30 November 2026): an existing chat whose Agent's folder was
// deleted goes on. Main finds the Agent by the place the add-on lists for it (`place`, also while the folder is gone),
// asks the add-on to make it (`make_folder`: only the add-on makes it, on the person's turn), then judges it afresh, as a
// new chat's folder is. A Workspace's folder is never made again; a link planted at the place is refused.
test('an Agent\'s deleted folder is made again by the add-on and judged afresh; a Workspace\'s never; a link at its place is refused', async () => {
  const { root, w } = scratch()
  const agents = agentsIn(root, 'frank')
  const frank = path.join(agents, 'frank')
  const asked: (string | undefined)[] = []
  let makes = true

  const folders = createWorkFolders({
    // A stand-in for the add-on: it makes the folder only when asked for that Agent, and lists whatever is at the place,
    // a link too (the worst an add-on could answer): main's own rule must refuse it.
    readWorkspaces: async (makeFolder?: string) => {
      asked.push(makeFolder)

      if (makeFolder === 'frank' && makes && !fs.existsSync(frank)) {fs.mkdirSync(frank)}

      return { ...summary(w), agents: [{ id: 'frank', folder: fs.existsSync(frank) ? frank : null, place: frank }] }
    },
    refuse: async () => {},
    platform: process.platform
  })

  const first = await folders.judge(frank)
  assert.ok(first.verdict === 'yes')
  fs.renameSync(frank, path.join(root, 'aside-1'))
  assert.deepEqual(await folders.again(first.folder), { verdict: 'no', because: 'agent-folder' }, 'gone: the Agent\'s words, by its place')
  assert.deepEqual(await folders.judge(frank), { verdict: 'no', because: 'agent-folder' })
  assert.ok(!asked.includes('frank'), 'judging never makes a folder')

  const remade = await folders.remade(frank)
  assert.ok(remade.verdict === 'yes', remade.verdict)
  assert.ok(fs.statSync(frank).isDirectory())
  assert.equal(remade.folder.real, frank)
  assert.notEqual(remade.folder.ino, first.folder.ino, 'the new folder, by its own identity')
  assert.deepEqual(asked.filter(Boolean), ['frank'], 'the add-on is asked for that Agent, once')

  // The add-on cannot make it: refused, with the Agent's words.
  fs.renameSync(frank, path.join(root, 'aside-2'))
  makes = false
  assert.deepEqual(await folders.remade(frank), { verdict: 'no', because: 'agent-folder' })

  // A link planted where the folder goes: refused, even listed, and nothing is made through it.
  junction(path.join(root, 'aside-2'), frank)
  makes = true
  assert.deepEqual(await folders.remade(frank), { verdict: 'no', because: 'agent-folder' })
  assert.deepEqual(fs.readdirSync(path.join(root, 'aside-2')), [])
  fs.unlinkSync(frank)

  // A Workspace's folder deleted and made again by someone is never taken as the folder judged, and nothing is asked.
  fs.mkdirSync(frank)
  asked.length = 0
  fs.renameSync(w, path.join(root, 'aside-w'))
  fs.mkdirSync(w)
  assert.deepEqual(await folders.remade(w), { verdict: 'no' })
  assert.deepEqual(await folders.remade(path.join(frank, 'src')), { verdict: 'no' }, 'a subfolder of the place is no Agent\'s folder')
  assert.deepEqual(await folders.remade(7 as unknown as string), { verdict: 'no' })
  assert.deepEqual(asked.filter(Boolean), [])
})

test('main asks the add-on to make a folder only for an Agent\'s id as the engine names one', async () => {
  const { root, w } = scratch()
  const odd = path.join(agentsIn(root), 'odd')
  const asked: unknown[] = []

  for (const id of ['../x', 'Frank', '', 'a/b', 'x'.repeat(65), 7, null]) {
    const folders = createWorkFolders({
      readWorkspaces: async (makeFolder?: string) => {
        asked.push(makeFolder)

        return { ...summary(w), agents: [{ id, folder: null, place: odd }] }
      },
      refuse: async () => {},
      platform: process.platform
    })

    assert.deepEqual(await folders.remade(odd), { verdict: 'no' }, String(id))
  }

  assert.deepEqual(asked.filter(made => made !== undefined), [])
})

// Review 297 (F2): only a folder that is not there is made again. Another real folder put at the place (a new identity)
// stays refused, as a Workspace's does, and nothing is asked of the add-on.
test('an Agent\'s folder swapped for another real folder at its place is refused, never made or taken as its folder', async () => {
  const { root, w } = scratch()
  const agents = agentsIn(root, 'frank')
  const frank = path.join(agents, 'frank')
  const asked: (string | undefined)[] = []

  const folders = createWorkFolders({
    readWorkspaces: async (makeFolder?: string) => {
      asked.push(makeFolder)

      return { ...summary(w), agents: [{ id: 'frank', folder: frank, place: frank }] }
    },
    refuse: async () => {},
    platform: process.platform
  })

  const first = await folders.judge(frank)
  assert.ok(first.verdict === 'yes')
  fs.renameSync(frank, path.join(root, 'aside'))
  fs.mkdirSync(frank)
  assert.deepEqual(await folders.again(first.folder), { verdict: 'no', because: 'agent-folder' })
  assert.deepEqual(await folders.remade(frank), { verdict: 'no', because: 'agent-folder' })
  assert.deepEqual(asked.filter(Boolean), [])
})

// Review 297 (F1): one make at a time per Agent, and after a make that failed, a wait before the add-on is asked again.
test('the add-on is asked to make an Agent\'s folder once at a time, and not again soon after a make that failed', async () => {
  const { root, w } = scratch()
  const frank = path.join(agentsIn(root), 'frank')
  const asked: (string | undefined)[] = []
  let clock = 0

  let answer: () => void = () => {}

  const folders = createWorkFolders({
    readWorkspaces: async (makeFolder?: string) => {
      asked.push(makeFolder)

      if (makeFolder !== undefined) {await new Promise<void>(resolve => { answer = resolve })}

      return { ...summary(w), agents: [{ id: 'frank', folder: null, place: frank }] }
    },
    refuse: async () => {},
    platform: process.platform,
    now: () => clock
  })

  const makes = () => asked.filter(Boolean).length
  const both = [folders.remade(frank), folders.remade(frank)]
  await new Promise(resolve => setTimeout(resolve, 20))
  assert.equal(makes(), 1, 'one make in flight for both')
  answer()
  assert.deepEqual(await Promise.all(both), [{ verdict: 'no', because: 'agent-folder' }, { verdict: 'no', because: 'agent-folder' }])

  for (const at of [1, 4999]) {
    clock = at
    assert.deepEqual(await folders.remade(frank), { verdict: 'no', because: 'agent-folder' })
  }

  assert.equal(makes(), 1, 'not asked again soon after it failed')
  clock = 5001
  const later = folders.remade(frank)
  await new Promise(resolve => setTimeout(resolve, 20))
  answer()
  assert.equal((await later).verdict, 'no')
  assert.equal(makes(), 2, 'asked again after the wait')
})

// Review 297 (F3a, F3c): an Agent listed with a folder and no place is never asked for (no id to ask with); a place is
// compared as the system compares names, so on a system that tells case apart another spelling is not the place.
test('nothing is asked for an Agent listed with no place, nor for another spelling of a place on a system that tells case apart', async () => {
  const { root, w } = scratch()
  const agents = agentsIn(root)
  const frank = path.join(agents, 'frank')
  const asked: (string | undefined)[] = []

  const noPlace = createWorkFolders({
    readWorkspaces: async (makeFolder?: string) => {
      asked.push(makeFolder)

      return { ...summary(w), agents: [{ id: 'frank', folder: frank }] }
    },
    refuse: async () => {},
    platform: process.platform
  })

  assert.deepEqual(await noPlace.remade(frank), { verdict: 'no', because: 'agent-folder' })

  const posix = createWorkFolders({
    readWorkspaces: async (makeFolder?: string) => {
      asked.push(makeFolder)

      return { ...summary(w), agents: [{ id: 'frank', folder: null, place: '/home/x/Joyfillia/Agents/frank' }] }
    },
    refuse: async () => {},
    platform: 'linux'
  })

  assert.deepEqual(await posix.remade('/home/x/Joyfillia/Agents/Frank'), { verdict: 'no' })
  assert.deepEqual(asked.filter(made => made !== undefined), [])
})

// Brief 282, slice 6b (the Owner's yes of 6 December 2026, item 6): where a conversation works, for the Approval window's
// line under the Agent's name. Read from the add-on's list on main's side, by the folder main recorded and judged.
test('the place of a judged folder: its Workspace by name (a copy too), an Agent\'s own folder, or none', async () => {
  const { root, w, copy, sub, other } = scratch()
  const frank = path.join(root, 'Agents', 'frank')

  fs.mkdirSync(frank, { recursive: true })

  const folders = createWorkFolders({
    readWorkspaces: async () => ({ ...summary(other, w), agents: [{ id: 'frank', folder: frank, place: frank }] }),
    refuse: async () => {},
    platform: process.platform
  })

  assert.deepEqual(await folders.placeOf(w), { workspace: 'W1' })
  assert.deepEqual(await folders.placeOf(copy), { workspace: 'W1' })
  assert.deepEqual(await folders.placeOf(other), { workspace: 'W0' })
  assert.deepEqual(await folders.placeOf(frank), { own: true })
  assert.equal(await folders.placeOf(sub), null)
  assert.equal(await folders.placeOf(root), null)

  const unread = createWorkFolders({ readWorkspaces: async () => { throw new Error('no add-on') }, refuse: async () => {}, platform: process.platform })

  assert.equal(await unread.placeOf(w), null)

  // A Workspace row with no name or a name that is not text gives a Workspace with no name: the window shows no line.
  const nameless = createWorkFolders({ readWorkspaces: async () => ({ reachable: true, workspaces: [{ id: 1, folder: w, name: 5 }] }), refuse: async () => {}, platform: process.platform })

  assert.deepEqual(await nameless.placeOf(w), { workspace: '' })
})
