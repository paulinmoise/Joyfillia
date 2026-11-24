// The box on screen (stage 6, phase 5a): one plugin's page, in a webview of its own. The main process's box
// (`electron/joyfillia-plugin-box.ts`) overwrites the guest's preferences, checks the page, walls the session and
// serves its files; this element only asks for the plugin family's partition (kept in memory) and the plugin's own
// start page. It reads nothing from the page: not its title, not its icon, not what it logs.
import { useEffect, useRef } from 'react'

import { boxInTab, pluginPartition, pluginStartUrl } from './api'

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

    return () => {
      leave()
      view.remove()
    }
  }, [draft, id, inTab, muted, workspace])

  return <div className="flex min-h-0 flex-1" data-joy-plugin-box={id} ref={place} />
}
