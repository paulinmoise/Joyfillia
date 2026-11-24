// "Pay the maker" (stage 6, phase 8a; stage-6-design.md, the screens and choice 12). A paid plugin asks through the
// door's `checkout` (plugin_door.py owns that rule); this dialog shows the ask, drawn by Joyfillia, never by the
// plugin, and opens the maker's checkout in the browser only on the Owner's press.
//
// - Only the plugin in sight asks: the tab shown in the Workspace on screen. An ask from any other box (one opened
//   out of sight for an Agent's action shares the plugin's session, so the main process cannot tell) is answered
//   "not now" at once, unseen. An Agent therefore has no way to this dialog.
// - The address is never in the list: only the Owner's yes gets it from the add-on, and it is opened only when it is
//   https at exactly the host the dialog named.
// - The maker, the name and the host are someone else's words: cut and drawn as text.
import { useEffect, useRef, useState } from 'react'

import { call } from '../brain/api'
import { plugins as pluginWords, payTheMaker as words } from '../i18n/en/plugins'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

import { cut, isPluginId, MAX, OUT_OF_SIGHT } from './api'

/** An open ask to be paid, as `GET /plugins/checkouts` says it. */
export interface Ask {
  ask: number
  plugin: string
  workspace: number
  name: string
  maker: string
  cameFrom: string
  host: string
}

const HOST = /^(?=.{1,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/
const isCount = (value: unknown): value is number => typeof value === 'number' && Number.isSafeInteger(value) && value > 0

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
    typeof name !== 'string' ||
    typeof maker !== 'string' ||
    typeof cameFrom !== 'string' ||
    typeof host !== 'string' ||
    host.length > MAX.host ||
    !HOST.test(host)
  ) {
    return null
  }

  return { ask, plugin, workspace, name: cut(name, MAX.name), maker: cut(maker, MAX.maker), cameFrom, host }
}

/** The address to open for an ask whose dialog named `host`: https, that host exactly, no name, password or port. */
export function opensAt(address: unknown, host: string): null | string {
  if (typeof address !== 'string') {
    return null
  }

  try {
    const url = new URL(address)

    return url.protocol === 'https:' && url.hostname === host && !url.port && !url.username && !url.password ? address : null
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

    const look = async () => {
      if (looking) {
        return
      }

      looking = true

      try {
        for (const found of await checkoutsApi.asks()) {
          if (!live || seen.current.has(found.ask)) {
            continue
          }

          seen.current.add(found.ask)

          const inSight = found.plugin === shown && found.workspace === workspace

          // Out of sight, or while another ask is on screen: "not now", unseen.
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

  const close = () => {
    shownAsk.current = null
    setAsked(null)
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

  const madeHere = asked.cameFrom === 'workspace'
  const note = madeHere ? asked.maker : asked.cameFrom === 'store' ? pluginWords.tab.fromStore(asked.maker) : pluginWords.tab.by(asked.maker)

  return (
    <Dialog onClose={failed ? close : notNow} title={madeHere ? words.titleMadeHere(asked.name) : words.title(asked.maker)}>
      <p className="-mt-2 text-small text-ink-soft">{note}</p>
      <p className="text-body-lg leading-[24px]">{words.line(asked.host)}</p>
      {failed && (
        <p className="text-small text-ink-soft" role="alert">
          {words.failed}
        </p>
      )}
      <div className="flex justify-end gap-2.5">
        <Button onClick={failed ? close : notNow} size="lg" variant="outline">
          {words.notNow}
        </Button>
        <Button disabled={busy || failed} onClick={() => void open()} size="lg">
          {words.open}
        </Button>
      </div>
    </Dialog>
  )
}
