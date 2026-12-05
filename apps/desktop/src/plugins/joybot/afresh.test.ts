// Brief 275, part B, slice 4 (the Owner's rulings of 30 November 2026, and the orchestrator's of 5 December 2026): what
// "New Session" does in a conversation that can only be read. It starts from the conversation on screen as the sidebar
// judged it (onScreen.ts), never from the list of Sessions, which an Agent's own chat is not in. An Agent's own chat is
// archived (the engine's own retire: its name "Bot Chat" freed), renamed "Earlier conversation with {name}" if it can
// be, and the Agent goes on in a new chat of its own, in its own folder. A Workspace's Session opens the New Workspace
// dialog. Only the press starts it, and only for the one conversation the read-only rule covers.
import { describe, expect, it, vi } from 'vitest'

import { type AfreshDeps, startAfresh } from './afresh'

const HOME = 'C:\\Users\\WD'
// As the sidebar finds each on screen: an Agent's own chat by the engine's record, the others in the list.
const FRANK_CHAT = { id: 'c-frank', profile: 'frank', cwd: HOME }
const LANDING = { id: 's-landing', profile: 'teta', cwd: HOME }
const OLD = { id: 'c-old', profile: 'frank', cwd: HOME }

// The engine's answers over PATCH /api/sessions/{id} (hermes_state_titles.py:126 and :179; pinned on the engine's store
// by joybot-engine/tests/test_standing_chat_replaced.py).
const STANDING = new Error("400: {\"detail\":\"This is the bot's canonical Bot Chat — its name is its identity, and renaming it would orphan the conversation.\"}")
const taken = (title: string) => new Error(`400: {"detail":"Title '${title}' is already in use by session 1a2b"}`)

const staff = [
  { id: 'frank', name: 'Frank', chatSessionId: 'c-frank' },
  { id: 'teta', name: 'Teta', chatSessionId: null }
]

function deps(over: Partial<AfreshDeps> = {}, readOnly = 'c-frank'): AfreshDeps & { calls: string[] } {
  const calls: string[] = []

  return {
    calls,
    staff,
    workspaces: [{ folder: HOME }],
    readOnly,
    home: HOME,
    archive: vi.fn(async (storedId: string, agentId: string) => {
      calls.push(`archive ${storedId} ${agentId}`)
    }),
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
  it("archives an Agent's own chat in its profile, renames it, then opens the Agent's chat, made anew in its own folder", async () => {
    const d = deps()
    await startAfresh(FRANK_CHAT, d)

    expect(d.calls).toEqual(['archive c-frank frank', 'rename c-frank frank Earlier conversation with Frank', 'open frank'])
  })

  // The walk of 5 December 2026: the window stayed on the old chat. The roster still named the archived chat as Frank's
  // when the press opened his chat; the open is told which chat the press just retired.
  it("opens the Agent's chat told which chat the press just archived, so the roster's old pointer is not trusted", async () => {
    const d = deps()
    await startAfresh(FRANK_CHAT, d)

    expect(d.openAgentChat).toHaveBeenCalledWith('frank', 'c-frank')
  })

  it("never renames an Agent's chat before it is archived: the engine refuses that, whatever the title", async () => {
    const order: string[] = []

    const d = deps({
      archive: vi.fn(async () => { order.push('archive') }),
      rename: vi.fn(async (_s: string, _a: string, title: string) => { order.push('rename');

 return title })
    })

    await startAfresh(FRANK_CHAT, d)
    expect(order).toEqual(['archive', 'rename'])
  })

  it('opens the New Workspace dialog for a Workspace\'s Session, and archives and renames nothing', async () => {
    const d = deps({}, 's-landing')
    await startAfresh(LANDING, d)

    expect(d.calls).toEqual(['new workspace'])
  })

  it("only opens the Agent's chat for another old chat of the Agent's, or once its own chat was archived", async () => {
    const d = deps({ workspaces: [] }, 'c-old')
    await startAfresh(OLD, d)

    expect(d.calls).toEqual(['open frank'])
  })

  it('takes the next number only when the engine answers that the title is taken', async () => {
    const held = new Set(['Earlier conversation with Frank', 'Earlier conversation with Frank #2'])

    const d = deps({
      rename: vi.fn(async (_storedId: string, _agentId: string, title: string) => {
        if (held.has(title)) {
          throw taken(title)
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
    expect(d.calls).toEqual(['archive c-frank frank', 'open frank'])
  })

  it('tries no other title on any other refusal, and a failed rename never stops the press', async () => {
    for (const refusal of [STANDING, new Error('network down'), new Error('503: {"detail":"storage_unavailable"}')]) {
      const d = deps({ rename: vi.fn(async () => { throw refusal }) })
      await startAfresh(FRANK_CHAT, d)
      expect(d.rename).toHaveBeenCalledTimes(1)
      expect(d.calls).toEqual(['archive c-frank frank', 'open frank'])
    }
  })

  it('goes on unrenamed when every numbered title is taken', async () => {
    const d = deps({ rename: vi.fn(async (_s: string, _a: string, title: string) => { throw taken(title) }) })
    await startAfresh(FRANK_CHAT, d)
    expect(d.rename).toHaveBeenCalledTimes(9)
    expect(d.calls).toEqual(['archive c-frank frank', 'open frank'])
  })

  it('makes nothing when the archive fails: the chat stays the Agent\'s, and the press says so', async () => {
    const d = deps({ archive: vi.fn(async () => { throw new Error('refused') }) })

    await expect(startAfresh(FRANK_CHAT, d)).rejects.toThrow()
    expect(d.rename).not.toHaveBeenCalled()
    expect(d.openAgentChat).not.toHaveBeenCalled()
  })

  it("says so when the Agent's new chat does not open; a press again only opens it", async () => {
    const d = deps({ openAgentChat: vi.fn(async () => { throw new Error('did not open') }) })

    await expect(startAfresh(FRANK_CHAT, d)).rejects.toThrow()
    expect(d.archive).toHaveBeenCalledTimes(1)

    // The roster no longer names the archived chat as Frank's: a press again only opens his chat.
    const again = deps({ staff: [{ id: 'frank', name: 'Frank', chatSessionId: null }], workspaces: [] })
    await startAfresh(FRANK_CHAT, again)
    expect(again.calls).toEqual(['open frank'])
  })

  it('acts only on the conversation on screen that the read-only rule covers: nothing for any other', async () => {
    const cases: [typeof FRANK_CHAT | null, null | string, null | string][] = [
      [null, 'c-frank', HOME], // not known yet
      [FRANK_CHAT, null, HOME], // nothing is read only
      [FRANK_CHAT, 'c-other', HOME], // another conversation is the read-only one
      [{ ...FRANK_CHAT, cwd: `${HOME}\\Joyfillia\\Agents\\frank` }, 'c-frank', HOME], // not started in the home folder
      [FRANK_CHAT, 'c-frank', null] // the home folder not known
    ]

    for (const [conversation, readOnly, home] of cases) {
      const d = deps({ home }, readOnly as string)
      await expect(startAfresh(conversation, d)).rejects.toThrow()
      expect(d.calls).toEqual([])
    }
  })

  it("opens the Agent's chat for a chat with no profile: the Chief of Staff's", async () => {
    const d = deps({ workspaces: [] }, 'c-chief')
    await startAfresh({ id: 'c-chief', cwd: HOME }, d)
    expect(d.calls).toEqual(['open default'])
  })
})
