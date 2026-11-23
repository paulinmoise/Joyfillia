import { useOwnerName } from '../conversations'
import { t } from '../i18n'
import { textOfMessage } from '../prompts/model'
import { SaveAsPrompt } from '../prompts/SaveAsPrompt'

import { saidAt, useFromMessages } from './thread'

/**
 * Who is speaking, over what the Owner said: their initial on ink, and their name.
 * A conversation has no bubbles: every line starts with a face and a name.
 */
export function OwnerHeading({ messageId }: { messageId?: string }) {
  const name = useOwnerName() || t.shell.foot.owner
  const at = useFromMessages(list => (messageId ? saidAt(list, messageId) : ''))
  const words = useFromMessages(list => (messageId ? textOfMessage(list, messageId) : ''))

  return (
    <div className="flex items-center gap-2 pb-1.5 pl-(--message-text-indent)" data-slot="joybot-owner-heading">
      <span aria-hidden className="flex size-7 shrink-0 items-center justify-center rounded-full bg-ink text-caption font-bold text-on-ink">
        {name.charAt(0).toUpperCase()}
      </span>
      <span className="text-body font-bold text-ink">{name}</span>
      {at && <time className="text-small text-ink-quiet">{at}</time>}
      {words.trim() && <SaveAsPrompt words={words} />}
    </div>
  )
}
