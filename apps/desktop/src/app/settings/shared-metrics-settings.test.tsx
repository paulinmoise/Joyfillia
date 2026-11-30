// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type * as GatewayStore from '@/store/gateway'
import type { SharedMetricsConsent } from '@/store/shared-metrics'

const requestGatewayForAgent = vi.fn()

// The real gateway store, with only the per-agent request routed to the fake backend below.
vi.mock('@/store/gateway', async importOriginal => ({
  ...(await importOriginal<typeof GatewayStore>()),
  requestGatewayForAgent: (...args: unknown[]) => requestGatewayForAgent(...args)
}))
vi.mock('@/store/desktop-metrics', () => ({ recordOnboarding: vi.fn(), setDesktopMetricsGate: vi.fn() }))

const { en } = await import('@/i18n/en')
const { SharedMetricsSettings } = await import('./shared-metrics-settings')

const copy = en.sharedMetrics

function backend(initial: SharedMetricsConsent) {
  let stored = initial

  requestGatewayForAgent.mockImplementation(
    async (_connection: unknown, _profile: unknown, method: string, params: Record<string, unknown> = {}) => {
      if (method === 'shared_metrics.set') {
        const enabled = params.enabled === true
        stored = { enabled, send: enabled && params.send === true, decided: true }
      }

      return stored
    }
  )
}

const setCalls = () =>
  requestGatewayForAgent.mock.calls
    .filter(call => call[2] === 'shared_metrics.set')
    .map(call => ({ enabled: call[3].enabled, send: call[3].send }))

afterEach(() => {
  cleanup()
  requestGatewayForAgent.mockReset()
})

// JOYBOT: brief 275, slice 2, the Owner's yes of 30 November 2026. Joyfillia does not draw this toggle
// (config-settings.tsx), and the consent read it starts sends nothing (store/shared-metrics.ts). The engine's tests of
// the switch are replaced by this: drawn anyway, it asks the engine nothing and cannot be switched.
describe('SharedMetricsSettings', () => {
  it('in Joyfillia, asks the engine nothing and stays off and disabled', async () => {
    backend({ enabled: true, send: true, decided: true })

    render(<SharedMetricsSettings />)

    const share = await screen.findByRole('switch', { name: copy.sendLabel })
    await waitFor(() => expect(share.getAttribute('aria-checked')).toBe('false'))
    expect(share.hasAttribute('disabled')).toBe(true)
    fireEvent.click(share)
    expect(requestGatewayForAgent).not.toHaveBeenCalled()
    expect(setCalls()).toEqual([])
  })
})
