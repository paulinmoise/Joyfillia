import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

// JOYBOT: brief 223. The engine's short clients the app starts (`gateway ensure`, `gateway restart`, the browser's
// sign-in export) stand in an empty folder of their own, never the person's home or project folder or the data folder:
// started with `python -m`, a client puts the folder it stands in first on its module path, so a module left there
// would run. The folder is made fresh with a random name, closed to writing before any client starts in it (POSIX: its
// mode; Windows: a deny entry for everyone on adding a file or a folder, as the add-on's `stand.py` closes its own),
// and checked at every use: one that is no longer an empty, closed, real folder is replaced, never reused. It is not
// removed after each client: the engine's after-update restart helper inherits the folder of whoever started it
// (hermes_cli/gateway.py, `_spawn_gateway_restart_watcher`). If none can be made, the client starts where it started
// before, so the gateway still starts.

export const ENGINE_CLIENT_FOLDER_PREFIX = 'joyfillia-client-'

export interface EngineClientFolder {
  /** The empty, closed folder, or `fallback()` when none can be made. */
  get(fallback: () => string): string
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

function keptEmpty(folder: string, system: EngineClientFolderSystem): boolean {
  try {
    const about = fs.lstatSync(folder)

    if (!about.isDirectory() || about.isSymbolicLink() || fs.readdirSync(folder).length > 0) {
      return false
    }

    return system.platform === 'win32' || (about.mode & 0o222) === 0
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
    get(fallback) {
      if (folder && keptEmpty(folder, system)) {
        return folder
      }

      if (folder) {
        log('[gateway] the engine clients\' folder was no longer empty and closed: a new one is made')
      }

      let made: string | null = null

      try {
        made = fs.mkdtempSync(path.join(system.tmp(), ENGINE_CLIENT_FOLDER_PREFIX))
        close(made, system)
        folder = made

        return made
      } catch (error) {
        log(`[gateway] engine client starts in its old folder: no empty closed folder could be made (${(error as Error).name})`)

        if (made) {
          try {
            fs.rmdirSync(made)
          } catch {
            // left in the temp folder
          }
        }

        folder = null

        return fallback()
      }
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
