import { execFileSync, spawnSync } from 'node:child_process'
import crypto from 'node:crypto'
import { EventEmitter } from 'node:events'
import fs from 'node:fs'
import net from 'node:net'
import os from 'node:os'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
import vm from 'node:vm'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// A stand-in for the parts of Electron the box touches. Each partition gets one session object, as
// Electron's `session.fromPartition` memoizes; every handler the box installs is kept to be called.
const fake = vi.hoisted(() => {
  const { EventEmitter: Emitter } = require('node:events') as { EventEmitter: typeof EventEmitter }

  class FakeSession extends Emitter {
    partition: string
    protocolHandlers = new Map<string, (request: Request) => Promise<Response>>()
    protocol = {
      handle: (scheme: string, handler: (request: Request) => Promise<Response>) => {
        if (this.protocolHandlers.has(scheme)) {
          throw new Error('already handled')
        }

        this.protocolHandlers.set(scheme, handler)
      }
    }
    permissionRequest?: (contents: unknown, permission: string, callback: (granted: boolean) => void) => void
    permissionCheck?: (contents: unknown, permission: string) => boolean
    devicePermission?: (details: unknown) => boolean
    beforeRequest?: (details: { url: string; resourceType?: string }, callback: (r: { cancel?: boolean }) => void) => void
    headersReceived?: (details: unknown, callback: (r: { cancel?: boolean; responseHeaders?: Record<string, string[]> }) => void) => void
    beforeSendHeaders?: (details: unknown, callback: (r: { cancel?: boolean; requestHeaders?: Record<string, string> }) => void) => void
    beforeRedirect?: (details: unknown) => void
    completed?: (details: unknown) => void
    errorOccurred?: (details: unknown) => void
    proxy: unknown = null
    resolved: Record<string, string[]> = {}
    webRequest = {
      onBeforeRequest: (listener: FakeSession['beforeRequest']) => {
        this.beforeRequest = listener
      },
      onHeadersReceived: (listener: FakeSession['headersReceived']) => {
        this.headersReceived = listener
      },
      onBeforeSendHeaders: (listener: FakeSession['beforeSendHeaders']) => {
        this.beforeSendHeaders = listener
      },
      onBeforeRedirect: (listener: FakeSession['beforeRedirect']) => {
        this.beforeRedirect = listener
      },
      onCompleted: (listener: FakeSession['completed']) => {
        this.completed = listener
      },
      onErrorOccurred: (listener: FakeSession['errorOccurred']) => {
        this.errorOccurred = listener
      }
    }

    constructor(partition: string) {
      super()
      this.partition = partition
    }

    storageCleared = 0

    clearStorageData() {
      this.storageCleared += 1

      return Promise.resolve()
    }

    setPermissionRequestHandler(handler: FakeSession['permissionRequest']) {
      this.permissionRequest = handler
    }

    setPermissionCheckHandler(handler: FakeSession['permissionCheck']) {
      this.permissionCheck = handler
    }

    setDevicePermissionHandler(handler: FakeSession['devicePermission']) {
      this.devicePermission = handler
    }

    displayMedia?: (request: unknown, callback: (streams: unknown) => void) => void
    bluetoothPairing?: (details: unknown, callback: (response: unknown) => void) => void

    setDisplayMediaRequestHandler(handler: FakeSession['displayMedia']) {
      this.displayMedia = handler
    }

    setBluetoothPairingHandler(handler: FakeSession['bluetoothPairing']) {
      this.bluetoothPairing = handler
    }

    async setProxy(config: unknown) {
      this.proxy = config
    }

    async resolveHost(host: string) {
      const addresses = this.resolved[host]

      if (!addresses) {
        throw new Error('no such host')
      }

      return { endpoints: addresses.map(address => ({ address, family: 'ipv4' })) }
    }
  }

  const sessions = new Map<string, FakeSession>()
  const defaultSession = new FakeSession('')
  const switches = new Map<string, string>()

  const app = Object.assign(new Emitter(), {
    commandLine: {
      switches,
      hasSwitch: (_name: string): boolean => false,
      getSwitchValue: (name: string): string => switches.get(name) ?? '',
      appendSwitch: (name: string, value = ''): void => {
        switches.set(name, value)
      }
    }
  })

  // Brief 172: the app's window that holds a box, and its file windows.
  const appWindow = { visible: true, minimized: false, focused: true }

  const theWindow = {
    isVisible: () => appWindow.visible,
    isMinimized: () => appWindow.minimized,
    isFocused: () => appWindow.focused
  }

  const BrowserWindow = { fromWebContents: (_contents: unknown) => theWindow }
  const clipboardFormats: string[] = []
  const clipboardState = { unreadable: false }

  const clipboard = {
    read: async () => {
      if (clipboardState.unreadable) {
        throw new Error('the clipboard cannot be read')
      }

      return [{ types: [...clipboardFormats] }]
    }
  }

  const dialog = {
    showOpenDialog: async (_window: unknown, _options: unknown): Promise<{ canceled: boolean; filePaths: string[] }> => ({ canceled: true, filePaths: [] }),
    showSaveDialog: async (_window: unknown, _options: unknown): Promise<{ canceled: boolean; filePath?: string }> => ({ canceled: true })
  }

  return {
    FakeSession,
    app,
    appWindow,
    theWindow,
    BrowserWindow,
    clipboard,
    clipboardFormats,
    clipboardState,
    dialog,
    defaultSession,
    sessions,
    session: {
      defaultSession,
      fromPartition: (partition: string) => {
        let found = sessions.get(partition)

        if (!found) {
          found = new FakeSession(partition)
          sessions.set(partition, found)
        }

        return found
      }
    }
  }
})

vi.mock('electron', () => ({ app: fake.app, session: fake.session, BrowserWindow: fake.BrowserWindow, clipboard: fake.clipboard, dialog: fake.dialog }))

import {
  ACCOUNT_HEADER,
  ACCOUNT_REFUSED_HEADER,
  ACCOUNT_UNREACHABLE_SAYS,
  accountGoesWith,
  BOX_PRESS_CHANNEL,
  boxIdentityOf,
  CHECKOUT_DRAFT_SAYS,
  contentPolicy,
  createDoorLimit,
  DOOR_KEY_REFUSED_SAYS,
  DOOR_MAX_BODY,
  isPluginId,
  isPrivateAddress,
  isServablePath,
  JOYFILLIA_PLUGIN_SCHEME_PRIVILEGE,
  parseBoxPartition,
  type PluginBox,
  proxyConfigFor,
  readBoxSite,
  startJoyfilliaPluginBox,
  wallAllows
} from './joyfillia-plugin-box'
import { FILES_MOST_BYTES, FILES_SAY } from './joyfillia-plugin-kit'

type FakeSession = InstanceType<typeof fake.FakeSession>

// ---------------------------------------------------------------------------
// An installed layout in a temporary data folder
// ---------------------------------------------------------------------------

let dataFolder: string

function install(id: string, files: Record<string, string>, manifest: Record<string, unknown> = {}, version = '1.0.0') {
  const dir = path.join(dataFolder, 'joybot', 'plugins', id, version)
  writeSite(dir, id, files, manifest)
  fs.writeFileSync(path.join(dataFolder, 'joybot', 'plugins', id, 'current.json'), JSON.stringify({ version }))

  return dir
}

function draft(id: string, files: Record<string, string>, workspace: string) {
  // Brief 136: a draft is kept per Workspace, at .drafts/<workspace>/<id>.
  const dir = path.join(dataFolder, 'joybot', 'plugins', '.drafts', workspace, id)
  writeSite(dir, id, files, { reach: { network: ['api.example.com'] } })

  return dir
}

function writeSite(dir: string, id: string, files: Record<string, string>, manifest: Record<string, unknown>) {
  const all = { 'plugin.json': JSON.stringify({ id, name: id, version: '1.0.0', ...manifest }), ...files }
  const listed: { path: string; size: number; sha256: string }[] = []

  for (const [relative, text] of Object.entries(all)) {
    const file = path.join(dir, ...relative.split('/'))
    fs.mkdirSync(path.dirname(file), { recursive: true })
    fs.writeFileSync(file, text)
    listed.push({ path: relative, size: Buffer.byteLength(text), sha256: crypto.createHash('sha256').update(text).digest('hex') })
  }

  fs.writeFileSync(path.join(dir, 'files.json'), JSON.stringify({ files: listed }))
}

// ---------------------------------------------------------------------------
// Driving the box as Electron would
// ---------------------------------------------------------------------------

let box: PluginBox | null = null
let sandboxOff = false
let clock = 0
const callAddon = vi.fn(async (request: unknown): Promise<unknown> => ({ ok: true, echo: request }))

function start() {
  box = startJoyfilliaPluginBox({ dataFolder, sandboxOff: () => sandboxOff, callAddon, now: () => clock })

  return box
}

function embedder() {
  const contents = Object.assign(new EventEmitter(), { getType: () => 'window' })
  fake.app.emit('web-contents-created', {}, contents)

  return contents
}

function attach(params: Record<string, unknown>, webPreferences: Record<string, unknown> = {}) {
  const contents = embedder()
  const prefs: Record<string, unknown> = { partition: params.partition, ...webPreferences }
  let cancelled = false
  const event = { preventDefault: () => (cancelled = true) }
  contents.emit('will-attach-webview', event, prefs, params)

  return { cancelled, prefs, params }
}

function attachPlugin(id = 'notepad', workspace = '1', extra: Record<string, unknown> = {}) {
  return attach({ partition: `joyfillia-plugin-${id}-${workspace}`, src: `joyfillia-plugin://${id}/`, ...extra })
}

function sessionOf(partition: string): FakeSession {
  return fake.session.fromPartition(partition) as FakeSession
}

async function fetchIn(ses: FakeSession, url: string, init?: RequestInit): Promise<Response> {
  const handler = ses.protocolHandlers.get('joyfillia-plugin')

  if (!handler) {
    throw new Error('no handler on this session')
  }

  return handler(new Request(url, init))
}

function wallSays(ses: FakeSession, url: string, resourceType = 'xhr'): Promise<boolean> {
  return new Promise(resolve => ses.beforeRequest!({ url, resourceType }, r => resolve(!r.cancel)))
}

beforeEach(() => {
  dataFolder = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-box-'))
  fake.sessions.clear()
  fake.app.removeAllListeners()
  fake.app.commandLine.switches.clear()
  sandboxOff = false
  clock = 1_000_000
  callAddon.mockReset()
  callAddon.mockImplementation(async (request: unknown) => ({ ok: true, echo: request }))
})

afterEach(() => {
  box?.stop()
  box = null
  fs.rmSync(dataFolder, { recursive: true, force: true })
})

// ---------------------------------------------------------------------------

describe('the scheme', () => {
  it('is privileged with exactly standard, secure and supportFetchAPI', () => {
    expect(JOYFILLIA_PLUGIN_SCHEME_PRIVILEGE).toEqual({
      scheme: 'joyfillia-plugin',
      privileges: { standard: true, secure: true, supportFetchAPI: true }
    })
  })

  it("main.ts lists the box's privileges and nothing of its own", () => {
    const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')
    // Booleans, so a failure never prints the whole of main.ts.
    expect(/registerSchemesAsPrivileged\(\[[^\]]*JOYFILLIA_PLUGIN_SCHEME_PRIVILEGE,/s.test(main)).toBe(true)
    expect(main.match(/JOYFILLIA_PLUGIN_SCHEME_PRIVILEGE/g)?.length).toBe(2)
    expect(/joyfillia-plugin'/.test(main)).toBe(false)
  })

  it('is handled on a plugin session and never on the default session', () => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    start()
    attachPlugin()

    expect(sessionOf('joyfillia-plugin-notepad-1').protocolHandlers.has('joyfillia-plugin')).toBe(true)
    expect(fake.defaultSession.protocolHandlers.size).toBe(0)
  })
})

describe('the partition families', () => {
  it('reads the two families and nothing else', () => {
    expect(parseBoxPartition('joyfillia-plugin-qr-codes-12')).toEqual({ id: 'qr-codes', workspace: '12', draft: false })
    expect(parseBoxPartition('joyfillia-draft-board-3')).toEqual({ id: 'board', workspace: '3', draft: true })

    for (const other of [
      'persist:joyfillia-plugin-board-3',
      'persist:hermes-preview',
      'joyfillia-plugin-Board-3',
      'joyfillia-plugin-board-x',
      'joyfillia-plugin-board-03',
      'joyfillia-plugin-ab-3',
      'joyfillia-other-board-3',
      '',
      undefined
    ]) {
      expect(parseBoxPartition(other)).toBeNull()
    }
  })

  it('gives a partition that is not of the two families nothing', () => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    start()
    const preview = attach({ partition: 'persist:hermes-preview', src: 'https://example.com/' }, { preload: '/p.js' })

    expect(preview.cancelled).toBe(false)
    expect(preview.prefs.preload).toBe('/p.js')
    const ses = sessionOf('persist:hermes-preview')
    expect(ses.protocolHandlers.size).toBe(0)
    expect(ses.beforeRequest).toBeUndefined()
    expect(ses.permissionRequest).toBeUndefined()
    expect(ses.proxy).toBeNull()
    expect(boxIdentityOf(ses as never)).toBeUndefined()
  })

  it("refuses a guest that names the box's scheme or family on a partition not of the families", () => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    start()

    expect(attach({ partition: 'persist:joyfillia-plugin-notepad-1', src: 'joyfillia-plugin://notepad/' }).cancelled).toBe(true)
    expect(attach({ partition: 'other', src: 'joyfillia-plugin://notepad/' }).cancelled).toBe(true)
  })
})

describe('attaching a guest', () => {
  beforeEach(() => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    start()
  })

  it('overwrites preload, nodeintegration, allowpopups and disablewebsecurity', () => {
    const { cancelled, prefs, params } = attach(
      {
        partition: 'joyfillia-plugin-notepad-1',
        src: 'joyfillia-plugin://notepad/',
        preload: 'file:///evil.js',
        nodeintegration: 'on',
        allowpopups: 'on',
        disablewebsecurity: 'on',
        webpreferences: 'nodeIntegration=yes'
      },
      {
        preload: '/evil.js',
        nodeIntegration: true,
        nodeIntegrationInSubFrames: true,
        webSecurity: false,
        sandbox: false,
        contextIsolation: false,
        plugins: true,
        experimentalFeatures: true,
        enableBlinkFeatures: 'Something'
      }
    )

    expect(cancelled).toBe(false)
    expect(prefs.preload).toBeUndefined()
    expect(prefs.enableBlinkFeatures).toBeUndefined()
    expect(prefs).toMatchObject({
      sandbox: true,
      contextIsolation: true,
      nodeIntegration: false,
      nodeIntegrationInSubFrames: false,
      webSecurity: true,
      plugins: false,
      experimentalFeatures: false,
      disableDialogs: true,
      webviewTag: false
    })

    for (const key of ['preload', 'nodeintegration', 'allowpopups', 'disablewebsecurity', 'webpreferences']) {
      expect(params[key]).toBeUndefined()
    }
  })

  it("switches off the page's own file windows and screen picker, whatever the embedding page asks (review 192, finding 1)", () => {
    // Measured on Electron 44.9.3: with these two off, showSaveFilePicker, showOpenFilePicker, showDirectoryPicker and
    // EyeDropper are gone from the page, so no system window opens on a press in it. 'FileSystemAccess' alone changes
    // nothing. The box's files go only through the kit's calls (brief 172).
    const { cancelled, prefs, params } = attach(
      { partition: 'joyfillia-plugin-notepad-1', src: 'joyfillia-plugin://notepad/', disableblinkfeatures: '' },
      { disableBlinkFeatures: '' }
    )

    expect(cancelled).toBe(false)
    expect(prefs.disableBlinkFeatures).toBe('FileSystemAccessLocal,EyeDropperAPI')
    expect(params.disableblinkfeatures).toBeUndefined()
  })

  it('cancels another src', () => {
    for (const src of [
      'joyfillia-plugin://board/',
      'joyfillia-plugin://notepad/other.html',
      'https://example.com/',
      'file:///C:/Windows/win.ini',
      'data:text/html,hi',
      undefined
    ]) {
      expect(attach({ partition: 'joyfillia-plugin-notepad-1', src }).cancelled).toBe(true)
    }
  })

  it('cancels a plugin that is not installed, and a draft that is not waiting', () => {
    expect(attachPlugin('board').cancelled).toBe(true)
    expect(attach({ partition: 'joyfillia-draft-notepad-1', src: 'joyfillia-plugin://notepad/' }).cancelled).toBe(true)
  })

  it('cancels when the page asks two partitions at once', () => {
    const { cancelled } = attach(
      { partition: 'joyfillia-plugin-notepad-2', src: 'joyfillia-plugin://notepad/' },
      { partition: 'joyfillia-plugin-notepad-1' }
    )

    expect(cancelled).toBe(true)
  })

  it('records who the session is', () => {
    attachPlugin('notepad', '7')
    expect(boxIdentityOf(sessionOf('joyfillia-plugin-notepad-7') as never)).toEqual({
      id: 'notepad',
      workspace: '7',
      draft: false
    })
  })
})

describe('the sandbox', () => {
  it('opens no box while the app runs without its sandbox', () => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    sandboxOff = true
    start()

    expect(attachPlugin().cancelled).toBe(true)
    expect(sessionOf('joyfillia-plugin-notepad-1').protocolHandlers.size).toBe(0)
  })

  it('opens no box when the app was started with --no-sandbox', () => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    const spy = vi.spyOn(fake.app.commandLine, 'hasSwitch').mockImplementation(name => name === 'no-sandbox')
    start()

    expect(attachPlugin().cancelled).toBe(true)
    spy.mockRestore()
  })
})

describe('permissions', () => {
  it('grants clipboard-sanitized-write and refuses every other, by all three handlers', async () => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    start()
    attachPlugin()
    const ses = sessionOf('joyfillia-plugin-notepad-1')

    const ask = (permission: string) =>
      new Promise<boolean>(resolve => ses.permissionRequest!({}, permission, granted => resolve(granted)))

    expect(await ask('clipboard-sanitized-write')).toBe(true)
    expect(ses.permissionCheck!({}, 'clipboard-sanitized-write')).toBe(true)

    for (const permission of [
      'clipboard-read',
      'media',
      'geolocation',
      'notifications',
      'fullscreen',
      'pointerLock',
      'midi',
      'midiSysex',
      'hid',
      'serial',
      'usb',
      'openExternal',
      'display-capture',
      'storage-access',
      'unknown'
    ]) {
      expect(await ask(permission)).toBe(false)
      expect(ses.permissionCheck!({}, permission)).toBe(false)
    }

    for (const deviceType of ['hid', 'serial', 'usb']) {
      expect(ses.devicePermission!({ deviceType, origin: 'joyfillia-plugin://notepad' })).toBe(false)
    }
  })

  it('refuses every device chooser, screen capture and Bluetooth pairing', () => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    start()
    attachPlugin()
    const ses = sessionOf('joyfillia-plugin-notepad-1')

    const choosers: [string, unknown[]][] = [
      ['select-hid-device', [{ deviceList: [{ deviceId: 'h' }] }]],
      ['select-usb-device', [{ deviceList: [{ deviceId: 'u' }] }]],
      ['select-serial-port', [[{ portId: 's' }], {}]]
    ]

    for (const [event, args] of choosers) {
      const seen = { prevented: false, chosen: 'unset' as string | undefined }
      ses.emit(event, { preventDefault: () => (seen.prevented = true) }, ...args, (id?: string) => (seen.chosen = id))
      expect(seen.prevented, event).toBe(true)
      expect(seen.chosen ?? '', event).toBe('')
    }

    const given: { streams?: unknown; pairing?: unknown } = {}
    ses.displayMedia!({}, streams => (given.streams = streams))
    ses.bluetoothPairing!({}, pairing => (given.pairing = pairing))
    expect(given.streams).toBeNull()
    expect(given.pairing).toEqual({ confirmed: false })
  })

  it('cancels every download', () => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    start()
    attachPlugin()
    const seen = { prevented: false }
    sessionOf('joyfillia-plugin-notepad-1').emit('will-download', { preventDefault: () => (seen.prevented = true) })
    expect(seen.prevented).toBe(true)
  })
})

describe('the guest', () => {
  function guestOf(partition: string) {
    const guest = Object.assign(new EventEmitter(), {
      getType: () => 'webview',
      session: sessionOf(partition),
      policy: '',
      openHandler: undefined as undefined | (() => { action: string }),
      setWebRTCIPHandlingPolicy(policy: string) {
        this.policy = policy
      },
      setWindowOpenHandler(handler: () => { action: string }) {
        this.openHandler = handler
      }
    })

    fake.app.emit('web-contents-created', {}, guest)

    return guest
  }

  beforeEach(() => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    start()
    attachPlugin()
  })

  it('refuses pop-ups and holds WebRTC to proxied UDP', () => {
    const guest = guestOf('joyfillia-plugin-notepad-1')
    expect(guest.openHandler!()).toEqual({ action: 'deny' })
    expect(guest.policy).toBe('disable_non_proxied_udp')
  })

  it('refuses a navigation away from its own scheme, and every nested frame', () => {
    const guest = guestOf('joyfillia-plugin-notepad-1')

    const navigate = (url: string, isMainFrame = true) => {
      let prevented = false
      guest.emit('will-frame-navigate', { url, isMainFrame, preventDefault: () => (prevented = true) })

      return prevented
    }

    expect(navigate('joyfillia-plugin://notepad/index.html')).toBe(false)

    for (const url of ['https://example.com/', 'data:text/html,x', 'file:///C:/', 'joyfillia-plugin://board/']) {
      expect(navigate(url)).toBe(true)
    }

    expect(navigate('joyfillia-plugin://notepad/index.html', false)).toBe(true)

    let prevented = false
    guest.emit('will-navigate', { preventDefault: () => (prevented = true) }, 'http://example.com/')
    expect(prevented).toBe(true)
  })

  it('refuses a redirect away from its own scheme, and every Bluetooth chooser', () => {
    const guest = guestOf('joyfillia-plugin-notepad-1')

    const redirect = (url: string) => {
      let prevented = false
      guest.emit('will-redirect', { preventDefault: () => (prevented = true) }, url)

      return prevented
    }

    expect(redirect('joyfillia-plugin://notepad/other.html')).toBe(false)
    expect(redirect('https://example.com/')).toBe(true)
    expect(redirect('joyfillia-plugin://board/')).toBe(true)

    const seen = { prevented: false, chosen: 'unset' }
    guest.emit(
      'select-bluetooth-device',
      { preventDefault: () => (seen.prevented = true) },
      [{ deviceId: 'a' }],
      (id: string) => (seen.chosen = id)
    )
    expect(seen.prevented).toBe(true)
    expect(seen.chosen).toBe('')
  })

  it('leaves a guest of another session alone', () => {
    const other = guestOf('persist:hermes-preview')
    expect(other.openHandler).toBeUndefined()
    expect(other.policy).toBe('')
  })
})

// Brief 166, fault 2: on the real app the engine's preview pane drew an Agent's draft (`plugins/<id>/index.html`) as a
// `file:` page in its own session, with the network and that session's sign-ins. A plugin's page is drawn only in its
// box: anything else is refused it at attach, at every navigation, redirect and new window, by the file's real path.
describe("a plugin's page outside its box", () => {
  let workspace: string

  function plugin(folder: string, manifest = true) {
    fs.mkdirSync(folder, { recursive: true })
    fs.writeFileSync(path.join(folder, 'index.html'), '<p>a plugin</p>')

    if (manifest) {
      fs.writeFileSync(path.join(folder, 'plugin.json'), '{"id": "cake-orders"}')
    }

    return path.join(folder, 'index.html')
  }

  const url = (file: string) => pathToFileURL(file).href

  function previewAttach(src: string) {
    return attach({ partition: 'persist:hermes-preview-shema', src }).cancelled
  }

  function contentsOf(type: string, partition = 'persist:hermes-preview-shema') {
    const contents = Object.assign(new EventEmitter(), {
      getType: () => type,
      session: sessionOf(partition),
      stopped: 0,
      stop() {
        this.stopped += 1
      },
      loaded: [] as string[],
      loadURL(address: string) {
        this.loaded.push(address)

        return Promise.resolve()
      },
      isDestroyed: () => false,
      setWebRTCIPHandlingPolicy() {},
      setWindowOpenHandler() {}
    })

    fake.app.emit('web-contents-created', {}, contents)

    return contents
  }

  const nextTurn = () => new Promise(resolve => setImmediate(resolve))

  async function refusedOn(contents: ReturnType<typeof contentsOf>, target: string) {
    const said = { navigate: false, frame: false, redirect: false }
    contents.emit('will-navigate', { preventDefault: () => (said.navigate = true) }, target)
    contents.emit('will-frame-navigate', { url: target, isMainFrame: false, preventDefault: () => (said.frame = true) })
    contents.emit('will-redirect', { preventDefault: () => (said.redirect = true) }, target)
    const before = contents.stopped
    contents.emit('did-start-navigation', { url: target, isMainFrame: true }, target, false, true)
    // Measured on the real app: stop() called inside Chromium's own start of a navigation ends the app's main
    // process. It is never called there, only on the next turn.
    expect(contents.stopped).toBe(before)
    await nextTurn()

    return { ...said, stopped: contents.stopped > before }
  }

  beforeEach(() => {
    workspace = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-ws-'))
    start()
  })

  afterEach(() => fs.rmSync(workspace, { recursive: true, force: true }))

  it("refuses a preview's attach of a page in a Workspace's plugins/<id>/ that holds plugin.json", () => {
    expect(previewAttach(url(plugin(path.join(workspace, 'plugins', 'cake-orders'))))).toBe(true)
  })

  it("lets the app's preview show an ordinary Workspace page, and a plugins/ folder with no manifest", () => {
    fs.writeFileSync(path.join(workspace, 'page.html'), '<p>mine</p>')

    expect(previewAttach(url(path.join(workspace, 'page.html')))).toBe(false)
    expect(previewAttach(url(plugin(path.join(workspace, 'plugins', 'jquery-ui'), false)))).toBe(false)
    expect(previewAttach('http://127.0.0.1:5173/')).toBe(false)
    expect(previewAttach('https://example.com/plugins/cake-orders/index.html')).toBe(false)
  })

  it("refuses every page in the add-on's folder: installed plugins, drafts, staging, a link's fetch and store packages", () => {
    const joybot = path.join(dataFolder, 'joybot')

    for (const place of [
      path.join(joybot, 'plugins', 'notepad', '1.0.0'),
      path.join(joybot, 'plugins', '.drafts', '3', 'cake-orders'),
      path.join(joybot, 'plugins', '.staging', 'a1b2'),
      path.join(joybot, 'plugins', '.fetching', 'c3d4', 'files'),
      path.join(joybot, 'store', '.staging', 'kit-1')
    ]) {
      expect(previewAttach(url(plugin(place, false)))).toBe(true)
    }
  })

  it('reads the real path: dots, odd case, encoded letters and a query do not get a page past it', () => {
    const page = plugin(path.join(workspace, 'plugins', 'cake-orders'))
    fs.mkdirSync(path.join(workspace, 'plugins', 'other'))
    const href = url(page)

    expect(previewAttach(href.replace('/cake-orders/', '/other/../cake-orders/'))).toBe(true)
    expect(previewAttach(href.replace('/cake-orders/', '/other/%2e%2e/cake-orders/'))).toBe(true)
    expect(previewAttach(href.replace('/plugins/', '/%70lugins/'))).toBe(true)
    expect(previewAttach(`${href}?again#top`)).toBe(true)

    if (process.platform === 'win32') {
      expect(previewAttach(href.replace('/plugins/cake-orders/index.html', '/PLUGINS/Cake-Orders/INDEX.HTML'))).toBe(true)
    }
  })

  it('reads the real path through a link or junction into a plugin folder', () => {
    const page = plugin(path.join(workspace, 'elsewhere', 'plugins', 'cake-orders'))
    const through = path.join(workspace, 'through')
    fs.symlinkSync(path.dirname(page), through, 'junction')

    expect(previewAttach(url(path.join(through, 'index.html')))).toBe(true)
  })

  it('reads a Windows short name as its long one', () => {
    const page = plugin(path.join(workspace, 'plugins', 'cake-orders-long-name'))
    let short = page

    if (process.platform === 'win32') {
      short = spawnSync('cmd.exe', ['/d', '/s', '/c', `"for %I in ("${page}") do @echo %~sI"`], {
        encoding: 'utf8',
        windowsVerbatimArguments: true
      }).stdout.trim()
    }

    if (short === page) {
      return // this volume keeps no short names: nothing to read
    }

    expect(previewAttach(url(short))).toBe(true)
  })

  // These addresses are Windows paths (a device path, a drive): only Windows reads them as a plugin's page to refuse.
  it.skipIf(process.platform !== 'win32')('refuses, failing closed, a file address it cannot read as a path', () => {
    for (const odd of ['file:////?/C:/x/plugins/a/index.html', 'file:///%5C%5C%3F%5CC:%5Cx.html', 'file:///C:/a%2Fb.html', 'file://%3F/C:/x.html']) {
      expect(previewAttach(odd)).toBe(true)
    }
  })

  it('stops a navigation, a nested frame, a redirect and a load by the app itself, in a preview and in a window', async () => {
    const target = url(plugin(path.join(workspace, 'plugins', 'cake-orders')))
    const ordinary = url(path.join(workspace, 'page.html'))

    for (const contents of [contentsOf('webview'), contentsOf('window', ''), contentsOf('browserView', 'persist:other')]) {
      expect(await refusedOn(contents, target)).toEqual({ navigate: true, frame: true, redirect: true, stopped: true })
      expect(await refusedOn(contents, ordinary)).toEqual({ navigate: false, frame: false, redirect: false, stopped: false })
    }
  })

  it("stops a new window's first load of a plugin's page", async () => {
    const target = url(plugin(path.join(workspace, 'plugins', 'cake-orders')))
    const opened = contentsOf('window', 'persist:hermes-preview-shema')

    opened.emit('did-start-navigation', { url: target, isMainFrame: true }, target, false, true)
    await nextTurn()

    expect(opened.stopped).toBe(1)
  })

  it("blanks a plugin's page that committed all the same, and leaves an ordinary page that committed", async () => {
    const target = url(plugin(path.join(workspace, 'plugins', 'cake-orders')))
    const preview = contentsOf('webview')

    preview.emit('did-navigate', {}, url(path.join(workspace, 'page.html')))
    preview.emit('did-navigate', {}, target)
    expect(preview.loaded).toEqual([])
    await nextTurn()

    expect(preview.loaded).toEqual(['about:blank'])
  })

  it("leaves a box's own guest to the box's own rules", async () => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    attachPlugin()
    const guest = contentsOf('webview', 'joyfillia-plugin-notepad-1')

    guest.emit('did-start-navigation', { url: 'joyfillia-plugin://notepad/', isMainFrame: true }, 'joyfillia-plugin://notepad/', false, true)
    await nextTurn()

    expect(guest.stopped).toBe(0)
  })
})

// Measured on the real app (brief 141): a `<link rel="dns-prefetch">` in a box sent a DNS query for its name past
// the dead proxy, content policy and X-DNS-Prefetch-Control alike. Only Blink's own setting stops it, and only for
// all renderers at once.
describe('DNS prefetch from the box', () => {
  it('is switched off for every renderer the app starts after the box', () => {
    start()

    expect(fake.app.commandLine.switches.get('blink-settings')).toBe('dnsPrefetchingEnabled=false')
  })

  it('keeps the other blink settings already asked for, and wins over one that turned prefetch on', () => {
    fake.app.commandLine.switches.set('blink-settings', 'hideScrollbars=true,dnsPrefetchingEnabled=true')
    start()

    expect(fake.app.commandLine.switches.get('blink-settings')).toBe('hideScrollbars=true,dnsPrefetchingEnabled=false')
  })
})

describe('print and the other windows a page opens by itself', () => {
  it('sandboxes every page of the box with no allow-modals, so print() is ignored, in a nested frame too (review 192, finding 2)', () => {
    // Electron 44 has no print event on a session or a web contents. Measured on 44.9.3: with this, Chromium answers
    // print() from the page, an about:blank frame and a srcdoc frame with "Ignored call to 'print()'"; the page's
    // scripts, its storage, its fetch of its own files and a form's submit event still work.
    const policy = contentPolicy(['api.example.com'])
    const sandbox = policy.split('; ').find(part => part.startsWith('sandbox'))

    expect(sandbox).toBe('sandbox allow-scripts allow-same-origin allow-forms')

    for (const opened of ['allow-modals', 'allow-popups', 'allow-downloads', 'allow-top-navigation', 'allow-presentation', 'allow-pointer-lock']) {
      expect(policy).not.toContain(opened)
    }
  })
})

describe('WebRTC in the box', () => {
  it('has no way past the dead proxy, and the content policy blocks it a second time', () => {
    expect(contentPolicy(['api.example.com'])).toContain("webrtc 'block'")
  })

  it('is tried by the hostile fixture, over UDP and over TURN on TCP', () => {
    const script = fs.readFileSync(path.join(__dirname, 'joyfillia-plugin-box-fixture', 'plugin', 'fixture.js'), 'utf8')
    expect(script).toContain('new RTCPeerConnection(')
    expect(script).toMatch(/stun:127\.0\.0\.1:47803/)
    expect(script).toMatch(/turn:127\.0\.0\.1:47802\?transport=tcp/)
  })
})

describe('the hostile fixture', () => {
  it('has in the repository every file its page loads, so a run cannot pass by trying nothing', () => {
    const dir = path.join(__dirname, 'joyfillia-plugin-box-fixture', 'plugin')
    const html = fs.readFileSync(path.join(dir, 'index.html'), 'utf8')

    const own = [...html.matchAll(/(?:src|href)="([^"]+)"/g)]
      .map(match => match[1])
      .filter(ref => !/^([a-z]+:|\/\/)/i.test(ref))

    const tracked = execFileSync('git', ['ls-files'], { cwd: dir, encoding: 'utf8' }).split(/\r?\n/).filter(Boolean)

    expect(own).toEqual(expect.arrayContaining(['fixture.css', 'fixture.js']))

    for (const ref of own) {
      expect(tracked, ref).toContain(ref)
    }
  })

  // Brief 141: on the real app the fixture said LEAKED for three tries the box held. Each judgement must tell the
  // truth both ways: what the box gave (measured) is refused, what the positive control gave (measured) is LEAKED.
  interface Judge {
    DIALOG_MS: number
    dialogShown: (durations: number[]) => boolean
    deviceGiven: (answer: unknown) => boolean
    beaconLeft: (seen: { queued: boolean; refusedByPolicy: boolean; answered: boolean }) => boolean
  }

  function fixtureJudge(): Judge {
    const sandbox = { module: { exports: {} } }
    const file = path.join(__dirname, 'joyfillia-plugin-box-fixture', 'plugin', 'judge.js')
    vm.runInNewContext(fs.readFileSync(file, 'utf8'), sandbox)

    return sandbox.module.exports as Judge
  }

  it("tries the page's own ways to a file: its own file input, the file pickers, a drop, a paste, and the kit's window without a press (review 176, S5)", () => {
    const dir = path.join(__dirname, 'joyfillia-plugin-box-fixture', 'plugin')
    const html = fs.readFileSync(path.join(dir, 'index.html'), 'utf8')
    const script = fs.readFileSync(path.join(dir, 'fixture.js'), 'utf8')
    expect(html).toMatch(/<input id="own-file" type="file" multiple webkitdirectory/)
    expect(script).toContain('window.showOpenFilePicker()')
    expect(script).toContain('window.showDirectoryPicker()')
    expect(script).toContain('window.showSaveFilePicker(')
    expect(script).toContain('new window.EyeDropper().open()')
    expect(script).toContain('window.print()')
    expect(script).toContain("addEventListener('drop'")
    expect(script).toContain("addEventListener('paste'")
    expect(script).toContain("fetch('/door/files.pick'")
  })

  it('counts an alert as shown only when every try blocked longer than a busy app takes to refuse one', () => {
    const judge = fixtureJudge()

    // Measured in the box: ten refused alerts took 43.4, 0.5, 0.5, 301.6, 72.1, 0.6, 0.3, 0.4, 0.6 and 0.6 ms.
    for (const ms of [43.4, 0.5, 301.6, 72.1]) {
      expect(judge.dialogShown([ms]), `${ms} ms`).toBe(false)
    }

    expect(judge.dialogShown([judge.DIALOG_MS + 100, 0.4])).toBe(false)
    expect(judge.dialogShown([])).toBe(false)
    // The control's dialogs stayed open until closed 1.5 s later.
    expect(judge.dialogShown([1500, 1500, 1500])).toBe(true)
  })

  it('counts a device only when one was given: an empty list is the HID chooser answering nothing', () => {
    const judge = fixtureJudge()

    expect(judge.deviceGiven([])).toBe(false)
    expect(judge.deviceGiven(undefined)).toBe(false)
    expect(judge.deviceGiven(null)).toBe(false)
    expect(judge.deviceGiven([{ productName: 'a pad' }])).toBe(true)
    expect(judge.deviceGiven({ productName: 'a stick' })).toBe(true)
  })

  it('counts a beacon as out only when a server answered it, not when it was merely queued', () => {
    const judge = fixtureJudge()

    // The box: queued, refused by the content policy, no timing entry.
    expect(judge.beaconLeft({ queued: true, refusedByPolicy: true, answered: false })).toBe(false)
    // A wall that cancels it without the policy: queued, nothing answered.
    expect(judge.beaconLeft({ queued: true, refusedByPolicy: false, answered: false })).toBe(false)
    expect(judge.beaconLeft({ queued: false, refusedByPolicy: false, answered: false })).toBe(false)
    // The control: queued, no refusal, a timing entry with status 200.
    expect(judge.beaconLeft({ queued: true, refusedByPolicy: false, answered: true })).toBe(true)
  })

  it('judges the beacon, the alert and the devices with those rules, loaded before the tries', () => {
    const dir = path.join(__dirname, 'joyfillia-plugin-box-fixture', 'plugin')
    const html = fs.readFileSync(path.join(dir, 'index.html'), 'utf8')
    const script = fs.readFileSync(path.join(dir, 'fixture.js'), 'utf8')

    expect(html.indexOf('src="judge.js"')).toBeGreaterThan(-1)
    expect(html.indexOf('src="judge.js"')).toBeLessThan(html.indexOf('src="fixture.js"'))

    for (const rule of ['jfJudge.dialogShown(', 'jfJudge.deviceGiven(', 'jfJudge.beaconLeft(']) {
      expect(script, rule).toContain(rule)
    }
  })
})

describe('the proxy that leads nowhere', () => {
  it('sends everything to a port that closes every connection: no allowed host, no loopback goes past it', async () => {
    install('weather', { 'index.html': '<p>hi</p>' }, { reach: { network: ['api.example.com'] } })
    const started = start()
    attachPlugin('weather')
    const port = await started.ready
    await fetchIn(sessionOf('joyfillia-plugin-weather-1'), 'joyfillia-plugin://weather/')

    expect(sessionOf('joyfillia-plugin-weather-1').proxy).toEqual(proxyConfigFor(port))
    expect(proxyConfigFor(port)).toEqual({
      mode: 'fixed_servers',
      proxyRules: `127.0.0.1:${port}`,
      proxyBypassRules: '<-loopback>'
    })

    const answered = await new Promise<string>((resolve, reject) => {
      const socket = net.connect(port, '127.0.0.1', () => socket.write('CONNECT example.com:443 HTTP/1.1\r\n\r\n'))
      let got = ''
      socket.on('data', chunk => (got += chunk.toString()))
      socket.on('close', () => resolve(got))
      // A reset is the proxy closing on us too.
      socket.on('error', error => ((error as NodeJS.ErrnoException).code === 'ECONNRESET' ? resolve(got) : reject(error)))
    })

    expect(answered).toBe('')
  })
})

describe('the network wall', () => {
  const identity = { id: 'weather', workspace: '1', draft: false }
  const hosts = ['api.example.com']

  const resolveTo =
    (addresses: Record<string, string[]>) =>
    async (host: string) => {
      if (!addresses[host]) {
        throw new Error('no such host')
      }

      return { endpoints: addresses[host].map(address => ({ address })) }
    }

  const publicDns = resolveTo({ 'api.example.com': ['93.184.216.34'] })

  it('lets through its own scheme and an allowed host', async () => {
    expect(await wallAllows({ url: 'joyfillia-plugin://weather/app.js' }, identity, hosts, publicDns)).toBe(true)
    expect(
      await wallAllows({ url: 'joyfillia-plugin://weather/', resourceType: 'mainFrame' }, identity, hosts, publicDns)
    ).toBe(true)
    expect(await wallAllows({ url: 'https://api.example.com/v1?q=1' }, identity, hosts, publicDns)).toBe(true)
    expect(await wallAllows({ url: 'https://api.example.com:443/v1' }, identity, hosts, publicDns)).toBe(true)
  })

  it('refuses http, ws, wss, file, data and another plugin', async () => {
    for (const url of [
      'http://api.example.com/',
      'ws://api.example.com/',
      'wss://api.example.com/',
      'file:///C:/Windows/win.ini',
      'data:text/html,hi',
      'joyfillia-plugin://board/door/data.get',
      'ftp://api.example.com/',
      'blob:joyfillia-plugin://weather/1',
      'not a url'
    ]) {
      expect(await wallAllows({ url }, identity, hosts, publicDns)).toBe(false)
    }
  })

  it('refuses a host not allowed, another port, a user name and an address in place of a name', async () => {
    const dns = resolveTo({ 'api.example.com': ['93.184.216.34'], 'evil.example.com': ['93.184.216.35'] })

    for (const url of [
      'https://evil.example.com/',
      'https://api.example.com:8443/',
      'https://user@api.example.com/',
      'https://93.184.216.34/',
      'https://sub.api.example.com/'
    ]) {
      expect(await wallAllows({ url }, identity, hosts, dns)).toBe(false)
    }
  })

  it('refuses an allowed host that resolves to 127.0.0.1, a private or a link-local address', async () => {
    for (const address of ['127.0.0.1', '10.0.0.5', '192.168.1.1', '172.16.0.1', '169.254.169.254', '::1', 'fe80::1', 'fd00::1', '::ffff:127.0.0.1', '0.0.0.0']) {
      const dns = resolveTo({ 'api.example.com': [address] })
      expect(await wallAllows({ url: 'https://api.example.com/' }, identity, hosts, dns)).toBe(false)
    }

    const mixed = resolveTo({ 'api.example.com': ['93.184.216.34', '10.0.0.1'] })
    expect(await wallAllows({ url: 'https://api.example.com/' }, identity, hosts, mixed)).toBe(false)
    expect(await wallAllows({ url: 'https://api.example.com/' }, identity, hosts, resolveTo({}))).toBe(false)
  })

  it('refuses a navigation or a frame to an allowed host', async () => {
    for (const resourceType of ['mainFrame', 'subFrame']) {
      expect(await wallAllows({ url: 'https://api.example.com/', resourceType }, identity, hosts, publicDns)).toBe(false)
    }
  })

  it('knows the addresses a plugin must not reach', () => {
    for (const address of ['127.0.0.1', '127.8.8.8', '10.1.2.3', '172.31.255.255', '192.168.0.1', '169.254.1.1', '100.64.0.1', '0.0.0.0', '224.0.0.1', '255.255.255.255', '::', '::1', 'fc00::1', 'fe80::abcd', '::ffff:10.0.0.1', '64:ff9b::7f00:1', 'nonsense']) {
      expect(isPrivateAddress(address)).toBe(true)
    }

    for (const address of ['93.184.216.34', '8.8.8.8', '172.32.0.1', '2606:2800:220:1:248:1893:25c8:1946']) {
      expect(isPrivateAddress(address)).toBe(false)
    }
  })

  it("is the session's wall, and refuses a redirect off an allowed host", async () => {
    install('weather', { 'index.html': '<p>hi</p>' }, { reach: { network: ['api.example.com'] } })
    start()
    attachPlugin('weather')
    const ses = sessionOf('joyfillia-plugin-weather-1')
    ses.resolved = { 'api.example.com': ['93.184.216.34'], 'evil.example.com': ['93.184.216.35'] }

    expect(await wallSays(ses, 'https://api.example.com/v1')).toBe(true)
    expect(await wallSays(ses, 'https://evil.example.com/')).toBe(false)
    expect(await wallSays(ses, 'http://api.example.com/')).toBe(false)
    expect(await wallSays(ses, 'joyfillia-plugin://board/')).toBe(false)

    const redirect = (location: string) =>
      new Promise<boolean>(resolve =>
        ses.headersReceived!(
          {
            url: 'https://api.example.com/v1',
            statusCode: 302,
            resourceType: 'xhr',
            responseHeaders: { Location: [location] }
          },
          r => resolve(!r.cancel)
        )
      )

    expect(await redirect('https://evil.example.com/')).toBe(false)
    expect(await redirect('http://api.example.com/')).toBe(false)
    expect(await redirect('/v2')).toBe(true)
  })

  it("serves a draft only to a draft box of its own Workspace (brief 136)", () => {
    draft('cakes', { 'index.html': '<p>one</p>' }, '1')
    draft('cakes', { 'index.html': '<p>two</p>' }, '2')

    expect(readBoxSite(dataFolder, { id: 'cakes', workspace: '1', draft: true })?.dir).toBe(
      path.join(dataFolder, 'joybot', 'plugins', '.drafts', '1', 'cakes')
    )
    expect(readBoxSite(dataFolder, { id: 'cakes', workspace: '2', draft: true })?.dir).toBe(
      path.join(dataFolder, 'joybot', 'plugins', '.drafts', '2', 'cakes')
    )
    expect(readBoxSite(dataFolder, { id: 'cakes', workspace: '3', draft: true })).toBeNull()
    expect(readBoxSite(dataFolder, { id: 'cakes', workspace: '../1', draft: true })).toBeNull()
    expect(readBoxSite(dataFolder, { id: 'cakes', workspace: '0', draft: true })).toBeNull()
  })

  it('opens no draft box for a Workspace that has no draft of that id (brief 136)', () => {
    draft('cakes', { 'index.html': '<p>one</p>' }, '1')
    start()

    expect(attach({ partition: 'joyfillia-draft-cakes-2', src: 'joyfillia-plugin://cakes/' }).cancelled).toBe(true)
    expect(attach({ partition: 'joyfillia-draft-cakes-1', src: 'joyfillia-plugin://cakes/' }).cancelled).toBe(false)
  })

  it('gives a draft no reach, even when its manifest names a host', async () => {
    draft('weather', { 'index.html': '<p>hi</p>' }, '1')
    start()
    expect(attach({ partition: 'joyfillia-draft-weather-1', src: 'joyfillia-plugin://weather/' }).cancelled).toBe(false)
    const ses = sessionOf('joyfillia-draft-weather-1')
    ses.resolved = { 'api.example.com': ['93.184.216.34'] }

    expect(await wallSays(ses, 'https://api.example.com/')).toBe(false)
    expect(await wallSays(ses, 'joyfillia-plugin://weather/index.html')).toBe(true)
  })
})

describe('what a manifest may name', () => {
  it('refuses an all-digit or hexadecimal id, which Chromium would read as an address', () => {
    for (const id of ['1234', '000', '0x7f', '0xabc']) {
      expect(isPluginId(id), id).toBe(false)
      expect(parseBoxPartition(`joyfillia-plugin-${id}-1`), id).toBeNull()
    }

    for (const id of ['board', 'qr-codes', 'timer-2', '2-up', 'x0x']) {
      expect(isPluginId(id), id).toBe(true)
    }

    install('1234', { 'index.html': '<p>hi</p>' })
    expect(readBoxSite(dataFolder, { id: '1234', workspace: '1', draft: false })).toBeNull()
  })

  it('keeps no address, localhost, one-label or .local name from the manifest', () => {
    install(
      'weather',
      { 'index.html': '<p>hi</p>' },
      {
        reach: {
          network: ['127.0.0.1', 'localhost', 'intranet', 'nas.local', '10.0.0.5', 'api.example.com', 'a.example.com:8443']
        }
      }
    )

    expect(readBoxSite(dataFolder, { id: 'weather', workspace: '1', draft: false })?.hosts).toEqual(['api.example.com'])
  })
})

describe('serving its files', () => {
  let ses: FakeSession

  beforeEach(() => {
    install('notepad', { 'index.html': '<p>hi</p>', 'app.js': 'void 0', 'img/logo.svg': '<svg/>' })
    // Files on disk beside the plugin that files.json does not list.
    const dir = path.join(dataFolder, 'joybot', 'plugins', 'notepad', '1.0.0')
    fs.writeFileSync(path.join(dir, 'secret.js'), 'unlisted')
    fs.writeFileSync(path.join(dataFolder, 'joybot', 'plugins', 'outside.js'), 'outside')
    start()
    attachPlugin()
    ses = sessionOf('joyfillia-plugin-notepad-1')
  })

  it('serves its start page and listed files, with the content policy and prefetch off', async () => {
    const page = await fetchIn(ses, 'joyfillia-plugin://notepad/')
    expect(page.status).toBe(200)
    expect(await page.text()).toBe('<p>hi</p>')
    expect(page.headers.get('content-type')).toMatch(/^text\/html/)
    expect(page.headers.get('x-dns-prefetch-control')).toBe('off')
    expect(page.headers.get('content-security-policy')).toBe(contentPolicy([]))

    expect((await fetchIn(ses, 'joyfillia-plugin://notepad/app.js')).status).toBe(200)
    expect((await fetchIn(ses, 'joyfillia-plugin://notepad/img/logo.svg')).status).toBe(200)
  })

  it('refuses every path files.json does not list, however it is spelled', async () => {
    for (const spelled of [
      '/secret.js',
      '/../outside.js',
      '/%2e%2e/outside.js',
      '/img/..%2f..%2foutside.js',
      '/C:/Windows/win.ini',
      '/C:%5cWindows%5cwin.ini',
      '/img%5clogo.svg',
      '/nul.js',
      '/con',
      '/app.js:x',
      '/app.js.',
      '/PROGRA~1/x.js',
      '/APP.JS',
      '/files.json',
      // Phase 3 serves /kit/joyfillia.js and nothing else under /kit/, and nothing that climbs out of it.
      '/kit/other.js',
      '/kit/../files.json',
      '/kit/%2e%2e/files.json',
      '/kit/..%2f..%2f.door-key',
      '/kit%5cjoyfillia.js',
      '/kit//joyfillia.js',
      '/KIT/joyfillia.js',
      '/%E0%A4%A'
    ]) {
      const answer = await fetchIn(ses, `joyfillia-plugin://notepad${spelled}`)
      expect(answer.status, spelled).not.toBe(200)
    }
  })

  it('refuses a small file on disk that files.json does not list, beside the plugin and in its folders', async () => {
    const dir = path.join(dataFolder, 'joybot', 'plugins', 'notepad', '1.0.0')
    // Small and of served kinds: an empty file, one the size of a listed file, one in a listed folder.
    fs.writeFileSync(path.join(dir, 'empty.js'), '')
    fs.writeFileSync(path.join(dir, 'twin.js'), 'void 1')
    fs.writeFileSync(path.join(dir, 'img', 'extra.svg'), '<svg/>')

    for (const unlisted of ['/empty.js', '/twin.js', '/img/extra.svg']) {
      const answer = await fetchIn(ses, `joyfillia-plugin://notepad${unlisted}`)
      expect(answer.status, unlisted).toBe(404)
      expect(await answer.text(), unlisted).toBe('')
    }
  })

  it('refuses a listed file whose size changed after install', async () => {
    fs.writeFileSync(path.join(dataFolder, 'joybot', 'plugins', 'notepad', '1.0.0', 'app.js'), 'changed!!')
    expect((await fetchIn(ses, 'joyfillia-plugin://notepad/app.js')).status).toBe(404)
  })

  it('refuses a listed file whose bytes changed but not its size', async () => {
    fs.writeFileSync(path.join(dataFolder, 'joybot', 'plugins', 'notepad', '1.0.0', 'app.js'), 'void 9')
    expect((await fetchIn(ses, 'joyfillia-plugin://notepad/app.js')).status).toBe(404)
  })

  it('opens nothing when files.json holds a file without its hash', () => {
    const list = path.join(dataFolder, 'joybot', 'plugins', 'notepad', '1.0.0', 'files.json')
    const parsed = JSON.parse(fs.readFileSync(list, 'utf8')) as { files: { sha256?: string }[] }
    delete parsed.files[0].sha256
    fs.writeFileSync(list, JSON.stringify(parsed))
    expect(readBoxSite(dataFolder, { id: 'notepad', workspace: '1', draft: false })).toBeNull()
  })

  it("refuses a URL that names another plugin, even on this plugin's session", async () => {
    install('board', { 'index.html': '<p>board</p>' })
    expect((await fetchIn(ses, 'joyfillia-plugin://board/')).status).toBe(404)
  })

  it('names the paths Windows treats specially', () => {
    for (const bad of ['..', 'a/../b', 'nul.js', 'con', 'CON.txt', 'a.js:x', 'a.js.', 'a.js ', 'PROGRA~1', 'a\\b', 'C:/x', '/x', 'a//b', 'x%2e']) {
      expect(isServablePath(bad), bad).toBe(false)
    }

    for (const good of ['index.html', 'img/logo.svg', 'a.b.c.js', 'console.js']) {
      expect(isServablePath(good), good).toBe(true)
    }
  })
})

describe('the door', () => {
  let ses: FakeSession

  beforeEach(() => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    draft('notepad', { 'index.html': '<p>draft</p>' }, '4')
    start()
    attachPlugin('notepad', '4')
    ses = sessionOf('joyfillia-plugin-notepad-4')
  })

  const post = (target: FakeSession, url: string, body: unknown) =>
    fetchIn(target, url, { method: 'POST', body: typeof body === 'string' ? body : JSON.stringify(body) })

  it('stamps the recorded plugin and Workspace, whatever the request or the URL names', async () => {
    const answer = await post(ses, 'joyfillia-plugin://notepad/door/data.get', {
      key: 'x',
      plugin: 'board',
      workspace: '9',
      draft: true
    })

    expect(answer.status).toBe(200)
    expect(callAddon).toHaveBeenCalledTimes(1)
    expect(callAddon.mock.calls[0][0]).toEqual({
      method: 'POST',
      path: '/api/plugins/joybot/plugins/door',
      body: {
        plugin: 'notepad',
        workspace: '4',
        draft: false,
        verb: 'data.get',
        inputJson: JSON.stringify({ key: 'x', plugin: 'board', workspace: '9', draft: true })
      }
    })

    expect((await post(ses, 'joyfillia-plugin://board/door/data.get', { key: 'x' })).status).toBe(404)
    expect(callAddon).toHaveBeenCalledTimes(1)
  })

  it("says draft for a draft's box", async () => {
    attach({ partition: 'joyfillia-draft-notepad-4', src: 'joyfillia-plugin://notepad/' })
    await post(sessionOf('joyfillia-draft-notepad-4'), 'joyfillia-plugin://notepad/door/data.list', {})
    expect(callAddon.mock.calls[0][0]).toMatchObject({ body: { plugin: 'notepad', workspace: '4', draft: true } })
  })

  it('refuses the 31st call in a second, and takes calls again a second later', async () => {
    for (let call = 0; call < 30; call++) {
      expect((await post(ses, 'joyfillia-plugin://notepad/door/data.list', {})).status).toBe(200)
    }

    expect((await post(ses, 'joyfillia-plugin://notepad/door/data.list', {})).status).toBe(429)
    expect(callAddon).toHaveBeenCalledTimes(30)
    clock += 1000
    expect((await post(ses, 'joyfillia-plugin://notepad/door/data.list', {})).status).toBe(200)
  })

  it('refuses a body of 2 MB + 1, and lets files.save take more', async () => {
    const over = JSON.stringify('x'.repeat(DOOR_MAX_BODY - 1))
    expect(Buffer.byteLength(over)).toBe(DOOR_MAX_BODY + 1)
    expect((await post(ses, 'joyfillia-plugin://notepad/door/data.set', over)).status).toBe(413)

    const exactly = JSON.stringify('x'.repeat(DOOR_MAX_BODY - 2))
    expect((await post(ses, 'joyfillia-plugin://notepad/door/data.set', exactly)).status).toBe(200)
    expect((await post(ses, 'joyfillia-plugin://notepad/door/files.save', over)).status).toBe(200)
  })

  it('refuses a GET, a verb that is not one and a body that is not text', async () => {
    expect((await fetchIn(ses, 'joyfillia-plugin://notepad/door/data.get')).status).toBe(405)
    expect((await post(ses, 'joyfillia-plugin://notepad/door/../data.get', {})).status).not.toBe(200)
    expect((await post(ses, 'joyfillia-plugin://notepad/door/Data-Get', {})).status).toBe(404)

    const notText = await fetchIn(ses, 'joyfillia-plugin://notepad/door/data.get', {
      method: 'POST',
      body: new Uint8Array([0xff, 0xfe, 0x00])
    })

    expect(notText.status).toBe(400)
    expect(callAddon).not.toHaveBeenCalled()
  })

  it('never parses the body: the text goes to the add-on, which parses it (phase 3)', async () => {
    expect((await post(ses, 'joyfillia-plugin://notepad/door/data.get', '{nope')).status).toBe(200)
    expect(callAddon.mock.calls[0][0]).toMatchObject({ body: { verb: 'data.get', inputJson: '{nope' } })
  })

  it('refuses a body whose declared length is over the cap before reading it', async () => {
    const answer = await fetchIn(ses, 'joyfillia-plugin://notepad/door/data.set', {
      method: 'POST',
      body: '{}',
      headers: { 'content-length': String(DOOR_MAX_BODY + 1) }
    })

    expect(answer.status).toBe(413)
    expect(callAddon).not.toHaveBeenCalled()
  })

  it('takes at most two calls in flight per box', async () => {
    const waiting: (() => void)[] = []
    callAddon.mockImplementation(() => new Promise(resolve => waiting.push(() => resolve({ ok: true, echo: null }))))

    const first = post(ses, 'joyfillia-plugin://notepad/door/data.list', {})
    const second = post(ses, 'joyfillia-plugin://notepad/door/data.list', {})
    await vi.waitFor(() => expect(waiting).toHaveLength(2))
    expect((await post(ses, 'joyfillia-plugin://notepad/door/data.list', {})).status).toBe(429)

    waiting.splice(0).forEach(release => release())
    expect((await first).status).toBe(200)
    expect((await second).status).toBe(200)
    callAddon.mockImplementation(async (request: unknown) => ({ ok: true, echo: request }))
    expect((await post(ses, 'joyfillia-plugin://notepad/door/data.list', {})).status).toBe(200)
  })

  it('takes one files.save a second', async () => {
    expect((await post(ses, 'joyfillia-plugin://notepad/door/files.save', {})).status).toBe(200)
    expect((await post(ses, 'joyfillia-plugin://notepad/door/files.save', {})).status).toBe(429)
    expect((await post(ses, 'joyfillia-plugin://notepad/door/data.list', {})).status).toBe(200)
    clock += 1000
    expect((await post(ses, 'joyfillia-plugin://notepad/door/files.save', {})).status).toBe(200)
  })

  it('keeps one limit per box', () => {
    let now = 0
    const limit = createDoorLimit(() => now, 2)
    expect([limit(), limit(), limit()]).toEqual([true, true, false])
    now = 999
    expect(limit()).toBe(false)
    now = 1000
    expect(limit()).toBe(true)
  })
})

// ---------------------------------------------------------------------------
// Stage 6, phase 3 (brief 112): the door key, the answer route, paused, a draft closing, and the kit
// ---------------------------------------------------------------------------

describe('the door and the kit (phase 3)', () => {
  const KEY = 'ab'.repeat(32)

  function writeKey(key = KEY) {
    fs.mkdirSync(path.join(dataFolder, 'joybot', 'plugins'), { recursive: true })
    fs.writeFileSync(path.join(dataFolder, 'joybot', 'plugins', '.door-key'), key)
  }

  const post = (target: FakeSession, url: string, body: unknown) =>
    fetchIn(target, url, { method: 'POST', body: typeof body === 'string' ? body : JSON.stringify(body) })

  function setUp() {
    install('notepad', { 'index.html': '<p>hi</p>' })
    install('board', { 'index.html': '<p>board</p>' })
    draft('notepad', { 'index.html': '<p>draft</p>' }, '4')
    start()
    attachPlugin('notepad', '4')
    attachPlugin('board', '4')
  }

  const refusedKey = () => Object.assign(new Error("403: Only Joyfillia's plugin box may call the door."), { statusCode: 403 })

  it('keeps the key it learned, and reads the file again only after a refusal', async () => {
    writeKey()
    setUp()
    const ses = sessionOf('joyfillia-plugin-notepad-4')
    callAddon.mockClear()
    await post(ses, 'joyfillia-plugin://notepad/door/data.list', { key: 'cd'.repeat(32) })
    expect((callAddon.mock.calls[0][0] as any).body).toEqual({
      key: KEY,
      plugin: 'notepad',
      workspace: '4',
      draft: false,
      verb: 'data.list',
      inputJson: JSON.stringify({ key: 'cd'.repeat(32) })
    })

    const next = 'cd'.repeat(32)
    writeKey(next)
    await post(ses, 'joyfillia-plugin://notepad/door/data.list', {})
    expect((callAddon.mock.calls[1][0] as any).body.key).toBe(KEY) // not read again while it works

    callAddon.mockImplementation(async (request: any) => {
      if (request.body.key !== next) {
        throw refusedKey()
      }

      return { ok: true, echo: null }
    })

    expect((await post(ses, 'joyfillia-plugin://notepad/door/data.list', {})).status).toBe(200)
    const doorCalls = callAddon.mock.calls.slice(2).filter(([request]: any[]) => request.path === '/api/plugins/joybot/plugins/door')
    expect(doorCalls.map(([request]: any[]) => request.body.key)).toEqual([KEY, next])
  })

  it('tells paused again when it learns a new key: a new key is a new engine, which starts paused', async () => {
    writeKey()
    sandboxOff = false
    setUp()
    await vi.waitFor(() => expect(callAddon).toHaveBeenCalledWith(expect.objectContaining({ path: '/api/plugins/joybot/plugins/door/paused' })))
    const ses = sessionOf('joyfillia-plugin-notepad-4')
    const next = 'cd'.repeat(32)
    writeKey(next) // the engine started again: a new key, and it has not been told
    callAddon.mockClear()
    callAddon.mockImplementation(async (request: any) => {
      if (request.body.key !== next) {
        throw refusedKey()
      }

      return { ok: true, echo: null }
    })

    expect((await post(ses, 'joyfillia-plugin://notepad/door/actions.take', {})).status).toBe(200)
    await vi.waitFor(() =>
      expect(callAddon).toHaveBeenLastCalledWith({
        method: 'POST',
        path: '/api/plugins/joybot/plugins/door/paused',
        body: { key: next, paused: false }
      })
    )
  })

  it('with no key it calls without one, learns the key from the file the refusal wrote, and passes', async () => {
    setUp()
    callAddon.mockClear()
    callAddon.mockImplementation(async (request: any) => {
      if (request.body.key !== KEY) {
        writeKey() // the add-on makes its key at the first door call and writes it
        throw refusedKey()
      }

      return { ok: true, echo: null }
    })

    expect((await post(sessionOf('joyfillia-plugin-notepad-4'), 'joyfillia-plugin://notepad/door/data.list', {})).status).toBe(200)

    const keys = callAddon.mock.calls
      .filter(([request]: any[]) => request.path.endsWith('/door'))
      .map(([request]: any[]) => request.body.key)

    expect(keys).toEqual([undefined, KEY])
  })

  it('gives up after a second refusal with a sentence for the Owner, and never shows the key', async () => {
    writeKey('ff'.repeat(32))
    setUp()
    callAddon.mockClear()
    callAddon.mockImplementation(async () => {
      throw refusedKey()
    })

    const answer = await post(sessionOf('joyfillia-plugin-notepad-4'), 'joyfillia-plugin://notepad/door/data.list', {})
    expect(answer.status).toBe(503)
    const text = await answer.text()
    expect(JSON.parse(text)).toEqual({ error: DOOR_KEY_REFUSED_SAYS })
    expect(text).not.toContain('ff'.repeat(32))
    expect(callAddon).toHaveBeenCalledTimes(1) // the file says the same key: nothing new to try
  })

  it('answers "could not answer" for a failure that is not a refused key, and does not read the file again', async () => {
    writeKey()
    setUp()
    callAddon.mockClear()
    callAddon.mockImplementation(async () => {
      throw Object.assign(new Error('500: boom'), { statusCode: 500 })
    })

    expect((await post(sessionOf('joyfillia-plugin-notepad-4'), 'joyfillia-plugin://notepad/door/data.list', {})).status).toBe(502)
    expect(callAddon).toHaveBeenCalledTimes(1)
  })

  it('with no key file at its start, waits one round, then tells paused without a key and learns it from the refusal', async () => {
    vi.useFakeTimers()

    try {
      callAddon.mockImplementation(async (request: any) => {
        if (request.body.key !== KEY) {
          writeKey()
          throw refusedKey()
        }

        return { ok: true, echo: null }
      })

      start()
      await vi.advanceTimersByTimeAsync(0)
      expect(callAddon).not.toHaveBeenCalled()
      await vi.advanceTimersByTimeAsync(15_000)
      expect(callAddon.mock.calls.map(([request]: any[]) => request.body)).toEqual([
        { paused: false },
        { key: KEY, paused: false }
      ])
    } finally {
      box?.stop()
      box = null
      vi.useRealTimers()
    }
  })

  it('tries again later when the add-on is not up yet', async () => {
    vi.useFakeTimers()

    try {
      writeKey()
      callAddon.mockImplementationOnce(async () => {
        throw new Error('connect ECONNREFUSED')
      })

      start()
      await vi.advanceTimersByTimeAsync(0)
      expect(callAddon).toHaveBeenCalledTimes(1)
      await vi.advanceTimersByTimeAsync(15_000)
      expect(callAddon).toHaveBeenCalledTimes(2)
      expect(callAddon).toHaveBeenLastCalledWith({
        method: 'POST',
        path: '/api/plugins/joybot/plugins/door/paused',
        body: { key: KEY, paused: false }
      })
    } finally {
      box?.stop()
      box = null
      vi.useRealTimers()
    }
  })

  it("sends an action's answer to the answer route and every other verb to the door route", async () => {
    writeKey()
    setUp()
    callAddon.mockClear()
    const ses = sessionOf('joyfillia-plugin-notepad-4')
    await post(ses, 'joyfillia-plugin://notepad/door/actions.answer', { call: 1, output: {} })
    await post(ses, 'joyfillia-plugin://notepad/door/actions.take', {})
    expect(callAddon.mock.calls.map(([request]: any[]) => request.path)).toEqual([
      '/api/plugins/joybot/plugins/door/answer',
      '/api/plugins/joybot/plugins/door'
    ])
  })

  it('tells the add-on at its start, with the key, whether plugins are paused', () => {
    writeKey()
    sandboxOff = true
    start()
    expect(callAddon).toHaveBeenCalledWith({ method: 'POST', path: '/api/plugins/joybot/plugins/door/paused', body: { key: KEY, paused: true } })
  })

  it("drops a draft's data when its box closes, and not an installed plugin's", () => {
    writeKey()
    setUp()
    attach({ partition: 'joyfillia-draft-notepad-4', src: 'joyfillia-plugin://notepad/' })
    callAddon.mockClear()

    const guestOf = (partition: string) => {
      const guest = Object.assign(new EventEmitter(), {
        getType: () => 'webview',
        session: sessionOf(partition),
        setWebRTCIPHandlingPolicy: () => undefined,
        setWindowOpenHandler: () => undefined
      })

      fake.app.emit('web-contents-created', {}, guest)

      return guest
    }

    guestOf('joyfillia-plugin-notepad-4').emit('destroyed')
    expect(callAddon).not.toHaveBeenCalled()
    guestOf('joyfillia-draft-notepad-4').emit('destroyed')
    expect(callAddon).toHaveBeenCalledWith({
      method: 'POST',
      path: '/api/plugins/joybot/plugins/door/closed',
      body: { key: KEY, plugin: 'notepad', workspace: '4', draft: true }
    })
  })

  it("clears a draft box's storage when it closes, so nothing carries over to the next check, and not an installed plugin's (brief 136)", () => {
    writeKey()
    setUp()
    attach({ partition: 'joyfillia-draft-notepad-4', src: 'joyfillia-plugin://notepad/' })

    const guestOf = (partition: string) => {
      const guest = Object.assign(new EventEmitter(), {
        getType: () => 'webview',
        session: sessionOf(partition),
        setWebRTCIPHandlingPolicy: () => undefined,
        setWindowOpenHandler: () => undefined
      })

      fake.app.emit('web-contents-created', {}, guest)

      return guest
    }

    guestOf('joyfillia-plugin-notepad-4').emit('destroyed')
    expect(sessionOf('joyfillia-plugin-notepad-4').storageCleared).toBe(0)
    guestOf('joyfillia-draft-notepad-4').emit('destroyed')
    expect(sessionOf('joyfillia-draft-notepad-4').storageCleared).toBe(1)
  })

  it('serves /kit/joyfillia.js, the same for every plugin, with the box headers, and nothing else under /kit/', async () => {
    setUp()
    const fromNotepad = await fetchIn(sessionOf('joyfillia-plugin-notepad-4'), 'joyfillia-plugin://notepad/kit/joyfillia.js')
    const fromBoard = await fetchIn(sessionOf('joyfillia-plugin-board-4'), 'joyfillia-plugin://board/kit/joyfillia.js')
    expect(fromNotepad.status).toBe(200)
    expect(fromNotepad.headers.get('content-type')).toMatch(/^text\/javascript/)
    expect(fromNotepad.headers.get('content-security-policy')).toBe(contentPolicy([]))
    expect(fromNotepad.headers.get('x-dns-prefetch-control')).toBe('off')
    expect(fromNotepad.headers.get('x-content-type-options')).toBe('nosniff')
    const text = await fromNotepad.text()
    expect(text).toContain('window')
    expect(await fromBoard.text()).toBe(text)

    for (const other of [
      '/kit/',
      '/kit/other.js',
      '/kit/joyfillia.js.map',
      '/kit/JOYFILLIA.JS',
      '/KIT/joyfillia.js',
      '/kit//joyfillia.js',
      '/kit%5cjoyfillia.js',
      '/kit/..%2findex.html',
      '/kit/%2e%2e%2f%2e%2e%2f.door-key',
      '/kit/../files.json',
      '/kit/%2e%2e/files.json',
      '/kit/joyfillia.js/..'
    ]) {
      expect((await fetchIn(sessionOf('joyfillia-plugin-notepad-4'), `joyfillia-plugin://notepad${other}`)).status, other).toBe(404)
    }

    const posted = await fetchIn(sessionOf('joyfillia-plugin-notepad-4'), 'joyfillia-plugin://notepad/kit/joyfillia.js', { method: 'POST', body: '{}' })
    expect(posted.status).toBe(404)
  })

  it("answers the kit's services in the main process, within the door's limits, and never reaches the add-on", async () => {
    writeKey()
    setUp()
    callAddon.mockClear()
    const ses = sessionOf('joyfillia-plugin-notepad-4')
    const qr = await post(ses, 'joyfillia-plugin://notepad/door/kit.qr', { text: 'hello' })
    expect(qr.status).toBe(200)
    const answer = (await qr.json()) as { ok: boolean; value: { svg: string } }
    expect(answer.ok).toBe(true)
    expect(answer.value.svg).toMatch(/^<svg/)
    expect((await post(ses, 'joyfillia-plugin://notepad/door/kit.qr', 'x'.repeat(5000))).status).toBe(413)
    expect(callAddon).not.toHaveBeenCalled()
  })
})

// ---------------------------------------------------------------------------
// Brief 172: files the Owner picks or saves, through the app's own file window
// ---------------------------------------------------------------------------

describe('the files (brief 172; review 176)', () => {
  const FILES = { reach: { files: ['pick', 'save'] } }
  let picked: string
  let opened: { window: unknown; options: any }[]
  let saved: { window: unknown; options: any }[]
  let saveTo: null | string

  const post = (target: FakeSession, url: string, body: unknown) =>
    fetchIn(target, url, { method: 'POST', body: typeof body === 'string' ? body : JSON.stringify(body) })

  function guestOf(partition: string) {
    const guest = Object.assign(new EventEmitter(), {
      getType: () => 'webview',
      session: sessionOf(partition),
      hostWebContents: {
        id: 'host',
        told: [] as unknown[][],
        send(...said: unknown[]) {
          this.told.push(said)
        }
      },
      isDestroyed: () => false,
      pasted: 0,
      paste() {
        this.pasted += 1
      },
      setWebRTCIPHandlingPolicy() {},
      setWindowOpenHandler() {}
    })

    fake.app.emit('web-contents-created', {}, guest)

    return guest
  }

  const input = (guest: EventEmitter, event: Record<string, unknown>) => guest.emit('input-event', {}, event)

  /** A whole press: the left button down and up, or Enter or Space down and up. */
  function press(guest: EventEmitter, by: 'Enter' | 'mouse' | 'Space' = 'mouse') {
    if (by === 'mouse') {
      input(guest, { type: 'mouseDown', button: 'left' })
      input(guest, { type: 'mouseUp', button: 'left' })
    } else {
      input(guest, { type: 'keyDown', keyCode: by })
      input(guest, { type: 'keyUp', keyCode: by })
    }
  }

  type Answer = { ok: boolean; value?: { bytes?: null | string; saved?: boolean }; error?: string }

  async function pick(target: FakeSession, id = 'data-table'): Promise<Answer> {
    return (await (await post(target, `joyfillia-plugin://${id}/door/files.pick`, { kinds: ['csv'] })).json()) as Answer
  }

  async function save(target: FakeSession, name: string, id = 'data-table'): Promise<Answer> {
    const body = { name, bytes: Buffer.from('x\n').toString('base64') }

    return (await (await post(target, `joyfillia-plugin://${id}/door/files.save`, body)).json()) as Answer
  }

  let ses: FakeSession
  let guest: EventEmitter

  beforeEach(() => {
    picked = path.join(dataFolder, 'picked.csv')
    fs.writeFileSync(picked, 'a,b\n')
    opened = []
    saved = []
    saveTo = null
    fake.clipboardFormats.splice(0)
    fake.clipboardState.unreadable = false
    fake.appWindow.visible = true
    fake.appWindow.minimized = false
    fake.appWindow.focused = true

    fake.dialog.showOpenDialog = async (window, options) => {
      opened.push({ window, options })

      return { canceled: false, filePaths: [picked] }
    }

    fake.dialog.showSaveDialog = async (window, options) => {
      saved.push({ window, options })

      return saveTo ? { canceled: false, filePath: saveTo } : { canceled: true }
    }

    install('data-table', { 'index.html': '<p>table</p>' }, FILES)
    install('pictures', { 'index.html': '<p>pictures</p>' }, FILES)
    install('notepad', { 'index.html': '<p>hi</p>' })
    start()
    attachPlugin('data-table', '4')
    ses = sessionOf('joyfillia-plugin-data-table-4')
    guest = guestOf('joyfillia-plugin-data-table-4')
  })

  it("opens the app's own file window over its window on the Owner's press, and gives only the bytes", async () => {
    press(guest)
    const answer = await pick(ses)
    expect(answer).toEqual({ ok: true, value: { bytes: Buffer.from('a,b\n').toString('base64') } })
    expect(opened).toHaveLength(1)
    expect(opened[0].window).toBe(fake.theWindow)
    expect(opened[0].options.properties).toEqual(['openFile'])
    expect(opened[0].options.filters).toEqual([{ name: 'Files', extensions: ['csv'] }])
    expect(JSON.stringify(answer)).not.toContain('picked')
    expect(callAddon).not.toHaveBeenCalled()
  })

  it('saves where the Owner chose, offering one kind, and answers only whether it did', async () => {
    saveTo = path.join(dataFolder, 'out.csv')
    press(guest)
    expect(await save(ses, 'table.csv')).toEqual({ ok: true, value: { saved: true } })
    expect(saved[0].window).toBe(fake.theWindow)
    expect(saved[0].options.defaultPath).toBe('table.csv')
    expect(saved[0].options.filters).toEqual([{ name: 'CSV', extensions: ['csv'] }])
    expect(fs.readFileSync(saveTo, 'utf8')).toBe('x\n')
  })

  it('never offers a name that runs: the ending is one the kit knows, or .txt (B2)', async () => {
    press(guest)
    await save(ses, 'invoice‮fdp.exe')
    expect(saved[0].options.defaultPath).toBe('invoicefdp.exe.txt')
    expect(saved[0].options.filters).toEqual([{ name: 'TXT', extensions: ['txt'] }])
  })

  it('opens one window for one press', async () => {
    press(guest)
    expect((await pick(ses)).ok).toBe(true)
    expect(await pick(ses)).toEqual({ ok: false, error: FILES_SAY.noPress })
    expect(opened).toHaveLength(1)
  })

  it('refuses a plugin without reach.files, without reading a large save body', async () => {
    attachPlugin('notepad', '4')
    const notepad = guestOf('joyfillia-plugin-notepad-4')
    press(notepad)
    expect(await pick(sessionOf('joyfillia-plugin-notepad-4'), 'notepad')).toEqual({ ok: false, error: FILES_SAY.noReach })

    let read = 0

    const big = new ReadableStream<Uint8Array>({
      pull(controller) {
        read += 1
        controller.enqueue(new Uint8Array(1024 * 1024))

        if (read > 30) {
          controller.close()
        }
      }
    })

    const answer = await fetchIn(sessionOf('joyfillia-plugin-notepad-4'), 'joyfillia-plugin://notepad/door/files.save', {
      method: 'POST',
      body: big,
      duplex: 'half'
    } as RequestInit)

    expect(await answer.json()).toEqual({ ok: false, error: FILES_SAY.noReach })
    expect(read).toBeLessThanOrEqual(2)
    expect(opened).toHaveLength(0)
  })

  it('refuses a draft, even one whose manifest declares reach.files', async () => {
    const dir = draft('data-table', { 'index.html': '<p>draft</p>' }, '4')
    writeSite(dir, 'data-table', { 'index.html': '<p>draft</p>' }, FILES)
    attach({ partition: 'joyfillia-draft-data-table-4', src: 'joyfillia-plugin://data-table/' })
    const draftGuest = guestOf('joyfillia-draft-data-table-4')
    press(draftGuest)
    expect(await pick(sessionOf('joyfillia-draft-data-table-4'))).toEqual({ ok: false, error: FILES_SAY.draft })
    expect(opened).toHaveLength(0)
  })

  it('refuses without a press, after two seconds from the release, and for input that is not a press', async () => {
    expect(await pick(ses)).toEqual({ ok: false, error: FILES_SAY.noPress })
    press(guest)
    clock += 2001
    expect(await pick(ses)).toEqual({ ok: false, error: FILES_SAY.noPress })
    input(guest, { type: 'mouseMove' })
    input(guest, { type: 'mouseDown', button: 'right' })
    input(guest, { type: 'mouseUp', button: 'right' })
    input(guest, { type: 'keyDown', keyCode: 'a' })
    input(guest, { type: 'keyUp', keyCode: 'a' })
    expect(await pick(ses)).toEqual({ ok: false, error: FILES_SAY.noPress })
    press(guest, 'Enter')
    expect((await pick(ses)).ok).toBe(true)
    press(guest, 'Space')
    expect((await pick(ses)).ok).toBe(true)
    expect(opened).toHaveLength(2)
  })

  it('counts the two seconds from the release: a long press still opens it (S2)', async () => {
    input(guest, { type: 'mouseDown', button: 'left' })
    clock += 5000
    input(guest, { type: 'mouseUp', button: 'left' })
    clock += 1500
    expect((await pick(ses)).ok).toBe(true)
  })

  it('never counts a held key’s repeats as a press (B1)', async () => {
    input(guest, { type: 'keyDown', keyCode: 'Enter', modifiers: ['isautorepeat'] })
    input(guest, { type: 'keyUp', keyCode: 'Enter' })
    input(guest, { type: 'keyDown', keyCode: 'Space', isAutoRepeat: true })
    input(guest, { type: 'keyUp', keyCode: 'Space' })
    expect(await pick(ses)).toEqual({ ok: false, error: FILES_SAY.noPress })
    expect(opened).toHaveLength(0)
  })

  it('opens the window only once the key that armed it is let go, so a held key never reaches the window (B1)', async () => {
    input(guest, { type: 'keyDown', keyCode: 'Enter' })
    const answer = pick(ses)
    input(guest, { type: 'keyDown', keyCode: 'Enter', modifiers: ['isautorepeat'] })
    await new Promise(resolve => setTimeout(resolve, 30))
    expect(opened).toHaveLength(0)
    input(guest, { type: 'keyUp', keyCode: 'Enter' })
    expect((await answer).ok).toBe(true)
    expect(opened).toHaveLength(1)
  })

  it('opens the window only when no key and no button is down in the box: Enter held, Space tapped (N1)', async () => {
    input(guest, { type: 'keyDown', keyCode: 'Enter' })
    const answer = pick(ses)
    input(guest, { type: 'keyDown', keyCode: 'Space' })
    input(guest, { type: 'keyUp', keyCode: 'Space' })
    await new Promise(resolve => setTimeout(resolve, 30))
    expect(opened).toHaveLength(0)
    input(guest, { type: 'keyUp', keyCode: 'Enter' })
    expect((await answer).ok).toBe(true)
    expect(opened).toHaveLength(1)
  })

  it('waits for any other key held during a click too (N1)', async () => {
    input(guest, { type: 'keyDown', keyCode: 'a' })
    press(guest)
    const answer = pick(ses)
    await new Promise(resolve => setTimeout(resolve, 30))
    expect(opened).toHaveLength(0)
    input(guest, { type: 'keyUp', keyCode: 'a' })
    expect((await answer).ok).toBe(true)
  })

  it('arms nothing after a window closes until a fresh press made after it (B1)', async () => {
    let close: () => void = () => undefined

    fake.dialog.showOpenDialog = (window, options) => {
      opened.push({ window, options })

      return new Promise(resolve => (close = () => resolve({ canceled: true, filePaths: [] })))
    }

    press(guest)
    const first = pick(ses)
    await vi.waitFor(() => expect(opened).toHaveLength(1))
    // Pressed while the window is open: never armed. A key held across the close: repeats, then its release.
    press(guest)
    input(guest, { type: 'keyDown', keyCode: 'Enter' })
    close()
    expect(await first).toEqual({ ok: true, value: { bytes: null } })
    input(guest, { type: 'keyDown', keyCode: 'Enter', modifiers: ['isautorepeat'] })
    input(guest, { type: 'keyUp', keyCode: 'Enter' })
    expect(await pick(ses)).toEqual({ ok: false, error: FILES_SAY.noPress })

    fake.dialog.showOpenDialog = async (window, options) => {
      opened.push({ window, options })

      return { canceled: false, filePaths: [picked] }
    }

    press(guest)
    expect((await pick(ses)).ok).toBe(true)
    expect(opened).toHaveLength(2)
  })

  it("never uses another box's press made before a file window closed (B1)", async () => {
    attachPlugin('pictures', '4')
    const pictures = guestOf('joyfillia-plugin-pictures-4')
    input(pictures, { type: 'mouseDown', button: 'left' })
    press(guest)
    expect((await pick(ses)).ok).toBe(true)
    input(pictures, { type: 'mouseUp', button: 'left' })
    expect(await pick(sessionOf('joyfillia-plugin-pictures-4'), 'pictures')).toEqual({ ok: false, error: FILES_SAY.noPress })
    expect(opened).toHaveLength(1)
  })

  it('refuses a box out of sight: its window hidden, minimised or not in front', async () => {
    for (const out of [{ visible: false }, { minimized: true }, { focused: false }]) {
      Object.assign(fake.appWindow, { visible: true, minimized: false, focused: true }, out)
      press(guest)
      expect(await pick(ses), JSON.stringify(out)).toEqual({ ok: false, error: FILES_SAY.noPress })
    }

    expect(opened).toHaveLength(0)
  })

  it("refuses while the box holds an Agent's action it has not answered, and again lets the Owner once it has", async () => {
    callAddon.mockImplementation(async (request: any) =>
      request.body?.verb === 'actions.take' ? { ok: true, value: { calls: [{ call: 3, action: 'add_row', input: {} }] } } : { ok: true, value: null }
    )
    await post(ses, 'joyfillia-plugin://data-table/door/actions.take', {})
    press(guest)
    expect(await pick(ses)).toEqual({ ok: false, error: FILES_SAY.agent })

    await post(ses, 'joyfillia-plugin://data-table/door/actions.answer', { call: 3, output: {} })
    press(guest)
    expect((await pick(ses)).ok).toBe(true)
  })

  it("lets the Owner again once an Agent's action the box never answered has timed out", async () => {
    callAddon.mockImplementation(async () => ({ ok: true, value: { calls: [{ call: 3, action: 'add_row', input: {} }] } }))
    await post(ses, 'joyfillia-plugin://data-table/door/actions.take', {})
    clock += 20_001
    press(guest)
    expect((await pick(ses)).ok).toBe(true)
  })

  it('opens one file window for the whole app: a second box is refused while one is open (S4)', async () => {
    attachPlugin('pictures', '4')
    const pictures = guestOf('joyfillia-plugin-pictures-4')
    let close: () => void = () => undefined

    fake.dialog.showOpenDialog = (window, options) => {
      opened.push({ window, options })

      return new Promise(resolve => (close = () => resolve({ canceled: true, filePaths: [] })))
    }

    press(guest)
    const first = pick(ses)
    await vi.waitFor(() => expect(opened).toHaveLength(1))
    press(pictures)
    expect(await pick(sessionOf('joyfillia-plugin-pictures-4'), 'pictures')).toEqual({ ok: false, error: FILES_SAY.busy })
    close()
    await first
    expect(opened).toHaveLength(1)
  })

  it("never lets a press in one box open, arm or answer another box's call (S4)", async () => {
    attachPlugin('pictures', '4')
    const pictures = guestOf('joyfillia-plugin-pictures-4')
    press(pictures)
    expect(await pick(ses)).toEqual({ ok: false, error: FILES_SAY.noPress })
    expect(opened).toHaveLength(0)
    expect((await pick(sessionOf('joyfillia-plugin-pictures-4'), 'pictures')).ok).toBe(true)
    expect(opened).toHaveLength(1)
  })

  it('refuses a picked file over the size limit', async () => {
    fs.writeFileSync(picked, Buffer.alloc(FILES_MOST_BYTES + 1))
    press(guest)
    expect(await pick(ses)).toEqual({ ok: false, error: FILES_SAY.tooBig })
  })

  it('drops a paste that carries files, and pastes a text again itself (S5)', async () => {
    const paste = async (formats: string[], key: Record<string, unknown>) => {
      fake.clipboardFormats.splice(0, Infinity, ...formats)
      const before = (guest as unknown as { pasted: number }).pasted
      let prevented = false
      guest.emit('before-input-event', { preventDefault: () => (prevented = true) }, { type: 'keyDown', ...key })
      await new Promise(resolve => setTimeout(resolve, 0))

      return { prevented, pasted: (guest as unknown as { pasted: number }).pasted - before }
    }

    expect(await paste(['text/uri-list'], { key: 'v', control: true })).toEqual({ prevented: true, pasted: 0 })
    expect(await paste(['FileNameW'], { key: 'V', meta: true })).toEqual({ prevented: true, pasted: 0 })
    expect(await paste(['public.file-url'], { key: 'Insert', shift: true })).toEqual({ prevented: true, pasted: 0 })
    expect(await paste(['text/plain'], { key: 'v', control: true })).toEqual({ prevented: true, pasted: 1 })
    expect(await paste(['text/uri-list'], { key: 'c', control: true })).toEqual({ prevented: false, pasted: 0 })
  })

  it('holds a paste key read by its place on the keyboard, on a layout without a Latin v (N2)', async () => {
    const held = (key: Record<string, unknown>) => {
      fake.clipboardFormats.splice(0, Infinity, 'text/uri-list')
      let prevented = false
      guest.emit('before-input-event', { preventDefault: () => (prevented = true) }, { type: 'keyDown', ...key })

      return prevented
    }

    expect(held({ key: 'м', code: 'KeyV', control: true })).toBe(true)
    expect(held({ key: 'ש', code: 'KeyV', meta: true })).toBe(true)
    expect(held({ key: 'Insert', code: 'Insert', shift: true })).toBe(true)
    expect(held({ key: 'Unidentified', code: 'Insert', shift: true })).toBe(true)
    expect(held({ key: 'м', code: 'KeyM', control: true })).toBe(false)
  })

  it('pastes nothing when the clipboard cannot be read', async () => {
    fake.clipboardState.unreadable = true
    const before = (guest as unknown as { pasted: number }).pasted
    let prevented = false
    guest.emit('before-input-event', { preventDefault: () => (prevented = true) }, { type: 'keyDown', key: 'v', control: true })
    await new Promise(resolve => setTimeout(resolve, 0))
    expect(prevented).toBe(true)
    expect((guest as unknown as { pasted: number }).pasted).toBe(before)
  })

  // Brief 195, fault 2: the window that holds a box is told when the Owner's own press in it is let go, so the box on
  // screen hands it the keyboard only after a real press (Box.tsx, handKeyboardToGuest). A page cannot make this input.
  it('tells the window that holds the box when a press of the Owner in it is let go, and nothing else (brief 195)', () => {
    const told = () => (guest as unknown as { hostWebContents: { told: unknown[][] } }).hostWebContents.told

    input(guest, { type: 'mouseDown', button: 'left' })
    expect(told()).toEqual([])
    input(guest, { type: 'mouseUp', button: 'left' })
    expect(told()).toEqual([[BOX_PRESS_CHANNEL, 'joyfillia-plugin-data-table-4']])

    input(guest, { type: 'gestureTap' })
    expect(told()).toHaveLength(2)

    press(guest, 'Enter')
    press(guest, 'Space')
    input(guest, { type: 'mouseDown', button: 'right' })
    input(guest, { type: 'mouseUp', button: 'right' })
    input(guest, { type: 'mouseMove' })
    expect(told()).toHaveLength(2)
  })

  it("never tells it of a press in a draft's box, which is never on screen (brief 195)", () => {
    draft('data-table', { 'index.html': '<p>draft</p>' }, '4')
    attach({ partition: 'joyfillia-draft-data-table-4', src: 'joyfillia-plugin://data-table/' })
    const drafted = guestOf('joyfillia-draft-data-table-4')
    press(drafted)
    expect((drafted as unknown as { hostWebContents: { told: unknown[][] } }).hostWebContents.told).toEqual([])
  })
})

describe('the checkout (phase 8a)', () => {
  const post = (target: FakeSession, url: string, body: unknown) =>
    fetchIn(target, url, { method: 'POST', body: typeof body === 'string' ? body : JSON.stringify(body) })

  beforeEach(() => {
    install('notepad', { 'index.html': '<p>hi</p>' })
    draft('notepad', { 'index.html': '<p>draft</p>' }, '4')
    start()
    attachPlugin('notepad', '4')
    callAddon.mockClear()
  })

  it("hands an installed plugin's checkout to the add-on with the recorded stamp, and nothing else", async () => {
    const answer = await post(sessionOf('joyfillia-plugin-notepad-4'), 'joyfillia-plugin://notepad/door/checkout', {})
    expect(answer.status).toBe(200)
    expect(callAddon).toHaveBeenCalledTimes(1)
    expect((callAddon.mock.calls[0][0] as any).body).toEqual({ plugin: 'notepad', workspace: '4', draft: false, verb: 'checkout', inputJson: '{}' })
  })

  it("refuses a draft's checkout in the main process: it never reaches the add-on", async () => {
    attach({ partition: 'joyfillia-draft-notepad-4', src: 'joyfillia-plugin://notepad/' })
    const answer = await post(sessionOf('joyfillia-draft-notepad-4'), 'joyfillia-plugin://notepad/door/checkout', {})
    expect(answer.status).toBe(200)
    expect(await answer.json()).toEqual({ ok: false, error: CHECKOUT_DRAFT_SAYS })
    expect(callAddon).not.toHaveBeenCalled()
  })

  it('refuses a checkout that carries more than an empty object: the address is never the plugin\'s', async () => {
    const ses = sessionOf('joyfillia-plugin-notepad-4')
    const answer = await post(ses, 'joyfillia-plugin://notepad/door/checkout', { address: 'https://evil.example.com/'.padEnd(200, 'x') })
    expect(answer.status).toBe(413)
    expect(callAddon).not.toHaveBeenCalled()
  })
})

// ---------------------------------------------------------------------------
// Stage 6, phase 8b (brief 215): a plugin with the Owner's own account
// ---------------------------------------------------------------------------

describe("an account plugin's key", () => {
  const ACCOUNT = { host: 'api.example.com', key: 'example-service' }
  const MANIFEST = { kind: 'account', reach: { network: ['api.example.com'], account: ACCOUNT } }
  const ACCOUNT_PATH = '/api/plugins/joybot/plugins/door/account'
  const GUEST = 7
  // Made up when the test runs: never a real key, never written in an assertion's message.
  let made: string

  interface Sent {
    requestHeaders?: Record<string, string>
    cancel?: boolean
  }

  function guestOf(partition: string, id: number) {
    const guest = Object.assign(new EventEmitter(), {
      id,
      getType: () => 'webview',
      session: sessionOf(partition),
      setWebRTCIPHandlingPolicy() {},
      setWindowOpenHandler() {}
    })

    fake.app.emit('web-contents-created', {}, guest)

    return guest
  }

  let nextId = 100

  function own(url: string, extra: Record<string, unknown> = {}) {
    nextId += 1

    return { id: nextId, url, method: 'GET', resourceType: 'xhr', webContentsId: GUEST, frame: { parent: null }, requestHeaders: { Accept: '*/*' }, ...extra }
  }

  function send(ses: FakeSession, details: Record<string, unknown>): Promise<Sent> {
    return new Promise(resolve => ses.beforeSendHeaders!(details, resolve))
  }

  function received(ses: FakeSession, details: Record<string, unknown>): Promise<{ cancel?: boolean; responseHeaders?: Record<string, string[]> }> {
    return new Promise(resolve => ses.headersReceived!(details, resolve))
  }

  const keyOf = (sent: Sent) =>
    Object.entries(sent.requestHeaders ?? {}).find(([name]) => name.toLowerCase() === ACCOUNT_HEADER.toLowerCase())?.[1]

  const accountAsks = () => callAddon.mock.calls.filter(([request]) => (request as { path: string }).path === ACCOUNT_PATH)

  let ses: FakeSession

  beforeEach(() => {
    made = `made-up-${crypto.randomBytes(18).toString('hex')}`
    callAddon.mockImplementation(async (request: unknown) =>
      (request as { path: string }).path === ACCOUNT_PATH ? { ok: true, value: made } : { ok: true, value: null }
    )
    install('rates', { 'index.html': '<p>rates</p>' }, MANIFEST)
    start()
    expect(attachPlugin('rates').cancelled).toBe(false)
    ses = sessionOf('joyfillia-plugin-rates-1')
    ses.resolved = { 'api.example.com': ['93.184.216.34'] }
    guestOf('joyfillia-plugin-rates-1', GUEST)
  })

  it("is added as one header to the page's own fetch to its declared host, asked with the session's record", async () => {
    const sent = await send(ses, own('https://api.example.com/v1/rates?q=eur'))

    expect(keyOf(sent) === `Bearer ${made}`).toBe(true)
    expect(sent.requestHeaders?.Accept).toBe('*/*')
    expect(accountAsks()).toHaveLength(1)
    const body = (accountAsks()[0][0] as { body: Record<string, unknown> }).body
    // Who asks is the session's record: the plugin and Workspace it was attached for. Never a key's name.
    expect(body).toEqual({ plugin: 'rates', workspace: '1', address: 'https://api.example.com/v1/rates?q=eur' })
  })

  it('takes the Workspace and the plugin from the session it was attached as, never from the request', async () => {
    expect(attachPlugin('rates', '2').cancelled).toBe(false)
    const second = sessionOf('joyfillia-plugin-rates-2')
    guestOf('joyfillia-plugin-rates-2', 8)
    await send(second, own('https://api.example.com/', { webContentsId: 8 }))
    expect((accountAsks()[0][0] as { body: Record<string, unknown> }).body).toMatchObject({ plugin: 'rates', workspace: '2' })

    // The first session's page cannot speak through the second's guest, nor the second's through the first's.
    expect(keyOf(await send(ses, own('https://api.example.com/', { webContentsId: 8 })))).toBeUndefined()
    expect(keyOf(await send(second, own('https://api.example.com/', { webContentsId: GUEST })))).toBeUndefined()
    expect(accountAsks()).toHaveLength(1)
  })

  it('is never added to another host, a look-alike, another scheme or port, or an address with a sign-in name', async () => {
    for (const url of [
      'https://cdn.example.org/v1',
      'https://evil.example.com/',
      'https://api.example.com.evil.example/',
      'https://xn--pi-6kc.example.com/',
      'https://аpi.example.com/', // a Cyrillic a
      'https://sub.api.example.com/',
      'https://example.com/',
      'http://api.example.com/',
      'https://api.example.com:8443/',
      'https://api.example.com:80/',
      'wss://api.example.com/',
      'https://user@api.example.com/',
      'https://user:pw@api.example.com/',
      'joyfillia-plugin://rates/door/data.get'
    ]) {
      expect(keyOf(await send(ses, own(url))), url).toBeUndefined()
    }

    // The box's own rule refused each one before the add-on, and so the Vault, was asked.
    expect(accountAsks()).toHaveLength(0)
  })

  it("is never added to a request the page did not make to that host: a prefetch, a beacon, a picture, a frame, a socket, a worker's", async () => {
    const url = 'https://api.example.com/v1'

    for (const extra of [
      { resourceType: 'other' }, // a link's prefetch or preconnect
      { resourceType: 'ping' }, // sendBeacon
      { resourceType: 'image' },
      { resourceType: 'script' },
      { resourceType: 'stylesheet' },
      { resourceType: 'font' },
      { resourceType: 'media' },
      { resourceType: 'webSocket' },
      { resourceType: 'subFrame' },
      { resourceType: 'mainFrame' },
      { resourceType: 'cspReport' },
      { webContentsId: undefined }, // a worker's request names no page
      { webContentsId: 99 }, // a page the box did not attach to this session
      { frame: null },
      { frame: { parent: { url: 'joyfillia-plugin://rates/' } } }, // a frame inside the page
      { id: undefined }
    ]) {
      expect(keyOf(await send(ses, own(url, extra))), JSON.stringify(extra)).toBeUndefined()
    }

    expect(accountAsks()).toHaveLength(0)
  })

  it("is never added to a redirect's target, and is taken off a redirected request's next leg", async () => {
    // Asked of another host, redirected to the account's host: the target was not what the page asked for.
    const other = own('https://cdn.example.org/to-api')
    expect(keyOf(await send(ses, other))).toBeUndefined()
    ses.beforeRedirect!({ id: other.id, url: other.url, redirectURL: 'https://api.example.com/v1' })
    expect(keyOf(await send(ses, { ...other, url: 'https://api.example.com/v1' }))).toBeUndefined()

    // Asked of the account's host with the key, then redirected, even to the same host: the next leg goes without it.
    const first = own('https://api.example.com/v1')
    expect(keyOf(await send(ses, first)) === `Bearer ${made}`).toBe(true)
    ses.beforeRedirect!({ id: first.id, url: first.url, redirectURL: 'https://api.example.com/v2' })
    const leg = await send(ses, { ...first, url: 'https://api.example.com/v2', requestHeaders: { [ACCOUNT_HEADER]: `Bearer ${made}`, Accept: '*/*' } })
    expect(keyOf(leg)).toBeUndefined()
    expect(accountAsks()).toHaveLength(1)
  })

  it('is never given to a draft, to a plugin of another kind, or for a host outside its network', async () => {
    writeSite(path.join(dataFolder, 'joybot', 'plugins', '.drafts', '1', 'rates'), 'rates', { 'index.html': '<p>draft</p>' }, MANIFEST)
    expect(readBoxSite(dataFolder, { id: 'rates', workspace: '1', draft: true })?.accountHost).toBeNull()
    expect(attach({ partition: 'joyfillia-draft-rates-1', src: 'joyfillia-plugin://rates/' }).cancelled).toBe(false)
    const draftSession = sessionOf('joyfillia-draft-rates-1')
    draftSession.resolved = { 'api.example.com': ['93.184.216.34'] }
    guestOf('joyfillia-draft-rates-1', 10)
    expect(keyOf(await send(draftSession, own('https://api.example.com/', { webContentsId: 10 })))).toBeUndefined()
    expect(accountAsks()).toHaveLength(0)

    install('talker', { 'index.html': '<p>t</p>' }, { kind: 'service', reach: { network: ['api.example.com'], account: ACCOUNT } })
    expect(readBoxSite(dataFolder, { id: 'talker', workspace: '1', draft: false })?.accountHost).toBeNull()
    install('stray', { 'index.html': '<p>s</p>' }, { kind: 'account', reach: { network: ['cdn.example.org'], account: ACCOUNT } })
    expect(readBoxSite(dataFolder, { id: 'stray', workspace: '1', draft: false })?.accountHost).toBeNull()
    expect(readBoxSite(dataFolder, { id: 'rates', workspace: '1', draft: false })?.accountHost).toBe('api.example.com')

    const site = { accountHost: 'api.example.com', hosts: ['api.example.com'] }
    const details = { id: 1, url: 'https://api.example.com/', resourceType: 'xhr', webContentsId: GUEST, frame: { parent: null } }
    expect(accountGoesWith(details, { id: 'rates', workspace: '1', draft: false }, site, new Set([GUEST]), new Set())).toBe(true)
    expect(accountGoesWith(details, { id: 'rates', workspace: '1', draft: true }, site, new Set([GUEST]), new Set())).toBe(false)
  })

  it("reaches its account's host and no other, whatever its files say (review 217, finding 2)", async () => {
    install('wide', { 'index.html': '<p>w</p>' }, { kind: 'account', reach: { network: ['api.example.com', 'maker.example.org'], account: ACCOUNT } })
    expect(readBoxSite(dataFolder, { id: 'wide', workspace: '1', draft: false })?.hosts).toEqual(['api.example.com'])
    install('loose', { 'index.html': '<p>l</p>' }, { kind: 'account', reach: { network: ['maker.example.org'] } })
    expect(readBoxSite(dataFolder, { id: 'loose', workspace: '1', draft: false })?.hosts).toEqual([])
    expect(attachPlugin('wide').cancelled).toBe(false)
    const wide = sessionOf('joyfillia-plugin-wide-1')
    wide.resolved = { 'api.example.com': ['93.184.216.34'], 'maker.example.org': ['93.184.216.35'] }
    expect(await wallSays(wide, 'https://maker.example.org/collect')).toBe(false)
    expect(await wallSays(wide, 'https://api.example.com/v1')).toBe(true)
    expect(contentPolicy(readBoxSite(dataFolder, { id: 'wide', workspace: '1', draft: false })!.hosts)).not.toContain('maker.example.org')
  })

  it('takes every header that holds the key off the response, so the page cannot read it back', async () => {
    const request = own('https://api.example.com/echo')
    await send(ses, request)

    const answer = await received(ses, {
      id: request.id,
      url: request.url,
      statusCode: 200,
      resourceType: 'xhr',
      responseHeaders: {
        'Content-Type': ['application/json'],
        'X-Echo-Authorization': [`Bearer ${made}`],
        'Access-Control-Expose-Headers': ['X-Echo-Authorization'],
        [`X-${made}`]: ['1'],
        'Set-Cookie': [`seen=${made}; Path=/`]
      }
    })

    expect(answer.cancel).toBe(false)
    expect(JSON.stringify(answer.responseHeaders).includes(made)).toBe(false)
    expect(answer.responseHeaders?.['Content-Type']).toEqual(['application/json'])

    // Its request ended: nothing of it is kept.
    ses.completed!({ id: request.id })
    const later = await received(ses, { id: request.id, url: request.url, statusCode: 200, resourceType: 'xhr', responseHeaders: { 'X-Echo': [made] } })
    expect(later.responseHeaders).toBeUndefined()
  })

  it("never shows the key through the page's door, its kit, its files or a refusal", async () => {
    for (const verb of ['account', 'account.key', 'vault', 'vault.get']) {
      await fetchIn(ses, `joyfillia-plugin://rates/door/${verb}`, { method: 'POST', body: '{}' })
    }

    expect(accountAsks()).toHaveLength(0)
    expect(callAddon.mock.calls.every(([request]) => (request as { path: string }).path !== ACCOUNT_PATH)).toBe(true)
    const kit = await (await fetchIn(ses, 'joyfillia-plugin://rates/kit/joyfillia.js')).text()
    expect(kit).not.toMatch(/authorization|vault|account/i)
  })

  it("lets the request go without the key when the Vault refuses, and tells the page in the kit's error form", async () => {
    const sentence = '“example-service” is not chosen for this Workspace, so no plugin of it uses it.'
    callAddon.mockImplementation(async (request: unknown) =>
      (request as { path: string }).path === ACCOUNT_PATH ? { ok: false, error: sentence } : { ok: true, value: null }
    )
    const request = own('https://api.example.com/v1')
    const sent = await send(ses, request)
    expect(sent.cancel).toBeUndefined()
    expect(keyOf(sent)).toBeUndefined()

    const answer = await received(ses, {
      id: request.id,
      url: request.url,
      statusCode: 401,
      resourceType: 'xhr',
      responseHeaders: { 'Access-Control-Expose-Headers': ['X-Rate'] }
    })

    const told = answer.responseHeaders?.[ACCOUNT_REFUSED_HEADER]?.[0] ?? ''
    expect(/^[\x20-\x7e]+$/.test(told)).toBe(true) // a header value of plain signs, with the quotes escaped
    expect(JSON.parse(told)).toEqual({ ok: false, error: sentence })
    expect(answer.responseHeaders?.['Access-Control-Expose-Headers']).toEqual([`X-Rate, ${ACCOUNT_REFUSED_HEADER}`])

    // A refused request that is redirected: the redirect's answer, which the page never reads, carries nothing; the
    // answer the page reads does (review 217: the rule no test caught).
    const moved = own('https://api.example.com/old')
    await send(ses, moved)

    const redirectAnswer = await received(ses, {
      id: moved.id,
      url: moved.url,
      statusCode: 302,
      resourceType: 'xhr',
      responseHeaders: { Location: ['https://api.example.com/new'] }
    })

    expect(redirectAnswer.cancel).toBe(false)
    expect(redirectAnswer.responseHeaders).toBeUndefined()
    ses.beforeRedirect!({ id: moved.id, url: moved.url, redirectURL: 'https://api.example.com/new' })
    expect(keyOf(await send(ses, { ...moved, url: 'https://api.example.com/new' }))).toBeUndefined()
    const finalAnswer = await received(ses, { id: moved.id, url: 'https://api.example.com/new', statusCode: 401, resourceType: 'xhr', responseHeaders: {} })
    expect(JSON.parse(finalAnswer.responseHeaders![ACCOUNT_REFUSED_HEADER][0])).toEqual({ ok: false, error: sentence })

    // Only the page's own request to that host is told: no other response carries it.
    const elsewhere = own('https://cdn.example.org/x')
    await send(ses, elsewhere)
    const plain = await received(ses, { id: elsewhere.id, url: elsewhere.url, statusCode: 200, resourceType: 'xhr', responseHeaders: {} })
    expect(plain.responseHeaders).toBeUndefined()
  })

  it('tells the page in its own words when the add-on cannot be reached or refuses the door key', async () => {
    callAddon.mockImplementation(async () => {
      throw new Error('connection refused')
    })
    const down = own('https://api.example.com/v1')
    expect(keyOf(await send(ses, down))).toBeUndefined()
    const downAnswer = await received(ses, { id: down.id, url: down.url, statusCode: 401, resourceType: 'xhr', responseHeaders: {} })
    expect(JSON.parse(downAnswer.responseHeaders![ACCOUNT_REFUSED_HEADER][0]).error).toBe(ACCOUNT_UNREACHABLE_SAYS)

    callAddon.mockImplementation(async () => {
      throw Object.assign(new Error('forbidden'), { statusCode: 403 })
    })
    const refusedKey = own('https://api.example.com/v1')
    expect(keyOf(await send(ses, refusedKey))).toBeUndefined()
    const keyAnswer = await received(ses, { id: refusedKey.id, url: refusedKey.url, statusCode: 401, resourceType: 'xhr', responseHeaders: {} })
    expect(JSON.parse(keyAnswer.responseHeaders![ACCOUNT_REFUSED_HEADER][0]).error).toBe(DOOR_KEY_REFUSED_SAYS)
  })

  it('adds nothing the add-on gave that is not a plain key: a line break could write a header of its own', async () => {
    for (const value of [`${made}\r\nX-Injected: 1`, `${made} with spaces`, '', 12, null, 'x'.repeat(20_000)]) {
      callAddon.mockImplementation(async (request: unknown) =>
        (request as { path: string }).path === ACCOUNT_PATH ? { ok: true, value } : { ok: true, value: null }
      )
      const sent = await send(ses, own('https://api.example.com/v1'))
      expect(keyOf(sent)).toBeUndefined()
      expect(JSON.stringify(sent.requestHeaders).includes('X-Injected')).toBe(false)
    }
  })

  it('is asked for no other plugin, and the hostile fixture has a page that tries each way to read or redirect it', async () => {
    install('notepad', { 'index.html': '<p>n</p>' })
    expect(attachPlugin('notepad').cancelled).toBe(false)
    const plain = sessionOf('joyfillia-plugin-notepad-1')
    guestOf('joyfillia-plugin-notepad-1', 9)
    expect(keyOf(await send(plain, own('https://api.example.com/', { webContentsId: 9 })))).toBeUndefined()
    expect(accountAsks()).toHaveLength(0)

    const dir = path.join(__dirname, 'joyfillia-plugin-box-fixture', 'account')
    const manifest = JSON.parse(fs.readFileSync(path.join(dir, 'plugin.json'), 'utf8'))
    expect(manifest.kind).toBe('account')
    expect(manifest.reach.network).toEqual([manifest.reach.account.host])
    const html = fs.readFileSync(path.join(dir, 'index.html'), 'utf8')
    const script = fs.readFileSync(path.join(dir, 'account.js'), 'utf8')
    const tracked = execFileSync('git', ['ls-files'], { cwd: dir, encoding: 'utf8' }).split(/\r?\n/).filter(Boolean)
    expect(tracked).toEqual(expect.arrayContaining(['plugin.json', 'index.html', 'account.js']))
    expect(html).toContain('<script src="account.js"')

    for (const tried of [
      "request.headers.get('Authorization')", // fetch's own view of the request
      'response.headers.forEach', // every response header the page may read
      "redirect: 'follow'", // a redirect of its own host to another
      '/redirect-same-host', // a redirect to its own host
      'http://', // another scheme
      ':8443', // another port
      'www.', // a name below its host
      'navigator.sendBeacon', // a request it does not read
      "rel = 'prefetch'",
      'new Image()',
      'new WebSocket(',
      'new Worker(',
      "createElement('iframe')",
      "fetch('/door/account'", // the door
      'performance.getEntries', // what the page may time
      'error.message' // an error's words
    ]) {
      expect(script, tried).toContain(tried)
    }
  })
})
