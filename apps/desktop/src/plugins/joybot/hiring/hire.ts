// Hiring an Agent, step by step. The engine calls are passed in, so the order and what
// happens when a step fails can be tested without the engine.
import type { MascotName } from '../ui/mascots/names'

export interface HireRequest {
  id: string
  name: string
  role: string
  mascot: MascotName
  workspaceId: null | number
}

/** The steps that can fail a hire, in the order they run. */
export type Step = 'attach' | 'create' | 'finish' | 'key' | 'record' | 'text' | 'workspace'

// The inherited key goes first: until it has, the new Agent could send email as the first Agent.
const ORDER: Step[] = ['text', 'create', 'key', 'record', 'attach', 'workspace', 'finish']

export interface HireDeps {
  /** What the new Agent is told about itself, from JoyBot's web API. */
  soulFor: (name: string, role: string) => Promise<string>
  /** Creates the Agent in the engine with that text as its own. Rejects when it was not created. */
  create: (id: string, soul: string, role: string) => Promise<void>
  /** Writes JoyBot's part of the Agent's own record, whole. */
  record: (id: string, own: Record<string, unknown>) => Promise<void>
  /** A new Agent gets a copy of the first Agent's keys; its email key is not the new Agent's to use. */
  dropInheritedKey: (id: string) => Promise<void>
  /** Connects every Agent to the Brain and gives the ids it failed for. */
  attach: () => Promise<string[]>
  joinWorkspace: (workspaceId: number, id: string) => Promise<void>
  /** Makes the new Agent think the way the Company's new Agents start: on the plan or on a key.
   *  Left out, the Agent keeps the model the engine gave it from the first Agent. */
  startThinking?: (id: string) => Promise<void>
  /** Whether Free has room for one more Agent: null when it has, else the add-on's sentence. Asked before
   *  `create`, the one step that makes an Agent, because the engine's door for it is not the add-on's.
   *  A check, not a wall: when it cannot be answered the hire goes on. Left out, no check is made. */
  mayHire?: () => Promise<null | string>
  /** Whether a model is connected that this Agent can use. */
  canAnswer: (id: string) => Promise<boolean>
  /** Asks the Agent to say hello in its own conversation. False when the request did not go out. */
  hello: (id: string) => Promise<boolean>
}

/** `limit` is Free's own sentence when the hire stopped because there is no room; nothing was created. */
export type Hired = { ok: false; reached: Step; limit?: string } | { ok: true; greeted: boolean; reason?: 'no-model' }

/** Hires one Agent. Never throws.
 *
 *  The Agent is created already told who it is, and is marked "not finished" in its own
 *  record until it is connected to the Brain and in its Workspace, so a hire that breaks off
 *  never leaves an Agent that looks ready. Every step from `record` on can be run again, which
 *  is how a half-hired Agent is finished (`from: 'record'`). The hello comes last and only for
 *  an Agent that can answer; a hello that does not go out is not a failed hire. */
export async function hire(
  request: HireRequest,
  deps: HireDeps,
  options: { from?: 'record' | 'text'; onStep?: (step: Step) => void } = {}
): Promise<Hired> {
  const { id, name, role, mascot, workspaceId } = request
  const own = { name, role, mascot }
  let soul = ''

  const steps: Record<Step, () => Promise<void>> = {
    text: async () => {
      soul = await deps.soulFor(name, role)
    },
    create: () => deps.create(id, soul, role),
    record: () => deps.record(id, { ...own, finished: false, hiring: { workspaceId } }),
    key: () => deps.dropInheritedKey(id),
    attach: async () => {
      if ((await deps.attach()).includes(id)) {
        throw new Error(`${id} was not connected to the Brain`)
      }
    },
    workspace: async () => {
      if (workspaceId !== null) {
        await deps.joinWorkspace(workspaceId, id)
      }
    },
    // Written whole, so nothing of the hiring is left in the record.
    finish: () => deps.record(id, own)
  }

  // 'record': the Agent exists already, and every step after its creation is run again.
  for (const step of ORDER.slice(options.from === 'record' ? ORDER.indexOf('create') + 1 : 0)) {
    if (step === 'create') {
      const limit = await deps.mayHire?.().catch(() => null)

      if (limit) {
        return { ok: false, reached: 'create', limit }
      }
    }

    options.onStep?.(step)

    try {
      await steps[step]()
    } catch {
      return { ok: false, reached: step }
    }
  }

  // Not a step of the hire: an Agent whose way of thinking could not be set keeps what it was given.
  try {
    await deps.startThinking?.(id)
  } catch {
    // The AI accounts page shows how it thinks, and changes it.
  }

  let able = false

  try {
    able = await deps.canAnswer(id)
  } catch {
    able = false
  }

  if (!able) {
    return { ok: true, greeted: false, reason: 'no-model' }
  }

  try {
    return { ok: true, greeted: await deps.hello(id) }
  } catch {
    return { ok: true, greeted: false }
  }
}
