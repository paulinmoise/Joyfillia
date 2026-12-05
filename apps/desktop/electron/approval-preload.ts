// JOYBOT: brief 282, slice 2. The Approval window's preload: exactly two calls. `shown` asks main what to show;
// `answer` asks main for "deny" or "once" for the showing named by its token. Anything else is dropped here, and main
// checks every call again (approval-window.ts).
import { contextBridge, ipcRenderer } from 'electron'

contextBridge.exposeInMainWorld('approvalDialog', {
  shown: () => ipcRenderer.invoke('approval-dialog:shown'),
  // Slice 3, send-back 1: with "once", what the page saw of the click (dialog.ts `ClickKind`); main checks it.
  answer: (choice: unknown, token: unknown, how?: unknown) => {
    if ((choice === 'deny' || choice === 'once') && typeof token === 'string' && token.length <= 64) {
      ipcRenderer.send('approval-dialog:answer', choice, token, typeof how === 'string' && how.length <= 16 ? how : undefined)
    }
  }
})
