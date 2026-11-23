import { type KeyboardEvent, type MouseEvent, type ReactNode, useId } from 'react'
import { createPortal } from 'react-dom'

import { cn } from '../cn'

/** A question or a small form over the page. Escape and a click outside both close it.
 *  It is drawn at the top of the window, so no pane of the app can clip it. */
export function Dialog({
  title,
  onClose,
  children,
  className,
  lead
}: {
  title: string
  onClose: () => void
  children: ReactNode
  className?: string
  /** Drawn before the title, on its line: a mascot, as on Get Pro (JF-27). */
  lead?: ReactNode
}) {
  const titleId = useId()

  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === 'Escape') {
      event.stopPropagation()
      onClose()
    }
  }

  const onBackdrop = (event: MouseEvent) => {
    if (event.target === event.currentTarget) {
      onClose()
    }
  }

  return createPortal(
    <div
      className="fixed inset-0 z-[90] flex items-center justify-center bg-ink/32 p-6 text-ink"
      onMouseDown={onBackdrop}
    >
      <div
        aria-labelledby={titleId}
        aria-modal="true"
        className={cn(
          'flex max-h-full w-[480px] max-w-full flex-col gap-4 overflow-y-auto rounded-sheet border-[1.5px] border-white bg-canvas p-6 shadow-hero',
          className
        )}
        onKeyDown={onKeyDown}
        role="dialog"
      >
        {lead ? (
          <div className="flex items-start gap-5">
            {lead}
            <h2 className="min-w-0 font-display text-title font-semibold" id={titleId}>
              {title}
            </h2>
          </div>
        ) : (
          <h2 className="font-display text-title font-semibold" id={titleId}>
            {title}
          </h2>
        )}
        {children}
      </div>
    </div>,
    document.body
  )
}
