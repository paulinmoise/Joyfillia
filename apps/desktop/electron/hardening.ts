import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

// Relative, not `@hermes/shared`: the electron bundle is built by esbuild with
// no tsconfig path resolution (see scripts/bundle-electron-main.mjs), so a bare
// specifier would typecheck and then fail to bundle.
import {
  clampDataUrlReadMaxMb,
  DATA_URL_READ_DEFAULT_MAX_MB,
  DATA_URL_READ_MAX_MAX_MB,
  DATA_URL_READ_MIN_MAX_MB
} from '../../shared/src/data-url-read-max'

// JOYBOT: the product is called Joyfillia in the interface; "Hermes" in this file's wording was replaced.

const DEFAULT_FETCH_TIMEOUT_MS = 30_000
// Remote file.attach sends one base64 JSON-RPC frame. Cap the dedicated attach
// reader so the payload still fits uvicorn's raised ws_max_size (384 MiB)
// after base64 + framing. Preview stays on the Settings-configurable path.
const ATTACHMENT_UPLOAD_DEFAULT_MAX_BYTES = 256 * 1024 * 1024
const TEXT_PREVIEW_SOURCE_MAX_BYTES = 64 * 1024 * 1024

function dataUrlReadMaxBytesFromMb(maxMb) {
  return clampDataUrlReadMaxMb(maxMb) * 1024 * 1024
}

const SAFE_ENV_SUFFIXES = new Set(['dist', 'example', 'sample', 'template'])
const SENSITIVE_EXTENSIONS = new Set(['.kdbx', '.p12', '.pem', '.pfx'])

// Owner-only mode for userData files that carry credentials (the encrypted
// gateway token in connection.json, and the URL/SSH fields alongside it).
// connection.json was the odd one out: its two credential-bearing neighbours
// under userData are already 0600 — desktop-installation.json
// (desktop-installation.ts) and native-oauth-tokens.json (main.ts
// `_nativeTokenStoreIo`) — while connection.json was written with no mode at
// all and landed at the 0644 umask default. This makes the three consistent.
const SECRET_FILE_MODE = 0o600

// The encoding tag that marks a payload as OS-encrypted. One constant because
// the writer (encryptDesktopSecret, here) and the reader
// (decryptDesktopSecret, in main.ts) have to agree on the exact string across
// a file boundary, and the native-token store round-trips the same shape.
const SAFE_STORAGE_ENCODING = 'safeStorage'

interface SecretFileFs {
  chmodSync: typeof fs.chmodSync
  lstatSync: typeof fs.lstatSync
  renameSync: typeof fs.renameSync
  rmSync: typeof fs.rmSync
  writeFileSync: typeof fs.writeFileSync
}

interface SecretFileOptions {
  encoding?: BufferEncoding
  fs?: SecretFileFs
  platform?: string
}

/**
 * Tighten an existing credential file to owner-only (0600), returning whether
 * the file now has that mode.
 *
 * Exists because `fs.writeFileSync(path, data, { mode })` only applies `mode`
 * when it CREATES the file — rewriting an existing path silently keeps the old
 * bits. So a file already on disk at 0644 (every connection.json written
 * before this change, since that write passed no mode at all) needs an explicit
 * chmod; a fresh `mode:` alone would never tighten it.
 *
 * Guards match `readInstallationId` in desktop-installation.ts, which does the
 * same job for the sibling userData credential file: only ever chmod a regular
 * file we own, never a symlink and never another user's file. Without them a
 * symlink planted at the path would send the chmod to whatever it resolves to.
 *
 * POSIX only. Windows has no meaningful chmod (Node maps it to the read-only
 * bit), and userData there is already ACL'd to the user profile, so we report
 * success without touching the file rather than flipping it read-only and
 * breaking the next write.
 *
 * Never throws: a chmod can legitimately fail (read-only mount, file owned by
 * another user), and failing to tighten a file is not a reason to lose the
 * user's configured gateway.
 */
function tightenSecretFileMode(filePath, options: SecretFileOptions = {}) {
  const fsImpl = options.fs || fs
  const platform = options.platform || process.platform

  if (platform === 'win32') {
    return true
  }

  try {
    const stat = fsImpl.lstatSync(filePath)

    if (!stat.isFile() || stat.isSymbolicLink()) {
      return false
    }

    if (typeof process.getuid === 'function' && stat.uid !== process.getuid()) {
      return false
    }

    if ((stat.mode & 0o777) === SECRET_FILE_MODE) {
      return true
    }

    fsImpl.chmodSync(filePath, SECRET_FILE_MODE)

    return true
  } catch {
    return false
  }
}

/**
 * Atomically write a credential file, owner-only wherever the OS expresses
 * permissions as mode bits.
 *
 * On POSIX the file is owner-only from the moment it exists. On Windows this
 * only gets the atomic rename: `tightenSecretFileMode` no-ops there (Node maps
 * chmod to the read-only bit), so the file inherits the userData directory's
 * ACL rather than an explicit owner-only one. Tightening Windows ACLs is being
 * handled once, for the Python `_secure_file`, in PR #77527 — the desktop
 * should follow that rather than start a second ACL story here.
 *
 * The temp-then-rename dance is what makes the mode subtle: `renameSync` keeps
 * the TEMP file's permissions, so writing the temp at the default umask (0644)
 * hands those bits to the target — and a crashed earlier write can leave a
 * stale temp file whose existing loose bits `mode:` will not correct. Hence the
 * unlink of any stale temp (which also drops a planted symlink, so the write
 * cannot be redirected), the create-time `mode`, and the chmod before the
 * rename.
 */
function writeSecretFileAtomic(targetPath, data, options: SecretFileOptions = {}) {
  const fsImpl = options.fs || fs
  const tmp = targetPath + '.tmp'

  fsImpl.rmSync(tmp, { force: true })
  fsImpl.writeFileSync(tmp, data, { encoding: options.encoding, mode: SECRET_FILE_MODE })
  tightenSecretFileMode(tmp, options)
  fsImpl.renameSync(tmp, targetPath)
}

function resolveTimeoutMs(timeoutMs, fallbackMs = DEFAULT_FETCH_TIMEOUT_MS) {
  const fallback =
    Number.isFinite(fallbackMs) && Number(fallbackMs) > 0 ? Math.round(Number(fallbackMs)) : DEFAULT_FETCH_TIMEOUT_MS

  const parsed = Number(timeoutMs)

  if (Number.isFinite(parsed) && parsed > 0) {
    return Math.round(parsed)
  }

  return fallback
}

function encryptDesktopSecret(value, safeStorageApi, options: { allowPlainText?: boolean } = {}) {
  const raw = String(value || '')

  if (!raw) {
    return null
  }

  // Opt-in escape hatch for keyring-less Linux (e.g. Hyprland/Sway with no
  // GNOME Keyring or KWallet): the renderer sets this once the user confirms
  // the plain-text storage prompt in Settings → Gateway.
  const allowPlainText = options?.allowPlainText === true

  let encryptionAvailable = false

  try {
    encryptionAvailable = Boolean(safeStorageApi?.isEncryptionAvailable?.())
  } catch {
    encryptionAvailable = false
  }

  if (!encryptionAvailable) {
    // Only downgrade to plain text when the user has explicitly opted in;
    // decryptDesktopSecret returns the raw value for any non-'safeStorage'
    // encoding, so this round-trips without any decrypt-side change.
    if (allowPlainText) {
      return { encoding: 'plain', value: raw }
    }

    throw new Error(
      'Secure token storage is unavailable (no OS keyring service was found), so Joyfillia cannot save remote gateway tokens. ' +
        'Either enable an OS keyring (e.g. GNOME Keyring or KWallet providing org.freedesktop.secrets) and try again, ' +
        'confirm the plain-text storage option when prompted in Settings → Gateway, ' +
        'or set HERMES_DESKTOP_REMOTE_URL and HERMES_DESKTOP_REMOTE_TOKEN in your environment.'
    )
  }

  try {
    return {
      encoding: SAFE_STORAGE_ENCODING,
      value: safeStorageApi.encryptString(raw).toString('base64')
    }
  } catch (error) {
    const detail = error instanceof Error && error.message ? ` (${error.message})` : ''
    throw new Error(
      `Failed to encrypt the remote gateway token for secure storage${detail}. ` +
        'Set HERMES_DESKTOP_REMOTE_URL and HERMES_DESKTOP_REMOTE_TOKEN in your environment as a fallback.'
    )
  }
}

// Keyring-less Linux (e.g. Hyprland/Sway with no GNOME Keyring or KWallet):
// `--password-store=basic` selects Electron's built-in "basic" backend, but
// Electron only counts it as available once setUsePlainTextEncryption(true) is
// called. The caller runs this on whenReady, before createWindow() and anything
// that could touch safeStorage, so the switch takes effect for the whole run.
//
// Semantics are deliberately narrow: only linux, only the exact 'basic' switch
// value (never 'gnome-libsecret', 'kwallet', '', etc.), and only when the
// method exists (older/mocked safeStorage may lack it) and does not throw.
// Anything else is a no-op. Returns true only when it actually flipped the flag,
// so the caller (and tests) can distinguish "enabled" from "left untouched".
// Never throws: a failure here is non-fatal — encryption simply stays
// unavailable and the user can fall back to the plain-text opt-in or the
// HERMES_DESKTOP_REMOTE_* env vars.
function enableBasicPasswordStoreEncryption({ platform, passwordStoreSwitch, safeStorageApi }: any = {}) {
  if (platform !== 'linux' || passwordStoreSwitch !== 'basic') {
    return false
  }

  try {
    if (typeof safeStorageApi?.setUsePlainTextEncryption === 'function') {
      safeStorageApi.setUsePlainTextEncryption(true)

      return true
    }
  } catch {
    // Non-fatal: fall through and report that encryption was not enabled.
  }

  return false
}

// The token-persistence seam shared by the connection-config save/apply IPC
// path. Given the incoming edit, decide what token block to persist:
//   - No incoming token: keep the existing block's token untouched (edits that
//     don't retype the token must not clear it).
//   - persistToken false (the transient test-connection path): store the raw
//     value as a plain block WITHOUT touching secure storage — it is never
//     written to disk, so there is nothing to protect.
//   - Otherwise: run the incoming token through the injected encryptSecret
//     (encryptDesktopSecret in production), forwarding the plain-text opt-in.
//
// The plain-text opt-in is coerced with `=== true` HERE so the strictness lives
// in one place: a truthy-but-not-true value (1, 'yes', etc.) must NOT silently
// enable plain-text storage. Callers pass `allowPlainText` through raw.
function resolvePersistedRemoteToken({
  incomingToken,
  persistToken,
  existingToken,
  allowPlainText,
  encryptSecret
}: any = {}) {
  if (!incomingToken) {
    return existingToken
  }

  if (!persistToken) {
    return { encoding: 'plain', value: incomingToken }
  }

  return encryptSecret(incomingToken, { allowPlainText: allowPlainText === true })
}

// The renderer-facing "the saved token is in plain text" warning signal for the
// connection-config IPC path. Plain text is the CHOSEN mode while keychain
// encryption is opted out — probeSecureTokenStorage reports availability in
// that mode on purpose — so the warning fires only for the genuinely degraded
// state: the token is plain AND the machine cannot secure it (the keyring-less
// opt-in path). The env override supplies its token from the environment, not
// the saved block, so it never warns; `secureTokenStorage === false` is matched
// strictly so an absent signal never manufactures a warning.
function resolveRemoteTokenPlainText({ envOverride, token, secureTokenStorage }: any = {}) {
  if (envOverride) {
    return false
  }

  return token?.encoding === 'plain' && secureTokenStorage === false
}

// JOYBOT: Joyfillia's plugin door key (<data folder>/joybot/plugins/.door-key) is for the main process's plugin box
// alone: with it the renderer, or a runtime plugin, could speak as any plugin (brief 112, review 116). Windows opens
// the same file under a trailing dot or space and as its `::$DATA` stream, so those spellings are its name too, and so
// is the temp file a new key is written through. The read doors (below) and the doors that change a file (fs-ipc.ts)
// share this one rule.
const DOOR_KEY_BLOCKED = "Joyfillia's plugin door key is blocked."

function isDoorKeyName(name) {
  const basename = path.basename(String(name || '').replace(/\\/g, '/')).toLowerCase()

  return /^\.door-key(?:\.[0-9a-f]{32})?$/.test(basename.replace(/:.*$/, '').replace(/[. ]+$/, ''))
}

// JOYBOT: the kinds of file that start a program when the system opens them (brief 261, from brief 259 part 5). A
// local path handed to `hermes:openExternal` is opened at the app's own level, so a script a command at Low wrote in
// a Workspace, opened at a driven window's request, would run above Low. The list: Windows' default PATHEXT; the
// attachment types Windows' own mail client blocks outright as programs, scripts, installers, shortcuts and control
// panel items; the scripts a shell installed beside Git runs on a double click (`.sh`); and the files that start a
// program on a Mac or a Linux desktop. A shortcut (`.lnk`, `.url`, `.desktop`…) is refused by its own kind, since what
// it starts is decided when it is opened. Added after review 264 (finding 2): the kinds below, each with where it comes
// from. A disk image (`.iso`, `.img`) only mounts a disk and stays off the list.
const PROGRAM_OR_SCRIPT_EXTENSIONS = new Set(
  (
    // Windows: PATHEXT, and the blocked attachment types
    'ade adp app appcontent-ms application appref-ms appx appxbundle asp aspx asx bas bat bgi cab cer chm cmd cnt com ' +
    'cpl crt csh der diagcab exe fxp gadget grp hlp hpj hta htc inf ins isp its jar jnlp js jse ksh library-ms lnk ' +
    'mad maf mag mam maq mar mas mat mau mav maw mcf mda mdb mde mdt mdw mdz msc msh msh1 msh1xml msh2 msh2xml ' +
    'mshxml msi msix msixbundle msp mst msu ops osd pcd pif pl plg prf prg printerexport ps1 ps1xml ps2 ps2xml psc1 ' +
    'psc2 psd1 psdm1 psm1 pst py pyc pyo pyw pyz pyzw reg scf scr sct searchconnector-ms search-ms ' +
    'settingcontent-ms shb shs theme tmp url vb vbe vbp vbs vhd vhdx vsmacros vsw webpnp website ws wsb wsc wsf wsh ' +
    'xbap xll xnk ' +
    // Windows' own programs that act on open: App Installer installs a package, Remote Desktop connects, a theme pack is applied
    'appinstaller rdp themepack deskthemepack ' +
    // Office files that carry code (macros, add-ins, databases)
    'docm dotm xlsm xlam xltm pptm potm ppam ppsm sldm wll accdb accde accda ' +
    // scripts their language runs on open, where it is installed
    'ahk au3 rb rbw tcl lua php ' +
    // shells, and Mac and Linux programs, installers and launchers
    'sh bash zsh fish command tool workflow scpt applescript terminal pkg mpkg dmg desktop appimage run deb rpm'
  ).split(' ')
)

/** Whether a path names a program or a script by its extension, read the way Windows reads a name: in any case,
 *  without trailing dots and spaces, before a `:stream`. Both the whole name and the name before a colon count. */
function isProgramOrScriptName(name) {
  const basename = path.basename(String(name || '').replace(/\\/g, '/')).toLowerCase()

  return [basename, basename.replace(/:.*$/, '')].some(spelling => {
    const bare = spelling.replace(/[. ]+$/, '')
    const dot = bare.lastIndexOf('.')

    // JOYBOT: `>= 0`, so a file named only by its kind (`.bat`) is judged too: Windows runs it (review 264, finding 1).
    return dot >= 0 && PROGRAM_OR_SCRIPT_EXTENSIONS.has(bare.slice(dot + 1))
  })
}

// JOYBOT: a path on a Windows share (`\\server\share\…`, or `//server/…`); the check never follows one (brief 261).
const WINDOWS_SHARE_RE = /^[\\/]{2}[^\\/]/
interface RefusesToOpenOptions {
  platform?: NodeJS.Platform
  fs?: {
    lstatSync: (p: string) => { isSymbolicLink: () => boolean }
    realpathSync: { native: (p: string) => string }
    /** Asked only when a followed path names a listed kind: is it a folder? Left out, it is taken as a file. */
    statSync?: (p: string) => { isDirectory: () => boolean }
  }
}

/** JOYBOT: what the opener may do with a path (brief 262): `open` it with its program, `show` it in the file manager
 *  (the folder that holds it opens, with it selected; nothing is started), or `refuse`. */
type OpenVerdict = 'open' | 'refuse' | 'show'

/** JOYBOT: the one answer to "would opening this run something" (briefs 261 and 262), for `raw`, a local path or a
 *  `file:` address handed to the opener.
 *  - A path the rules cannot read is refused (review 265, finding 2), a device or long-path prefix among them.
 *  - A name that names a program or a script, as written or as resolved by the path rules alone, is refused.
 *  - Any other path on a Windows share is shown, never opened and never followed: following it waits on the network,
 *    and its long name, which picks the program, cannot be asked without it (review 265, finding 1).
 *  - A local path is followed to its real file (through a link or a junction, and from a short name to the long
 *    one). A real program or script is refused; a real folder named like one (`node.js`) is shown: opened by its
 *    name, it could be swapped for a script of that name between this check and the open.
 *  - When it cannot be followed, a link at its end is refused (it leads nowhere, or loops). Any other failure (not
 *    there, no access, an error of the disk) goes on to the opener, judged by its name, as before. */
function openVerdict(raw: string, options: RefusesToOpenOptions = {}): OpenVerdict {
  const platform = options.platform ?? process.platform
  const fsImpl = options.fs ?? fs
  let resolved: string

  try {
    resolved = resolveRequestedPathForIpc(raw, { purpose: 'Open external file' })
  } catch {
    return 'refuse'
  }

  const named = isProgramOrScriptName(raw) || isProgramOrScriptName(resolved)

  if (platform === 'win32' && (WINDOWS_SHARE_RE.test(raw) || WINDOWS_SHARE_RE.test(resolved))) {
    return named ? 'refuse' : 'show'
  }

  let real: string

  try {
    real = fsImpl.realpathSync.native(resolved)
  } catch {
    try {
      if (fsImpl.lstatSync(resolved).isSymbolicLink()) {
        return 'refuse'
      }
    } catch {
      // Not there, or not readable: judged by its name below.
    }

    return named ? 'refuse' : 'open'
  }

  if (!named && !isProgramOrScriptName(real)) {
    return 'open'
  }

  try {
    return fsImpl.statSync?.(real).isDirectory() ? 'show' : 'refuse'
  } catch {
    return 'refuse'
  }
}

/** Whether `raw` must be refused outright by the opener (brief 261): `openVerdict` says refuse. A path to show in
 *  its folder is not refused here; the opener shows it (`openOrShow`, external-open.ts). */
function refusesToOpen(raw: string, options: RefusesToOpenOptions = {}): boolean {
  return openVerdict(raw, options) === 'refuse'
}

function sensitiveFileBlockReason(filePath) {
  const normalized = String(filePath || '')
    .replace(/\\/g, '/')
    .toLowerCase()

  const basename = path.basename(normalized)
  const ext = path.extname(basename)

  if (!basename) {
    return null
  }

  if (normalized.includes('/.ssh/')) {
    return 'SSH key/config files are blocked.'
  }

  if (normalized.includes('/.gnupg/')) {
    return 'GPG key material is blocked.'
  }

  if (normalized.endsWith('/.aws/credentials')) {
    return 'AWS credential files are blocked.'
  }

  if (basename === '.env') {
    return '.env files are blocked because they commonly contain secrets.'
  }

  if (basename.startsWith('.env.')) {
    const suffix = basename.slice('.env.'.length)

    if (!SAFE_ENV_SUFFIXES.has(suffix)) {
      return `${basename} is blocked because it appears to contain environment secrets.`
    }
  }

  if (/^id_(rsa|dsa|ecdsa|ed25519)(?:\..+)?$/.test(basename) && !basename.endsWith('.pub')) {
    return 'SSH private key files are blocked.'
  }

  if (SENSITIVE_EXTENSIONS.has(ext)) {
    return `${ext} key/certificate files are blocked.`
  }

  if (basename === '.npmrc' || basename === '.netrc' || basename === '.pypirc') {
    return `${basename} is blocked because it may include auth credentials.`
  }

  // JOYBOT: the plugin door key (isDoorKeyName); a short 8.3 name or a link is caught when the real path is checked
  // again (resolveReadableFileForIpc).
  if (isDoorKeyName(basename)) {
    return DOOR_KEY_BLOCKED
  }

  return null
}

function ipcPathError(code: any, message: string): Error & { code: any } {
  const error = new Error(message) as Error & { code: any }

  ;(error as any).code = code

  return error
}

function rejectUnsafePathSyntax(filePath, purpose = 'File read') {
  if (typeof filePath !== 'string') {
    throw ipcPathError('invalid-path', `${purpose} failed: file path is required.`)
  }

  const raw = filePath.trim()

  if (!raw) {
    throw ipcPathError('invalid-path', `${purpose} failed: file path is required.`)
  }

  if (raw.includes('\0')) {
    throw ipcPathError('invalid-path', `${purpose} failed: file path is invalid.`)
  }

  const normalized = raw.replace(/\\/g, '/').toLowerCase()

  if (
    normalized.startsWith('//?/') ||
    normalized.startsWith('//./') ||
    normalized.startsWith('globalroot/device/') ||
    normalized.includes('/globalroot/device/')
  ) {
    throw ipcPathError('device-path', `${purpose} blocked: Windows device paths are not allowed.`)
  }

  return raw
}

/**
 * Stat a resolved path before handing an `open` to the OS. The OS gives the
 * miss and the unclaimable file the SAME answer (macOS LaunchServices returns
 * `kLSApplicationNotFoundErr` for a non-existent path, so a deleted file is
 * reported as "No application found to open URL"; Electron's `shell.openPath`
 * resolves with an error for a miss and the caller then "reveals in folder" a
 * folder that isn't there). Only ENOENT/ENOTDIR count as missing — a path that
 * stats-fails for any other reason (EACCES on an existing file, root-owned
 * trees) must still reach the OS, so a stat failure here never fabricates a
 * miss.
 */
function assertExistingPathForOpen(resolvedPath: string, purpose = 'Open file') {
  try {
    fs.statSync(resolvedPath)
  } catch (error) {
    const code = error && typeof error === 'object' && 'code' in error ? (error as { code?: string }).code : undefined

    if (code === 'ENOENT' || code === 'ENOTDIR') {
      throw ipcPathError(
        'missing-file',
        `${purpose} failed: the file does not exist — it may have been deleted or moved, or it lives on another machine.`
      )
    }

    throw error
  }
}

function resolveRequestedPathForIpc(filePath, options: { purpose?: string; baseDir?: fs.PathOrFileDescriptor } = {}) {
  const purpose = String(options.purpose || 'File read')
  let raw = rejectUnsafePathSyntax(filePath, purpose)

  // Gateway-reported cwds (config `terminal.cwd`, remote sessions) routinely
  // arrive as `~/...`. Node's fs has no shell — without expansion the path
  // resolves under process.cwd() and every read "ENOENT"s forever.
  if (raw === '~' || raw.startsWith('~/') || raw.startsWith('~\\')) {
    raw = path.join(os.homedir(), raw.slice(1))
  }

  if (/^file:/i.test(raw)) {
    let resolvedPath

    try {
      const parsed = new URL(raw)

      if (parsed.protocol !== 'file:') {
        throw new Error('not a file URL')
      }

      resolvedPath = fileURLToPath(parsed)
    } catch {
      throw ipcPathError('invalid-path', `${purpose} failed: file URL is invalid.`)
    }

    rejectUnsafePathSyntax(resolvedPath, purpose)

    return path.resolve(resolvedPath)
  }

  const baseInput = typeof options.baseDir === 'string' && options.baseDir.trim() ? options.baseDir : process.cwd()
  const safeBaseInput = rejectUnsafePathSyntax(baseInput, purpose)
  const resolvedBase = path.resolve(safeBaseInput)
  rejectUnsafePathSyntax(resolvedBase, purpose)
  const resolvedPath = path.resolve(resolvedBase, raw)
  rejectUnsafePathSyntax(resolvedPath, purpose)

  return resolvedPath
}

/**
 * Candidate absolute paths to retry when a preview/download target could not
 * be resolved against the agent's working directory. Attachment references
 * stored in chat history are frequently HOME-relative (e.g.
 * "AppData/Local/hermes/attachments/foo.xlsx" on Windows, or
 * ".hermes/attachments/foo.xlsx" elsewhere) rather than relative to cwd
 * (#115609). Pure and DI-testable: takes `home`/`hermesHome` as arguments
 * instead of reaching for `app.getPath('home')` / a module-level constant.
 * Returns an empty array for absolute paths, `file:` URLs, and empty input —
 * those already had their one real resolution attempt upstream.
 */
function homeRelativeAttachmentCandidates(raw, home, hermesHome) {
  const trimmed = String(raw || '').trim()

  if (!trimmed || /^file:/i.test(trimmed) || path.isAbsolute(trimmed)) {
    return []
  }

  const normalized = trimmed.replace(/\\/g, '/')

  return [path.join(home, normalized), path.join(hermesHome, 'attachments', path.basename(normalized))]
}

async function statForIpc(fsImpl: { promises: { stat: typeof fs.promises.stat } }, resolvedPath, purpose, typeLabel) {
  try {
    return await fsImpl.promises.stat(resolvedPath)
  } catch (error) {
    const code = error && typeof error === 'object' ? error.code : ''

    if (code === 'ENOENT' || code === 'ENOTDIR') {
      throw ipcPathError(code || 'ENOENT', `${purpose} failed: ${typeLabel} does not exist.`)
    }

    throw ipcPathError(
      code || 'read-error',
      `${purpose} failed: ${error instanceof Error ? error.message : String(error)}`
    )
  }
}

async function realpathForIpc(fsImpl, resolvedPath, purpose) {
  if (typeof fsImpl.promises.realpath !== 'function') {
    return resolvedPath
  }

  try {
    const realPath = await fsImpl.promises.realpath(resolvedPath)
    rejectUnsafePathSyntax(realPath, purpose)

    return realPath
  } catch (error) {
    const code = error && typeof error === 'object' ? error.code : ''
    throw ipcPathError(
      code || 'read-error',
      `${purpose} failed: ${error instanceof Error ? error.message : String(error)}`
    )
  }
}

function rejectSensitiveFilePath(filePath, purpose) {
  const blockReason = sensitiveFileBlockReason(filePath)

  if (blockReason) {
    throw ipcPathError('sensitive-file', `${purpose} blocked for sensitive file: ${blockReason}`)
  }
}

async function resolveDirectoryForIpc(
  dirPath,
  options: {
    purpose?: string
    baseDir?: fs.PathOrFileDescriptor
    fs?: { promises: { stat: typeof fs.promises.stat } }
  } = {}
) {
  const purpose = String(options.purpose || 'Directory read')
  const fsImpl = options.fs || fs
  const resolvedPath = resolveRequestedPathForIpc(dirPath, { baseDir: options.baseDir, purpose })
  const stat = await statForIpc(fsImpl, resolvedPath, purpose, 'directory')

  if (!stat.isDirectory()) {
    throw ipcPathError('ENOTDIR', `${purpose} failed: path is not a directory.`)
  }

  const realPath = await realpathForIpc(fsImpl, resolvedPath, purpose)

  return { realPath, resolvedPath, stat }
}

async function resolveReadableFileForIpc(
  filePath,
  options: {
    purpose?: string
    baseDir?: fs.PathOrFileDescriptor
    fs?: typeof fs
    blockSensitive?: boolean
    maxBytes?: number
  } = {}
) {
  const purpose = String(options.purpose || 'File read')
  const fsImpl = options.fs || fs
  const resolvedPath = resolveRequestedPathForIpc(filePath, { baseDir: options.baseDir, purpose })

  if (options.blockSensitive !== false) {
    rejectSensitiveFilePath(resolvedPath, purpose)
  }

  const stat = await statForIpc(fsImpl, resolvedPath, purpose, 'file')

  if (stat.isDirectory()) {
    throw ipcPathError('EISDIR', `${purpose} failed: path points to a directory.`)
  }

  if (!stat.isFile()) {
    throw ipcPathError('EINVAL', `${purpose} failed: only regular files can be read.`)
  }

  const realPath = await realpathForIpc(fsImpl, resolvedPath, purpose)

  if (options.blockSensitive !== false) {
    rejectSensitiveFilePath(realPath, purpose)
  }

  const maxBytes = Number.isFinite(options.maxBytes) && Number(options.maxBytes) > 0 ? Number(options.maxBytes) : null

  if (maxBytes && stat.size > maxBytes) {
    throw ipcPathError('EFBIG', `${purpose} failed: file is too large (${stat.size} bytes; limit ${maxBytes} bytes).`)
  }

  try {
    await fsImpl.promises.access(resolvedPath, fs.constants.R_OK)
  } catch {
    throw ipcPathError('EACCES', `${purpose} failed: file is not readable.`)
  }

  return { realPath, resolvedPath, stat }
}

async function readFileDataUrlForIpc(
  filePath,
  options: {
    purpose?: string
    baseDir?: fs.PathOrFileDescriptor
    fs?: typeof fs
    blockSensitive?: boolean
    maxBytes?: number
    mimeType: string
  }
): Promise<string> {
  const fsImpl = options.fs || fs
  const { resolvedPath } = await resolveReadableFileForIpc(filePath, options)
  const data = await fsImpl.promises.readFile(resolvedPath)

  return `data:${options.mimeType};base64,${data.toString('base64')}`
}

/** True when a read failed because the file (or its parent) is not on disk.
 *  Preview reads routinely race a file's lifecycle — a restored preview tab or
 *  a transcript reference can point at something that was deleted, moved, or
 *  lived in a cleared /tmp. Those are expected outcomes, not crashes: IPC
 *  handlers should answer them with a structured error result instead of
 *  rejecting (Electron logs every rejected handler as a stack trace even when
 *  the renderer handles the rejection gracefully). Everything else still
 *  throws as before. */
function isMissingFileError(error: unknown): boolean {
  if (!error || typeof error !== 'object') {
    return false
  }

  const code = (error as { code?: unknown }).code

  return code === 'ENOENT' || code === 'ENOTDIR'
}

/** The structured "file is not on disk" IPC answer built from a caught read
 *  error. Shared by every handler that converts expected absence into data
 *  (preview text/image reads, attachment reads, file watches) so all of them
 *  answer with the same shape. */
function missingFileResult(requestedPath: unknown, error: unknown) {
  return {
    ok: false as const,
    error: (error as NodeJS.ErrnoException).code || 'ENOENT',
    message: error instanceof Error ? error.message : 'File does not exist.',
    path: String(requestedPath ?? '')
  }
}

export {
  assertExistingPathForOpen,
  ATTACHMENT_UPLOAD_DEFAULT_MAX_BYTES,
  clampDataUrlReadMaxMb,
  DATA_URL_READ_DEFAULT_MAX_MB,
  DATA_URL_READ_MAX_MAX_MB,
  DATA_URL_READ_MIN_MAX_MB,
  dataUrlReadMaxBytesFromMb,
  DEFAULT_FETCH_TIMEOUT_MS,
  DOOR_KEY_BLOCKED,
  enableBasicPasswordStoreEncryption,
  encryptDesktopSecret,
  homeRelativeAttachmentCandidates,
  isDoorKeyName,
  isMissingFileError,
  isProgramOrScriptName,
  missingFileResult,
  openVerdict,
  type OpenVerdict,
  readFileDataUrlForIpc,
  refusesToOpen,
  rejectUnsafePathSyntax,
  resolveDirectoryForIpc,
  resolvePersistedRemoteToken,
  resolveReadableFileForIpc,
  resolveRemoteTokenPlainText,
  resolveRequestedPathForIpc,
  resolveTimeoutMs,
  SAFE_STORAGE_ENCODING,
  SECRET_FILE_MODE,
  sensitiveFileBlockReason,
  TEXT_PREVIEW_SOURCE_MAX_BYTES,
  tightenSecretFileMode,
  writeSecretFileAtomic
}
