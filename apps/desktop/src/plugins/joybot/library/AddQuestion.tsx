// The question before an item that brings a skill goes into a folder that keeps no history (brief 400): what is kept
// from then on, and what is saved first. The Library's page and the store's dialog both ask it with this.
import { useEffect, useRef } from 'react'

import { library } from '../i18n/en/library'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'

const text = library.history

export function AddQuestion({
  name,
  busy,
  onNo,
  onYes
}: {
  /** The item, as its card calls it. */
  name: string
  /** The save and the adding run: nothing can be pressed until they end. */
  busy: boolean
  onNo: () => void
  onYes: () => void
}) {
  const no = useRef<HTMLButtonElement>(null)

  // The answer that saves nothing is the one a stray Enter gives, and Escape reaches the question from it.
  useEffect(() => no.current?.focus(), [])

  return (
    <Glass
      aria-label={text.title}
      className="flex max-w-[760px] shrink-0 flex-col gap-2 self-start px-5 py-4"
      level="group"
      onKeyDown={event => {
        if (event.key === 'Escape') {
          event.stopPropagation()

          if (!busy) {
            onNo()
          }
        }
      }}
      role="group"
    >
      <p className="text-body font-bold">{text.title}</p>
      <p className="text-body">{text.note(name)}</p>
      <div className="mt-1 flex flex-wrap gap-2">
        <Button disabled={busy} onClick={onYes} size="md">
          {busy ? library.adding : text.yes}
        </Button>
        <Button disabled={busy} onClick={onNo} ref={no} size="md" variant="outline">
          {text.no}
        </Button>
      </div>
    </Glass>
  )
}
