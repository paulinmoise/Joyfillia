import { describe, expect, it, vi } from 'vitest'

import { reportStartupLatency } from './report-startup-latency'

// JOYBOT: brief 275, slice 2, the Owner's yes of 30 November 2026. The start-up time was a number for the engine
// maker's shared metrics, not for the person; the window no longer sends it, and main's relay refuses it.
describe('reportStartupLatency', () => {
  it('never sends the start-up time to the engine, even on the launch that has one', async () => {
    const claimStartupLatency = vi.fn().mockResolvedValue(1234)
    const request = vi.fn().mockResolvedValue({})

    await reportStartupLatency({ claimStartupLatency }, request)
    await reportStartupLatency({}, request)
    await reportStartupLatency(undefined, request)

    expect(request).not.toHaveBeenCalled()
  })
})
