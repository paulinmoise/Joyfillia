import { faceOf } from './agents'
import { useLook } from './looks'
import { Mascot } from './ui/mascots/Mascot'

/** An Agent's face for Hermes's own screens (conversations, Rooms, dialogs), so an Agent
 *  wears the same mascot there as in GwizaBot's sidebar: the one the Owner picked, or its
 *  usual one. Those screens know only the Agent's id, so the pick is read from `looks`. */
export function AgentFace({ id, size }: { id: string; size: number }) {
  const look = useLook(id)

  return <Mascot name={faceOf(id, look?.mascot)} size={size} />
}
