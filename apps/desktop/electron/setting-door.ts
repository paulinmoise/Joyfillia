// JOYBOT: brief 304, slices 2 and 4. The one place that keeps a freer level of "Asks first" waiting for a person, and the
// only writer of a freer value (the Owner's ruling of 6 December 2026, item 8). A command at Low can drive the app's
// window, so the window's doors take only the values that never loosen (asking-level.ts); for a freer one the window asks
// main here (`ask`, the bridge's `askToLoosen`). The principle (the orchestrator, 6 December 2026): nothing moves to
// asking less without a question a person answered in main's window, or a default a person already confirmed that covers
// it. Main:
//
// - hears it only from a main frame of one of the app's own windows, and takes from it only which Agents and which level,
//   never the level an Agent is at now: main reads that itself (`read`), on its own connection to the engine and its own
//   calls to the add-on (`engineAsking`);
// - asks nothing when the change does not loosen in any part (asking-level.ts `looser`: the engine's setting, read only
//   and the plan each on its own): it writes it at once, or answers 'not-needed' when there is nothing to write; refuses
//   an ask that would leave an Agent's engine at a value that asks less than "Changes freely" ('other', such as "off");
// - asks nothing for an Agent the engine created on main's relay a moment ago (`hired`, socket-relay.ts), still at the
//   level a new Agent starts with, put on the plan while "new Agents on the plan" is the confirmed default;
// - asks one question for a team start, naming every worker that would go onto the plan, and writes nothing before the
//   yes: the lead is the page's word, so it gives no free pass (review 310, finding 1);
// - otherwise keeps a question, one per Agent, at most MOST_WAITING, each new one a second after the last (it waits for
//   its second, it is never refused for it), shown in its own Approval window with the same press rules as a card
//   (slice 3), and answered only from there (`answer`), or dropped when that window cannot show it (`drop`);
// - at a yes, reads the levels again and writes nothing if one moved since the question was shown ('moved'); otherwise
//   it writes careful-first: the engine's setting and where an Agent thinks, then read only taken back last, so a
//   failure half-way leaves the Agent reading only; a team's failure half-way tells main who was changed and who not.
//
// The log says what happened by kind and count only: never an Agent.

import crypto from 'node:crypto'

import { namesIn } from './approval-door'
import type { Named } from './approval-words'
import { type AgentAsking, applied, type AskingChange, looser } from './asking-level'
import type { EngineSocket } from './socket-relay'

/** What the app's window may ask: an Agent's level ('works' is the plan's "Works in its folder": read only taken back,
 *  the engine's setting left as it is), an Agent onto the plan, new Agents on the plan, or a team's workers onto the plan
 *  as its lead starts it (screens/SplitDialog.tsx). */
export type SettingAsk =
  | { kind: 'level'; agentId: string; to: 'manual' | 'smart' | 'works' }
  | { kind: 'new-agents' }
  | { kind: 'team'; lead: string; agentIds: string[] }
  | { kind: 'thinks'; agentId: string }

/** 'changed': main wrote it (after a yes, when it loosens). 'kept': no, the question was dropped, or the app quit.
 *  'moved': a yes, but a level moved since the question was shown, so nothing was written. 'not-needed': already there.
 *  'refused': not heard (sender, request, limits, an engine that asks nothing). 'failed': main could not read or write
 *  it. */
export type SettingAnswer = 'changed' | 'failed' | 'kept' | 'moved' | 'not-needed' | 'refused'

/** A question as main keeps it. `agentId`: the Agent (a team's lead); null for new Agents. `from` and `to`: its level
 *  now and after, for one Agent. `agentIds`: a team's workers the question is about. */
export interface SettingQuestion {
  key: string
  kind: SettingAsk['kind']
  agentId: null | string
  from: AgentAsking | null
  to: AgentAsking | null
  agentIds?: string[]
}

export interface SettingDoorView { current: SettingQuestion | null; waiting: number }

/** An Agent's id as the engine names a profile. */
const AGENT_ID = /^[a-z0-9][a-z0-9_-]{0,63}$/
const MOST_WAITING = 8
/** How long the names of a question may take: the window shows nothing until it has them (approval-window.ts LOAD_MS). */
const NAMES_MS = 1_500
const MOST_READING = 4
const QUESTION_GAP_MS = 1_000
/** The most workers one team start names. */
const MOST_TEAM = 16
/** How long after the engine created an Agent main still takes it as new, and how many such Agents it keeps. A hire's
 *  steps after the engine's (hire.ts: its key, record, Brain, Workspace) take seconds. */
const HIRED_MS = 10 * 60_000
const MOST_HIRED = 32
/** The level a new Agent starts at: the engine's careful setting, reading not only, on a key. */
const NEW_AGENT: AgentAsking = { engine: 'manual', readsOnly: false, onPlan: false }
const ONTO_PLAN: AskingChange = { kind: 'thinks', to: 'plan' }

/** One of the app's own windows, as far as the door checks a caller against it. */
interface AppWindow { webContents: { mainFrame: unknown } }

const isRecord = (value: unknown): value is Record<string, unknown> => !!value && typeof value === 'object' && !Array.isArray(value)
const exactly = (record: Record<string, unknown>, names: readonly string[]) => Object.keys(record).length === names.length && names.every(name => Object.hasOwn(record, name))
const isAgentId = (value: unknown): value is string => typeof value === 'string' && AGENT_ID.test(value)

/** The ask as main reads it, or null. Only these shapes; nothing more in them. */
function readAsk(request: unknown): SettingAsk | null {
  if (!isRecord(request)) {return null}

  if (request.kind === 'new-agents') {return exactly(request, ['kind']) ? { kind: 'new-agents' } : null}

  if (request.kind === 'team') {
    const { lead, agentIds } = request

    if (!exactly(request, ['kind', 'lead', 'agentIds']) || !isAgentId(lead) || !Array.isArray(agentIds)) {return null}

    if (agentIds.length < 1 || agentIds.length > MOST_TEAM || !agentIds.every(isAgentId)) {return null}

    if (new Set(agentIds).size !== agentIds.length || agentIds.includes(lead)) {return null}

    return { kind: 'team', lead, agentIds: [...agentIds] }
  }

  if (!isAgentId(request.agentId)) {return null}

  if (request.kind === 'thinks') {return exactly(request, ['kind', 'agentId']) ? { kind: 'thinks', agentId: request.agentId } : null}

  if (request.kind === 'level' && exactly(request, ['kind', 'agentId', 'to']) && (request.to === 'manual' || request.to === 'smart' || request.to === 'works')) {
    return { kind: 'level', agentId: request.agentId, to: request.to }
  }

  return null
}

/** The writes an ask makes for one Agent, in the order main sends them: careful-first, read only taken back last. */
function changesOf(ask: Extract<SettingAsk, { agentId: string }>): AskingChange[] {
  if (ask.kind === 'thinks') {return [ONTO_PLAN]}

  if (ask.to === 'works') {return [{ kind: 'reads-only', to: false }]}

  return [{ kind: 'engine', to: ask.to }, { kind: 'reads-only', to: false }]
}

/** Who an ask is about: one ask at a time each ('' for new Agents). */
const whoOf = (ask: SettingAsk): string[] => (ask.kind === 'new-agents' ? [''] : ask.kind === 'team' ? ask.agentIds : [ask.agentId])

const same = (one: AgentAsking, two: AgentAsking) => one.engine === two.engine && one.readsOnly === two.readsOnly && one.onPlan === two.onPlan

/** One Agent's writes, from the level main read before the question. */
interface Target { agentId: string; from: AgentAsking; changes: AskingChange[] }

/** `from` with each of `changes` that changes something, and the Agent after them. */
function plan(agentId: string, from: AgentAsking, changes: AskingChange[]): { target: Target; to: AgentAsking } {
  const kept: AskingChange[] = []
  let to = from

  for (const change of changes) {
    const next = applied(to, change)

    // A write that changes nothing is not sent.
    if (!same(next, to)) {kept.push(change)}
    to = next
  }

  return { target: { agentId, from, changes: kept }, to }
}

interface Waiting {
  question: SettingQuestion
  /** The writes of a yes; none for new Agents. */
  targets: Target[]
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
  /** A team's write failed half-way: the workers now on the plan, and those not (main tells the person: main.ts). */
  partlyChanged?: (changed: string[], unchanged: string[]) => void
  now?: () => number
  /** Waits `ms` (tests: their own clock). */
  wait?: (ms: number) => Promise<void>
}) {
  const now = deps.now ?? Date.now
  const wait = deps.wait ?? ((ms: number) => new Promise<void>(resolve => setTimeout(resolve, ms)))
  const waiting: Waiting[] = []
  /** Asks being read or waiting, by Agent ('' for new Agents): one at a time each. */
  const asking = new Map<string, { ask: SettingAsk; answer: Promise<SettingAnswer> }>()
  /** Agents the engine created on main's relay, and when (`hired`). */
  const hires = new Map<string, number>()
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

  /** Whether `agentId` was created by the engine on main's relay within HIRED_MS; spent when it is. */
  const takeHire = (agentId: string): boolean => {
    const at = hires.get(agentId)

    hires.delete(agentId)

    return at !== undefined && now() - at <= HIRED_MS
  }

  /** Each target's writes in order; the first failure stops the rest. A level that moved since `from` writes nothing.
   *  A team's failure half-way names who was changed and who not (`partlyChanged`). */
  async function write(targets: Target[]): Promise<SettingAnswer> {
    let levels: AgentAsking[]

    try {
      levels = await Promise.all(targets.map(target => deps.read(target.agentId)))
    } catch {
      log('a level could not be read again: nothing was written')

      return 'failed'
    }

    if (targets.some((target, index) => !same(levels[index], target.from))) {
      log('a level moved since the question was shown: nothing was written')

      return 'moved'
    }

    const changed: string[] = []

    for (const [index, target] of targets.entries()) {
      try {
        for (const change of target.changes) {
          await deps.write(target.agentId, change)
        }
      } catch {
        log(`a level could not be written: what was not written stays careful (${changed.length} of ${targets.length} changed)`)

        if (changed.length) {
          try {
            deps.partlyChanged?.(changed, targets.slice(index).map(each => each.agentId))
          } catch {
            // Telling never stands in the way of the answer.
          }
        }

        return 'failed'
      }

      changed.push(target.agentId)
    }

    return 'changed'
  }

  /** Keeps `question` until it is answered, a second after the last question at the earliest. */
  async function keep(question: SettingQuestion, targets: Target[]): Promise<SettingAnswer> {
    if (waiting.length >= MOST_WAITING) {
      log('a question was refused: too many waiting')

      return 'refused'
    }

    const slot = Math.max(now(), lastQuestion + QUESTION_GAP_MS)

    lastQuestion = slot

    if (slot > now()) {await wait(slot - now())}

    if (shut) {return 'kept'}

    if (waiting.length >= MOST_WAITING) {
      log('a question was refused: too many waiting')

      return 'refused'
    }

    return new Promise<SettingAnswer>(done => {
      waiting.push({ question, targets, done })
      log(`a question waits (${waiting.length} waiting)`)
      changed()
    })
  }

  /** Reads the levels, and keeps a question for what loosens past what a person confirmed; writes the rest at once. */
  async function judge(ask: SettingAsk): Promise<SettingAnswer> {
    const key = crypto.randomUUID()
    let question: SettingQuestion
    let asked: Target[] = []

    reading += 1

    try {
      if (ask.kind === 'new-agents') {
        if ((await deps.readNewAgents()) === 'plan') {return 'not-needed'}
        question = { key, kind: 'new-agents', agentId: null, from: null, to: null }
      } else if (ask.kind === 'team') {
        // The lead is the page's word: it is not read, and gives no worker a free pass (review 310, finding 1).
        const workers = await Promise.all(ask.agentIds.map(deps.read))

        for (const [index, from] of workers.entries()) {
          const { target, to } = plan(ask.agentIds[index], from, [ONTO_PLAN])

          if (!target.changes.length) {continue}

          if (to.engine === 'other') {
            log('an ask was refused: an Agent\'s engine asks nothing')

            return 'refused'
          }

          asked.push(target)
        }

        if (!asked.length) {return 'not-needed'}
        question = { key, kind: 'team', agentId: ask.lead, from: null, to: null, agentIds: asked.map(target => target.agentId) }
      } else {
        const from = await deps.read(ask.agentId)
        const { target, to } = plan(ask.agentId, from, changesOf(ask))

        if (!target.changes.length) {return 'not-needed'}
        asked = [target]
        question = { key, kind: ask.kind, agentId: ask.agentId, from, to }

        if (!looser(from, to)) {
          log('a change that does not loosen was written without a question')

          return await write(asked)
        }

        // An engine that asks less than "Changes freely" ("off", or a value main does not know) is never asked about:
        // only leaving it, which tightens, is taken (review 310, finding 3).
        if (to.engine === 'other') {
          log('an ask was refused: an Agent\'s engine asks nothing')

          return 'refused'
        }

        // A new Agent onto the plan while that is the default a person confirmed for new Agents: no second question.
        if (ask.kind === 'thinks' && same(from, NEW_AGENT) && takeHire(ask.agentId) && (await deps.readNewAgents()) === 'plan') {
          log('a new Agent was put on the plan by the confirmed default for new Agents')

          return await write(asked)
        }
      }
    } catch {
      log('a level could not be read: nothing was asked')

      return 'failed'
    } finally {
      reading -= 1
    }

    return keep(question, asked)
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

      const who = whoOf(ask)
      const already = who.map(name => asking.get(name)).filter(entry => entry !== undefined)

      if (already.length) {
        // The same ask again waits on the first; another ask about the same Agent waits its turn in the app's window.
        const first = already[0]

        if (already.length === who.length && already.every(entry => entry === first) && JSON.stringify(first.ask) === JSON.stringify(ask)) {
          return first.answer
        }

        log('a second ask about the same Agent was refused')

        return Promise.resolve('refused')
      }

      if (reading >= MOST_READING) {
        log('an ask was refused: too many being read')

        return Promise.resolve('refused')
      }

      const answer = judge(ask).finally(() => {
        for (const name of who) {asking.delete(name)}
      })

      const entry = { ask, answer }

      for (const name of who) {asking.set(name, entry)}

      return answer
    },

    /** The engine created the Agent `name` on main's relay (socket-relay.ts `hired`, from the local engine only). */
    hired(name: string): void {
      if (!isAgentId(name)) {return}
      hires.delete(name)
      hires.set(name, now())

      while (hires.size > MOST_HIRED) {hires.delete(hires.keys().next().value as string)}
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

      const writing = entry.question.kind === 'new-agents' ? writeNewAgents() : write(entry.targets)

      void writing.then(result => {
        log(`a question was answered: ${result} (${waiting.length} waiting)`)
        entry.done(result)
      })

      return true
    },

    /** Slice 3: the Approval window could not show the question `key`, even after loading it again: it goes, and keeps
     *  its level. The app's window hears 'kept' ("Nothing was changed"). */
    drop(key: string): void {
      const index = waiting.findIndex(entry => entry.question.key === key)

      if (index < 0) {return}
      const [entry] = waiting.splice(index, 1)

      log(`a question was dropped: kept (${waiting.length} waiting)`)
      changed()
      entry.done('kept')
    },

    /** The app quits: every question keeps its level. */
    close(): void {
      shut = true

      for (const entry of waiting.splice(0)) {entry.done('kept')}
      changed()
    }
  }

  /** New Agents on the plan, at a yes: nothing if they already are. */
  async function writeNewAgents(): Promise<SettingAnswer> {
    try {
      if ((await deps.readNewAgents()) === 'plan') {return 'kept'}
      await deps.writeNewAgents('plan')

      return 'changed'
    } catch {
      log('new Agents could not be put on the plan')

      return 'failed'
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

      // Only the engine's own two words, exactly; anything else ("off", unknown, missing) asks less than both (review 310,
      // finding 3), as the chip reads it (AsksFirst.tsx readAsks).
      return {
        engine: engine.value === 'manual' ? 'manual' : engine.value === 'smart' ? 'smart' : 'other',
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

    /** The Agents `ids` a question names, from the engine's list on the same connection as the levels (the first one's),
     *  within NAMES_MS in all: their names and faces as the app shows them (approval-door.ts `namesIn`). */
    async names(ids: string[]): Promise<Named[]> {
      if (!ids.length) {return []}
      let late: ReturnType<typeof setTimeout> | undefined

      const limit = new Promise<never>((_resolve, reject) => {
        late = setTimeout(() => reject(new Error('no answer in time')), NAMES_MS)
      })

      try {
        const listed = await Promise.race([askEngineOnce(() => deps.connect(ids[0]), 'profiles.list', {}, NAMES_MS), limit])

        return namesIn(ids, listed.profiles)
      } finally {
        clearTimeout(late)
      }
    },

    async readNewAgents(): Promise<'key' | 'plan'> {
      return (await plans()).new_agents === 'plan' ? 'plan' : 'key'
    },

    async writeNewAgents(on: 'plan'): Promise<void> {
      if (!isRecord(await deps.rest({ method: 'PUT', path: addOn('/plans/new-agents'), body: { on } }))) {throw new Error('not written')}
    }
  }
}
