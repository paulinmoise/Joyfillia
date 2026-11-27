import { spawn } from 'node:child_process'
import path from 'node:path'

import { hiddenWindowsChildOptions } from './windows-child-options'

// JOYBOT: brief 254. The key of the door between the app and its local engine (briefs 250 and 253). Above Medium the
// engine cannot read the app's Windows level, so its door (the add-on's `_below_medium`) refuses the app unless the
// call carries the key the running engine made. The engine keeps it in the Vault's own folder and names its id on
// the refusal; this module, in the main process only, reads it through the add-on's helper (`door.py`, run with the
// engine's own Python, `-I`, in the engine clients' closed folder, with the least environment, the id and the port on
// its standard input, its answer on a private pipe), holds it for that engine's loopback address and port, and adds
// it to calls and sockets (`http://`, `ws://`) to that address and port only. It never goes to the renderer, a remote
// engine, another address or port, or the main socket `/api/ws` (served in front of the door, `gateway/run_api.py`),
// judged on the path as written and at each depth of decoding, and it is taken off any other request, a redirect's
// next hop included. A call refused by the door is repeated once after the key is read (the door refuses before any
// route runs); a second refusal is the call's own failure, with the words it has today. Nothing here logs or shows
// the key.

export const DOOR_HEADER = 'X-Joyfillia-Door'
const DOOR_ID_HEADER = 'x-joyfillia-door-id'
const DOOR_REASON_HEADER = 'x-joyfillia-door-reason'
const DOOR_SENTENCE = "Joyfillia's own settings can be changed only from the app."
const DOOR_ID = /^[0-9a-f]{16}$/
const DOOR_KEY = /^[0-9a-f]{64}$/
const HELPER_TIMEOUT_MS = 15_000
const LONGEST_ANSWER = 4096

/** Reads the key `id` names for the engine listening on `port`; null when the helper gives none. */
export type DoorKeyReader = (id: string, port: number) => Promise<string | null>

interface Held { key: string; id: string }

const held = new Map<string, Held>()
const reading = new Map<string, Promise<boolean>>()
let reader: DoorKeyReader | undefined
let log: (line: string) => void = () => undefined

export function configureDoorKeys(options: { read: DoorKeyReader; log?: (line: string) => void }): void {
  reader = options.read
  log = options.log ?? log
}

/** For tests: forget every key and the reader. */
export function resetDoorKeys(): void {
  held.clear()
  reading.clear()
  reader = undefined
  log = () => undefined
}

function originOf(url: string): URL | null {
  try {
    return new URL(url)
  } catch {
    return null
  }
}

/** Which engine a call or socket goes to: its loopback address and port, the same for `http://` and `ws://` (the
 *  local engine speaks neither `https` nor `wss`); null for anything else. */
function engineOf(parsed: URL): string | null {
  if (!['http:', 'ws:'].includes(parsed.protocol) || !['127.0.0.1', '[::1]'].includes(parsed.hostname) || !parsed.port) {
    return null
  }

  return `${parsed.hostname}:${parsed.port}`
}

/** One round of the engine's own decoding (its server's `unquote`): each run of `%XX` read as UTF-8, a sequence that is
 *  not UTF-8 replaced by U+FFFD; a `%` not followed by two hex signs stays as it is. Never fails. */
function decodeOnce(path: string): string {
  return path.replace(/(?:%[0-9a-fA-F]{2})+/g, run => new TextDecoder().decode(Uint8Array.from(run.slice(1).split('%'), hex => parseInt(hex, 16))))
}

/** Whether `path`, as it stands, is the main socket's: slashes doubled or backwards, dot segments, any case. */
function isMainPath(path: string): boolean {
  const flat = path.replace(/\\/g, '/').replace(/\/{2,}/g, '/').toLowerCase()
  let resolved: string

  try {
    resolved = new URL(flat.startsWith('/') ? flat : `/${flat}`, 'http://engine').pathname
  } catch {
    return true // a relative path with a base cannot fail to parse; were it to, the key is kept back
  }

  resolved = resolved.replace(/\/{2,}/g, '/').replace(/\/+$/, '')

  return resolved === '/api/ws' || resolved.startsWith('/api/ws/')
}

/** Whether `pathname` reaches the main socket, `/api/ws`: as written or at any of four rounds of decoding (the engine
 *  decodes once). A path that only holds a percent sign, a name like `50% off`, is not it and carries the key. */
function mainSocket(pathname: string): boolean {
  let path = pathname

  for (let round = 0; round < 4; round++) {
    if (isMainPath(path)) {return true}
    const decoded = decodeOnce(path)

    if (decoded === path) {return false}
    path = decoded
  }

  return isMainPath(path)
}

/** The door's header for `url`: the key held for its engine (`engineOf`), never for the main socket; else nothing. */
export function doorHeaderFor(url: string): Record<string, string> {
  const parsed = originOf(url)
  const engine = parsed && engineOf(parsed)
  const kept = engine && held.get(engine)

  if (!parsed || !kept || mainSocket(parsed.pathname)) {return {}}

  return { [DOOR_HEADER]: kept.key }
}

/** `headers` with every copy of the door's header taken out and the key added only where it belongs (`doorHeaderFor`):
 *  for the network process's request hook, where a redirect's next hop arrives with the headers of the last. Null
 *  when nothing changes. */
export function withDoorHeader(url: string, headers: Record<string, string> | undefined): Record<string, string> | null {
  const out: Record<string, string> = {}
  let changed = false

  for (const [name, value] of Object.entries(headers || {})) {
    if (name.toLowerCase() === DOOR_HEADER.toLowerCase()) {changed = true} else {out[name] = value}
  }

  const added = doorHeaderFor(url)

  if (Object.keys(added).length) {
    Object.assign(out, added)
    changed = true
  }

  return changed ? out : null
}

/** The network process's request hook for the app's own window (main.ts): the door's header put right first
 *  (`withDoorHeader`), then a native dial's own headers (`native`), else the remote engines' (`remote`), which answer
 *  nothing for a local engine: then the headers the door left are the ones sent. */
export function sendWithDoorHeader<D extends { url: string; requestHeaders?: Record<string, string> }>(
  details: D,
  callback: (answer: { requestHeaders?: Record<string, string> }) => void,
  next: {
    native: (seen: D) => Record<string, string> | null
    remote: (seen: D, callback: (answer: { requestHeaders?: Record<string, string> }) => void) => void
  }
): void {
  const door = withDoorHeader(details.url, details.requestHeaders)
  const seen = door ? { ...details, requestHeaders: door } : details
  const nativeHeaders = next.native(seen)

  if (nativeHeaders) {
    callback({ requestHeaders: nativeHeaders })

    return
  }

  next.remote(seen, door ? answer => callback(answer.requestHeaders ? answer : { requestHeaders: door }) : callback)
}

/** The id the door's own refusal names: a 403 with the door's sentence and an id of 16 hex signs; else null. The
 *  reason a refusal names instead (the engine keeps no key) is written to the app's log, in its one word. */
export function doorRefusalId(statusCode: number | undefined, headers: Record<string, unknown>, body: string): string | null {
  if (statusCode !== 403) {return null}
  let detail: unknown

  try {
    detail = (JSON.parse(body) as { detail?: unknown })?.detail
  } catch {
    return null
  }

  if (detail !== DOOR_SENTENCE) {return null}
  const id = headers[DOOR_ID_HEADER]
  const reason = headers[DOOR_REASON_HEADER]

  if (typeof id === 'string' && DOOR_ID.test(id)) {return id}

  if (typeof reason === 'string' && /^[a-z-]{1,20}$/.test(reason)) {log(`[door] the engine refused the app and keeps no key for it (${reason})`)}

  return null
}

/** Read the key the refusal named, once at a time per engine and id. True when a key not held before is held now. */
export function learnDoorKey(url: string, id: string): Promise<boolean> {
  const parsed = originOf(url)

  const engine = parsed && engineOf(parsed)

  if (!engine || !reader || !DOOR_ID.test(id)) {
    return Promise.resolve(false)
  }

  const flight = `${engine}\n${id}`
  const pending = reading.get(flight)

  if (pending) {return pending}
  const read = reader

  const work = (async () => {
    try {
      const key = await read(id, Number(parsed!.port))

      if (!key || !DOOR_KEY.test(key)) {return false}
      const before = held.get(engine)

      if (before?.key === key) {return false}
      held.set(engine, { key, id })

      return true
    } catch {
      return false
    } finally {
      reading.delete(flight)
    }
  })()

  reading.set(flight, work)

  return work
}

/** `attempt` once; when the door refused it naming an id (`error.doorId`), read the key and repeat it once. */
export async function withDoorKey<T>(url: string, local: boolean, attempt: () => Promise<T>): Promise<T> {
  try {
    return await attempt()
  } catch (error) {
    const id = (error as { doorId?: unknown })?.doorId

    if (!local || typeof id !== 'string' || !(await learnDoorKey(url, id))) {throw error}

    return attempt()
  }
}

/** The add-on's helper, run with the engine's own Python: the key for `id` when the engine that kept it is the one
 *  listening on `port`, else null. Its error output is dropped; its answer is read from its own pipe and never logged. */
export function readDoorKeyWithHelper(options: { python: string; dataFolder: string; cwd: string; id: string; port: number }): Promise<string | null> {
  return new Promise(resolve => {
    const script = path.join(options.dataFolder, 'plugins', 'joybot', 'door.py')
    let answer = ''
    let done = false

    const finish = (key: string | null) => {
      if (done) {return}
      done = true
      clearTimeout(timer)
      resolve(key)
    }

    // The least environment that works: Windows' own folder, nothing of the app's.
    const child = spawn(options.python, ['-I', script], hiddenWindowsChildOptions({
      cwd: options.cwd, env: { SystemRoot: process.env.SystemRoot || 'C:\\Windows' }, shell: false, stdio: ['pipe', 'pipe', 'ignore']
    }))

    const timer = setTimeout(() => { child.kill('SIGKILL'); finish(null) }, HELPER_TIMEOUT_MS)
    child.on('error', () => finish(null))
    child.stdout!.setEncoding('utf8')
    child.stdout!.on('data', data => {
      answer += String(data)

      if (answer.length > LONGEST_ANSWER) { child.kill('SIGKILL'); finish(null) }
    })
    child.on('close', () => {
      let key: unknown

      try {
        const reply = JSON.parse(answer.trim().split('\n').pop() || '{}')
        key = reply.key

        if (typeof reply.refused === 'string' && /^[a-z-]{1,20}$/.test(reply.refused)) {log(`[door] the engine's key was not given (${reply.refused})`)}
      } catch {
        key = null
      }

      finish(typeof key === 'string' && DOOR_KEY.test(key) ? key : null)
    })
    child.stdin!.on('error', () => finish(null))
    child.stdin!.end(JSON.stringify({ data_folder: options.dataFolder, id: options.id, port: options.port }) + '\n')
  })
}
