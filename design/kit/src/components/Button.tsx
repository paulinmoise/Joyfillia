import type { ComponentProps } from 'react'

import { cn } from '@/lib/cn'

/** `primary` is the one thing to do next. `outline` is the alternative beside it. */
export type ButtonVariant = 'primary' | 'outline'
export type ButtonSize = 'sm' | 'md' | 'lg'

const BASE =
  'inline-flex shrink-0 items-center justify-center gap-2 whitespace-nowrap rounded-full border-[1.5px] border-ink font-bold transition-[background-color,color,opacity] disabled:cursor-not-allowed disabled:opacity-40'

const VARIANT: Record<ButtonVariant, string> = {
  primary: 'bg-ink text-on-ink hover:bg-ink-soft',
  outline: 'bg-transparent text-ink hover:bg-ink/6'
}

// Heights are 32, 40 and 46. In `lg` the outline is a step quieter than the
// primary so the two never compete.
const SIZE: Record<ButtonSize, Record<ButtonVariant, string>> = {
  sm: { primary: 'h-8 px-[14.5px] text-small', outline: 'h-8 px-[14.5px] text-small' },
  md: { primary: 'h-10 px-[16.5px] text-body', outline: 'h-10 px-[16.5px] text-body' },
  lg: {
    primary: 'h-[46px] px-[26.5px] text-strong',
    outline: 'h-[46px] px-[20px] text-body-lg leading-[22px]'
  }
}

type ButtonProps = ComponentProps<'button'> & {
  variant?: ButtonVariant
  size?: ButtonSize
}

export function Button({ variant = 'primary', size = 'sm', className, type = 'button', ...props }: ButtonProps) {
  return <button type={type} className={cn(BASE, VARIANT[variant], SIZE[size][variant], className)} {...props} />
}
