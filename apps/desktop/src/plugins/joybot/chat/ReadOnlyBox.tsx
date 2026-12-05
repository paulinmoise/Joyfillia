import { useState } from 'react'

import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { IconEye } from '../ui/components/icons'

const text = t.shell.readOnly

/**
 * In place of the message box of a conversation started in the home folder, which can only be read (drawing JF-32;
 * brief 275, part B). Main refuses what would run there; this says why, and gives the one way to go on. "New Session"
 * runs only on the person's press, once at a time. When it could not start, the box says so and can be pressed again.
 */
export function ReadOnlyBox({ onNewSession }: { onNewSession: () => Promise<void> }) {
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)

  // Once at a time: the button is disabled while it runs.
  const press = () => {
    setBusy(true)
    setFailed(false)
    onNewSession()
      .catch(() => setFailed(true))
      .finally(() => setBusy(false))
  }

  return (
    <div className="flex w-full items-center gap-3.5 px-1 py-1.5 text-ink" data-slot="joybot-read-only">
      <span className="flex size-11 shrink-0 items-center justify-center rounded-full bg-ink/6">
        <IconEye size={20} />
      </span>
      <div className="flex min-w-0 flex-1 flex-col gap-0.5">
        <p className="text-body font-bold">{text.title}</p>
        <p className="text-small text-ink-soft">{text.body}</p>
        {failed && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {text.failed}
          </p>
        )}
      </div>
      <Button disabled={busy} onClick={press} size="md">
        {text.newSession}
      </Button>
    </div>
  )
}
