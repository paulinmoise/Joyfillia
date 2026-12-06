import { host, useValue } from '@hermes/plugin-sdk'
import { type ReactNode, useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'

import { call, refusal } from '../brain/api'
import { startOfToday } from '../brain/model'
import { useSpeaker } from '../conversations'
import { type DraftSession, useDraftSession } from '../draft'
import { t } from '../i18n'
import { plansApi, type ThinksOn } from '../plans/api'
import { startSession } from '../startSession'
import { cn } from '../ui/cn'
import { IconCheck, IconChevronDown } from '../ui/components/icons'

import { copiesApi } from './copies'

const text = t.shell.asks
const thinks = t.shell.thinks
const full = t.shell.full
const thinksOn = t.shell.thinksOn
const onACopy = t.shell.onACopy
const AI_ACCOUNTS = '/ai-accounts'
const ON: readonly ThinksOn[] = ['plan', 'key']
/** From here on the dial says the conversation will soon sum itself up. */
const NEARLY_FULL = 80

/**
 * How much an Agent may do without asking. 'smart' and 'manual' are the engine's own settings for
 * commands; 'reads' is JoyBot's: the guard then refuses every call that is not known to read.
 * The engine has one more setting, never to ask: JoyBot does not offer it, because a send outside
 * the Company must always be asked for.
 */
export type AsksMode = 'manual' | 'reads' | 'smart'

/** From the freest to the most careful, as the drawing lists them. */
const MODES: readonly AsksMode[] = ['smart', 'manual', 'reads']
/** On the Owner's plan there is no asking: the program's lock lets the Agent work in its folder, or only read. */
const PLAN_MODES: readonly AsksMode[] = ['smart', 'reads']

/** The engine keeps this for an Agent, not for one conversation. Its first Agent has no name there. */
const scoped = (agentId: string, params: Record<string, unknown>) => (agentId === 'default' ? params : { ...params, profile: agentId })

const readsOnlyPath = (agentId: string) => `/agents/${encodeURIComponent(agentId)}/reads-only`

export async function readAsks(agentId: string): Promise<AsksMode> {
  const [answer, reads] = await Promise.all([
    host.request<{ value?: unknown }>('config.get', scoped(agentId, { key: 'approvals.mode' })),
    // A Brain that cannot be asked holds nothing: the chip then shows the engine's own setting.
    call<{ reads_only?: boolean }>(readsOnlyPath(agentId)).catch(() => ({ reads_only: false }))
  ])

  if (reads.reads_only === true) {
    return 'reads'
  }

  // Anything but "freely" is asked first: an unknown answer is read as the careful one.
  return String(answer?.value ?? '').toLowerCase() === 'smart' ? 'smart' : 'manual'
}

/** A more careful level, written from here: "Asks first", or read only given last, so a failure half-way leaves the
 *  careful one. JOYBOT: brief 304, slice 2: a freer level is never written from here (`askToLoosen`). */
export async function writeAsks(agentId: string, mode: Exclude<AsksMode, 'smart'>): Promise<void> {
  await host.request('config.set', scoped(agentId, { key: 'approvals.mode', value: 'manual' }))

  if (mode === 'reads') {
    await call(readsOnlyPath(agentId), { method: 'PUT', body: { reads_only: true } })
  }
}

/** From the most careful. On the plan "Works in its folder" stands for every level but read only. */
const FREEDOM: Record<AsksMode, number> = { reads: 0, manual: 1, smart: 2 }

/** What the window asks main for (electron/setting-door.ts): an Agent's level ('works': the plan's "Works in its
 *  folder", read only taken back and nothing else), or an Agent onto the plan. */
export type LoosenAsk = { kind: 'level'; agentId: string; to: 'manual' | 'smart' | 'works' } | { kind: 'thinks'; agentId: string }
export type LoosenAnswer = 'changed' | 'failed' | 'kept' | 'not-needed' | 'refused'

/** JOYBOT: brief 304, slice 2 (the Owner's ruling of 6 December 2026, item 8). A freer level is confirmed in Joyfillia's
 *  own window: main reads the Agent's level itself, asks the person there, and writes it. Resolves with its answer. */
export async function askToLoosen(request: LoosenAsk): Promise<LoosenAnswer> {
  const bridge = typeof window === 'undefined' ? undefined : window.hermesDesktop?.askToLoosen

  if (!bridge) {
    return 'failed'
  }

  try {
    return await bridge(request)
  } catch {
    return 'failed'
  }
}

/** How hard the Agent thinks before it answers, as the Owner is offered it. */
export type ThinksLevel = 'high' | 'low' | 'medium'

const LEVELS: readonly ThinksLevel[] = ['low', 'medium', 'high']

/** The engine has more steps than three: each is shown as the nearest of ours. */
export function thinksLevel(engineLevel: string): ThinksLevel {
  const level = engineLevel.trim().toLowerCase()

  if (level === 'none' || level === 'minimal' || level === 'low') {
    return 'low'
  }

  return level === 'high' || level === 'xhigh' || level === 'max' || level === 'ultra' ? 'high' : 'medium'
}

/** A chip under the message box that opens a short list of choices over itself. */
function Chip<Choice extends string>({
  choices,
  chosen,
  label,
  note,
  onChoose,
  title,
  words
}: {
  choices: readonly Choice[]
  chosen: Choice
  label: string
  note?: ReactNode
  onChoose: (choice: Choice) => void
  title: string
  words: Record<Choice, { hint: string; label: string }>
}) {
  const [open, setOpen] = useState(false)
  const chip = useRef<HTMLButtonElement>(null)

  return (
    <>
      <button
        aria-expanded={open}
        aria-haspopup="menu"
        className="flex h-8 shrink-0 items-center gap-1.5 rounded-full bg-ink/6 px-3 text-small font-bold whitespace-nowrap hover:bg-ink/10"
        onClick={() => setOpen(now => !now)}
        ref={chip}
        type="button"
      >
        {label}
        <IconChevronDown size={13} />
      </button>
      {open &&
        // Drawn at the top of the window, over the chip: the message box cuts off what leaves it.
        createPortal(
          <>
            <button aria-label={text.close} className="fixed inset-0 z-[80] cursor-default" onClick={() => setOpen(false)} type="button" />
            <div
              aria-label={title}
              className="fixed z-[81] flex w-[320px] flex-col gap-0.5 rounded-group border-[1.5px] border-white bg-canvas p-1.5 text-ink shadow-hero"
              onKeyDown={event => event.key === 'Escape' && setOpen(false)}
              role="menu"
              style={{
                left: chip.current?.getBoundingClientRect().left ?? 0,
                bottom: window.innerHeight - (chip.current?.getBoundingClientRect().top ?? 0) + 6
              }}
            >
              {choices.map((choice, index) => (
                <button
                  aria-checked={choice === chosen}
                  autoFocus={choice === chosen || (index === 0 && !choices.includes(chosen))}
                  className={cn('flex items-start gap-2 rounded-row px-2.5 py-2 text-left hover:bg-ink/6', choice === chosen && 'bg-ink/6')}
                  key={choice}
                  onClick={() => {
                    setOpen(false)
                    onChoose(choice)
                  }}
                  role="menuitemradio"
                  type="button"
                >
                  <span className="flex min-w-0 flex-1 flex-col gap-0.5">
                    <span className="text-body font-bold">{words[choice].label}</span>
                    <span className="text-small text-ink-soft">{words[choice].hint}</span>
                  </span>
                  {choice === chosen && <IconCheck className="mt-0.5 shrink-0" size={15} />}
                </button>
              ))}
              {note && <p className="border-t border-ink/10 px-2.5 pt-2 pb-1 text-caption text-ink-quiet">{note}</p>}
            </div>
          </>,
          document.body
        )}
    </>
  )
}

/**
 * The chips under the message box. "Asks first" says how much the Agent of this conversation may
 * do without asking, and changes it: the setting is the Agent's, in all its conversations, and the
 * menu says so. "Thinks hard" says how hard it thinks before it answers, in this conversation.
 * Shown only when the Agent is known.
 */
export function AsksFirst() {
  const conversationId = useValue(host.state.focusedStoredSessionId)
  const speaker = useSpeaker(conversationId)
  const draft = useDraftSession()
  // A Session that was just started has no stored conversation yet: its Agent is the draft's.
  const agent = conversationId ? speaker : draft ? { id: draft.agentId, name: '' } : undefined
  const agentId = agent?.id
  const [mode, setMode] = useState<AsksMode | null>(null)
  const [failed, setFailed] = useState(false)
  // A freer choice waiting for an answer in Joyfillia's own window, and what to show once it is changed.
  const [asked, setAsked] = useState<null | { agentId: string; answer: Promise<LoosenAnswer>; after: () => void }>(null)
  const waiting = asked !== null
  const level = thinksLevel(useValue(host.thinking.level))
  // Whether the Agent thinks on the plan or on a key, and whether the plan can be used right now.
  const [how, setHow] = useState<null | { model: string; on: ThinksOn; usable: boolean }>(null)
  const usage = useValue(host.state.focusedUsage)
  const percent = typeof usage?.context_percent === 'number' ? Math.max(0, Math.min(100, Math.round(usage.context_percent))) : null

  useEffect(() => {
    let current = true

    setMode(null)
    setFailed(false)
    setAsked(null)
    setHow(null)

    if (agentId) {
      plansApi
        .plans(startOfToday(new Date()))
        .then(plans => {
          const mine = plans.agents[agentId]
          const usable = plans.chat.installed && plans.chat.signedIn === true && !plans.chat.off

          if (current && mine) {
            setHow({ model: mine.model, on: mine.on, usable })
          }
        })
        .catch(() => {
          // Not known: the chip is left out.
        })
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

  // Main's answer to a freer choice: the level read again when it changed, the failure said otherwise. Not shown once
  // the chips are for another Agent.
  useEffect(() => {
    if (!asked) {
      return
    }

    let current = true

    void asked.answer.then(async answer => {
      if (answer === 'changed' || answer === 'not-needed') {
        const read = await readAsks(asked.agentId).catch(() => null)

        if (!current) {
          return
        }

        asked.after()

        if (read) {
          setMode(read)
        }
      } else if (current && answer !== 'kept') {
        setFailed(true)
      }

      if (current) {
        setAsked(null)
      }
    })

    return () => {
      current = false
    }
  }, [asked])

  if (!agentId || !mode) {
    return null
  }

  const choose = (next: AsksMode) => {
    const before = mode
    const onPlan = how?.on === 'plan'
    // On the plan the chip shows two levels: read only, or "Works in its folder" for every other.
    const shown: AsksMode = onPlan && before !== 'reads' ? 'smart' : before

    setFailed(false)

    if (next === shown || waiting) {
      return
    }

    if (next === 'reads' || (next === 'manual' && FREEDOM[next] < FREEDOM[shown])) {
      setMode(next)
      writeAsks(agentId, next).catch(() => {
        setMode(before)
        setFailed(true)
      })

      return
    }

    setAsked({ agentId, answer: askToLoosen({ kind: 'level', agentId, to: onPlan ? 'works' : next }), after: () => undefined })
  }

  const thinkOn = (next: ThinksOn) => {
    setFailed(false)

    if (!how || next === how.on) {
      return
    }

    if (next === 'plan' && !how.usable) {
      // The plan is signed in to on its own page.
      host.navigate(AI_ACCOUNTS)

      return
    }

    // JOYBOT: brief 304, slice 4. Onto the plan an Agent is asked nothing inside its folder: main asks the person first.
    if (next === 'plan') {
      if (!waiting) {
        const before = how

        setAsked({ agentId, answer: askToLoosen({ kind: 'thinks', agentId }), after: () => setHow({ ...before, on: 'plan' }) })
      }

      return
    }

    const before = how

    setHow({ ...how, on: next })
    plansApi.setThinks(agentId, next).catch(() => {
      setHow(before)
      setFailed(true)
    })
  }

  const think = (next: ThinksLevel) => {
    setFailed(false)

    if (next !== level) {
      host.thinking.set(next).catch(() => setFailed(true))
    }
  }

  return (
    <div className="relative flex flex-wrap items-center gap-2 px-1 pt-1.5 text-ink" data-slot="joybot-asks-first">
      {how?.on === 'plan' ? (
        <Chip
          choices={PLAN_MODES}
          chosen={mode === 'reads' ? 'reads' : 'smart'}
          label={text.planMode[mode].label}
          note={text.planNote}
          onChoose={choose}
          title={text.title}
          words={text.planMode}
        />
      ) : (
        <Chip choices={MODES} chosen={mode} label={text.mode[mode].label} note={text.note} onChoose={choose} title={text.title} words={text.mode} />
      )}
      <Chip choices={LEVELS} chosen={level} label={thinks.level[level].label} note={thinks.note} onChoose={think} title={thinks.title} words={thinks.level} />
      {how && (
        <Chip
          choices={ON}
          chosen={how.on}
          label={thinksOn[how.on].label}
          note={thinksOn.note}
          onChoose={thinkOn}
          title={thinksOn.title}
          words={{
            plan: { label: thinksOn.plan.label, hint: how.usable ? thinksOn.plan.hint : thinksOn.plan.hintOff },
            key: { label: thinksOn.key.label, hint: thinksOn.key.hint(how.on === 'key' ? how.model : '') }
          }}
        />
      )}
      {draft && !conversationId && <CopyChip draft={draft} />}
      {waiting && (
        <span className="text-small font-semibold text-ink-soft" role="status">
          {text.waiting}
        </span>
      )}
      {failed && (
        <span className="text-small font-semibold text-stop-ink" role="alert">
          {text.failed}
        </span>
      )}
      {percent !== null && <HowFull percent={percent} />}
    </div>
  )
}

type Where = 'copy' | 'folder'

const WHERE: readonly Where[] = ['folder', 'copy']
/** A new Session's folder that is a copy made for it: `<Workspace folder>/.worktrees/session-<8 hex>`. */
const ON_A_COPY = /^(.*)[\\/]\.worktrees[\\/]session-[0-9a-f]{8}[\\/]?$/

/**
 * Where a new Session works (brief 040): in the Workspace's folder, or on a copy of it that the add-on
 * makes. Choosing a copy starts the Session again in the copy, with the words already in the box; going
 * back drops the copy, which has had no message (the add-on keeps it if anything in it could be lost).
 * Offered only before the first message: after it, the strip above the box says it.
 */
function CopyChip({ draft }: { draft: DraftSession }) {
  const [busy, setBusy] = useState(false)
  const [said, setSaid] = useState<null | string>(null)
  const [refused, setRefused] = useState(false)
  const copyOf = ON_A_COPY.exec(draft.folder)
  const where: Where = copyOf ? 'copy' : 'folder'

  const choose = async (next: Where) => {
    if (next === where || busy) {
      return
    }

    setBusy(true)
    setSaid(null)
    setRefused(false)

    try {
      const words = (await host.composer.getDraft(null)) ?? undefined

      if (next === 'copy') {
        const copy = await copiesApi.make(draft.folder)

        // Free's limit on open Sessions is checked there; a Session that may not start leaves its copy unused.
        if (await startSession(draft.agentId, copy.path, words)) {
          void copiesApi.dropUnused(copy.path).catch(() => undefined)

          return
        }

        if (copy.historyStarted) {
          setSaid(onACopy.historyStarted)
        }
      } else if (copyOf) {
        await startSession(draft.agentId, copyOf[1], words)
        // The copy has had no message: dropped when nothing in it can be lost, kept otherwise.
        void copiesApi.dropUnused(draft.folder).catch(() => undefined)
      }
    } catch (error) {
      // The add-on's own sentence says what to do (a folder with a `.git` Joyfillia did not make): "try again" would not.
      setSaid(refusal(error) ?? onACopy.failed)
      setRefused(true)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <Chip
        choices={WHERE}
        chosen={where}
        label={busy ? onACopy.making : onACopy[where].label}
        note={onACopy.note}
        onChoose={next => void choose(next)}
        title={onACopy.title}
        words={{ folder: onACopy.folder, copy: onACopy.copy }}
      />
      {said && (
        <span className="text-small font-semibold text-ink-soft" role={refused ? 'alert' : 'status'}>
          {said}
        </span>
      )}
    </>
  )
}

/** The dial for how full the conversation is: a ring that fills, and the number beside it. */
export function HowFull({ percent }: { percent: number }) {
  const around = 2 * Math.PI * 7

  return (
    <span aria-label={full.says(percent)} className="ml-auto flex h-8 shrink-0 items-center gap-1.5 px-1 text-small text-ink-soft" role="img">
      <svg aria-hidden height="18" viewBox="0 0 18 18" width="18">
        <circle className="stroke-ink/12" cx="9" cy="9" fill="none" r="7" strokeWidth="2.5" />
        <circle
          className="stroke-ink"
          cx="9"
          cy="9"
          fill="none"
          r="7"
          strokeDasharray={`${(percent / 100) * around} ${around}`}
          strokeLinecap="round"
          strokeWidth="2.5"
          transform="rotate(-90 9 9)"
        />
      </svg>
      <span className={percent >= NEARLY_FULL ? 'font-bold text-ink' : undefined}>{full.label(percent)}</span>
      {percent >= NEARLY_FULL && <span className="hidden text-ink-soft min-[1500px]:inline">{full.soon}</span>}
    </span>
  )
}
