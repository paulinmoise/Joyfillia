'use strict'

// JOYBOT: brief 307 (ledger, 7 December 2026, item 2). The one place that says which Electron fuses a packaged
// Joyfillia ships off, and the check that reads them back from the built program. With these on, `--inspect-brk`
// and NODE_OPTIONS act before main.ts can refuse a debugging switch (brief 303), and ELECTRON_RUN_AS_NODE turns
// the signed program into a plain Node. electron-builder.config.cjs hands `electronFusesConfig()` to the packager;
// scripts/run-electron-builder.mjs fails a package build whose program still has one on.
// Usage: node electron-fuses.cjs <program, or a macOS .app>

const fs = require('node:fs')
const path = require('node:path')

// Electron's fuse wire: this sentinel, a version byte, a length byte, then one byte per fuse.
const SENTINEL = Buffer.from('dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX')
const STATES = { 0x30: 'off', 0x31: 'on', 0x72: 'removed' }

/** electron-builder's name for each fuse that must be off, with its place on wire version 1. */
const REQUIRED_OFF = Object.freeze({ runAsNode: 0, enableNodeOptionsEnvironmentVariable: 2, enableNodeCliInspectArguments: 3 })

/** The packager's `electronFuses`: the required ones off, every other fuse left as Electron ships it. */
function electronFusesConfig() {
  return /** @type {Record<keyof typeof REQUIRED_OFF, false>} */ (Object.fromEntries(Object.keys(REQUIRED_OFF).map(name => [name, false])))
}

/**
 * Every fuse wire in a program, by name of the required fuses.
 * @param {Buffer} program
 * @returns {{ version: number, states: Record<string, string> }[]}
 */
function readFuseWires(program) {
  const wires = []
  for (let at = program.indexOf(SENTINEL); at !== -1; at = program.indexOf(SENTINEL, at + 1)) {
    const start = at + SENTINEL.length
    const version = program[start]
    const length = program[start + 1] ?? 0
    /** @type {Record<string, string>} */
    const states = {}
    for (const [name, index] of Object.entries(REQUIRED_OFF)) {
      const byte = index < length ? program[start + 2 + index] : undefined
      states[name] = byte === undefined ? 'absent' : STATES[/** @type {keyof typeof STATES} */ (byte)] ?? 'unreadable'
    }
    wires.push({ version, states })
  }
  return wires
}

/** @param {Buffer} program @returns {string[]} why the program fails; empty when every required fuse is off */
function fuseProblems(program) {
  const wires = readFuseWires(program)
  if (wires.length === 0) return ['no fuse wire found (not an Electron program?)']
  const problems = []
  for (const { version, states } of wires) {
    if (version !== 1) {
      problems.push(`fuse wire version ${version}, this check reads version 1`)
      continue
    }
    for (const [name, state] of Object.entries(states)) if (state !== 'off') problems.push(`${name} is ${state}`)
  }
  return problems
}

/** On macOS the wire lives in the Electron framework, not in the .app's own binary. @param {string} program */
function fuseFile(program) {
  const framework = ['Contents', 'Frameworks', 'Electron Framework.framework', 'Electron Framework']
  if (program.endsWith('.app')) return path.resolve(program, ...framework)
  const inner = program.match(/^(.*\.app)[\\/]Contents[\\/]MacOS[\\/]/)
  return inner ? path.resolve(inner[1], ...framework) : program
}

/** @param {string} file */
function holdsWire(file) {
  return fs.readFileSync(file).includes(SENTINEL)
}

/**
 * The built program of one target under electron-builder's output folder, named as the packager names its
 * folders (`win-unpacked`, `linux-arm64-unpacked`, `mac`, `mac-arm64`; x64 has no suffix).
 * @param {string} output @param {string} platform @param {string} arch @returns {string[]}
 */
function packagedPrograms(output, platform, arch) {
  const key = { win32: 'win', linux: 'linux', darwin: 'mac' }[platform]
  if (!key) return []
  const folder = path.join(output, `${key}${arch === 'x64' ? '' : `-${arch}`}${key === 'mac' ? '' : '-unpacked'}`)
  if (!fs.existsSync(folder)) return []
  const entries = fs.readdirSync(folder, { withFileTypes: true })
  if (key === 'mac') {
    return entries.filter(entry => entry.isDirectory() && entry.name.endsWith('.app'))
      .map(entry => fuseFile(path.join(folder, entry.name))).filter(file => fs.existsSync(file))
  }
  return entries.filter(entry => entry.isFile() && (key === 'win' ? entry.name.endsWith('.exe') : !entry.name.includes('.')))
    .map(entry => path.join(folder, entry.name)).filter(holdsWire)
}

/** @param {string} output @param {string} platform @param {string} arch @returns {string[]} */
function packagedProblems(output, platform, arch) {
  const programs = packagedPrograms(output, platform, arch)
  if (programs.length === 0) return [`no packaged program for ${platform}-${arch} under ${output}`]
  return programs.flatMap(program => fuseProblems(fs.readFileSync(program)).map(problem => `${program}: ${problem}`))
}

module.exports = { REQUIRED_OFF, electronFusesConfig, readFuseWires, fuseProblems, fuseFile, packagedPrograms, packagedProblems }

if (require.main === module) {
  const target = process.argv[2]
  if (!target) {
    console.error('usage: node electron-fuses.cjs <program, or a macOS .app>')
    process.exit(2)
  }
  const file = fuseFile(path.resolve(target))
  const program = fs.readFileSync(file)
  for (const [index, { version, states }] of readFuseWires(program).entries()) {
    console.log(`${file} (wire ${index + 1}, version ${version})`)
    for (const [name, state] of Object.entries(states)) console.log(`  ${name}: ${state}`)
  }
  const problems = fuseProblems(program)
  for (const problem of problems) console.error(`${file}: ${problem}`)
  process.exit(problems.length ? 1 : 0)
}
