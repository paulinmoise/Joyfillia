// Git ops backing the coding rail + Codex-style review pane. Built on `simple-git`
// (a maintained wrapper around the system git binary — same git the rest of the
// app shells to, no native build) so we read structured status()/diffSummary()
// results instead of hand-parsing porcelain. Reads degrade to null/empty on a
// non-repo / remote backend; mutations reject so the renderer can toast.

import { execFile } from 'node:child_process'
import fs from 'node:fs/promises'
import path from 'node:path'

import { isGitEnvKey } from '@simple-git/argv-parser'
import { simpleGit } from 'simple-git'

import {
  carefulGitArgsIn,
  carefulGitEnvFor,
  carefulGitSettingsIn,
  NO_SUBMODULES,
  refFromWindow
} from './git-careful'
import { ghTarget, ownerPush } from './git-owner-remote'
import { type GitGuard, type GitPlace, NO_WINDOW, PIN_SETTINGS, pinned, pinnedEnv, pinRepo } from './git-place'
import { resolveRequestedPathForIpc } from './hardening'
import {
  execFolderGit,
  fullPathOutside,
  gitHostFolder,
  gitLevel,
  type GitLevel,
  NO_LAZY_FETCH_ENV,
  noConsoleGitEnv,
  simpleGitPlacement,
  windowsGitHost
} from './no-console-git'
import { PLACE_BLOCKED } from './place-words'
import { pathTools } from './plugin-files-guards'
import { lstatOrNull, realpathOrNull } from './plugin-files-ops'

const COMMIT_CONTEXT_DIFF_MAX_CHARS = 120_000
const COMMIT_CONTEXT_UNTRACKED_MAX = 80
const REVIEW_FILE_CAP = 2_000
const UNTRACKED_LINE_COUNT_CONCURRENCY = 16
const UNTRACKED_LINE_COUNT_MAX_BYTES = 1024 * 1024

// simple-git validates a custom binary path against an ASCII whitelist
// (`/^([a-z]:)?([a-z0-9/.\_~-]+)$/i`). Everything outside it is "restricted": a
// space in the default `C:\Program Files\Git\...`, the parentheses in
// `Program Files (x86)`, the accented user name in `C:\Users\João\...`. Without
// `unsafe.allowUnsafeCustomBinary` simple-git THROWS on such a path.

// simple-git 4 strips every guarded variable (any `GIT_*`, plus EDITOR, VISUAL,
// PAGER, PREFIX, SSH_ASKPASS) from the environment git runs with, and rejects
// the task when one is passed explicitly through `.env()`. These are the ones
// the Review pane keeps forwarding from the user's own environment: the SSH
// transport and askpass helpers `git push` authenticates with, and
// GIT_TERMINAL_PROMPT, which stops a credential prompt from blocking a git
// process that has no terminal.
// JOYBOT: GIT_CONFIG_NOSYSTEM too: it only takes a source of settings away, so git honours the Owner's choice, and the
// tests switch the computer's own settings off with it (brief 277, send-back 1 of slice 3).
export const SIMPLE_GIT_ALLOWED_ENV = [
  'GIT_SSH_COMMAND',
  'GIT_SSH',
  'GIT_ASKPASS',
  'SSH_ASKPASS',
  'GIT_TERMINAL_PROMPT',
  'GIT_CONFIG_NOSYSTEM'
]

// simple-git's vulnerability check additionally rejects GIT_SSH/GIT_SSH_COMMAND
// and GIT_ASKPASS/SSH_ASKPASS in an explicit `.env()` (the Windows host path
// below) unless these categories are enabled. The values come from the user's
// environment, never from the renderer.
const SIMPLE_GIT_ALLOWED_ENV_UNSAFE = { allowUnsafeAskPass: true, allowUnsafeSshCommand: true }

const ALLOWED_ENV_KEYS = new Set(SIMPLE_GIT_ALLOWED_ENV.map(key => key.toLowerCase()))

// Same test simple-git's environment guard applies, so the explicit env never
// carries a key the guard would reject.
function isGuardedGitEnvKey(key: string): boolean {
  const lower = key.toLowerCase().trim()

  return lower.startsWith('git_') || isGitEnvKey(lower)
}

// Explicit env for the Windows no-console host tuple: the host script needs
// HERMES_GIT_ARGV0, and simple-git replaces the inherited env with whatever
// `.env()` receives, so the rest of the environment is forwarded minus the
// guarded keys that are not allow-listed.
export function simpleGitHostEnv(base: NodeJS.ProcessEnv | undefined, gitBin: string): NodeJS.ProcessEnv {
  const env = noConsoleGitEnv(base, gitBin)

  for (const key of Object.keys(env)) {
    if (isGuardedGitEnvKey(key) && !ALLOWED_ENV_KEYS.has(key.toLowerCase().trim())) {
      delete env[key]
    }
  }

  return env
}

// GUI-launched Electron apps on macOS inherit only a minimal PATH (no
// /opt/homebrew/bin or /usr/local/bin), so `gh` — and the `git` gh shells out
// to — aren't found. Augment PATH with the resolved gh dir + the common
// package-manager bins so gh runs the same way it does in a terminal.
// JOYBOT: the app's own git first, so the git gh runs is the one whose version was asked (runGh, brief 268).
function ghEnv(ghBin, gitBin = '') {
  const extra = [
    gitBin ? path.dirname(gitBin) : '',
    ghBin ? path.dirname(ghBin) : '',
    '/opt/homebrew/bin',
    '/usr/local/bin',
    '/usr/bin'
  ].filter(dir => dir && dir !== '.')

  return { ...process.env, PATH: [...extra, process.env.PATH].filter(Boolean).join(path.delimiter) }
}

// What would point gh's git at a repository, a store or a work tree of the window's.
const NOT_FOR_GH = [
  'GIT_WORK_TREE',
  'GIT_COMMON_DIR',
  'GIT_INDEX_FILE',
  'GIT_OBJECT_DIRECTORY',
  'GIT_ALTERNATE_OBJECT_DIRECTORIES',
  'GIT_NAMESPACE'
]

// The repository and branch gh is told by argument (git-owner-remote.ts, ghTarget), or null.
async function ghTargetFor(cwd, gitBin, place?: GitPlace | null) {
  const at = place ?? (await placeOf(cwd, gitBin || 'git').catch(() => null))

  return at ? ghTarget(gitBin || 'git', cwd, at).catch(() => null) : null
}

// Run the `gh` CLI in a repo. Resolves { ok, stdout, stderr } so callers branch
// on availability/auth without a throw. gh missing/unauthed → ok:false.
// JOYBOT: gh would run git itself, on the window's folder. It is given the app's careful settings through git's
// environment (git-careful.ts, carefulGitEnvFor; brief 268, review 267 finding 2); when they cannot be given (a git
// older than 2.31, a folder the push would refuse), gh is not run: the answer is the one for gh missing. Since review
// 287 (N3) it is given no folder at all: see the env below.
async function runGh(
  args,
  cwd,
  ghBin,
  gitBin = 'git',
  place: GitPlace | null = null
): Promise<{ ok: boolean; stdout: string; stderr: string }> {
  // JOYBOT: gh holds the Owner's sign-in, which works at Low too (brief 277, measure 7). It is the third named exception
  // that keeps the Owner's level, beside push and fetch (OWNER_LEVEL_SITES, which lists git's own): it is started here,
  // by execFile, the one place in main that starts gh (git-start-sites.test.ts), never through the git host. The git
  // calls that read the folder first go through the host, at Low.
  // JOYBOT: gh starts only by its full path, never from inside the repository, and stands in the app's own empty folder
  // (no-console-git.ts, fullPathOutside; brief 277, slice 3, review 283 F3): a `gh.exe` left in the Workspace would
  // otherwise be found first. Without a checked place gh is not run: the answer is the one for gh missing.
  const at = place ?? (await placeOf(cwd, gitBin || 'git').catch(() => null))
  const gh = at && fullPathOutside(ghBin, [cwd, at.tree, at.gitDir])

  if (!at || !gh) {
    return { ok: false, stdout: '', stderr: '' }
  }

  const careful = await carefulGitEnvFor(gitBin, cwd, ghEnv(gh, gitBin), pinned(at, [])).catch(() => null)

  if (!careful) {
    return { ok: false, stdout: '', stderr: '' }
  }

  // JOYBOT: gh is given no folder (review 287, N3): its callers name the repository and the branch by argument
  // (ghTarget), and git's own variables point any git gh starts at the app's empty folder, which is not a repository,
  // so no git of gh's reads the Workspace's settings at the Owner's level.
  const env: NodeJS.ProcessEnv = { ...careful, GIT_DIR: gitHostFolder() }

  for (const key of NOT_FOR_GH) {
    delete env[key]
  }

  return new Promise(resolve => {
    execFile(
      gh,
      args,
      { cwd: gitHostFolder(), env, windowsHide: true, timeout: 30_000, maxBuffer: 8 * 1024 * 1024 },
      (err, stdout, stderr) =>
        resolve({ ok: !err, stdout: String(stdout || ''), stderr: String(err?.stderr ?? stderr ?? '') })
    )
  })
}

// JOYBOT: what simple-git's own guards must let through for the careful settings (send-back 2 of brief 268, review 272
// finding 4). A former `gitFor` gave them to git only through the Windows host: off Windows, or with no bundled Python,
// the doors below ran plain git, and a commit ran the folder's pre-commit hook, a status its fsmonitor. Each switch lets
// one kind of setting reach git's command line; the only settings there are the app's own (carefulGit's `config`):
// the window gives no option to these calls (its paths go after `--`, its refs through refFromWindow).
const CAREFUL_UNSAFE = {
  ...SIMPLE_GIT_ALLOWED_ENV_UNSAFE,
  allowUnsafeEditor: true,
  allowUnsafeFilter: true,
  allowUnsafeFsMonitor: true,
  allowUnsafeGitProxy: true,
  allowUnsafeGpgProgram: true,
  allowUnsafeHooksPath: true,
  allowUnsafePager: true,
  allowUnsafeProtocolOverride: true
}

// The checked place for `cwd`: the bridge's, or for a caller with no window behind it, checked here without the
// refusal (git-place.ts, NO_WINDOW). Null when no repository holds `cwd`.
async function placeOf(cwd: string, gitBin: string, given?: GitPlace | null): Promise<GitPlace | null> {
  return given === undefined ? pinRepo(gitBin || 'git', cwd, NO_WINDOW) : given
}

// JOYBOT: the simple-git every door below uses, on every platform and with the host or without it (send-back 2 of
// brief 268, review 272 finding 4): the careful settings and every filter the folder names emptied (git-careful.ts)
// on git's command line, and the checked repository and work tree in git's own variables (git-place.ts). It rejects,
// so git is not run, when there is no repository or the folder's filters cannot be read: never plain git instead.
async function carefulGit(cwd: string, gitBin: string, given?: GitPlace | null) {
  const place = await placeOf(cwd, gitBin, given)

  if (!place) {
    throw new Error('Not a git repository.')
  }

  const config = [...PIN_SETTINGS, ...(await carefulGitSettingsIn(gitBin || 'git', place.tree, pinned(place, [])))]
  const env = { ...simpleGitHostEnv(process.env, gitBin || 'git'), ...pinnedEnv(place), ...NO_LAZY_FETCH_ENV }

  return keptOutOfSubmodules(doorSimpleGit(gitBin, cwd, env, config, gitLevel(), windowsGitHost()))
}

// JOYBOT: the one simple-git of the app (git-start-sites.test.ts), at the level the caller names: carefulGit gives
// gitLevel's (brief 277). It is placed by simpleGitPlacement: the host in its own folder, or with no host on Windows a
// full path found outside the folder; at Low with no host it throws the refusal, and git is not run.
// `gitBin` is resolved inside the Electron main process from known install locations or PATH, never renderer or user
// input; simple-git's ASCII whitelist rejects a space, parentheses or an accent in it (`C:\Program Files\Git`,
// `Program Files (x86)`, `C:\Users\João`) and would throw inside the factory, so the escape hatch is keyed on "we
// resolved this binary ourselves" (gitBin given, or the host's tuple). On Windows the binary may be the tuple
// [python.exe, host script]: simple-git has no creationFlags slot; the host starts git with CREATE_NO_WINDOW and
// forwards argv unchanged.
function doorSimpleGit(
  gitBin: string,
  cwd: string,
  env: NodeJS.ProcessEnv,
  config: string[],
  level: GitLevel,
  host: ReturnType<typeof windowsGitHost> | { isWindows: boolean; pythonBin: string; scriptPath: string }
) {
  const placed = simpleGitPlacement(gitBin || 'git', cwd, env, level, host)
  const unsafeBinary = Boolean(gitBin) || Array.isArray(placed.binary)

  return simpleGit({
    allowEnvironment: [...SIMPLE_GIT_ALLOWED_ENV, 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_NO_LAZY_FETCH'],
    baseDir: placed.baseDir,
    binary: placed.binary,
    config,
    // JOYBOT: the host's refusal of a git at Low becomes PLACE_BLOCKED (brief 277, slice 2).
    errors: placed.errors,
    maxConcurrentProcesses: 4,
    trimmed: false,
    unsafe: { ...CAREFUL_UNSAFE, ...(unsafeBinary ? { allowUnsafeCustomBinary: true } : {}) }
  }).env(placed.env)
}

// JOYBOT: every status and diff this git runs carries NO_SUBMODULES on its own command line (review 278 of brief
// 268). A setting cannot do it: a submodule's own `ignore`, read from `.gitmodules` in the folder, the index or the
// last commit, beats `diff.ignoreSubmodules`, and git then starts a second git inside the submodule, which reads that
// submodule's own hooks and filters. The option beats them all and starts nothing more. Done here, once, so that no
// door's own call can forget it.
function keptOutOfSubmodules(git) {
  const { diff, diffSummary, raw, status } = git
  const first = options => [NO_SUBMODULES, ...(Array.isArray(options) ? options : [])]

  git.status = (options, ...rest) => status.call(git, first(options), ...rest)
  git.diff = (options, ...rest) => diff.call(git, first(options), ...rest)
  git.diffSummary = (options, ...rest) => diffSummary.call(git, first(options), ...rest)
  git.raw = (args, ...rest) =>
    raw.call(
      git,
      Array.isArray(args) && (args[0] === 'status' || args[0] === 'diff') ? [args[0], NO_SUBMODULES, ...args.slice(1)] : args,
      ...rest
    )

  return git
}

// simple-git reports renames as `old => new` (and `dir/{old => new}/f`); resolve
// to the NEW path so the row addresses the real file for diff/stage.
function resolveRenamePath(raw) {
  const path = String(raw || '').trim()

  if (!path.includes(' => ')) {
    return path
  }

  const brace = path.match(/^(.*)\{(.*) => (.*)\}(.*)$/)

  if (brace) {
    const [, prefix, , to, suffix] = brace

    return `${prefix}${to}${suffix}`.replace(/\/{2,}/g, '/')
  }

  return path.split(' => ').pop().trim()
}

// DiffResult.files → Map<path, {added, removed}> (binary files carry no line
// delta).
function countsByPath(summary) {
  const map = new Map()

  for (const file of summary.files) {
    map.set(resolveRenamePath(file.file), {
      added: file.binary ? 0 : file.insertions,
      removed: file.binary ? 0 : file.deletions
    })
  }

  return map
}

// Untracked files don't appear in diffSummary(); count insertions from disk so
// the review tree can show +N for new files (matches an all-add diff view).
// Insertions = line count: newline bytes, plus one for a final unterminated
// line. Binary (NUL byte) → 0, mirroring git numstat's "-".
async function untrackedInsertions(cwd, relPath) {
  try {
    const fullPath = path.join(cwd, relPath)
    const stat = await fs.stat(fullPath)

    if (!stat.isFile() || stat.size > UNTRACKED_LINE_COUNT_MAX_BYTES) {
      return 0
    }

    const buf = await fs.readFile(fullPath)

    if (buf.includes(0)) {
      return 0
    }

    let lines = 0

    for (const byte of buf) {
      if (byte === 10) {
        lines++
      }
    }

    return buf.length > 0 && buf[buf.length - 1] !== 10 ? lines + 1 : lines
  } catch {
    return 0
  }
}

function capText(text, maxChars, label = 'truncated') {
  const value = String(text || '')

  if (value.length <= maxChars) {
    return value
  }

  return `${value.slice(0, maxChars)}\n# ${label}: ${value.length - maxChars} chars omitted\n`
}

async function fillUntrackedCounts(cwd, files) {
  const pending = files.filter(file => file.status === '?' && file.added === 0 && file.removed === 0)

  for (let i = 0; i < pending.length; i += UNTRACKED_LINE_COUNT_CONCURRENCY) {
    await Promise.all(
      pending.slice(i, i + UNTRACKED_LINE_COUNT_CONCURRENCY).map(async file => {
        file.added = await untrackedInsertions(cwd, file.path)
      })
    )
  }
}

// Resolve the base ref for "all branch changes": merge-base with the remote
// default branch (origin/HEAD), falling back to common trunk names.
async function branchBase(git) {
  const candidates = []

  try {
    const head = (await git.revparse(['--abbrev-ref', 'origin/HEAD'])).trim()

    if (head) {
      candidates.push(head)
    }
  } catch {
    // No origin/HEAD configured.
  }

  candidates.push('origin/main', 'origin/master', 'main', 'master')

  for (const ref of candidates) {
    try {
      const base = (await git.raw(['merge-base', 'HEAD', ref])).trim()

      if (base) {
        return base
      }
    } catch {
      // Ref doesn't exist; try the next candidate.
    }
  }

  return null
}

// Resolve the repo's default branch NAME ("main" / "master" / …), preferring
// the remote's HEAD, then common local trunk names. Null when none is found
// (e.g. a fresh repo with only a feature branch). Used to offer "branch off the
// trunk" regardless of which branch you're currently on.
async function defaultBranchName(git) {
  try {
    const head = (await git.revparse(['--abbrev-ref', 'origin/HEAD'])).trim()

    // "origin/main" → "main"; skip the bare "origin/HEAD" placeholder.
    if (head && head !== 'origin/HEAD') {
      return head.replace(/^origin\//, '')
    }
  } catch {
    // No origin/HEAD configured.
  }

  // Prefer a local trunk, then a remote-only one (returns the clean name either
  // way) so "branch off main" works even before main is checked out locally.
  for (const ref of [
    'refs/heads/main',
    'refs/heads/master',
    'refs/remotes/origin/main',
    'refs/remotes/origin/master'
  ]) {
    try {
      await git.raw(['rev-parse', '--verify', '--quiet', ref])

      return ref.replace(/^refs\/(?:heads|remotes\/origin)\//, '')
    } catch {
      // Ref doesn't exist; try the next candidate.
    }
  }

  return null
}

// A status file's single-letter classification, preferring the staged (index)
// code over the worktree code; untracked wins (simple-git marks both '?').
function statusLetter(file) {
  if (file.index === '?' || file.working_dir === '?') {
    return '?'
  }

  const code = file.index && file.index !== ' ' ? file.index : file.working_dir

  return (code || 'M').toUpperCase()
}

const isStaged = file => Boolean(file.index && file.index !== ' ' && file.index !== '?')

async function reviewList(repoPath, scope, baseRef, gitBin, place?: GitPlace | null) {
  let cwd

  try {
    cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review list' })
  } catch {
    return { files: [], base: null }
  }

  try {
    const git = await carefulGit(cwd, gitBin, place)

    if (scope === 'branch' || scope === 'lastTurn') {
      // JOYBOT: the window's base is a ref, never one of git's options: `--output=<path>` wrote any file
      // (git-careful.ts, refFromWindow; send-back 1 of brief 268, review 270 finding 2).
      const base = scope === 'branch' ? await branchBase(git) : await refFromWindow(gitBin || 'git', baseRef)

      if (!base) {
        return { files: [], base: null }
      }

      const range = scope === 'branch' ? `${base}...HEAD` : base
      const summary = await git.diffSummary([range])

      const files = summary.files.slice(0, REVIEW_FILE_CAP).map(file => ({
        path: resolveRenamePath(file.file),
        added: 'insertions' in file ? file.insertions : 0,
        removed: 'deletions' in file ? file.deletions : 0,
        status: 'M',
        staged: false
      }))

      // "Last turn" also surfaces files created since the baseline (untracked).
      if (scope === 'lastTurn' && files.length < REVIEW_FILE_CAP) {
        // Keep untracked directories compact. A recursive status can produce
        // hundreds of thousands of rows for browser profiles, generated
        // artifacts, or dependency trees before the response reaches the
        // renderer.
        const status = await git.status(['--untracked-files=normal'])
        const knownPaths = new Set(files.map(file => file.path))

        for (const path of status.not_added) {
          if (files.length >= REVIEW_FILE_CAP) {
            break
          }

          if (!knownPaths.has(path)) {
            files.push({ path, added: 0, removed: 0, status: '?', staged: false })
            knownPaths.add(path)
          }
        }
      }

      files.sort((a, b) => a.path.localeCompare(b.path))
      await fillUntrackedCounts(cwd, files)

      return { files, base }
    }

    // Default: uncommitted (staged + unstaged + untracked), one row per path.
    const [status, staged, unstaged] = await Promise.all([
      // `normal` reports an untracked directory as one row instead of walking
      // every descendant. The result is also capped before per-file stat/read
      // work and before crossing the Electron IPC boundary.
      git.status(['--untracked-files=normal']),
      git.diffSummary(['--cached']),
      git.diffSummary([])
    ])

    const stagedCounts = countsByPath(staged)
    const unstagedCounts = countsByPath(unstaged)

    const files = status.files.slice(0, REVIEW_FILE_CAP).map(file => {
      const filePath = resolveRenamePath(file.path)
      const sc = stagedCounts.get(filePath) || { added: 0, removed: 0 }
      const uc = unstagedCounts.get(filePath) || { added: 0, removed: 0 }

      return {
        path: filePath,
        added: sc.added + uc.added,
        removed: sc.removed + uc.removed,
        status: statusLetter(file),
        staged: isStaged(file)
      }
    })

    files.sort((a, b) => a.path.localeCompare(b.path))
    await fillUntrackedCounts(cwd, files)

    return { files, base: null }
  } catch {
    return { files: [], base: null }
  }
}

async function reviewDiff(repoPath, filePath, scope, baseRef, staged, gitBin, place?: GitPlace | null) {
  let cwd

  try {
    cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review diff' })
  } catch {
    return ''
  }

  const git = await carefulGit(cwd, gitBin, place).catch(() => null)

  if (!git) {
    return ''
  }

  // JOYBOT: no external diff program and no textconv a folder's config names (git-careful.ts).
  const safe = args => git.diff(['--no-ext-diff', '--no-textconv', ...args]).catch(() => '')

  if (scope === 'branch') {
    const base = await branchBase(git)

    return base ? safe([`${base}...HEAD`, '--', filePath]) : ''
  }

  if (scope === 'lastTurn') {
    // JOYBOT: a ref, never an option (refFromWindow; send-back 1 of brief 268).
    const base = await refFromWindow(gitBin || 'git', baseRef)

    return base ? safe([base, '--', filePath]) : ''
  }

  if (staged) {
    return safe(['--cached', '--', filePath])
  }

  const worktree = await safe(['--', filePath])

  if (worktree.trim()) {
    return worktree
  }

  // Untracked file: no worktree diff exists, so synthesize an all-add diff via
  // --no-index (exits non-zero by design when files differ, so go around
  // simple-git's reject-on-nonzero with a raw execFile).
  // JOYBOT: no external diff program, no textconv and no filter the folder names (git-careful.ts).
  return carefulGitArgsIn(gitBin || 'git', cwd, ['diff', '--no-ext-diff', '--no-textconv', '--no-index', '--', '/dev/null', filePath])
    .then(args => execFolderGit(gitBin || 'git', args, { cwd, timeoutMs: 30_000 }))
    .then(
      result => result.stdout,
      () => ''
    )
}

// Working-tree-vs-HEAD diff for ONE file — the "what changed since the last
// commit" view used by the file preview. Unlike reviewDiff this never synthesizes
// a full-add for a clean tracked file (so a pristine file shows no diff); it only
// all-adds a genuinely untracked file.
async function fileDiffVsHead(repoPath, filePath, gitBin, place?: GitPlace | null) {
  let cwd

  try {
    cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'File diff' })
  } catch {
    return ''
  }

  const git = await carefulGit(cwd, gitBin, place).catch(() => null)

  if (!git) {
    return ''
  }

  // JOYBOT: no external diff program and no textconv a folder's config names (git-careful.ts).
  const head = await git.diff(['--no-ext-diff', '--no-textconv', 'HEAD', '--', filePath]).catch(() => '')

  if (head.trim()) {
    return head
  }

  // No tracked changes vs HEAD. Only synthesize an all-add diff for a file git
  // doesn't know yet; a clean tracked file must return empty.
  const status = await git.raw(['status', '--porcelain', '--', filePath]).catch(() => '')

  if (!status.trim().startsWith('??')) {
    return ''
  }

  // JOYBOT: no external diff program, no textconv and no filter the folder names (git-careful.ts).
  return carefulGitArgsIn(gitBin || 'git', cwd, ['diff', '--no-ext-diff', '--no-textconv', '--no-index', '--', '/dev/null', filePath])
    .then(args => execFolderGit(gitBin || 'git', args, { cwd, timeoutMs: 30_000 }))
    .then(
      result => result.stdout,
      () => ''
    )
}

async function reviewStage(repoPath, filePath, gitBin, place?: GitPlace | null) {
  const cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review stage' })

  const git = await carefulGit(cwd, gitBin, place)

  await git.raw([...(filePath ? ['add', '--', filePath] : ['add', '-A', '--', ':/']), ...(await exceptSubmodules(git))])

  return { ok: true }
}

// JOYBOT: pathspecs that leave every submodule out of a `git add` (review 274 of brief 268, finding 3). To add a
// submodule git starts a second git inside it, whatever `diff.ignoreSubmodules` says, and that git reads the
// submodule's own settings: its hooks ran. The submodules are the index's entries of mode 160000. The cost is the
// one git-careful.ts names: a submodule's new commit is not staged from Review.
async function exceptSubmodules(git: { raw: (args: string[]) => Promise<string> }): Promise<string[]> {
  const entries = (await git.raw(['ls-files', '-s', '-z'])).split('\0')

  return entries
    .filter(entry => entry.startsWith('160000 '))
    .map(entry => `:(exclude,literal,top)${entry.slice(entry.indexOf('\t') + 1)}`)
}

async function reviewUnstage(repoPath, filePath, gitBin, place?: GitPlace | null) {
  const cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review unstage' })

  await (await carefulGit(cwd, gitBin, place)).raw(filePath ? ['reset', '-q', 'HEAD', '--', filePath] : ['reset', '-q', 'HEAD'])

  return { ok: true }
}

// Discard changes back to the committed state. Destructive — the renderer
// confirms first. Restores tracked files and removes untracked ones.
// JOYBOT: the untracked ones go to the bin, never through `git clean` (brief 268, from review 267): from a driven
// window a revert removed every file of any folder for good. They are what `git clean -fd` would take (a folder with
// its own `.git` is left, as clean leaves it); each is asked of the one refusal, must really lie in the checked work
// tree (a link that leads out is refused), and goes to the bin. If the bin refuses one, the revert stops there: what
// is already in the bin stays there, nothing is deleted and no tracked file is restored. Git runs on the checked
// work tree only (git-place.ts).
async function reviewRevert(repoPath, filePath, gitBin, guard: GitGuard) {
  const cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review revert' })
  const place = await pinRepo(gitBin, cwd, guard)

  if (!place) {
    return { ok: true }
  }

  const run = async (args: string[]) =>
    execFolderGit(gitBin, await carefulGitArgsIn(gitBin, cwd, args, pinned(place, [])), { cwd, timeoutMs: 30_000 })

  const scope = filePath ? ['--', filePath] : []
  const listed = await run(['ls-files', '-z', '--others', '--exclude-standard', '--directory', ...scope])

  if (listed.code !== 0) {
    throw new Error(listed.stderr || `git exited ${listed.code}`)
  }

  const { inside } = pathTools(process.platform)
  const untracked: string[] = []

  for (const entry of listed.stdout.split('\0').filter(Boolean)) {
    const target = path.join(cwd, entry)

    if (entry.endsWith('/') && (await lstatOrNull(path.join(target, '.git')))) {
      continue
    }

    const real = await realpathOrNull(target)

    if (!real || !inside(real, place.tree)) {
      throw new Error(PLACE_BLOCKED)
    }

    await guard.refuse(target, 'move', { onlyOwn: true })
    untracked.push(target)
  }

  for (const target of untracked) {
    await guard.trash(target)
  }

  await run(['checkout', 'HEAD', '--', filePath || '.'])

  return { ok: true }
}

// JOYBOT: a push talks to the remote with the remote settings, on every platform (git-careful.ts,
// remoteGitSettingsIn; send-back 1 of brief 268, review 270 finding 3): a folder whose own settings name a credential
// helper or a transport setting is refused, and only the Owner's own helpers run. It went through simple-git, which
// runs plain git off Windows and reset no helper on it.
// JOYBOT: one of the three call sites that keep the Owner's level: a push needs the Owner's sign-in (brief 277). It
// reads the folder at Low and pushes from a repository of the app's own, to an https or ssh address only, so nothing
// the folder has or gains after the check runs or picks the place (git-owner-remote.ts; slice 3, review 283 F1, F2).
async function pushCarefully(gitBin, cwd, place: GitPlace, setUpstream: boolean) {
  await ownerPush(gitBin || 'git', cwd, place, setUpstream)
}

// Resolve a ref to a commit sha (captures the turn baseline for "Last turn").
async function reviewRevParse(repoPath, ref, gitBin, place?: GitPlace | null) {
  let cwd

  try {
    cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review rev-parse' })
  } catch {
    return null
  }

  // JOYBOT: a ref, never one of git's options (refFromWindow; send-back 1 of brief 268).
  const asked = await refFromWindow(gitBin || 'git', ref || 'HEAD')

  if (!asked) {
    return null
  }

  try {
    return (await (await carefulGit(cwd, gitBin, place)).revparse([asked])).trim() || null
  } catch {
    return null
  }
}

// Commit the working tree. Mirrors VS Code: if nothing is staged, stage
// everything first ("commit all"), then commit. Optionally push afterward,
// setting upstream on the first push.
async function reviewCommit(repoPath, message, push, gitBin, place?: GitPlace | null) {
  const cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review commit' })
  const at = await placeOf(cwd, gitBin, place)
  const git = await carefulGit(cwd, gitBin, at)
  const status = await git.status()

  if (status.staged.length === 0) {
    await git.raw(['add', '-A', '--', ':/', ...(await exceptSubmodules(git))])
  }

  await git.commit(message)

  if (push) {
    const fresh = await git.status()

    if (fresh.tracking) {
      await pushCarefully(gitBin, cwd, at, false)
    } else if (fresh.current) {
      await pushCarefully(gitBin, cwd, at, true)
    }
  }

  return { ok: true }
}

// Gather the context the model needs to draft a commit message: the diff of
// what *will* be committed (staged when anything is staged, else everything
// vs HEAD — mirroring reviewCommit's "stage all when nothing staged" rule),
// the names of untracked files (which carry no diff), and recent commit
// subjects for style. Diff is capped so the payload stays bounded. Reads only.
async function reviewCommitContext(repoPath, gitBin, place?: GitPlace | null) {
  let cwd

  try {
    cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review commit context' })
  } catch {
    return { diff: '', recent: '' }
  }

  const git = await carefulGit(cwd, gitBin, place).catch(() => null)

  if (!git) {
    return { diff: '', recent: '' }
  }

  // JOYBOT: no external diff program and no textconv a folder's config names (git-careful.ts).
  const safe = args => git.diff(['--no-ext-diff', '--no-textconv', ...args]).catch(() => '')

  let status

  try {
    status = await git.status()
  } catch {
    return { diff: '', recent: '' }
  }

  // What will land: staged changes if any, otherwise all tracked changes vs HEAD.
  let diff = capText(
    status.staged.length > 0 ? await safe(['--cached']) : await safe(['HEAD']),
    COMMIT_CONTEXT_DIFF_MAX_CHARS,
    'diff truncated for commit-message generation'
  )

  // Untracked files have no diff — list them so new files aren't invisible.
  const untracked = status.not_added || []

  if (untracked.length > 0) {
    const visible = untracked.slice(0, COMMIT_CONTEXT_UNTRACKED_MAX)
    const omitted = untracked.length - visible.length

    const note =
      `\n# New (untracked) files:\n${visible.map(p => `#   ${p}`).join('\n')}\n` +
      (omitted > 0 ? `#   ... ${omitted} more omitted\n` : '')

    diff = diff ? `${diff}${note}` : note
  }

  const recent = await git.raw(['log', '-n', '10', '--pretty=format:%s']).catch(() => '')

  return { diff: diff || '', recent: String(recent || '').trim() }
}

async function reviewPush(repoPath, gitBin, place?: GitPlace | null) {
  const cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review push' })
  const at = await placeOf(cwd, gitBin, place)
  const git = await carefulGit(cwd, gitBin, at)
  const status = await git.status()

  if (status.tracking) {
    await pushCarefully(gitBin, cwd, at, false)
  } else if (status.current) {
    await pushCarefully(gitBin, cwd, at, true)
  }

  return { ok: true }
}

// gh availability + auth + whether this branch already has a PR. Reads only;
// drives the PR button's enabled/label state. `ghReady` is false when gh is
// missing OR not authenticated — either way the PR action can't run.
async function reviewShipInfo(repoPath, ghBin, gitBin = 'git', place: GitPlace | null = null) {
  let cwd

  try {
    cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review ship info' })
  } catch {
    return { ghReady: false, pr: null }
  }

  const auth = await runGh(['auth', 'status'], cwd, ghBin, gitBin, place)

  if (!auth.ok) {
    return { ghReady: false, pr: null }
  }

  // JOYBOT: the repository and the branch by argument, never the folder (review 287, N3).
  const target = await ghTargetFor(cwd, gitBin, place)

  if (!target?.branch) {
    return { ghReady: true, pr: null }
  }

  const view = await runGh(
    ['pr', 'view', target.branch, `--repo=${target.repo}`, '--json', 'url,state,number'],
    cwd,
    ghBin,
    gitBin,
    place
  )

  if (!view.ok) {
    // gh exits non-zero when no PR exists for the branch — that's not an error.
    return { ghReady: true, pr: null }
  }

  try {
    const pr = JSON.parse(view.stdout)

    return { ghReady: true, pr: pr && pr.url ? { url: pr.url, state: pr.state, number: pr.number } : null }
  } catch {
    return { ghReady: true, pr: null }
  }
}

// GraphQL asks per branch, so the answer can't be crowded out the way a
// `gh pr list` page can. Aliases let one request carry many branches; 50 keeps
// the document well inside GitHub's node budget.
const PR_QUERY_BRANCH_CHUNK = 50
const PR_QUERY_BRANCH_CAP = 300

const PR_NODE_FIELDS = 'number state isDraft isCrossRepository title url headRefName'

function prQueryFor(owner, name, branches, numbers) {
  const fields = [
    ...branches.map(
      (branch, i) =>
        `b${i}: pullRequests(headRefName: ${JSON.stringify(branch)}, first: 5, ` +
        `orderBy: {field: CREATED_AT, direction: DESC}) ` +
        `{ nodes { ${PR_NODE_FIELDS} } }`
    ),
    // A PR recovered from a transcript is known by number, and asking for it
    // directly also tells us its branch — so it lands in the same by-branch map
    // as everything else.
    ...numbers.map((number, i) => `n${i}: pullRequest(number: ${number}) { ${PR_NODE_FIELDS} }`)
  ].join('\n')

  return `query { repository(owner: ${JSON.stringify(owner)}, name: ${JSON.stringify(name)}) {\n${fields}\n} }`
}

const prPayload = pr => ({
  branch: String(pr.headRefName),
  draft: Boolean(pr.isDraft),
  number: Number(pr.number) || 0,
  state: String(pr.state || '').toLowerCase(),
  title: String(pr.title || ''),
  url: String(pr.url || '')
})

// The PR for each of the given branches, keyed by branch. Asks GitHub about the
// branches we actually have sessions on rather than listing the repo's newest
// PRs and hoping ours are in the page — on a busy repo they are not. One
// GraphQL request per 50 branches; reads only.
async function reviewPrList(repoPath, ghBin, branches, numbers, gitBin = 'git', place: GitPlace | null = null) {
  let cwd

  try {
    cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review PR list' })
  } catch {
    return { ghReady: false, prs: [] }
  }

  const wanted = [...new Set((branches || []).filter(Boolean).map(String))].slice(0, PR_QUERY_BRANCH_CAP)
  const byNumber = [...new Set((numbers || []).map(Number).filter(Boolean))].slice(0, PR_QUERY_BRANCH_CAP)

  if (wanted.length === 0 && byNumber.length === 0) {
    return { ghReady: false, prs: [] }
  }

  // JOYBOT: the repository by argument, never the folder (review 287, N3).
  const target = await ghTargetFor(cwd, gitBin, place)

  if (!target) {
    return { ghReady: false, prs: [] }
  }

  const repo = await runGh(
    ['repo', 'view', target.repo, '--json', 'nameWithOwner', '-q', '.nameWithOwner'],
    cwd,
    ghBin,
    gitBin,
    place
  )

  const [owner, name] = repo.stdout.trim().split('/')

  if (!repo.ok || !owner || !name) {
    // gh missing, unauthenticated, or no GitHub remote — all "nothing to badge".
    return { ghReady: false, prs: [] }
  }

  const prs = []
  const chunks = []

  for (let start = 0; start < wanted.length; start += PR_QUERY_BRANCH_CHUNK) {
    chunks.push([wanted.slice(start, start + PR_QUERY_BRANCH_CHUNK), []])
  }

  for (let start = 0; start < byNumber.length; start += PR_QUERY_BRANCH_CHUNK) {
    chunks.push([[], byNumber.slice(start, start + PR_QUERY_BRANCH_CHUNK)])
  }

  for (const [branchChunk, numberChunk] of chunks) {
    const query = prQueryFor(owner, name, branchChunk, numberChunk)
    const res = await runGh(['api', 'graphql', `--hostname=${target.host}`, '-f', `query=${query}`], cwd, ghBin, gitBin, place)

    if (!res.ok) {
      continue
    }

    try {
      const repository = JSON.parse(res.stdout)?.data?.repository ?? {}

      for (const key of Object.keys(repository)) {
        // Asked for by number, so it's ours by construction — a fork PR can't
        // be recovered from our own transcript. Asked for by branch, it has to
        // prove it: fork PRs share our branch namespace, and a contributor's
        // `main` is how a session on trunk ends up badged with a stranger's PR.
        const pr = key.startsWith('n')
          ? repository[key]
          : (repository[key]?.nodes ?? []).find(node => node && !node.isCrossRepository)

        if (pr?.headRefName) {
          prs.push(prPayload(pr))
        }
      }
    } catch {
      // A malformed chunk drops its branches; the rest still resolve.
    }
  }

  return { ghReady: true, prs }
}

// Create a PR for the current branch (pushing first so gh has a remote ref),
// letting gh fill title/body from the commits. Returns the new PR url.
async function reviewCreatePr(repoPath, gitBin, ghBin, place?: GitPlace | null) {
  const cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Review create PR' })

  await reviewPush(repoPath, gitBin, place).catch(() => undefined)

  // JOYBOT: the app pushed the branch itself, above, through the Owner's push (ownerPush). gh is told the repository,
  // the branch, the base and the words by argument, which --fill read from the folder, so it needs no git on it
  // (review 287, N3). `--x=value`, so a title that starts with a dash stays a title.
  const target = await ghTargetFor(cwd, gitBin, place)

  if (!target?.branch) {
    throw new Error('gh pr create failed: this folder has no GitHub remote for a branch that is checked out.')
  }

  const { title, body, base } = await target.text()

  const created = await runGh(
    [
      'pr',
      'create',
      `--repo=${target.repo}`,
      `--head=${target.branch}`,
      ...(base ? [`--base=${base}`] : []),
      `--title=${title || target.branch}`,
      `--body=${body}`
    ],
    cwd,
    ghBin,
    gitBin,
    place ?? null
  )

  if (!created.ok) {
    // gh's own stderr says why the create failed (e.g. "no commits between
    // main and feature", missing auth, a repo in an uncreatable state). Surface
    // it instead of the generic fallback, which lied whenever gh was fine.
    const reason = created.stderr.trim() || 'is gh installed and authenticated?'

    throw new Error(`gh pr create failed: ${reason}`)
  }

  const url = created.stdout.trim().split('\n').filter(Boolean).pop() || ''

  return { url }
}

// Compact working-tree status for the composer coding rail: branch, ahead/behind,
// per-state change counts, +/- vs HEAD, and a capped changed-file list.
async function repoStatus(repoPath, gitBin, place?: GitPlace | null) {
  let cwd

  try {
    cwd = resolveRequestedPathForIpc(repoPath, { purpose: 'Repo status' })
  } catch {
    return null
  }

  // Session cwds can point at a deleted worktree for a moment (or forever in a
  // stale row). simple-git throws at construction time on a missing baseDir, so
  // fail soft and hide the coding rail instead of spamming IPC handler errors.
  try {
    const stat = await fs.stat(cwd)

    if (!stat.isDirectory()) {
      return null
    }
  } catch {
    return null
  }

  let git

  try {
    git = await carefulGit(cwd, gitBin, place)
  } catch {
    return null
  }

  let status

  try {
    // The coding rail needs compact change truth, not every generated file.
    // `simple-git` defaults bare `-u` to recursive `all`, which can make a
    // generated workspace consume gigabytes before the 200-row UI cap is
    // applied. `normal` reports each untracked directory as one entry.
    status = await git.status(['--untracked-files=normal'])
  } catch {
    // Not a repo / git unavailable / remote backend.
    return null
  }

  const detached = typeof status.detached === 'boolean' ? status.detached : !status.current

  const files = status.files.map(file => ({
    path: file.path,
    staged: isStaged(file),
    unstaged: Boolean(file.working_dir && file.working_dir !== ' ' && file.working_dir !== '?'),
    untracked: file.index === '?' || file.working_dir === '?',
    conflicted: file.index === 'U' || file.working_dir === 'U'
  }))

  const result = {
    branch: detached ? null : status.current || null,
    defaultBranch: await defaultBranchName(git),
    detached,
    ahead: status.ahead || 0,
    behind: status.behind || 0,
    staged: files.filter(f => f.staged).length,
    unstaged: files.filter(f => f.unstaged).length,
    untracked: status.not_added.length,
    conflicted: status.conflicted.length,
    changed: files.length,
    added: 0,
    removed: 0,
    files: files.slice(0, 200)
  }

  // +/- vs HEAD (staged + unstaged tracked changes). No HEAD yet → leave 0.
  try {
    const summary = await git.diffSummary(['HEAD'])
    result.added = summary.insertions
    result.removed = summary.deletions
  } catch {
    // No commits yet.
  }

  // `git diff HEAD` ignores untracked files, so a turn that only creates new
  // files (the common case — a fresh module) showed +0 in the rail while the
  // review pane counted them. Fold top-level untracked file insertions into
  // `added`; directories reported by the compact `normal` scan intentionally
  // remain at zero rather than recursively walking their contents.
  try {
    const untracked = status.not_added.slice(0, 500)

    for (let i = 0; i < untracked.length; i += UNTRACKED_LINE_COUNT_CONCURRENCY) {
      const batch = await Promise.all(
        untracked.slice(i, i + UNTRACKED_LINE_COUNT_CONCURRENCY).map(path => untrackedInsertions(cwd, path))
      )

      result.added += batch.reduce((sum, n) => sum + n, 0)
    }
  } catch {
    // Best-effort: a probe failure just leaves untracked lines uncounted.
  }

  return result
}

export {
  branchBase,
  doorSimpleGit,
  fileDiffVsHead,
  repoStatus,
  resolveRenamePath,
  REVIEW_FILE_CAP,
  reviewCommit,
  reviewCommitContext,
  reviewCreatePr,
  reviewDiff,
  reviewList,
  reviewPrList,
  reviewPush,
  reviewRevert,
  reviewRevParse,
  reviewShipInfo,
  reviewStage,
  reviewUnstage
}
