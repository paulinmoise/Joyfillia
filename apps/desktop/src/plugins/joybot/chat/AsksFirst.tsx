import { host, useValue } from '@hermes/plugin-sdk'
import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'

import { useSpeaker } from '../conversations'
import { useDraftSession } from '../draft'
import { t } from '../i18n'
import { cn } from '../ui/cn'
import { IconCheck, IconChevronDown } from '../ui/components/icons'

const text = t.shell.asks

/** How much an Agent asks before it runs a command. The engine has a third setting, never to ask:
 *  JoyBot does not offer it, because a send outside the Company must always be asked for. */
export type AsksMode = 'manual' | 'smart'

const MODES: readonly AsksMode[] = ['manual', 'smart']

/** The engine keeps this for an Agent, not for one conversation. Its first Agent has no name there. */
const scoped = (agentId: string, params: Record<string, unknown>) => (agentId === 'default' ? params : { ...params, profile: agentId })

export async function readAsks(agentId: string): Promise<AsksMode> {
  const answer = await host.request<{ value?: unknown }>('config.get', scoped(agentId, { key: 'approvals.mode' }))

  // Anything but "when unsure" is asked first: an unknown answer is read as the careful one.
  return String(answer?.value ?? '').toLowerCase() === 'smart' ? 'smart' : 'manual'
}

export async function writeAsks(agentId: string, mode: AsksMode): Promise<void> {
  await host.request('config.set', scoped(agentId, { key: 'approvals.mode', value: mode }))
}

/**
 * The chip under the message box that says how much the Agent of this conversation asks, and
 * changes it. Shown only when that Agent is known. The setting is the Agent's, in all its
 * conversations, and the menu says so.
 */
export function AsksFirst() {
  const conversationId = useValue(host.state.focusedStoredSessionId)
  const speaker = useSpeaker(conversationId)
  const draft = useDraftSession()
  // A Session that was just started has no stored conversation yet: its Agent is the draft's.
  const agent = conversationId ? speaker : draft ? { id: draft.agentId, name: '' } : undefined
  const agentId = agent?.id
  const [mode, setMode] = useState<AsksMode | null>(null)
  const [open, setOpen] = useState(false)
  const [failed, setFailed] = useState(false)
  const chip = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    let current = true

    setMode(null)
    setOpen(false)
    setFailed(false)

    if (agentId) {
      readAsks(agentId)
        .then(read => current && setMode(read))
        .catch(() => {
          // Not known: no chip is better than one that says the wrong thing.
        })
    }

    return () => {
      current = false
    }
  }, [agentId])

  if (!agentId || !mode) {
    return null
  }

  const choose = (next: AsksMode) => {
    const before = mode

    setOpen(false)
    setFailed(false)

    if (next === before) {
      return
    }

    setMode(next)
    writeAsks(agentId, next).catch(() => {
      setMode(before)
      setFailed(true)
    })
  }

  return (
    <div className="relative flex items-center gap-2 px-1 pt-1.5 text-ink" data-slot="joybot-asks-first">
      <button
        aria-expanded={open}
        aria-haspopup="menu"
        className="flex h-8 items-center gap-1.5 rounded-full bg-ink/6 px-3 text-small font-bold hover:bg-ink/10"
        onClick={() => setOpen(now => !now)}
        ref={chip}
        type="button"
      >
        {text.mode[mode].label}
        <IconChevronDown size={13} />
      </button>
      {failed && (
        <span className="text-small font-semibold text-stop-ink" role="alert">
          {text.failed}
        </span>
      )}
      {open &&
        // Drawn at the top of the window, over the chip: the message box cuts off what leaves it.
        createPortal(
          <>
            <button aria-label={text.close} className="fixed inset-0 z-[80] cursor-default" onClick={() => setOpen(false)} type="button" />
            <div
              aria-label={text.title}
              className="fixed z-[81] flex w-[320px] flex-col gap-0.5 rounded-group border-[1.5px] border-white bg-canvas p-1.5 text-ink shadow-hero"
              role="menu"
              style={{
                left: chip.current?.getBoundingClientRect().left ?? 0,
                bottom: window.innerHeight - (chip.current?.getBoundingClientRect().top ?? 0) + 6
              }}
            >
              {MODES.map(choice => (
                <button
                  aria-checked={choice === mode}
                  className={cn('flex items-start gap-2 rounded-row px-2.5 py-2 text-left hover:bg-ink/6', choice === mode && 'bg-ink/6')}
                  key={choice}
                  onClick={() => choose(choice)}
                  role="menuitemradio"
                  type="button"
                >
                  <span className="flex min-w-0 flex-1 flex-col gap-0.5">
                    <span className="text-body font-bold">{text.mode[choice].label}</span>
                    <span className="text-small text-ink-soft">{text.mode[choice].hint}</span>
                  </span>
                  {choice === mode && <IconCheck className="mt-0.5 shrink-0" size={15} />}
                </button>
              ))}
              <p className="border-t border-ink/10 px-2.5 pt-2 pb-1 text-caption text-ink-quiet">{text.note}</p>
            </div>
          </>,
          document.body
        )}
    </div>
  )
}
