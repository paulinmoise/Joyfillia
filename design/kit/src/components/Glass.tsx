import type { ComponentProps } from 'react'

import { cn } from '@/lib/cn'

/**
 * The five glass levels. One `hero` per screen at most: it is the thing the
 * Owner should look at first. `group` sits inside another glass and does not blur.
 */
export type GlassLevel = 'panel' | 'hero' | 'group' | 'field' | 'chip'

const LEVEL: Record<GlassLevel, string> = {
  panel: 'glass rounded-card',
  hero: 'glass-hero rounded-card',
  group: 'glass-group rounded-group',
  field: 'glass-field rounded-group',
  chip: 'glass-chip rounded-field'
}

type GlassProps = ComponentProps<'div'> & { level?: GlassLevel }

export function Glass({ level = 'panel', className, ...props }: GlassProps) {
  return <div className={cn(LEVEL[level], className)} {...props} />
}
