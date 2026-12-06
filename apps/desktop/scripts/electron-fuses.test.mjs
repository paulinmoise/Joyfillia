import assert from 'node:assert/strict'
import { test } from 'vitest'
import { spawnSync } from 'node:child_process'
import { createRequire } from 'node:module'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

const require = createRequire(import.meta.url)
const fuses = require('../electron-fuses.cjs')
const CLI = path.join(import.meta.dirname, '..', 'electron-fuses.cjs')
const SENTINEL = 'dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX'

/** A fake binary holding one fuse wire per entry: version 1, one char per fuse ('0', '1', 'r'). */
function binary(...wires) {
  return Buffer.concat([Buffer.from('MZ junk before'), ...wires.flatMap(wire => [
    Buffer.from(SENTINEL), Buffer.from([1, wire.length]), Buffer.from(wire), Buffer.from('junk between')
  ])])
}

// Electron 44's wire, all nine fuses: the three of brief 307 (0, 2, 3) off, the others as Electron ships them.
const SAFE = '010001001'

function withFile(content, run) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'fuses-'))
  try {
    const file = path.join(dir, 'Joyfillia')
    fs.writeFileSync(file, content)
    return run(file, dir)
  } finally {
    fs.rmSync(dir, { recursive: true, force: true })
  }
}

test('the three fuses of brief 307 are named once, by index, and stated off', () => {
  assert.deepEqual(fuses.REQUIRED_OFF, { runAsNode: 0, enableNodeOptionsEnvironmentVariable: 2, enableNodeCliInspectArguments: 3 })
  assert.deepEqual(fuses.electronFusesConfig(), { runAsNode: false, enableNodeOptionsEnvironmentVariable: false, enableNodeCliInspectArguments: false })
})

test('the packaging config hands electron-builder exactly those three fuses, off', () => {
  const config = require('../electron-builder.config.cjs')
  assert.deepEqual(config.electronFuses, { runAsNode: false, enableNodeOptionsEnvironmentVariable: false, enableNodeCliInspectArguments: false })
})

test('a program with the three fuses off passes', () => {
  assert.deepEqual(fuses.fuseProblems(binary(SAFE)), [])
  // Two slices of a universal macOS binary, both off.
  assert.deepEqual(fuses.fuseProblems(binary(SAFE, SAFE)), [])
})

test('each of the three left on fails and is named', () => {
  for (const [name, index] of Object.entries(fuses.REQUIRED_OFF)) {
    const wire = SAFE.slice(0, index) + '1' + SAFE.slice(index + 1)
    const problems = fuses.fuseProblems(binary(wire))
    assert.equal(problems.length, 1, name)
    assert.match(problems[0], new RegExp(`${name} is on`))
  }
  // Only one slice of two left on still fails.
  assert.equal(fuses.fuseProblems(binary(SAFE, '110001001')).length, 1)
})

test('a missing sentinel, a short wire, a removed fuse, a strange state or version fail', () => {
  assert.match(fuses.fuseProblems(Buffer.from('no electron here')).join(), /no fuse wire/)
  assert.match(fuses.fuseProblems(binary('00')).join(), /enableNodeCliInspectArguments is absent/)
  assert.match(fuses.fuseProblems(binary('r10001001')).join(), /runAsNode is removed/)
  assert.match(fuses.fuseProblems(binary('010x01001')).join(), /enableNodeCliInspectArguments is unreadable/)
  const v2 = Buffer.concat([Buffer.from(SENTINEL), Buffer.from([2, 9]), Buffer.from(SAFE)])
  assert.match(fuses.fuseProblems(v2).join(), /version 2/)
  // A wire cut by the end of the file.
  const cut = Buffer.concat([Buffer.from(SENTINEL), Buffer.from([1, 9]), Buffer.from('0')])
  assert.match(fuses.fuseProblems(cut).join(), /absent/)
})

test('fuseFile finds the macOS framework that holds the wire', () => {
  const framework = path.join('Contents', 'Frameworks', 'Electron Framework.framework', 'Electron Framework')
  assert.equal(fuses.fuseFile('/x/Joyfillia.app'), path.resolve('/x/Joyfillia.app', framework))
  assert.equal(fuses.fuseFile('/x/Joyfillia.app/Contents/MacOS/Joyfillia'), path.resolve('/x/Joyfillia.app', framework))
  assert.equal(fuses.fuseFile('/x/linux-unpacked/joyfillia'), '/x/linux-unpacked/joyfillia')
})

test('packagedPrograms finds the built program of the target only', () => {
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'fuses-out-'))
  try {
    const put = (rel, content = binary(SAFE)) => {
      fs.mkdirSync(path.dirname(path.join(out, rel)), { recursive: true })
      fs.writeFileSync(path.join(out, rel), content)
    }
    put('win-unpacked/Joyfillia.exe')
    put('win-unpacked/elevate.exe', 'not electron')
    put('win-unpacked/ffmpeg.dll', 'not electron')
    put('win-arm64-unpacked/Joyfillia.exe', binary('111111111'))
    put('linux-unpacked/joyfillia')
    put('linux-unpacked/chrome_crashpad_handler', 'not electron')
    put('linux-unpacked/libffmpeg.so', 'not electron')
    put('mac-arm64/Joyfillia.app/Contents/Frameworks/Electron Framework.framework/Electron Framework')
    assert.deepEqual(fuses.packagedPrograms(out, 'win32', 'x64'), [path.join(out, 'win-unpacked/Joyfillia.exe')])
    assert.deepEqual(fuses.packagedPrograms(out, 'linux', 'x64'), [path.join(out, 'linux-unpacked/joyfillia')])
    assert.deepEqual(fuses.packagedPrograms(out, 'darwin', 'arm64'),
      [path.join(out, 'mac-arm64/Joyfillia.app/Contents/Frameworks/Electron Framework.framework/Electron Framework')])
    assert.deepEqual(fuses.packagedProblems(out, 'win32', 'x64'), [])
    assert.match(fuses.packagedProblems(out, 'win32', 'arm64').join(), /runAsNode is on/)
    assert.match(fuses.packagedProblems(out, 'linux', 'arm64').join(), /no packaged program/)
  } finally {
    fs.rmSync(out, { recursive: true, force: true })
  }
})

test('the command prints each fuse and exits 1 when one is on', () => {
  withFile(binary(SAFE), file => {
    const ok = spawnSync(process.execPath, [CLI, file], { encoding: 'utf8' })
    assert.equal(ok.status, 0, ok.stderr)
    assert.match(ok.stdout, /runAsNode: off/)
    assert.match(ok.stdout, /enableNodeCliInspectArguments: off/)
  })
  withFile(binary('110001001'), file => {
    const bad = spawnSync(process.execPath, [CLI, file], { encoding: 'utf8' })
    assert.equal(bad.status, 1)
    assert.match(bad.stderr, /runAsNode is on/)
  })
  const none = spawnSync(process.execPath, [CLI], { encoding: 'utf8' })
  assert.equal(none.status, 2)
})
