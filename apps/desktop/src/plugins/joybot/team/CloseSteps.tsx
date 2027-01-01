// One line of the steps of "Save, merge and close all" (brief 364): in its question (`CloseAll.tsx`), numbered, and
// in what it did (`CloseAllKeeper.tsx`), done or needing the Owner.
import type { ReactNode } from 'react'

import { AlertBadge } from '../ui/components/Badge'
import { IconCheck } from '../ui/components/icons'

const MARK = 'flex size-6 shrink-0 items-center justify-center rounded-full'

export function CloseStep({ children, mark, title }: { children?: ReactNode; mark: 'done' | 'needsYou' | number; title: string }) {
  return (
    <li className="flex gap-3">
      {mark === 'needsYou' ? (
        <span className={MARK}>
          <AlertBadge />
        </span>
      ) : mark === 'done' ? (
        <span className={`${MARK} bg-ok/20 text-ok`}>
          <IconCheck size={14} />
        </span>
      ) : (
        <span aria-hidden className={`${MARK} bg-ink/8 text-small font-bold`}>
          {mark}
        </span>
      )}
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <p className="text-body font-bold">{title}</p>
        {children}
      </div>
    </li>
  )
}
