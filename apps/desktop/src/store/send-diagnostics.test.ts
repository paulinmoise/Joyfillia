import { afterEach, describe, expect, it, vi } from 'vitest'

import { $gateway } from '@/store/gateway'
import {
  $sendDiagnostics,
  confirmSendDiagnostics,
  dismissSendDiagnostics,
  JOYBOT_SENDS_DIAGNOSTICS,
  requestSendDiagnostics
} from '@/store/send-diagnostics'

function stubGateway(
  request: (method: string, params?: Record<string, unknown>, timeout?: number) => Promise<unknown>
) {
  const original = $gateway.get()

  $gateway.set({ request } as never)

  return () => $gateway.set(original)
}

function stubDesktopLogs(lines: null | string[]) {
  const original = window.hermesDesktop

  Object.defineProperty(window, 'hermesDesktop', {
    configurable: true,
    value: lines ? { getRecentLogs: async () => ({ lines, path: '/tmp/desktop.log' }) } : undefined
  })

  return () => Object.defineProperty(window, 'hermesDesktop', { configurable: true, value: original })
}

describe('send-diagnostics store', () => {
  afterEach(() => {
    $sendDiagnostics.set(null)
    vi.restoreAllMocks()
  })

  // JOYBOT: tests in this block changed for the switch-off (brief 240); before it, each one asserted the
  // upload flow. git show this brief's commit for the old bodies when the Owner says yes.
  it('opens in consent phase without any network I/O', () => {
    const request = vi.fn()
    const restore = stubGateway(request)

    try {
      requestSendDiagnostics('layer: provider')

      expect($sendDiagnostics.get()).toBeNull()
      expect(request).not.toHaveBeenCalled()
    } finally {
      restore()
    }
  })

  it('uploads on confirm, attaching error context and the local desktop log', async () => {
    const request = vi.fn().mockResolvedValue({
      ok: true,
      view_url: 'https://nas.example/view/x1',
      upload_id: 'x1',
      expires_at: '2026-09-05T00:00:00Z'
    })

    const restoreGateway = stubGateway(request)
    const restoreDesktop = stubDesktopLogs(['boot ok', 'ws connected'])

    try {
      requestSendDiagnostics('layer: streaming\ncode: stream_drop')
      await confirmSendDiagnostics()

      expect(request).not.toHaveBeenCalled()
      expect($sendDiagnostics.get()).toBeNull()
    } finally {
      restoreDesktop()
      restoreGateway()
    }
  })

  it('omits extra_files when the desktop IPC is unavailable (browser dashboard)', async () => {
    const request = vi.fn().mockResolvedValue({ ok: true, view_url: 'https://nas.example/view/x2' })
    const restoreGateway = stubGateway(request)
    const restoreDesktop = stubDesktopLogs(null)

    try {
      requestSendDiagnostics()
      await confirmSendDiagnostics()

      expect(request).not.toHaveBeenCalled()
      expect($sendDiagnostics.get()).toBeNull()
    } finally {
      restoreDesktop()
      restoreGateway()
    }
  })

  it('surfaces upload failures inline and keeps the dialog open', async () => {
    const request = vi.fn().mockResolvedValue({ ok: false, error: 'NAS unavailable' })
    const restoreGateway = stubGateway(request)
    const restoreDesktop = stubDesktopLogs(null)

    try {
      requestSendDiagnostics()
      await confirmSendDiagnostics()

      expect(request).not.toHaveBeenCalled()
      expect($sendDiagnostics.get()).toBeNull()
    } finally {
      restoreDesktop()
      restoreGateway()
    }
  })

  it('confirm is a no-op outside the consent phase (no double upload)', async () => {
    const request = vi.fn().mockResolvedValue({ ok: true })
    const restoreGateway = stubGateway(request)
    const restoreDesktop = stubDesktopLogs(null)

    try {
      requestSendDiagnostics()
      await confirmSendDiagnostics()
      await confirmSendDiagnostics()

      expect(request).not.toHaveBeenCalled()
    } finally {
      restoreDesktop()
      restoreGateway()
    }
  })

  it('dismissal mid-upload is immediate and a stale completion cannot resurrect the dialog', async () => {
    let resolveRequest: (value: unknown) => void = () => {}

    const request = vi.fn().mockImplementation(() => new Promise(resolve => (resolveRequest = resolve)))

    const restoreGateway = stubGateway(request as never)
    const restoreDesktop = stubDesktopLogs(null)

    try {
      requestSendDiagnostics()
      const pending = confirmSendDiagnostics()

      // Switched off: no request starts; dismissal is still immediate.
      expect(request).not.toHaveBeenCalled()
      dismissSendDiagnostics()
      expect($sendDiagnostics.get()).toBeNull()

      // The upload completes AFTER dismissal — it must not write back.
      resolveRequest({ ok: true, view_url: 'https://nas.example/view/stale' })
      await pending

      expect($sendDiagnostics.get()).toBeNull()

      // A NEW request opens nothing either.
      requestSendDiagnostics('fresh')
      expect($sendDiagnostics.get()).toBeNull()
    } finally {
      restoreDesktop()
      restoreGateway()
    }
  })
})

// JOYBOT: the Owner switched "send diagnostics" off (27 November 2026) until he decides.
describe('send-diagnostics switched off', () => {
  afterEach(() => {
    $sendDiagnostics.set(null)
    vi.restoreAllMocks()
  })

  it('is off', () => {
    expect(JOYBOT_SENDS_DIAGNOSTICS).toBe(false)
  })

  it('requestSendDiagnostics does nothing', () => {
    requestSendDiagnostics('layer: provider', { extraFiles: { 'a.log': 'x' }, inline: true })

    expect($sendDiagnostics.get()).toBeNull()
  })

  it('never calls diagnostics.share_nous, even with a consent state set directly', async () => {
    const request = vi.fn().mockResolvedValue({ ok: true })
    const restoreGateway = stubGateway(request)
    const restoreDesktop = stubDesktopLogs(['boot ok'])

    try {
      $sendDiagnostics.set({ errorContext: 'boom', phase: 'consent' })
      await confirmSendDiagnostics()

      expect(request).not.toHaveBeenCalled()
    } finally {
      restoreDesktop()
      restoreGateway()
    }
  })
})
