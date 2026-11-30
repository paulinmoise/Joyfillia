// IPC surface for local filesystem operations the renderer's project/file
// surfaces use: directory reads, reveal/open in the OS file manager, plugin
// roots + git installs, rename/write/trash, and the plugin SDK's folder-scoped
// file door. Extracted from main.ts; path hardening, HERMES_HOME resolution,
// and the git binary stay injected.
import fs from 'node:fs'
import path from 'node:path'

import { app, BrowserWindow, dialog, ipcMain, shell } from 'electron'

import { PLUGIN_CATALOG_NAME_RE } from '../../shared/src/desktop-plugin-files'

import { platformDefaultHermesHome } from './data-paths'
import { installDesktopPluginFromGit, probePluginRepo } from './desktop-plugin-install'
import { removeDesktopPlugin } from './desktop-plugin-remove'
import {
  DESKTOP_PLUGINS_DIR,
  ensureDir,
  migrateProfileScopedDesktopPlugins,
  reconcileDesktopHalvesReport,
  reconcileUnifiedDesktopHalves
} from './desktop-plugins-root'
import { DESKTOP_PROFILE_NAME_RE } from './desktop-profile'
import { readDirForIpc } from './fs-read-dir'
import { gitRootForIpc } from './git-root'
import { DOOR_KEY_BLOCKED, isDoorKeyName } from './hardening'
import { PLACE_BLOCKED } from './place-words'
import {
  loopbackShare,
  onPseudoFilesystem,
  overlapsByIdentity,
  pathTools,
  protectedIdentityWithin,
  realRoots,
  systemRoots,
  wslProtectedPath
} from './plugin-files-guards'
import { registerPluginFilesIpc } from './plugin-files-ipc'
import { lstatOrNull, realpathOrNull } from './plugin-files-ops'

export interface FsIpcDeps {
  hermesHome: string
  readActiveDesktopProfile: () => null | string
  expandUserPath: (value: string) => string
  resolveRequestedPathForIpc: (value: string, options: { purpose: string }) => string
  directoryExists: (value: string) => boolean
  resolveGitBinary: () => string
  /** JOYBOT: the places outside the data folder that the doors refuse (ownerPlaces, brief 262). main.ts passes them;
   *  without them only the data folder is refused. */
  ownerPlaces?: () => OwnerPlaces
}

export interface OwnerPlaces {
  /** Joyfillia's own, beside the data folder: refused in Joyfillia's words. */
  own: string[]
  /** Not Joyfillia's, where a written text file runs at the Owner's level: refused in neutral words. */
  others: string[]
}

export interface OwnerPlacesFrom {
  platform: NodeJS.Platform
  /** Each from the system, never written in code: `app.getPath('home' | 'appData' | 'documents' | 'userData' | 'exe')`
   *  and the `ProgramData` variable. */
  home: string
  appData: string
  documents: string
  userData: string
  exe: string
  programData?: string
}

// JOYBOT: where a written text file runs at the Owner's level, outside the data folder (brief 262, from review 264).
// A Start-up folder runs what is in it at sign-in (Windows' default places; one moved by policy is missed).
// PowerShell's folders hold the profiles and the modules it loads by itself; the app's own terminal on Windows is
// PowerShell. Git's shell reads its profiles at start; Git reads its settings (pager, aliases, hooks) at every command.
// The app's state folder holds `connection.json`, `active-profile.json` and the script `openInTerminal` runs; the
// install folder holds the files main runs at its next start. `cmd`'s AutoRun is in the registry: no door writes it.
export function ownerPlaces({ platform, home, appData, documents, userData, exe, programData }: OwnerPlacesFrom): OwnerPlaces {
  const startMenu = ['Microsoft', 'Windows', 'Start Menu', 'Programs']

  const others = [
    ...['.bashrc', '.bash_profile', '.bash_login', '.profile', '.bash_logout', '.gitconfig'].map(name => path.join(home, name)),
    path.join(home, '.config', 'git'),
    // JOYBOT: the Owner's ssh folder (brief 268, review 267 finding 3): its `config` names commands (`ProxyCommand`,
    // `Match exec`) that run at the app's own next push, and `authorized_keys` and `rc` let others in.
    path.join(home, '.ssh')
  ]

  if (platform === 'win32') {
    others.push(
      path.join(appData, ...startMenu, 'Startup'),
      ...(programData ? [path.join(programData, ...startMenu, 'StartUp')] : []),
      path.join(documents, 'PowerShell'),
      path.join(documents, 'WindowsPowerShell')
    )
  }

  return { own: [userData, path.dirname(exe)], others }
}

// JOYBOT: the doors that change a file refuse Joyfillia's plugin door key by its name, as the read doors do
// (hardening.ts, isDoorKeyName), so the renderer cannot move, trash or write it (brief 112, review 116). The real
// path is checked too, which catches a link to the key and, on Windows, its short 8.3 name.
function refuseDoorKey(target: string): void {
  let real = target

  try {
    real = fs.realpathSync.native(target)
  } catch {
    // Not there yet (a write that makes the file): its name is all there is to check.
  }

  if (isDoorKeyName(target) || isDoorKeyName(real)) {
    throw new Error(DOOR_KEY_BLOCKED)
  }
}

// JOYBOT: the renderer's text write never lands in the data folder (brief 261, from brief 259 part 5). Joyfillia's
// settings, the file that switches Low off and the Vault are there, so a driven window that wrote one would undo Low at
// the next command. No screen of the beta writes there through this door. "Inside" is asked the way the plugin file
// door asks it (plugin-files-guards.ts): every spelling the system opens as the same place counts, and a place that
// cannot be resolved is refused.
export const JOYFILLIA_DATA_BLOCKED = "Joyfillia's own folder cannot be written from here."
// JOYBOT: a file with a second name (a hard link) is refused wherever it is: its other names cannot be asked cheaply,
// and one may be in the data folder. It gets words of its own (review 264, finding 6).
export const HARD_LINK_BLOCKED = 'A file that has a second name elsewhere cannot be written from here.'

// JOYBOT: the words for a place that is not Joyfillia's (brief 262) live in place-words.ts, so the git operations can
// say them too (brief 268).
export { PLACE_BLOCKED }

/** JOYBOT: brief 275, slice 3 (re-review 293, N8). Set on a refusal of a folder that holds Joyfillia's own files (the
 *  home folder holds the data folder), and on no other: work-folders.ts then says so in the add-on's words. */
export const HOLDS_OWN_FILES = 'holdsJoyfilliaOwnFiles'

/** JOYBOT: what a door does with the path (brief 262). `write` puts text in a file; `make` makes the folders that are
 *  not there yet (`mkdir -p`); `move` renames or bins what is there, so a folder that holds a protected place counts
 *  too: moved away, a copy built elsewhere could be renamed into its place. `work` (brief 275, slice 3): a conversation
 *  works in the folder, so a folder that holds a protected place counts too: a relative path reaches it from there. */
export type PlaceHow = 'make' | 'move' | 'work' | 'write'

interface RefuseOptions {
  how?: PlaceHow
  /** The places that are not Joyfillia's (PLACE_BLOCKED). `dataFolders` are Joyfillia's own. */
  others?: string[]
}

// JOYBOT: the one answer to "is this Joyfillia's own, or a place where a written file runs?" for every door of the
// bridge that makes, moves, removes or writes a path (briefs 261 and 262). Throws the refusal; resolves otherwise.
export async function refuseDataFolder(
  target: string,
  dataFolders: string[],
  platform: NodeJS.Platform = process.platform,
  { how = 'write', others = [] }: RefuseOptions = {}
): Promise<void> {
  const blocked = (words = JOYFILLIA_DATA_BLOCKED) => {
    throw new Error(words)
  }

  // A long-path or device prefix, a share of this computer or a WSL home: a second name no comparison can match.
  if (loopbackShare(target) || (platform === 'win32' && wslProtectedPath(target))) {
    blocked()
  }

  // JOYBOT: `make` is asked of the first folder that would be made: everything below it is made inside it. A path
  // that is all there already makes nothing (brief 262).
  let asked = target

  if (how === 'make') {
    const first = await firstMissing(target)

    if (!first) {
      // All there: nothing to make. A link that leads nowhere is not "there": it is refused below.
      return (await realpathOrNull(target)) ? undefined : blocked()
    }

    asked = first
  }

  const parent = await realpathOrNull(path.dirname(asked))
  const here = await lstatOrNull(asked)

  // The folder must resolve, and an existing name must lead to a real file: a link that leads nowhere is followed
  // by the write to make its target.
  const real = parent && (here ? await realpathOrNull(asked) : path.join(parent, path.basename(asked)))

  if (!parent || !real) {
    return blocked()
  }

  const { insideLoose } = pathTools(platform)

  for (const [places, words] of [
    [dataFolders, JOYFILLIA_DATA_BLOCKED],
    [others, PLACE_BLOCKED]
  ] as const) {
    const roots = [...new Set([...(await realRoots(places)), ...places.filter(Boolean).map(f => path.resolve(f))])]
    const spellings = [asked, real].map(spelling => path.resolve(spelling))

    if (spellings.some(spelling => roots.some(root => insideLoose(spelling, root)))) {
      blocked(words)
    }

    // By the folder's identity too: a bind mount or another spelling of the data folder above the file.
    if (await protectedIdentityWithin(path.dirname(real), path.parse(real).root, roots)) {
      blocked(words)
    }

    // JOYBOT: a move may not take a folder that holds a protected place, by name or by identity (brief 262), nor may a
    // conversation work in one (brief 275, slice 3). A folder that holds Joyfillia's own is told apart (HOLDS_OWN_FILES),
    // so its words can say so (re-review 293, N8).
    if (
      (how === 'move' || how === 'work') &&
      (spellings.some(spelling => roots.some(root => insideLoose(root, spelling))) ||
        (here && (await overlapsByIdentity(real, roots))))
    ) {
      throw Object.assign(new Error(words), words === JOYFILLIA_DATA_BLOCKED ? { [HOLDS_OWN_FILES]: true } : {})
    }
  }

  if (how !== 'write') {
    return
  }

  // A hard link is the same file under a second name. Asked of the real file, so a link to one is caught too.
  const file = here ? await fs.promises.stat(real) : null

  if (file?.isFile() && file.nlink > 1) {
    throw new Error(HARD_LINK_BLOCKED)
  }
}

// JOYBOT: brief 275, slice 2 (the Owner's decision 2, 30 November 2026). The engine reads an attached file's path its
// own way (hermes_cli/cli_terminal_input.py): it strips the ends and quotes, turns `\ ` into a space, expands `file://`,
// `~` and variables, reads a relative path from its own folder (_resolve_attachment_path), and when the whole is not a
// file it reads the longest part before a space that is (_detect_file_drop). Main judges only a path every one of those
// readings leaves as it is: whole and absolute, on one line, with nothing the engine would expand. The answer is the
// path and each part of it before a space, which the engine could read in its place, or null when it is not such a path.
// eslint-disable-next-line no-control-regex
const ENGINE_REWRITES = /^[\s"'~]|\s$|^file:|\$|\\ |[\u0000-\u001f\u007f]/i

export function engineReadCandidates(target: unknown, platform: NodeJS.Platform = process.platform): null | string[] {
  if (typeof target !== 'string' || target.length === 0 || target.length > 4096 || ENGINE_REWRITES.test(target)) {
    return null
  }

  // On Windows a path names its drive or its share, and `%NAME%` is a variable the engine expands.
  const absolute = platform === 'win32' ? /^(?:[A-Za-z]:\\|\\\\[^\\?.])/.test(target) && !target.includes('%') : target.startsWith('/')

  if (!absolute) {
    return null
  }

  const parts = [...target.matchAll(/ /g)].map(space => target.slice(0, space.index).trimEnd()).filter(Boolean)

  return [target, ...new Set(parts)]
}

// The topmost part of `target` that is not there yet, or null when all of it is.
async function firstMissing(target: string): Promise<null | string> {
  let missing: null | string = null

  for (let current = path.resolve(target); !(await lstatOrNull(current)); current = path.dirname(current)) {
    missing = current

    if (path.dirname(current) === current) {
      break
    }
  }

  return missing
}

export function registerFsIpc({
  hermesHome,
  readActiveDesktopProfile,
  expandUserPath,
  resolveRequestedPathForIpc,
  directoryExists,
  resolveGitBinary,
  ownerPlaces: placesBeside = () => ({ own: [], others: [] })
}: FsIpcDeps) {
  // JOYBOT: one list of the data folder's places, for the plugin file door and the text write (brief 261).
  const dataFolders = () => [
    hermesHome,
    platformDefaultHermesHome(app.getPath('home')),
    path.join(app.getPath('home'), '.hermes')
  ]

  // JOYBOT: the one refusal every door that makes, moves, removes or writes a path calls (brief 262). `trash` asks only
  // Joyfillia's own places: binning a file runs nothing.
  const refusePlace = (target: string, how: PlaceHow, { onlyOwn = false } = {}) => {
    const { own, others } = placesBeside()

    return refuseDataFolder(target, [...dataFolders(), ...own], process.platform, { how, others: onlyOwn ? [] : others })
  }

  ipcMain.handle('hermes:fs:readDir', async (_event, dirPath) => readDirForIpc(dirPath))

  // `ctx.files`: a plugin's own data folder plus folders the user grants it.
  // The legacy `~/.hermes` stays protected beside the resolved and default homes.
  registerPluginFilesIpc({
    ipcMain,
    dialog,
    windowFor: event => BrowserWindow.fromWebContents(event.sender),
    // App windows only: preview guests and webviews never hear about grants.
    broadcastChange: change => {
      for (const window of BrowserWindow.getAllWindows()) {
        window.webContents.send('hermes:pluginFiles:changed', change)
      }
    },
    userDataDir: () => app.getPath('userData'),
    hermesHomes: dataFolders,
    trashItem: target => shell.trashItem(target)
  })

  ipcMain.handle('hermes:fs:gitRoot', async (_event, startPath) => gitRootForIpc(startPath))

  // Reveal a path in the OS file manager (Finder / Explorer / Files).
  // `showItemInFolder` silently no-ops on a missing item, and a remote
  // backend's paths are missing here by construction — answer `false` so
  // the renderer can say so instead of reporting a click that showed nothing.
  ipcMain.handle('hermes:fs:reveal', async (_event, targetPath) => {
    const target = String(targetPath || '').trim()

    if (!target) {
      return false
    }

    try {
      // Existence is checked on the tilde-expanded path — the one the file
      // manager is shown — so `~/…` from the renderer is not a false miss.
      const local = expandUserPath(target)

      if (!fs.existsSync(local)) {
        return false
      }

      shell.showItemInFolder(local)

      return true
    } catch {
      return false
    }
  })

  // Open a DIRECTORY in the OS file manager, creating it first if needed. Unlike
  // `reveal` (which selects an existing item and silently no-ops on a missing
  // path — the "Open plugins folder" Windows bug), this is for the plugins door,
  // which often doesn't exist on first use. A mkdir failure is surfaced.
  // JOYBOT: the folder is shown, not opened (brief 262, below).
  ipcMain.handle('hermes:fs:openDir', async (_event, dirPath) => {
    const dir = String(dirPath || '').trim()

    if (!dir) {
      return { ok: false, error: 'no path' }
    }

    try {
      // JOYBOT: never a folder made inside the data folder (refusePlace, brief 262): a folder named `joybot-low-off`
      // there once switched Low off.
      await refusePlace(dir, 'make')
      await fs.promises.mkdir(dir, { recursive: true })
      // JOYBOT: shown in the file manager, never opened by its name (brief 262): between the making and an open, the
      // folder could be swapped for a script of the same name (`x.bat`), and the open would run it. Showing starts
      // nothing. The cost: the file manager opens on the folder that holds it, with it selected.
      shell.showItemInFolder(path.normalize(dir))

      return { ok: true }
    } catch (error) {
      return { ok: false, error: error instanceof Error ? error.message : String(error) }
    }
  })

  // The LOCAL Desktop runtime-plugin root: `<HERMES_HOME>/desktop-plugins`,
  // resolved from the main-process HERMES_HOME (see resolveHermesHome) — NOT from
  // the connected backend. A remote backend reports its own `hermes_home` over
  // the gateway, which is a path on the REMOTE box; deriving the plugin dir from
  // it yields `undefined/desktop-plugins` (or a non-existent remote path) and the
  // on-disk plugin door silently breaks (#66899). Electron owns this resolution
  // so it stays valid in every connection mode. Created on demand, like openDir.
  // Profile-scoped roots (agent plugins, logs) live under profiles/<name>/ for a
  // named Desktop profile — they belong to THAT agent. 'default'/unset pins the
  // global root. The owner is renderer-supplied (in remote mode it comes from
  // the remote backend's session record), so only a profile NAME may reach the
  // join: anything else would escape profiles/ and be created + revealed.
  async function localPluginsRoot(dirName: string, owner?: unknown): Promise<string> {
    const named = typeof owner === 'string' ? owner.trim() : ''

    const profile =
      named && (named === 'default' || DESKTOP_PROFILE_NAME_RE.test(named)) ? named : readActiveDesktopProfile()

    const base = profile && profile !== 'default' ? path.join(hermesHome, 'profiles', profile) : hermesHome

    return ensureDir(path.join(base, dirName))
  }

  // The standalone desktop-plugin root is APP-level, never profile-scoped: a
  // desktop plugin extends this app, not an agent, so it must stay installed
  // and loaded whichever profile / gateway / machine the window is pointed at.
  // Earlier builds scoped it per profile; anything left in those folders is
  // moved up once so it does not silently vanish on a profile switch.
  async function desktopPluginsRoot(): Promise<string> {
    const root = await ensureDir(path.join(hermesHome, DESKTOP_PLUGINS_DIR))
    await migrateProfileScopedDesktopPlugins(hermesHome, root)
    await reconcileUnifiedDesktopHalves(hermesHome, root)

    return root
  }

  ipcMain.handle('hermes:fs:desktopPluginsRoot', async () => desktopPluginsRoot())

  // Re-run the unified-half reconcile on demand (after an agent-plugin install /
  // update / uninstall through the gateway) so the app-level copy tracks the
  // package without waiting for the next root resolution. Answers which
  // packages' halves it refused too, so the install dialog can say so.
  ipcMain.handle('hermes:fs:reconcileDesktopPlugins', async () => {
    const root = await ensureDir(path.join(hermesHome, DESKTOP_PLUGINS_DIR))

    return reconcileDesktopHalvesReport(hermesHome, root)
  })

  // The LOCAL logs root (`<HERMES_HOME>/logs`, profile-aware) — the error
  // card's "Open Logs" action reveals agent.log/gateway.log without the user
  // knowing where HERMES_HOME lives. Same Electron-local resolution as the
  // plugin roots: valid in every connection mode, created on demand. The
  // caller names the profile that OWNS the failing session: a pooled backend
  // serves many profile homes, and the active Desktop profile is the launch
  // one, not the one whose agent.log holds the failure (#119080).
  ipcMain.handle('hermes:fs:logsRoot', async (_event, profile) => localPluginsRoot('logs', profile))

  ipcMain.handle('hermes:plugin:probe', async (_event, payload) => {
    const identifier = String(payload?.identifier || payload?.repo || '').trim()

    if (!identifier) {
      return { ok: false, error: 'identifier is required', agent: false, desktop: false, warnings: [] }
    }

    return probePluginRepo(resolveGitBinary(), identifier)
  })

  ipcMain.handle('hermes:plugin:installDesktop', async (_event, payload) => {
    const identifier = String(payload?.identifier || payload?.repo || '').trim()

    if (!identifier) {
      return { ok: false, error: 'identifier is required' }
    }

    const catalogName = typeof payload?.catalogName === 'string' ? payload.catalogName.trim() : ''

    return installDesktopPluginFromGit(resolveGitBinary(), identifier, await desktopPluginsRoot(), {
      force: Boolean(payload?.force),
      sha: typeof payload?.sha === 'string' ? payload.sha : undefined,
      // Recorded on disk as the plugin's catalog entry: only a name the catalog could carry.
      catalogName: PLUGIN_CATALOG_NAME_RE.test(catalogName) ? catalogName : undefined
    })
  })

  // Uninstall a standalone desktop plugin by FOLDER NAME under the app-level
  // root. The renderer never passes a path; containment is re-checked inside.
  ipcMain.handle('hermes:plugin:removeDesktop', async (_event, payload) =>
    removeDesktopPlugin(path.join(hermesHome, DESKTOP_PLUGINS_DIR), payload?.name)
  )

  // Rename a file/folder in place. The renderer passes the existing path + a new
  // base name; the destination is resolved in the SAME parent dir so a rename can
  // never move the item elsewhere or traverse out. Rejects on a name collision.
  ipcMain.handle('hermes:fs:rename', async (_event, targetPath, newName) => {
    const src = String(targetPath || '').trim()
    const name = String(newName || '').trim()

    if (!src || !name || name === '.' || name === '..' || name.includes('/') || name.includes('\\')) {
      throw new Error('Invalid rename')
    }

    const dst = path.join(path.dirname(src), name)

    // JOYBOT: neither the door key nor its name (refuseDoorKey).
    refuseDoorKey(src)
    refuseDoorKey(dst)
    // JOYBOT: neither end in the data folder, nor a folder that holds it (refusePlace, brief 262).
    await refusePlace(src, 'move')
    await refusePlace(dst, 'move')

    if (dst === src) {
      return { path: dst }
    }

    if (fs.existsSync(dst)) {
      throw new Error(`"${name}" already exists`)
    }

    await fs.promises.rename(src, dst)

    return { path: dst }
  })

  // Write a small UTF-8 text file (e.g. a project's IDEA.md at creation). The path
  // is hardened (resolveRequestedPathForIpc) and the parent must already exist —
  // this never creates directory trees or escapes the allowed roots, and content
  // is size-capped so it can't be abused as a bulk-write primitive.
  ipcMain.handle('hermes:fs:writeText', async (_event, filePath, content) => {
    const raw = String(filePath || '').trim()

    if (!raw) {
      throw new Error('Invalid path')
    }

    const text = String(content ?? '')

    if (text.length > 1_000_000) {
      throw new Error('Content too large')
    }

    const resolved = resolveRequestedPathForIpc(expandUserPath(raw), { purpose: 'Write text file' })

    // JOYBOT: never the door key, by name or through a link (refuseDoorKey).
    refuseDoorKey(resolved)

    if (!directoryExists(path.dirname(resolved))) {
      throw new Error('Parent directory does not exist')
    }

    // JOYBOT: never inside the data folder (refuseDataFolder, brief 261), through the one refusal (brief 262).
    await refusePlace(resolved, 'write')

    await fs.promises.writeFile(resolved, text, 'utf8')

    return { path: resolved }
  })

  // Move a file/folder to the OS trash (recoverable) — the VS Code "Delete"
  // default. `shell.trashItem` routes to Finder/Explorer/Files trash per platform.
  ipcMain.handle('hermes:fs:trash', async (_event, targetPath) => {
    const target = String(targetPath || '').trim()

    if (!target) {
      throw new Error('Invalid delete')
    }

    // JOYBOT: never the door key (refuseDoorKey).
    refuseDoorKey(target)
    // JOYBOT: nothing of the data folder, nor a folder that holds it (refusePlace, brief 262).
    await refusePlace(target, 'move', { onlyOwn: true })

    await shell.trashItem(target)

    return true
  })

  // JOYBOT: brief 275, slice 2 (the Owner's decision 2, 30 November 2026). A file the window asks the engine to attach
  // (`file.attach`, socket-relay.ts) passes only when it is a file whose path resolves, as a whole identity, outside the
  // data folder and every place the doors refuse (refusePlace: Joyfillia's own, and the places beside them), the system's
  // own views and the door key, and when no part of it the engine could read instead is in one. Throws the refusal.
  const refuseEngineRead = async (target: unknown): Promise<void> => {
    const candidates = engineReadCandidates(target)
    const whole = candidates && (await realpathOrNull(candidates[0]).catch(() => null))
    const file = whole && (await fs.promises.stat(whole).catch(() => null))

    if (!candidates || !whole || !file?.isFile() || (await onPseudoFilesystem(whole))) {
      throw new Error(PLACE_BLOCKED)
    }

    for (const candidate of candidates) {
      // A part that is not a file is not read in the path's place: the engine reads only a file.
      if (candidate !== candidates[0] && !(await fs.promises.stat(candidate).catch(() => null))?.isFile()) {
        continue
      }

      refuseDoorKey(candidate)
      await refusePlace(candidate, 'write')
      await refuseDataFolder(candidate, systemRoots(process.platform), process.platform)
    }
  }

  // JOYBOT: brief 275, slice 3, step 1. The folder a conversation on the main socket would work in (work-folders.ts):
  // not inside, and not holding, Joyfillia's own folders, the places beside them, or the system's.
  const refuseWorkFolder = async (target: string): Promise<void> => {
    refuseDoorKey(target)
    await refusePlace(target, 'work')
    await refuseDataFolder(target, systemRoots(process.platform), process.platform, { how: 'work' })
  }

  return { refusePlace, refuseEngineRead, refuseWorkFolder }
}
