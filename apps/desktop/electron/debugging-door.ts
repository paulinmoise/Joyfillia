// JOYBOT: brief 303. Whether a debugging door is open on this run: the one rule, which two places ask. The start-up
// (main.ts) refuses to start a packaged Joyfillia with one, before the single-instance lock, any window or the engine;
// the Approval window (approval-window.ts, brief 282 slice 3c) refuses every yes while one is open. A debugging port
// lets any program on this computer drive both windows, the Approval window included (the Owner, 6 December 2026).

/** A switch that opens a way to drive the app from outside, by its start (review 301, finding 2 and point 3):
 *  Chromium's `remote-debugging-…`, Node's `inspect…` and `debug…`, in any form: dashes or underscores (Node reads `_`
 *  as `-`), any case, and one dash, two, or a slash (Chromium on Windows reads all three). */
const DEBUG_NAME = '(?:remote[-_]debugging|inspect|debug)'
/** One dash or two; or, as Chromium on Windows reads it, a slash, when the switch's name (before any `=`) holds no
 *  further `/` or `\\`, so a path such as `/inspections/a.pdf` is not taken for one (review 305, finding 4). */
const DEBUG_ARGUMENT = new RegExp(`^(?:--?|/(?=[^=/\\\\]*(?:=|$)))${DEBUG_NAME}`, 'i')
const DEBUG_IN_NODE_OPTIONS = new RegExp(`(?:^|\\s)--?${DEBUG_NAME}`, 'i')
/** A bare switch name, as `desktop.electron_flags` plans it (`renderer-heap-flags.ts`, `planLaunchSwitches`). */
const DEBUG_SWITCH_NAME = new RegExp(`^${DEBUG_NAME}`, 'i')

/** The names asked of Chromium's own switches (a switch added after start, from the launch settings, is not in argv). */
const DEBUG_SWITCHES = ['remote-debugging-port', 'remote-debugging-pipe', 'remote-debugging-address', 'remote-debugging-targets',
  'inspect', 'inspect-brk', 'inspect-port', 'inspect-wait', 'inspect-publish-uid', 'inspect-brk-node', 'debug', 'debug-brk',
  'debug-port']
  .flatMap(name => [name, name.replaceAll('-', '_')])

/** Whether this run of the app can be driven from outside (brief 282, slice 3c): a debugging switch on its command line
 *  or in NODE_OPTIONS, the development debugging port (dev-cdp.ts), or Node's inspector open now, also when a signal
 *  opened it after start (review 305, finding 3). Anything that reaches it could press the window. */
export function debuggingOpen(at: {
  argv: readonly string[]; hasSwitch: (name: string) => boolean; env: Record<string, string | undefined>; devPort: null | number
  inspectorUrl: string | undefined
}): boolean {
  return at.devPort !== null
    || Boolean(at.inspectorUrl)
    || DEBUG_SWITCHES.some(name => at.hasSwitch(name))
    || at.argv.slice(1).some(arg => DEBUG_ARGUMENT.test(arg))
    // Node strips quotes and backslashes from NODE_OPTIONS: `--insp"ect"=0` opens an inspector (review 305, finding 1).
    || DEBUG_IN_NODE_OPTIONS.test((at.env.NODE_OPTIONS ?? '').replace(/["'\\]/g, ''))
}

/** The parts of Electron's `app`, Node's `process` and `node:inspector` the rule reads. Main hands them whole, so no
 *  argument list is built in main.ts (review 305, finding 6). */
interface RunParts {
  app: { commandLine: { hasSwitch(name: string): boolean } }
  process: { argv: readonly string[]; env: Record<string, string | undefined> }
  inspector: { url(): string | undefined }
}

/** `debuggingOpen` for this run, asked now: the Approval window asks it at each yes. */
export function debuggingOpenIn(at: RunParts & { devPort: null | number }): boolean {
  return debuggingOpen({
    argv: at.process.argv, hasSwitch: name => at.app.commandLine.hasSwitch(name), env: at.process.env,
    devPort: at.devPort, inspectorUrl: at.inspector.url()
  })
}

/** What the person sees, in a native box before any window, when a packaged start is refused (awaiting the Owner's yes). */
export const START_REFUSED = {
  title: 'Joyfillia cannot start',
  text: 'Joyfillia was started with a setting that would let another program control it, so it will not open. '
    + 'Start Joyfillia from its icon; if this message comes again, ask whoever looks after this computer.'
} as const

/** A packaged start with a debugging switch (or an inspector already open), on its command line, in NODE_OPTIONS, or among the switches the config
 *  file's `desktop.electron_flags` is about to add, shows the box and exits. An unpackaged (development) start is never
 *  refused. The log line names no switch and no path. Answers whether the start was refused. */
export function refuseStartWhenDebugging(
  at: RunParts & { app: { isPackaged: boolean }; configSwitches: readonly string[] },
  act: { showBox(title: string, text: string): void; log(line: string): void; exit(code: number): void }
): boolean {
  // As main.ts's IS_PACKAGED: the variable, which the packaged bundle's stamp sets, can only add.
  if (!at.app.isPackaged && !at.process.env.HERMES_DESKTOP_IS_PACKAGED) {return false}

  const open = debuggingOpenIn({ ...at, devPort: null })
    || at.configSwitches.some(name => DEBUG_SWITCH_NAME.test(name))

  if (!open) {return false}

  act.showBox(START_REFUSED.title, START_REFUSED.text)
  act.log('[hermes] start refused: a debugging switch is present')
  act.exit(1)

  return true
}
