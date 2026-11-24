import { type ReactNode, useState } from 'react'

import { faceOf, type JoyAgent } from '../agents'
import { useNow } from '../clock'
import { useAgents } from '../hermes'
import { t } from '../i18n'
import { budgetOf, effortOf, type Loop, loopsApi, runsOfWeek, saidWhy, useLoops, type WeekRun, weekStart } from '../loops/client'
import type { Plans } from '../plans/api'
import { usePlans } from '../plans/usePlans'
import { cn } from '../ui/cn'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { IconMore, IconPlus } from '../ui/components/icons'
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

  return [loop.schedule, whoOf(loop.agentId, agents).name, text.thinks(effortOf(loop.effort), on), text.upTo(dollars(budgetOf(loop)))]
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

  const start = weekStart(now)

  start.setDate(start.getDate() + weeks * 7)
  const end = new Date(start.getFullYear(), start.getMonth(), start.getDate() + 6)
  const thisWeek = weekStart(now).getTime() === start.getTime()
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

  const days = loops ? runsOfWeek(loops, start) : []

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
          <div className="grid min-h-[320px] grid-cols-7 gap-2.5">
            {days.map((runs, index) => {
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
                  {runs.map(run => (
                    <RunCard key={`${run.loop.agentId}/${run.loop.jobId}/${run.state}`} run={run} who={whoOf(run.loop.agentId, agents)} />
                  ))}
                </Glass>
              )
            })}
          </div>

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
                    onRemove={() => act(loop, loopsApi.remove)}
                    onResume={() => act(loop, loopsApi.resume)}
                    onRun={() => act(loop, loopsApi.run)}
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

function RunCard({ run, who }: { run: WeekRun; who: Who }) {
  return (
    <div className="flex flex-col gap-1.5 rounded-card bg-white/60 px-3 py-3">
      <Mascot name={who.mascot} size={26} />
      <span className="line-clamp-3 text-body-lg leading-[21px] font-bold break-words">{run.loop.name}</span>
      <span className="text-body text-ink-soft">
        {hhmm(run.at)} · <span className={cn(run.state === 'next' && 'font-bold text-ink', run.state === 'failed' && 'font-semibold text-stop-ink')}>{text.run[run.state]}</span>
      </span>
    </div>
  )
}

function LoopRow({
  busy,
  line,
  loop,
  onPause,
  onRemove,
  onResume,
  onRun,
  who
}: {
  busy: boolean
  line: string
  loop: Loop
  onPause: () => void
  onRemove: () => void
  onResume: () => void
  onRun: () => void
  who: Who
}) {
  const [menu, setMenu] = useState(false)
  const [asking, setAsking] = useState(false)

  return (
    <Glass aria-label={loop.name} className="flex items-center gap-4 px-5 py-3.5" role="group">
      <span className={cn(loop.paused && 'opacity-50')}>
        <Mascot name={who.mascot} size={42} />
      </span>
      <div className="flex min-w-0 flex-1 flex-col gap-0.5">
        <div className="flex min-w-0 items-center gap-2.5">
          <span className="truncate text-body-lg font-bold">{loop.name}</span>
          {loop.paused && <Tag>{text.paused}</Tag>}
        </div>
        <span className="truncate text-body text-ink-soft">{line}</span>
      </div>
      {asking ? (
        <div className="flex items-center gap-2">
          <span className="text-body font-semibold">{text.removeAsk}</span>
          <Button onClick={() => setAsking(false)} size="md" variant="outline">
            {text.cancel}
          </Button>
          <Button
            disabled={busy}
            onClick={() => {
              setAsking(false)
              onRemove()
            }}
            size="md"
          >
            {text.remove}
          </Button>
        </div>
      ) : (
        <>
          <Button disabled={busy} onClick={loop.paused ? onResume : onPause} size="md" variant="outline">
            {loop.paused ? text.goOn : text.pause}
          </Button>
          <div className="relative">
            <button
              aria-expanded={menu}
              aria-haspopup="menu"
              aria-label={text.more(loop.name)}
              className="flex size-10 items-center justify-center rounded-full hover:bg-ink/6"
              onClick={() => setMenu(was => !was)}
              onKeyDown={event => event.key === 'Escape' && setMenu(false)}
              type="button"
            >
              <IconMore size={18} />
            </button>
            {menu && (
              <div className="absolute top-11 right-0 z-10 flex min-w-[160px] flex-col rounded-group border border-white bg-white p-1 shadow-md" role="menu">
                <MenuItem
                  disabled={busy || loop.paused}
                  onClick={() => {
                    setMenu(false)
                    onRun()
                  }}
                >
                  {text.runNow}
                </MenuItem>
                <MenuItem
                  disabled={busy}
                  onClick={() => {
                    setMenu(false)
                    setAsking(true)
                  }}
                >
                  {text.remove}
                </MenuItem>
              </div>
            )}
          </div>
        </>
      )}
    </Glass>
  )
}

function MenuItem({ children, disabled, onClick }: { children: ReactNode; disabled: boolean; onClick: () => void }) {
  return (
    <button
      className="rounded-field px-3 py-2 text-left text-body font-semibold hover:bg-ink/6 disabled:opacity-40"
      disabled={disabled}
      onClick={onClick}
      role="menuitem"
      type="button"
    >
      {children}
    </button>
  )
}
