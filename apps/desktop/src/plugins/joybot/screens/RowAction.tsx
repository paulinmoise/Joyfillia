import type { ReactNode } from 'react'

import { cn } from '../ui/cn'

/** A small underlined action under a Memory: Edit, Move, Delete. `pressed` while what it opens is open. */
export function RowAction({ children, onClick, pressed }: { children: ReactNode; onClick: () => void; pressed?: boolean }) {
  return (
    <button
      aria-pressed={pressed}
      className={cn(
        'rounded-tag text-small font-bold underline decoration-1 underline-offset-2 hover:text-ink',
        pressed ? 'text-ink' : 'text-ink-quiet'
      )}
      onClick={onClick}
      type="button"
    >
      {children}
    </button>
  )
}
