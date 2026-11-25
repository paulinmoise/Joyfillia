// The Loops in JoyBot's web API (joybot-engine/addon/joybot/dashboard/loops_api.py): every scheduled job
// of every Agent, with Joyfillia's row, and the runs of a week. What a Loop may hold, every refusal, how a run
// ended, the planned runs, the schedule in words and the Budget per run that applies are the add-on's
// (`loops.py`); the screen sends what the Owner chose, shows what the doors answer, and shows a door's own
// words when it refuses. Each change goes through a door: pause, go on, make (run now and remove wait for a
// drawing the Owner approves).
import { host, useQuery, useValue } from '@hermes/plugin-sdk'
import { useEffect, useRef, useState } from 'react'

import { call } from '../brain/api'

/** One Loop as the screen shows it. */
export interface Loop {
  /** The Agent it runs as: the engine's profile it lives in. */
  agentId: string
  /** The engine's id for the job. */
  jobId: string
  name: string
  prompt: string
  /** The engine's stored form of when it runs. */
  schedule: string
  /** The add-on's sentence for it: "Every weekday at 09:00". */
  scheduleWords: string
  /** The engine's effort word ('low', 'high', …), '' when the job sets none. */
  effort: string
  paused: boolean
  /** UTC times as the engine gives them, or null. */
  nextRunAt: null | string
  lastRunAt: null | string
  /** How the last run ended, in the engine's word, or null. */
  lastStatus: null | string
  /** The Budget per run that applies, as the door gives it. */
  budgetPerRun: number
  /** Whether its Agent may use a connected app (`apps.py`). */
  usesApps: boolean
  /** Where its result goes: quietly, in For your info, or a Session. */
  result: 'quiet' | 'session'
  /** A job made on the engine's own page that holds more than a Loop may (`loops.job_problem`). */
  holdsMore: boolean
}

interface WireLoop {
  id: string
  name: null | string
  prompt: null | string
  schedule_display: null | string
  schedule_words: null | string
  reasoning_effort: null | string
  enabled: boolean | null
  state: null | string
  next_run_at: null | string
  last_run_at: null | string
  last_status: null | string
  agent: string
  loop: null | { budget: null | number; result: string; session_id: string }
  holds_more: boolean
  budget_per_run: number
  uses_apps: boolean
}

const str = (value: unknown): string => (typeof value === 'string' ? value : '')

export function toLoop(wire: WireLoop): Loop {
  const prompt = str(wire.prompt)

  return {
    agentId: str(wire.agent),
    jobId: str(wire.id),
    name: str(wire.name).trim() || prompt,
    prompt,
    schedule: str(wire.schedule_display),
    scheduleWords: str(wire.schedule_words),
    effort: str(wire.reasoning_effort),
    // Paused is either word of the engine's: a Loop never reads as running when one of them says it stopped.
    paused: wire.enabled === false || wire.state === 'paused',
    nextRunAt: wire.next_run_at || null,
    lastRunAt: wire.last_run_at || null,
    lastStatus: wire.last_status || null,
    budgetPerRun: wire.budget_per_run,
    // Unknown counts as yes, as the add-on counts apps it cannot read.
    usesApps: wire.uses_apps !== false,
    result: wire.loop?.result === 'session' ? 'session' : 'quiet',
    holdsMore: wire.holds_more === true
  }
}

/** "Thinks quickly" for the lowest efforts, "Thinks carefully" for the rest, nothing when the job sets none. */
export function effortOf(effort: null | string): 'carefully' | 'quickly' | null {
  if (!effort) {
    return null
  }

  return ['none', 'minimal', 'low'].includes(effort) ? 'quickly' : 'carefully'
}

// ── the week ─────────────────────────────────────────────────────────────────

/** How a run on the calendar ended, or that it is the next or a later planned one (`loops.past_state`, `week_cards`). */
export type CardState = 'done' | 'failed' | 'next' | 'nothing_new' | 'over_budget' | 'planned' | 'stopped'

const STATES: readonly CardState[] = ['done', 'failed', 'next', 'nothing_new', 'over_budget', 'planned', 'stopped']

export interface Card {
  at: Date
  state: CardState
}

/** One Loop's week: at most three cards a day (`loops.MOST_PER_DAY`), how many more each day has, and whether the
 *  doors could not give the whole week (a cap reached, or a record that could not be read). */
export interface LoopWeek {
  days: Card[][]
  more: number[]
  cut: boolean
}

/** Every Loop's week, by `weekKey`. */
export type Week = Record<string, LoopWeek>

interface WireWeek {
  loops: { agent: string; id: string; days: { at: string; state: string }[][]; more: number[]; cut: boolean }[]
}

export const weekKey = (loop: Pick<Loop, 'agentId' | 'jobId'>) => `${loop.agentId}/${loop.jobId}`

/** Monday at local midnight, of the week `now` is in. */
export function weekStart(now: Date): Date {
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate())

  start.setDate(start.getDate() - ((start.getDay() + 6) % 7))

  return start
}

/** The week as the doors take it: the start of each of its seven local days and the end of the last, in UTC. */
export function weekDays(start: Date): string[] {
  return Array.from({ length: 8 }, (_, day) => new Date(start.getFullYear(), start.getMonth(), start.getDate() + day).toISOString())
}

export function toWeek(wire: WireWeek): Week {
  const week: Week = {}

  for (const one of wire.loops) {
    week[`${one.agent}/${one.id}`] = {
      days: one.days.map(cards =>
        cards.flatMap(card => {
          const at = new Date(card.at)

          // A card the screen cannot read is left out, never shown as something it is not.
          return Number.isFinite(at.getTime()) && STATES.includes(card.state as CardState) ? [{ at, state: card.state as CardState }] : []
        })
      ),
      more: one.more,
      cut: one.cut === true
    }
  }

  return week
}

/** How many Loops have a card today, each counted once. */
export function runsToday(week: Week, now: Date): number {
  const today = (now.getDay() + 6) % 7

  return Object.values(week).filter(one => (one.days[today]?.length ?? 0) > 0).length
}

// ── the doors ────────────────────────────────────────────────────────────────

/** What the Owner chose in New Loop. */
export interface NewLoop {
  agentId: string
  sentence: string
  schedule: string
  effort: string
  budget: number
}

const at = (loop: Loop, act = '') =>
  `/loops/${encodeURIComponent(loop.agentId)}/${encodeURIComponent(loop.jobId)}${act ? `/${act}` : ''}`

export const loopsApi = {
  /** Every Loop, and the Budget per run a new one starts at. */
  async list(): Promise<{ loops: Loop[]; defaultBudget: number }> {
    const wire = await call<{ loops: WireLoop[]; default_budget_per_run: number }>('/loops')

    return { loops: wire.loops.map(toLoop), defaultBudget: wire.default_budget_per_run }
  },

  /** Each Loop's runs in the week that starts at `start` (local Monday midnight). */
  async week(start: Date): Promise<Week> {
    const query = weekDays(start)
      .map(day => `day=${encodeURIComponent(day)}`)
      .join('&')

    return toWeek(await call<WireWeek>(`/loops/runs?${query}`))
  },

  /** A Loop is a sentence and its settings; the door keeps its result on this computer itself. */
  async make(chosen: NewLoop): Promise<Loop> {
    const sentence = chosen.sentence.trim()

    const body = {
      agent: chosen.agentId,
      name: sentence.split('\n')[0].trim(),
      prompt: sentence,
      schedule: chosen.schedule.trim(),
      reasoning_effort: chosen.effort,
      budget: chosen.budget,
      result: 'quiet'
    }

    return toLoop((await call<{ loop: WireLoop }>('/loops', { method: 'POST', body })).loop)
  },

  async pause(loop: Loop): Promise<void> {
    await call(at(loop, 'pause'), { method: 'POST' })
  },

  /** "Go on": it runs on its schedule again. */
  async resume(loop: Loop): Promise<void> {
    await call(at(loop, 'resume'), { method: 'POST' })
  },

  /** Not on screen: waits for a drawing the Owner approves. */
  async run(loop: Loop): Promise<void> {
    await call(at(loop, 'run'), { method: 'POST' })
  },

  /** Not on screen: waits for a drawing the Owner approves. */
  async remove(loop: Loop): Promise<void> {
    await call(at(loop), { method: 'DELETE' })
  }
}

/** The door's own sentence when it refused (400, 404, 409, 422), else null. */
export function saidWhy(error: unknown): null | string {
  const message = error instanceof Error ? error.message : ''
  const body = /(?:^|\s)(?:400|404|409|422): (\{.*\})\s*$/s.exec(message)?.[1]

  if (!body) {
    return null
  }

  try {
    const detail: unknown = (JSON.parse(body) as { detail?: unknown }).detail

    return typeof detail === 'string' && detail ? detail : null
  } catch {
    return null
  }
}

const REFRESH_MS = 5_000

/** The last answer the engine gave, null until there is one; a call that fails never takes it away. */
function useKept<T>(name: readonly unknown[], ask: () => Promise<T>): { data: null | T; unreachable: boolean; refresh: () => void } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const lastGood = useRef<{ key: string; data: T } | null>(null)
  const key = JSON.stringify(name)

  const query = useQuery({
    queryKey: ['joybot', ...name, connectionId],
    queryFn: ask,
    enabled: socket === 'open',
    refetchInterval: REFRESH_MS
  })

  if (query.data !== undefined) {
    lastGood.current = { key, data: query.data }
  }

  // What was kept for another week is not this week's.
  const data = lastGood.current?.key === key ? lastGood.current.data : null

  return { data, unreachable: socket !== 'open' || query.isError, refresh: () => void query.refetch() }
}

/** Every Loop, kept fresh. `loops` is null until the engine has answered once: never show that as none. */
export function useLoops(): { loops: Loop[] | null; defaultBudget: null | number; unreachable: boolean; refresh: () => void } {
  const { data, unreachable, refresh } = useKept(['loops'], () => loopsApi.list())

  return { loops: data?.loops ?? null, defaultBudget: data?.defaultBudget ?? null, unreachable, refresh }
}

/** The runs of the week that starts at `start`, kept fresh; null until the engine has answered for that week. */
export function useWeek(start: Date): { week: null | Week; unreachable: boolean } {
  const { data, unreachable } = useKept(['loops', 'week', start.getTime()], () => loopsApi.week(start))

  return { week: data, unreachable }
}

/** How many Loops run today, for the row in the list; 0 until known. Asked on its own timer, as the Roadmap's row
 *  is, so the list needs nothing of the page; a call that fails leaves the count as it was. */
export function useLoopsToday(): number {
  const [count, setCount] = useState(0)

  useEffect(() => {
    let live = true

    const ask = () =>
      loopsApi.week(weekStart(new Date())).then(
        week => live && setCount(runsToday(week, new Date())),
        () => {}
      )

    void ask()
    const timer = setInterval(() => void ask(), REFRESH_MS * 6)

    return () => {
      live = false
      clearInterval(timer)
    }
  }, [])

  return count
}
