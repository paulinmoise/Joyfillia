// GWIZABOT: a Claude plan is not offered as an Agent's model, so the rows that lead to that
// sign-in are left out of what Hermes's own screens list.
import { afterEach, describe, expect, it, vi } from 'vitest'

import { listOAuthProviders } from './config'

const row = (id: string, flow: 'device_code' | 'external' | 'pkce') => ({
  id,
  flow,
  name: id,
  cli_command: '',
  docs_url: '',
  status: { logged_in: false }
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('the sign-in rows GwizaBot offers', () => {
  it('leaves out both Claude plan rows and keeps every other', async () => {
    const api = vi.fn(async () => ({
      providers: [row('nous', 'device_code'), row('openai-codex', 'device_code'), row('anthropic', 'external'), row('claude-code', 'external')]
    }))

    vi.stubGlobal('hermesDesktop', { api })

    const { providers } = await listOAuthProviders()

    expect(providers.map(provider => provider.id)).toEqual(['nous', 'openai-codex'])
  })

  it('leaves them out whatever way they would sign in', async () => {
    vi.stubGlobal('hermesDesktop', { api: vi.fn(async () => ({ providers: [row('anthropic', 'pkce'), row('xai-oauth', 'pkce')] })) })

    expect((await listOAuthProviders()).providers.map(provider => provider.id)).toEqual(['xai-oauth'])
  })

  it('passes on an answer that lists nothing', async () => {
    vi.stubGlobal('hermesDesktop', { api: vi.fn(async () => ({})) })

    expect((await listOAuthProviders()).providers).toEqual([])
  })
})
