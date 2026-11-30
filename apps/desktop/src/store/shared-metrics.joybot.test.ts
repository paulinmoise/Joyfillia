import { describe, expect, it, vi } from 'vitest'

import { readSharedMetricsConsent } from './shared-metrics'

// JOYBOT: brief 275, slice 2, the Owner's yes of 30 November 2026. The consent read was for the engine maker's shared
// metrics, not for the person. The window no longer sends it, and main's relay refuses it. "Could not say" (null) is
// what every caller already reads as "do not ask, do not send": no offer, no toggle, the metrics gate stays shut.
describe('readSharedMetricsConsent in Joyfillia', () => {
  it('asks the engine nothing and answers that it cannot say', async () => {
    const request = vi.fn().mockResolvedValue({ enabled: true, send: true, decided: true })

    await expect(readSharedMetricsConsent(request)).resolves.toBeNull()
    expect(request).not.toHaveBeenCalled()
  })
})
