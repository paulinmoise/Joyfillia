// JOYBOT: brief 275, part B, by hand (5 December 2026). An Agent's own chat is hidden, never in `host.state.sessions`;
// Joyfillia reads its folder from the engine's stored record, by its stored id, in the Agent's profile. Read only.
import { describe, expect, it, vi } from 'vitest'

const api = vi.hoisted(() => ({ getSession: vi.fn(async (id: string) => ({ id, cwd: 'C:\\Users\\WD', hidden: true })) }))

vi.mock('@/api/sessions', async importOriginal => ({ ...((await importOriginal()) as Record<string, unknown>), getSession: api.getSession }))

import { host } from '@/sdk'

describe('host.sessionRecord', () => {
  it("reads one stored chat's record by its id, in the profile named; the active profile when none is", async () => {
    expect(await host.sessionRecord('local-5a922a', 'frank')).toEqual({ id: 'local-5a922a', cwd: 'C:\\Users\\WD', hidden: true })
    expect(api.getSession).toHaveBeenLastCalledWith('local-5a922a', 'frank')
    await host.sessionRecord('local-5a922a', null)
    expect(api.getSession).toHaveBeenLastCalledWith('local-5a922a', undefined)
  })
})
