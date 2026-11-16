// The two things the Owner does with a Mission that cost money or cannot be taken back:
// starting one, and the final call. The engine calls are passed in, so the rules here can be
// tested without it.
import { t } from '../i18n'

import { type Briefed, type Mission, saidWhy } from './api'

export interface MissionDeps {
  start: (asked: { sentence: string; workspaceId: number; lead: string; model?: string }) => Promise<Briefed>
  accept: (id: number) => Promise<Briefed>
  sendBack: (id: number) => Promise<Briefed>
  /** Sends `text` into that Agent's own conversation, as if the Owner had typed it there.
   *  Rejects when it did not go out; the words are then left in that Agent's message box. */
  send: (agentId: string, text: string) => Promise<void>
  /** Tells the Owner something went wrong. The screen that asked may be gone by then: sending
   *  to an Agent opens that Agent's conversation. */
  tell: (message: string) => void
}

/** `refused` is the engine's own sentence, or null when it gave none (it could not be reached). */
export type Done = { ok: false; refused: null | string } | { ok: true; mission: Mission; delivered: boolean }

async function brief(
  asked: () => Promise<Briefed>,
  notDelivered: (mission: Mission) => string,
  deps: Pick<MissionDeps, 'send' | 'tell'>
): Promise<Done> {
  let answer: Briefed

  try {
    answer = await asked()
  } catch (error) {
    // Nothing was created or decided, so nothing is sent to anyone.
    return { ok: false, refused: saidWhy(error) }
  }

  try {
    // Once only. A second send would be a second paid call for the same thing.
    await deps.send(answer.mission.lead, answer.brief)

    return { ok: true, mission: answer.mission, delivered: true }
  } catch {
    deps.tell(notDelivered(answer.mission))

    return { ok: true, mission: answer.mission, delivered: false }
  }
}

/** Starts a Mission: the engine opens it, and its brief then goes to the Lead's conversation,
 *  which is the first thing that costs anything. Never rejects. */
export function startMission(
  asked: { sentence: string; workspaceId: number; lead: string; leadName: string; model?: string },
  deps: MissionDeps
): Promise<Done> {
  const model = asked.model?.trim()

  return brief(
    () => deps.start({ sentence: asked.sentence.trim(), workspaceId: asked.workspaceId, lead: asked.lead, ...(model ? { model } : {}) }),
    mission => t.missions.create.notDelivered(mission.id, asked.leadName),
    deps
  )
}

/** The Owner's call on a Mission whose Review has ended. The Lead is then told: to email the
 *  result, or what the reviewer said. Never rejects. */
export function decideMission(mission: Mission, call: 'accept' | 'send-back', leadName: string, deps: MissionDeps): Promise<Done> {
  return brief(
    () => (call === 'accept' ? deps.accept(mission.id) : deps.sendBack(mission.id)),
    () => t.missions.actions.notDelivered(leadName),
    deps
  )
}
