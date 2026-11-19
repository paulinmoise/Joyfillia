import { type CSSProperties, useEffect, useId, useRef } from 'react'

import { cn } from '../cn'

import { join, type MascotMood } from './antics'
import { FULL, SMALL } from './art'
import type { MascotName } from './names'

/** Below this width the shadow and fine shine turn to mud, so the small drawing is used. */
const FULL_FROM = 60

export type { MascotMood }

/** Seconds into its loop a mascot starts at: any point of the first 3.6s, fixed by its id.
 *  Ids next to each other differ by one letter, so the sum is scattered before it is used. */
function startOf(id: string): number {
  const sum = [...id].reduce((total, char) => total * 31 + char.charCodeAt(0), 7)
  const scattered = Math.sin(sum) * 43758.5453

  return Math.round((scattered - Math.floor(scattered)) * 36) / 10
}

type MascotProps = {
  name: MascotName
  /** `idle` breathes, `working` bops, `waiting` tries to be seen: the Agent needs the Owner. Each
   *  also makes a move of its own every few seconds (antics.ts). Without a mood it stays still. */
  mood?: MascotMood
  /** Width in px. Height follows the 120 x 128 drawing box. */
  size?: number
  /** Force a drawing. By default it is picked from `size`. */
  detail?: 'small' | 'full'
  /** Read out by screen readers. Leave empty when the name is written next to it. */
  label?: string
  className?: string
}

export function Mascot({ name, mood, size = 38, detail, label, className }: MascotProps) {
  // useId gives ":r1:"-style ids; colons are not safe inside url(#...).
  const prefix = `m${useId().replace(/[^a-zA-Z0-9]/g, '')}-`
  const art = (detail ?? (size >= FULL_FROM ? 'full' : 'small')) === 'full' ? FULL : SMALL
  // Each mascot starts its loop somewhere else, so a column of them does not move in step.
  const phase = mood ? -startOf(prefix) : 0
  const drawing = useRef<SVGSVGElement>(null)

  // Every mascot answers a click; one with a mood also makes moves of its own.
  useEffect(() => (drawing.current ? join(drawing.current) : undefined), [])

  return (
    <svg
      aria-hidden={label ? undefined : true}
      aria-label={label}
      className={cn('mascot inline-block shrink-0', className)}
      data-mood={mood}
      height={Math.round((size * 128) / 120)}
      ref={drawing}
      role={label ? 'img' : undefined}
      // The side it leans to is fixed by where its loop starts, so half of them lean each way.
      style={mood ? ({ '--mascot-phase': `${phase}s`, '--mascot-side': Math.round(phase * 10) % 2 === 0 ? 1 : -1 } as CSSProperties) : undefined}
      viewBox="0 0 120 128"
      width={size}
    >
      {art[name](prefix)}
    </svg>
  )
}
