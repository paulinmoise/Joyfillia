// JOYBOT: brief 303. Whether a debugging door is open on this run: the one rule, which two places ask. The start-up
// (main.ts) refuses to start a packaged Joyfillia with one, before the single-instance lock, any window or the engine;
// the Approval window (approval-window.ts, brief 282 slice 3c) refuses every yes while one is open. A debugging port
// lets any program on this computer drive both windows, the Approval window included (the Owner, 6 December 2026).

/** A switch that opens a way to drive the app from outside, by its start (review 301, finding 2 and point 3):
 *  Chromium's `remote-debugging-…`, Node's `inspect…` and `debug…`, in any form: dashes or underscores (Node reads `_`
 *  as `-`), any case, and one dash, two, or a slash (Chromium on Windows reads all three). */
const DEBUG_NAME = '(?:remote[-_]debugging|inspect|debug)'
const DEBUG_ARGUMENT = new RegExp(`^(?:--?|/)${DEBUG_NAME}`, 'i')
const DEBUG_IN_NODE_OPTIONS = new RegExp(`(?:^|\\s)--?${DEBUG_NAME}`, 'i')
/** A bare switch name, as `desktop.electron_flags` plans it (`renderer-heap-flags.ts`, `planLaunchSwitches`). */
const DEBUG_SWITCH_NAME = new RegExp(`^${DEBUG_NAME}`, 'i')

/** The names asked of Chromium's own switches (a switch added after start, from the launch settings, is not in argv). */
const DEBUG_SWITCHES = ['remote-debugging-port', 'remote-debugging-pipe', 'remote-debugging-address', 'remote-debugging-targets',
  'inspect', 'inspect-brk', 'inspect-port', 'inspect-wait', 'inspect-publish-uid', 'inspect-brk-node', 'debug', 'debug-brk',
  'debug-port']
  .flatMap(name => [name, name.replaceAll('-', '_')])

/** Whether this run of the app can be driven from outside (brief 282, slice 3c): a debugging switch on its command line
 *  or in NODE_OPTIONS, or the development debugging port (dev-cdp.ts). Anything that reaches it could press the window. */
export function debuggingOpen(at: {
  argv: readonly string[]; hasSwitch: (name: string) => boolean; env: Record<string, string | undefined>; devPort: null | number
}): boolean {
  return at.devPort !== null
    || DEBUG_SWITCHES.some(name => at.hasSwitch(name))
    || at.argv.slice(1).some(arg => DEBUG_ARGUMENT.test(arg))
    || DEBUG_IN_NODE_OPTIONS.test(at.env.NODE_OPTIONS ?? '')
}

/** What the person sees, in a native box before any window, when a packaged start is refused (awaiting the Owner's yes). */
export const START_REFUSED = {
  title: 'Joyfillia cannot start',
  text: 'Joyfillia was started with a setting that would let another program control it, so it will not open. '
    + 'Start Joyfillia from its icon; if this message comes again, ask whoever looks after this computer.'
} as const

/** A packaged start with a debugging switch, on its command line, in NODE_OPTIONS, or among the switches the config
 *  file's `desktop.electron_flags` is about to add, shows the box and exits. An unpackaged (development) start is never
 *  refused. The log line names no switch and no path. Answers whether the start was refused. */
export function refuseStartWhenDebugging(
  at: {
    packaged: boolean; argv: readonly string[]; hasSwitch: (name: string) => boolean
    env: Record<string, string | undefined>; configSwitches: readonly string[]
  },
  act: { showBox(title: string, text: string): void; log(line: string): void; exit(code: number): void }
): boolean {
  if (!at.packaged) {return false}

  const open = debuggingOpen({ argv: at.argv, hasSwitch: at.hasSwitch, env: at.env, devPort: null })
    || at.configSwitches.some(name => DEBUG_SWITCH_NAME.test(name))

  if (!open) {return false}

  act.showBox(START_REFUSED.title, START_REFUSED.text)
  act.log('[hermes] start refused: a debugging switch is present')
  act.exit(1)

  return true
}
