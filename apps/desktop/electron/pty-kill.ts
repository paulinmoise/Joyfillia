// JOYBOT: brief 307, review 309 finding 1. A packaged Joyfillia has Electron's RunAsNode fuse off, so
// `child_process.fork` throws there. node-pty's Windows kill (lib/windowsPtyAgent.js, conpty without the DLL)
// forks `conpty_console_list_agent` to find and kill every process on the shell's console; that fork would
// throw inside a Promise (an unhandled rejection) and leave what the shell started running. So on Windows this
// module kills the shell's process tree itself, by pid, with taskkill from System32 and fixed arguments (no
// shell, no text from the page), and stops node-pty from forking. `useConptyDll` was not chosen: its kill only
// closes the console (no process-list kill at all) and it swaps the console host of every terminal.
import { execFileSync, type ExecFileSyncOptions } from 'node:child_process'
import path from 'node:path'

import { hiddenWindowsChildOptions } from './windows-child-options'

export interface KillablePty {
  kill: () => void
  pid: number
}

export interface PtyKillDeps {
  isWindows: boolean
  /** Kill the process tree rooted at `pid`. Throws on failure. */
  killTree: (pid: number) => void
  log: (line: string) => void
}

/** taskkill's exit code when the process is already gone. */
const TASKKILL_NOT_FOUND = 128

/**
 * Kill the shell's whole tree (Windows, while the shell still runs), then close the pty. `shellRunning` is false
 * once node-pty reported the exit: the shell's handle is closed then, so its pid may already name another process.
 */
export function killPty(pty: KillablePty, { shellRunning }: { shellRunning: boolean }, deps: PtyKillDeps): void {
  if (deps.isWindows) {
    if (shellRunning && Number.isInteger(pty.pid) && pty.pid > 0) {
      try {
        deps.killTree(pty.pid)
      } catch (error) {
        deps.log(`[terminal] could not end the shell's processes (PID ${pty.pid}): ${errorText(error)}`)
      }
    }

    preventConsoleListFork(pty, deps.log)
  }

  try {
    pty.kill()
  } catch {
    // Already gone.
  }
}

// node-pty 1.1.0's WindowsPtyAgent.kill() asks `_getConsoleProcessList()`, which forks. The tree is already
// handled above, so the agent gets an empty list instead. electron/pty-kill.test.ts runs node-pty's real agent
// code, so a node-pty that renames this fails a test rather than forking.
function preventConsoleListFork(pty: KillablePty, log: (line: string) => void): void {
  const agent = (pty as { _agent?: { _getConsoleProcessList?: unknown } })._agent

  if (agent && typeof agent._getConsoleProcessList === 'function') {
    agent._getConsoleProcessList = () => Promise.resolve([])

    return
  }

  log('[terminal] node-pty has no _agent._getConsoleProcessList: its Windows kill may fork, which a packaged app refuses')
}

/** `taskkill /PID <pid> /T /F` from System32: one fixed program, fixed arguments, no shell. */
export function taskkillTree(
  pid: number,
  {
    exec = execFileSync,
    systemRoot = process.env.SystemRoot
  }: { exec?: (file: string, args: string[], options: ExecFileSyncOptions) => unknown; systemRoot?: string } = {}
): void {
  if (!Number.isInteger(pid) || pid <= 0) {
    throw new Error(`taskkill: not a pid: ${pid}`)
  }

  if (!systemRoot || !path.win32.isAbsolute(systemRoot) || !/^[A-Za-z]:\\/.test(systemRoot)) {
    throw new Error('taskkill: SystemRoot is not an absolute drive path')
  }

  const program = path.win32.join(systemRoot, 'System32', 'taskkill.exe')

  try {
    exec(program, ['/PID', String(pid), '/T', '/F'], hiddenWindowsChildOptions({ stdio: 'ignore', timeout: 5000 }, true))
  } catch (error) {
    if ((error as { status?: unknown }).status === TASKKILL_NOT_FOUND) {
      return
    }

    throw error
  }
}

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}
