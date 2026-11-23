// Where a screen asks for Get Pro (drawing JF-27). The dialog is `GetPro.tsx`; this opens it over
// whatever screen is open, in a small root of its own, so no screen that calls it needs a host.
import { createElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'

import { call } from '../brain/api'

import { GetPro } from './GetPro'

let open: { root: Root; node: HTMLElement } | null = null

/** Opens Get Pro. `why` is the add-on's sentence of the limit that was met, for the dialog's title;
 *  nothing is passed when the Owner opened it by hand. One at a time: a second call while one is open
 *  does nothing. */
export function openGetPro(why?: string): void {
  if (open || typeof document === 'undefined') {
    return
  }

  const node = document.createElement('div')
  document.body.appendChild(node)
  const root = createRoot(node)
  open = { root, node }
  root.render(createElement(GetPro, { why, onClose: closeGetPro }))
}

/** Closes Get Pro, if it is open. */
export function closeGetPro(): void {
  const was = open
  open = null

  if (was) {
    was.root.unmount()
    was.node.remove()
  }
}

const RENEW_EVERY_MS = 6 * 60 * 60 * 1000
let renewedAt = -Infinity

/** Asks the add-on to renew this computer's Pro token if it is due (the add-on decides; it renews once
 *  in 7 days). At most once every few hours from here. Never throws: Pro holds 30 days without it. */
export function renewPro(now = Date.now()): void {
  if (now - renewedAt < RENEW_EVERY_MS) {
    return
  }

  renewedAt = now
  void Promise.resolve()
    .then(() => call('/licence/pro/renew', { method: 'POST' }))
    .catch(() => undefined)
}

/** For tests. */
export function forgetRenewal(): void {
  renewedAt = -Infinity
}
