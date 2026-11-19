import { useSpeaker } from '../conversations'
import { AgentFace } from '../face'

/**
 * Who is speaking: the Agent's mascot and name over each of its replies, as on the Room
 * drawing. Shown in an Agent's standing conversation and in a Session; in a conversation whose
 * Agent is not known, and until JoyBot's sidebar has read the Agents, it is nothing at all.
 */
export function ReplyHeading({ conversationId }: { conversationId: null | string }) {
  const speaker = useSpeaker(conversationId)

  if (!speaker) {
    return null
  }

  return (
    <div className="flex items-center gap-2 pb-1.5 pl-(--message-text-indent)" data-slot="joybot-reply-heading">
      <AgentFace id={speaker.id} size={28} />
      <span className="text-body font-bold text-ink">{speaker.name}</span>
    </div>
  )
}
