// "Pay the maker" (stage 6, phase 8a; stage-6-design.md, the screens and choice 12). A paid plugin asks through the
// door's `checkout` (plugin_door.py owns that rule); this dialog shows the ask, drawn by Joyfillia, never by the
// plugin, and opens the maker's checkout in the browser only on the Owner's press.
//
// - Only the plugin in sight asks, while the Owner looks: the tab shown in the Workspace on screen. An ask from any
//   other box (one opened out of sight for an Agent's action shares the plugin's session, so the main process cannot
//   tell), and every ask already standing when the panel or a tab is first looked at, is answered "not now", unseen.
// - "Open the checkout" takes no press for ARM_MS after the dialog appears or the window comes back to the front, and
//   never the keyboard's focus when it appears, so a press or a key meant for the plugin opens nothing. An Agent cannot
//   open the checkout: only the Owner's own press does.
// - The address is never in the list: only the Owner's yes gets it from the add-on, and it is opened only when it is
//   https at exactly the host the dialog named.
// - The title is Joyfillia's words alone. The name and the maker each stand on a line of their own after Joyfillia's
//   label, only whole (`shownName`, the add-on's `shown_name` again; whether a name looks like Joyfillia's is the
//   add-on's one rule); otherwise "This plugin" and "its maker" stand for them. All is drawn as text.
import { useEffect, useRef, useState } from 'react'

import { call } from '../brain/api'
import { payTheMaker as words } from '../i18n/en/plugins'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

import { isPluginId, MAX, OUT_OF_SIGHT } from './api'

/** How long "Open the checkout" takes no press after the dialog appears, or after the window comes back to the front. */
export const ARM_MS = 1000
/** The longest name the dialog shows whole (the add-on's `MOST_SHOWN_NAME`). */
const MOST_SHOWN_NAME = 60

// What the eye cannot see or trust: controls, formats, private and unassigned characters, separators, every space but
// the plain one, the fillers and blanks that draw nothing, variation selectors, a mark standing on nothing, and every
// mark that reads as a quote: Unicode's opening and closing quotes (Pi, Pf) and the add-on's `_QUOTE_LIKE`.
const UNSEEN =
  /[\p{Cc}\p{Cf}\p{Co}\p{Cn}\p{Cs}\p{Zl}\p{Zp}\p{Pi}\p{Pf}\u00a0\u1680\u2000-\u200a\u202f\u205f\u3000"'`\u00b4\u02b9-\u02bd\u02ee\u02dd\u2032-\u2037\u2057\u275b-\u275e\u2760\u301d-\u301f\uff02\uff07\u201a\u201e]|(?:^|\s)\p{M}/u

// Characters of other kinds that draw or change nothing: the combining grapheme joiner, the Hangul fillers, the
// Mongolian free variation selectors, the blank braille pattern and every variation selector (the add-on's list).
const UNSEEN_CODES = new Set([
  0x034f, 0x115f, 0x1160, 0x180b, 0x180c, 0x180d, 0x180e, 0x180f, 0x2800, 0x3164, 0xffa0,
  ...Array.from({ length: 16 }, (_, at) => 0xfe00 + at),
  ...Array.from({ length: 240 }, (_, at) => 0xe0100 + at)
])

/** An open ask to be paid, as `GET /plugins/checkouts` says it. */
export interface Ask {
  ask: number
  plugin: string
  workspace: number
  /** Null: "this plugin". */
  name: null | string
  /** Null: "its maker". */
  maker: null | string
  cameFrom: string
  host: string
}

const HOST = /^(?=.{1,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/
const isCount = (value: unknown): value is number => typeof value === 'number' && Number.isSafeInteger(value) && value > 0

/** A name as the dialog shows it in quotes: whole, or null. */
export function shownName(value: unknown): null | string {
  if (typeof value !== 'string' || value.length < 1 || value.length > MOST_SHOWN_NAME || value !== value.trim() || UNSEEN.test(value) || Array.from(value).some(c => UNSEEN_CODES.has(c.codePointAt(0) ?? 0))) {
    return null
  }

  return value
}

/** One row of the list, read whole, or null. */
export function toAsk(row: unknown): Ask | null {
  if (typeof row !== 'object' || row === null) {
    return null
  }

  const { ask, plugin, workspace, name, maker, came_from: cameFrom, host } = row as Record<string, unknown>

  if (
    !isCount(ask) ||
    typeof plugin !== 'string' ||
    !isPluginId(plugin) ||
    !isCount(workspace) ||
    (name !== null && typeof name !== 'string') ||
    (maker !== null && typeof maker !== 'string') ||
    typeof cameFrom !== 'string' ||
    typeof host !== 'string' ||
    host.length > MAX.host ||
    !HOST.test(host)
  ) {
    return null
  }

  return { ask, plugin, workspace, name: shownName(name), maker: shownName(maker), cameFrom, host }
}

/** The address to open for an ask whose dialog named `host`: https, that host exactly, no name, password or port; the
 *  address as parsed, so what opens is what was checked. */
export function opensAt(address: unknown, host: string): null | string {
  if (typeof address !== 'string') {
    return null
  }

  try {
    const url = new URL(address)

    return url.protocol === 'https:' && url.hostname === host && !url.port && !url.username && !url.password ? url.href : null
  } catch {
    return null
  }
}

export const checkoutsApi = {
  /** The open asks. A row that cannot be read whole is left out. */
  async asks(): Promise<Ask[]> {
    const wire = await call<{ checkouts?: unknown }>('/plugins/checkouts')

    return Array.isArray(wire.checkouts) ? wire.checkouts.flatMap(row => toAsk(row) ?? []) : []
  },

  /** The Owner's answer, once. On a yes, the address the add-on hands over; else null. */
  async answer(ask: number, open: boolean): Promise<unknown> {
    const wire = await call<{ address?: unknown }>(`/plugins/checkouts/${ask}`, { method: 'POST', body: { open } })

    return open ? wire.address : null
  }
}

/** Mounted beside the plugin tabs: the plugin `shown` in `workspace` is the one in sight. */
export function PayTheMaker({ shown, workspace }: { shown: null | string; workspace?: number }) {
  const [asked, setAsked] = useState<Ask | null>(null)
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)
  const [armed, setArmed] = useState(false)
  const seen = useRef(new Set<number>())
  const shownAsk = useRef<Ask | null>(null)

  /** Shows `found` unless another ask is on screen already. */
  const show = (found: Ask): boolean => {
    if (shownAsk.current) {
      return false
    }

    shownAsk.current = found
    setAsked(found)

    return true
  }

  useEffect(() => {
    let live = true
    let looking = false
    // The first list read after the panel, the tab or the Workspace came into sight: whatever stands there was asked
    // while the Owner was not looking (a box out of sight, an Agent's action), so it is answered "not now", unseen.
    let first = true

    const look = async () => {
      if (looking) {
        return
      }

      looking = true

      try {
        const listed = await checkoutsApi.asks()
        const standing = first
        first = false

        for (const found of listed) {
          if (!live || seen.current.has(found.ask)) {
            continue
          }

          seen.current.add(found.ask)

          const inSight = !standing && found.plugin === shown && found.workspace === workspace

          // Standing before the Owner looked, out of sight, or while another ask is on screen: "not now", unseen.
          if (!inSight || !show(found)) {
            void checkoutsApi.answer(found.ask, false).catch(() => undefined)
          }
        }
      } catch {
        // Nothing read: nothing shown. An ask nobody answers goes by itself in a minute.
      } finally {
        looking = false
      }
    }

    void look()
    const every = window.setInterval(() => void look(), OUT_OF_SIGHT.lookEveryMs)

    return () => {
      live = false
      window.clearInterval(every)
    }
    // Looked at again from the start when the tab in sight changes, so an ask is judged by the tab shown now.
  }, [shown, workspace])

  // "Open the checkout" takes no press for ARM_MS after the dialog appears, and again after the window or the page comes
  // back to the front: a press or a key meant for the plugin, landing as the dialog appears, opens nothing.
  useEffect(() => {
    if (!asked) {
      return
    }

    let timer = 0

    const arm = () => {
      setArmed(false)
      window.clearTimeout(timer)
      timer = window.setTimeout(() => setArmed(true), ARM_MS)
    }

    const shownAgain = () => {
      if (window.document.visibilityState !== 'hidden') {
        arm()
      }
    }

    arm()
    window.addEventListener('focus', arm)
    window.document.addEventListener('visibilitychange', shownAgain)

    return () => {
      window.clearTimeout(timer)
      window.removeEventListener('focus', arm)
      window.document.removeEventListener('visibilitychange', shownAgain)
    }
  }, [asked])

  const close = () => {
    shownAsk.current = null
    setAsked(null)
    // The next dialog's first render cannot be pressed either: its own effect only starts the wait after it is drawn.
    setArmed(false)
    setBusy(false)
    setFailed(false)
  }

  if (!asked) {
    return null
  }

  const notNow = () => {
    void checkoutsApi.answer(asked.ask, false).catch(() => undefined)
    close()
  }

  const open = async () => {
    if (!armed) {
      return
    }

    setBusy(true)
    setFailed(false)

    try {
      const address = opensAt(await checkoutsApi.answer(asked.ask, true), asked.host)

      if (!address) {
        throw new Error('not the checkout the dialog named')
      }

      await window.hermesDesktop.openExternal(address)
      close()
    } catch {
      setBusy(false)
      setFailed(true)
    }
  }

  return (
    <Dialog onClose={failed ? close : notNow} title={words.title}>
      {/* On lines of their own after Joyfillia's labels: no mark in a name can close anything. */}
      <p className="-mt-2 text-small text-ink-soft" data-joy-pay-line="">
        {words.plugin(asked.name)}
      </p>
      <p className="-mt-3 text-small text-ink-soft" data-joy-pay-line="">
        {words.maker(asked.maker)}
      </p>
      <p className="text-body-lg leading-[24px]">{words.line(asked.host)}</p>
      {failed && (
        <p className="text-small text-ink-soft" role="alert">
          {words.failed}
        </p>
      )}
      <div className="flex justify-end gap-2.5">
        {/* The focus goes to "Not now", never to "Open the checkout": a key meant for the plugin opens nothing. */}
        <Button autoFocus onClick={failed ? close : notNow} size="lg" variant="outline">
          {words.notNow}
        </Button>
        <Button disabled={!armed || busy || failed} onClick={() => void open()} size="lg">
          {words.open}
        </Button>
      </div>
    </Dialog>
  )
}
