// JOYBOT: the main process starts git and gh only in the places that decide their level (brief 277, slice 3, review
// 283 F4). A git goes through no-console-git.ts (execGit, hiddenGitSpawnSpec, execFolderGit, simpleGitPlacement), where
// the level is a required argument; the doors' simple-git is built in one place (doorSimpleGit); gh is started in one
// place (runGh). This reads every file of the main process, test support included, and fails on a new way in.
// JOYBOT: review 287 (N6) found four ways past the first version: a function passed on (`promisify(execFile)`), an
// import under another name (`spawn as launch`), a program name put together (`['g', 'it'].join('')`), and a file
// skipped for its name (`*-test-support.ts`). So every start of a child of the main process is listed below, whatever
// it starts: a new one, or a changed one, fails until it is looked at and listed. What cannot be seen from the text:
// a listed variable (`command`, `file`) that comes to hold git; for that, the required level and the review stand in.
import fs from 'node:fs'
import path from 'node:path'

import { expect, it } from 'vitest'

const ROOT = __dirname

// The known git and gh starts outside no-console-git.ts, each with why it may stay: [file, what the call starts].
const ALLOWED: [string, string][] = [
  // gh, by its full path from outside the repository, in the app's empty folder, given no folder (runGh).
  ['git-review-ops.ts', 'execFile(gh'],
  // The doors' one simple-git, placed by simpleGitPlacement at the level its caller names (doorSimpleGit).
  ['git-review-ops.ts', 'simpleGit('],
  // The engine's own install tree, asked its commit at start: the app's folder, not one a person or an Agent writes.
  ['bootstrap-runner.ts', "execFileSync(opts.gitBinary || 'git'"]
]

// Every start of a child in the main process, `file: function(first argument`, and every place a start function is
// handed on (`passed on`), where what it later starts is the receiver's to show. Sorted by file.
const STARTS = [
  'appinstaller-checker.ts: execFile passed on',
  'backend-claim.ts: execFile(command',
  'backend-probes.ts: spawn(command',
  'bootstrap-runner.ts: execFile passed on',
  'bootstrap-runner.ts: execFileSync(opts.gitBinary || \'git\'',
  'bootstrap-runner.ts: spawn(ps',
  'bootstrap-runner.ts: spawn(\'bash\'',
  'desktop-plugin-install.ts: spawn(spec.command',
  'door-key.ts: spawn(options.python',
  'engine-client-folder.ts: execFileSync(program',
  'gateway-stop-before-update.ts: execFileSync passed on',
  'gateway-stop-before-update.ts: execFileSync passed on',
  'git-level-test-support.ts: execFileSync(candidate',
  // The tests' stand-in ssh, a script that serves git upload-pack and receive-pack in scratch (tests only).
  'git-remote-test-support.ts: child_process taken whole',
  'git-review-ops.ts: execFile(gh',
  'hermes-process.ts: execSync(`ps -p ${pid} -o args=`',
  'local-gateway-python.ts: spawn(command',
  'local-gateway-python.ts: spawn(windowsShellCommand(backend.command',
  'local-gateway.ts: spawn(windowsShellCommand(backend.command',
  'local-runtime-version.ts: execFile(command',
  'main.ts: execFileSync passed on',
  'main.ts: execFileSync(candidate',
  'main.ts: execFileSync(\'powershell\'',
  'main.ts: execFileSync(\'taskkill\'',
  'main.ts: execFileSync(file',
  'main.ts: spawn(cmd',
  'main.ts: spawn(\'fc-cache\'',
  'main.ts: spawn(launch.command',
  'main.ts: spawn(ssh',
  'main.ts: spawn(py',
  'main.ts: spawn(runner',
  'native-gesture-monitor.ts: spawn passed on',
  'no-console-git.ts: execFile(\'taskkill\'',
  'no-console-git.ts: execFileSync(\'taskkill\'',
  'no-console-git.ts: spawn(spec.command',
  'pre-update-backup-config.ts: execFile passed on',
  'preview-signins.ts: spawn(windowsShellCommand(backend.command',
  // taskkill.exe from System32 (an absolute drive path), the arguments fixed, the id a positive whole number (brief 319).
  'pty-kill.ts: execFileSync passed on',
  'relaunch-target.ts: spawn(shell.file',
  'remote-ssh-exec.test-helpers.ts: spawn(shell',
  'shell-path.ts: execFile passed on',
  'shell-path.ts: execFile passed on',
  'ssh-connection.ts: spawn passed on',
  'ssh-connection.ts: spawn passed on',
  'terminal-ipc.ts: execFile(\'lsof\'',
  'update-marker.test-helpers.ts: spawn(process.execPath',
  'update-marker.test-helpers.ts: spawn(process.execPath',
  'update-marker.test-helpers.ts: spawn(process.execPath',
  'update-marker.ts: execFile(file',
  'update-marker.ts: execFileSync(\'ps\'',
  'update-marker.ts: execFileSync(\'getconf\'',
  'update-marker.ts: execFileSync(\'ps\'',
  'update-marker.ts: execFileSync(\'powershell.exe\'',
  'updater-process.ts: execFile(probe.command',
  'updater-process.ts: execFileSync(\'/usr/bin/xattr\'',
  'updater-process.ts: execFileSync(\'/usr/bin/codesign\'',
  'updater-process.ts: execFileSync(\'/usr/bin/codesign\'',
  'updater-process.ts: spawn(updater',
  'updater-process.ts: spawn passed on',
  'updater-process.ts: spawnSync(probe.command',
  'updater/channel-native.ts: execFile(file',
  'updater/checkout-source.ts: execFile passed on',
  'updater/marker-helper.ts: spawn passed on',
  'updater/marker-helper.ts: spawn(command',
  'updater/relaunch-waiter.ts: execFile(path.win32.resolve(POWERSHELL_PATH',
  'updater/relaunch-waiter.ts: spawn passed on',
  'updater/state-db-preflight.ts: execFile passed on',
  'windows-user-env.ts: execFileSync passed on',
  'wsl-clipboard-image.ts: execFileSync passed on',
  'wsl-path-bridge.ts: execFileSync(\'wsl.exe\'',
  'wslg-launch-process.ts: spawn(process.execPath',
]

// The only places that ask for the Owner's level by name, outside the three named sites: [file, how many].
const OWNER_LEVEL: [string, number][] = [
  // Installing a desktop plugin: git in the app's own plugin folder, and its version.
  ['desktop-plugin-install.ts', 3],
  // The Owner's own credential helpers, from his system and global settings, in the app's empty folder (F6).
  ['git-careful.ts', 1],
  // The app's self-update: git in the engine's own install tree.
  ['main.ts', 1]
]

const FUNCTIONS = ['spawn', 'spawnSync', 'exec', 'execSync', 'execFile', 'execFileSync', 'fork']

function sources(dir: string): string[] {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const file = path.join(dir, entry.name)

    if (entry.isDirectory()) {
      return entry.name === 'node_modules' ? [] : sources(file)
    }

    return entry.name.endsWith('.ts') && !entry.name.endsWith('.test.ts') ? [file] : []
  })
}

const blank = (text: string) => text.replace(/./g, ' ')

// The code without its comments, and without what its strings say, at the same places, so a comment or a string that
// names `spawn('git')` is not a call.
const withoutComments = (text: string) =>
  text
    .replace(/\/\*[\s\S]*?\*\//g, blank)
    .replace(/(^|[^:'"`\\])\/\/.*$/gm, (line, before) => before + blank(line.slice(before.length)))

const withoutStrings = (text: string) =>
  text.replace(/'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`/g, quoted => quoted[0] + blank(quoted.slice(1, -1)) + quoted[0])

const named = (file: string) => path.relative(ROOT, file).replace(/\\/g, '/')

// What every file starts: its calls of the child-process functions under the names it imported them by.
function startsIn(file: string): string[] {
  const name = named(file)
  const text = withoutComments(fs.readFileSync(file, 'utf8'))
  const bare = withoutStrings(text)

  const imports = [...bare.matchAll(/import\s*(type\s*)?\{([^}]*)\}\s*from\s*['"]/g)].filter(found =>
    /^['"](?:node:)?child_process['"]/.test(text.slice(found.index + found[0].length - 1))
  )

  const local = new Map<string, string>()
  const found: string[] = []

  for (const clause of imports) {
    for (const part of clause[1] ? [] : clause[2].split(',')) {
      const [original, alias] = part.trim().split(/\s+as\s+/)

      if (FUNCTIONS.includes(original)) {
        local.set((alias ?? original).trim(), original)
      }
    }
  }

  // child_process taken some other way: as a whole, by default, by require or by a dynamic import (a script a file
  // writes out included).
  for (const _ of text.matchAll(/(?:import\s*\*\s*as\s+\w+\s+from|import\s+\w+\s+from|require\(|import\()\s*['"](?:node:)?child_process['"]/g)) {
    found.push(`${name}: child_process taken whole`)
  }

  const spans = imports.map(clause => [clause.index, clause.index + clause[0].length])

  for (const [alias, original] of local) {
    for (const use of bare.matchAll(new RegExp(`(?<![.\\w$])${alias}\\b(?!\\s*:)`, 'g'))) {
      if (spans.some(([from, to]) => use.index >= from && use.index < to) || /typeof\s+$/.test(bare.slice(0, use.index))) {
        continue
      }

      const after = text.slice(use.index + alias.length)
      const call = /^\s*(?:<[^>]*>)?\s*\(/.exec(after)

      found.push(
        call
          ? `${name}: ${original}(${after.slice(call[0].length).trimStart().split(/,|\)\s*[;\n]|\n/)[0].trim()}`
          : `${name}: ${original} passed on`
      )
    }
  }

  return found
}

it('git and gh are started only through the places that decide their level', () => {
  const found: [string, string][] = []

  for (const file of sources(ROOT)) {
    const name = named(file)

    if (name === 'no-console-git.ts') {
      continue
    }

    for (const start of startsIn(file)) {
      const what = start.slice(name.length + 2)

      if (/\bgit\b|git(Bin|Binary)\b|resolveGitBinary|\bgh\b|ghBin|resolveGhBinary/i.test(what.replace(/^\w+\(/, ''))) {
        found.push([name, what])
      }
    }

    for (const _ of withoutStrings(withoutComments(fs.readFileSync(file, 'utf8'))).matchAll(/\bsimpleGit\s*\(/g)) {
      found.push([name, 'simpleGit('])
    }
  }

  expect(found.sort()).toEqual([...ALLOWED].sort())
})

it('every start of a child of the main process is a known one (review 287, N6)', () => {
  expect(sources(ROOT).sort().flatMap(startsIn)).toEqual(STARTS)
})

it('the reviewer\'s four ways past the first scan are each seen', () => {
  const probe = path.join(ROOT, 'joyfillia-start-probe-test-support.ts')

  const ways = [
    "import { execFile } from 'node:child_process'\nimport { promisify } from 'node:util'\nvoid promisify(execFile)('git')\n",
    "import { spawn as launch } from 'node:child_process'\nlaunch('git', ['status'])\n",
    "import { spawn } from 'node:child_process'\nconst bin = ['g', 'it'].join('')\nspawn(bin)\n",
    "import * as cp from 'node:child_process'\ncp.spawn('git')\n"
  ]

  try {
    for (const way of ways) {
      fs.writeFileSync(probe, way)
      expect(startsIn(probe), way).not.toEqual([])
    }
  } finally {
    fs.rmSync(probe, { force: true })
  }
})

it('the Owner\'s level is asked for by name only at the known places', () => {
  const found = new Map<string, number>()

  for (const file of sources(ROOT)) {
    const name = named(file)
    const text = withoutComments(fs.readFileSync(file, 'utf8'))
    const count = [...text.matchAll(/level\s*:\s*['"]owner['"]/g)].length

    if (count > 0 && name !== 'no-console-git.ts') {
      found.set(name, count)
    }
  }

  expect([...found].sort()).toEqual([...OWNER_LEVEL].sort())
})

it('no file of the main process uses a test-support file', () => {
  for (const file of sources(ROOT)) {
    if (/-test-support\.ts$|\.test-helpers\.ts$|^git-tests-at-owner-level\.ts$/.test(path.basename(file))) {
      continue
    }

    expect(fs.readFileSync(file, 'utf8'), named(file)).not.toMatch(/from\s+['"]\.{1,2}\/[^'"]*(?:-test-support|\.test-helpers|git-tests-at-owner-level)['"]/)
  }
})

it('no git-starting function of no-console-git.ts has a default level', () => {
  const text = withoutComments(fs.readFileSync(path.join(ROOT, 'no-console-git.ts'), 'utf8'))

  expect(text).not.toMatch(/level\s*=\s*'(owner|low)'/)
  expect(text).not.toMatch(/level\?:\s*GitLevel/)
})
