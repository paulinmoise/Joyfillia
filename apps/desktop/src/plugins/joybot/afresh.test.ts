// Brief 275, part B, slice 4 (the Owner's rulings of 30 November 2026): what "New Session" does in a conversation that
// can only be read. It starts from the conversation on screen as the sidebar judged it (onScreen.ts), never from the list
// of Sessions, which an Agent's own chat is not in (part B by hand, 5 December 2026). An Agent's own chat is renamed "Earlier conversation with {name}", kept, and the Agent goes on in a
// new chat of its own, in its own folder. A Workspace's Session opens the New Workspace dialog. Only the press starts it.
import { describe, expect, it, vi } from 'vitest'

import { type AfreshDeps, startAfresh } from './afresh'

// As the sidebar finds each on screen: an Agent's own chat by the engine's record, the others in the list.
const FRANK_CHAT = { id: 'c-frank', profile: 'frank', cwd: 'C:\\Users\\WD' }
const LANDING = { id: 's-landing', profile: 'teta', cwd: 'C:\\Users\\WD' }
const OLD = { id: 'c-old', profile: 'frank', cwd: 'C:\\Users\\WD' }

const staff = [
  { id: 'frank', name: 'Frank', chatSessionId: 'c-frank' },
  { id: 'teta', name: 'Teta', chatSessionId: null }
]

function deps(over: Partial<AfreshDeps> = {}): AfreshDeps & { calls: string[] } {
  const calls: string[] = []

  return {
    calls,
    staff,
    workspaces: [{ folder: 'C:\\Users\\WD' }],
    rename: vi.fn(async (storedId: string, agentId: string, title: string) => {
      calls.push(`rename ${storedId} ${agentId} ${title}`)

      return title
    }),
    openAgentChat: vi.fn(async (agentId: string) => {
      calls.push(`open ${agentId}`)
    }),
    newWorkspace: vi.fn(() => {
      calls.push('new workspace')
    }),
    ...over
  }
}

describe('startAfresh', () => {
  it("renames an Agent's own chat, then opens the Agent's chat, which is made anew in its own folder", async () => {
    const d = deps()
    await startAfresh(FRANK_CHAT, d)

    expect(d.calls).toEqual(['rename c-frank frank Earlier conversation with Frank', 'open frank'])
  })

  it('opens the New Workspace dialog for a Workspace\'s Session, and renames nothing', async () => {
    const d = deps()
    await startAfresh(LANDING, d)

    expect(d.calls).toEqual(['new workspace'])
  })

  it("only opens the Agent's chat for another old chat of the Agent's, or once its own chat was renamed", async () => {
    const d = deps({ workspaces: [] })
    await startAfresh(OLD, d)

    expect(d.calls).toEqual(['open frank'])
  })

  it('takes the next number when the title is taken (the engine keeps titles unique), as the engine numbers its own', async () => {
    const taken = new Set(['Earlier conversation with Frank', 'Earlier conversation with Frank #2'])

    const d = deps({
      rename: vi.fn(async (_storedId: string, _agentId: string, title: string) => {
        if (taken.has(title)) {
          throw new Error(`Title '${title}' is already in use`)
        }

        return title
      })
    })

    await startAfresh(FRANK_CHAT, d)

    expect(vi.mocked(d.rename).mock.calls.map(call => call[2])).toEqual([
      'Earlier conversation with Frank',
      'Earlier conversation with Frank #2',
      'Earlier conversation with Frank #3'
    ])
    expect(d.calls).toEqual(['open frank'])
  })

  it('makes nothing when no rename is taken: the old chat stays the Agent\'s, and the press says so', async () => {
    const d = deps({
      rename: vi.fn(async () => {
        throw new Error('refused')
      })
    })

    await expect(startAfresh(FRANK_CHAT, d)).rejects.toThrow()
    expect(vi.mocked(d.rename)).toHaveBeenCalledTimes(9)
    expect(d.openAgentChat).not.toHaveBeenCalled()
  })

  it("says so when the Agent's new chat does not open; a press again only opens it", async () => {
    const d = deps({
      openAgentChat: vi.fn(async () => {
        throw new Error('did not open')
      })
    })

    await expect(startAfresh(FRANK_CHAT, d)).rejects.toThrow()
    expect(d.rename).toHaveBeenCalledTimes(1)
  })

  it('does nothing while the conversation on screen is not known', async () => {
    const d = deps()
    await expect(startAfresh(null, d)).rejects.toThrow()
    expect(d.calls).toEqual([])
  })

  it("opens the Agent's chat for a chat with no profile: the Chief of Staff's", async () => {
    const d = deps({ workspaces: [] })
    await startAfresh({ id: 'c-chief', cwd: 'C:\\Users\\WD' }, d)
    expect(d.calls).toEqual(['open default'])
  })
})
