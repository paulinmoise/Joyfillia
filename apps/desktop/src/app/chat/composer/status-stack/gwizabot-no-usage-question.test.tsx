// GWIZABOT: GwizaBot answers Hermes's usage-statistics question with "no" for the Owner and never
// asks it (Plan 4, decision 6). Hermes drops a stored "no" whenever its settings are saved, and
// would then ask again above the message box.
import { cleanup, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'

import { en } from '@/i18n/en'
import { markOnboardingDecided } from '@/store/onboarding-presence'
import { $sharedMetricsConsent } from '@/store/shared-metrics'

import { ComposerStatusStack } from './index'

describe('the usage-statistics question above the message box', () => {
  beforeAll(() => {
    vi.stubGlobal(
      'ResizeObserver',
      class {
        disconnect() {}
        observe() {}
      }
    )
    markOnboardingDecided()
  })

  afterEach(() => {
    cleanup()
    $sharedMetricsConsent.set(null)
  })

  it.each([
    ['was never answered', { enabled: false, send: false, decided: false }],
    ['is to be asked again', { enabled: false, send: false, decided: false, reask: true }]
  ])('is not put to the Owner when the engine says it %s', (_name, consent) => {
    $sharedMetricsConsent.set(consent)

    render(
      <MemoryRouter>
        <ComposerStatusStack queue={null} sessionId="session-1" />
      </MemoryRouter>
    )

    expect(screen.queryByText(en.sharedMetrics.stripChoices.share)).toBeNull()
    expect(screen.queryByText(en.sharedMetrics.stripChoices.off)).toBeNull()
  })
})
