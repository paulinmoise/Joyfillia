// JOYBOT: the main process starts git and gh only in the places that decide their level (brief 277, slice 3, review
// 283 F4). A git goes through no-console-git.ts (execGit, hiddenGitSpawnSpec, execFolderGit, simpleGitPlacement), where
// the level is a required argument; the doors' simple-git is built in one place (doorSimpleGit); gh is started in one
// place (runGh). This reads every file of the main process and fails on a new way in. What it reads is the first
// argument of a child-process call, so a git started under a name that says neither git nor gh is not seen: the
// required level and the review stay the wall for that.
import fs from 'node:fs'
import path from 'node:path'

import { expect, it } from 'vitest'

const ROOT = __dirname

// The known starts outside no-console-git.ts, each with why it may stay: [file, what the call starts].
const ALLOWED: [string, string][] = [
  // gh, by its full path from outside the repository, in the app's empty folder (runGh; the third named exception).
  ['git-review-ops.ts', 'execFile(gh'],
  // The doors' one simple-git, placed by simpleGitPlacement at the level its caller names (doorSimpleGit).
  ['git-review-ops.ts', 'simpleGit('],
  // The engine's own install tree, asked its commit at start: the app's folder, not one a person or an Agent writes.
  ['bootstrap-runner.ts', "execFileSync(opts.gitBinary || 'git'"]
]

function sources(dir: string): string[] {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const file = path.join(dir, entry.name)

    if (entry.isDirectory()) {
      return entry.name === 'node_modules' ? [] : sources(file)
    }

    const test = /\.test\.ts$|-test-support\.ts$|^git-tests-at-owner-level\.ts$/.test(entry.name)

    return entry.name.endsWith('.ts') && !test ? [file] : []
  })
}

// The code without its comments, so a comment that names `spawn('git')` is not a call.
const code = (text: string) => text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:'"`])\/\/.*$/gm, '$1')

it('git and gh are started only through the places that decide their level', () => {
  const found: [string, string][] = []

  for (const file of sources(ROOT)) {
    const name = path.relative(ROOT, file).replace(/\\/g, '/')

    if (name === 'no-console-git.ts') {
      continue
    }

    const text = code(fs.readFileSync(file, 'utf8'))

    for (const call of text.matchAll(/\b(spawn|spawnSync|execFile|execFileSync|exec|execSync|fork)\s*\(\s*([^,)]*)/g)) {
      const first = call[2].trim()

      if (/\bgit\b|git(Bin|Binary)\b|resolveGitBinary|\bgh\b|ghBin|resolveGhBinary/i.test(first)) {
        found.push([name, `${call[1]}(${first}`])
      }
    }

    for (const _ of text.matchAll(/\bsimpleGit\s*\(/g)) {
      found.push([name, 'simpleGit('])
    }
  }

  expect(found.sort()).toEqual([...ALLOWED].sort())
})

it('no git-starting function of no-console-git.ts has a default level', () => {
  const text = code(fs.readFileSync(path.join(ROOT, 'no-console-git.ts'), 'utf8'))

  expect(text).not.toMatch(/level\s*=\s*'(owner|low)'/)
  expect(text).not.toMatch(/level\?:\s*GitLevel/)
})
