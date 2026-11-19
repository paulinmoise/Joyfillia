// SAMPLE PICTURE. A drawn stand-in for a real screenshot of an Agent's
// browser, used inside `Monitor` while the screens run on sample data: a
// browser window open on a page of photo posts, with the Agent's cursor on the
// post it is reading. Drawn on a 256 x 144 board (16:9) so it stays sharp at
// any size; the page is shown a little zoomed in, as it would be at this size.
//
// The cake colours are part of the drawing, like the mascots' colours, so they
// are written here and are not design tokens.
import { type ReactNode, useId } from 'react'

import { AGENT_FILL, AGENT_STROKE } from '@/components/agentColor'
import { AgentCursor } from '@/components/Monitor'
import type { Agent, LiveShot } from '@/data'

/** Each post is drawn in a box this size, then scaled to fit four across the page. */
const TILE = 70
const POST = 55.6
const GAP = 4.5
const GRID_LEFT = 10
const GRID_TOP = 71
const COLUMNS = 4
/** The post the Agent is reading: third in the first row. */
const FOCUS = 2

type Topping = 'cherry' | 'berries' | 'candles' | 'tier'
type Cake = { bg: string; sponge: string; cream: string; icing: string; topping: Topping }

const CAKES: Cake[] = [
  { bg: '#FFE1EA', sponge: '#F2C48D', cream: '#FFF6E8', icing: '#FF8FB0', topping: 'cherry' },
  { bg: '#E6EFFF', sponge: '#8B5A3C', cream: '#F3D9B8', icing: '#5A3524', topping: 'berries' },
  { bg: '#FFE9A8', sponge: '#E9B872', cream: '#FFF8EA', icing: '#FFFFFF', topping: 'candles' },
  { bg: '#D9F5EE', sponge: '#F2C48D', cream: '#FFF6E8', icing: '#63D6C7', topping: 'tier' },
  { bg: '#EDE2FF', sponge: '#F2C48D', cream: '#FFF6E8', icing: '#B58CFF', topping: 'berries' },
  { bg: '#FFE4D3', sponge: '#8B5A3C', cream: '#F3D9B8', icing: '#FF9A62', topping: 'cherry' },
  { bg: '#E2F3D2', sponge: '#F2C48D', cream: '#FFF6E8', icing: '#8FD14F', topping: 'candles' },
  { bg: '#FFE1EA', sponge: '#F2C48D', cream: '#FFF6E8', icing: '#EE6FDC', topping: 'tier' }
]

const ICING =
  'M15.5 37v-2.5a4.5 4.5 0 0 1 4.5-4.5h30a4.5 4.5 0 0 1 4.5 4.5v4.2a2.2 2.2 0 0 1-4.4 0v-1a2 2 0 0 0-4 0v3.4a2.3 2.3 0 0 1-4.6 0v-3a2 2 0 0 0-4 0v1.6a2.2 2.2 0 0 1-4.4 0v-1.8a2 2 0 0 0-4 0v2.6a2.3 2.3 0 0 1-4.6 0v-1a2 2 0 0 0-4 0v.5a2.5 2.5 0 0 1-5 0z'

const TOP_ICING =
  'M23.8 22.5v-1.5a3.5 3.5 0 0 1 3.5-3.5h15.4a3.5 3.5 0 0 1 3.5 3.5v3.2a1.8 1.8 0 0 1-3.6 0v-.8a1.8 1.8 0 0 0-3.6 0v2a1.9 1.9 0 0 1-3.8 0v-1.6a1.8 1.8 0 0 0-3.6 0v.9a1.9 1.9 0 0 1-3.8 0v-.8a1.7 1.7 0 0 0-3.4 0v.6a.3.3 0 0 1-.6 0z'

function Cherry({ x, y }: { x: number; y: number }) {
  return (
    <>
      <path d={`M${x} ${y - 3.2}q1.4-4 5-4.8`} fill="none" stroke="#6B3B1F" strokeWidth="0.9" strokeLinecap="round" />
      <circle cx={x} cy={y} r="3.6" fill="#E5334B" />
      <circle cx={x - 1.2} cy={y - 1.2} r="1" fill="#FFFFFF" opacity={0.7} />
    </>
  )
}

const TOPPINGS: Record<Topping, (cake: Cake) => ReactNode> = {
  cherry: () => <Cherry x={35} y={26.4} />,
  berries: () => (
    <>
      <circle cx="28" cy="27.6" r="2.8" fill="#E5334B" />
      <circle cx="35" cy="26.4" r="3" fill="#7A3FF2" />
      <circle cx="42" cy="27.6" r="2.8" fill="#E5334B" />
      <circle cx="34" cy="25.4" r="0.9" fill="#FFFFFF" opacity={0.6} />
    </>
  ),
  candles: () => (
    <>
      {[27, 35, 43].map(x => (
        <g key={x}>
          <rect x={x - 0.9} y="22.4" width="1.8" height="7.8" rx="0.9" fill="#FF8FB0" />
          <ellipse cx={x} cy="20.2" rx="1.3" ry="2" fill="#FFB020" />
          <ellipse cx={x} cy="20.8" rx="0.6" ry="1" fill="#FFF3C4" />
        </g>
      ))}
    </>
  ),
  tier: cake => (
    <>
      <rect x="25" y="21" width="20" height="10" fill={cake.sponge} />
      <path d={TOP_ICING} fill={cake.icing} />
      <Cherry x={35} y={14.2} />
    </>
  )
}

function CakePost({ cake }: { cake: Cake }) {
  return (
    <>
      <rect width={TILE} height={TILE} rx="5" fill={cake.bg} />
      <ellipse cx="35" cy="56" rx="22" ry="3.6" fill="#17141F" opacity={0.08} />
      <ellipse cx="35" cy="54.2" rx="23" ry="3.4" fill="#FFFFFF" />
      <path d="M17 36h36v14a4 4 0 0 1-4 4h-28a4 4 0 0 1-4-4z" fill={cake.sponge} />
      <rect x="17" y="44.6" width="36" height="2.6" fill={cake.cream} />
      <path d={ICING} fill={cake.icing} />
      <path d="M21.5 33.2h12" fill="none" stroke="#FFFFFF" strokeWidth="1.3" strokeLinecap="round" opacity={0.5} />
      {TOPPINGS[cake.topping](cake)}
    </>
  )
}

/** The sample live view: put it straight inside a `Monitor`. */
export function SampleScreen({ shot, agent }: { shot: LiveShot; agent: Agent }) {
  const mark = `mark${useId().replace(/[^a-zA-Z0-9]/g, '')}`

  return (
    <>
      <svg viewBox="0 0 256 144" preserveAspectRatio="xMidYMin slice" aria-hidden className="absolute inset-0 size-full">
        <defs>
          <linearGradient id={mark} x1="0" y1="1" x2="1" y2="0">
            <stop offset="0" stopColor="#FFB020" />
            <stop offset="0.5" stopColor="#FF4F7B" />
            <stop offset="1" stopColor="#9B4DFF" />
          </linearGradient>
        </defs>

        {/* Tab strip */}
        <rect width="256" height="14" className="fill-track-soft" />
        <circle cx="9" cy="7" r="2.3" className="fill-agent-stella" />
        <circle cx="16.5" cy="7" r="2.3" className="fill-signal" />
        <circle cx="24" cy="7" r="2.3" className="fill-ok" />
        <path d="M34 14V6.5a3.5 3.5 0 0 1 3.5-3.5h70a3.5 3.5 0 0 1 3.5 3.5V14z" className="fill-white" />
        <rect x="39.5" y="5.6" width="6" height="6" rx="1.9" fill={`url(#${mark})`} />
        <circle cx="42.5" cy="8.6" r="1.4" fill="none" stroke="#FFFFFF" strokeWidth="0.8" />
        <text x="49" y="10.6" fontSize="5.4" fontWeight="600" className="fill-ink-mid">
          {shot.title}
        </text>
        <path d="M102.6 7.1l3 3m0-3l-3 3" fill="none" strokeWidth="0.8" strokeLinecap="round" className="stroke-muted" />
        <path d="M118 5.9v5.2m-2.6-2.6h5.2" fill="none" strokeWidth="0.9" strokeLinecap="round" className="stroke-muted" />

        {/* Toolbar */}
        <rect y="14" width="256" height="15.4" className="fill-white" />
        <path d="M12.2 18.9l-2.8 2.8 2.8 2.8" fill="none" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round" className="stroke-ink-mid" />
        <path d="M19.6 18.9l2.8 2.8-2.8 2.8" fill="none" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round" className="stroke-muted" opacity={0.45} />
        <path d="M34.6 21.7a3 3 0 1 1-.9-2.1m.9-1.4v1.6H33" fill="none" strokeWidth="0.9" strokeLinecap="round" strokeLinejoin="round" className="stroke-ink-mid" />
        <rect x="42" y="16.9" width="172" height="9.6" rx="4.8" className="fill-screen-bar" />
        <rect x="47" y="21.2" width="3.4" height="2.7" rx="0.7" className="fill-muted" />
        <path d="M47.7 21.2v-.9a1 1 0 0 1 2 0v.9" fill="none" strokeWidth="0.7" className="stroke-muted" />
        <text x="53.4" y="23.7" fontSize="5.4" className="fill-ink-mid">
          {shot.url}
        </text>
        <circle cx="229" cy="21.7" r="3.6" className={AGENT_FILL[agent.mascot]} />
        <circle cx="243" cy="19.1" r="0.85" className="fill-ink-mid" />
        <circle cx="243" cy="21.7" r="0.85" className="fill-ink-mid" />
        <circle cx="243" cy="24.3" r="0.85" className="fill-ink-mid" />
        <rect y="29.1" width="256" height="0.6" className="fill-line" />

        {/* The page: its name, then a grid of posts */}
        <circle cx="19.6" cy="44.4" r="8.8" fill="none" stroke={`url(#${mark})`} strokeWidth="1.3" />
        <circle cx="19.6" cy="44.4" r="6.9" className="fill-screen" />
        <text x="19.6" y="47.4" fontSize="8.4" fontWeight="700" textAnchor="middle" className="fill-ink">
          #
        </text>
        <text x="34" y="43" fontSize="8.2" fontWeight="700" className="fill-ink">
          {shot.title}
        </text>
        <text x="34" y="51.4" fontSize="5.4" className="fill-muted">
          {shot.detail}
        </text>
        <rect x="212" y="38.2" width="34" height="12.4" rx="6.2" className="fill-ink" />
        <text x="229" y="46.3" fontSize="5.4" fontWeight="700" textAnchor="middle" className="fill-white">
          {shot.action}
        </text>
        <text x="10" y="62.6" fontSize="5.4" fontWeight="700" className="fill-ink">
          {shot.tabs[0]}
        </text>
        <text x="28" y="62.6" fontSize="5.4" className="fill-muted">
          {shot.tabs[1]}
        </text>
        <rect x="10" y="65.2" width="11.6" height="1" rx="0.5" className="fill-ink" />
        <rect x="10" y="66.2" width="236" height="0.5" className="fill-line" />

        {CAKES.map((cake, i) => {
          const x = GRID_LEFT + (i % COLUMNS) * (POST + GAP)
          const y = GRID_TOP + Math.floor(i / COLUMNS) * (POST + GAP)

          return (
            <g key={i} transform={`translate(${x} ${y}) scale(${POST / TILE})`}>
              <CakePost cake={cake} />
              {i === FOCUS && (
                <rect x="-2.2" y="-2.2" width={TILE + 4.4} height={TILE + 4.4} rx="7" fill="none" strokeWidth="2.4" className={AGENT_STROKE[agent.mascot]} />
              )}
            </g>
          )
        })}
      </svg>
      <AgentCursor name={agent.name} mascot={agent.mascot} className="top-[72%] left-[65%]" />
    </>
  )
}
