// JOYBOT: brief 275, part B, by hand (5 December 2026). An Agent's own chat is hidden, never in `host.state.sessions`;
// Joyfillia reads its folder from the engine's stored record, by its stored id, in the Agent's profile. Read only.
import { describe, expect, it, vi } from 'vitest'

const api = vi.hoisted(() => ({
  getSession: vi.fn(async (id: string) => ({ id, cwd: 'C:\\Users\\WD', hidden: true })),
  setSessionArchived: vi.fn(async (_id: string, _archived: boolean, _profile?: null | string) => ({ ok: true }))
}))

vi.mock('@/api/sessions', async importOriginal => ({
  ...((await importOriginal()) as Record<string, unknown>),
  getSession: api.getSession,
  setSessionArchived: api.setSessionArchived
}))

import { host } from '@/sdk'
import { _resetSessionOwnerHintsForTests, setSessionOwnerHint } from '@/store/session'

describe('host.sessionRecord', () => {
  it("reads one stored chat's record by its id, in the profile named", async () => {
    expect(await host.sessionRecord('local-5a922a', 'frank')).toEqual({ id: 'local-5a922a', cwd: 'C:\\Users\\WD', hidden: true })
    expect(api.getSession).toHaveBeenLastCalledWith('local-5a922a', 'frank')
  })

  // The walk of 5 December 2026: Frank's archived chat is no longer his in the roster, so Joyfillia names no profile.
  // Read in the active profile, it is not found (it is in Frank's), and the sidebar could not judge it read only. The
  // app's own record of who owns a chat it opened (the owner hint `openSession` keeps for a hidden chat) names Frank.
  it("reads it in the profile the app knows owns it when none is named, and in the active one when none is known", async () => {
    _resetSessionOwnerHintsForTests()
    setSessionOwnerHint('local-5a922a', { connectionId: 'local', mode: 'local', profile: 'frank' })
    await host.sessionRecord('local-5a922a', null)
    expect(api.getSession).toHaveBeenLastCalledWith('local-5a922a', expect.objectContaining({ profile: 'frank' }))

    await host.sessionRecord('local-other', null)
    expect(api.getSession).toHaveBeenLastCalledWith('local-other', undefined)
    _resetSessionOwnerHintsForTests()
  })
})

// The orchestrator's ruling of 5 December 2026: the app's own archive names no profile and tells no failure (it shows
// its own message). Joyfillia's archives one chat in the profile named, and rejects when the engine refuses.
describe('host.archiveSessionIn', () => {
  it('archives one stored chat in the profile named, and rejects when the engine refuses', async () => {
    await host.archiveSessionIn('local-5a922a', 'frank')
    expect(api.setSessionArchived).toHaveBeenLastCalledWith('local-5a922a', true, 'frank')

    api.setSessionArchived.mockRejectedValueOnce(new Error('400: refused'))
    await expect(host.archiveSessionIn('local-5a922a', 'frank')).rejects.toThrow('refused')
  })
})
