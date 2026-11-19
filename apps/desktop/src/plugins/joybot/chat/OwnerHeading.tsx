import { useOwnerName } from '../conversations'
import { t } from '../i18n'

/**
 * Who is speaking, over what the Owner said: their initial on ink, and their name.
 * A conversation has no bubbles: every line starts with a face and a name.
 */
export function OwnerHeading() {
  const name = useOwnerName() || t.shell.foot.owner

  return (
    <div className="flex items-center gap-2 pb-1.5 pl-(--message-text-indent)" data-slot="joybot-owner-heading">
      <span aria-hidden className="flex size-7 shrink-0 items-center justify-center rounded-full bg-ink text-caption font-bold text-on-ink">
        {name.charAt(0).toUpperCase()}
      </span>
      <span className="text-body font-bold text-ink">{name}</span>
    </div>
  )
}
