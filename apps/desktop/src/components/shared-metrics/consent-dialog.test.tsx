import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { en } from '@/i18n/en'
import { $desktopOnboarding } from '@/store/onboarding'
import { markOnboardingDecided } from '@/store/onboarding-presence'
import {
  $sharedMetricsConsent,
  $sharedMetricsDetailsOpen,
  type SharedMetricsConsent,
  sharedMetricsOfferPending
} from '@/store/shared-metrics'

import { SharedMetricsConsentDialog } from './consent-dialog'

// Onboarding's due check answered "not due": first-run surfaces are free to show.
markOnboardingDecided()

const copy = en.sharedMetrics

function backend(initial: SharedMetricsConsent) {
  const calls: { method: string; params?: Record<string, unknown> }[] = []
  let stored = initial

  const requestGateway = async <T,>(method: string, params?: Record<string, unknown>): Promise<T> => {
    calls.push({ method, params })

    if (method === 'shared_metrics.set') {
      const enabled = params?.enabled === true
      stored = { enabled, send: enabled && params?.send === true, decided: true }
    }

    return stored as T
  }

  return { calls, requestGateway }
}

const initialOnboarding = $desktopOnboarding.get()

beforeEach(() => {
  $desktopOnboarding.set({ ...initialOnboarding, configured: true })
})

afterEach(() => {
  cleanup()
  $desktopOnboarding.set(initialOnboarding)
  $sharedMetricsConsent.set(null)
  $sharedMetricsDetailsOpen.set(false)
})

// JOYBOT: brief 275, slice 2, the Owner's yes of 30 November 2026. The window no longer reads the engine maker's
// shared-metrics consent (store/shared-metrics.ts readSharedMetricsConsent), so the offer never shows and its answer
// (`shared_metrics.set`, refused by main's relay) is never sent. The engine's tests of the offer are replaced by this.
describe('SharedMetricsConsentDialog', () => {
  it('in Joyfillia, asks the engine nothing and offers nothing, whatever the profile answered', async () => {
    const undecided = backend({ enabled: false, send: false, decided: false })

    render(<SharedMetricsConsentDialog enabled profile="havoc" requestGateway={undecided.requestGateway} />)
    $sharedMetricsDetailsOpen.set(true)
    await new Promise(resolve => setTimeout(resolve, 50))

    expect(undecided.calls).toEqual([])
    expect(sharedMetricsOfferPending($sharedMetricsConsent.get())).toBe(false)
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(screen.queryByRole('button', { name: copy.share })).toBeNull()
  })
})
