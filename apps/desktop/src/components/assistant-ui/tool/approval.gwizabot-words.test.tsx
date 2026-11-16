// GWIZABOT: the two words on the card for a send are GwizaBot's own, kept with the rest of its
// wording (src/plugins/gwizabot/i18n), not written into this Hermes file.
import { AssistantRuntimeProvider, type ThreadMessage, useExternalStoreRuntime } from '@assistant-ui/react'
import { cleanup, render as renderUi, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeAll, expect, it, vi } from 'vitest'

import { releaseApprovalKey } from '@/lib/keybinds/approval-keys'
import { clearAllPrompts, setApprovalRequest } from '@/store/prompts'
import { $activeSessionId } from '@/store/session'
import { stubMenuDomApis, stubResizeObserver } from '@/test/jsdom'

import { PendingApprovalStack } from './approval'

vi.mock('@/plugins/gwizabot/i18n', () => ({
  t: { approvals: { detail: { approve: 'Yes, send it', decline: 'No, keep it here' } } }
}))

function Runtime({ children }: { children: ReactNode }) {
  const runtime = useExternalStoreRuntime<ThreadMessage>({ messages: [], isRunning: false, onNew: async () => {} })

  return <AssistantRuntimeProvider runtime={runtime}>{children}</AssistantRuntimeProvider>
}

beforeAll(() => {
  stubMenuDomApis()
  stubResizeObserver()
})

afterEach(() => {
  cleanup()
  releaseApprovalKey()
  clearAllPrompts()
  $activeSessionId.set(null)
})

it("takes the card's two words for a send from GwizaBot's own wording", () => {
  $activeSessionId.set('sess-1')
  setApprovalRequest({
    sessionId: 'sess-1',
    command: '<terminal> (plugin approval rule)',
    description: 'GwizaBot: sending outside\nEmail to anna@example.com\nRequest 3'
  })

  renderUi(
    <Runtime>
      <PendingApprovalStack />
    </Runtime>
  )

  expect(screen.getByRole('button', { name: /Yes, send it/ })).toBeTruthy()
  expect(screen.getByRole('button', { name: /No, keep it here/ })).toBeTruthy()
})
