import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

// JOYBOT: brief 223. The engine's short clients the app starts (`gateway ensure`, `gateway restart`, the browser's
// sign-in export) stand in an empty folder of their own, never the person's home or project folder or the data folder:
// started with `python -m`, a client puts the folder it stands in first on its module path, so a module left there
// would run. The folder is made fresh with a random name, closed to writing before any client starts in it (POSIX: its
// mode; Windows: a deny entry for everyone on adding a file or a folder, as the add-on's `stand.py` closes its own),
// and checked at every use: one that is no longer an empty, closed, real folder is replaced, never reused. "Closed" is
// read back by trying to add a file and a folder in it, so on Windows the deny entry itself is what is checked, with no
// program run at all. It is not removed after each client: the engine's after-update restart helper inherits the folder
// of whoever started it (hermes_cli/gateway.py, `_spawn_gateway_restart_watcher`). When no closed, empty folder can be
// made, the client starts in the app's own install folder's resources (`process.resourcesPath`): inside the Windows
// app package, which no user's program may write to, checked the same way before each use. If even that can be
// written to, the command is not started (`EngineClientFolderUnavailable`) and the app shows its own failure to start.
// Each failure is logged through the app's log (`desktop.log`), where its start-up problems are kept.

export const ENGINE_CLIENT_FOLDER_PREFIX = 'joyfillia-client-'

/** No folder the engine's client could stand in safely: the command is not started. */
export class EngineClientFolderUnavailable extends Error {
  constructor() {
    super('no folder the engine could be started in safely')
    this.name = 'EngineClientFolderUnavailable'
  }
}

export interface EngineClientFolder {
  /** The empty, closed folder; else `appFolder()` when no program of this user can write there; else it throws
   *  `EngineClientFolderUnavailable`. */
  get(appFolder: () => string): string
  /** At quit: remove the folder when it is still empty. */
  remove(): void
}

export interface EngineClientFolderSystem {
  tmp: () => string
  platform: NodeJS.Platform
  /** Windows's own folder, `%SystemRoot%`, as Windows sets it for every program. */
  systemRoot: () => string
  run: (program: string, args: string[]) => void
}

const HOST: EngineClientFolderSystem = {
  tmp: os.tmpdir,
  platform: process.platform,
  systemRoot: () => process.env.SystemRoot || 'C:\\Windows',
  run: (program, args) => {
    execFileSync(program, args, { stdio: 'ignore', windowsHide: true, timeout: 60_000 })
  }
}

function close(folder: string, system: EngineClientFolderSystem): void {
  if (system.platform === 'win32') {
    // By its full path: by its bare name Windows looks first in the folder the app stands in.
    system.run(path.win32.join(system.systemRoot(), 'System32', 'icacls.exe'), [folder, '/deny', '*S-1-1-0:(WD,AD)'])
  } else {
    fs.chmodSync(folder, 0o500)
  }
}

function refused(error: unknown): boolean {
  const code = (error as NodeJS.ErrnoException)?.code

  return code === 'EACCES' || code === 'EPERM' || code === 'EROFS'
}

/** Whether this user's programs cannot add a file or a folder in `folder`: tried, and anything made is taken away.
 *  Root on POSIX passes every mode, so there the mode is read instead. */
function closedToWriting(folder: string, system: EngineClientFolderSystem): boolean {
  if (system.platform !== 'win32' && process.getuid?.() === 0) {
    return (fs.statSync(folder).mode & 0o222) === 0
  }

  const probe = path.join(folder, `.joyfillia-probe-${process.pid}-${Date.now().toString(36)}`)

  try {
    fs.closeSync(fs.openSync(probe, 'wx'))
    fs.rmSync(probe, { force: true })

    return false
  } catch (error) {
    if (!refused(error)) {
      return false
    }
  }

  try {
    fs.mkdirSync(probe)
    fs.rmdirSync(probe)

    return false
  } catch (error) {
    return refused(error)
  }
}

function realFolder(folder: string): boolean {
  const about = fs.lstatSync(folder)

  return about.isDirectory() && !about.isSymbolicLink()
}

function keptEmpty(folder: string, system: EngineClientFolderSystem): boolean {
  try {
    return realFolder(folder) && fs.readdirSync(folder).length === 0 && closedToWriting(folder, system)
  } catch {
    return false
  }
}

function safeAppFolder(folder: string, system: EngineClientFolderSystem): boolean {
  try {
    return Boolean(folder) && realFolder(folder) && closedToWriting(folder, system)
  } catch {
    return false
  }
}

export function createEngineClientFolder(
  log: (message: string) => void = () => undefined,
  system: EngineClientFolderSystem = HOST
): EngineClientFolder {
  let folder: string | null = null

  return {
    get(appFolder) {
      if (folder && keptEmpty(folder, system)) {
        return folder
      }

      if (folder) {
        log('[gateway] the engine clients\' folder was no longer empty and closed: a new one is made')
      }

      folder = null
      let made: string | null = null

      try {
        made = fs.mkdtempSync(path.join(system.tmp(), ENGINE_CLIENT_FOLDER_PREFIX))
        close(made, system)

        if (!keptEmpty(made, system)) {
          throw new Error('the new folder is still open to writing')
        }

        folder = made

        return made
      } catch (error) {
        log(`[gateway] no empty closed folder could be made for the engine's client (${(error as Error).name})`)

        if (made) {
          try {
            fs.chmodSync(made, 0o700)
            fs.rmdirSync(made)
          } catch {
            // left in the temp folder
          }
        }
      }

      const own = appFolder()

      if (safeAppFolder(own, system)) {
        return own
      }

      log('[gateway] the engine\'s client was not started: not even the app\'s own folder is closed to writing')
      throw new EngineClientFolderUnavailable()
    },
    remove() {
      if (!folder) {
        return
      }

      try {
        fs.rmdirSync(folder) // removes only an empty folder
      } catch {
        // something still stands there, or it holds a file: left in the temp folder
      }

      folder = null
    }
  }
}
