import { host, useQuery, useValue } from '@hermes/plugin-sdk'
import { type KeyboardEvent, useMemo, useState } from 'react'

import { brainApi, type NotePage, type Workspace } from '../brain/api'
import { type Dot, LABEL, layoutMap, shownOnMap } from '../brain/map'
import { FRONT_PAGE, linksOf, newest, visible } from '../brain/notes'
import { t } from '../i18n'
import { cn } from '../ui/cn'
import { Mascot } from '../ui/mascots/Mascot'

const text = t.brain.map

/** The least size of the map, in its own units. It grows to hold more pages. */
const FRAME = { width: 560, height: 560 }
const ZOOMS = [0.5, 0.67, 0.8, 1, 1.25, 1.6, 2, 2.5]
const AT_FIT = ZOOMS.indexOf(1)

/**
 * The Brain as a map (JF-14): each page a dot sized by its Memories, a thin line to the Front page,
 * a darker one between two pages that link each other, and Company memory as one dot apart.
 * Drawn by Joyfillia's own code; where each dot goes is `brain/map.ts`.
 */
export function BrainMap({
  workspace,
  pages,
  company,
  onPage,
  onCompany
}: {
  workspace: Workspace
  pages: NotePage[]
  company: number
  onPage: (name: string) => void
  onCompany: () => void
}) {
  const others = pages.filter(page => page.name !== FRONT_PAGE)
  const held = others.filter(page => page.count > 0)
  const shown = shownOnMap(others)
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const [zoom, setZoom] = useState(AT_FIT)
  const [pointed, setPointed] = useState<null | string>(null)

  // Each page's words, for its links and its newest Memory. Not asked for an empty map.
  const read = useQuery({
    queryKey: ['joybot', 'brain', 'map', connectionId, workspace.id, held.map(page => `${page.name}:${page.count}`).join('\n')],
    queryFn: () => Promise.all(held.map(page => brainApi.notePage(workspace.id, page.name))),
    enabled: socket === 'open' && shown
  })

  const layout = useMemo(
    () =>
      layoutMap(
        {
          front: { name: FRONT_PAGE, count: pages.find(page => page.name === FRONT_PAGE)?.count ?? 0 },
          pages: pages.filter(page => page.name !== FRONT_PAGE),
          company,
          links: linksOf(read.data ?? [], pages.map(page => page.name))
        },
        FRAME
      ),
    [pages, company, read.data]
  )

  if (!shown) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4 px-8 text-center">
        <Mascot mood="idle" name="stella" size={96} />
        <p className="max-w-[40ch] text-body-lg text-ink-soft">{text.empty}</p>
      </div>
    )
  }

  const newestOf = new Map((read.data ?? []).map(page => [page.name, newest(page.memories)?.text ?? '']))
  const byName = new Map(layout.dots.map(dot => [dot.name, dot]))
  const scale = ZOOMS[zoom]
  const [w, h] = [layout.width / scale, layout.height / scale]
  const viewBox = `${(layout.width - w) / 2} ${(layout.height - h) / 2} ${w} ${h}`
  const tip = pointed ? byName.get(pointed) : undefined

  const open = (dot: Dot) => (dot.kind === 'company' ? onCompany() : onPage(dot.name))

  const onKey = (dot: Dot) => (event: KeyboardEvent) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      open(dot)
    }
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <svg aria-label={text.label(workspace.name)} className="min-h-0 w-full flex-1" preserveAspectRatio="xMidYMid meet" role="group" viewBox={viewBox}>
        {layout.lines.map(line => {
          const [a, b] = [byName.get(line.from), byName.get(line.to)]

          return a && b ? (
            <line
              className={line.strong ? 'stroke-ink-mid' : 'stroke-ink/25'}
              key={`${line.from}\n${line.to}`}
              strokeWidth={line.strong ? 2 : 1}
              x1={a.x}
              x2={b.x}
              y1={a.y}
              y2={b.y}
            />
          ) : null
        })}

        {layout.dots.map(dot => (
          <g
            aria-label={dot.kind === 'company' ? text.openCompany : text.openPage(visible(dot.name), dot.count)}
            className="cursor-pointer outline-none focus-visible:[&>circle]:stroke-ink"
            key={dot.name}
            onBlur={() => setPointed(null)}
            onClick={() => open(dot)}
            onFocus={() => setPointed(dot.name)}
            onKeyDown={onKey(dot)}
            onMouseEnter={() => setPointed(dot.name)}
            onMouseLeave={() => setPointed(null)}
            role="button"
            tabIndex={0}
          >
            <circle
              className={cn(dot.kind === 'company' ? 'fill-white/30 stroke-ink-quiet' : 'fill-white/80 stroke-white')}
              cx={dot.x}
              cy={dot.y}
              r={dot.r}
              strokeDasharray={dot.kind === 'company' ? '4 4' : undefined}
              strokeWidth={1.5}
            />
            {dot.kind === 'front' && (
              <foreignObject height={dot.r} opacity={0.5} width={dot.r} x={dot.x - dot.r / 2} y={dot.y - dot.r / 2}>
                <Mascot name="stella" size={dot.r} />
              </foreignObject>
            )}
            <text className="fill-ink text-small" textAnchor="middle" x={dot.x} y={dot.y + dot.r + LABEL - 6}>
              <tspan className="font-bold">{visible(dot.name)}</tspan>
              {dot.kind !== 'front' && <tspan className="fill-ink-quiet">{` ${dot.count}`}</tspan>}
            </text>
          </g>
        ))}

        {tip && tip.kind === 'page' && (
          <foreignObject height={96} pointerEvents="none" width={240} x={Math.min(tip.x + tip.r + 8, layout.width - 240)} y={Math.max(tip.y - 48, 0)}>
            <div className="glass-chip rounded-field px-3 py-2 text-small">
              <p>
                <span className="font-bold">{tip.name}</span>
                <span className="text-ink-soft">{` · ${text.count(tip.count)}`}</span>
              </p>
              {newestOf.get(tip.name) && <p className="line-clamp-2 text-ink-soft">{text.newest(newestOf.get(tip.name) ?? '')}</p>}
            </div>
          </foreignObject>
        )}
      </svg>

      <div className="flex shrink-0 flex-wrap items-end justify-between gap-4 pt-2">
        <p className="max-w-[44ch] text-small text-ink-soft">{text.legend}</p>
        <div className="flex shrink-0 items-center gap-1.5">
          <ZoomButton disabled={zoom === 0} label={text.smaller} onClick={() => setZoom(zoom - 1)}>
            −
          </ZoomButton>
          <ZoomButton disabled={zoom === ZOOMS.length - 1} label={text.bigger} onClick={() => setZoom(zoom + 1)}>
            +
          </ZoomButton>
          <button className="glass-chip h-9 rounded-full px-3.5 text-small font-bold" onClick={() => setZoom(AT_FIT)} type="button">
            {text.fit}
          </button>
        </div>
      </div>
    </div>
  )
}

function ZoomButton({ children, disabled, label, onClick }: { children: string; disabled: boolean; label: string; onClick: () => void }) {
  return (
    <button
      aria-label={label}
      className="glass-chip flex size-9 items-center justify-center rounded-full text-body-lg font-bold disabled:opacity-40"
      disabled={disabled}
      onClick={onClick}
      type="button"
    >
      {children}
    </button>
  )
}
