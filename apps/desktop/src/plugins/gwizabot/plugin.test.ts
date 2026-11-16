import { describe, expect, it, vi } from 'vitest'

import plugin from './plugin'

describe('the GwizaBot plugin', () => {
  it('adds Mission Control as a page and claims nothing at the root', () => {
    const contributions: { area: string; data?: { path?: string } }[] = []

    const ctx = {
      register: (c: { area: string; data?: { path?: string } }) => {
        contributions.push(c)

        return () => {}
      },
      registerMany: (cs: { area: string; data?: { path?: string } }[]) => {
        contributions.push(...cs)

        return () => {}
      },
      onDispose: vi.fn()
    }

    plugin.register(ctx as never)

    const paths = contributions.filter(c => c.area === 'routes').map(c => c.data?.path)

    expect(plugin.id).toBe('gwizabot')
    expect(paths).toContain('/mission-control')
    expect(paths).toEqual(expect.arrayContaining(['/brain', '/approvals', '/gwizabot-settings']))
    // The first run has a page of its own.
    expect(paths).toContain('/welcome')
    // One page shows any Mission; its number follows as `?id=`.
    expect(paths).toContain('/mission')
    // `/settings` is Hermes's own settings page.
    expect(paths).not.toContain('/settings')
    expect(paths).not.toContain('/')
  })

  it('is on without the Owner switching anything on', () => {
    expect(plugin.defaultEnabled).not.toBe(false)
  })
})
