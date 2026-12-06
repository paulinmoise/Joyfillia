import assert from 'node:assert/strict'
import childProcess from 'node:child_process'
import { createRequire } from 'node:module'
import path from 'node:path'

import { afterEach, test, vi } from 'vitest'

import { killPty, taskkillTree } from './pty-kill'

// JOYBOT: brief 307, review 309 finding 1. node-pty's own Windows agent code (lib/windowsPtyAgent.js, loaded for
// real: only its constructor needs the native module). Its kill() forks `conpty_console_list_agent`; a packaged
// Joyfillia has the RunAsNode fuse off, where Electron's `child_process.fork` throws.
const require = createRequire(import.meta.url)
const { WindowsPtyAgent } = require(path.join(path.dirname(require.resolve('node-pty/package.json')), 'lib/windowsPtyAgent.js'))

const ELECTRON_FORK_ERROR = 'child_process.fork() is not supported when the runAsNode fuse is disabled'

function windowsTerminal(order: string[]) {
  const agent = Object.create(WindowsPtyAgent.prototype)
  Object.assign(agent, {
    _useConpty: true,
    _useConptyDll: false,
    _inSocket: { readable: true },
    _outSocket: { readable: true },
    _conoutSocketWorker: { dispose: () => {} },
    _ptyNative: { kill: vi.fn(() => order.push('pty closed')) },
    _pty: 1,
    _innerPid: 4242
  })

  return { _agent: agent, pid: 4242, kill: () => agent.kill(), agent }
}

const unhandled: unknown[] = []
const onUnhandled = (reason: unknown) => unhandled.push(reason)

function forkLikePackagedElectron() {
  return vi.spyOn(childProcess, 'fork').mockImplementation(() => {
    throw new Error(ELECTRON_FORK_ERROR)
  })
}

async function settle() {
  await new Promise(resolve => setTimeout(resolve, 20))
}

afterEach(() => {
  vi.restoreAllMocks()
  process.off('unhandledRejection', onUnhandled)
  unhandled.length = 0
})

test('control: node-pty alone forks on kill, and in a packaged app that fork rejects unhandled', async () => {
  process.on('unhandledRejection', onUnhandled)
  const fork = forkLikePackagedElectron()
  const terminal = windowsTerminal([])

  terminal.kill()
  await settle()

  assert.equal(fork.mock.calls.length, 1)
  assert.match(String(unhandled[0]), /runAsNode fuse is disabled/)
})

test('a Windows kill never forks: the shell tree is killed by pid first, then the console closed', async () => {
  process.on('unhandledRejection', onUnhandled)
  const fork = forkLikePackagedElectron()
  const order: string[] = []
  const terminal = windowsTerminal(order)
  const killTree = vi.fn((pid: number) => order.push(`tree ${pid}`))

  killPty(terminal, { shellRunning: true }, { isWindows: true, killTree, log: () => {} })
  await settle()

  assert.equal(fork.mock.calls.length, 0, 'a kill must not call child_process.fork')
  assert.deepEqual(order, ['tree 4242', 'pty closed'])
  assert.deepEqual(unhandled, [])
})

test('a shell that already exited is not tree-killed: its pid may belong to someone else now', async () => {
  const fork = forkLikePackagedElectron()
  const order: string[] = []
  const killTree = vi.fn()

  killPty(windowsTerminal(order), { shellRunning: false }, { isWindows: true, killTree, log: () => {} })
  await settle()

  assert.equal(killTree.mock.calls.length, 0)
  assert.equal(fork.mock.calls.length, 0)
  assert.deepEqual(order, ['pty closed'])
})

test('a failed tree kill is logged and the console still closes', () => {
  const order: string[] = []
  const log = vi.fn()

  killPty(windowsTerminal(order), { shellRunning: true }, {
    isWindows: true,
    killTree: () => {
      throw new Error('Access is denied')
    },
    log
  })

  assert.deepEqual(order, ['pty closed'])
  assert.match(String(log.mock.calls[0]?.[0]), /Access is denied/)
})

test('a node-pty whose agent changed shape is logged, never silently forked into', () => {
  const log = vi.fn()
  const kill = vi.fn()

  killPty({ pid: 7, kill }, { shellRunning: true }, { isWindows: true, killTree: () => {}, log })

  assert.equal(kill.mock.calls.length, 1)
  assert.match(String(log.mock.calls[0]?.[0]), /node-pty/)
})

test('outside Windows only the pty is killed', () => {
  const kill = vi.fn()
  const killTree = vi.fn()

  killPty({ pid: 7, kill }, { shellRunning: true }, { isWindows: false, killTree, log: () => {} })

  assert.equal(kill.mock.calls.length, 1)
  assert.equal(killTree.mock.calls.length, 0)
})

test('the tree kill runs taskkill from System32 with fixed arguments and no shell', () => {
  const exec = vi.fn()

  taskkillTree(4242, { exec, systemRoot: 'C:\\Windows' })

  const [program, args, options] = exec.mock.calls[0]

  assert.equal(program, path.win32.join('C:\\Windows', 'System32', 'taskkill.exe'))
  assert.deepEqual(args, ['/PID', '4242', '/T', '/F'])
  assert.equal(options.shell, undefined)
  assert.equal(options.windowsHide, true)
  assert.throws(() => taskkillTree(0, { exec, systemRoot: 'C:\\Windows' }), /pid/)
  assert.throws(() => taskkillTree(4242, { exec, systemRoot: 'relative\\dir' }), /SystemRoot/)
})

test('taskkill saying the process is gone is not an error', () => {
  const gone = Object.assign(new Error('Command failed'), { status: 128 })

  assert.doesNotThrow(() => taskkillTree(4242, { exec: () => { throw gone }, systemRoot: 'C:\\Windows' }))
  assert.throws(() => taskkillTree(4242, { exec: () => { throw Object.assign(new Error('denied'), { status: 1 }) }, systemRoot: 'C:\\Windows' }), /denied/)
})
