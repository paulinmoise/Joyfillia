// A page's columns in a narrow window (brief 412). The room is the page's own (`@container`), not
// the window's. A new page takes its narrow shape from here, not from a number of its own.
import type { ReactNode } from 'react'

import { cn } from '../cn'

/** A main column that stands beside a side column, and under or over it when the two do not fit:
 *  for a `flex-wrap` row. */
export const WIDE_COLUMN = 'min-w-[min(340px,100%)] flex-1 basis-0'

/** Columns that stay side by side and scroll by themselves. With no room they stand one under the
 *  other and scroll together. Each column says what it is wide from the same width: `@[760px]:`, or
 *  `@[960px]:` where there are three. */
export function Split({ children, className, three }: { children: ReactNode; className?: string; three?: boolean }) {
  return (
    <div className="@container flex min-h-0 flex-1 flex-col">
      <div
        className={cn(
          'flex min-h-0 flex-1 flex-col gap-3.5',
          three
            ? '@max-[960px]:overflow-y-auto @max-[960px]:*:shrink-0 @[960px]:flex-row'
            : '@max-[760px]:overflow-y-auto @max-[760px]:*:shrink-0 @[760px]:flex-row',
          className
        )}
      >
        {children}
      </div>
    </div>
  )
}
