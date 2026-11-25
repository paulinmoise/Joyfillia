// The box on screen (stage 6, phase 5a): one plugin's page, in a webview of its own. The main process's box
// (`electron/joyfillia-plugin-box.ts`) overwrites the guest's preferences, checks the page, walls the session and
// serves its files; this element only asks for the plugin family's partition (kept in memory) and the plugin's own
// start page. It reads nothing from the page: not its title, not its icon, not what it logs.
import { useEffect, useRef, useState } from 'react'

import { boxInTab, pluginPartition, pluginStartUrl } from './api'

/** How far apart the box's focus and the Owner's let-go press in it may be, to hand it the keyboard (brief 195). */
export const HAND_OVER_MS = 2000

/** How long after the Owner's Tab left the app's page the box's focus may come, to hand it the keyboard (review 206,
 *  F6). Measured: about 3 ms. */
export const TAB_MS = 300

const handing = new WeakSet<HTMLElement>()

/**
 * Brief 195, fault 2: a workaround for the browser under the app, written once. Measured on the real app on
 * 25 November 2026 with Electron 44.9.3 (Chromium 152.0.7977.167): after a guest that held the keyboard is destroyed (the preview's
 * page, unmounted when the panel shows a plugin), a click in a box gives its field the caret and makes its webview the
 * page's active element, but the browser keeps sending every key to the app's own page. Neither the guest's nor the
 * window's `webContents.focus()`, nor a window blur and focus, nor `focus()` on the webview alone changes that; `blur()`
 * then `focus()` on the webview does, and the field keeps its caret. Look at it again when Electron changes.
 */
export function handKeyboardToGuest(view: HTMLElement): void {
  handing.add(view)

  try {
    view.blur()
    view.focus()
  } finally {
    handing.delete(view)
  }
}

export function Box({
  draft = false,
  id,
  inTab = false,
  muted = false,
  workspace
}: {
  /** A draft's box (phase 6): the draft family's partition, out of sight, never a tab. */
  draft?: boolean
  id: string
  /** On screen as a tab, not out of sight. */
  inTab?: boolean
  /** Plays no sound: a box out of sight. The webview has no attribute for it, so its guest is muted once attached. */
  muted?: boolean
  workspace: number
}) {
  const place = useRef<HTMLDivElement>(null)
  const filesOver = useFilesDraggedOverWindow()

  useEffect(() => {
    const partition = pluginPartition(id, workspace, draft)
    const into = place.current

    // A name the box would refuse is never asked for.
    if (!partition || !into) {
      return
    }

    const view = document.createElement('webview')

    // A page with no background of its own shows white, on the panel's white card.
    view.className = 'flex h-full w-full flex-1 bg-white'
    // The partition first: a page given a source before its partition would load in the window's own session.
    view.setAttribute('partition', partition)
    view.setAttribute('src', pluginStartUrl(id))
    const mute = () => (view as HTMLElement & { setAudioMuted?: (muted: boolean) => void }).setAudioMuted?.(true)

    if (muted) {
      view.addEventListener('did-attach', mute)
      view.addEventListener('dom-ready', mute)
    }

    into.append(view)

    const leave = inTab && !draft ? boxInTab(id, workspace) : () => undefined

    // Brief 195: the keyboard is handed to the box only when its webview took the focus and the Owner let go of a press
    // in this box, the two within HAND_OVER_MS, once for each such focus. The press is the box's main process's
    // (`BOX_PRESS_CHANNEL`): a page's script cannot make it, and a box merely shown has neither.
    let focusedAt = Number.NEGATIVE_INFINITY
    let pressedAt = Number.NEGATIVE_INFINITY

    const handOver = () => {
      const now = Date.now()

      if (now - focusedAt <= HAND_OVER_MS && now - pressedAt <= HAND_OVER_MS && document.activeElement === view) {
        focusedAt = Number.NEGATIVE_INFINITY
        pressedAt = Number.NEGATIVE_INFINITY
        handKeyboardToGuest(view)
      }
    }

    // Review 206, F6: the Owner's own Tab (or Shift+Tab) that moves the focus onto the box also hands it over.
    // Measured on the real app (25 November 2026, Electron 44.9.3): in the Tab's own task the app's page loses the
    // focus (a window blur); a few milliseconds later, in a task of its own, the window blurs again with the webview
    // active, then the webview's focus comes. So a key the browser made (`isTrusted`: a page's script cannot make one)
    // marks its own task; a window blur inside that task arms the box; the next settling of the focus decides: onto
    // this webview within TAB_MS hands over, anywhere else (or the focus coming back to the app) disarms.
    let tabTask = false
    let tabbedOutAt = Number.NEGATIVE_INFINITY

    const tabbed = (event: KeyboardEvent) => {
      if (event.isTrusted && event.key === 'Tab' && !event.altKey && !event.ctrlKey && !event.metaKey) {
        tabTask = true
        window.setTimeout(() => {
          tabTask = false
        }, 0)
      }
    }

    const windowBlurred = () => {
      if (tabTask) {
        tabbedOutAt = Date.now()
      } else if (document.activeElement !== view) {
        tabbedOutAt = Number.NEGATIVE_INFINITY
      }
    }

    const windowFocused = () => {
      tabbedOutAt = Number.NEGATIVE_INFINITY
    }

    const tookFocus = () => {
      if (handing.has(view)) {
        return
      }

      if (Date.now() - tabbedOutAt <= TAB_MS && document.activeElement === view) {
        tabbedOutAt = Number.NEGATIVE_INFINITY
        handKeyboardToGuest(view)

        return
      }

      tabbedOutAt = Number.NEGATIVE_INFINITY
      focusedAt = Date.now()
      handOver()
    }

    window.addEventListener('keydown', tabbed, true)
    window.addEventListener('blur', windowBlurred)
    window.addEventListener('focus', windowFocused)
    view.addEventListener('focus', tookFocus)

    const unheard =
      window.hermesDesktop?.onPluginBoxPress?.(pressedIn => {
        if (pressedIn === partition) {
          pressedAt = Date.now()
          handOver()
        }
      }) ?? (() => undefined)

    return () => {
      unheard()
      window.removeEventListener('keydown', tabbed, true)
      window.removeEventListener('blur', windowBlurred)
      window.removeEventListener('focus', windowFocused)
      view.removeEventListener('focus', tookFocus)
      leave()

      // A box taken down while it holds the focus gives it back first: a guest destroyed with the keyboard is what
      // leaves the next one without keys (brief 195).
      if (document.activeElement === view) {
        view.blur()
      }

      view.remove()
    }
  }, [draft, id, inTab, muted, workspace])

  return (
    <div className="relative flex min-h-0 flex-1">
      <div className="flex min-h-0 flex-1" data-joy-plugin-box={id} ref={place} />
      {/* A net, not a wall (review 176, S5): while files are dragged over the window the box is covered, so a file
          dropped after the drag crossed this page lands here, not in the plugin's page. A drag that enters the window
          over the box itself goes to the guest before this page sees it. */}
      {filesOver && (
        <div
          className="absolute inset-0"
          data-joy-plugin-drop-cover=""
          onDragOver={event => event.preventDefault()}
          onDrop={event => event.preventDefault()}
        />
      )}
    </div>
  )
}

function carriesFiles(event: Event): boolean {
  const types = (event as DragEvent).dataTransfer?.types

  return Boolean(types && Array.from(types).includes('Files'))
}

/** Whether a drag carrying files is over the app's window now. */
function useFilesDraggedOverWindow(): boolean {
  const [over, setOver] = useState(false)

  useEffect(() => {
    const enter = (event: Event) => {
      if (carriesFiles(event)) {
        setOver(true)
      }
    }

    const leave = (event: Event) => {
      if ((event as DragEvent).relatedTarget === null) {
        setOver(false)
      }
    }

    const done = () => setOver(false)

    window.addEventListener('dragenter', enter)
    window.addEventListener('dragleave', leave)
    window.addEventListener('drop', done)
    window.addEventListener('dragend', done)

    return () => {
      window.removeEventListener('dragenter', enter)
      window.removeEventListener('dragleave', leave)
      window.removeEventListener('drop', done)
      window.removeEventListener('dragend', done)
    }
  }, [])

  return over
}
