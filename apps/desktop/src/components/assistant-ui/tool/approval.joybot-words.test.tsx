// JOYBOT: the words on an Approval card are JoyBot's own, kept with the rest of its wording (src/plugins/joybot/i18n),
// not written into this Hermes file. Brief 282, slice 5b: before, the two words were the send's Approve and Decline;
// now they are the line and the button that send the Owner to Joyfillia's own window.
import { AssistantRuntimeProvider, type ThreadMessage, useExternalStoreRuntime } from '@assistant-ui/react'
import { cleanup, render as renderUi, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeAll, expect, it, vi } from 'vitest'

import { releaseApprovalKey } from '@/lib/keybinds/approval-keys'
import { clearAllPrompts, setApprovalRequest } from '@/store/prompts'
import { $activeSessionId } from '@/store/session'
import { stubMenuDomApis, stubResizeObserver } from '@/test/jsdom'

import { PendingApprovalStack } from './approval'

vi.mock('@/plugins/joybot/i18n', () => ({
  t: { approvals: { ownWindow: { asks: 'Asked over there.', notThere: 'Not over there.', show: 'Go there' } } }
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

it("takes the card's words from JoyBot's own wording", () => {
  $activeSessionId.set('sess-1')
  setApprovalRequest({
    sessionId: 'sess-1',
    command: '<terminal> (plugin approval rule)',
    description: 'JoyBot: sending outside\nEmail to anna@example.com\nRequest 3'
  })

  renderUi(
    <Runtime>
      <PendingApprovalStack />
    </Runtime>
  )

  expect(screen.getByText('Asked over there.')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Go there' })).toBeTruthy()
})
