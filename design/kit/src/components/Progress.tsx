import { cn } from '@/lib/cn'

/** A thin bar for a share of a whole, such as money spent against a Budget. */
export function Meter({
  value,
  max,
  label,
  className,
  fillClassName
}: {
  value: number
  max: number
  /** What is being measured, for screen readers. */
  label: string
  className?: string
  fillClassName?: string
}) {
  const share = max > 0 ? Math.min(1, Math.max(0, value / max)) : 0

  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={max}
      aria-valuenow={value}
      className={cn('h-[5px] shrink-0 overflow-clip rounded-bar bg-track', className)}
    >
      <div className={cn('h-full rounded-bar bg-ink', fillClassName)} style={{ width: `${share * 100}%` }} />
    </div>
  )
}

export type Segment = 'done' | 'todo' | { active: string }

/**
 * One segment per Task. Finished Tasks are ink, the one being worked on takes
 * the colour of the Agent doing it (pass a class such as `bg-agent-frank`).
 */
export function SegmentBar({ segments, label, className }: { segments: Segment[]; label: string; className?: string }) {
  const done = segments.filter(s => s === 'done').length

  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={segments.length}
      aria-valuenow={done}
      className={cn('flex gap-[3px]', className)}
    >
      {segments.map((segment, i) => (
        <span
          key={i}
          className={cn(
            'h-[5px] flex-1 rounded-bar',
            segment === 'done' ? 'bg-ink' : segment === 'todo' ? 'bg-line' : segment.active
          )}
        />
      ))}
    </div>
  )
}
