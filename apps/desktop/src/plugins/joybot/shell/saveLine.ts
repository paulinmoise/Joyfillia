// The line of the next save: an Agent's proposal while the box is untouched, the Owner's own words from his first key.
// It only fills the box. Nothing is saved but by his press, in SaveAndShare.
import { useState } from 'react'

import type { ProposedLine } from '../history'

export interface SaveLine {
  /** What the box holds. */
  line: string
  /** The Agent that wrote what the box holds, while that is its proposal unchanged. */
  by: null | string
  /** The Owner typed, or cleared the box: from here on it is his. */
  type: (words: string) => void
  /** It was saved: the box is open to a proposal again. */
  saved: () => void
}

export function useSaveLine(proposed: ProposedLine | undefined): SaveLine {
  const [typed, setTyped] = useState<null | string>(null)

  return {
    line: typed ?? proposed?.line ?? '',
    by: typed === null ? (proposed?.by ?? null) : null,
    type: setTyped,
    saved: () => setTyped(null)
  }
}
