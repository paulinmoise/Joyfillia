import type { ReactNode } from 'react'

import { AGENT_FILL } from '@/components/agentColor'
import { cn } from '@/lib/cn'
import type { MascotName } from '@/mascots/names'

/**
 * The display that frames a live view of an Agent's work: a thin dark bezel
 * round a 16:9 screen, on a brushed-metal stand. Children fill the screen.
 * With real data that is a picture of the Agent's screen; until then it is
 * `SampleScreen`.
 */
export function Monitor({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cn('flex flex-col items-center', className)}>
      <div className="relative z-10 w-full rounded-[12px] bg-ink p-1 shadow-screen">
        <div className="relative aspect-video overflow-clip rounded-[8px] bg-white">{children}</div>
      </div>
      {/* The neck is darkest where the display shades it. */}
      <div className="aspect-[9/4] w-[22%] shrink-0 bg-linear-to-b from-metal-shade via-metal via-35% to-metal-light" />
      <div className="h-[5px] w-[27%] shrink-0 rounded-b-[2px] border-t border-white bg-linear-to-b from-metal-light to-metal-shade" />
      <div className="h-1.5 w-[44%] shrink-0 rounded-full bg-ink/14 blur-[5px]" aria-hidden />
    </div>
  )
}

/**
 * An Agent's pointer on the live view: the arrow in the Agent's colour, its
 * name on a flag. Place it with `top-[..%] left-[..%]` inside a `Monitor`.
 */
export function AgentCursor({ name, mascot, className }: { name: string; mascot: MascotName; className?: string }) {
  return (
    <div className={cn('absolute flex items-start', className)}>
      <svg width="15" height="17" viewBox="0 0 16 18" aria-hidden className="shrink-0 drop-shadow-[0_1px_2px_rgb(20_20_60/0.3)]">
        <path d="M2 1.5l11 8.2-5.2.7L5 15.5 2 1.5z" className={cn('stroke-white', AGENT_FILL[mascot])} strokeWidth="1.4" strokeLinejoin="round" />
      </svg>
      <span className="mt-2.5 -ml-0.5 rounded-full bg-ink px-2 py-px text-label font-bold whitespace-nowrap text-on-ink shadow-window">
        {name}
      </span>
    </div>
  )
}
