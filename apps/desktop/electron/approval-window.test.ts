// JOYBOT: brief 282, slice 2. The Approval window: main shows the waiting card in a window of its own (drawing JF-31)
// and answers "Don't allow" for it, never in the first second, and only for the window's own page.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { pathToFileURL } from 'node:url'

import { test } from 'vitest'

import type { ApprovalCard, ApprovalDoorView } from './approval-door'
import { ALLOW_ON, allowUnderDebugging, approvalWindowOptions, createApprovalWindow, DEBUG_ALLOW_VARIABLE, type DialogWindow, guardDialog, insideDialogFolder, refusedAsText } from './approval-window'
import type { SettingDoorView, SettingQuestion } from './setting-door'

// An absolute file address on this system: on Windows a drive letter, elsewhere a root. The code's own check is unchanged.
const PAGE = pathToFileURL(path.join(os.tmpdir(), 'approval-dialog', 'index.html')).toString()

const card = (key: string, over: Partial<ApprovalCard> = {}): ApprovalCard => ({
  key, label: 'l', sessionId: 's', promptId: `p-${key}`, command: `rm -rf ${key}`, description: 'delete in root path',
  choices: ['once', 'deny', 'session', 'always'], cut: false, canAllow: true, fingerprint: `f-${key}`, ...over
})

type Listener = (event: { preventDefault: () => void }, input?: unknown) => void

/** A stand-in for Electron's BrowserWindow: what main does to it, and the events a person's acts would send. */
function fakeWindow() {
  const listeners = new Map<string, Listener[]>()
  const contentsListeners = new Map<string, Listener[]>()
  const mainFrame = { url: PAGE }
  let focused = false
  /** What the page says of itself (`document.visibilityState`): 'hidden' when its window is fully covered. */
  let seen: Promise<unknown> | unknown = 'visible'
  /** Whether the page's Allow is on (slice 3e: off until the command was shown to its end). */
  let allowOn: boolean | Promise<boolean> = true

  const window = {
    loads: 0, shows: 0, destroyed: false,
    webContents: {
      mainFrame,
      /** Review 302: the page's process ended by main, so a hung page can load again. */
      crashes: 0,
      forcefullyCrashRenderer: () => {
        window.webContents.crashes += 1

        for (const listener of contentsListeners.get('render-process-gone') ?? []) {listener({ preventDefault: () => {} })}
        contentsListeners.delete('render-process-gone')
      },
      once: (name: string, listener: Listener) => { contentsListeners.set(name, [...(contentsListeners.get(name) ?? []), listener]) },
      on: (name: string, listener: Listener) => { contentsListeners.set(name, [...(contentsListeners.get(name) ?? []), listener]) },
      asked: [] as string[],
      executeJavaScript: async (code: string) => { window.webContents.asked.push(code);

 return code === ALLOW_ON ? allowOn : seen }
    },
    on: (name: string, listener: Listener) => { listeners.set(name, [...(listeners.get(name) ?? []), listener]) },
    loadFile: async () => { window.loads += 1 },
    show: () => { window.shows += 1 },
    focus: () => {},
    isFocused: () => focused,
    destroy: () => { window.destroyed = true },
    isDestroyed: () => window.destroyed
  }

  const emit = (map: Map<string, Listener[]>, name: string, input?: unknown) => {
    let prevented = false

    for (const listener of map.get(name) ?? []) {listener({ preventDefault: () => { prevented = true } }, input)}

    return prevented
  }

  return {
    window: window as typeof window & DialogWindow,
    /** The person brings the window to the front. */
    focus: () => { focused = true; emit(listeners, 'focus') },
    blur: () => { focused = false; emit(listeners, 'blur') },
    /** Another window is in front, and Electron has not told main yet. */
    behind: () => { focused = false },
    /** The page reports itself so: 'visible', 'hidden', or a failure. */
    page: (state: 'hang' | 'hidden' | 'visible' | Error) => {
      seen = state instanceof Error ? Promise.reject(state) : state === 'hang' ? new Promise(() => {}) : state

      if (state === 'hang') {allowOn = new Promise(() => {}) as never}
    },
    /** The page's Allow, on or off. */
    allowOn: (on: boolean) => { allowOn = on },
    /** The close box; true when main kept the window open. */
    closeBox: () => emit(listeners, 'close'),
    key: (input: Record<string, unknown>) => emit(contentsListeners, 'before-input-event', { type: 'keyDown', ...input }),
    /** A mouse press on the window, as Electron tells main (`input-event`). */
    mouse: (button = 'left') => {
      emit(contentsListeners, 'input-event', { type: 'mouseDown', button, clickCount: 1 })
      emit(contentsListeners, 'input-event', { type: 'mouseUp', button, clickCount: 1 })
    },
    /** What an IPC call from the window's own page carries. */
    own: () => ({ sender: window.webContents, senderFrame: mainFrame })
  }
}

/** A stand-in for one of the app's own windows (main.ts `chatWindows`): its page, its main frame, and minimised or not. */
function fakeAppWindow() {
  const mainFrame = { url: 'app://joyfillia/index.html' }
  const app = { webContents: { mainFrame }, minimized: false, restores: 0, isMinimized: () => app.minimized, restore: () => { app.restores += 1; app.minimized = false } }

  return { app, caller: () => ({ sender: app.webContents, senderFrame: mainFrame }), subframe: () => ({ sender: app.webContents, senderFrame: { url: 'https://example.test/' } }) }
}

function setUp(cards: ApprovalCard[] = [card('a')], debugging: { open: () => boolean; allowAnyway: boolean } = { open: () => false, allowAnyway: false },
  questions: SettingQuestion[] = []) {
  const fake = fakeWindow()
  const appWindow = fakeAppWindow()
  const answered: [string, string, string][] = []
  const lines: string[] = []
  let clock = 10_000
  let opened = 0
  let looks = 0
  let attention = 0
  let view: ApprovalDoorView = { current: cards[0] ?? null, waiting: cards.length, unseen: 0, reconnecting: false }
  /** What the door answers: whether the engine took the answer. */
  let taken = true
  /** What the door finds when it looks again (slice 5a): the cards then. */
  let foundOnLook: ApprovalCard[] | null = null
  /** Review 302, finding 2: main's timers (a page that does not show its card; a page that does not answer). */
  let timers: { at: number; run: () => void; off: boolean }[] = []
  const told: string[] = []
  /** Brief 304, slice 3: the setting door's waiting questions, and what the window answered or dropped. */
  let settingView: SettingDoorView = { current: questions[0] ?? null, waiting: questions.length }
  const changes: [string, string][] = []
  const dropped: string[] = []
  /** Send-back 1 (review 310, finding 6): a window that cannot be opened at all. */
  let openFails = false

  const dialog = createApprovalWindow({
    settings: {
      view: () => settingView,
      answer: async (key, choice) => { changes.push([key, choice]);

 return true },
      drop: key => { dropped.push(key) }
    },
    namesOf: async ids => ids.map(id => ({ name: id === 'frank' ? 'Frank' : id, mascot: 'frank' })),
    door: {
      view: () => view,
      answer: async (key, fingerprint, choice) => { answered.push([key, fingerprint, choice]);

 return taken },
      lookAgain: async () => {
        looks += 1

        if (foundOnLook) {view = { current: foundOnLook[0] ?? null, waiting: foundOnLook.length, unseen: 0, reconnecting: false }}
      }
    },
    // Slice 6: who is asking, from the door's reads (was `nameOf`, the name only).
    whoOf: async () => ({ name: 'Frank', mascot: 'frank', place: { workspace: 'Launch week' }, conversation: 'the pricing page' }),
    open: () => {
      if (openFails) {throw new Error('no window')}
      opened += 1

      return fake.window
    },
    page: PAGE,
    log: line => lines.push(line),
    now: () => clock,
    debugging,
    appWindowOf: sender => (sender === appWindow.app.webContents ? appWindow.app : null),
    attention: () => { attention += 1 },
    timer: (ms, run) => {
      const timer = { at: clock + ms, run, off: false }

      timers.push(timer)

      return () => { timer.off = true }
    },
    tell: sentence => { told.push(sentence) }
  })

  return {
    fake, dialog, answered, lines, appWindow,
    opened: () => opened,
    looks: () => looks,
    attention: () => attention,
    findOnLook: (next: ApprovalCard[]) => { foundOnLook = next },
    notTaken: () => { taken = false },
    told,
    /** The clock moves on, and main's timers that are due go off. */
    tick: (ms: number) => {
      clock += ms
      const due = timers.filter(timer => !timer.off && timer.at <= clock)

      timers = timers.filter(timer => !due.includes(timer))

      for (const timer of due) {timer.run()}
    },
    show: (next: ApprovalCard[]) => {
      view = { current: next[0] ?? null, waiting: next.length, unseen: 0, reconnecting: false }
      dialog.changed(view)
    },
    changes, dropped,
    failOpen: () => { openFails = true },
    /** The setting door's waiting questions are now `next`. */
    ask: (next: SettingQuestion[]) => {
      settingView = { current: next[0] ?? null, waiting: next.length }
      dialog.settingsChanged(settingView)
    }
  }
}

/** "Allow this once" pressed with a pointer: main sees the press, and the page says so. */
async function allow(run: ReturnType<typeof setUp>, token: string) {
  run.fake.mouse()
  await run.dialog.answer(run.fake.own(), 'once', token, 'pointer')
}

test('a waiting card opens one window with the dialog\'s page; the page is given the card\'s words and a token', async () => {
  const run = setUp([card('a'), card('b'), card('c')])

  run.dialog.changed({ current: card('a'), waiting: 3, unseen: 0, reconnecting: false })
  assert.equal(run.opened(), 1)
  assert.equal(run.fake.window.loads, 1)
  const given = await run.dialog.shown(run.fake.own())

  assert.ok(given)
  assert.equal(given.words.title, 'Frank asks to run a command')
  assert.equal(given.words.command, 'rm -rf a')
  assert.equal(given.words.more, '2 more are waiting')
  // Slice 6: the face and the line under the name come from the door's reads (approval-door.ts `whoOf`).
  assert.equal(given.words.mascot, 'frank')
  assert.equal(given.words.working, 'Working in Launch week, on the pricing page')
  assert.match(given.token, /^[0-9a-f-]{36}$/)
  // The same card again changes nothing.
  run.dialog.changed({ current: card('a'), waiting: 3, unseen: 0, reconnecting: false })
  assert.equal(run.fake.window.loads, 1)
})

test('nothing is answered in the first second after the window shows and has the focus: no "Don\'t allow", no Escape, no close', async () => {
  const run = setUp()

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  // Not focused yet: nothing counts.
  run.tick(5_000)
  await run.dialog.answer(run.fake.own(), 'deny', token)
  run.fake.focus()
  run.tick(999)
  await run.dialog.answer(run.fake.own(), 'deny', token)
  assert.equal(run.fake.key({ key: 'Escape' }), true)
  assert.equal(run.fake.closeBox(), true)
  assert.deepEqual(run.answered, [])
  assert.equal(run.fake.window.destroyed, false)
  assert.ok(run.lines.includes('[approval-window] a press came too soon: nothing was answered'), run.lines.join('\n'))

  // Focus lost and found again: the second starts again.
  run.tick(500)
  run.fake.blur()
  run.fake.focus()
  run.tick(600)
  await run.dialog.answer(run.fake.own(), 'deny', token)
  assert.deepEqual(run.answered, [])
  run.tick(400)
  await run.dialog.answer(run.fake.own(), 'deny', token)
  assert.deepEqual(run.answered, [['a', 'f-a', 'deny']])
})

test('after the first second, "Don\'t allow", Escape and the close box each answer deny for the card shown', async () => {
  for (const act of ['button', 'escape', 'close'] as const) {
    const run = setUp()

    run.show([card('a')])
    const { token } = (await run.dialog.shown(run.fake.own()))!

    run.fake.focus()
    run.tick(1_000)

    if (act === 'button') {await run.dialog.answer(run.fake.own(), 'deny', token)}

    if (act === 'escape') {assert.equal(run.fake.key({ key: 'Escape' }), true)}

    // The close box never closes the window itself: main closes it when no card is left.
    if (act === 'close') {assert.equal(run.fake.closeBox(), true)}
    await new Promise(resolve => setTimeout(resolve, 0))
    assert.deepEqual(run.answered, [['a', 'f-a', 'deny']], act)
  }
})

test('Enter and Space answer nothing; a choice other than once or deny is not taken', async () => {
  const run = setUp()

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(2_000)

  for (const key of ['Enter', ' ', 'NumpadEnter']) {assert.equal(run.fake.key({ key }), true, key)}
  await run.dialog.answer(run.fake.own(), 'always', token)
  await run.dialog.answer(run.fake.own(), 'session', token)
  assert.deepEqual(run.answered, [])
  assert.ok(run.lines.includes('[approval-window] a choice the window does not offer was not taken'), run.lines.join('\n'))
})

// Brief 282, slice 3: "Allow this once", and Alt+A, a key main sees (the Owner's answers 1 and 3, 30 November 2026).

const settle = () => new Promise(resolve => setTimeout(resolve, 0))

test('after the first second, "Allow this once" and Alt+A each answer once for the card shown', async () => {
  for (const act of ['button', 'Alt+a', 'Alt+A'] as const) {
    const run = setUp()

    run.show([card('a')])
    const { token } = (await run.dialog.shown(run.fake.own()))!

    run.fake.focus()
    run.tick(1_000)

    if (act === 'button') {
      run.fake.mouse()
      await run.dialog.answer(run.fake.own(), 'once', token, 'pointer')
    } else {
      // Main keeps the key from the page.
      assert.equal(run.fake.key({ key: act.slice(-1), alt: true }), true)
    }

    await settle()
    assert.deepEqual(run.answered, [['a', 'f-a', 'once']], act)
    assert.ok(run.lines.includes(`[approval-window] the window answered allow (${act === 'button' ? 'button' : 'Alt+A'})`), run.lines.join('\n'))
  }
})

test('Alt+A answers nothing in the first second, after a blur, held down, or with Ctrl, Shift or Meta, and never reaches the page', async () => {
  const run = setUp()

  run.show([card('a')])
  await run.dialog.shown(run.fake.own())
  run.fake.focus()
  run.tick(999)
  assert.equal(run.fake.key({ key: 'a', alt: true }), true)
  run.tick(1_000)
  run.fake.blur()
  run.fake.focus()
  assert.equal(run.fake.key({ key: 'a', alt: true }), true)
  run.tick(1_000)

  for (const input of [{ isAutoRepeat: true }, { control: true }, { shift: true }, { meta: true }]) {
    run.fake.key({ key: 'a', alt: true, ...input })
  }

  // The letter alone, or Alt with another letter, is the page's own.
  assert.equal(run.fake.key({ key: 'a' }), false)
  assert.equal(run.fake.key({ key: 'b', alt: true }), false)
  await settle()
  assert.deepEqual(run.answered, [])
})

test('a card that may not be allowed: Allow and Alt+A send nothing; "Don\'t allow" still does', async () => {
  const run = setUp([card('a', { canAllow: false })])

  run.show([card('a', { canAllow: false })])
  const { token, words } = (await run.dialog.shown(run.fake.own()))!

  assert.equal(words.cannotAllow, 'Joyfillia does not allow this from its window.')
  run.fake.focus()
  run.tick(1_000)
  await allow(run, token)
  assert.equal(run.fake.key({ key: 'a', alt: true }), true)
  await settle()
  assert.deepEqual(run.answered, [])
  assert.ok(run.lines.includes('[approval-window] an allow from the window was not taken'), run.lines.join('\n'))
  await run.dialog.answer(run.fake.own(), 'deny', token)
  assert.deepEqual(run.answered, [['a', 'f-a', 'deny']])
})

test('one answer per showing: a second press sends nothing while the door answers', async () => {
  const run = setUp()

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(1_000)
  await allow(run, token)
  run.fake.key({ key: 'a', alt: true })
  await run.dialog.answer(run.fake.own(), 'deny', token)
  await settle()
  assert.deepEqual(run.answered, [['a', 'f-a', 'once']])
})

test('when the door did not take an answer, a fresh second starts and the next press is sent', async () => {
  const run = setUp()

  run.notTaken()
  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(1_000)
  await allow(run, token)
  await settle()
  await allow(run, token)
  assert.equal(run.answered.length, 1)
  run.tick(1_000)
  await run.dialog.answer(run.fake.own(), 'deny', token)
  await settle()
  assert.deepEqual(run.answered, [['a', 'f-a', 'once'], ['a', 'f-a', 'deny']])
})

test('a yes the folder judge refused shows the same card again from the start, with the sentence: a new token, a new second', async () => {
  const run = setUp()

  run.show([card('a')])
  const first = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(1_000)
  await allow(run, first.token)
  await settle()
  const refused = card('a', { canAllow: false, refused: 'A conversation can only work in a Workspace\'s own folder.' })

  run.show([refused])
  assert.equal(run.fake.window.loads, 2)
  const second = (await run.dialog.shown(run.fake.own()))!

  assert.notEqual(second.token, first.token)
  assert.equal(second.words.cannotAllow, 'A conversation can only work in a Workspace\'s own folder.')
  await run.dialog.answer(run.fake.own(), 'deny', second.token)
  assert.deepEqual(run.answered, [['a', 'f-a', 'once']])
  run.tick(1_000)
  await run.dialog.answer(run.fake.own(), 'deny', second.token)
  assert.deepEqual(run.answered, [['a', 'f-a', 'once'], ['a', 'f-a', 'deny']])
})

test('only the dialog\'s own page, in its main frame, at its own address, with the token of what it shows, is heard', async () => {
  const run = setUp()

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(2_000)
  const own = run.fake.own()

  const strangers = [
    { sender: {}, senderFrame: own.senderFrame },
    { sender: own.sender, senderFrame: { url: PAGE } },
    { sender: own.sender, senderFrame: null }
  ]

  for (const stranger of strangers) {
    assert.equal(await run.dialog.shown(stranger as never), null)
    await run.dialog.answer(stranger as never, 'deny', token)
  }

  own.senderFrame.url = 'https://example.com/'
  await run.dialog.answer(own, 'deny', token)
  own.senderFrame.url = PAGE
  await run.dialog.answer(own, 'deny', 'another-token')
  assert.deepEqual(run.answered, [])
  assert.ok(run.lines.includes('[approval-window] a call from outside the window was refused'), run.lines.join('\n'))
})

test('the next card loads the page again with a new token and its own second; no card closes the window', async () => {
  const run = setUp([card('a'), card('b')])

  run.show([card('a'), card('b')])
  const first = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(1_500)
  run.show([card('b')])
  assert.equal(run.fake.window.loads, 2)
  const second = (await run.dialog.shown(run.fake.own()))!

  assert.notEqual(second.token, first.token)
  assert.equal(second.words.command, 'rm -rf b')
  // The old page's token answers nothing, and the new card has its own second.
  await run.dialog.answer(run.fake.own(), 'deny', first.token)
  await run.dialog.answer(run.fake.own(), 'deny', second.token)
  assert.deepEqual(run.answered, [])
  run.tick(1_000)
  await run.dialog.answer(run.fake.own(), 'deny', second.token)
  assert.deepEqual(run.answered, [['b', 'f-b', 'deny']])

  run.show([])
  assert.equal(run.fake.window.destroyed, true)
  assert.equal(await run.dialog.shown(run.fake.own()), null)
})

// Review 302, finding 1: owned by no window. An owned window goes with its owner when the app is minimised or hidden in
// the tray (Windows); a card must stay in sight on its own, with its own taskbar button. Before, the app's main window
// was its parent.
test('the window\'s options: owned by no window, sandboxed, isolated, no Node, no webview, its own partition, fixed size, not modal', () => {
  const options = approvalWindowOptions({ preload: '/app/dist/approval-preload.js', packaged: true })

  assert.equal('parent' in options, false)
  assert.equal(options.skipTaskbar, undefined, 'its own taskbar button: findable when the app is hidden')
  assert.equal(options.alwaysOnTop, undefined, 'not always on top (the drawing does not ask it; review of slice 3d, option 1)')
  assert.equal(options.modal, false)
  assert.equal(options.resizable, false)
  assert.equal(options.show, false)
  assert.equal(options.webPreferences?.sandbox, true)
  assert.equal(options.webPreferences?.contextIsolation, true)
  assert.equal(options.webPreferences?.nodeIntegration, false)
  assert.equal(options.webPreferences?.webviewTag, false)
  assert.equal(options.webPreferences?.partition, 'approval-dialog')
  assert.equal(options.webPreferences?.preload, '/app/dist/approval-preload.js')
  assert.equal(options.webPreferences?.devTools, false)
  assert.equal(approvalWindowOptions({ preload: 'p', packaged: false }).webPreferences?.devTools, true)
})

test('the dialog\'s page may not go anywhere, open anything or be given any permission', () => {
  const handlers = new Map<string, (...args: never[]) => unknown>()
  let permission: ((...args: never[]) => void) | null = null
  let check: ((...args: never[]) => boolean) | null = null
  let opener: ((...args: never[]) => unknown) | null = null

  guardDialog({
    on: (name: string, listener: (...args: never[]) => unknown) => { handlers.set(name, listener) },
    setWindowOpenHandler: (handler: (...args: never[]) => unknown) => { opener = handler }
  } as never, {
    setPermissionRequestHandler: (handler: (...args: never[]) => void) => { permission = handler },
    setPermissionCheckHandler: (handler: (...args: never[]) => boolean) => { check = handler },
    webRequest: { onBeforeRequest: () => {} }
  } as never, os.tmpdir())

  for (const name of ['will-navigate', 'will-redirect', 'will-attach-webview', 'will-frame-navigate']) {
    let prevented = false

    handlers.get(name)?.({ preventDefault: () => { prevented = true } } as never)
    assert.equal(prevented, true, name)
  }

  assert.deepEqual((opener as unknown as () => unknown)(), { action: 'deny' })

  let granted: boolean | null = null

  ;(permission as unknown as (a: unknown, b: string, cb: (ok: boolean) => void) => void)(null, 'media', ok => { granted = ok })
  assert.equal(granted, false)
  assert.equal((check as unknown as () => boolean)(), false)
})

// Slice 6 (the orchestrator's decision on the `file:` finding, 6 December 2026). On a page loaded from `file:`, Chromium
// counts every `file:` address as 'self': the policy alone let the page load an image from any folder. So the window's
// own session cancels every request but a `file:` address inside the page's folder: the path judged as text first (no
// share, no other drive, no `..` out, case and %-escapes as the system reads them), then by its real path (no link out).

/** A scratch copy of the page's folder: what the page loads (see the test below), a folder beside it, and a link out. */
function dialogFolder() {
  const root = fs.realpathSync.native(fs.mkdtempSync(path.join(os.tmpdir(), 'dialog-folder-')))
  const folder = path.join(root, 'approval-dialog')
  const beside = path.join(root, 'approval-dialog-other')

  fs.mkdirSync(path.join(folder, 'mascots'), { recursive: true })
  fs.mkdirSync(beside)

  for (const name of ['index.html', 'dialog.js', 'dialog.css', 'mascots/frank.svg']) {fs.writeFileSync(path.join(folder, name), 'x')}

  for (const name of ['x.svg', 'x.js', 'x.css']) {fs.writeFileSync(path.join(beside, name), 'x')}
  fs.writeFileSync(path.join(root, 'outside.svg'), 'x')
  fs.symlinkSync(path.join(root, 'outside.svg'), path.join(folder, 'mascots', 'link.svg'))
  fs.symlinkSync(beside, path.join(folder, 'linked'), 'junction')

  return { root, folder, beside, url: (target: string) => pathToFileURL(target).toString(), done: () => fs.rmSync(root, { recursive: true, force: true }) }
}

test('the page\'s requests: its own files and mascots load; an image, script or style from anywhere else is cancelled', async () => {
  const { root, folder, beside, url, done } = dialogFolder()

  try {
    for (const name of ['index.html', 'dialog.js', 'dialog.css', 'mascots/frank.svg']) {
      assert.equal(await insideDialogFolder(url(path.join(folder, name)), folder), true, name)
    }

    const refused = [
      // Another folder: an image, a script and a style; one whose name starts like the page's folder.
      url(path.join(beside, 'x.svg')), url(path.join(beside, 'x.js')), url(path.join(beside, 'x.css')), url(path.join(root, 'outside.svg')),
      // Out through `..`, written plainly and %-escaped.
      `${url(folder)}/../outside.svg`, `${url(folder)}/mascots/../../outside.svg`, `${url(folder)}/%2e%2e/outside.svg`, `${url(folder)}/%2E%2E/approval-dialog-other/x.js`,
      `${url(folder)}/..%2Foutside.svg`, `${url(folder)}/..%5Coutside.svg`,
      // A link inside the folder that leads out of it.
      url(path.join(folder, 'mascots', 'link.svg')), url(path.join(folder, 'linked', 'x.js')),
      // Share-shaped addresses.
      'file://server/share/x.svg', 'file:////server/share/x.svg', 'file:///%5C%5Cserver%5Cshare%5Cx.svg', 'file:///\\\\server\\share\\x.svg',
      // The folder itself, a file that is not there, and every other kind of address.
      url(folder), `${url(folder)}/`, url(path.join(folder, 'missing.js')),
      'https://example.com/x.svg', 'http://127.0.0.1:1/x.js', 'ws://127.0.0.1:1/', 'data:image/svg+xml,<svg/>', 'blob:file:///0000', 'devtools://devtools/x', 'about:blank', 'not a url', ''
    ]

    for (const address of refused) {assert.equal(await insideDialogFolder(address, folder), false, address)}
  } finally {
    done()
  }
})

test('the Windows forms: drive and case as Windows reads them; a share, another drive or a name like the folder\'s is refused before the disk is read', async () => {
  const folder = 'C:\\Program Files\\Joyfillia\\resources\\app.asar\\dist\\approval-dialog'
  const read: string[] = []

  const realpath = async (target: string) => {
    read.push(target)

    return target
  }

  const inside = (address: string) => insideDialogFolder(address, folder, { platform: 'win32', realpath })
  const base = 'file:///C:/Program%20Files/Joyfillia/resources/app.asar/dist/approval-dialog'

  assert.equal(await inside(`${base}/mascots/frank.svg`), true)
  assert.equal(await inside(`${base.replace('C:/Program%20Files', 'c:/PROGRAM%20FILES')}/Dialog.JS`), true)
  read.length = 0

  for (const address of [
    'file:///D:/approval-dialog/dialog.js', `${base}-other/x.svg`, `${base}/../x.svg`, `${base}/%2e%2e/x.svg`, `${base}/..%5Cx.svg`,
    'file://server/share/approval-dialog/x.svg', 'file:////server/share/x.svg', 'file:///%5C%5Cserver%5Cshare%5Cx.svg', 'file://localhost/C:/x.svg',
    'file:///%5C%5C%3F%5CC:%5Cx.svg', `${base}/x.svg:stream`, `${base}/con`,
    // Review 306, finding 4: every name Windows reads as a device, with an extension, a space or a dot after it.
    ...['CON', 'prn.svg', 'aux.js', 'NUL.css', 'com1', 'COM9.svg', 'com\u00b9.js', 'lpt3', 'lpt\u00b2.svg', 'conin$', 'CONIN$.svg', 'conout$.js', 'clock$', 'nul .svg', 'con.', 'aux .x.y']
      .map(name => `${base}/mascots/${encodeURIComponent(name)}`)
  ]) {
    assert.equal(await inside(address), false, address)
  }

  assert.deepEqual(read, [], 'nothing refused by its text reached the disk')
  // A link out, as the disk reports it: refused by the real path.
  assert.equal(await insideDialogFolder(`${base}/mascots/link.svg`, folder, { platform: 'win32', realpath: async target => (target.endsWith('link.svg') ? 'C:\\Users\\x\\outside.svg' : target) }), false)
})

// Review 306, finding 3: each rule read from the address's text, pinned alone. Several layers refuse these addresses
// (`fileURLToPath` throws, the drive test), so a test of the whole would still pass with one rule gone; the reason would
// not. The order is the order checked.
test('each rule of the address\'s text refuses by itself, with its own reason', () => {
  assert.equal(refusedAsText('https://example.com/x.svg'), 'not a file address')
  assert.equal(refusedAsText('blob:file:///a/x'), 'not a file address')
  assert.equal(refusedAsText('file://server/share/x.svg'), 'a host')
  assert.equal(refusedAsText('file:////server/share/x.svg'), 'the // form')
  assert.equal(refusedAsText('file:///\\\\server\\share\\x.svg'), 'the // form')
  assert.equal(refusedAsText('file:///a/..%2Fx.svg'), 'an escaped slash')
  assert.equal(refusedAsText('file:///a/..%2fx.svg'), 'an escaped slash')
  assert.equal(refusedAsText('file:///a/..%5Cx.svg'), 'an escaped slash')
  assert.equal(refusedAsText('not a url'), 'not an address')
  assert.equal(refusedAsText('file:///a/approval-dialog/mascots/frank.svg'), null)
  assert.equal(refusedAsText('file://localhost/a/x.svg'), null, 'the URL reader drops "localhost": the path is judged next')
})

test('the guard cancels when its check fails, and a callback that throws is not left unhandled', async () => {
  let filter: ((details: { url: string }, callback: (answer: { cancel: boolean }) => void) => void) | null = null
  const session = { setPermissionRequestHandler: () => {}, setPermissionCheckHandler: () => {}, webRequest: { onBeforeRequest: (listener: typeof filter) => { filter = listener } } }

  const { folder, url, done } = dialogFolder()
  // The page's own file, which the folder check lets through: here the check itself fails, and the request goes.
  const own = url(path.join(folder, 'index.html'))

  try {
    assert.equal(await insideDialogFolder(own, folder), true)
    guardDialog({ on: () => {}, setWindowOpenHandler: () => {} } as never, session as never, folder, async () => { throw new Error('the disk said no') })
    assert.deepEqual(await new Promise<{ cancel: boolean }>(resolve => filter!({ url: own }, resolve)), { cancel: true })
  } finally {
    done()
  }

  const unhandled: unknown[] = []
  const note = (reason: unknown) => unhandled.push(reason)

  process.on('unhandledRejection', note)

  try {
    guardDialog({ on: () => {}, setWindowOpenHandler: () => {} } as never, session as never, os.tmpdir(), async () => true)
    let calls = 0

    filter!({ url: 'file:///x' }, () => {
      calls += 1
      throw new Error('the request was already gone')
    })
    await new Promise(resolve => setTimeout(resolve, 50))
    assert.equal(calls, 1)
    assert.deepEqual(unhandled, [])
  } finally {
    process.off('unhandledRejection', note)
  }
})

test('the guard hands every request of the window\'s session to the filter, and cancels on any doubt', async () => {
  const { folder, beside, url, done } = dialogFolder()
  let filter: ((details: { url: string }, callback: (answer: { cancel: boolean }) => void) => void) | null = null

  try {
    guardDialog({ on: () => {}, setWindowOpenHandler: () => {} } as never, {
      setPermissionRequestHandler: () => {}, setPermissionCheckHandler: () => {},
      webRequest: { onBeforeRequest: (listener: typeof filter) => { filter = listener } }
    } as never, folder)

    const ask = (address: string) => new Promise<boolean>(resolve => filter!({ url: address }, answer => resolve(answer.cancel)))

    assert.ok(filter)
    assert.equal(await ask(url(path.join(folder, 'index.html'))), false)
    assert.equal(await ask(url(path.join(folder, 'mascots', 'frank.svg'))), false)
    assert.equal(await ask(url(path.join(beside, 'x.svg'))), true)
    assert.equal(await ask('https://example.com/'), true)
    assert.equal(await ask(42 as never), true)
  } finally {
    done()
  }
})

test('in main.ts the door tells the window, the window\'s page is heard through its two calls only, and it goes when the quit begins', () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')

  assert.match(main, /createApprovalDoor\(\{[^}]*onChange: view => approvalDialog\?\.changed\(view\)/)
  assert.match(main, /ipcMain\.handle\('approval-dialog:shown', event => approvalDialog\?\.shown\(event\)/)
  assert.match(main, /ipcMain\.on\('approval-dialog:answer', \(event, choice, token, how\) => \{ void approvalDialog\?\.answer\(event, choice, token, how\)/)
  // Slice 6, the request filter: the guard is given the page's own folder, the one `page` is in.
  assert.match(main, /guardDialog\(dialog\.webContents, session\.fromPartition\(DIALOG_PARTITION\), path\.join\(APP_ROOT, 'dist', 'approval-dialog'\)\)/)
  assert.match(main, /page: pathToFileURL\(path\.join\(APP_ROOT, 'dist', 'approval-dialog', 'index\.html'\)\)\.toString\(\)/)
  const abort = main.slice(main.indexOf("localBackendLifecycle.signal.addEventListener('abort'"), main.indexOf('{ once: true })', main.indexOf("localBackendLifecycle.signal.addEventListener('abort'")))

  assert.match(abort, /approvalDialog\?\.close\(\)/)
  // Nothing else in the app speaks on the window's channels.
  assert.equal(main.match(/'approval-dialog:/g)?.length, 2)
})

// Brief 282, slice 3d: a yes is taken only from a window in front and not fully covered (the overlay, way 2).

const NOT_IN_FRONT = 'Nothing was allowed: this window was not in front. Read the command again, then allow it.'

test('a yes from a window that is not in front, or whose page is hidden, is not sent: the card shows again from the start, with one sentence', async () => {
  for (const act of ['behind', 'hidden', 'failed'] as const) {
    const run = setUp()

    run.show([card('a')])
    const first = (await run.dialog.shown(run.fake.own()))!

    run.fake.focus()
    run.tick(1_000)

    if (act === 'behind') {run.fake.behind()}

    if (act === 'hidden') {run.fake.page('hidden')}

    if (act === 'failed') {run.fake.page(new Error('the page did not answer'))}
    await allow(run, first.token)
    await settle()
    assert.deepEqual(run.answered, [], act)
    assert.ok(run.lines.includes('[approval-window] an allow was refused: the window was not in front'), run.lines.join('\n'))
    // The same card again: a new token, the sentence, and a fresh second.
    assert.equal(run.fake.window.loads, 2, act)
    run.fake.page('visible')
    run.fake.focus()
    const second = (await run.dialog.shown(run.fake.own()))!

    assert.notEqual(second.token, first.token)
    assert.equal(second.words.refusal, NOT_IN_FRONT)
    assert.equal(second.words.cannotAllow, '')
    await allow(run, second.token)
    await settle()
    assert.deepEqual(run.answered, [], `${act}: a fresh second`)
    run.tick(1_000)
    assert.equal(run.fake.key({ key: 'a', alt: true }), true)
    await settle()
    assert.deepEqual(run.answered, [['a', 'f-a', 'once']], act)
  }
})

test('the window asks its own page whether it is shown, and only for a yes: a no is never held back', async () => {
  const run = setUp()

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(1_000)
  run.fake.page('hidden')
  await run.dialog.answer(run.fake.own(), 'deny', token)
  await settle()
  assert.deepEqual(run.answered, [['a', 'f-a', 'deny']])
  assert.deepEqual(run.fake.window.webContents.asked, [])

  const yes = setUp()

  yes.show([card('b')])
  const given = (await yes.dialog.shown(yes.fake.own()))!

  yes.fake.focus()
  yes.tick(1_000)
  await allow(yes, given.token)
  await settle()
  assert.deepEqual(yes.fake.window.webContents.asked, ['document.visibilityState', ALLOW_ON])
  assert.deepEqual(yes.answered, [['b', 'f-b', 'once']])
})

// Brief 282, slice 3, send-back 1: two allows nobody pressed. Main takes "once" from the page only with a pointer press
// main itself saw on the window in this showing, just before, and the page's word that the click was that press.

test('an allow from the page with no press main saw, or that the page does not say a pointer made, is refused and logged by kind', async () => {
  const run = setUp()

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(1_000)

  for (const how of ['keyboard', 'no-press', 'untrusted', undefined, 'something else']) {
    run.fake.mouse()
    await run.dialog.answer(run.fake.own(), 'once', token, how)
  }

  await run.dialog.answer(run.fake.own(), 'once', token, 'pointer')
  await settle()
  assert.deepEqual(run.answered, [])
  assert.deepEqual(run.lines.filter(line => line.includes('refused')), [
    '[approval-window] an allow from the page was refused: keyboard',
    '[approval-window] an allow from the page was refused: no-press',
    '[approval-window] an allow from the page was refused: untrusted',
    '[approval-window] an allow from the page was refused: unknown',
    '[approval-window] an allow from the page was refused: unknown',
    '[approval-window] an allow from the page was refused: no press seen by main'
  ])
  // The refusals spent nothing: a real press is still heard.
  await allow(run, token)
  await settle()
  assert.deepEqual(run.answered, [['a', 'f-a', 'once']])
})

test('main counts only a left press, down then up, in this showing, and only for a moment after it', async () => {
  const run = setUp()

  run.show([card('a')])
  const first = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  // A press from before the card was shown again does not count.
  run.fake.mouse()
  run.show([card('a', { refused: 'Joyfillia is still setting up. Try again in a moment.' })])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  assert.notEqual(token, first.token)
  run.tick(1_000)
  await run.dialog.answer(run.fake.own(), 'once', token, 'pointer')
  // A right press; a press long ago.
  run.fake.mouse('right')
  await run.dialog.answer(run.fake.own(), 'once', token, 'pointer')
  run.fake.mouse()
  run.tick(1_001)
  await run.dialog.answer(run.fake.own(), 'once', token, 'pointer')
  await settle()
  assert.deepEqual(run.answered, [])
  assert.equal(run.lines.filter(line => line.endsWith('refused: no press seen by main')).length, 3)
})

test('"Don\'t allow" from the page needs no pointer: a no always passes', async () => {
  const run = setUp()

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(1_000)
  await run.dialog.answer(run.fake.own(), 'deny', token)
  assert.deepEqual(run.answered, [['a', 'f-a', 'deny']])
})

// Brief 282, slice 3e (review 300, finding 3): the page keeps Allow off until the command was shown to its end; main
// asks the page at a yes, so Alt+A obeys the same rule.

test('a yes while the page\'s Allow is off (the command not yet shown to its end) is not sent; a fresh second, then it is', async () => {
  const run = setUp()

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  assert.equal(ALLOW_ON, "document.getElementById('allow')?.disabled === false")
  run.fake.focus()
  run.tick(1_000)
  run.fake.allowOn(false)
  assert.equal(run.fake.key({ key: 'a', alt: true }), true)
  await settle()
  await allow(run, token)
  await settle()
  assert.deepEqual(run.answered, [])
  assert.ok(run.lines.includes('[approval-window] an allow was refused: the command was not shown to its end'), run.lines.join('\n'))
  assert.equal(run.fake.window.loads, 1, 'the same showing: no reload')
  run.fake.allowOn(true)
  run.tick(1_000)
  run.fake.key({ key: 'a', alt: true })
  await settle()
  assert.deepEqual(run.answered, [['a', 'f-a', 'once']])
})

// Brief 282, slice 3c (review 300, the orchestrator's item 6): while a debugging port or inspector is open, anything that
// reaches it can drive the window, so the window allows nothing; a no passes. In a build that is not packaged, one
// variable lets a yes through for the builders' hand checks, and every such yes is logged.

test('the variable lets a yes through only in a build that is not packaged', () => {
  assert.equal(DEBUG_ALLOW_VARIABLE, 'JOYFILLIA_DEV_ALLOW_UNDER_DEBUGGING')
  assert.equal(allowUnderDebugging({ packaged: false, env: { JOYFILLIA_DEV_ALLOW_UNDER_DEBUGGING: '1' } }), true)
  assert.equal(allowUnderDebugging({ packaged: true, env: { JOYFILLIA_DEV_ALLOW_UNDER_DEBUGGING: '1' } }), false)
  assert.equal(allowUnderDebugging({ packaged: false, env: {} }), false)
  assert.equal(allowUnderDebugging({ packaged: false, env: { JOYFILLIA_DEV_ALLOW_UNDER_DEBUGGING: 'yes please' } }), false)
})

test('with a debugging port open the window allows nothing, by Alt+A or the button; "Don\'t allow" passes', async () => {
  const run = setUp([card('a')], { open: () => true, allowAnyway: false })

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(1_000)
  run.fake.key({ key: 'a', alt: true })
  await settle()
  run.tick(1_000)
  await allow(run, token)
  await settle()
  assert.deepEqual(run.answered, [])
  assert.equal(run.lines.filter(line => line === '[approval-window] an allow was refused: a debugging port is open').length, 2)
  assert.deepEqual(run.fake.window.webContents.asked, [], 'refused before the page is asked anything')
  run.tick(1_000)
  await run.dialog.answer(run.fake.own(), 'deny', token)
  assert.deepEqual(run.answered, [['a', 'f-a', 'deny']])
})

test('with the variable, in a build that is not packaged, a yes goes through and each one is logged', async () => {
  const run = setUp([card('a')], { open: () => true, allowAnyway: true })

  run.show([card('a')])
  await run.dialog.shown(run.fake.own())
  run.fake.focus()
  run.tick(1_000)
  run.fake.key({ key: 'a', alt: true })
  await settle()
  assert.deepEqual(run.answered, [['a', 'f-a', 'once']])
  assert.ok(run.lines.includes('[approval-window] an allow with a debugging port open (development)'), run.lines.join('\n'))
})

// Review 305, finding 3: an inspector opened after start (a signal) closes the window's yes from that moment.
test('the window asks at each yes whether debugging is open now', async () => {
  let open = false
  const run = setUp([card('a'), card('b')], { open: () => open, allowAnyway: false })

  run.show([card('a'), card('b')])
  await run.dialog.shown(run.fake.own())
  run.fake.focus()
  run.tick(1_000)
  open = true
  run.fake.key({ key: 'a', alt: true })
  await settle()
  assert.deepEqual(run.answered, [])
  assert.ok(run.lines.includes('[approval-window] an allow was refused: a debugging port is open'), run.lines.join('\n'))
})

test('main.ts tells the window whether a debugging port is open, and whether the variable may let a yes through', () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')
  const start = main.indexOf('approvalDialog = createApprovalWindow(')
  const made = main.slice(start, main.indexOf('\n})', start))

  assert.match(made, /debugging: \{\s*open: \(\) => debuggingOpenIn\(\{ app, process, inspector, devPort: DEV_CDP\.port \}\),\s*allowAnyway: allowUnderDebugging\(\{ packaged: IS_PACKAGED, env: process\.env \}\)\s*\}/)
})

// Brief 282, slice 5a: the one door "Show the question" knocks on. Main hands it only the call itself (who sent it),
// never anything the call carries; the preload's call takes nothing.
test('main.ts hears "Show the question" with nothing but its sender, from the app\'s chat windows, and draws attention to a minimised app', () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')
  const preload = fs.readFileSync(path.join(__dirname, 'preload.ts'), 'utf8')
  const start = main.indexOf('approvalDialog = createApprovalWindow(')
  const made = main.slice(start, main.indexOf('\n})', start))

  assert.match(main, /\nipcMain\.handle\('approval-window:show', event => approvalDialog\?\.bringForward\(event\) \?\? 'none'\)\n/)
  assert.equal(main.match(/'approval-window:show'/g)?.length, 1)
  assert.match(made, /appWindowOf: sender => \[\.\.\.chatWindows\]\.find\(chat => !chat\.isDestroyed\(\) && chat\.webContents === sender\) \?\? null/)
  assert.match(made, /attention: \(\) => \{\s*const shell = mainWindow\s*if \(shell && !shell\.isDestroyed\(\) && !shell\.isFocused\(\)\) \{\s*shell\.flashFrame\(true\)\s*shell\.once\('focus', \(\) => \{ if \(!shell\.isDestroyed\(\)\) \{shell\.flashFrame\(false\)\} \}\)\s*\}\s*\}/)
  assert.match(preload, /\n {2}showApprovalQuestion: \(\): Promise<'none' \| 'refused' \| 'shown'> => ipcRenderer\.invoke\('approval-window:show'\),\n/)
})

// Review 302, findings 1 and 2: main makes the window owned by no other window, and tells the person in a box of its own
// when the window cannot show a card.
test('main.ts opens the Approval window owned by no window, and tells the person in a message box of its own', () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')
  const start = main.indexOf('approvalDialog = createApprovalWindow(')
  const made = main.slice(start, main.indexOf('\n})', start))

  assert.match(made, /new BrowserWindow\(approvalWindowOptions\(\{ preload: path\.join\(APP_ROOT, 'dist', 'approval-preload\.js'\), packaged: app\.isPackaged \}\)\)/)
  assert.doesNotMatch(made, /parent/)
  // Send-back 1 of brief 304: the box is main's one `tellInBox`, also for a team put partly on the plan.
  assert.match(made, /tell: sentence => tellInBox\(sentence\)/)
  assert.match(main, /function tellInBox\(sentence: string\): void \{\n {2}void dialog\.showMessageBox\(\{ type: 'warning', title: 'Joyfillia', message: sentence, buttons: \['OK'\], noLink: true \}\)\.catch\(\(\) => \{\}\)\n\}/)
})

// Brief 282, slice 5: the app's window answers no card. In its place "Show the question" (the Owner's words of 30 November
// 2026) asks main to bring its own Approval window forward. One call, no argument, heard only from a main frame of one of
// the app's own windows; it never names, picks or changes the card shown, so nothing can swap a card under the cursor.
test('"Show the question" from the app\'s window brings the Approval window forward with the card it shows; an argument changes nothing', async () => {
  const run = setUp([card('a'), card('b')])

  run.show([card('a'), card('b')])
  const { token } = (await run.dialog.shown(run.fake.own()))!
  const loads = run.fake.window.loads
  const shows = run.fake.window.shows

  // Whatever else the call carries is not read: the card shown stays card a.
  assert.equal(await (run.dialog.bringForward as (...args: unknown[]) => Promise<string>)(run.appWindow.caller(), 'b', { key: 'b' }), 'shown')
  assert.deepEqual([run.fake.window.shows, run.fake.window.loads, run.opened()], [shows + 1, loads, 1])
  assert.equal((await run.dialog.shown(run.fake.own()))!.token, token)
  assert.ok(run.lines.includes('[approval-window] the window was brought forward (show the question)'), run.lines.join('\n'))
  assert.deepEqual(run.answered, [])
})

test('"Show the question" is heard only from a main frame of the app\'s own windows: not the dialog\'s page, a subframe or another window', async () => {
  const run = setUp()

  run.show([card('a')])
  const shows = run.fake.window.shows

  for (const caller of [run.fake.own(), run.appWindow.subframe(), { sender: {}, senderFrame: { url: PAGE } }, { sender: run.appWindow.app.webContents, senderFrame: null }]) {
    assert.equal(await run.dialog.bringForward(caller as never), 'refused')
  }

  assert.equal(run.fake.window.shows, shows)
  assert.equal(run.lines.filter(line => line === '[approval-window] a call to show the question from outside the app\'s window was refused').length, 4)
})

test('"Show the question" more than once a second for the same card does nothing more; the first one after a new card is taken', async () => {
  const run = setUp([card('a'), card('b')])

  run.show([card('a'), card('b')])
  const shows = run.fake.window.shows

  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'shown')
  run.tick(500)
  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'shown')
  assert.equal(run.fake.window.shows, shows + 1, 'the second, within the second, does nothing')

  // Card a is answered and card b shows: the next ask is taken at once, whatever the time since the last.
  run.show([card('b')])
  run.tick(100)
  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'shown')
  assert.equal(run.fake.window.shows, shows + 2)
  run.tick(1_000)
  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'shown')
  assert.equal(run.fake.window.shows, shows + 3, 'a second later it is taken again')
})

// The Owner's correction 3, case (a): the app's window shows a card and main's door holds none for it.
test('"Show the question" with no card in main\'s door: main looks again; a card then found opens the window; none, and the app is told', async () => {
  const run = setUp([])

  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'none')
  assert.deepEqual([run.looks(), run.opened()], [1, 0])
  assert.ok(run.lines.includes('[approval-window] show the question: no card waits in Joyfillia\'s own window'), run.lines.join('\n'))

  // Looked again within the second: not again (the engine is not asked more than once a second from here).
  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'none')
  assert.equal(run.looks(), 1)

  run.tick(1_000)
  run.findOnLook([card('c')])
  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'shown')
  assert.deepEqual([run.looks(), run.opened(), run.fake.window.loads], [2, 1, 1])
  assert.equal((await run.dialog.shown(run.fake.own()))!.words.command, 'rm -rf c')
})

// Case (c): the app's main window is minimised.
test('"Show the question" with the app\'s window minimised restores it and brings the Approval window forward; a new card asks main to draw attention', async () => {
  const run = setUp()

  run.show([card('a')])
  assert.equal(run.attention(), 1, 'the window opened for a card: main draws attention (main.ts: the taskbar)')
  run.appWindow.app.minimized = true
  const shows = run.fake.window.shows

  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'shown')
  assert.deepEqual([run.appWindow.app.restores, run.appWindow.app.minimized, run.fake.window.shows], [1, false, shows + 1])

  // The same card again, or the next one in the same window, does not ask again; a window opened anew does.
  run.show([card('a')])
  run.show([card('b')])
  assert.equal(run.attention(), 1)
})

// Case (b): the Approval window's close box while a second card waits.
test('the close box with a second card waiting answers "Don\'t allow" for the first, and the same window shows the second', async () => {
  const run = setUp([card('a'), card('b')])

  run.show([card('a'), card('b')])
  await run.dialog.shown(run.fake.own())
  run.fake.focus()
  run.tick(1_000)
  assert.equal(run.fake.closeBox(), true, 'the window stays')
  await new Promise(resolve => setTimeout(resolve, 0))
  assert.deepEqual(run.answered, [['a', 'f-a', 'deny']])
  run.show([card('b')])
  assert.deepEqual([run.fake.window.destroyed, run.opened(), run.fake.window.loads], [false, 1, 2])
  assert.equal((await run.dialog.shown(run.fake.own()))!.words.command, 'rm -rf b')
})

// A window gone some other way (its page's process lost) while a card waits: "Show the question" opens it again.
test('the Approval window gone while a card waits: "Show the question" opens it again with that card', async () => {
  const run = setUp()

  run.show([card('a')])
  run.fake.window.destroyed = true
  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'shown')
  assert.equal(run.opened(), 2)
})

// Review 302, finding 2: there is no second road to answer now, so a page that does not show its card, or stops
// answering, is loaded once more; after that the window goes, nothing is answered, and main tells the person.
/** Every promise already on its way settles (main's questions to the page go through a few). */
const settled = () => new Promise(resolve => setImmediate(resolve))

const PAGE_NOT_SHOWN = 'Joyfillia could not show the question in its own window. Nothing was allowed. Try "Show the question" again.'

test('a page that does not show its card within five seconds is loaded once more; then the window goes, nothing is answered, and the person is told', async () => {
  const run = setUp([card('a')])

  run.show([card('a')])
  run.tick(4_999)
  assert.equal(run.fake.window.loads, 1)
  run.tick(1)
  assert.equal(run.fake.window.loads, 2, 'loaded once more')
  assert.equal(run.fake.window.webContents.crashes, 1, 'in a new process: a hung one would not load it')
  assert.ok(run.lines.includes('[approval-window] the page did not show the card: loading it once more'), run.lines.join('\n'))
  assert.deepEqual(run.told, [])

  run.tick(5_000)
  assert.equal(run.fake.window.destroyed, true)
  assert.deepEqual(run.told, [PAGE_NOT_SHOWN])
  assert.deepEqual(run.answered, [])
  assert.ok(run.lines.includes('[approval-window] the page did not show the card after loading it again: the person was told'), run.lines.join('\n'))

  // The door's next look at the same card does not open the window again, which would only fail again: the person
  // asks for it ("Show the question"), and gets one more try.
  run.show([card('a')])
  assert.equal(run.opened(), 1)
  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'shown')
  assert.equal(run.opened(), 2)
  run.fake.window.destroyed = false
  assert.ok((await run.dialog.shown(run.fake.own()))?.words.command === 'rm -rf a')
  run.tick(10_000)
  assert.deepEqual(run.told, [PAGE_NOT_SHOWN], 'a page that showed its card is not reloaded')
})

test('a page that shows its card in time is never reloaded; a new card after a failed one opens as usual', async () => {
  const run = setUp([card('a')])

  run.show([card('a')])
  run.tick(2_000)
  await run.dialog.shown(run.fake.own())
  run.tick(20_000)
  assert.deepEqual([run.fake.window.loads, run.told], [1, []])

  const other = setUp([card('a')])

  other.show([card('a')])
  other.tick(5_000)
  other.tick(5_000)
  assert.deepEqual(other.told, [PAGE_NOT_SHOWN])
  other.fake.window.destroyed = false
  other.show([card('b')])
  assert.equal(other.opened(), 2, 'card b opens the window')
})

test('a page that stops answering at an allow answers nothing: after two seconds it is loaded once more; again, and the person is told', async () => {
  const run = setUp([card('a')])

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(1_000)
  run.fake.page('hang')
  await allow(run, token)
  run.tick(1_999)
  assert.equal(run.fake.window.loads, 1)
  run.tick(1)
  await settled()
  assert.equal(run.fake.window.loads, 2, 'loaded once more')
  assert.equal(run.fake.window.webContents.crashes, 1, 'in a new process: a hung one would not load it')
  assert.ok(run.lines.includes('[approval-window] the page did not answer: loading it once more'), run.lines.join('\n'))

  // The page shows the card again, and stops answering again.
  const again = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(1_000)
  await allow(run, again.token)
  run.tick(2_000)
  await settled()
  assert.equal(run.fake.window.destroyed, true)
  assert.deepEqual(run.told, [PAGE_NOT_SHOWN])
  assert.deepEqual(run.answered, [])
})

// Review 302, finding 6 (the orchestrator's item 4): "Show the question" that brings the window to the front starts the
// second again, so a press that lands as it appears answers nothing. A window already in front is not moved, and its
// second is not restarted: otherwise a call every second would stop every answer.
test('"Show the question", then a press within a second: refused; a second later it is heard', async () => {
  const run = setUp([card('a')])

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(5_000)
  // The person clicks the app; the Approval window goes behind it.
  run.fake.blur()
  run.tick(5_000)
  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'shown')
  // The window comes to the front (Electron's focus event) and is pressed at once.
  run.fake.focus()
  await allow(run, token)
  run.fake.key({ key: 'Escape' })
  assert.deepEqual(run.answered, [])
  assert.equal(run.lines.filter(line => line === '[approval-window] a press came too soon: nothing was answered').length, 2)

  run.tick(1_000)
  await allow(run, token)
  await settled()
  await settled()
  assert.deepEqual(run.answered, [['a', 'f-a', 'once']])
})

test('"Show the question" when the window was not given the focus: no press is heard until it has the focus for a second', async () => {
  const run = setUp([card('a')])

  run.show([card('a')])
  const { token } = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(5_000)
  run.fake.behind()
  // Windows may refuse to give the window the focus (only the taskbar flashes): the second it had is gone.
  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'shown')
  run.fake.key({ key: 'Escape' })
  assert.deepEqual(run.answered, [])
  run.fake.focus()
  run.tick(1_000)
  run.fake.key({ key: 'Escape' })
  await settled()
  assert.deepEqual(run.answered, [['a', 'f-a', 'deny']])
  void token
})

// JOYBOT: brief 304, slice 3. A setting question (setting-door.ts) in the same window, with the same press rules as a
// card: its words are JF-33's (approval-words.ts `settingWords`); what is shown is never swapped; a waiting card first.

const question = (key: string, over: Partial<SettingQuestion> = {}): SettingQuestion => ({
  key, kind: 'level', agentId: 'frank', from: { engine: 'manual', readsOnly: false, onPlan: false }, to: { engine: 'smart', readsOnly: false, onPlan: false }, ...over
})

test('a setting question opens the window with JF-33\'s words and a token; the same view again changes nothing', async () => {
  const run = setUp([], undefined, [question('q')])

  run.ask([question('q')])
  assert.equal(run.opened(), 1)
  const given = (await run.dialog.shown(run.fake.own()))!

  assert.equal(given.words.title, 'Let Frank change things more freely?')
  assert.equal(given.words.mascot, 'frank')
  assert.equal(given.words.allow, 'Change it')
  assert.match(given.token, /^[0-9a-f-]{36}$/)
  run.ask([question('q')])
  assert.equal(run.fake.window.loads, 1)
})

test('a setting: nothing is answered in its first second; then "Don\'t change", Escape and the close box each keep it', async () => {
  for (const act of ['button', 'escape', 'close'] as const) {
    const run = setUp([], undefined, [question('q')])

    run.ask([question('q')])
    const { token } = (await run.dialog.shown(run.fake.own()))!

    run.fake.focus()
    run.tick(999)
    await run.dialog.answer(run.fake.own(), 'deny', token)
    assert.equal(run.fake.key({ key: 'Escape' }), true)
    assert.equal(run.fake.closeBox(), true)
    assert.equal(run.fake.key({ key: 'a', alt: true }), true)
    await allow(run, token)
    await settle()
    assert.deepEqual(run.changes, [], `${act}: too soon`)
    run.tick(1)

    if (act === 'button') {await run.dialog.answer(run.fake.own(), 'deny', token)}

    if (act === 'escape') {run.fake.key({ key: 'Escape' })}

    if (act === 'close') {assert.equal(run.fake.closeBox(), true, 'the close box never closes the window itself')}
    await settle()
    assert.deepEqual(run.changes, [['q', 'deny']], act)
    assert.deepEqual(run.answered, [], act)
  }
})

test('a setting: "Change it" with a pointer main saw, or Alt+A, after the first second answers once; one answer per showing', async () => {
  for (const act of ['pointer', 'alt'] as const) {
    const run = setUp([], undefined, [question('q')])

    run.ask([question('q')])
    const { token } = (await run.dialog.shown(run.fake.own()))!

    run.fake.focus()
    run.tick(1_000)
    // A click with no press main saw is no yes.
    await run.dialog.answer(run.fake.own(), 'once', token, 'pointer')
    await settle()
    assert.deepEqual(run.changes, [], act)

    if (act === 'pointer') {await allow(run, token)} else {run.fake.key({ key: 'a', alt: true })}
    await settle()
    assert.deepEqual(run.changes, [['q', 'once']], act)
    run.fake.key({ key: 'Escape' })
    await settle()
    assert.deepEqual(run.changes, [['q', 'once']], `${act}: one answer`)
  }
})

test('a setting: a yes from a window not in front, or with a debugging port open, changes nothing; the question shows again with "Nothing was changed"', async () => {
  const run = setUp([], undefined, [question('q')])

  run.ask([question('q')])
  const first = (await run.dialog.shown(run.fake.own()))!

  run.fake.focus()
  run.tick(1_000)
  run.fake.behind()
  await allow(run, first.token)
  await settle()
  assert.deepEqual(run.changes, [])
  assert.equal(run.fake.window.loads, 2)
  run.fake.focus()
  const second = (await run.dialog.shown(run.fake.own()))!

  assert.notEqual(second.token, first.token)
  assert.equal(second.words.refusal, 'Nothing was changed: this window was not in front. Read the question again, then change it.')
  assert.equal(second.words.title, 'Let Frank change things more freely?')

  let open = true
  const debugged = setUp([], { open: () => open, allowAnyway: false }, [question('q')])

  debugged.ask([question('q')])
  const given = (await debugged.dialog.shown(debugged.fake.own()))!

  debugged.fake.focus()
  debugged.tick(1_000)
  debugged.fake.key({ key: 'a', alt: true })
  await settle()
  assert.deepEqual(debugged.changes, [])
  open = false
  debugged.tick(1_000)
  await allow(debugged, given.token)
  await settle()
  assert.deepEqual(debugged.changes, [['q', 'once']])
})

test('what is shown is never swapped: a card that comes while a setting shows waits for it; then the card shows', async () => {
  const run = setUp([], undefined, [question('q')])

  run.ask([question('q')])
  const first = (await run.dialog.shown(run.fake.own()))!

  run.show([card('a')])
  const during = (await run.dialog.shown(run.fake.own()))!

  assert.equal(during.words.title, 'Let Frank change things more freely?', 'still the setting')
  assert.equal(during.words.more, '1 more is waiting')
  run.fake.focus()
  run.tick(1_000)
  await run.dialog.answer(run.fake.own(), 'deny', during.token)
  await settle()
  assert.deepEqual(run.changes, [['q', 'deny']])
  assert.deepEqual(run.answered, [])
  assert.notEqual(first.token, during.token)
  run.ask([])
  const next = (await run.dialog.shown(run.fake.own()))!

  assert.equal(next.words.title, 'Frank asks to run a command')
  assert.equal(run.opened(), 1, 'the same window')
})

test('a waiting card is shown before a setting; a setting that comes while a card shows waits for it', async () => {
  const both = setUp([card('a')], undefined, [question('q')])

  both.ask([question('q')])
  both.show([card('a')])
  assert.equal((await both.dialog.shown(both.fake.own()))!.words.title, 'Frank asks to run a command')
  assert.equal((await both.dialog.shown(both.fake.own()))!.words.more, '1 more is waiting')

  const run = setUp([card('a')])

  run.show([card('a')])
  run.ask([question('q')])
  const given = (await run.dialog.shown(run.fake.own()))!

  assert.equal(given.words.title, 'Frank asks to run a command')
  run.fake.focus()
  run.tick(1_000)
  await run.dialog.answer(run.fake.own(), 'deny', given.token)
  await settle()
  assert.deepEqual(run.answered, [['a', 'f-a', 'deny']])
  assert.deepEqual(run.changes, [])
  run.show([])
  assert.equal(run.fake.window.destroyed, false, 'a setting still waits')
  assert.equal((await run.dialog.shown(run.fake.own()))!.words.title, 'Let Frank change things more freely?')
  run.ask([])
  assert.equal(run.fake.window.destroyed, true)
})

test('a setting whose page does not show it, after loading it once more, is dropped: nothing changed, and the person is told', async () => {
  const run = setUp([], undefined, [question('q'), question('r', { agentId: 'ann' })])

  run.ask([question('q'), question('r', { agentId: 'ann' })])
  run.tick(5_000)
  assert.equal(run.fake.window.loads, 2)
  run.tick(5_000)
  assert.deepEqual(run.dropped, ['q'])
  assert.deepEqual(run.changes, [])
  assert.deepEqual(run.told, ['Joyfillia could not show the question in its own window. Nothing was changed.'])
  assert.equal(run.fake.window.destroyed, true)
  // The door drops it; the next question opens as usual.
  run.ask([question('r', { agentId: 'ann' })])
  assert.equal(run.opened(), 2)
})

test('"Show the question" brings the window forward for a setting it shows', async () => {
  const run = setUp([], undefined, [question('q')])

  run.ask([question('q')])
  assert.equal(await run.dialog.bringForward(run.appWindow.caller()), 'shown')
  assert.equal(run.looks(), 1, 'no card: main looked again')
  assert.equal(run.opened(), 1)
})

test('a team and new Agents: the words name the workers, and the face and name are left out', async () => {
  const run = setUp([], undefined, [question('t', { kind: 'team', agentId: 'lead', from: null, to: null, agentIds: ['ann', 'bo'] })])

  run.ask([question('t', { kind: 'team', agentId: 'lead', from: null, to: null, agentIds: ['ann', 'bo'] })])
  const team = (await run.dialog.shown(run.fake.own()))!

  assert.equal(team.words.title, 'Let ann and bo work on your plan for this team?')
  assert.equal(team.words.who, '')
})

test('in main.ts the setting door tells the window, and the window answers it and is given names from main\'s reads', () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')

  assert.match(main, /onChange: view => approvalDialog\?\.settingsChanged\(view\)/)
  assert.match(main, /settings: \{ view: \(\) => settingDoor\.view\(\), answer: \(key, choice\) => settingDoor\.answer\(key, choice\), drop: key => settingDoor\.drop\(key\) \}/)
  // Send-back 1, item 6: the names on the same connection as the levels (before: the first engine's, maybe never dialled).
  assert.match(main, /namesOf: ids => settingAsking\.names\(ids\)/)
  // Review 310, finding 1: a team's write that failed half-way is told in main's own box, naming who changed and who not.
  assert.match(main, /partlyChanged: \(changed, unchanged\) => \{ void settingAsking\.names\(\[\.\.\.changed, \.\.\.unchanged\]\)/)
  assert.match(main, /tellInBox\(partlyChangedWords\(/)
  // An Agent's engine, else any engine main dialled for this install: the first Agent's, by either label.
  assert.match(main, /for \(const profile of \[agentId, '', 'default'\]\)/)
})

// Send-back 1 (review 310, finding 6): a window that cannot be opened at all held the question until the app quit, and
// every ask about that Agent was refused meanwhile.
test('a setting question whose window cannot be opened is dropped at once, with the same box; a card is not', async () => {
  const run = setUp([], undefined, [question('q')])

  run.failOpen()
  run.ask([question('q')])
  assert.deepEqual(run.dropped, ['q'])
  assert.deepEqual(run.told, ['Joyfillia could not show the question in its own window. Nothing was changed.'])
  assert.deepEqual(run.changes, [])
  assert.ok(run.lines.includes('[approval-window] the window could not be opened'), run.lines.join('\n'))

  const cards = setUp([card('a')])

  cards.failOpen()
  assert.throws(() => cards.show([card('a')]))
  assert.deepEqual(cards.dropped, [])
})
