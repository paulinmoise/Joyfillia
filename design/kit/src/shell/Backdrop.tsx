import { useId } from 'react'

/**
 * The soft colour behind the glass: six blurred glows on the dotted paper.
 * Drawn on a 1440 x 900 board and stretched to the window, so the glows keep
 * their places as the window changes size.
 */
export function Backdrop() {
  const blur = `glow${useId().replace(/[^a-zA-Z0-9]/g, '')}`

  return (
    <svg
      viewBox="0 0 1440 900"
      preserveAspectRatio="none"
      aria-hidden
      className="pointer-events-none absolute inset-0 size-full"
    >
      <defs>
        <filter id={blur} x="-60%" y="-60%" width="220%" height="220%">
          <feGaussianBlur stdDeviation="80" />
        </filter>
      </defs>
      <g filter={`url(#${blur})`}>
        <ellipse cx="210" cy="170" rx="260" ry="210" className="fill-glow-peach" opacity={0.55} />
        <ellipse cx="1010" cy="400" rx="330" ry="250" className="fill-glow-lilac" opacity={0.9} />
        <ellipse cx="760" cy="560" rx="240" ry="130" className="fill-glow-sun" opacity={0.6} />
        <ellipse cx="150" cy="760" rx="240" ry="190" className="fill-glow-lilac" opacity={0.5} />
        <ellipse cx="1330" cy="90" rx="210" ry="150" className="fill-glow-peach" opacity={0.5} />
        <ellipse cx="620" cy="250" rx="230" ry="150" className="fill-glow-peach" opacity={0.85} />
      </g>
    </svg>
  )
}
