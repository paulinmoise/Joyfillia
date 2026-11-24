// The box on screen (stage 6, phase 5a): one plugin's page, in a webview of its own. The main process's box
// (`electron/joyfillia-plugin-box.ts`) overwrites the guest's preferences, checks the page, walls the session and
// serves its files; this element only asks for the plugin family's partition (kept in memory) and the plugin's own
// start page. It reads nothing from the page: not its title, not its icon, not what it logs.
import { useEffect, useRef, useState } from 'react'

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

    return () => {
      leave()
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
