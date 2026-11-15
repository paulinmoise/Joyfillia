import type { ReactNode } from 'react'

import { cn } from '../cn'

/** An on/off switch. `label` is read out; show the visible wording next to it. */
export function Toggle({
  checked,
  onChange,
  label,
  size = 'md',
  disabled,
  className
}: {
  checked: boolean
  onChange: (next: boolean) => void
  label: string
  /** `md` is 36 x 20, for rows in a list. `lg` is 44 x 24, for a switch that is the point of its card. */
  size?: 'md' | 'lg'
  disabled?: boolean
  className?: string
}) {
  return (
    <button
      aria-checked={checked}
      aria-label={label}
      className={cn(
        'flex shrink-0 rounded-full p-0.5 transition-colors disabled:cursor-not-allowed disabled:opacity-40',
        size === 'lg' ? 'h-6 w-11' : 'h-5 w-9',
        checked ? 'justify-end bg-ink' : 'justify-start bg-ink/20',
        className
      )}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      role="switch"
      type="button"
    >
      <span className={cn('rounded-full bg-white', size === 'lg' ? 'size-5' : 'size-4')} />
    </button>
  )
}

export type TabItem<T extends string> = { id: T; label: string; icon?: ReactNode }

/** Two or three views of the same thing, side by side in a small tray ("Today / Plan"). */
export function Segmented<T extends string>({
  items,
  value,
  onChange,
  label,
  className
}: {
  items: TabItem<T>[]
  value: T
  onChange: (id: T) => void
  label: string
  className?: string
}) {
  return (
    <div aria-label={label} className={cn('flex items-center gap-0.5 rounded-chip bg-ink/6 p-[3px]', className)} role="tablist">
      {items.map(item => {
        const active = item.id === value

        return (
          <button
            aria-selected={active}
            className={cn(
              'flex items-center gap-1.5 rounded-key border px-3 py-1 text-small',
              active ? 'border-line-strong bg-white font-bold text-ink' : 'border-transparent font-semibold text-ink-quiet hover:text-ink'
            )}
            key={item.id}
            onClick={() => onChange(item.id)}
            role="tab"
            type="button"
          >
            {item.icon}
            {item.label}
          </button>
        )
      })}
    </div>
  )
}

/** The sections of one page ("Work / About / Skills"). The current one is an ink pill. */
export function PillTabs<T extends string>({
  items,
  value,
  onChange,
  label,
  className
}: {
  items: TabItem<T>[]
  value: T
  onChange: (id: T) => void
  label: string
  className?: string
}) {
  return (
    <div aria-label={label} className={cn('flex items-center gap-0.5', className)} role="tablist">
      {items.map(item => {
        const active = item.id === value

        return (
          <button
            aria-selected={active}
            className={cn(
              'flex items-center gap-1.5 rounded-[11px] px-4 py-1.5 text-body',
              active ? 'bg-ink font-bold text-on-ink' : 'font-semibold text-ink hover:bg-ink/6'
            )}
            key={item.id}
            onClick={() => onChange(item.id)}
            role="tab"
            type="button"
          >
            {item.icon}
            {item.label}
          </button>
        )
      })}
    </div>
  )
}
