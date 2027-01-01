// A guided Session before it starts (JF-16, stage 4 phase 8): the item's title, its steps, its exact
// instruction to read, copy or change, and "Start". The instruction is the Library's own text as the
// app sends it (`library.py` reads it, `guidedOf` hands it over trimmed, and refuses one the app or the
// engine would change or run as a command), shown as text and sent so: every word this Session gives the Agent
// is on the screen. What every Session gives it beside them, the Brain and the folder, the screen says too.
import { host } from '@hermes/plugin-sdk'
import { useEffect, useState, useSyncExternalStore } from 'react'

import type { DraftSession } from '../draft'
import { t } from '../i18n'
import { type Guided, guidedOf, type LibraryItem } from '../library/api'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { IconChevronDown } from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'
import type { MascotName } from '../ui/mascots/names'

const text = t.library.guided

// ── the guided start that waits for its new Session ─────────────────────────

interface Waiting {
  agentId: string
  folder: string
  guided: Guided
}

let waiting: null | Waiting = null
const listeners = new Set<() => void>()

function setWaiting(next: null | Waiting): void {
  if (waiting !== next) {
    waiting = next
    listeners.forEach(listener => listener())
  }
}

const subscribe = (listener: () => void) => {
  listeners.add(listener)

  return () => listeners.delete(listener)
}

const read = () => waiting

/** Forgets the guided start that waits, so the new Session is an ordinary one. */
export function forgetGuided(): void {
  setWaiting(null)
}

/**
 * Starts a guided Session from a Library item: a new Session in `folder` with `agentId`, drawn as on
 * JF-16. Gives the sentence when nothing was started (Free's limit, or an item that is not plainly a
 * guided Session); the Owner has been told by then.
 */
export async function startGuided(item: LibraryItem, agentId: string, folder: string): Promise<null | string> {
  const guided = guidedOf(item)

  if (!guided) {
    host.notify({ kind: 'error', message: text.unreadable })

    return text.unreadable
  }

  // Loaded only here: a new Session's page (drawn inside the engine app's own opening) never loads it.
  const { startSession } = await import('../hermes')
  const mine: Waiting = { agentId, folder, guided }
  setWaiting(mine)
  const refused = await startSession(agentId, folder)

  if (refused && waiting === mine) {
    setWaiting(null)
  }

  return refused
}

/** The guided Session waiting for this new Session, or null for an ordinary one. */
export function useGuided(draft: DraftSession): Guided | null {
  const now = useSyncExternalStore(subscribe, read, read)

  return now && now.agentId === draft.agentId && now.folder === draft.folder ? now.guided : null
}

/** What a Session with no first message is called, in the list and the bar: a guided one by its own title. */
export function useDraftTitle(draft: DraftSession | null): string {
  const now = useSyncExternalStore(subscribe, read, read)

  return draft && now && now.agentId === draft.agentId && now.folder === draft.folder ? now.guided.name : t.shell.sessions.fresh
}

// How many guided screens are drawn. Leaving the screen forgets the guided start, after a moment,
// so a screen drawn twice in a row (React's strict mode) keeps it.
let drawn = 0

function useForgottenWhenLeft(): void {
  useEffect(() => {
    drawn += 1

    return () => {
      drawn -= 1
      const was = waiting
      setTimeout(() => {
        if (drawn === 0 && waiting === was) {
          setWaiting(null)
        }
      }, 0)
    }
  }, [])
}

// ── the screen ───────────────────────────────────────────────────────────────

export function GuidedSession({ guided, agent }: { guided: Guided; agent: { name: string; face: MascotName } }) {
  const [open, setOpen] = useState(false)
  const [copied, setCopied] = useState(false)
  const [sent, setSent] = useState(false)

  useForgottenWhenLeft()

  const start = () => {
    // The message box of the new Session on screen, as if the Owner had typed every word and pressed Enter.
    if (host.composer.submit(null, guided.instruction)) {
      setSent(true)
    } else {
      host.notify({ kind: 'error', message: text.notSent })
    }
  }

  const changeFirst = async () => {
    if (await host.composer.setDraft(null, guided.instruction)) {
      forgetGuided()
    } else {
      host.notify({ kind: 'error', message: text.notSent })
    }
  }

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(guided.instruction)
      setCopied(true)
    } catch {
      host.notify({ kind: 'error', message: text.copyFailed })
    }
  }

  // The message box lies over the bottom of the thread. The engine's own opening keeps clear of it with
  // `padding-bottom: var(--composer-measured-height)` (styles.css, [data-slot='aui_intro']); this page is
  // drawn in its place, so it leaves the same room, and Start scrolls above the box on a short window.
  return (
    <div
      className="pointer-events-auto flex w-full min-w-0 flex-col items-center gap-5 px-6 pt-6 pb-[var(--composer-measured-height)] text-ink"
      data-slot="joybot-guided-session"
    >
      <Mascot mood="idle" name={agent.face} size={110} />
      <h2 className="text-center font-display text-[46px] leading-[54px] font-semibold tracking-display">{guided.name}</h2>
      <p className="max-w-[640px] text-center text-[17px] leading-6 text-ink-soft">{text.lead(agent.name, guided.line)}</p>
      <div className="flex w-full max-w-[890px] flex-col gap-3 text-left">
        <Glass className="flex flex-col gap-3 px-6 py-5">
          <h3 className="text-strong font-bold">{text.steps}</h3>
          <ol className="flex list-decimal flex-col gap-2 pl-6 text-body-lg marker:font-bold">
            {guided.steps.map((step, at) => (
              <li className="pl-2" key={at}>
                {step}
              </li>
            ))}
          </ol>
        </Glass>
        <button
          aria-expanded={open}
          className="flex w-fit items-center gap-1.5 text-body font-bold underline underline-offset-2"
          onClick={() => setOpen(now => !now)}
          type="button"
        >
          <IconChevronDown className={open ? undefined : '-rotate-90'} size={14} />
          {text.show}
        </button>
        {open && (
          <>
            {/* Text, never markup: React writes it as a text node, every space and line break kept. */}
            <div
              className="max-h-[220px] overflow-y-auto rounded-group border border-ink/15 bg-white px-5 py-4 text-body-lg whitespace-pre-wrap break-words"
              data-testid="guided-instruction"
              tabIndex={0}
            >
              {guided.instruction}
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="text-small text-ink-soft">{text.every(agent.name)}</span>
              <span className="flex gap-2">
                <Button onClick={() => void copy()} size="md" variant="outline">
                  {copied ? text.copied : text.copy}
                </Button>
                <Button onClick={() => void changeFirst()} size="md" variant="outline">
                  {text.change}
                </Button>
              </span>
            </div>
          </>
        )}
        <div className="flex items-center gap-5 pt-2">
          <Button disabled={sent} onClick={start} size="lg">
            {text.start}
          </Button>
          <span className="text-small text-ink-soft">{text.startLine}</span>
        </div>
      </div>
    </div>
  )
}
