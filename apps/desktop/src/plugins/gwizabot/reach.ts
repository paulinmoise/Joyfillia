/** Whether the screens can trust what they show about the Agents.
 *  `connecting`: the first start, the engine has not answered yet.
 *  `ready`: both the list of Agents and who is working or waiting were read.
 *  `lost`: the engine was reached before and is not now, or one of the two could not be read. */
export type Reach = 'connecting' | 'ready' | 'lost'

export function resolveReach(input: {
  /** The engine connection: 'idle' | 'connecting' | 'open' | 'closed' | 'error'. */
  socket: string
  /** The engine has answered at least once since the app started. */
  reachedBefore: boolean
  rosterError: boolean
  rosterPending: boolean
  /** Who is working or waiting could not be read. */
  liveError: boolean
}): Reach {
  if (input.socket === 'open') {
    // Without the live list the screens would claim "nothing needs you" on no evidence.
    if (input.rosterError || input.liveError) {
      return 'lost'
    }

    return input.rosterPending ? 'connecting' : 'ready'
  }

  if (input.socket === 'idle' || input.socket === 'connecting') {
    // Every retry passes through "connecting"; after the first success that is a lost engine, not a starting one.
    return input.reachedBefore ? 'lost' : 'connecting'
  }

  return 'lost'
}
