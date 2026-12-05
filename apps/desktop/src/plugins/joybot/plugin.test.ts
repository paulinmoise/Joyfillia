import { describe, expect, it, vi } from 'vitest'

import plugin from './plugin'
import type * as CommentsModule from './shell/Comments'

const comments = vi.hoisted(() => ({ stop: vi.fn(), started: 0 }))

const bound = vi.hoisted(() => ({
  agentFolder: null as ((agentId: string) => Promise<null | string>) | null,
  groupApprovalNotice: undefined as unknown
}))

vi.mock('../hermes-bots/canonical-chat', async importOriginal => ({
  ...(await importOriginal<Record<string, unknown>>()),
  bindAgentFolder: (next: (agentId: string) => Promise<null | string>) => {
    bound.agentFolder = next
  }
}))

vi.mock('../hermes-bots/group-chat-parts', async importOriginal => ({
  ...(await importOriginal<Record<string, unknown>>()),
  bindGroupApprovalNotice: (next: unknown) => {
    bound.groupApprovalNotice = next
  }
}))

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

  // Brief 275, slice 3, step 3: an Agent's own chat is created in the folder the add-on lists for it.
  it('hands the Bot Chat each Agent\'s own folder, read from the add-on', async () => {
    const rest = vi.fn(async () => ({ reachable: true, agents: [{ id: 'frank', folder: '/home/a/Joyfillia/Agents/frank' }] }))

    plugin.register({ register: () => () => {}, registerMany: () => () => {}, onDispose: vi.fn(), rest } as never)

    expect(await bound.agentFolder?.('frank')).toBe('/home/a/Joyfillia/Agents/frank')
    expect(await bound.agentFolder?.('shema')).toBeNull()
  })

  // Brief 282, slice 5b: a room's approval card shows the same notice as every other place, from the plugin's register.
  it("hands a room's approval card the notice that sends the Owner to Joyfillia's own window", async () => {
    const { AskedInOwnWindow } = await import('./ui/AskedInOwnWindow')

    plugin.register({ register: () => () => {}, registerMany: () => () => {}, onDispose: vi.fn(), rest: vi.fn() } as never)

    expect(bound.groupApprovalNotice).toBe(AskedInOwnWindow)
  })
})
