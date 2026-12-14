// JOYBOT: brief 319. What the window asks the setting door (electron/setting-door.ts) and what the door answers, typed
// once. No imports: the window (loosen.ts, global.d.ts) and the main process (setting-door.ts, preload.ts) both read it,
// as they read agentName.ts, so the two sides cannot drift apart.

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
