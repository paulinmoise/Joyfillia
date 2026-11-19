import type { CSSProperties, ReactNode } from 'react'
import { Link } from 'react-router'

import { CountBadge } from '@/components/Badge'
import { Glass } from '@/components/Glass'
import { company } from '@/data'
import { t } from '@/i18n'
import { cn } from '@/lib/cn'

/** Top right of every screen: how busy the staff is, and the way to what is waiting on the Owner. */
export function StatusPill() {
  const { counts } = company

  return (
    <Glass className="flex h-[42px] shrink-0 items-center gap-2 rounded-field pr-1.5 pl-3.5">
      <span className="pr-1 text-small font-semibold whitespace-nowrap text-ink-mid">
        {t.shell.status.summary(counts.working, counts.queued)}
      </span>
      <Link
        to="/approvals"
        className="flex items-center gap-1.5 rounded-tile bg-signal py-[5px] pr-2.5 pl-3 text-small font-bold text-ink hover:brightness-95"
      >
        {t.shell.status.approvals}
        <CountBadge tone="ink" size={18}>
          {counts.approvalsWaiting}
        </CountBadge>
      </Link>
    </Glass>
  )
}

/** The page title and the one line under it that says what the page is for. */
export function PageTitle({ title, subtitle }: { title: string; subtitle?: ReactNode }) {
  return (
    <div className="flex min-w-0 flex-col gap-0.5">
      <h1 className="font-display text-page font-semibold tracking-display">{title}</h1>
      {subtitle && <p className="text-body-lg leading-[22px] text-ink-soft">{subtitle}</p>}
    </div>
  )
}

/**
 * The frame every screen but Mission Control sits in: a header row, then the
 * content filling the rest of the window. `header` is the left side (usually a
 * `PageTitle`), `actions` sit just before the status pill.
 */
export function Page({
  header,
  actions,
  children,
  className,
  minHeight
}: {
  header: ReactNode
  actions?: ReactNode
  children: ReactNode
  className?: string
  /** The height in px below which the window scrolls instead of this screen shrinking further. Default 736. */
  minHeight?: number
}) {
  return (
    <div
      className="screen-frame flex flex-col gap-3.5 pt-1 pr-1 pl-3"
      style={minHeight ? ({ '--screen-min': `${minHeight}px` } as CSSProperties) : undefined}
    >
      <header className="flex shrink-0 items-center justify-between gap-4">
        {header}
        <div className="flex shrink-0 items-center gap-2">
          {actions}
          <StatusPill />
        </div>
      </header>
      <div className={cn('flex min-h-0 flex-1', className)}>{children}</div>
    </div>
  )
}
