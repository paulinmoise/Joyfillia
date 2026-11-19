import type { ComponentProps, ReactNode } from 'react'

import { cn } from '../cn'
import type { MascotName } from '../mascots/names'

import { AGENT_BG, AGENT_ON } from './agentColor'
import { IconHome } from './icons'

/** A number in a circle. Yellow (`signal`) is only for things waiting on the Owner. */
export function CountBadge({
  children,
  tone = 'signal',
  size = 22,
  className
}: {
  children: ReactNode
  tone?: 'signal' | 'ink'
  size?: 18 | 20 | 22
  className?: string
}) {
  return (
    <span
      className={cn(
        'inline-flex shrink-0 items-center justify-center rounded-full font-extrabold leading-[14px]',
        tone === 'signal' ? 'bg-signal text-ink' : 'bg-ink text-on-ink',
        size === 18 ? 'size-[18px] text-label' : size === 20 ? 'size-5 text-caption' : 'size-[22px] text-caption',
        className
      )}
    >
      {children}
    </span>
  )
}

/** The small "!" that marks a row waiting on the Owner. */
export function AlertBadge({ className, label }: { className?: string; label?: string }) {
  return (
    <span
      aria-label={label}
      className={cn(
        'inline-flex size-[18px] shrink-0 items-center justify-center rounded-full bg-signal text-caption leading-[14px] font-extrabold text-ink',
        className
      )}
      role={label ? 'img' : undefined}
    >
      !
    </span>
  )
}

/** The small tile that stands for a Workspace: its first letter on the colour of one of its Agents.
 *  The Company, which is no Workspace, is a house on ink. */
export function WorkspaceBadge({ name, tint, className }: { name: null | string; tint?: MascotName; className?: string }) {
  return (
    <span
      aria-hidden
      className={cn(
        'flex size-[18px] shrink-0 items-center justify-center rounded-tag text-micro leading-3 font-extrabold',
        name === null || !tint ? 'bg-ink text-signal' : cn(AGENT_BG[tint], AGENT_ON[tint]),
        className
      )}
    >
      {name === null ? <IconHome size={11} /> : name.charAt(0).toUpperCase()}
    </span>
  )
}

/** An 8px dot. Pass the colour as a class, for example `bg-agent-frank` or `bg-ok`. */
export function StatusDot({ className, ...props }: ComponentProps<'span'>) {
  return <span className={cn('inline-block size-2 shrink-0 rounded-full', className)} {...props} />
}

export type TagTone = 'ink' | 'signal' | 'quiet' | 'ok' | 'info'

const TAG_TONE: Record<TagTone, string> = {
  ink: 'bg-ink text-on-ink',
  signal: 'bg-signal text-ink',
  quiet: 'bg-ink/6 text-ink',
  ok: 'bg-ok/22 text-ok-ink',
  info: 'bg-info/22 text-info-ink'
}

/** A short label on a row: what kind of thing it is, or the state it is in. */
export function Tag({ tone = 'ink', className, ...props }: ComponentProps<'span'> & { tone?: TagTone }) {
  return (
    <span
      className={cn(
        'inline-flex shrink-0 items-center rounded-chip px-2.5 py-0.5 text-caption leading-[18px] font-bold whitespace-nowrap',
        TAG_TONE[tone],
        className
      )}
      {...props}
    />
  )
}

/** The small-caps line above a group: "WAITING FOR YOU", "COMPANY". */
export function SectionLabel({ className, ...props }: ComponentProps<'div'>) {
  return (
    <div
      className={cn('text-label font-bold tracking-label text-ink-quiet uppercase', className)}
      {...props}
    />
  )
}
