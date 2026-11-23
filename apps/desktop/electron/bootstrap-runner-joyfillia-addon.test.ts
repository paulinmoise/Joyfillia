// JOYBOT: Joyfillia's add-on at first start (stage 7, phase 7b). Before the engine starts, a bundled
// Joyfillia build runs its own install.py --if-needed on the data folder with the bundled Python.
import assert from 'node:assert/strict'
import path from 'node:path'

import { test } from 'vitest'

import { joyfilliaAddonStep } from './bootstrap-runner'
import type { InstallStamp } from './install-stamp'

const payload = {
  storePython: path.join('/app', 'agent-payload', 'tools', 'python', 'python.exe'),
  repoDir: path.join('/app', 'agent-payload', 'hermes-agent'),
  sitePackages: path.join('/app', 'agent-payload', 'venv', 'Lib', 'site-packages')
}

const joyfilliaStamp = {
  payload: 'bundled',
  joyfillia: { release: false, packageName: 'Joyfillia.JoyfilliaTest', publisher: 'CN=Joyfillia Test', feedBaseUrl: '', serviceUrl: '', publicKeys: null }
} as unknown as InstallStamp

const engineStamp = { payload: 'bundled' } as unknown as InstallStamp

// A stand-in environment: the test never reads, prints or keeps the real one.
const baseEnv = { PATH: '/bin', PYTHONPATH: '/somewhere/else' }

type Call = { file: string; args: readonly string[]; options: any }

function fakeExec(result: { error?: any; stdout?: string; stderr?: string; never?: boolean } = {}) {
  const calls: Call[] = []

  const exec = (file: string, args: readonly string[], options: any, callback: any) => {
    calls.push({ file, args, options })

    if (!result.never) {
      setImmediate(() => callback(result.error ?? null, result.stdout ?? '', result.stderr ?? ''))
    }
  }

  return { calls, exec }
}

function step(overrides: Record<string, unknown> = {}) {
  const lines: string[] = []

  const run = joyfilliaAddonStep({
    installStamp: joyfilliaStamp,
    payload,
    hermesHome: path.join('/data', 'home'),
    log: (line: string) => lines.push(line),
    env: baseEnv,
    ...overrides
  })

  return { lines, run }
}

test('a bundled Joyfillia build runs its install.py --if-needed with the bundled Python, on the data folder', async () => {
  const { calls, exec } = fakeExec({ stdout: 'data folder: x\nadd-on: installed\n' })
  const { lines, run } = step({ execFileImpl: exec })

  const result = await run()

  assert.deepEqual(result, { ran: true, ok: true, code: 0 })
  assert.equal(calls.length, 1)
  assert.equal(calls[0].file, payload.storePython)
  assert.deepEqual(calls[0].args, ['-P', path.join(payload.repoDir, 'joybot-engine', 'install.py'), '--if-needed'])
  assert.equal(calls[0].options.env.HERMES_HOME, path.join('/data', 'home'))
  assert.equal(calls[0].options.env.PYTHONPATH, [payload.repoDir, payload.sitePackages].join(path.delimiter))
  assert.equal(calls[0].options.env.PYTHONIOENCODING, 'utf-8')
  assert.equal(calls[0].options.env.PATH, '/bin')
  assert.equal(calls[0].options.windowsHide, true)
  assert.ok(calls[0].options.timeout > 0)
  assert.ok(lines.includes('[joyfillia-addon] add-on: installed'))
})

test('it runs once per start, however often the engine is resolved', async () => {
  const { calls, exec } = fakeExec({ stdout: 'add-on: already up to date (version 75)\n' })
  const { run } = step({ execFileImpl: exec })

  const [first, second] = await Promise.all([run(), run()])
  const third = await run()

  assert.equal(calls.length, 1)
  assert.deepEqual(first, second)
  assert.deepEqual(first, third)
})

test('an engine variant, or a build without a payload, never runs it', async () => {
  for (const overrides of [{ installStamp: engineStamp }, { installStamp: null }, { payload: null }]) {
    const { calls, exec } = fakeExec()
    const { run } = step({ execFileImpl: exec, ...overrides })

    assert.deepEqual(await run(), { ran: false })
    assert.equal(calls.length, 0)
  }
})

test('a failed run is logged and resolves: the engine starts anyway', async () => {
  const error = Object.assign(new Error('Command failed'), { code: 1 })
  const { exec } = fakeExec({ error, stdout: 'frank: FAILED (PermissionError)\n' })
  const { lines, run } = step({ execFileImpl: exec })

  assert.deepEqual(await run(), { ran: true, ok: false, code: 1 })
  assert.ok(lines.includes('[joyfillia-addon] frank: FAILED (PermissionError)'))
  assert.ok(lines.some(line => /exited 1; the engine starts anyway/.test(line)))
})

test('a Python that cannot be started resolves too', async () => {
  const exec = () => {
    throw Object.assign(new Error('spawn ENOENT'), { code: 'ENOENT' })
  }

  const { lines, run } = step({ execFileImpl: exec })

  assert.deepEqual(await run(), { ran: true, ok: false, code: 'ENOENT' })
  assert.ok(lines.some(line => /the engine starts anyway/.test(line)))
})

test('a run that never answers resolves at the deadline', async () => {
  const { exec } = fakeExec({ never: true })
  const { lines, run } = step({ execFileImpl: exec, timeoutMs: 20 })

  assert.deepEqual(await run(), { ran: true, ok: false, code: 'timeout' })
  assert.ok(lines.some(line => /did not finish in 20 ms/.test(line)))
})
