import { type ClassValue, clsx } from 'clsx'
import { extendTailwindMerge } from 'tailwind-merge'

// tailwind-merge has to be told our token names, or it reads `text-small`
// (a size) and `text-ink` (a colour) as the same kind of class and drops one.
// Keep these lists in step with src/styles/tokens.css.
const twMerge = extendTailwindMerge({
  extend: {
    theme: {
      text: [
        'micro',
        'label',
        'caption',
        'small',
        'body',
        'body-lg',
        'strong',
        'lead',
        'title',
        'title-lg',
        'heading',
        'page',
        'hero',
        'display'
      ],
      tracking: ['display', 'title', 'label'],
      radius: ['bar', 'tag', 'key', 'tile', 'chip', 'field', 'row', 'group', 'card', 'sheet', 'dock'],
      shadow: ['hero', 'float', 'screen', 'window'],
      blur: ['field', 'chip', 'glass', 'hero']
    }
  }
})

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}
