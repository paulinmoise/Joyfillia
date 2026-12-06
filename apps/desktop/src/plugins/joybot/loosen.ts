// JOYBOT: brief 304, slices 2 and 4 (the Owner's ruling of 6 December 2026, item 8). A freer level of "Asks first", an
// Agent onto the plan, new Agents on the plan, or a team's workers onto the plan, is asked of main
// (electron/setting-door.ts): main reads the levels itself, asks the person in its own window when the change loosens
// past what a person confirmed, and writes it. The window names only the Agents and what it asks for.

/** What the window asks main for. 'works': the plan's "Works in its folder" (read only taken back, nothing else). */
export type LoosenAsk =
  | { kind: 'level'; agentId: string; to: 'manual' | 'smart' | 'works' }
  | { kind: 'new-agents' }
  | { kind: 'team'; lead: string; agentIds: string[] }
  | { kind: 'thinks'; agentId: string }

/** 'changed': main wrote it. 'kept': the person said no, or a level moved. 'not-needed': already so. 'refused' and
 *  'failed': nothing was changed. */
export type LoosenAnswer = 'changed' | 'failed' | 'kept' | 'not-needed' | 'refused'

/** Asks main; resolves with its answer once the person answered, or at once when no question was needed. Never rejects:
 *  an app with no main to ask (the web build) gets 'failed'. */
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

/** For the callers that run a change and show its failure: 'failed' and 'refused' reject, the rest resolve. */
export async function loosened(answer: Promise<LoosenAnswer>): Promise<LoosenAnswer> {
  const said = await answer

  if (said === 'failed' || said === 'refused') {
    throw new Error('Joyfillia could not make that change.')
  }

  return said
}
