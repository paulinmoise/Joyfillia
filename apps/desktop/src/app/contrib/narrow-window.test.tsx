/**
 * Brief 403. Below 640px the engine takes a "collapsible" pane out of the grid. Joyfillia's
 * `sessions` pane holds the side AND the bar over the work, so it must stay, and the keys that
 * show or hide the side must still work there.
 */
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { shownPanesInGroup } from '@/components/pane-shell/tree/store'
import { $sidebarOpen, toggleSidebarOpen } from '@/store/layout'

await import('./controller')

const real = window.matchMedia

describe('a window narrower than 640px', () => {
  beforeEach(() => {
    window.matchMedia = (query: string) =>
      ({ addEventListener() {}, matches: true, media: query, removeEventListener() {} }) as unknown as MediaQueryList
  })

  afterEach(() => {
    window.matchMedia = real
  })

  it('keeps the pane that holds the side and the bar in the grid', () => {
    expect(shownPanesInGroup({ panes: ['sessions'] })).toEqual(['sessions'])
  })

  it('still closes and reopens the side', () => {
    const before = $sidebarOpen.get()

    toggleSidebarOpen()
    expect($sidebarOpen.get()).toBe(!before)

    toggleSidebarOpen()
    expect($sidebarOpen.get()).toBe(before)
  })
})
