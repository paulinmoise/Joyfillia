import { cn } from '@/lib/utils'

const assetPath = (path: string) => `${import.meta.env.BASE_URL}${path.replace(/^\/+/, '')}`

// JOYBOT: the brand badge is Stella, the Chief of Staff's mascot, on a clear
// background. It is the same drawing in every skin, so there is no light or
// dark variant to choose. Size via className (default size-14).
export function BrandMark({ className, ...props }: React.ComponentProps<'span'>) {
  return (
    <span className={cn('inline-flex size-14 shrink-0 items-center justify-center', className)} {...props}>
      <img alt="" className="size-full object-contain" src={assetPath('stella-mark.png')} />
    </span>
  )
}
