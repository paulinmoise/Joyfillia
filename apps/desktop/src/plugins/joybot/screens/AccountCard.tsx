import { type ReactNode, useId } from 'react'

import { Glass } from '../ui/components/Glass'

/** One card of the AI accounts page: its heading, a line under it, and something to do beside the heading. */
export function Card({
  action,
  children,
  className,
  hero,
  note,
  title
}: {
  action?: ReactNode
  children: ReactNode
  className?: string
  hero?: boolean
  note?: string
  title: string
}) {
  const id = useId()

  return (
    <Glass
      aria-labelledby={id}
      className={`flex shrink-0 flex-col gap-4 px-[22px] pt-5 pb-[20px] ${className ?? ''}`}
      level={hero ? 'hero' : 'panel'}
      role="region"
    >
      <div className="flex flex-col gap-1">
        <div className="flex items-baseline justify-between gap-3">
          <h2 className={`font-display font-semibold tracking-title ${hero ? 'text-page' : 'text-title-lg'}`} id={id}>
            {title}
          </h2>
          {action}
        </div>
        {note && <p className={`text-ink-soft ${hero ? 'text-body-lg leading-[22px]' : 'text-body leading-5'}`}>{note}</p>}
      </div>
      {children}
    </Glass>
  )
}
