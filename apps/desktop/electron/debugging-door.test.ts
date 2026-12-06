// JOYBOT: brief 303. Whether a debugging door is open on this run: one rule, which the start-up and the Approval window
// both ask. A packaged Joyfillia started with one does not start; the Approval window refuses a yes while one is open.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import { test } from 'vitest'

import { BUNDLE_SWAP_RELAUNCH_FLAG } from './bundle-swap'
import { debuggingOpen, debuggingOpenIn, refuseStartWhenDebugging, START_REFUSED } from './debugging-door'
import { buildNoSandboxRelaunchArgs } from './windows-sandbox-fallback'
import { buildDisableGpuRelaunchArgs } from './windows-stack-cookie-fallback'

// Brief 282, slice 3c (review 300, the orchestrator's item 6), moved here from approval-window.test.ts by brief 303.
test('a debugging switch, an inspector or the dev port counts as open; nothing else does', () => {
  const closed = { argv: ['Joyfillia.exe', '--lang=en'], hasSwitch: () => false, env: {}, devPort: null, inspectorUrl: undefined }

  assert.equal(debuggingOpen(closed), false)

  for (const arg of ['--remote-debugging-port=9222', '--remote-debugging-pipe', '--inspect', '--inspect=9229', '--inspect-brk', '--inspect-brk=0', '--inspect-port=9230']) {
    assert.equal(debuggingOpen({ ...closed, argv: ['Joyfillia.exe', arg] }), true, arg)
  }

  assert.equal(debuggingOpen({ ...closed, hasSwitch: name => name === 'remote-debugging-port' }), true)
  assert.equal(debuggingOpen({ ...closed, hasSwitch: name => name === 'remote-debugging-pipe' }), true)
  assert.equal(debuggingOpen({ ...closed, env: { NODE_OPTIONS: '--max-old-space-size=4096 --inspect' } }), true)
  assert.equal(debuggingOpen({ ...closed, devPort: 9222 }), true)
  // A file named like a switch, after the program, is not one.
  assert.equal(debuggingOpen({ ...closed, argv: ['Joyfillia.exe', 'C:\\notes\\--inspect.txt'] }), false)
})


test('every form of a debugging switch counts, by its start: dashes or underscores, one dash or a slash, any case', () => {
  const closed = { argv: ['Joyfillia.exe'], hasSwitch: () => false, env: {}, devPort: null, inspectorUrl: undefined }

  const forms = ['--inspect-wait', '--inspect-wait=9229', '--inspect_brk', '--inspect-publish-uid=http', '--INSPECT', '-inspect',
    '--debug-port=9229', '--debug_port=1', '--remote-debugging-address=0.0.0.0', '--remote_debugging_port=9222', '/remote-debugging-port=9222',
    '-remote-debugging-pipe']

  for (const arg of forms) {assert.equal(debuggingOpen({ ...closed, argv: ['Joyfillia.exe', arg] }), true, arg)}

  for (const options of ['--inspect-wait', '--inspect_brk=0', '--max-old-space-size=4096 --debug-port=9229', '-inspect']) {
    assert.equal(debuggingOpen({ ...closed, env: { NODE_OPTIONS: options } }), true, options)
  }

  for (const name of ['inspect-wait', 'inspect-port', 'inspect-publish-uid', 'inspect_brk', 'debug-port', 'remote-debugging-address']) {
    assert.equal(debuggingOpen({ ...closed, hasSwitch: asked => asked === name }), true, name)
  }

  assert.equal(debuggingOpen({ ...closed, argv: ['Joyfillia.exe', '--lang=en', '--enable-logging', 'joyfillia://open'] }), false)
  assert.equal(debuggingOpen({ ...closed, env: { NODE_OPTIONS: '--max-old-space-size=4096' } }), false)
})


// Brief 303 and review 301, point 3: `--debug…` by its start, like `--inspect…` and `--remote-debugging-…`.
test('a switch that starts with debug counts, in argv, in NODE_OPTIONS and asked of Chromium', () => {
  const closed = { argv: ['Joyfillia.exe'], hasSwitch: () => false, env: {}, devPort: null, inspectorUrl: undefined }

  for (const arg of ['--debug', '--debug-brk', '--debug-brk=9229', '--DEBUG_PORT=1', '-debug', '/debug-port=9229']) {
    assert.equal(debuggingOpen({ ...closed, argv: ['Joyfillia.exe', arg] }), true, arg)
  }

  for (const options of ['--debug', '--max-old-space-size=4096 --debug-brk']) {
    assert.equal(debuggingOpen({ ...closed, env: { NODE_OPTIONS: options } }), true, options)
  }

  for (const name of ['debug', 'debug-brk', 'debug_brk']) {
    assert.equal(debuggingOpen({ ...closed, hasSwitch: asked => asked === name }), true, name)
  }

  // A word that only contains one, or a deep link, is not a switch.
  assert.equal(debuggingOpen({ ...closed, argv: ['Joyfillia.exe', '--no-debug', 'joyfillia://open?--inspect'] }), false)
  assert.equal(debuggingOpen({ ...closed, env: { NODE_OPTIONS: '--trace-debug=1' } }), false)
})

/** One start of the app: what it was given, and what the start-up did. Main hands the rule Electron's `app`, Node's
 *  `process` and `inspector` whole (review 305, finding 6); these are their stand-ins. */
function start(over: {
  packaged?: boolean; stamped?: boolean; argv?: string[]; switches?: string[]; env?: Record<string, string>; config?: string[]
  inspectorUrl?: string
}) {
  const acts: string[] = []

  const refused = refuseStartWhenDebugging({
    app: { isPackaged: over.packaged ?? true, commandLine: { hasSwitch: name => (over.switches ?? []).includes(name) } },
    process: {
      argv: ['C:\\Program Files\\Joyfillia\\Joyfillia.exe', ...(over.argv ?? [])],
      env: { ...over.env, ...(over.stamped ? { HERMES_DESKTOP_IS_PACKAGED: '1' } : {}) }
    },
    inspector: { url: () => over.inspectorUrl },
    configSwitches: over.config ?? []
  }, {
    showBox: (title, text) => acts.push(`box: ${title} | ${text}`),
    log: line => acts.push(`log: ${line}`),
    exit: code => acts.push(`exit ${code}`)
  })

  return { refused, acts }
}

const SHAPES: { name: string; given: Parameters<typeof start>[0] }[] = [
  { name: 'a Chromium port in argv', given: { argv: ['--remote-debugging-port=9222'] } },
  { name: 'a Chromium pipe in argv', given: { argv: ['--remote-debugging-pipe'] } },
  { name: 'an inspector in argv', given: { argv: ['--inspect=9229'] } },
  { name: 'an inspector that waits, with _', given: { argv: ['--inspect_brk'] } },
  { name: 'the slash form of Windows', given: { argv: ['/remote-debugging-port=9222'] } },
  { name: 'one dash, any case', given: { argv: ['-INSPECT'] } },
  { name: 'an old Node debug switch', given: { argv: ['--debug-brk'] } },
  { name: 'a switch only Chromium saw', given: { switches: ['remote-debugging-port'] } },
  { name: 'NODE_OPTIONS', given: { env: { NODE_OPTIONS: '--max-old-space-size=4096 --inspect' } } },
  { name: 'desktop.electron_flags in the config file', given: { config: ['remote-debugging-port'] } },
  { name: 'desktop.electron_flags, with _', given: { config: ['inspect_port'] } },
  { name: 'desktop.electron_flags, a debug switch', given: { config: ['debug'] } },
  // Review 305, finding 1: Node strips quotes and backslashes from NODE_OPTIONS.
  { name: 'NODE_OPTIONS, a quote inside the name', given: { env: { NODE_OPTIONS: '--insp"ect"=0' } } },
  { name: 'NODE_OPTIONS, the whole switch quoted', given: { env: { NODE_OPTIONS: '"--inspect=0"' } } },
  { name: 'NODE_OPTIONS, single quotes and a backslash', given: { env: { NODE_OPTIONS: "--max-old-space-size=1 '--remote\\_debugging_port=1'" } } },
  { name: 'an inspector already open', given: { inspectorUrl: 'ws://127.0.0.1:9229/x' } }
]

test('a packaged start with any debugging switch shows the box, then exits, and does nothing else', () => {
  for (const shape of SHAPES) {
    const run = start(shape.given)

    assert.equal(run.refused, true, shape.name)
    assert.deepEqual(run.acts, [
      `box: ${START_REFUSED.title} | ${START_REFUSED.text}`,
      'log: [hermes] start refused: a debugging switch is present',
      'exit 1'
    ], shape.name)
  }
})

test('an unpackaged start with the same switches starts as today', () => {
  for (const shape of SHAPES) {
    const run = start({ ...shape.given, packaged: false })

    assert.equal(run.refused, false, shape.name)
    assert.deepEqual(run.acts, [], shape.name)
  }
})

test('a start the bundle stamps as packaged is judged as packaged', () => {
  assert.equal(start({ packaged: false, stamped: true, argv: ['--inspect'] }).refused, true)
})

// Review 305, finding 4: a path is not a switch. On Windows a switch written with `/` has no further `/` or `\` in its
// name (before any `=`); a value may hold one.
test('a path that begins like a switch is not one; the slash form with a value still is', () => {
  const closed = { argv: ['Joyfillia.exe'], hasSwitch: () => false, env: {}, devPort: null, inspectorUrl: undefined }

  for (const arg of ['/inspections/a.pdf', '/debug/x', '/remote-debugging\\x', 'C:\\inspect\\a']) {
    assert.equal(debuggingOpen({ ...closed, argv: ['Joyfillia.exe', arg] }), false, arg)
  }

  for (const arg of ['/inspect', '/inspect=C:\\a\\b', '/remote-debugging-port=9222', '--inspect=127.0.0.1:9229/x']) {
    assert.equal(debuggingOpen({ ...closed, argv: ['Joyfillia.exe', arg] }), true, arg)
  }
})

// Review 305, finding 3: an inspector opened after start (a signal) is seen whenever the rule is asked.
test('an inspector open now counts, asked again each time', () => {
  let url: string | undefined
  const app = { commandLine: { hasSwitch: () => false } }
  const at = { app, process: { argv: ['Joyfillia.exe'], env: {} }, inspector: { url: () => url }, devPort: null }

  assert.equal(debuggingOpenIn(at), false)
  url = 'ws://127.0.0.1:9229/abc'
  assert.equal(debuggingOpenIn(at), true)
  assert.equal(debuggingOpenIn({ ...at, process: { argv: ['Joyfillia.exe'], env: { NODE_OPTIONS: '"--inspect"' } }, inspector: { url: () => undefined } }), true)
  assert.equal(debuggingOpenIn({ ...at, inspector: { url: () => undefined }, devPort: 9222 }), true)
})

test('a packaged start with no debugging switch starts', () => {
  const run = start({ argv: ['--lang=en', '--enable-logging', 'joyfillia://open'], config: ['js-flags', 'enable-features'],
    env: { NODE_OPTIONS: '--max-old-space-size=4096' } })

  assert.deepEqual(run, { refused: false, acts: [] })
})

test('the words of the box, awaiting the Owner\'s yes', () => {
  assert.deepEqual(START_REFUSED, {
    title: 'Joyfillia cannot start',
    text: 'Joyfillia was started with a setting that would let another program control it, so it will not open. '
      + 'Start Joyfillia from its icon; if this message comes again, ask whoever looks after this computer.'
  })
})

// The Owner's correction 1: every way the app starts itself again carries the first start's arguments, which passed,
// and only these switches of its own. None may be refused, or a GPU fallback or an update would stop the app.
test('the app\'s own relaunch arguments pass the rule', () => {
  const first = ['joyfillia://open', '--profile=work']

  const relaunches = [
    first,
    buildNoSandboxRelaunchArgs(first),
    buildDisableGpuRelaunchArgs(first),
    [...buildNoSandboxRelaunchArgs(first), BUNDLE_SWAP_RELAUNCH_FLAG],
    // linux-nvidia-egl-recovery.ts's SWIFTSHADER_SWITCH (not exported).
    [...first, '--use-angle=swiftshader']
  ]

  for (const args of relaunches) {assert.deepEqual(start({ argv: args }), { refused: false, acts: [] }, args.join(' '))}
})

const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')

test('main.ts relaunches only with the arguments the test above checks', () => {
  const sites = [...main.matchAll(/relaunchApp\(relauncher, \{ args: (.+?) \}\)/g)].map(match => match[1])

  assert.ok(sites.length > 0)

  for (const args of sites) {
    assert.ok([
      '[...process.argv.slice(1), ...extraArgs]',
      'buildNoSandboxRelaunchArgs(process.argv.slice(1))',
      'buildDisableGpuRelaunchArgs(process.argv.slice(1))',
      '[...buildNoSandboxRelaunchArgs(process.argv.slice(1)), ...extraArgs]'
    ].includes(args), args)
  }
})

test('main.ts judges every switch once, config file included, before the lock, the sandbox ladder, any window or the engine', () => {
  const at = main.indexOf('const START_REFUSED_BY_SWITCH = refuseStartWhenDebugging(')
  const lock = main.indexOf('const isPrimaryInstance: boolean = !START_REFUSED_BY_SWITCH && acquireSingleInstanceLock()')

  assert.ok(at > 0 && lock > at, 'the check stands before the lock')
  assert.equal(main.split('refuseStartWhenDebugging(').length - 1, 1, 'one check')

  // Review 305, finding 2: a refused start writes no sandbox or GPU marker and runs no repair.
  for (const later of ['writeSandboxMarker(', 'clearLinuxGpuBootMarker(', 'app.whenReady()', 'createWindow()', 'startHermes(',
    'new BrowserWindow(', 'app.on(', 'applyLaunchSwitches(app.commandLine', 'appendSwitch(']) {
    assert.ok(main.indexOf(later) > at, later)
  }

  // Review 305, finding 6: Electron's app and Node's process and inspector are handed whole, the config's switches by name.
  assert.match(main, /const START_REFUSED_BY_SWITCH = refuseStartWhenDebugging\(\{\s*app, process, inspector,\s*configSwitches: planLaunchSwitches\(DESKTOP_LAUNCH_CONFIG, process\.argv\.slice\(1\)\)\.map\(planned => planned\.name\)\s*\}, \{/)
  assert.match(main, /const DESKTOP_LAUNCH_CONFIG = readDesktopLaunchConfig\(/)
  assert.ok(main.indexOf('const DESKTOP_LAUNCH_CONFIG = readDesktopLaunchConfig(') < at)
  assert.ok(main.indexOf('const HERMES_HOME: string = resolveDesktopHermesHome(') < at)
  assert.match(main, /applyLaunchSwitches\(app\.commandLine, DESKTOP_LAUNCH_CONFIG, process\.argv\.slice\(1\)\)/)
  // A refused start never asks for the lock, and is not exited a second time with 0.
  assert.match(main, /if \(!isPrimaryInstance && !START_REFUSED_BY_SWITCH\) \{/)
  assert.match(main, /if \(!START_REFUSED_BY_SWITCH\) \{app\.exit\(0\)\}/)
})

test('main.ts makes the box and the exit of Electron, and the Approval window asks the same rule at each yes', () => {
  assert.match(main, /showBox: \(title, text\) => dialog\.showErrorBox\(title, text\)/)
  assert.match(main, /exit: code => app\.exit\(code\)/)
  assert.match(main, /import \{ debuggingOpenIn, refuseStartWhenDebugging \} from '\.\/debugging-door'/)
  assert.match(main, /^import inspector from 'node:inspector'$/m)
  assert.match(main, /open: \(\) => debuggingOpenIn\(\{ app, process, inspector, devPort: DEV_CDP\.port \}\)/)

  const approval = fs.readFileSync(path.join(__dirname, 'approval-window.ts'), 'utf8')

  assert.doesNotMatch(approval, /export function debuggingOpen|DEBUG_NAME|DEBUG_SWITCHES/)
})
