// JOYBOT: brief 282, slice 2. The Approval window (drawing JF-31): main shows the card that waits in a window of its
// own and is the one that answers it. Its page (approval-dialog/) only shows the words main gives it and asks for an
// answer; main takes "Don't allow" (the button, Escape or the close box) only from that page, only for the card it
// shows, and never in the first second after the window is shown and has the focus (the Owner, 30 November 2026). An
// allow is not taken from the window yet: the press rule that takes it is slice 3. Its words: approval-words.ts.
//
// JOYBOT: brief 304, slice 3 (drawing JF-33, approved by the Owner on 7 December 2026). The same window shows main's own
// questions about a freer level (setting-door.ts), with the same press rules: a `Question` is a card or a setting. What
// is shown is never swapped for another while it waits; when nothing is shown, a waiting card comes before a setting.
// A setting whose page cannot be shown, after loading it once more, is dropped: nothing changes, and the person is told.

import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import type { BrowserWindowConstructorOptions, Session, WebContents } from 'electron'

import type { ApprovalCard, ApprovalChoice, ApprovalDoorView } from './approval-door'
import { dialogWords, type DialogWords, type Named, NOT_CHANGED_NOT_IN_FRONT, NOT_IN_FRONT, PAGE_NOT_SHOWN, SETTING_NOT_SHOWN, settingWords, type Who } from './approval-words'
import type { SettingDoorView, SettingQuestion } from './setting-door'

/** The partition of the dialog's page: in memory only, its own, every permission refused. */
export const DIALOG_PARTITION = 'approval-dialog'
/** Nothing is answered sooner than this after the window shows a card and has the focus. */
const WAIT_MS = 1_000
/** Review 302, finding 2: how long the page may take to show its card, and to answer main's question at a press. */
const LOAD_MS = 5_000
const ASK_MS = 2_000
const GONE_MS = 500
/** The variable that lets a yes through while a debugging port is open, honoured only in a build that is not packaged:
 *  for the builders' hand checks, which drive the window over the development debugging port (slice 3c). */
export const DEBUG_ALLOW_VARIABLE = 'JOYFILLIA_DEV_ALLOW_UNDER_DEBUGGING'

// JOYBOT: brief 303. Whether a debugging door is open is debugging-door.ts's rule, which the start-up asks as well.

/** Whether a yes may go through while debugging is open: only with DEBUG_ALLOW_VARIABLE=1, and never packaged. */
export function allowUnderDebugging(at: { packaged: boolean; env: Record<string, string | undefined> }): boolean {
  return !at.packaged && at.env[DEBUG_ALLOW_VARIABLE] === '1'
}

/** What main asks the page at a yes (slice 3e): whether its Allow is on, which it is only once the command was shown
 *  to its end (dialog.ts). The page is main's own; this is the rule's one reading for both roads, the button and Alt+A. */
export const ALLOW_ON = "document.getElementById('allow')?.disabled === false"
/** How long after a pointer press main still takes the page's "once" for it (send-back 1 of slice 3). */
const PRESS_MS = 1_000
/** What `ask` gives when the page did not answer in time. */
const LATE = Symbol('late')
/** What the page says of a click on Allow (dialog.ts): only 'pointer' is a press. */
const CLICK_KINDS: ReadonlySet<unknown> = new Set(['pointer', 'keyboard', 'no-press', 'untrusted'])

/** The parts of Electron's BrowserWindow main uses. */
export interface DialogWindow {
  webContents: {
    mainFrame: unknown
    on(name: 'before-input-event', listener: (event: { preventDefault(): void }, input: KeyInput) => void): void
    /** Every input Electron sends the page (slice 3, send-back 1: main's own sight of a pointer press). */
    on(name: 'input-event', listener: (event: unknown, input: { type?: string; button?: string }) => void): void
    /** Asks the window's own page a question (slice 3d: whether it is shown). */
    executeJavaScript(code: string): Promise<unknown>
    /** Review 302, finding 2: ends the page's process, so a hung page can be loaded again in a new one. */
    forcefullyCrashRenderer(): void
    once(name: 'render-process-gone', listener: () => void): void
  }
  on(name: 'blur' | 'close' | 'closed' | 'focus' | 'show', listener: (event: { preventDefault(): void }) => void): void
  loadFile(path: string): Promise<void>
  show(): void
  focus(): void
  isFocused(): boolean
  destroy(): void
  isDestroyed(): boolean
}

interface KeyInput { type?: string; key?: string; alt?: boolean; control?: boolean; meta?: boolean; shift?: boolean; isAutoRepeat?: boolean }

/** What an IPC call from a page carries. */
export interface DialogCaller { sender: unknown; senderFrame: { url: string } | null | undefined }

/** JOYBOT: brief 282, slice 5a. One of the app's own windows (main.ts `chatWindows`), as far as "Show the question" uses it. */
export interface AppWindow {
  webContents: { mainFrame: unknown }
  isMinimized(): boolean
  restore(): void
}

/** The window's options: a fixed, sandboxed window over the app's own, not modal (the Owner can still read the
 *  Session behind it). */
/** JOYBOT: review 302, finding 1. Owned by no window: an owned window goes with its owner when the app is minimised or
 *  hidden in the tray (Windows), and the card must stay in sight on its own. It has its own taskbar button; it is not
 *  always on top. Before, the app's main window was its parent. */
export function approvalWindowOptions(opts: { preload: string; packaged: boolean }): BrowserWindowConstructorOptions {
  return {
    modal: false,
    width: 640,
    height: 720,
    resizable: false,
    minimizable: false,
    maximizable: false,
    fullscreenable: false,
    show: false,
    title: 'Joyfillia',
    webPreferences: {
      sandbox: true,
      contextIsolation: true,
      nodeIntegration: false,
      nodeIntegrationInSubFrames: false,
      webviewTag: false,
      partition: DIALOG_PARTITION,
      preload: opts.preload,
      devTools: !opts.packaged,
      spellcheck: false,
      navigateOnDragDrop: false
    }
  }
}

/** A name Windows reads as a device (review 306, finding 4: with `conin$`, `conout$` and `clock$`), read on the part
 *  before its first dot with the spaces after it dropped, as Windows does ("con", "nul.svg", "aux .js", "com¹"). */
const DEVICE_NAME = /^(aux|con|nul|prn|conin\$|conout\$|clock\$|com[0-9\u00b9\u00b2\u00b3]|lpt[0-9\u00b9\u00b2\u00b3])$/i

const isDevice = (part: string) => DEVICE_NAME.test(part.split('.', 1)[0].trimEnd())

/** Review 306, finding 3: why `address` is refused by its text alone, before any path is read, or null. Each rule is
 *  pinned alone in a test: a file address, with no host (a share), not in the `//` form (a share on Windows), with no
 *  escaped slash or backslash (a way out once decoded). */
export function refusedAsText(address: string): null | string {
  let url: URL

  try {
    url = new URL(address)
  } catch {
    return 'not an address'
  }

  if (url.protocol !== 'file:') {return 'not a file address'}

  if (url.host !== '') {return 'a host'}

  if (url.pathname.startsWith('//')) {return 'the // form'}

  return /%(2f|5c)/i.test(url.pathname) ? 'an escaped slash' : null
}

/** Brief 282, slice 6 (the orchestrator's decision of 6 December 2026). Whether `address` is a `file:` address of a file
 *  inside `folder`, the dialog's own: what the window's session lets its page load. On a `file:` page Chromium counts
 *  every `file:` address as 'self', so the page's policy alone does not keep it to its folder. Judged as text first, as
 *  the system reads it: no host (a share), no `//` form, no escaped slash or backslash, on Windows a drive path with
 *  no other colon (a stream) and no device name, inside the folder once `..` is resolved (case as Windows reads it).
 *  Only then is the disk asked, for both real paths, so a link inside the folder that leads out is refused too. Any
 *  doubt is a no; never rejects. */
export async function insideDialogFolder(address: unknown, folder: string, options: {
  platform?: NodeJS.Platform
  realpath?: (target: string) => Promise<string>
} = {}): Promise<boolean> {
  const windows = (options.platform ?? process.platform) === 'win32'
  const paths = windows ? path.win32 : path.posix
  const realpath = options.realpath ?? (target => fs.promises.realpath(target))

  const within = (base: string, target: string) => {
    const relative = paths.relative(base, target)

    return relative !== '' && !relative.startsWith('..') && !paths.isAbsolute(relative)
  }

  try {
    if (typeof address !== 'string' || refusedAsText(address) !== null) {return false}
    const target = paths.resolve(fileURLToPath(new URL(address), { windows }))
    const base = paths.resolve(folder)

    if (windows && (!/^[a-z]:\\/i.test(target) || target.slice(2).includes(':') || target.split('\\').some(isDevice))) {return false}

    if (!within(base, target)) {return false}
    const [realBase, realTarget] = await Promise.all([realpath(base), realpath(target)])

    return within(realBase, realTarget)
  } catch {
    return false
  }
}

/** The dialog's page goes nowhere, opens nothing, is given no permission, and loads only the files of its own folder
 *  (`folder`, the one its page is in: slice 6, `insideDialogFolder`). Everything else its session asks for is cancelled:
 *  another folder, a share, the web, a socket, a blob. */
export function guardDialog(contents: Pick<WebContents, 'on' | 'setWindowOpenHandler'>, session: Pick<Session, 'setPermissionCheckHandler' | 'setPermissionRequestHandler' | 'webRequest'>, folder: string,
  inside: (address: unknown, folder: string) => Promise<boolean> = insideDialogFolder): void {
  const stop = (event: { preventDefault(): void }) => event.preventDefault()

  // A check that fails cancels (review 306, finding 3). The callback is called once; if it throws (the request is gone),
  // nothing more is owed (finding 4).
  session.webRequest.onBeforeRequest((details, callback) => {
    void Promise.resolve()
      .then(() => inside(details.url, folder))
      .then(found => found === true, () => false)
      .then(found => callback({ cancel: !found }))
      .catch(() => {})
  })

  for (const name of ['will-navigate', 'will-redirect', 'will-attach-webview', 'will-frame-navigate'] as const) {
    contents.on(name as 'will-navigate', stop as never)
  }

  contents.setWindowOpenHandler(() => ({ action: 'deny' }))
  session.setPermissionRequestHandler((_contents, _permission, callback) => callback(false))
  session.setPermissionCheckHandler(() => false)
}

/** What the window shows: one of the door's cards, or one of main's questions about a freer level (brief 304). */
type Question = { kind: 'card'; card: ApprovalCard } | { kind: 'setting'; setting: SettingQuestion }

/** A question's key in the window, never the same for a card and a setting. */
const keyOf = (question: Question) => (question.kind === 'card' ? `card:${question.card.key}` : `setting:${question.setting.key}`)

/** The Agents a setting question names: the one Agent, a team's workers, or none for new Agents. */
const namedIn = (setting: SettingQuestion): string[] =>
  setting.kind === 'team' ? setting.agentIds ?? [] : setting.kind === 'new-agents' || !setting.agentId ? [] : [setting.agentId]

const NO_SETTINGS: SettingDoorView = { current: null, waiting: 0 }

/** One showing of one question: what the page was given, and since when the window has shown it with the focus. */
interface Showing {
  question: Question; waiting: number; token: string; seen: boolean; armedAt: number; notice: string
  /** A pointer is down on the window (left button, or a touch), as Electron told main. */
  down: boolean
  /** When it was let go after going down in this showing; 0 for none, or once the page's "once" spent it. */
  pressedAt: number
  /** Review 302, finding 2: its page failed; the showing is over, and nothing more is done for it. */
  over?: boolean
}

export function createApprovalWindow(deps: {
  door: {
    view(): ApprovalDoorView
    answer(key: string, fingerprint: string, choice: ApprovalChoice): Promise<boolean>
    /** Slice 5a: read every engine main reads again, now (approval-door.ts). */
    lookAgain(): Promise<void>
  }
  /** Who asks in the card: name, face, conversation and place, from main's reads (approval-door.ts `whoOf`; slice 6). */
  whoOf: (card: ApprovalCard) => Promise<Who>
  /** A new window with the dialog's options and guards (main.ts). */
  open: () => DialogWindow
  /** The page's address: the only page heard. */
  page: string
  log: (line: string) => void
  now?: () => number
  /** Slice 3c: whether this run can be driven from outside (debugging-door.ts, asked at each yes so an inspector a signal
   *  opened after start is seen: brief 303), and whether a yes goes through anyway (`allowUnderDebugging`). */
  debugging: { open: () => boolean; allowAnyway: boolean }
  /** Slice 5a: the app's own window a call came from (main.ts `chatWindows`), or null for any other sender. */
  appWindowOf: (sender: unknown) => AppWindow | null
  /** Slice 5: the window opened for a card; main draws the person's eye to the app (the taskbar), which may be minimised. */
  attention: () => void
  /** Review 302, finding 2: main's timer (a test's own clock); returns the call that stops it. */
  timer?: (ms: number, run: () => void) => () => void
  /** Review 302, finding 2: main tells the person, in a box of its own, that the window could not show the card. */
  tell: (sentence: string) => void
  /** Brief 304, slice 3: main's questions about a freer level (setting-door.ts): what waits, the person's answer after
   *  the press rules, and a question the window could not show. */
  settings?: {
    view(): SettingDoorView
    answer(key: string, choice: ApprovalChoice): Promise<boolean>
    drop(key: string): void
  }
  /** The Agents `ids` a setting question names, from main's reads (approval-door.ts `namesOf`), in that order. */
  namesOf?: (ids: string[]) => Promise<Named[]>
}) {
  const now = deps.now ?? Date.now

  const timer = deps.timer ?? ((ms: number, run: () => void) => {
    const id = setTimeout(run, ms)

    return () => clearTimeout(id)
  })

  let window: DialogWindow | null = null
  let showing: Showing | null = null
  /** Slice 5a: the last "Show the question" taken, for which card, and the last time main looked again for none. */
  let lastAsk: { at: number; key: string } | null = null
  let lastLook = -Infinity
  /** Review 302, finding 2: the card whose page was loaded once more; the card whose page failed after that, which is
   *  opened again only when the person asks ("Show the question"); the timer waiting for the page. */
  let reloaded: string | null = null
  let failed: string | null = null

  let stopWatch = () => {}

  const log = (line: string) => {
    try {
      deps.log(`[approval-window] ${line}`)
    } catch {
      // The log never stands in the way of a card.
    }
  }

  const ownPage = (caller: DialogCaller) =>
    !!window && !window.isDestroyed() && caller?.sender === window.webContents && caller.senderFrame === window.webContents.mainFrame
    && caller.senderFrame?.url === deps.page

  /** The second starts when the page has the card and the window has the focus, whichever comes last. */
  const arm = () => {
    if (showing?.seen && window?.isFocused()) {showing.armedAt = now()}
  }

  const settingView = () => {
    try {
      return deps.settings?.view() ?? NO_SETTINGS
    } catch {
      return NO_SETTINGS
    }
  }

  function load(question: Question, waiting: number, notice = '') {
    const current: Showing = { question, waiting, token: crypto.randomUUID(), seen: false, armedAt: 0, notice, down: false, pressedAt: 0 }

    showing = current
    stopWatch()
    stopWatch = timer(LOAD_MS, () => { if (showing === current && !current.seen) {broken('the page did not show the card')} })
    void window?.loadFile(fileURLToPath(deps.page)).catch(() => log('the page did not load'))
  }

  /** Review 302, finding 2. The page did not show its card, or stopped answering: there is no other place to answer, so
   *  it is loaded once more; after that the window goes, the card still waits (nothing is answered), and main tells the
   *  person. The window opens for that card again only when the person asks. */
  function broken(what: string) {
    const current = showing

    if (!current) {return}
    current.over = true

    const key = keyOf(current.question)

    if (reloaded !== key) {
      reloaded = key
      log(`${what}: loading it once more`)

      // A hung page does not load again in its own process (measured on Electron): its process is ended, and the page
      // is loaded once it is gone (a load started before that is cut off), or after half a second at the latest.
      const contents = window?.webContents
      let started = false

      const again = () => {
        if (started || showing !== current) {return}
        started = true
        load(current.question, current.waiting, current.notice)
      }

      try {
        contents?.once('render-process-gone', again)
        contents?.forcefullyCrashRenderer()
      } catch {
        // A page already gone loads in a new process anyway.
      }

      timer(GONE_MS, again)

      return
    }

    log(`${what} after loading it again: the person was told`)
    const setting = current.question.kind === 'setting' ? current.question.setting : null

    // A card still waits, for "Show the question"; a setting is dropped (brief 304, slice 3): it changes nothing.
    if (!setting) {failed = key}
    stopWatch()
    const gone = window

    window = null
    showing = null

    if (gone && !gone.isDestroyed()) {gone.destroy()}

    if (setting) {
      giveUp(setting)

      return
    }

    try {
      deps.tell(PAGE_NOT_SHOWN)
    } catch {
      // Telling never stands in the way of a card.
    }
  }

  /** A setting the window cannot show: the person is told, and the door drops it (its level is kept). */
  function giveUp(setting: SettingQuestion) {
    try {
      deps.tell(SETTING_NOT_SHOWN)
    } catch {
      // Telling never stands in the way of a question.
    }

    try {
      deps.settings?.drop(setting.key)
    } catch {
      // The door keeps it; the window does not show it again until it changes.
    }
  }

  /** Asks the page a question, and gives up after ASK_MS: a page that does not answer is loaded once more. */
  async function ask(code: string): Promise<unknown> {
    const shown = window
    const current = showing

    let stop = () => {}

    const late = new Promise<typeof LATE>(resolve => { stop = timer(ASK_MS, () => resolve(LATE)) })

    try {
      const answer = await Promise.race([shown?.webContents.executeJavaScript(code), late])

      if (answer === LATE && showing === current && window === shown) {broken('the page did not answer')}

      return answer
    } finally {
      stop()
    }
  }

  /** A press for `choice` on the card shown. The same rule for both answers (the Owner's answers 1 and 3, 30 November
   *  2026): nothing in the first second after the window shows the card with the focus; one answer per showing. */
  function press(choice: ApprovalChoice, how: string) {
    const current = showing

    if (!current) {return}

    const { question } = current

    if (choice === 'once' && question.kind === 'card' && !question.card.canAllow) {
      log('an allow from the window was not taken')

      return
    }

    if (!current.armedAt || now() - current.armedAt < WAIT_MS) {
      log('a press came too soon: nothing was answered')

      return
    }

    // One answer per showing: a second press waits for the door, or for the next card.
    current.armedAt = 0
    log(`the window answered ${choice === 'once' ? 'allow' : 'deny'} (${how})`)

    // When the door did not take it, the card stays: a fresh second starts, so the next press is heard.
    const again = () => {
      if (showing === current && current.seen && window?.isFocused()) {current.armedAt = now()}
    }

    const answered = () => question.kind === 'card'
      ? deps.door.answer(question.card.key, question.card.fingerprint, choice)
      : deps.settings?.answer(question.setting.key, choice) ?? Promise.resolve(false)

    const send = () => void answered().then(taken => { if (!taken) {again()} }, () => {
      log('the answer was not sent')
      again()
    })

    // A no is never held back.
    if (choice === 'deny') {
      send()

      return
    }

    // While the app can be driven from outside, a yes is not the person's for sure: none, unless a builder asked.
    if (deps.debugging.open()) {
      if (!deps.debugging.allowAnyway) {
        log('an allow was refused: a debugging port is open')
        again()

        return
      }

      log('an allow with a debugging port open (development)')
    }

    // Slice 3d: a yes only from the window in front, its page shown (not fully covered). Otherwise the same card shows
    // again from the start, with a sentence, and its own second.
    void inFront().then(front => {
      if (showing !== current || current.over) {return}

      if (!front) {
        log('an allow was refused: the window was not in front')
        load(question, current.waiting, question.kind === 'card' ? NOT_IN_FRONT : NOT_CHANGED_NOT_IN_FRONT)

        return
      }

      void allowOn().then(on => {
        if (showing !== current || current.over) {return}

        if (on) {
          send()

          return
        }

        // The page shows "more below": the same showing, and a fresh second once the person has read on.
        log('an allow was refused: the command was not shown to its end')
        again()
      })
    })
  }

  /** Whether the page's Allow is on (ALLOW_ON); a page that does not answer says no. */
  async function allowOn(): Promise<boolean> {
    try {
      return (await ask(ALLOW_ON)) === true
    } catch {
      return false
    }
  }

  /** Whether the window is the one in front and its page is shown: Chromium marks a page hidden when its window is
   *  fully covered. A window drawn over it that takes no focus and lets clicks through is not seen (known issues). */
  async function inFront(): Promise<boolean> {
    const shown = window

    if (!shown || shown.isDestroyed() || !shown.isFocused()) {return false}

    try {
      return (await ask('document.visibilityState')) === 'visible' && !shown.isDestroyed() && shown.isFocused()
    } catch {
      return false
    }
  }

  function opened(): DialogWindow {
    const made = deps.open()

    made.on('show', arm)
    made.on('focus', arm)
    made.on('blur', () => { if (showing) {showing.armedAt = 0} })
    // Only main closes the window, when no card is left. The close box means "Don't allow".
    made.on('close', event => {
      event.preventDefault()
      press('deny', 'close box')
    })
    made.on('closed', () => {
      if (window === made) {
        window = null
        showing = null
      }
    })
    // Main's own sight of a press: a left button (or a touch) down and up on this window, in this showing. A click the
    // page sees with no such press (a key, a replay, focus) is not one.
    made.webContents.on('input-event', (_event, input) => {
      if (!showing || !input) {return}

      if (input.type === 'mouseDown' || input.type === 'touchStart') {
        showing.down = input.type === 'touchStart' || input.button === 'left'
      } else if (input.type === 'mouseUp' || input.type === 'touchEnd') {
        if (showing.down && (input.type === 'touchEnd' || input.button === 'left')) {showing.pressedAt = now()}
        showing.down = false
      }
    })
    made.webContents.on('before-input-event', (event, input) => {
      if (input?.type !== 'keyDown') {return}

      if (input.key === 'Escape') {
        event.preventDefault()
        press('deny', 'Escape')
      } else if (input.alt && typeof input.key === 'string' && input.key.toLowerCase() === 'a') {
        // Alt+A, read by main, never by the page. Held down, or with Ctrl (AltGr), Shift or Meta, it answers nothing.
        event.preventDefault()

        if (!input.isAutoRepeat && !input.control && !input.shift && !input.meta) {press('once', 'Alt+A')}
      } else if (input.key === 'Enter' || input.key === ' ' || input.key === 'NumpadEnter' || input.key === 'Spacebar') {
        // Enter and Space answer nothing: a key aimed at the composer as the window appears must not land here.
        event.preventDefault()
      }
    })

    return made
  }

  /** What waits changed: the door's cards (`cards`) or main's setting questions (`settings`). */
  function update(cards: ApprovalDoorView, settings: SettingDoorView): void {
    const shown = showing?.question
    const open = !!window && !window.isDestroyed()
    // Never swapped: a setting shown stays while it waits. Otherwise a waiting card comes first.
    const keep = open && shown?.kind === 'setting' && settings.current?.key === shown.setting.key

    const question: null | Question = keep && shown ? shown
      : cards.current ? { kind: 'card', card: cards.current }
        : settings.current ? { kind: 'setting', setting: settings.current } : null

    const waiting = cards.waiting + settings.waiting

    if (!question) {
      const gone = window

      stopWatch()
      window = null
      showing = null
      failed = null

      if (gone && !gone.isDestroyed()) {gone.destroy()}

      return
    }

    if (open && showing && keyOf(showing.question) === keyOf(question) && showing.waiting === waiting && sameCard(showing.question, question)) {return}

    if (!open) {
      // Review 302, finding 2: a card whose page failed twice opens again only when the person asks for it.
      if (failed === keyOf(question)) {return}

      try {
        window = opened()
      } catch (error) {
        if (question.kind === 'card') {throw error}
        // Send-back 1 (review 310, finding 6): a setting with no window to show it is dropped at once, as after two
        // failed pages, so its Agent is not held until the app quits. A card waits, as before.
        log('the window could not be opened')
        giveUp(question.setting)

        return
      }

      load(question, waiting)
      window.show()
      window.focus()
      log(`the window shows a ${question.kind === 'card' ? 'card' : 'setting question'} (${waiting} waiting)`)
      attend()

      return
    }

    load(question, waiting)
  }

  /** The same card as the door says it now: its text, its Allow and why not. A setting does not change while it waits. */
  function sameCard(was: Question, now: Question): boolean {
    if (was.kind !== 'card' || now.kind !== 'card') {return was.kind === now.kind}

    return was.card.fingerprint === now.card.fingerprint && was.card.canAllow === now.card.canAllow && was.card.refused === now.card.refused
  }

  /** The door's waiting cards changed. */
  function changed(view: ApprovalDoorView): void {
    update(view, settingView())
  }

  /** The Agents `setting` names, from main's reads; each by its id when they cannot be read. Never rejects. */
  async function names(setting: SettingQuestion): Promise<Named[]> {
    const ids = namedIn(setting)
    const alone = ids.map(id => ({ name: id, mascot: '' }))

    try {
      const read = await (deps.namesOf?.(ids) ?? alone)

      return read.length === ids.length ? read : alone
    } catch {
      return alone
    }
  }

  /** Main draws the eye to the app (slice 5, case c: the app's window may be minimised). Never in the card's way. */
  function attend() {
    try {
      deps.attention()
    } catch {
      // The taskbar never stands in the way of a card.
    }
  }

  return {
    changed,

    /** Brief 304, slice 3: main's setting questions changed (setting-door.ts `onChange`). */
    settingsChanged(view: SettingDoorView): void {
      update(deps.door.view(), view)
    },

    /** Slice 5a, "Show the question" in the app's window: brings this window forward with the card it shows, restoring
     *  the app's window if it is minimised. Takes nothing from the call but who sent it: never a card, so nothing can
     *  pick or swap the card shown. Heard only from a main frame of one of the app's own windows. With no card here,
     *  main looks again once (at most once a second); 'none' when there is still none. For the same card, more than
     *  once a second does nothing more; the first call for a new card is taken at once. */
    async bringForward(caller: DialogCaller): Promise<'none' | 'refused' | 'shown'> {
      const app = caller ? deps.appWindowOf(caller.sender) : null

      if (!app || !caller.senderFrame || caller.senderFrame !== app.webContents.mainFrame || (window && caller.sender === window.webContents)) {
        log('a call to show the question from outside the app\'s window was refused')

        return 'refused'
      }

      if (!deps.door.view().current && now() - lastLook >= WAIT_MS) {
        lastLook = now()
        await deps.door.lookAgain().catch(() => {})
      }

      const view = deps.door.view()
      const settings = settingView()
      const open = window && !window.isDestroyed()
      // What the window shows, or what it would show: a waiting card first (`update`).
      const shown = open && showing ? showing.question : view.current ? { kind: 'card' as const, card: view.current } : settings.current ? { kind: 'setting' as const, setting: settings.current } : null

      if (!shown) {
        log('show the question: no card waits in Joyfillia\'s own window')

        return 'none'
      }

      const key = keyOf(shown)

      if (open && lastAsk?.key === key && now() - lastAsk.at < WAIT_MS) {return 'shown'}
      lastAsk = { at: now(), key }

      if (app.isMinimized()) {app.restore()}

      if (open && window) {
        // Review 302, item 4: a window that was not in front starts its second again when it comes forward, whether or
        // not Electron says it got the focus. One already in front is not restarted: a call every second would stop
        // every answer.
        const wasInFront = window.isFocused()

        window.show()
        window.focus()

        if (!wasInFront && showing) {
          showing.armedAt = 0
          arm()
        }
      } else {
        // The person asks: a card whose page failed gets one more try, with one more reload.
        if (failed === key) {
          failed = null
          reloaded = null
        }

        update(view, settings)
      }

      log('the window was brought forward (show the question)')

      return 'shown'
    },

    /** The page asks what to show: the words and the token of this showing, or null. */
    async shown(caller: DialogCaller): Promise<{ token: string; words: DialogWords } | null> {
      if (!ownPage(caller) || !showing) {
        if (!ownPage(caller)) {log('a call from outside the window was refused')}

        return null
      }

      const current = showing
      const { question } = current

      const words = question.kind === 'card'
        ? dialogWords(question.card, await deps.whoOf(question.card).catch(() => ''), current.waiting, current.notice)
        : settingWords(question.setting, await names(question.setting), current.waiting, current.notice)

      if (showing !== current) {return null}
      current.seen = true
      arm()

      return { token: current.token, words }
    },

    /** The page asks for an answer to what it shows; for "once", `how` is what the page saw of the click (dialog.ts). */
    async answer(caller: DialogCaller, choice: unknown, token: unknown, how?: unknown): Promise<void> {
      if (!ownPage(caller) || !showing || token !== showing.token) {
        log('a call from outside the window was refused')

        return
      }

      if (choice !== 'deny' && choice !== 'once') {
        log('a choice the window does not offer was not taken')

        return
      }

      if (choice === 'once') {
        // Send-back 1 of slice 3: a yes from the page only for a click a pointer made (the page's word, dialog.ts) on a
        // press main itself saw, just before. Every "once" spends the press. The keyboard's road to a yes is Alt+A.
        const current = showing
        const pressed = current.pressedAt > 0 && now() - current.pressedAt <= PRESS_MS
        const kind = CLICK_KINDS.has(how) ? (how as string) : 'unknown'

        current.pressedAt = 0

        if (kind !== 'pointer') {
          log(`an allow from the page was refused: ${kind}`)

          return
        }

        if (!pressed) {
          log('an allow from the page was refused: no press seen by main')

          return
        }
      }

      press(choice, 'button')
    },

    /** The app quits: the window goes, nothing is answered. */
    close(): void {
      const gone = window

      stopWatch()
      window = null
      showing = null

      if (gone && !gone.isDestroyed()) {gone.destroy()}
    }
  }
}
