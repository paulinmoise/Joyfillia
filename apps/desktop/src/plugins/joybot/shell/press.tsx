// What the parts of Save and share do alike with a press (brief 385): one at a time in the whole view, and why it was
// refused said in the part where the press was. `SaveAndShare` owns the one that runs; `Undone` and `Saved` are given it.
import type { ComponentProps } from 'react'

import { cn } from '../ui/cn'

/**
 * Runs one press, reads every list again whatever came of it, and answers why it was refused, or null. Work that answers
 * 'came back' put files into the folder: the view then shows its top, where they are listed as not saved yet.
 */
export type Press = (work: () => Promise<'came back' | void>) => Promise<null | string>

/** Why a press was refused; nothing when it was not. */
export function Refused({ why }: { why?: null | string }) {
  return why ? (
    <p className="py-1 text-small font-semibold wrap-anywhere text-stop-ink" role="alert">
      {why}
    </p>
  ) : null
}

/** A quiet press in a row: underlined words. */
export function TextButton({ className, ...props }: ComponentProps<'button'>) {
  return <button className={cn('shrink-0 text-small font-bold underline underline-offset-2 disabled:opacity-40', className)} type="button" {...props} />
}
