import { useId } from 'react'

import { cn } from '@/lib/cn'

import { FULL, SMALL } from './art'
import type { MascotName } from './names'

/** Below this width the shadow and fine shine turn to mud, so the small drawing is used. */
const FULL_FROM = 60

type MascotProps = {
  name: MascotName
  /** Width in px. Height follows the 120 x 128 drawing box. */
  size?: number
  /** Force a drawing. By default it is picked from `size`. */
  detail?: 'small' | 'full'
  /** Read out by screen readers. Leave empty when the name is written next to it. */
  label?: string
  className?: string
}

export function Mascot({ name, size = 38, detail, label, className }: MascotProps) {
  // useId gives ":r1:"-style ids; colons are not safe inside url(#...).
  const prefix = `m${useId().replace(/[^a-zA-Z0-9]/g, '')}-`
  const art = (detail ?? (size >= FULL_FROM ? 'full' : 'small')) === 'full' ? FULL : SMALL

  return (
    <svg
      viewBox="0 0 120 128"
      width={size}
      height={Math.round((size * 128) / 120)}
      className={cn('inline-block shrink-0', className)}
      role={label ? 'img' : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
    >
      {art[name](prefix)}
    </svg>
  )
}
