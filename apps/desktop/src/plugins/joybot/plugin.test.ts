import { describe, expect, it, vi } from 'vitest'

import plugin from './plugin'
import type * as CommentsModule from './shell/Comments'

const comments = vi.hoisted(() => ({ stop: vi.fn(), started: 0 }))

vi.mock('./shell/Comments', async importOriginal => ({
  ...(await importOriginal<typeof CommentsModule>()),
  startCommentCatch: () => {
    comments.started += 1

    return comments.stop
  }
}))

describe('the JoyBot plugin', () => {
  it('adds Home as a page and claims nothing at the root', () => {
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

    expect(plugin.id).toBe('joybot')
    expect(paths).toContain('/home')
    expect(paths).toEqual(expect.arrayContaining(['/brain', '/approvals', '/joybot-settings']))
    // The first run has a page of its own.
    expect(paths).toContain('/welcome')
    // One page shows any Mission; its number follows as `?id=`.
    expect(paths).toContain('/mission')
    // `/settings` is Hermes's own settings page.
    expect(paths).not.toContain('/settings')
    expect(paths).not.toContain('/')
  })

  // Stage 5, phase 9 (brief 159).
  it('adds the Vault as a page of its own', () => {
    const contributions: { area: string; data?: { path?: string } }[] = []

    plugin.register({
      register: () => () => {},
      registerMany: (cs: { area: string; data?: { path?: string } }[]) => {
        contributions.push(...cs)

        return () => {}
      },
      onDispose: vi.fn()
    } as never)

    expect(contributions.filter(c => c.area === 'routes').map(c => c.data?.path)).toContain('/vault')
  })

  // Review 206, F2: without the catch, a comment on a page reaches the message box twice, once with the page's raw words.
  it('starts the catch of the engine’s comments, and stops it when the plugin is turned off', () => {
    const onDispose = vi.fn()
    const before = comments.started

    plugin.register({ register: () => () => {}, registerMany: () => () => {}, onDispose } as never)

    expect(comments.started).toBe(before + 1)
    expect(onDispose).toHaveBeenCalledWith(comments.stop)
  })

  it('is on without the Owner switching anything on', () => {
    expect(plugin.defaultEnabled).not.toBe(false)
  })
})

describe('Loops (stage 5, 12b)', () => {
  it('is a page of its own at /loops', () => {
    const paths: (string | undefined)[] = []

    plugin.register({
      register: () => () => {},
      registerMany: (cs: { area: string; data?: { path?: string } }[]) => {
        paths.push(...cs.filter(c => c.area === 'routes').map(c => c.data?.path))

        return () => {}
      },
      onDispose: vi.fn()
    } as never)

    expect(paths).toContain('/loops')
  })
})
