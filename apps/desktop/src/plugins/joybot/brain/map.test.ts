import { describe, expect, it } from 'vitest'

import { type Dot, LABEL, layoutMap, type MapInput, MOST_DOTS, shownOnMap } from './map'

const FRAME = { width: 600, height: 640 }

const page = (name: string, count: number) => ({ name, count })

const input = (over: Partial<MapInput> = {}): MapInput => ({
  front: page('Front page', 23),
  pages: [page('Mission', 2), page('Goals', 4), page('How we work', 6), page('Decisions', 5), page('Notes', 3), page('Prices', 2), page('Delivery', 1)],
  company: 9,
  links: [['Prices', 'Delivery']],
  ...over
})

const many = (n: number) => Array.from({ length: n }, (_, i) => page(`Topic ${i + 1}`, (i % 7) + 1))

/** Every dot with its label lies wholly inside the frame. */
function inside(dots: Dot[], width: number, height: number) {
  for (const dot of dots) {
    expect(dot.x - dot.r, dot.name).toBeGreaterThanOrEqual(0)
    expect(dot.y - dot.r, dot.name).toBeGreaterThanOrEqual(0)
    expect(dot.x + dot.r, dot.name).toBeLessThanOrEqual(width)
    expect(dot.y + dot.r + LABEL, dot.name).toBeLessThanOrEqual(height)
  }
}

/** No two dots on one spot: not even touching. */
function apart(dots: Dot[]) {
  for (let i = 0; i < dots.length; i++) {
    for (let j = i + 1; j < dots.length; j++) {
      const [a, b] = [dots[i], dots[j]]

      expect(Math.hypot(a.x - b.x, a.y - b.y), `${a.name} and ${b.name}`).toBeGreaterThan(a.r + b.r)
    }
  }
}

describe('layoutMap', () => {
  it('puts the Front page in the middle, larger than every other dot', () => {
    const map = layoutMap(input(), FRAME)
    const front = map.dots.find(dot => dot.kind === 'front')!

    expect(front.name).toBe('Front page')
    expect(Math.max(...map.dots.filter(dot => dot !== front).map(dot => dot.r))).toBeLessThan(front.r)
    // The middle of the pages around it.
    const pages = map.dots.filter(dot => dot.kind === 'page')
    const middle = pages.reduce((sum, dot) => sum + dot.x, 0) / pages.length

    expect(Math.abs(middle - front.x)).toBeLessThan(front.r)
  })

  it('sizes the dots by their Memories, between 28 and 72 across', () => {
    const map = layoutMap(input(), FRAME)
    const r = (name: string) => map.dots.find(dot => dot.name === name)!.r

    expect(r('How we work')).toBeGreaterThan(r('Goals'))
    expect(r('Goals')).toBeGreaterThan(r('Delivery'))

    for (const dot of map.dots.filter(dot => dot.kind !== 'front')) {
      expect(dot.r * 2).toBeGreaterThanOrEqual(28)
      expect(dot.r * 2).toBeLessThanOrEqual(72)
    }
  })

  it('keeps every dot inside the frame and never puts two on one spot', () => {
    for (const pages of [input().pages, many(1), many(2), many(12), many(30), many(36)]) {
      const map = layoutMap(input({ pages }), FRAME)

      expect(map.width).toBeGreaterThanOrEqual(FRAME.width)
      expect(map.height).toBeGreaterThanOrEqual(FRAME.height)
      inside(map.dots, map.width, map.height)
      apart(map.dots)
    }
  })

  it('holds in a small frame too, by growing the frame rather than crowding the dots', () => {
    const map = layoutMap(input({ pages: many(36) }), { width: 120, height: 80 })

    inside(map.dots, map.width, map.height)
    apart(map.dots)
  })

  it('draws Company memory as one dot apart, below the pages', () => {
    const map = layoutMap(input(), FRAME)
    const company = map.dots.filter(dot => dot.kind === 'company')

    expect(company).toHaveLength(1)
    expect(company[0].count).toBe(9)
    expect(company[0].y).toBeGreaterThan(Math.max(...map.dots.filter(dot => dot.kind !== 'company').map(dot => dot.y)))
    expect(map.lines.some(line => line.from === company[0].name || line.to === company[0].name)).toBe(false)
  })

  it('leaves Company memory out when it holds nothing', () => {
    expect(layoutMap(input({ company: 0 }), FRAME).dots.some(dot => dot.kind === 'company')).toBe(false)
  })

  it('shows at most 60 dots: the largest pages', () => {
    const pages = [...many(80), page('Biggest', 500)]
    const map = layoutMap(input({ pages }), FRAME)

    expect(map.dots.length).toBeLessThanOrEqual(MOST_DOTS)
    expect(map.dots.some(dot => dot.name === 'Biggest')).toBe(true)
    inside(map.dots, map.width, map.height)
    apart(map.dots)
  })

  it('draws no page that holds nothing', () => {
    const map = layoutMap(input({ pages: [page('Mission', 0), page('Goals', 4), page('Notes', 1)] }), FRAME)

    expect(map.dots.map(dot => dot.name)).not.toContain('Mission')
  })

  it('joins each page to the Front page, and draws a link between two pages darker', () => {
    const map = layoutMap(input(), FRAME)

    expect(map.lines.filter(line => !line.strong)).toHaveLength(7)
    expect(map.lines.filter(line => line.strong)).toEqual([{ from: 'Prices', to: 'Delivery', strong: true }])
  })

  it('draws a link only between two dots it drew, once', () => {
    const links: [string, string][] = [
      ['Prices', 'Delivery'],
      ['Delivery', 'Prices'],
      ['Prices', 'Nowhere'],
      ['Prices', 'Prices']
    ]

    expect(layoutMap(input({ links }), FRAME).lines.filter(line => line.strong)).toHaveLength(1)
  })

  it('gives the same picture for the same pages', () => {
    expect(layoutMap(input(), FRAME)).toEqual(layoutMap(input(), FRAME))
  })
})

describe('shownOnMap', () => {
  it('needs two pages that hold a Memory, besides the Front page', () => {
    expect(shownOnMap([page('Notes', 3)])).toBe(false)
    expect(shownOnMap([page('Notes', 3), page('Goals', 0)])).toBe(false)
    expect(shownOnMap([page('Notes', 3), page('Goals', 1)])).toBe(true)
  })
})
