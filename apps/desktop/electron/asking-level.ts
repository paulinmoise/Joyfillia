// JOYBOT: brief 304, slice 1. The one place that says whether a change to how an Agent asks first makes it ask less
// (the Owner's ruling of 6 December 2026, item 8: a change to a freer level is confirmed in Joyfillia's own window, not
// taken from the app's window). A command at Low can drive the app's window, so the window may write only the values
// that never loosen, whatever the Agent's level is now (`WINDOW_MAY_WRITE`); main alone writes the others, after a person
// said yes in its own window (setting-door.ts). The doors that hold the window to it: socket-door.ts (`config.set`) and
// api-door.ts (the add-on's routes). Nothing here may import Node: the window's doors import it.

/** How an Agent asks first, as the engine and the add-on keep it. `engine` is the engine's `approvals.mode` ('smart' is
 *  "Changes freely": the engine's own model answers the engine's own cards; 'other' is "off", or any value main does
 *  not know, which asks the least of all: review 310, finding 3); `readsOnly` is JoyBot's guard refusing all that does
 *  not read; `onPlan` is an Agent thinking on the Owner's plan, whose program asks nothing inside its folder. */
export interface AgentAsking { engine: 'manual' | 'other' | 'smart'; readsOnly: boolean; onPlan: boolean }

/** The engine's settings, from the one that asks most. */
const ENGINE_ORDER: Record<AgentAsking['engine'], number> = { manual: 0, smart: 1, other: 2 }

/** One write that changes how an Agent asks: the engine's setting, the add-on's read only, or where it thinks. */
export type AskingChange =
  | { kind: 'engine'; to: 'manual' | 'smart' }
  | { kind: 'reads-only'; to: boolean }
  | { kind: 'thinks'; to: 'key' | 'plan' }

/** The values the app's window may write itself: each one leaves every Agent asking as much or more, from any level.
 *  `newAgents` is where an Agent hired from now on thinks (the add-on's `plans/new-agents`). */
export const WINDOW_MAY_WRITE = {
  engine: ['manual'],
  readsOnly: [true],
  thinks: ['key'],
  newAgents: ['key']
} as const

/** How free an Agent looks, from the most careful, as the chip names it: reads only; asks first; changes freely; on the
 *  plan, which asks nothing inside its folder (it cannot send anything); an engine that is 'other', freest. For the words
 *  only: whether a change loosens is `looser`, part by part (review 310, finding 2). */
export function freedom(asking: AgentAsking): number {
  if (asking.readsOnly) {return 0}

  if (asking.onPlan) {return 3}

  return asking.engine === 'other' ? 4 : asking.engine === 'smart' ? 2 : 1
}

/** Whether `to` asks less than `from` in any one part: the engine's setting rises, read only is taken back, or the
 *  Agent goes onto the plan. Each part on its own, so a part hidden now (the engine's setting under the plan or read
 *  only) cannot come out later through a careful change the window may write (back on a key: review 310, finding 2). */
export function looser(from: AgentAsking, to: AgentAsking): boolean {
  return ENGINE_ORDER[to.engine] > ENGINE_ORDER[from.engine] || (from.readsOnly && !to.readsOnly) || (!from.onPlan && to.onPlan)
}

/** The Agent after `change`. */
export function applied(asking: AgentAsking, change: AskingChange): AgentAsking {
  if (change.kind === 'engine') {return { ...asking, engine: change.to }}

  if (change.kind === 'reads-only') {return { ...asking, readsOnly: change.to }}

  return { ...asking, onPlan: change.to === 'plan' }
}

/** Whether `change` makes an Agent at `asking` ask less. */
export function loosens(asking: AgentAsking, change: AskingChange): boolean {
  return looser(asking, applied(asking, change))
}

/** Whether the app's window may write `change` itself: only a value that never loosens, from any level. */
export function windowMayWrite(change: AskingChange): boolean {
  if (change.kind === 'engine') {return (WINDOW_MAY_WRITE.engine as readonly string[]).includes(change.to)}

  if (change.kind === 'reads-only') {return (WINDOW_MAY_WRITE.readsOnly as readonly boolean[]).includes(change.to)}

  return (WINDOW_MAY_WRITE.thinks as readonly string[]).includes(change.to)
}
