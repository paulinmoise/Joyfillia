import type { Terminal } from '@xterm/xterm'

import { writeClipboardText } from '@/lib/clipboard'
import { triggerHaptic } from '@/lib/haptics'
import { keybindHandled } from '@/lib/keybinds/handled-keys'

import { terminalClipboardIntent } from './clipboard'
import { isMacPlatform } from './selection'
import { registerTerminalContextMenu } from './terminal-context-menu'
import { showTypingNote } from './typing-notes'

// `onData` also carries xterm-generated replies to DSR/CPR/DA queries during
// shell startup. Treat only real key events (plus explicit paste/drop/inject
// paths) as user activity, or an untouched refresh re-saves boot rows.
export function bindTerminalActivity(term: Terminal, host: HTMLElement, markActivity: () => void): () => void {
  const keyDisposable = term.onKey(markActivity)

  const onPointerActivity = (event: PointerEvent) => {
    if (event.button === 1 || term.modes.mouseTrackingMode !== 'none') {
      markActivity()
    }
  }

  const onWheelActivity = () => {
    if (term.modes.mouseTrackingMode !== 'none') {
      markActivity()
    }
  }

  host.addEventListener('beforeinput', markActivity)
  host.addEventListener('compositionstart', markActivity)
  host.addEventListener('pointerdown', onPointerActivity)
  host.addEventListener('wheel', onWheelActivity)

  return () => {
    keyDisposable.dispose()
    host.removeEventListener('beforeinput', markActivity)
    host.removeEventListener('compositionstart', markActivity)
    host.removeEventListener('pointerdown', onPointerActivity)
    host.removeEventListener('wheel', onWheelActivity)
  }
}

/** What main answers a paste (brief 308): it pasted, only the first line, or saw no paste key. */
export interface MainPaste {
  pasted: boolean
  cut: boolean
  refused: boolean
}

/** A paste event this soon after a chord the page already sent to main is that chord's own: it is not sent twice. */
const CHORD_PASTE_MS = 500

// Right-click menu, the focus-routed Ctrl/Cmd+R, and copy/paste chords. Paste
// and ^R count as session activity. Returns the context-menu registration teardown.
// JOYBOT: brief 308 slice 3. With `pasteFromMain` (the desktop app, where main judges every write), the page never
// types the clipboard: the chord and any paste event ask main, which reads it itself; the right-click Paste only shows
// how to paste, since main cannot see which item was clicked. Without it (no main to ask), paste works as before.
export function bindTerminalClipboard(
  term: Terminal,
  host: HTMLElement,
  markActivity: () => void,
  writeInput: (data: string) => void,
  hasSession: () => boolean,
  pasteFromMain?: () => Promise<MainPaste | null>
): () => void {
  let chordAt = -Infinity

  const askMain = (paste: () => Promise<MainPaste | null>) =>
    void paste()
      .then(result => {
        if (result?.pasted) {
          markActivity()
        }

        if (result?.cut) {
          showTypingNote(term, 'firstLineOnly')
        } else if (result?.refused) {
          showTypingNote(term, 'pasteWithKeys')
        }
      })
      .catch(() => {
        // Main could not be asked: nothing was pasted.
      })

  const onPasteEvent = (event: Event) => {
    if (!pasteFromMain) {
      return
    }

    // Kept from xterm, whose own paste would type the clipboard from the page.
    event.preventDefault()
    event.stopImmediatePropagation()

    if (Date.now() - chordAt < CHORD_PASTE_MS) {
      return
    }

    askMain(pasteFromMain)
  }

  host.addEventListener('paste', onPasteEvent, true)

  // The app context menu resolves right-clicks on this host through the
  // registered handle: xterm's selection is not a DOM selection, so the
  // DOM resolver would see nothing here. The same handle answers the
  // focus-routed Ctrl/Cmd+R: main claimed the keystroke, so re-deliver the
  // ^R byte to the PTY ourselves (#96482).
  const unregisterContextMenu = registerTerminalContextMenu(host, {
    getSelection: () => term.getSelection(),
    paste: text => {
      if (pasteFromMain) {
        showTypingNote(term, 'pasteWithKeys')

        return
      }

      markActivity()
      term.focus()
      term.paste(text)
    },
    reload: () => {
      markActivity()
      writeInput('\x12')
    },
    selectAll: () => term.selectAll(),
    // Main claimed the close-tab chord; preserve readline word erase while
    // the shell is alive, and let the caller close a disconnected tab.
    wordErase: () => {
      markActivity()

      if (!hasSession()) {
        return false
      }

      writeInput('\x17')

      return true
    }
  })

  // Copy/paste chords. Returning false stops xterm from also sending the key
  // to the PTY; every path that doesn't copy or paste returns true, so plain
  // Ctrl+C with no selection still interrupts the running process.
  term.attachCustomKeyEventHandler(event => {
    // The window keybind dispatcher runs in capture, before xterm. A plain Alt
    // chord it ran as a Hermes action (a browser tab's Alt+T, Alt+[) must not
    // also reach the shell as its Meta key (ESC t, ESC [). Ctrl chords stay
    // shared, as natively: Ctrl+D is still EOF and Ctrl+B a tmux prefix.
    if (keybindHandled(event) && event.altKey && !event.ctrlKey && !event.metaKey) {
      return false
    }

    const intent = terminalClipboardIntent(event, {
      hasSelection: Boolean(term.getSelection()),
      isMac: isMacPlatform()
    })

    if (!intent) {
      return true
    }

    event.preventDefault()

    if (intent === 'copy') {
      const text = term.getSelection()
      // Write through the main process: the renderer's clipboard API throws
      // "Write permission denied" whenever the document isn't focused.
      void writeClipboardText(text).catch(() => {
        // Clipboard unavailable — the selection stays put so the user can retry.
      })
      term.clearSelection()
      triggerHaptic('selection')

      return false
    }

    if (pasteFromMain) {
      chordAt = Date.now()
      askMain(pasteFromMain)

      return false
    }
    void (async () => {
      const text = (await window.hermesDesktop?.readClipboard?.()) ?? ''

      if (text) {
        markActivity()
        term.paste(text)
      }
    })()

    return false
  })

  return () => {
    host.removeEventListener('paste', onPasteEvent, true)
    unregisterContextMenu()
  }
}
