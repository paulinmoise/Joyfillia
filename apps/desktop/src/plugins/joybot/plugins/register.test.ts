import { describe, expect, it, vi } from 'vitest'

import plugin from '../plugin'

describe('the Plugins page, as a page of the plugin', () => {
  it('is registered at /plugins', () => {
    const paths: (string | undefined)[] = []
    const take = (c: { area: string; data?: { path?: string } }) => c.area === 'routes' && paths.push(c.data?.path)

    plugin.register({
      register: (c: { area: string; data?: { path?: string } }) => (take(c), () => {}),
      registerMany: (cs: { area: string; data?: { path?: string } }[]) => (cs.forEach(take), () => {}),
      onDispose: vi.fn()
    } as never)

    expect(paths).toContain('/plugins')
  })
})
