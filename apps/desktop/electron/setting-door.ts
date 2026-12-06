// JOYBOT: brief 304, slice 2. The one place that keeps a freer level of "Asks first" waiting for a person, and the only
// writer of a freer value (the Owner's ruling of 6 December 2026, item 8). A command at Low can drive the app's window,
// so the window's doors take only the values that never loosen (asking-level.ts); for a freer one the window asks main
// here (`ask`, the bridge's `askToLoosen`). Main:
//
// - hears it only from a main frame of one of the app's own windows, and takes from it only which Agent and which level,
//   never the level the Agent is at now: main reads that itself (`read`), on its own connection to the engine and its own
//   calls to the add-on (`engineAsking`);
// - asks nothing when the change does not loosen: it writes it at once (some careful changes, an Agent that reads only
//   onto the plan, are not the window's to write either), or answers 'not-needed' when there is nothing to write;
// - otherwise keeps a question, one per Agent, at most MOST_WAITING, at most one new one a second, shown in its own
//   Approval window with the same press rules as a card (slice 3), and answered only from there (`answer`);
// - at a yes, reads the level again and writes nothing if it moved since the question was shown; otherwise it writes
//   careful-first: the engine's setting and where the Agent thinks, then read only taken back last, so a failure
//   half-way leaves the Agent reading only.
//
// The log says what happened by kind and count only: never an Agent.

import crypto from 'node:crypto'

import { type AgentAsking, applied, type AskingChange, freedom } from './asking-level'
import type { EngineSocket } from './socket-relay'

/** What the app's window may ask: an Agent's level ('works' is the plan's "Works in its folder": read only taken back,
 *  the engine's setting left as it is), an Agent onto the plan, or new Agents on the plan. */
export type SettingAsk =
  | { kind: 'level'; agentId: string; to: 'manual' | 'smart' | 'works' }
  | { kind: 'new-agents' }
  | { kind: 'thinks'; agentId: string }

/** 'changed': main wrote it (after a yes, when it loosens). 'kept': no, or the level moved, or the app quit.
 *  'not-needed': the Agent is already there. 'refused': not heard (sender, request, limits). 'failed': main could not
 *  read or write it. */
export type SettingAnswer = 'changed' | 'failed' | 'kept' | 'not-needed' | 'refused'

/** A question as main keeps it. `from` and `to` are the Agent's level now and after; null for new Agents. */
export interface SettingQuestion {
  key: string
  kind: SettingAsk['kind']
  agentId: null | string
  from: AgentAsking | null
  to: AgentAsking | null
}

export interface SettingDoorView { current: SettingQuestion | null; waiting: number }

/** An Agent's id as the engine names a profile. */
const AGENT_ID = /^[a-z0-9][a-z0-9_-]{0,63}$/
const MOST_WAITING = 8
const MOST_READING = 4
const QUESTION_GAP_MS = 1_000

/** One of the app's own windows, as far as the door checks a caller against it. */
interface AppWindow { webContents: { mainFrame: unknown } }

/** What an IPC call from a page carries. */
export interface SettingCaller { sender: unknown; senderFrame: unknown }

const isRecord = (value: unknown): value is Record<string, unknown> => !!value && typeof value === 'object' && !Array.isArray(value)
const exactly = (record: Record<string, unknown>, names: readonly string[]) => Object.keys(record).length === names.length && names.every(name => Object.hasOwn(record, name))

/** The ask as main reads it, or null. Only these shapes; nothing more in them. */
function readAsk(request: unknown): SettingAsk | null {
  if (!isRecord(request)) {return null}

  if (request.kind === 'new-agents') {return exactly(request, ['kind']) ? { kind: 'new-agents' } : null}

  if (typeof request.agentId !== 'string' || !AGENT_ID.test(request.agentId)) {return null}

  if (request.kind === 'thinks') {return exactly(request, ['kind', 'agentId']) ? { kind: 'thinks', agentId: request.agentId } : null}

  if (request.kind === 'level' && exactly(request, ['kind', 'agentId', 'to']) && (request.to === 'manual' || request.to === 'smart' || request.to === 'works')) {
    return { kind: 'level', agentId: request.agentId, to: request.to }
  }

  return null
}

/** The writes an ask makes, in the order main sends them: careful-first, read only taken back last. */
function changesOf(ask: Exclude<SettingAsk, { kind: 'new-agents' }>): AskingChange[] {
  if (ask.kind === 'thinks') {return [{ kind: 'thinks', to: 'plan' }]}

  if (ask.to === 'works') {return [{ kind: 'reads-only', to: false }]}

  return [{ kind: 'engine', to: ask.to }, { kind: 'reads-only', to: false }]
}

const same = (one: AgentAsking, two: AgentAsking) => one.engine === two.engine && one.readsOnly === two.readsOnly && one.onPlan === two.onPlan

interface Waiting {
  question: SettingQuestion
  ask: SettingAsk
  changes: AskingChange[]
  done: (answer: SettingAnswer) => void
}

export function createSettingDoor(deps: {
  /** The app's own window a call came from (main.ts `chatWindows`), or null for any other sender. */
  appWindowOf: (sender: unknown) => AppWindow | null
  /** The Agent's level now, read by main (`engineAsking`). */
  read: (agentId: string) => Promise<AgentAsking>
  /** One write, by main. */
  write: (agentId: string, change: AskingChange) => Promise<void>
  /** Where new Agents think, read and written by main. */
  readNewAgents: () => Promise<'key' | 'plan'>
  writeNewAgents: (on: 'plan') => Promise<void>
  log: (line: string) => void
  /** Called whenever the waiting questions change (slice 3: the Approval window). */
  onChange?: (view: SettingDoorView) => void
  now?: () => number
}) {
  const now = deps.now ?? Date.now
  const waiting: Waiting[] = []
  /** Asks being read or waiting, by Agent ('' for new Agents): one at a time each. */
  const asking = new Map<string, { ask: SettingAsk; answer: Promise<SettingAnswer> }>()
  let reading = 0
  let lastQuestion = -Infinity
  let shut = false

  const log = (line: string) => {
    try {
      deps.log(`[setting-door] ${line}`)
    } catch {
      // The log never stands in the way of a question.
    }
  }

  const view = (): SettingDoorView => ({ current: waiting[0]?.question ?? null, waiting: waiting.length })

  const changed = () => {
    try {
      deps.onChange?.(view())
    } catch {
      // A window that fails to show the change leaves the questions as they are.
    }
  }

  const fromAppWindow = (caller: unknown): boolean => {
    if (!isRecord(caller)) {return false}
    const app = deps.appWindowOf(caller.sender)

    return !!app && !!caller.senderFrame && caller.senderFrame === app.webContents.mainFrame
  }

  /** Reads the level, and keeps a question when the ask loosens it; writes it at once when it does not. */
  async function judge(ask: SettingAsk): Promise<SettingAnswer> {
    let question: SettingQuestion
    const changes: AskingChange[] = []

    reading += 1

    try {
      if (ask.kind === 'new-agents') {
        if ((await deps.readNewAgents()) === 'plan') {return 'not-needed'}
        question = { key: crypto.randomUUID(), kind: 'new-agents', agentId: null, from: null, to: null }
      } else {
        const from = await deps.read(ask.agentId)
        let to = from

        for (const change of changesOf(ask)) {
          const next = applied(to, change)

          // A write that changes nothing is not sent.
          if (!same(next, to)) {changes.push(change)}
          to = next
        }

        if (!changes.length) {return 'not-needed'}
        question = { key: crypto.randomUUID(), kind: ask.kind, agentId: ask.agentId, from, to }

        if (freedom(to) <= freedom(from)) {
          log('a change that does not loosen was written without a question')

          return await write({ question, ask, changes, done: () => {} })
        }
      }
    } catch {
      log('a level could not be read: nothing was asked')

      return 'failed'
    } finally {
      reading -= 1
    }

    if (shut) {return 'kept'}

    if (waiting.length >= MOST_WAITING || now() - lastQuestion < QUESTION_GAP_MS) {
      log('a question was refused: too many, or too soon')

      return 'refused'
    }

    lastQuestion = now()

    return new Promise<SettingAnswer>(done => {
      waiting.push({ question, ask, changes, done })
      log(`a question waits (${waiting.length} waiting)`)
      changed()
    })
  }

  /** Writes a yes: read again, nothing if it moved, then each write in order; the first failure stops the rest. */
  async function write(entry: Waiting): Promise<SettingAnswer> {
    const { ask, question } = entry

    try {
      if (ask.kind === 'new-agents') {
        if ((await deps.readNewAgents()) === 'plan') {return 'kept'}
        await deps.writeNewAgents('plan')

        return 'changed'
      }

      const now = await deps.read(ask.agentId)

      if (!question.from || !same(now, question.from)) {
        log('the level moved since the question was shown: nothing was written')

        return 'kept'
      }

      for (const change of entry.changes) {
        await deps.write(ask.agentId, change)
      }

      return 'changed'
    } catch {
      log('a freer level could not be written: what was not written stays careful')

      return 'failed'
    }
  }

  return {
    view,

    /** The bridge: the app's window asks for a freer level. Resolves when it is answered, or at once when no question
     *  is needed or the ask is not heard. */
    ask(caller: unknown, request: unknown): Promise<SettingAnswer> {
      if (shut || !fromAppWindow(caller)) {
        log('an ask from outside the app\'s window was refused')

        return Promise.resolve('refused')
      }

      const ask = readAsk(request)

      if (!ask) {
        log('an ask the door does not read was refused')

        return Promise.resolve('refused')
      }

      const who = ask.kind === 'new-agents' ? '' : ask.agentId
      const already = asking.get(who)

      if (already) {
        // The same ask again waits on the first; another ask for the same Agent waits its turn in the app's window.
        if (JSON.stringify(already.ask) === JSON.stringify(ask)) {return already.answer}
        log('a second ask for the same Agent was refused')

        return Promise.resolve('refused')
      }

      if (reading >= MOST_READING) {
        log('an ask was refused: too many being read')

        return Promise.resolve('refused')
      }

      const answer = judge(ask).finally(() => { asking.delete(who) })

      asking.set(who, { ask, answer })

      return answer
    },

    /** The person's answer from main's own window, after its press rules (approval-window.ts): 'once' or 'deny' for
     *  the question `key`. True when it was taken; each question takes one answer. */
    async answer(key: string, choice: 'deny' | 'once'): Promise<boolean> {
      const index = waiting.findIndex(entry => entry.question.key === key)

      if (index < 0 || (choice !== 'once' && choice !== 'deny')) {return false}
      const [entry] = waiting.splice(index, 1)

      changed()

      if (choice === 'deny') {
        log(`a question was answered: kept (${waiting.length} waiting)`)
        entry.done('kept')

        return true
      }

      void write(entry).then(result => {
        log(`a question was answered: ${result} (${waiting.length} waiting)`)
        entry.done(result)
      })

      return true
    },

    /** The app quits: every question keeps its level. */
    close(): void {
      shut = true

      for (const entry of waiting.splice(0)) {entry.done('kept')}
      changed()
    }
  }
}

/** Main asks the engine one thing on a connection of its own, then drops it: never the window's connection, never its
 *  ticket. Rejects when the engine refuses, does not answer within `ms`, or cannot be reached. */
export async function askEngineOnce(connect: () => Promise<EngineSocket>, method: string, params: Record<string, unknown>, ms = 5_000): Promise<Record<string, unknown>> {
  const socket = await connect()
  const id = `setting-door-${crypto.randomUUID()}`

  try {
    return await new Promise<Record<string, unknown>>((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error('no answer in time')), ms)

      const fail = () => {
        clearTimeout(timer)
        reject(new Error('the connection ended'))
      }

      const send = () => {
        try {
          socket.send(JSON.stringify({ jsonrpc: '2.0', id, method, params }))
        } catch {
          fail()
        }
      }

      socket.addEventListener('message', (event: { data?: unknown }) => {
        if (typeof event?.data !== 'string') {return}
        let frame: unknown

        try {
          frame = JSON.parse(event.data)
        } catch {
          return
        }

        if (!isRecord(frame) || frame.id !== id || 'method' in frame) {return}
        clearTimeout(timer)

        if (isRecord(frame.result) && !('error' in frame)) {resolve(frame.result)} else {reject(new Error('the engine refused'))}
      })
      socket.addEventListener('close', fail)
      socket.addEventListener('error', fail)

      if (socket.readyState === 1) {send()} else {socket.addEventListener('open', send)}
    })
  } finally {
    try {
      socket.close()
    } catch {
      // Already gone.
    }
  }
}

/** The engine keeps this for an Agent; its first Agent has no name there (AsksFirst.tsx `scoped`). */
const scoped = (agentId: string, params: Record<string, unknown>) => (agentId === 'default' ? params : { ...params, profile: agentId })

/** The add-on's address for a path; its first Agent's settings carry its web API (brain/api.ts `call`). */
const addOn = (path: string) => `/api/plugins/joybot${path}${path.includes('?') ? '&' : '?'}profile=default`

/** Main's own reads and writes of how an Agent asks: the engine's setting on main's own connection (`connect`), the
 *  add-on's read only and plan through main's own calls to the engine's server (`rest`, main.ts handleHermesApiRequest,
 *  which the window's api door does not stand in front of). An answer of another shape is a failure. */
export function engineAsking(deps: {
  connect: (agentId: string) => Promise<EngineSocket>
  rest: (request: { method: string; path: string; body?: unknown }) => Promise<unknown>
  /** Local midnight as a UTC time: the add-on's `/plans` asks for it. */
  todayFrom: () => string
}) {
  const plans = async () => {
    const answer = await deps.rest({ method: 'GET', path: addOn(`/plans?today_from=${encodeURIComponent(deps.todayFrom())}`) })

    if (!isRecord(answer) || !isRecord(answer.agents)) {throw new Error('not the plans')}

    return answer as { agents: Record<string, unknown>; new_agents?: unknown }
  }

  const agentPath = (agentId: string, what: string) => addOn(`/agents/${encodeURIComponent(agentId)}/${what}`)

  return {
    async read(agentId: string): Promise<AgentAsking> {
      const [engine, reads, known] = await Promise.all([
        askEngineOnce(() => deps.connect(agentId), 'config.get', scoped(agentId, { key: 'approvals.mode' })),
        deps.rest({ method: 'GET', path: agentPath(agentId, 'reads-only') }),
        plans()
      ])

      if (!isRecord(reads) || typeof reads.reads_only !== 'boolean') {throw new Error('not read only')}
      const thinking = known.agents[agentId]

      // Anything but "freely" is read as the careful one, as the chip reads it (AsksFirst.tsx readAsks).
      return {
        engine: String(engine.value ?? '').toLowerCase() === 'smart' ? 'smart' : 'manual',
        readsOnly: reads.reads_only,
        onPlan: isRecord(thinking) && thinking.on === 'plan'
      }
    },

    async write(agentId: string, change: AskingChange): Promise<void> {
      if (change.kind === 'engine') {
        await askEngineOnce(() => deps.connect(agentId), 'config.set', scoped(agentId, { key: 'approvals.mode', value: change.to }))

        return
      }

      const answer = change.kind === 'reads-only'
        ? await deps.rest({ method: 'PUT', path: agentPath(agentId, 'reads-only'), body: { reads_only: change.to } })
        : await deps.rest({ method: 'PUT', path: agentPath(agentId, 'thinks'), body: { on: change.to } })

      if (!isRecord(answer)) {throw new Error('not written')}
    },

    async readNewAgents(): Promise<'key' | 'plan'> {
      return (await plans()).new_agents === 'plan' ? 'plan' : 'key'
    },

    async writeNewAgents(on: 'plan'): Promise<void> {
      if (!isRecord(await deps.rest({ method: 'PUT', path: addOn('/plans/new-agents'), body: { on } }))) {throw new Error('not written')}
    }
  }
}
