import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

// JOYBOT: brief 223. The engine's `gateway ensure` and `gateway restart` clients start in an empty folder of their
// own, never the person's home or project folder or the data folder: started with `python -m`, a client puts the
// folder it stands in first on its module path. One folder for the whole app run, made on first use and removed at
// quit: the engine's after-update restart helper inherits the folder of whoever started it
// (hermes_cli/gateway.py, `_spawn_gateway_restart_watcher`), so it is not removed after each client. If it cannot be
// made, the client starts where it started before, so the gateway still starts.

export const ENGINE_CLIENT_FOLDER_PREFIX = 'joyfillia-client-'

export interface EngineClientFolder {
  /** The empty folder, or `fallback()` when it cannot be made. */
  get(fallback: () => string): string
  /** At quit: remove the folder when it is still empty. */
  remove(): void
}

export function createEngineClientFolder(
  tmp: () => string = os.tmpdir,
  log: (message: string) => void = () => undefined
): EngineClientFolder {
  let folder: string | null = null

  return {
    get(fallback) {
      if (folder && fs.existsSync(folder)) {
        return folder
      }

      try {
        folder = fs.mkdtempSync(path.join(tmp(), ENGINE_CLIENT_FOLDER_PREFIX))

        return folder
      } catch (error) {
        log(`[gateway] engine client starts in its old folder: no empty folder could be made (${(error as Error).name})`)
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
