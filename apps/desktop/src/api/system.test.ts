import { afterEach, describe, expect, it, vi } from 'vitest'

import { JOYBOT_SENDS_DIAGNOSTICS } from '@/store/send-diagnostics'

import type * as client from './client'
import { hermesApi } from './client'
import { runDebugShare } from './system'

vi.mock('./client', async importOriginal => ({
  ...(await importOriginal<typeof client>()),
  hermesApi: vi.fn(() => Promise.resolve({ urls: { report: 'https://paste.example/x' } }))
}))

afterEach(() => vi.mocked(hermesApi).mockClear())

// JOYBOT: POST /api/ops/debug-share uploads a report and a data folder's logs and settings to the
// engine's paste service. It is switched off with "send diagnostics" (brief 241).
describe('runDebugShare while send diagnostics is off', () => {
  it('is off', () => {
    expect(JOYBOT_SENDS_DIAGNOSTICS).toBe(false)
  })

  it('rejects and never calls the engine', async () => {
    await expect(runDebugShare()).rejects.toThrow('Debug share is switched off')
    expect(vi.mocked(hermesApi)).not.toHaveBeenCalled()
  })
})
