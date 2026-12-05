// Brief 282, slice 5: what an Approval card shows in the app's window. The card is answered only in Joyfillia's own
// window, which the app's main process draws (drawing JF-31); here the person reads where, and can bring it forward.
// The press sends nothing but "show": main picks the card, never this window (electron/approval-window.ts bringForward).
import { useState } from 'react'

import { t } from '../i18n'

import { cn } from './cn'
import { Button, type ButtonSize } from './components/Button'

const words = t.approvals.ownWindow

/** "Joyfillia asks you in its own window." and "Show the question". When main holds no card for it, the person is told
 *  so, in words, under the button. */
export function AskedInOwnWindow({ size = 'sm', className }: { size?: ButtonSize; className?: string }) {
  const [busy, setBusy] = useState(false)
  const [notThere, setNotThere] = useState(false)

  const show = async () => {
    if (busy) {return}
    setBusy(true)
    let answer: string = 'none'

    try {
      answer = (await window.hermesDesktop?.showApprovalQuestion?.()) ?? 'none'
    } catch {
      answer = 'none'
    }

    setBusy(false)
    setNotThere(answer !== 'shown')
  }

  return (
    <div className={cn('flex flex-col gap-1.5', className)} data-asked-in-own-window="">
      <div className="flex flex-wrap items-center gap-2.5">
        <span className="text-body text-ink-soft">{words.asks}</span>
        <Button disabled={busy} onClick={() => void show()} size={size}>
          {words.show}
        </Button>
      </div>
      {notThere && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {words.notThere}
        </p>
      )}
    </div>
  )
}
