import { type ReactNode, useState } from 'react'

import { faceOf, type JoyAgent } from '../agents'
import { useNow } from '../clock'
import { useAgents } from '../hermes'
import { t } from '../i18n'
import { type Card, effortOf, type Loop, loopsApi, saidWhy, useLoops, useWeek, weekKey, weekStart } from '../loops/client'
import type { Plans } from '../plans/api'
import { usePlans } from '../plans/usePlans'
import { cn } from '../ui/cn'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { IconPlus } from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'
import type { MascotName } from '../ui/mascots/names'

import { NewLoopDialog } from './NewLoopDialog'

const text = t.loops

type Who = { mascot: MascotName; name: string }

/** The Agent a Loop runs as. One that has left is shown by its id. */
function whoOf(agentId: string, agents: JoyAgent[]): Who {
  const agent = agents.find(candidate => candidate.id === agentId)

  return { mascot: agent?.mascot ?? faceOf(agentId), name: agent?.name ?? agentId }
}

const dollars = (amount: number) => `$${amount.toFixed(2)}`
const hhmm = (at: Date) => `${String(at.getHours()).padStart(2, '0')}:${String(at.getMinutes()).padStart(2, '0')}`

/** The soft line of a Loop's row: when, who, how it thinks, and its Budget per run. */
export function rowLine(loop: Loop, agents: JoyAgent[], plans: null | Plans): string {
  const on = plans?.agents[loop.agentId]?.on ?? null

  return [loop.scheduleWords, whoOf(loop.agentId, agents).name, text.thinks(effortOf(loop.effort), on), text.upTo(dollars(loop.budgetPerRun))]
    .filter(Boolean)
    .join(' · ')
}

/** Loops: the week's runs in seven columns, then one row per Loop with Pause or Go on, and New Loop. */
export function Loops() {
  const { agents } = useAgents()
  const { loops, unreachable, refresh } = useLoops()
  const { plans } = usePlans()
  const now = new Date(useNow())
  const [weeks, setWeeks] = useState(0)
  const [making, setMaking] = useState(false)
  const [said, setSaid] = useState<null | string>(null)
  const [busy, setBusy] = useState('')

  const thisMonday = weekStart(now)
  const start = new Date(thisMonday.getFullYear(), thisMonday.getMonth(), thisMonday.getDate() + weeks * 7)
  const end = new Date(start.getFullYear(), start.getMonth(), start.getDate() + 6)
  const { week, unreachable: weekUnreachable } = useWeek(start)
  const thisWeek = weeks === 0
  const today = thisWeek ? (now.getDay() + 6) % 7 : -1

  /** Every change goes through a door; what the door says when it refuses is shown as it is. */
  const act = (loop: Loop, door: (loop: Loop) => Promise<void>) => {
    setBusy(loop.jobId)
    setSaid(null)
    door(loop)
      .then(refresh)
      .catch((error: unknown) => setSaid(saidWhy(error) ?? text.failed))
      .finally(() => setBusy(''))
  }

  // Each day's cards: every Loop's, by time, with how many more each Loop has that day.
  const days = Array.from({ length: 7 }, (_, day) => {
    const cards: { loop: Loop; card: Card }[] = []
    const more: { loop: Loop; count: number }[] = []

    for (const loop of loops ?? []) {
      const one = week?.[weekKey(loop)]

      cards.push(...(one?.days[day] ?? []).map(card => ({ loop, card })))

      if ((one?.more[day] ?? 0) > 0) {
        more.push({ loop, count: one!.more[day] })
      }
    }

    return { cards: cards.sort((a, b) => a.card.at.getTime() - b.card.at.getTime()), more }
  })

  return (
    <Frame>
      <div className="flex shrink-0 flex-wrap items-center justify-end gap-3">
        <button
          aria-label={text.weekBefore}
          className="flex size-10 items-center justify-center rounded-full border-[1.5px] border-ink/20 text-body-lg font-bold hover:bg-ink/6"
          onClick={() => setWeeks(was => was - 1)}
          type="button"
        >
          ‹
        </button>
        <h2 className="font-display text-title font-semibold">{text.week(start, end)}</h2>
        <button
          aria-label={text.weekAfter}
          className="flex size-10 items-center justify-center rounded-full border-[1.5px] border-ink/20 text-body-lg font-bold hover:bg-ink/6"
          onClick={() => setWeeks(was => was + 1)}
          type="button"
        >
          ›
        </button>
        <Button onClick={() => setMaking(true)} size="md">
          <IconPlus size={16} />
          {text.newLoop}
        </Button>
      </div>

      {unreachable && loops !== null && <Notice>{text.states.stale}</Notice>}
      {said && (
        <p className="shrink-0 px-2 text-body font-semibold text-stop-ink" role="alert">
          {said}
        </p>
      )}

      {loops === null ? (
        <Notice>{unreachable ? text.states.unreachable : text.states.loading}</Notice>
      ) : (
        <div className={cn('flex flex-col gap-3.5', unreachable && 'opacity-60')}>
          <div className="grid min-h-[320px] shrink-0 grid-cols-[repeat(7,minmax(130px,1fr))] gap-2.5 overflow-x-auto">
            {days.map(({ cards, more }, index) => {
              const date = new Date(start.getFullYear(), start.getMonth(), start.getDate() + index)

              return (
                <Glass
                  aria-label={text.day(index, date.getDate())}
                  className="flex min-w-0 flex-col gap-2.5 px-2.5 pt-4 pb-3"
                  key={index}
                  level="panel"
                  role="region"
                >
                  <h3 className={cn('px-1 font-display text-title', index === today ? 'font-bold' : 'font-semibold')}>
                    {text.day(index, date.getDate())}
                    {index === today && ` ${text.todayMark}`}
                  </h3>
                  {cards.map(({ loop, card }) => (
                    <RunCard card={card} key={`${weekKey(loop)}/${card.at.getTime()}`} loop={loop} who={whoOf(loop.agentId, agents)} />
                  ))}
                  {more.map(({ loop, count }) => (
                    <p className="px-1 text-body text-ink-soft" key={weekKey(loop)}>
                      {loop.name} · {text.moreRuns(count)}
                    </p>
                  ))}
                </Glass>
              )
            })}
          </div>

          {(weekUnreachable || loops.some(loop => week?.[weekKey(loop)]?.cut)) && (
            <p className="px-2 text-body font-semibold text-ink-soft">{text.notWhole}</p>
          )}

          {loops.length === 0 ? (
            <Glass className="self-start px-6 py-5">
              <p className="text-body-lg text-ink-soft">{text.none}</p>
            </Glass>
          ) : (
            <ul aria-label={text.title} className="flex flex-col gap-2.5">
              {loops.map(loop => (
                <li key={`${loop.agentId}/${loop.jobId}`}>
                  <LoopRow
                    busy={busy === loop.jobId}
                    line={rowLine(loop, agents, plans)}
                    loop={loop}
                    onPause={() => act(loop, loopsApi.pause)}
                    onResume={() => act(loop, loopsApi.resume)}
                    who={whoOf(loop.agentId, agents)}
                  />
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {making && (
        <NewLoopDialog
          onClose={() => setMaking(false)}
          onMade={() => {
            setMaking(false)
            refresh()
          }}
        />
      )}
    </Frame>
  )
}

function Frame({ children }: { children: ReactNode }) {
  return (
    <div className="canvas-paper flex h-full min-h-0 flex-col gap-3.5 overflow-y-auto p-3 pl-1.5 text-ink">
      <header className="flex shrink-0 flex-col gap-0.5 px-2 pt-1">
        <h1 className="font-display text-page font-semibold tracking-display">{text.title}</h1>
        <p className="text-body-lg leading-[22px] text-ink-soft">{text.subtitle}</p>
      </header>
      {children}
    </div>
  )
}

function Notice({ children }: { children: ReactNode }) {
  return (
    <Glass className="self-start px-6 py-5" role="status">
      <p className="text-body-lg text-ink-soft">{children}</p>
    </Glass>
  )
}

function RunCard({ card, loop, who }: { card: Card; loop: Loop; who: Who }) {
  return (
    <div className="flex flex-col gap-1.5 rounded-card bg-white/60 px-3 py-3">
      <Mascot name={who.mascot} size={26} />
      <span className="line-clamp-3 text-body-lg leading-[21px] font-bold break-words">{loop.name}</span>
      <span className="text-body text-ink-soft">
        {hhmm(card.at)} ·{' '}
        <span className={cn(card.state === 'next' && 'font-bold text-ink', (card.state === 'failed' || card.state === 'over_budget') && 'font-semibold text-stop-ink')}>
          {text.run[card.state]}
        </span>
      </span>
    </div>
  )
}

function LoopRow({
  busy,
  line,
  loop,
  onPause,
  onResume,
  who
}: {
  busy: boolean
  line: string
  loop: Loop
  onPause: () => void
  onResume: () => void
  who: Who
}) {
  return (
    <Glass aria-label={loop.name} className="flex flex-wrap items-center gap-4 px-5 py-3.5" role="group">
      <span className={cn(loop.paused && 'opacity-50')}>
        <Mascot name={who.mascot} size={42} />
      </span>
      <div className="flex min-w-[min(200px,100%)] flex-1 flex-col gap-0.5">
        <div className="flex min-w-0 items-center gap-2.5">
          <span className="truncate text-body-lg font-bold">{loop.name}</span>
          {loop.paused && <Tag>{text.paused}</Tag>}
        </div>
        <span className="truncate text-body text-ink-soft">{line}</span>
      </div>
      <Button disabled={busy} onClick={loop.paused ? onResume : onPause} size="md" variant="outline">
        {loop.paused ? text.goOn : text.pause}
      </Button>
    </Glass>
  )
}
