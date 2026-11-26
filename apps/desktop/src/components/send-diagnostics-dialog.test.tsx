import { act, cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, it } from 'vitest'

import { I18nProvider } from '@/i18n/context'
import { en } from '@/i18n/en'
import { $sendDiagnostics } from '@/store/send-diagnostics'

import { SendDiagnosticsHost } from './send-diagnostics-dialog'

afterEach(() => {
  cleanup()
  $sendDiagnostics.set(null)
})

// JOYBOT: "send diagnostics" is switched off (the Owner, 27 November 2026): the dialog never opens.
it('the dialog cannot open while send diagnostics is off', async () => {
  $sendDiagnostics.set({ errorContext: 'boom', phase: 'consent' })

  await act(async () => {
    render(
      <I18nProvider configClient={null} initialLocale="en">
        <SendDiagnosticsHost />
      </I18nProvider>
    )
  })

  expect(screen.queryByText(en.sendDiagnostics.title)).toBeNull()
  expect(screen.queryByRole('button', { name: en.sendDiagnostics.upload })).toBeNull()
})
