import { faceOf } from './agents'
import { Mascot } from './ui/mascots/Mascot'

/** An Agent's face for Hermes's own screens (conversations, Rooms, dialogs), so an Agent
 *  wears the same mascot there as in GwizaBot's sidebar. A mascot the Owner picks is not
 *  read here yet: nothing lets the Owner pick one. */
export function AgentFace({ id, size }: { id: string; size: number }) {
  return <Mascot name={faceOf(id)} size={size} />
}
