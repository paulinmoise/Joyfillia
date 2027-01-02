// Plugins on screen (stage 6, phase 5a): the tabs in the tool panel, the Plugins button and its menu in the bar,
// and the boxes opened out of sight for an Agent's waiting action. Which plugins are open is kept in `api.ts`;
// each box is `Box.tsx`. A plugin's name and maker come only from the shelf's list and are drawn as text: never
// from its page.
import { lazy, type ReactNode, Suspense, useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { createPortal } from 'react-dom'

import { goTo } from '../hermes'
import { pluginBuilds as builds, plugins as words } from '../i18n/en/plugins'
import { cn } from '../ui/cn'

import {
  closeOldOutOfSight,
  heldByOwner,
  lookAtWaiting,
  openPlugin,
  OUT_OF_SIGHT,
  type Plugin,
  pluginsApi,
  type PluginsOpen,
  pluginsOpen,
  showPlugin,
  stopOutOfSight,
  takeAsked,
  watchPluginsOpen
} from './api'
import { Box } from './Box'
import { PayTheMaker } from './PayTheMaker'
import { PluginsIcon } from './PluginsIcon'
import { usePlugins } from './usePlugins'

const PLUGINS_PAGE = '/plugins'
/** While plugins are not paused, the shelf's list is read again this often (in looks), to learn of a pause. */
const LIST_AGAIN_EVERY = 30

// "New plugin…" (phase 6) is loaded when it is first opened: it reads the Workspaces, which the bar does not need.
const NewPluginHere = lazy(() => import('./NewPlugin').then(found => ({ default: found.NewPluginHere })))

/** Which plugins are open, as a React value. */
export function usePluginsOpen(): PluginsOpen {
  return useSyncExternalStore(watchPluginsOpen, pluginsOpen, pluginsOpen)
}

/** Who it is from, said by Joyfillia: a sender's email is framed in quotes, never part of the sentence. */
function noteOf(plugin: Plugin): string {
  switch (plugin.cameFrom) {
    case 'workspace':
      return plugin.maker

    case 'store':
      return words.tab.fromStore(plugin.maker)

    case 'sync':
      return words.tab.fromOtherComputer

    case 'shared':
      return words.tab.sharedBy(plugin.maker)

    default:
      return words.tab.by(plugin.maker)
  }
}

/** The panel's heading for the plugin shown: its manifest's name, and the maker the shelf kept. */
export function pluginHeading(open: PluginsOpen): { id: null | string; note: string; title: string } {
  const plugin = open.shown === null ? undefined : open.plugins.get(open.shown)

  if (!plugin) {
    return { id: null, note: '', title: words.tab.title }
  }

  // From a Workspace's folder, "Made in <Workspace>" stands in place of the "by" line (design, choice 4).
  return { id: plugin.id, note: noteOf(plugin), title: plugin.name }
}

/** The square of Stop. */
export function IconStop({ size = 15 }: { size?: number }) {
  return (
    <svg aria-hidden className="inline-block shrink-0" fill="currentColor" height={size} viewBox="0 0 24 24" width={size}>
      <rect height="12" rx="2" width="12" x="6" y="6" />
    </svg>
  )
}

/** What the tool panel's white card shows for plugins: the tabs and their boxes, in the Workspace on screen. */
export function PluginTabs({ workspace }: { workspace?: number }) {
  const open = usePluginsOpen()

  const tabs = open.tabs.flatMap(id => {
    const plugin = open.plugins.get(id)

    return plugin ? [plugin] : []
  })

  if (open.paused === true) {
    return <Quiet>{words.shelf.paused}</Quiet>
  }

  if (workspace === undefined) {
    return <Quiet>{words.tab.noWorkspace}</Quiet>
  }

  if (tabs.length === 0) {
    return <Quiet>{words.tab.none}</Quiet>
  }

  return (
    <>
      {tabs.length > 1 && (
        <div aria-label={words.tab.tabs} className="flex shrink-0 gap-1 overflow-x-auto border-b border-ink/8 p-1.5" role="tablist">
          {tabs.map(plugin => (
            <button
              aria-selected={plugin.id === open.shown}
              className={cn(
                'h-8 max-w-[220px] shrink-0 truncate rounded-chip px-3 text-small font-bold',
                plugin.id === open.shown ? 'bg-ink text-on-ink' : 'bg-ink/6 hover:bg-ink/10'
              )}
              key={plugin.id}
              onClick={() => showPlugin(plugin.id)}
              role="tab"
              type="button"
            >
              {plugin.name}
            </button>
          ))}
        </div>
      )}
      {/* Until the shelf has said plugins are not paused, no box is asked for. */}
      {open.paused === false && (
        <div className="relative flex min-h-0 flex-1">
          {tabs.map(plugin => (
            <section
              aria-label={words.tab.box(plugin.name)}
              className={cn('absolute inset-0 flex', plugin.id !== open.shown && 'invisible')}
              key={plugin.id}
            >
              <Box id={plugin.id} inTab workspace={workspace} />
            </section>
          ))}
        </div>
      )}
      {/* Stage 6, phase 8a: "Pay the maker", for the plugin in sight only. */}
      {open.paused === false && <PayTheMaker shown={open.shown} workspace={workspace} />}
    </>
  )
}

/**
 * The Plugins tool of the bar: the boxes opened out of sight for an Agent's waiting action, their sign, and the
 * Plugins button with its menu. One component, so a box drawn out of sight is never without its dot and its Stop
 * (send back 1 of brief 125): the button is drawn beside a conversation (`onShow` given), and on every other page
 * while a box runs out of sight. The bar draws it in one place on every page, so a box out of sight keeps running
 * when the page changes. The waiting list is read every 2 seconds while the window is open, and the close by age
 * runs on every tick whatever that request is doing; `api.ts` decides what opens and closes.
 */
export function PluginsTool({ onShow, shown = null }: { onShow?: (tool: 'plugin') => void; shown?: null | string }) {
  const open = usePluginsOpen()
  const [menu, setMenu] = useState(false)
  const [making, setMaking] = useState(false)
  const button = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    let looks = 0
    let busy = false

    const look = async () => {
      // A request that hangs holds nothing open: the close by age does not wait for it.
      closeOldOutOfSight(Date.now())

      if (busy) {
        return
      }

      busy = true
      looks += 1

      try {
        if (pluginsOpen().paused !== false || looks % LIST_AGAIN_EVERY === 0) {
          await pluginsApi.list()
        } else {
          const waiting = await pluginsApi.waiting()
          const now = Date.now()

          lookAtWaiting(waiting, now)
          // A call for a plugin the Owner stopped ends at once with his stop, not a 20-second wait (brief 166).
          const held = heldByOwner(waiting, now)

          if (held.length > 0) {
            void pluginsApi.stopped(held).catch(() => undefined)
          }
        }
      } catch {
        // Nothing seen waiting: a box out of sight still closes when idle or too old.
        lookAtWaiting([], Date.now())
      } finally {
        busy = false
      }
    }

    const every = window.setInterval(() => void look(), OUT_OF_SIGHT.lookEveryMs)

    return () => window.clearInterval(every)
  }, [])

  // A plugin opened from the Plugins page, or from this menu, is shown in the panel once there is one.
  useEffect(() => {
    if (onShow && takeAsked() && shown !== 'plugin') {
      onShow('plugin')
    }
  }, [open, shown, onShow])

  const running = open.paused === false ? open.outOfSight : []
  // Stage 6, phase 6: draft boxes an Agent's plugin_check opened, off screen like the others.
  const drafts = open.paused === false ? open.drafts : []
  const on = menu || shown === 'plugin'

  if (!onShow && running.length === 0 && drafts.length === 0) {
    return null
  }

  return (
    <>
      <button
        aria-expanded={menu}
        aria-haspopup="menu"
        aria-label={running.length > 0 ? words.menu.running(running.length) : words.menu.button}
        aria-pressed={on}
        className={cn(
          'relative flex h-10 shrink-0 items-center justify-center gap-2 rounded-field text-body font-bold [-webkit-app-region:no-drag]',
          on ? 'bg-ink px-3.5 text-on-ink' : 'w-10 bg-ink/6 text-ink hover:bg-ink/10'
        )}
        data-joy-bar-button=""
        onClick={() => setMenu(now => !now)}
        ref={button}
        type="button"
      >
        <PluginsIcon size={17} />
        {on && <span data-joy-word="tool">{words.menu.button}</span>}
        {running.length > 0 && <span aria-hidden className="absolute top-1.5 right-1.5 size-2 rounded-full bg-signal ring-2 ring-white" data-joy-plugins-dot="" />}
      </button>
      {menu && <PluginsMenu anchor={button.current} onClose={() => setMenu(false)} onNew={() => setMaking(true)} open={open} />}
      {making && (
        <Suspense fallback={null}>
          <NewPluginHere onClose={() => setMaking(false)} />
        </Suspense>
      )}
      {(running.length > 0 || drafts.length > 0) &&
        // Off screen, at a size a page can lay itself out in, muted, and hidden from reading and from the keyboard.
        createPortal(
          <div aria-hidden="true" className="pointer-events-none fixed top-0 -left-[10000px] flex h-[600px] w-[800px]" data-joy-plugins-out-of-sight="" inert>
            {running.map(box => (
              <Box id={box.id} key={`${box.id} ${box.workspace}`} muted workspace={box.workspace} />
            ))}
            {drafts.map(box => (
              <Box draft id={box.id} key={`${box.id} ${box.workspace} draft`} muted workspace={box.workspace} />
            ))}
          </div>,
          document.body
        )}
    </>
  )
}

function PluginsMenu({ anchor, onClose, onNew, open }: { anchor: HTMLElement | null; onClose: () => void; onNew: () => void; open: PluginsOpen }) {
  const { shelf, unreachable } = usePlugins()
  const paused = open.paused === true
  const box = anchor?.getBoundingClientRect()
  const nameOf = (id: string) => open.plugins.get(id)?.name ?? id

  return createPortal(
    <>
      <button aria-label={words.menu.close} className="fixed inset-0 z-[80] cursor-default" onClick={onClose} tabIndex={-1} type="button" />
      <div
        aria-label={words.menu.button}
        className="fixed z-[81] flex w-[280px] flex-col gap-0.5 rounded-group border-[1.5px] border-white bg-canvas p-1.5 text-ink shadow-hero"
        onKeyDown={event => event.key === 'Escape' && onClose()}
        role="menu"
        style={{ top: (box?.bottom ?? 0) + 6, left: Math.max(8, (box?.right ?? 280) - 280) }}
      >
        {paused && <p className="px-2.5 py-2 text-small text-ink-soft">{words.shelf.paused}</p>}
        {shelf === null ? (
          <p className="px-2.5 py-2 text-small text-ink-soft">{unreachable ? words.menu.unreachable : words.menu.loading}</p>
        ) : shelf.plugins.length === 0 ? (
          <p className="px-2.5 py-2 text-small text-ink-soft">{words.menu.empty}</p>
        ) : (
          shelf.plugins.map(plugin => (
            <button
              className="flex items-center gap-2.5 rounded-row px-2.5 py-2 text-left text-body font-bold hover:bg-ink/6 disabled:opacity-50 disabled:hover:bg-transparent"
              disabled={paused}
              key={plugin.id}
              onClick={() => {
                onClose()
                openPlugin(plugin.id)
              }}
              role="menuitem"
              type="button"
            >
              <span aria-hidden className="flex size-7 shrink-0 items-center justify-center rounded-[9px] bg-ink/6">
                <PluginsIcon size={15} />
              </span>
              <span className="min-w-0 flex-1 truncate">{plugin.name}</span>
            </button>
          ))
        )}
        {open.outOfSight.map(running => (
          <div className="flex items-center gap-2 rounded-row bg-signal/26 px-2.5 py-1.5" key={`${running.id} ${running.workspace}`}>
            <span aria-hidden className="size-2 shrink-0 rounded-full bg-signal" />
            <span className="min-w-0 flex-1 truncate text-small">{words.menu.answering(nameOf(running.id))}</span>
            <button
              aria-label={words.menu.stop(nameOf(running.id))}
              className="flex size-7 shrink-0 items-center justify-center rounded-field bg-ink/6 hover:bg-ink/10"
              onClick={() => stopOutOfSight(running.id, running.workspace)}
              type="button"
            >
              <IconStop size={13} />
            </button>
          </div>
        ))}
        {open.drafts.map(running => (
          <div className="flex items-center gap-2 rounded-row bg-signal/26 px-2.5 py-1.5" key={`${running.id} ${running.workspace} draft`}>
            <span aria-hidden className="size-2 shrink-0 rounded-full bg-signal" />
            <span className="min-w-0 flex-1 truncate text-small">{builds.draftRunning(running.id)}</span>
            <button
              aria-label={builds.draftStop(running.id)}
              className="flex size-7 shrink-0 items-center justify-center rounded-field bg-ink/6 hover:bg-ink/10"
              onClick={() => stopOutOfSight(running.id, running.workspace, Date.now(), true)}
              type="button"
            >
              <IconStop size={13} />
            </button>
          </div>
        ))}
        <span aria-hidden className="mx-2 my-1 h-px bg-ink/10" />
        <button
          className="rounded-row px-2.5 py-2 text-left text-body hover:bg-ink/6"
          onClick={() => {
            onClose()
            goTo(PLUGINS_PAGE)
          }}
          role="menuitem"
          type="button"
        >
          {words.menu.all}
        </button>
        <button
          className="rounded-row px-2.5 py-2 text-left text-body hover:bg-ink/6"
          onClick={() => {
            onClose()
            onNew()
          }}
          role="menuitem"
          type="button"
        >
          {builds.menuItem}
        </button>
      </div>
    </>,
    document.body
  )
}

function Quiet({ children }: { children: ReactNode }) {
  return <p className="m-auto max-w-[320px] px-6 py-10 text-center text-body text-ink-soft">{children}</p>
}
