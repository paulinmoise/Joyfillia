// The Loops in JoyBot's web API (joybot-engine/addon/joybot/dashboard/loops_api.py): every scheduled job
// of every Agent, with Joyfillia's row (its Budget per run, where its result goes). What a Loop may hold,
// and every refusal, is the add-on's (`loops.py`); the screen sends what the Owner chose and shows the
// door's own words when it refuses. Each change goes through a door: pause, go on, run now, remove, make.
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
  /** The engine's own words for when it runs. */
  schedule: string
  /** The engine's effort word ('low', 'high', …), '' when the job sets none. */
  effort: string
  paused: boolean
  /** UTC times as the engine gives them, or null. */
  nextRunAt: null | string
  lastRunAt: null | string
  /** How the last run ended, in the engine's word ('ok', 'error', 'cancelled'), or null. */
  lastStatus: null | string
  /** Its own Budget per run; null when it runs at the default (no Budget set, or no Loop row at all). */
  budget: null | number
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
  reasoning_effort: null | string
  enabled: boolean | null
  state: null | string
  next_run_at: null | string
  last_run_at: null | string
  last_status: null | string
  agent: string
  loop: null | { budget: null | number; result: string; session_id: string }
  holds_more: boolean
}

/** The add-on's default Budget per run (`budget.DEFAULT_LOOP`). The door gives `budget: null` for a Loop that
 *  runs at it; this mirrors the one number, so the row can say "up to $0.50 a run". */
export const DEFAULT_BUDGET = 0.5

const str = (value: unknown): string => (typeof value === 'string' ? value : '')

export function toLoop(wire: WireLoop): Loop {
  const prompt = str(wire.prompt)

  return {
    agentId: str(wire.agent),
    jobId: str(wire.id),
    name: str(wire.name).trim() || prompt,
    prompt,
    schedule: str(wire.schedule_display),
    effort: str(wire.reasoning_effort),
    // Paused is either word of the engine's: a Loop never reads as running when one of them says it stopped.
    paused: wire.enabled === false || wire.state === 'paused',
    nextRunAt: wire.next_run_at || null,
    lastRunAt: wire.last_run_at || null,
    lastStatus: wire.last_status || null,
    budget: typeof wire.loop?.budget === 'number' ? wire.loop.budget : null,
    result: wire.loop?.result === 'session' ? 'session' : 'quiet',
    holdsMore: wire.holds_more === true
  }
}

export function budgetOf(loop: Loop): number {
  return loop.budget ?? DEFAULT_BUDGET
}

/** "Thinks quickly" for the lowest efforts, "Thinks carefully" for the rest, nothing when the job sets none. */
export function effortOf(effort: null | string): 'carefully' | 'quickly' | null {
  if (!effort) {
    return null
  }

  return ['none', 'minimal', 'low'].includes(effort) ? 'quickly' : 'carefully'
}

// ── the week ─────────────────────────────────────────────────────────────────

export type RunState = 'done' | 'failed' | 'next' | 'stopped'

/** One card in the week: a Loop's last run, or its next. */
export interface WeekRun {
  loop: Loop
  at: Date
  state: RunState
}

const DAY_MS = 24 * 60 * 60 * 1000

/** Monday at local midnight, of the week `now` is in. */
export function weekStart(now: Date): Date {
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate())

  start.setDate(start.getDate() - ((start.getDay() + 6) % 7))

  return start
}

function timeOf(at: null | string): Date | null {
  const date = at ? new Date(at) : null

  return date && Number.isFinite(date.getTime()) ? date : null
}

function ended(status: null | string): RunState {
  if (status === 'ok') {
    return 'done'
  }

  // Anything the screen does not know is never shown as done.
  return status === 'cancelled' ? 'stopped' : 'failed'
}

/** The day of the week (0 = Monday) `at` falls on, or -1 outside the week. Days are counted by the calendar,
 *  so a week with a clock change still has seven. */
function dayIn(start: Date, at: Date): number {
  for (let day = 0; day < 7; day++) {
    const from = new Date(start.getFullYear(), start.getMonth(), start.getDate() + day)
    const to = new Date(start.getFullYear(), start.getMonth(), start.getDate() + day + 1)

    if (at >= from && at < to) {
      return day
    }
  }

  return -1
}

/** Seven days, Monday first, each with the runs the doors give that fall on it, by time. The doors give each
 *  Loop's last run and its next; a paused Loop has no next. */
export function runsOfWeek(loops: readonly Loop[], start: Date): WeekRun[][] {
  const days: WeekRun[][] = Array.from({ length: 7 }, () => [])

  for (const loop of loops) {
    const last = timeOf(loop.lastRunAt)
    const next = loop.paused ? null : timeOf(loop.nextRunAt)

    for (const run of [last && { loop, at: last, state: ended(loop.lastStatus) }, next && { loop, at: next, state: 'next' as const }]) {
      const day = run ? dayIn(start, run.at) : -1

      if (run && day >= 0) {
        days[day].push(run)
      }
    }
  }

  for (const day of days) {
    day.sort((a, b) => a.at.getTime() - b.at.getTime())
  }

  return days
}

/** How many Loops run today, each counted once: those with a run on today's card. */
export function runsToday(loops: readonly Loop[], now: Date): number {
  const today = (now.getTime() - weekStart(now).getTime()) / DAY_MS

  return loops.filter(loop => runsOfWeek([loop], weekStart(now))[Math.floor(today)]?.length).length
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
  async list(): Promise<Loop[]> {
    return (await call<{ loops: WireLoop[] }>('/loops')).loops.map(toLoop)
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

  async run(loop: Loop): Promise<void> {
    await call(at(loop, 'run'), { method: 'POST' })
  },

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

/** Every Loop, kept fresh. `loops` is null until the engine has answered once: never show that as none. A call
 *  that fails never takes away what was shown. */
export function useLoops(): { loops: Loop[] | null; unreachable: boolean; refresh: () => void } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const lastGood = useRef<Loop[] | null>(null)

  const query = useQuery({
    queryKey: ['joybot', 'loops', connectionId],
    queryFn: () => loopsApi.list(),
    enabled: socket === 'open',
    refetchInterval: REFRESH_MS
  })

  if (query.data !== undefined) {
    lastGood.current = query.data
  }

  return { loops: lastGood.current, unreachable: socket !== 'open' || query.isError, refresh: () => void query.refetch() }
}

/** How many Loops run today, for the row in the list; 0 until known. Asked on its own timer, as the Roadmap's row
 *  is, so the list needs nothing of the page; a call that fails leaves the count as it was. */
export function useLoopsToday(): number {
  const [count, setCount] = useState(0)

  useEffect(() => {
    let live = true

    const ask = () =>
      loopsApi.list().then(
        loops => live && setCount(runsToday(loops, new Date())),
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
