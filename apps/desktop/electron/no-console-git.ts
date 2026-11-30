// Electron is a GUI-subsystem process, so a direct git.exe spawn allocates its
// own console even when Node's windowsHide is set. windowsHide is SW_HIDE and,
// from a console-less parent, does not stop that flash (hermes_cli/_subprocess_compat.py).
//
// The flag that does is CREATE_NO_WINDOW (0x08000000). A console-subsystem
// python.exe started with that flag owns one hidden console; git is then
// spawned from that host with the same flag, and the git argv is forwarded
// unchanged. simple-git cannot take a creation flag, so its binary tuple is
// [python, this host script].
//
// JOYBOT: the host also puts the settings in HERMES_GIT_CAREFUL in front of
// git's arguments, each after -c (git-careful.ts, review 032 of brief 031).
// When that variable is set it first reads, with `git config`, which filters
// the folder's config names (reading runs nothing), and empties each one's
// commands with required=false, so no filter the folder names runs. If the
// names cannot be read, git is not run (send back 2 of brief 031). A name
// holding `=` or a line break cannot be emptied (git splits `-c` at the first
// `=`): the folder is refused and git is not run (send back 3).
//
// JOYBOT: the host stands in an empty folder of the app's, never the Workspace: it starts at the Owner's level, and a
// program loads files from the folder it stands in. git's own folder comes in HERMES_GIT_CWD, and the level the app
// decided in HERMES_GIT_LEVEL (gitLevel below; brief 277).
//
// JOYBOT: on Windows a git at any level but `owner` is started at Low (brief 277, slice 2). The host loads the add-on's
// launcher from the path main gives in HERMES_GIT_LOW_PY (the installed copy in the data folder, which Low can neither
// write nor read: gitLevelFromDataFolder) and starts git with its `start_low`: the token an Agent's command gets, git's
// folder as its current folder, git's pipes the host's own (for its read of the filters, pipes of its own). If the
// launcher cannot be loaded or git cannot be started so, git is not run: LOW_NOT_RUN on stderr, exit 126. A host told
// `low` elsewhere loads the launcher too, then runs git as before: there is no Low to drop to. A host told no level is
// treated as Low on Windows and as before elsewhere. Nothing at Low may need a shell, and the host starts none.
//
// JOYBOT: before it drops (brief 277, slice 3), the host gives git at Low what it needs and has not: TEMP and TMP in
// the add-on's Low folder for the app's git (`LocalLow\Joyfillia\app-git`, low.py `low_home`), as git at Low cannot
// write the Owner's temp; and, when the repository of git's folder and its `.git` are owned by the user or by
// Administrators (an app running above Medium makes them so), that one repository as `safe.directory`, its exact path,
// through git's own variables, as the add-on trusts an Agent's own repository (low.py `_trust_own_repository`, whose
// helpers it uses). A repository of any other account stays refused ("dubious ownership"). On any failure it adds
// nothing, and git then refuses as before.

import { type ChildProcess, execFile, execFileSync, spawn, type SpawnOptions } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { PLACE_BLOCKED } from './place-words'

export const CREATE_NO_WINDOW = 0x08000000

// JOYBOT: what the host writes on stderr when it does not run git at Low (brief 277, slice 2); execGit and simple-git
// turn it into the refusal (PLACE_BLOCKED). Never shown as it is.
export const LOW_NOT_RUN = 'joyfillia: git could not be started at the safe level, so it was not run'

export const NO_CONSOLE_GIT_SCRIPT = `import json, os, subprocess, sys
git = json.loads(os.environ["HERMES_GIT_ARGV0"])
careful = json.loads(os.environ.get("HERMES_GIT_CAREFUL") or "[]")
given = os.environ.get("HERMES_GIT_LEVEL")
level = given or "low"
kwargs = {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "cwd": os.environ.get("HERMES_GIT_CWD") or None}
if sys.platform == "win32" or os.environ.get("HERMES_GIT_NO_CONSOLE") == "1":
    kwargs["creationflags"] = 0x08000000
low = None
if level != "owner" and (given is not None or sys.platform == "win32"):
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("joyfillia_low", os.environ["HERMES_GIT_LOW_PY"])
        low = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(low)
        if not callable(getattr(low, "start_low", None)):
            raise TypeError("start_low")
    except BaseException:
        sys.stderr.write("${LOW_NOT_RUN}\\n")
        raise SystemExit(126)
dropping = low is not None and sys.platform == "win32"
def low_env():
    add = {}
    try:
        from pathlib import Path
        top = low._repository_of(Path(kwargs["cwd"])) if kwargs["cwd"] else None
        mine = {low._user_sid(), "S-1-5-32-544"} - {None}
        if top is not None and low._owner_sid(top) in mine and low._owner_sid(top / ".git") in mine:
            at = int(os.environ.get("GIT_CONFIG_COUNT") or 0)
            add.update({f"GIT_CONFIG_KEY_{at}": "safe.directory", f"GIT_CONFIG_VALUE_{at}": low.posix(top),
                        "GIT_CONFIG_COUNT": str(at + 1)})
    except Exception:
        pass
    try:
        temp = low.low_home("app-git") / "tmp"
        temp.mkdir(parents=True, exist_ok=True)
        add.update({"TEMP": str(temp), "TMP": str(temp)})
    except Exception:
        pass
    return add
if dropping:
    os.environ.update(low_env())
def low_run(argv, capture):
    if not capture:
        return low.start_low(argv, kwargs["cwd"], None, True), None, None
    import msvcrt, threading
    pipes = [os.pipe(), os.pipe()]
    got = [[], []]
    def drain(at):
        with os.fdopen(pipes[at][0], "rb") as out:
            got[at].append(out.read())
    readers = [threading.Thread(target=drain, args=(at,), daemon=True) for at in (0, 1)]
    for reader in readers:
        reader.start()
    try:
        code = low.start_low(argv, kwargs["cwd"], (None, msvcrt.get_osfhandle(pipes[0][1]),
                                                   msvcrt.get_osfhandle(pipes[1][1])), True)
    finally:
        for _, end in pipes:
            os.close(end)
    for reader in readers:
        reader.join()
    return code, b"".join(got[0]), b"".join(got[1])
def run(argv, capture):
    if dropping:
        try:
            return low_run(argv, capture)
        except Exception:
            sys.stderr.write("${LOW_NOT_RUN}\\n")
            raise SystemExit(126)
    proc = subprocess.run(argv, **kwargs)
    return proc.returncode, proc.stdout, proc.stderr
if "HERMES_GIT_CAREFUL" in os.environ:
    pins = [part for setting in careful for part in ("-c", setting)]
    code, out, _ = run([git, *pins, "config", "--includes", "-z", "--name-only", "--get-regexp",
                        r"^filter\\..*\\.(clean|smudge|process)$"], True)
    try:
        if code not in (0, 1):
            raise ValueError(code)
        keys = [key for key in out.decode("utf-8").split("\\0") if key]
    except ValueError:
        sys.stderr.write("joyfillia: the folder's git filters could not be read; git was not run\\n")
        raise SystemExit(128)
    names = sorted({key[len("filter."):].rsplit(".", 1)[0] for key in keys})
    if any(mark in name for name in names for mark in ("=", "\\r", "\\n")):
        sys.stderr.write("This folder's git settings name a filter Joyfillia cannot switch off safely, so git was not run. Remove that filter from the folder's git settings to use the folder here again.\\n")
        raise SystemExit(128)
    careful = [*careful, *[f"filter.{name}.{part}" for name in names
                           for part in ("clean=", "smudge=", "process=", "required=false")]]
argv = [git, *[part for setting in careful for part in ("-c", setting)], *sys.argv[1:]]
if os.environ.get("HERMES_GIT_DRY_RUN") == "1":
    sys.stdout.write(json.dumps({"argv": argv, "creationflags": kwargs.get("creationflags", 0), "level": level,
                                 "cwd": kwargs["cwd"], "host_cwd": os.getcwd(), "drops": dropping,
                                 "low_env": {key: os.environ[key] for key in ("TEMP", "TMP", "GIT_CONFIG_COUNT",
                                             "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0") if dropping and key in os.environ}}))
    raise SystemExit(0)
code, out, err = run(argv, not dropping)
sys.stdout.buffer.write(out or b"")
sys.stderr.buffer.write(err or b"")
raise SystemExit(code if isinstance(code, int) and code >= 0 else 1)
`

const PIPED_STDIO = ['ignore', 'pipe', 'pipe'] as const

// JOYBOT: the level of a git the app starts (brief 277). A Workspace's folder, `.git` included, is written by an Agent
// at Windows' Low level; a git the app runs there at Low gains, from anything the folder makes it start, nothing the
// Agent did not already have. The careful settings (git-careful.ts) stay as a second wall.
export type GitLevel = 'low' | 'owner'

// The only git calls that keep the Owner's level: they need the Owner's sign-in (push, fetch), which must never be
// handed to a program at Low (brief 277, answer 2). JOYBOT: each site may run its one git command and no other,
// checked in execFolderGit (slice 3, review 283 F5). `gh` is not a git call of the app's: it is started by runGh
// (git-review-ops.ts) on its own, by its full path, and is the third named exception (review 283 F4).
// `bundleFetched` is the fetch's second step: what the fetch brought, packed from the app's own scratch repository for
// the git at Low to read in (review 287, N2).
export const OWNER_LEVEL_SITES = { pushCarefully: 'push', fetchTrackingRef: 'fetch', bundleFetched: 'bundle' } as const
export type OwnerLevelSite = keyof typeof OWNER_LEVEL_SITES

interface GitLevelContext {
  isWindows: boolean
  lowOn: () => boolean
  lowPy: string | null
}

// JOYBOT: one context for the whole program, kept on the global object, so a second copy of this module (a test that
// resets its modules) reads the same one: as the add-on keeps its note of rewrites (low.py, `_NOTE`).
const LEVEL_KEY = Symbol.for('joyfillia.gitLevelContext')

function levelContext(): GitLevelContext {
  const holder = globalThis as typeof globalThis & { [LEVEL_KEY]?: GitLevelContext }

  holder[LEVEL_KEY] ??= {
    isWindows: process.platform === 'win32',
    // Until main says otherwise Low counts as on, as the add-on counts it when asking fails (low.py, off_file_there).
    lowOn: () => true,
    // The add-on's launcher (brief 277, slice 2). None known: a git at Low is not run.
    lowPy: null
  }

  return holder[LEVEL_KEY]
}

/** Where git runs, whether Low is on (the switch in the data folder) and where the launcher is. For main
 *  (gitLevelFromDataFolder), and for the tests. */
export function configureGitLevel(next: Partial<GitLevelContext>) {
  Object.assign(levelContext(), next)
}

/** JOYBOT: the one place that decides the level of a git the app starts from a door (brief 277). On Windows with Low
 *  on: Low, except for the three named call sites. Elsewhere, or with Low off, an Agent's own command already runs at
 *  the Owner's level, so the app's git there gains nothing over it: the Owner's level. */
export function gitLevel(site?: OwnerLevelSite): GitLevel {
  if (site !== undefined) {
    if (!Object.hasOwn(OWNER_LEVEL_SITES, site)) {
      throw new Error(`Not a call site that may keep the Owner's level: ${String(site)}`)
    }

    return 'owner'
  }

  return levelContext().isWindows && levelContext().lowOn() ? 'low' : 'owner'
}

// JOYBOT: what main gives configureGitLevel from the data folder it already knows (brief 277, slice 2). The switch is
// the add-on's own: Low is off only while `joybot-low-off` is a regular file there, not a folder or a link (low.py,
// off_file_there; brief 262). The launcher is the add-on as installed there (`<data folder>/plugins/joybot/low.py`,
// install.py), the copy the engine's own guard starts every Agent's command with. A program at Low can neither write
// nor read the data folder: the add-on shuts it to Low before an Agent's first command and checks it before each one.
// The path is main's own, never the window's or a folder's.
export function gitLevelFromDataFolder(dataFolder: string): { lowOn: () => boolean; lowPy: string } {
  return {
    lowOn: () => {
      try {
        const found = fs.lstatSync(path.join(dataFolder, 'joybot-low-off'))

        return !(found.isFile() && !found.isSymbolicLink())
      } catch {
        return true
      }
    },
    lowPy: path.join(dataFolder, 'plugins', 'joybot', 'low.py')
  }
}

// JOYBOT: the environment of a git at Low (brief 277, answer 5 (iii)). A program at Low can read the environment of
// another program at Low, and main's may hold the app's own tokens and the Owner's session settings (`GIT_CONFIG_*`,
// GH_TOKEN). So a child at Low gets what Windows, Python and git need to run, the app's own git variables, and the
// host's; nothing else.
const LOW_ENV_KEYS = new Set([
  'PATH',
  'PATHEXT',
  'SYSTEMROOT',
  'WINDIR',
  'SYSTEMDRIVE',
  'USERPROFILE',
  'HOME',
  'HOMEDRIVE',
  'HOMEPATH',
  'APPDATA',
  'LOCALAPPDATA',
  'GIT_TERMINAL_PROMPT',
  // Which of the Owner's own settings files git reads, and that a sign-in helper may not ask: the Owner's choices,
  // which a git at Low can read in his files anyway; the tests switch the computer's settings off with them (brief
  // 277, send-back 1 of slice 3).
  'GIT_CONFIG_NOSYSTEM',
  'GIT_CONFIG_GLOBAL',
  'GIT_CONFIG_SYSTEM',
  'GCM_INTERACTIVE',
  'GIT_NO_LAZY_FETCH',
  'GIT_DIR',
  'GIT_WORK_TREE'
])

export function lowGitEnv(base: NodeJS.ProcessEnv): NodeJS.ProcessEnv {
  return Object.fromEntries(
    Object.entries(base).filter(
      ([key, value]) => value !== undefined && (LOW_ENV_KEYS.has(key.toUpperCase()) || key.startsWith('HERMES_GIT_'))
    )
  )
}

// JOYBOT: a program the app starts by a bare name is looked for, on Windows, first in the folder it is started in
// (Node's process library does so before PATH), so a `gh.exe` or `git.exe` an Agent leaves in a Workspace would run
// at the Owner's level (brief 277, slice 3; review 283, F3). The app starts a program in a folder a person or an Agent
// can write only by its full path, and never one that lies inside that folder. Null: do not start it.
export function fullPathOutside(bin: string | null | undefined, folders: Array<string | null | undefined>): string | null {
  const isWindows = process.platform === 'win32'
  const full = bin && path.isAbsolute(bin) && (!isWindows || /^(?:[A-Za-z]:[\\/]|\\\\[^\\/])/.test(bin))

  if (!bin || !full) {
    return null
  }

  const fold = (value: string) => (isWindows ? value.toLowerCase() : value)
  const real = (value: string) => fold(realOrResolved(value))
  // Where the name stands and where it leads: a link in the folder may be pointed elsewhere at any time.
  const spellings = [fold(path.join(realOrResolved(path.dirname(bin)), path.basename(bin))), real(bin)]

  for (const folder of folders) {
    if (!folder) {
      continue
    }

    for (const program of spellings) {
      const relative = path.relative(real(folder), program)

      if (relative === '' || (!relative.startsWith('..') && !path.isAbsolute(relative))) {
        return null
      }
    }
  }

  return bin
}

/** JOYBOT: the program git's name stands for when the app starts it in a folder itself (no host): a bare name is
 *  looked for in PATH's full folders only, never in the folder it starts in nor in a relative entry, and then must be
 *  outside that folder (fullPathOutside). Null: not found there, so not run (brief 277, slice 3, F3). */
export function programInFolder(bin: string | null | undefined, folder: string): string | null {
  return bin && !/[\\/]/.test(bin) ? onFullPath(bin, folder) : fullPathOutside(bin, [folder])
}

function onFullPath(name: string, folder: string): string | null {
  const isWindows = process.platform === 'win32'
  const names = isWindows && !/\.(exe|com)$/i.test(name) ? [`${name}.exe`, `${name}.com`] : [name]
  const entries = String(process.env.PATH ?? process.env.Path ?? '').split(path.delimiter)

  for (const entry of entries) {
    if (!entry || !fullPathOutside(entry, [])) {
      continue
    }

    for (const candidate of names) {
      const file = path.join(entry, candidate)

      try {
        if (fs.statSync(file).isFile() && fullPathOutside(file, [folder])) {
          return file
        }
      } catch {
        // Not here.
      }
    }
  }

  return null
}

function realOrResolved(value: string): string {
  try {
    return fs.realpathSync.native(value)
  } catch {
    return path.resolve(value)
  }
}

let hostFolder: string | null = null

/** An empty folder of the app's own where the host stands, under the Owner's temporary folder (Low cannot write it). */
export function gitHostFolder(): string {
  try {
    if (hostFolder && fs.readdirSync(hostFolder).length === 0) {
      return hostFolder
    }
  } catch {
    // Gone: make another below.
  }

  hostFolder = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-git-host-'))

  return hostFolder
}

export interface NoConsoleGitPlan {
  command: string
  args: string[]
  env: NodeJS.ProcessEnv
  windowsHide: boolean
  stdio: ['ignore', 'pipe', 'pipe']
  creationFlags: number
  /** JOYBOT: the level the host is told (brief 277). */
  level: GitLevel
  /** JOYBOT: where the child stands: the host's own folder, or git's folder when there is no host. */
  cwd: string | undefined
}

export interface NoConsoleGitHost {
  isWindows: true
  pythonBin: string
  scriptPath: string
}

let configuredRoots: string[] = []

export function setNoConsoleGitRoots(roots: Array<string | null | undefined | false>) {
  configuredRoots = roots.filter((root): root is string => Boolean(root))
}

function isPythonW(candidate: string) {
  return path.win32.basename(candidate).toLowerCase() === 'pythonw.exe'
}

function isWindowsAppsStub(candidate: string) {
  return candidate.replace(/\\/g, '/').toLowerCase().includes('/windowsapps/')
}

export function resolveNoConsolePython({
  isWindows,
  env = process.env,
  roots = configuredRoots,
  fileExists = fs.existsSync
}: {
  isWindows: boolean
  env?: NodeJS.ProcessEnv
  roots?: string[]
  fileExists?: (candidate: string) => boolean
}): string | null {
  if (!isWindows) {
    return null
  }

  const candidates: string[] = []
  const override = env.HERMES_DESKTOP_PYTHON

  if (override) {
    candidates.push(override)
  }

  const hermesRoot = env.HERMES_DESKTOP_HERMES_ROOT
  const searchRoots = hermesRoot ? [hermesRoot, ...roots] : roots

  for (const root of searchRoots) {
    if (!root) {
      continue
    }

    candidates.push(path.win32.join(root, '.venv', 'Scripts', 'python.exe'))
    candidates.push(path.win32.join(root, 'venv', 'Scripts', 'python.exe'))
  }

  for (const candidate of candidates) {
    if (!candidate || isPythonW(candidate) || isWindowsAppsStub(candidate)) {
      continue
    }

    try {
      if (fileExists(candidate)) {
        return candidate
      }
    } catch {
      continue
    }
  }

  return null
}

export function ensureNoConsoleGitScript(dir = os.tmpdir()) {
  const scriptPath = path.join(dir, 'hermes-no-console-git.py')

  try {
    if (fs.readFileSync(scriptPath, 'utf8') === NO_CONSOLE_GIT_SCRIPT) {
      return scriptPath
    }
  } catch {
    // Missing or unreadable: rewrite below.
  }

  fs.writeFileSync(scriptPath, NO_CONSOLE_GIT_SCRIPT, { encoding: 'utf8', mode: 0o600 })

  return scriptPath
}

export function windowsGitHost(isWindows = levelContext().isWindows): NoConsoleGitHost | null {
  if (!isWindows) {
    return null
  }

  const pythonBin = resolveNoConsolePython({ isWindows: true })

  if (!pythonBin) {
    return null
  }

  try {
    return { isWindows: true, pythonBin, scriptPath: ensureNoConsoleGitScript() }
  } catch {
    return null
  }
}

// JOYBOT: a folder that names a promisor remote and lacks one object makes git fetch it during a status or a diff, and
// the fetch runs the remote's `uploadpack` line and the folder's credential helper at the Owner's level (review 274 of
// brief 268, finding 2). With this in its environment git fetches no missing object: the call fails instead. The
// cost: in a partial clone of the Owner's own, a diff that needs an object not yet fetched shows nothing here.
export const NO_LAZY_FETCH_ENV = { GIT_NO_LAZY_FETCH: '1' }

export function noConsoleGitEnv(base: NodeJS.ProcessEnv | undefined, gitBin: string): NodeJS.ProcessEnv {
  const env: NodeJS.ProcessEnv = {}

  for (const [key, value] of Object.entries(base || {})) {
    if (value !== undefined) {
      env[key] = value
    }
  }

  env.HERMES_GIT_ARGV0 = JSON.stringify(gitBin || 'git')

  if (!env.GIT_TERMINAL_PROMPT) {
    env.GIT_TERMINAL_PROMPT = '0'
  }

  return env
}

export function planNoConsoleGitSpawn({
  gitBin,
  args,
  isWindows = false,
  pythonBin = null,
  scriptPath = null,
  env,
  level,
  cwd,
  hostCwd,
  lowPy = null
}: {
  gitBin: string
  args: string[]
  isWindows?: boolean
  pythonBin?: string | null
  scriptPath?: string | null
  env?: NodeJS.ProcessEnv
  /** JOYBOT: required, no default (brief 277, slice 3, review 283 F4): the app's own callers (self-update, plugin
   *  installs) say 'owner'; a door's git takes gitLevel's answer through execFolderGit or simpleGitPlacement. */
  level: GitLevel
  /** git's folder. */
  cwd?: string
  /** The host's own folder (gitHostFolder). */
  hostCwd?: string
  /** JOYBOT: the add-on's launcher, for a git at Low (brief 277, slice 2); never taken from `env`. */
  lowPy?: string | null
}): NoConsoleGitPlan {
  if (isWindows && pythonBin && scriptPath) {
    const hosted = noConsoleGitEnv(level === 'low' ? lowGitEnv(env || {}) : env, gitBin)

    hosted.HERMES_GIT_LEVEL = level
    delete hosted.HERMES_GIT_LOW_PY

    if (level === 'low' && lowPy) {
      hosted.HERMES_GIT_LOW_PY = lowPy
    }

    if (cwd) {
      hosted.HERMES_GIT_CWD = cwd
    } else {
      delete hosted.HERMES_GIT_CWD
    }

    return {
      command: pythonBin,
      args: [scriptPath, ...args],
      env: hosted,
      windowsHide: true,
      stdio: [...PIPED_STDIO],
      creationFlags: CREATE_NO_WINDOW,
      level,
      cwd: hostCwd ?? cwd
    }
  }

  // JOYBOT: a git at Low is started only by the host; with none it is not run (brief 277).
  if (level === 'low') {
    throw new Error(PLACE_BLOCKED)
  }

  // JOYBOT: on Windows, with no host, git stands in its folder itself: only by a full path found outside that folder
  // (programInFolder; brief 277, slice 3, F3). The host finds a bare `git` from its own empty folder instead.
  const program = isWindows && cwd ? programInFolder(gitBin || 'git', cwd) : gitBin || 'git'

  if (!program) {
    throw new Error(PLACE_BLOCKED)
  }

  return {
    command: program,
    args,
    env: { ...(env || {}) },
    windowsHide: Boolean(isWindows),
    stdio: [...PIPED_STDIO],
    creationFlags: 0,
    level,
    cwd
  }
}

export function simpleGitBinary(
  gitBin: string | undefined,
  host?: { isWindows: boolean; pythonBin?: string | null; scriptPath?: string | null } | null
): string | [string, string] {
  if (host?.isWindows && host.pythonBin && host.scriptPath) {
    return [host.pythonBin, host.scriptPath]
  }

  return gitBin || 'git'
}

// JOYBOT: `level` (brief 277): Low only through the host, which then stands in its own folder and is told git's; with
// no host a git at Low is not planned (planNoConsoleGitSpawn throws the refusal). The level is required (slice 3, F4).
export function hiddenGitSpawnSpec(
  gitBin: string,
  args: string[],
  options: SpawnOptions & { isWindows?: boolean; level: GitLevel }
) {
  const isWindows = options.isWindows ?? levelContext().isWindows
  const host = isWindows ? windowsGitHost(true) : null
  const { isWindows: _ignored, level, ...rest } = options
  // With a host, git is told its folder; a caller that names none ran git where main stands, and still does.
  const cwd = (typeof rest.cwd === 'string' ? rest.cwd : rest.cwd?.toString()) ?? (host ? process.cwd() : undefined)

  const plan = planNoConsoleGitSpawn({
    gitBin,
    args,
    isWindows,
    pythonBin: host?.pythonBin ?? null,
    scriptPath: host?.scriptPath ?? null,
    env: (options.env as NodeJS.ProcessEnv | undefined) || process.env,
    level,
    cwd,
    hostCwd: host ? gitHostFolder() : undefined,
    lowPy: levelContext().lowPy
  })

  return {
    command: plan.command,
    args: plan.args,
    creationFlags: plan.creationFlags,
    level: plan.level,
    options: {
      ...rest,
      cwd: plan.cwd,
      env: plan.env,
      windowsHide: plan.windowsHide || rest.windowsHide,
      stdio: rest.stdio ?? plan.stdio
    }
  }
}

// Timed commands still running. On POSIX they lead their own process group,
// so nothing reaches them when the app exits unless we do it here (#125243:
// probes and their promisor fetches outliving a restart, reparented to PID 1).
const timedChildren = new Set<ChildProcess>()

const TASKKILL_OPTIONS = { windowsHide: true, timeout: 5000 }

// On Windows a root that already exited has no tree left for taskkill /T to
// walk, and its pid may already belong to someone else. A POSIX group
// outlives its leader, so it is always signaled.
function hasTreeToKill(child: ChildProcess): child is ChildProcess & { pid: number } {
  if (!child.pid) {
    return false
  }

  return process.platform !== 'win32' || (child.exitCode === null && child.signalCode === null)
}

function killGroup(child: ChildProcess & { pid: number }): void {
  try {
    process.kill(-child.pid, 'SIGKILL')
  } catch {
    child.kill('SIGKILL')
  }
}

/** Kill every timed git command still running, with its descendants. For app quit. */
export function killTimedGitChildren(): void {
  const live = [...timedChildren].filter(hasTreeToKill)
  timedChildren.clear()

  if (process.platform !== 'win32') {
    live.forEach(killGroup)

    return
  }

  if (live.length === 0) {
    return
  }

  // One synchronous call for every tree: will-quit cannot wait on N serial ones.
  try {
    execFileSync('taskkill', [...live.flatMap(child => ['/PID', String(child.pid)]), '/T', '/F'], {
      ...TASKKILL_OPTIONS,
      stdio: 'ignore'
    })
  } catch {
    live.forEach(child => child.kill('SIGKILL'))
  }
}

export function execGit(
  gitBin: string,
  args: string[],
  options: { cwd?: string; env?: NodeJS.ProcessEnv; timeoutMs?: number; level: GitLevel }
): Promise<{ code: number | null; stdout: string; stderr: string }> {
  let spec: ReturnType<typeof hiddenGitSpawnSpec>

  try {
    spec = hiddenGitSpawnSpec(gitBin, args, {
      cwd: options.cwd,
      // JOYBOT: no git the app starts fetches an object a folder lacks (NO_LAZY_FETCH_ENV above; review 274 of brief 268).
      env: { ...(options.env || process.env), ...NO_LAZY_FETCH_ENV },
      // Timed commands own a POSIX group so a promisor fetch cannot outlive
      // the git process. On Windows taskkill follows the Python host's tree.
      detached: Boolean(options.timeoutMs) && process.platform !== 'win32',
      stdio: ['ignore', 'pipe', 'pipe'],
      level: options.level
    })
  } catch (error) {
    // JOYBOT: a git at Low with no host is not run (brief 277): the caller gets the refusal, as for a git that failed.
    return Promise.reject(error)
  }

  return new Promise((resolve, reject) => {
    const child = spawn(spec.command, spec.args, spec.options)
    let stdout = ''
    let stderr = ''
    let settled = false
    let timeoutError: (NodeJS.ErrnoException & { stderr?: string }) | undefined

    const finish = (error?: Error, code: number | null = child.exitCode) => {
      if (settled) {
        return
      }

      settled = true

      if (timer) {
        clearTimeout(timer)
      }

      if (error) {
        reject(error)

        return
      }

      resolve({ code, stdout, stderr })
    }

    const timer = options.timeoutMs
      ? setTimeout(() => {
          timeoutError = Object.assign(new Error('git timed out'), { code: 'ETIMEDOUT', stderr })

          const done = () => {
            // Pipes held by descendants must not keep Electron alive after a
            // failed tree kill. The timeout remains a failure, never exit 0.
            child.stdout?.destroy()
            child.stderr?.destroy()
            timedChildren.delete(child)
            finish(timeoutError)
          }

          if (!hasTreeToKill(child)) {
            done()
          } else if (process.platform === 'win32') {
            execFile('taskkill', ['/PID', String(child.pid), '/T', '/F'], TASKKILL_OPTIONS, error => {
              if (error) {
                child.kill('SIGKILL')
              }

              done()
            })
          } else {
            killGroup(child)
            done()
          }
        }, options.timeoutMs)
      : null

    child.stdout?.on('data', chunk => {
      stdout += chunk.toString()
    })
    child.stderr?.on('data', chunk => {
      stderr += chunk.toString()
    })

    if (timer) {
      timedChildren.add(child)
      child.once('close', () => timedChildren.delete(child))
    }

    child.once('error', error => {
      timedChildren.delete(child)
      finish(error)
    })
    child.once('close', code => {
      // On Windows wait for taskkill's completion, not just the root's exit.
      if (!timeoutError) {
        // JOYBOT: the host did not run a git at Low (brief 277, slice 2): the refusal, as for a git with no host.
        finish(spec.level === 'low' && lowRefused(stderr) ? new Error(PLACE_BLOCKED) : undefined, code)
      }
    })
  })
}

// JOYBOT: every git the git doors start in a folder goes through here (brief 277): at the level gitLevel decides, so no
// door's call can forget it. `site` only for the three call sites that keep the Owner's level (OWNER_LEVEL_SITES).
export function execFolderGit(
  gitBin: string,
  args: string[],
  options: { cwd?: string; env?: NodeJS.ProcessEnv; timeoutMs?: number } = {},
  site?: OwnerLevelSite
): Promise<{ code: number | null; stdout: string; stderr: string }> {
  // JOYBOT: a site that keeps the Owner's level runs its one git command and no other (slice 3, review 283 F5).
  if (site !== undefined && gitSubcommand(args) !== OWNER_LEVEL_SITES[site]) {
    return Promise.reject(new Error(`${String(site)} may run git ${OWNER_LEVEL_SITES[site]} only.`))
  }

  return execGit(gitBin, args, { ...options, level: gitLevel(site) })
}

/** The git command in `args`: the first argument that is not one of git's own options (`-c x`, `-C x`, `--git-dir=…`).
 *  An option of git's own with its value in a separate argument other than -c and -C is not used by the app. */
export function gitSubcommand(args: string[]): string {
  for (let at = 0; at < args.length; at += 1) {
    if (args[at] === '-c' || args[at] === '-C') {
      at += 1
    } else if (!args[at].startsWith('-')) {
      return args[at]
    }
  }

  return ''
}

/** JOYBOT: what simple-git is given for a door's git (brief 277): the binary, the folder it stands in and the
 *  environment, at `level`. With a host, the host stands in its own folder and is told git's; at Low with no host the
 *  git is not run. `host` is passed in: the caller asks windowsGitHost, as every simple-git of the doors does. */
export function simpleGitPlacement(
  gitBin: string,
  cwd: string,
  env: NodeJS.ProcessEnv,
  level: GitLevel,
  host: NoConsoleGitHost | { isWindows: boolean; pythonBin?: string | null; scriptPath?: string | null } | null
): {
  binary: string | [string, string]
  baseDir: string
  env: NodeJS.ProcessEnv
  errors: (error: Buffer | Error | undefined, result: SimpleGitTaskResult) => Buffer | Error | undefined
} {
  const binary = simpleGitBinary(gitBin, host)

  if (!Array.isArray(binary)) {
    // JOYBOT: with no host, as planNoConsoleGitSpawn: no git at Low, and on Windows only a full path found outside its
    // folder.
    const program = levelContext().isWindows ? programInFolder(binary, cwd) : binary

    if (level === 'low' || !program) {
      throw new Error(PLACE_BLOCKED)
    }

    return { binary: program, baseDir: cwd, env, errors: simpleGitErrors }
  }

  const { HERMES_GIT_LOW_PY: _given, ...rest } = level === 'low' ? lowGitEnv(env) : env

  return {
    binary,
    baseDir: gitHostFolder(),
    env: {
      ...rest,
      HERMES_GIT_LEVEL: level,
      HERMES_GIT_CWD: cwd,
      ...(level === 'low' && levelContext().lowPy ? { HERMES_GIT_LOW_PY: levelContext().lowPy } : {})
    },
    errors: simpleGitErrors
  }
}

/** Whether the host's stderr says it did not run a git at Low (LOW_NOT_RUN). */
export function lowRefused(stderr: string): boolean {
  return stderr.includes(LOW_NOT_RUN)
}

interface SimpleGitTaskResult {
  stdOut: Buffer[]
  stdErr: Buffer[]
  exitCode: number
}

// simple-git's own rule for an error (a failed exit with something on stderr: its output), plus the host's refusal
// of a git at Low, which becomes PLACE_BLOCKED (brief 277, slice 2).
function simpleGitErrors(error: Buffer | Error | undefined, result: SimpleGitTaskResult): Buffer | Error | undefined {
  if (lowRefused(Buffer.concat(result.stdErr).toString('utf8'))) {
    return new Error(PLACE_BLOCKED)
  }

  if (error || !(result.exitCode && result.stdErr.length)) {
    return error
  }

  return Buffer.concat([...result.stdOut, ...result.stdErr])
}
