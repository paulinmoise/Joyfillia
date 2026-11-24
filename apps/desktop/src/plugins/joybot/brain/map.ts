// The Brain as a map (JF-14): where each page's dot goes. Pure functions only; the screen draws them.
// The map is drawn by Joyfillia's own code, with no graph library (ledger, 23 November 2026).
import { t } from '../i18n'

/** A page as the map needs it: its name and how many Memories it holds. */
export interface MapPage {
  name: string
  count: number
}

export interface MapInput {
  /** The Front page: the middle of the map. */
  front: MapPage
  /** Every other page of the Workspace. One that holds nothing is not drawn. */
  pages: MapPage[]
  /** How many Memories Company memory holds: one dot apart, none when 0. */
  company: number
  /** Pairs of pages that link to each other, by name. */
  links: [string, string][]
}

export interface Dot {
  name: string
  count: number
  kind: 'company' | 'front' | 'page'
  /** The middle of the dot and its radius, in the map's own units. */
  x: number
  y: number
  r: number
}

export interface MapLine {
  from: string
  to: string
  /** A link between two pages; otherwise the thin line from a page to the Front page. */
  strong: boolean
}

export interface MapLayout {
  width: number
  height: number
  dots: Dot[]
  lines: MapLine[]
}

/** At most this many dots: past it, the largest pages (ledger, 23 November 2026). */
export const MOST_DOTS = 60
/** The smallest and the largest page, as radii: 28 and 72 across (JF-14). */
export const SMALLEST = 14
export const LARGEST = 36
/** The Front page sits in the middle, a little larger than the largest page. */
export const FRONT_R = 44
/** Room under each dot for its name. */
export const LABEL = 24
const GAP = 18
const MARGIN = 16
/** The room one page takes on a ring, its name included. */
const CELL = 2 * LARGEST + GAP + LABEL

/** Two pages that hold a Memory, besides the Front page: else the map has nothing to join. */
export function shownOnMap(pages: MapPage[]): boolean {
  return pages.filter(page => page.count > 0).length >= 2
}

const radius = (count: number, most: number) => SMALLEST + (LARGEST - SMALLEST) * Math.sqrt(Math.min(count, most) / most)

/** How many pages fit on a ring of radius `ring` with no two closer than one cell. */
function room(ring: number): number {
  const half = CELL / 2

  return half >= ring ? 1 : Math.max(1, Math.floor(Math.PI / Math.asin(half / ring)))
}

/**
 * Where each dot goes. The Front page in the middle; the other pages on rings around it, largest
 * first; Company memory below them. The frame given is the least size: it grows to hold every dot
 * with its name, so no dot leaves it and no two overlap. The same pages give the same picture.
 */
export function layoutMap(input: MapInput, frame: { width: number; height: number }): MapLayout {
  const companyShown = input.company > 0

  const held = input.pages
    .filter(page => page.count > 0 && page.name !== input.front.name)
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name))
    .slice(0, MOST_DOTS - 1 - (companyShown ? 1 : 0))

  const most = Math.max(1, ...held.map(page => page.count))

  // Around (0, 0) first; moved into the frame at the end.
  const dots: Dot[] = [{ name: input.front.name, count: input.front.count, kind: 'front', x: 0, y: 0, r: FRONT_R }]
  let ring = FRONT_R + LABEL + GAP + LARGEST
  let next = 0
  let outer = FRONT_R + LABEL

  for (let k = 0; next < held.length; k++) {
    const onRing = held.slice(next, next + room(ring))
    const step = (2 * Math.PI) / onRing.length
    const start = -Math.PI / 2 + (k % 2 === 1 ? step / 2 : 0)

    onRing.forEach((page, i) => {
      const angle = start + i * step

      dots.push({ name: page.name, count: page.count, kind: 'page', x: ring * Math.cos(angle), y: ring * Math.sin(angle), r: radius(page.count, most) })
    })

    next += onRing.length
    outer = ring + LARGEST + LABEL
    ring += CELL
  }

  if (companyShown) {
    const r = radius(input.company, Math.max(most, input.company))

    // Below everything else, at the left: apart from the rest, as drawn.
    dots.push({ name: t.brain.layers.company, count: input.company, kind: 'company', x: -outer + r, y: outer + GAP + r, r })
  }

  const left = Math.min(...dots.map(dot => dot.x - dot.r))
  const right = Math.max(...dots.map(dot => dot.x + dot.r))
  const top = Math.min(...dots.map(dot => dot.y - dot.r))
  const bottom = Math.max(...dots.map(dot => dot.y + dot.r + LABEL))
  const width = Math.max(frame.width, right - left + 2 * MARGIN)
  const height = Math.max(frame.height, bottom - top + 2 * MARGIN)
  const dx = (width - (right - left)) / 2 - left
  const dy = (height - (bottom - top)) / 2 - top
  const placed = dots.map(dot => ({ ...dot, x: dot.x + dx, y: dot.y + dy }))

  const drawn = new Set(held.map(page => page.name))
  const seen = new Set<string>()
  const links: MapLine[] = []

  for (const [a, b] of input.links) {
    const key = [a, b].sort().join('\n')

    if (a !== b && drawn.has(a) && drawn.has(b) && !seen.has(key)) {
      seen.add(key)
      links.push({ from: a, to: b, strong: true })
    }
  }

  return {
    width,
    height,
    dots: placed,
    lines: [...held.map(page => ({ from: input.front.name, to: page.name, strong: false })), ...links]
  }
}
