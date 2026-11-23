#!/usr/bin/env node
// Joyfillia's staging step (stage 7, phase 7b): the engine's bundle step, unedited, then Joyfillia's add-on.
//
//   node joybot-engine/release/stage.mjs [--out <payload folder>] [--ref <git ref>]
//
// The payload folder defaults to apps/desktop/build/agent-payload, where the build config takes it from. Then build
// the bundled app with JOYFILLIA_BUNDLED=1 and HERMES_DESKTOP_VARIANT=bundled (README.md).
//
// The engine's step puts a snapshot of the whole committed tree into the payload (scripts/bundles/native.py), so a
// joybot-engine/ is in it by accident, tests and all. This step replaces it with exactly what install.py needs,
// written from the same commit's files: no edit in the working tree, no link, nothing outside that folder.
// At first start the app runs <repo folder>/joybot-engine/install.py --if-needed with the bundled Python
// (apps/desktop/electron/bootstrap-runner.ts, joyfilliaAddonStep).
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')
const FOLDER = 'joybot-engine'

/** What install.py copies from: itself, the add-on, the Library's shelf. */
export const SHIPPED = ['install.py', 'addon/joybot', 'library']
const REQUIRED = ['install.py', 'addon/joybot/__init__.py', 'addon/joybot/VERSION']
const PLAIN_FILE = new Set(['100644', '100755'])

/** The engine's bundle step, exactly as the app's `payload` script runs it. */
export function runEngineBundleStep({ repoRoot, out, ref }, exec = execFileSync) {
  exec(process.execPath, [
    path.join(repoRoot, 'scripts', 'build', 'python.mjs'),
    path.join(repoRoot, 'scripts', 'bundles', 'stage.py'),
    '--out', out, '--ref', ref
  ], { cwd: repoRoot, stdio: 'inherit' })
}

function git(repoRoot, args, options = {}) {
  return execFileSync('git', args, { cwd: repoRoot, maxBuffer: 1 << 30, ...options })
}

/** The payload's repo folder, as the engine's manifest names it: a folder inside the payload, never the payload itself. */
function repoFolder(out) {
  const manifestPath = path.join(out, 'manifest.json')
  if (!fs.existsSync(manifestPath)) {
    throw new Error(`The engine's bundle step left no manifest at ${manifestPath}; nothing was added.`)
  }
  const repoDir = JSON.parse(fs.readFileSync(manifestPath, 'utf8'))?.runtime?.repoDir
  const folder = typeof repoDir === 'string' && repoDir && !path.isAbsolute(repoDir) ? path.resolve(out, repoDir) : null
  const relative = folder && path.relative(out, folder)
  if (!relative || relative.startsWith('..') || path.isAbsolute(relative)) {
    throw new Error(`The payload's manifest names no repo folder inside ${out}: ${JSON.stringify(repoDir)}.`)
  }
  return folder
}

/** Every file of the shipped parts at `commit`: path and blob id. A link or a submodule is refused. */
function shippedFiles(repoRoot, commit) {
  const listing = git(repoRoot, ['ls-tree', '-r', '-z', '--full-tree', commit, '--', ...SHIPPED.map(p => `${FOLDER}/${p}`)])
    .toString('utf8').split('\0').filter(Boolean)
  const files = listing.map(line => {
    const [meta, name] = line.split('\t')
    const [mode, type, blob] = meta.split(' ')
    const relative = name.slice(FOLDER.length + 1)
    if (type !== 'blob' || !PLAIN_FILE.has(mode)) {
      throw new Error(`${name} is not a plain file (mode ${mode}); the add-on ships plain files only.`)
    }
    if (!name.startsWith(`${FOLDER}/`) || relative.split('/').some(part => part === '' || part === '.' || part === '..')) {
      throw new Error(`${name} is not a path the add-on may ship.`)
    }
    return { relative, blob }
  })
  const missing = REQUIRED.filter(required => !files.some(file => file.relative === required))
  if (missing.length || !files.some(file => file.relative.startsWith('library/'))) {
    throw new Error(`The commit ${commit} is missing part of the add-on: ${missing.join(', ') || 'library/'}.`)
  }
  return files
}

/** The bytes of each blob, read in one call. */
function blobs(repoRoot, ids) {
  const output = git(repoRoot, ['cat-file', '--batch'], { input: ids.join('\n') + '\n' })
  const bytes = new Map()
  let at = 0
  for (const id of ids) {
    const end = output.indexOf(0x0a, at)
    const [named, type, size] = output.subarray(at, end).toString('utf8').split(' ')
    if (named !== id || type !== 'blob') {
      throw new Error(`git gave ${named} ${type} for ${id}.`)
    }
    const start = end + 1
    bytes.set(id, output.subarray(start, start + Number(size)))
    at = start + Number(size) + 1
  }
  return bytes
}

/** Replace the payload's joybot-engine/ with the shipped parts of `commit`. */
export function addJoybotEngine({ repoRoot, out, commit }) {
  const files = shippedFiles(repoRoot, commit)
  const contents = blobs(repoRoot, [...new Set(files.map(file => file.blob))])
  const target = path.join(repoFolder(out), FOLDER)
  fs.rmSync(target, { recursive: true, force: true })
  for (const { relative, blob } of files) {
    const destination = path.join(target, ...relative.split('/'))
    fs.mkdirSync(path.dirname(destination), { recursive: true })
    fs.writeFileSync(destination, contents.get(blob), { flag: 'wx' })
  }
  return { target, files: files.length }
}

/** The engine's step, then the add-on, both from one commit. */
export function stage({ repoRoot = REPO_ROOT, out, ref = 'HEAD', runEngine = runEngineBundleStep }) {
  repoRoot = path.resolve(repoRoot)
  out = path.resolve(out)
  const commit = git(repoRoot, ['rev-parse', '--verify', `${ref}^{commit}`]).toString('utf8').trim()
  runEngine({ repoRoot, out, ref: commit })
  return { commit, ...addJoybotEngine({ repoRoot, out, commit }) }
}

function option(args, name, fallback) {
  const at = args.indexOf(name)
  if (at === -1) return fallback
  if (!args[at + 1] || args[at + 1].startsWith('--')) throw new Error(`${name} needs a value.`)
  return args[at + 1]
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const args = process.argv.slice(2)
    const out = option(args, '--out', path.join(REPO_ROOT, 'apps', 'desktop', 'build', 'agent-payload'))
    const result = stage({ out, ref: option(args, '--ref', 'HEAD') })
    console.log(`joybot-engine: ${result.files} files from ${result.commit.slice(0, 12)} into ${result.target}`)
  } catch (error) {
    console.error(`[stage] ${error instanceof Error ? error.message : String(error)}`)
    process.exitCode = 1
  }
}
