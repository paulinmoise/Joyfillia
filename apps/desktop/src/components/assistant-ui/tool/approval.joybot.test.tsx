// JOYBOT: one answer per send, given only in Joyfillia's own window (brief 282, slice 5b). The card in the conversation
// shows what is asked and where it is answered.
import { AssistantRuntimeProvider, type ThreadMessage, useExternalStoreRuntime } from '@assistant-ui/react'
import { act, cleanup, fireEvent, render as renderUi, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import type { HermesGateway } from '@/hermes'
import { releaseApprovalKey } from '@/lib/keybinds/approval-keys'
import { $gateway } from '@/store/gateway'
import { clearAllPrompts, setApprovalRequest } from '@/store/prompts'
import { rememberServerRequest, resetServerRequestsForTests } from '@/store/server-requests'
import { $activeSessionId } from '@/store/session'
import { stubMenuDomApis, stubResizeObserver } from '@/test/jsdom'

import { PendingApprovalStack } from './approval'

const SEND = 'JoyBot: sending outside\nEmail to anna@example.com\nSubject: Quote for 40 boxes\nDear Anna, ...'

function Runtime({ children }: { children: ReactNode }) {
  const runtime = useExternalStoreRuntime<ThreadMessage>({ messages: [], isRunning: false, onNew: async () => {} })

  return <AssistantRuntimeProvider runtime={runtime}>{children}</AssistantRuntimeProvider>
}

function show(request: { command: string; description: string; choices?: string[] }) {
  $activeSessionId.set('sess-1')
  setApprovalRequest({ sessionId: 'sess-1', ...request })

  return renderUi(
    <Runtime>
      <PendingApprovalStack />
    </Runtime>
  )
}

beforeAll(() => {
  stubMenuDomApis()
  stubResizeObserver()
})

beforeEach(() => {
  resetServerRequestsForTests()
})

afterEach(() => {
  cleanup()
  releaseApprovalKey()
  clearAllPrompts()
  resetServerRequestsForTests()
  $activeSessionId.set(null)
  $gateway.set(null)
})

// JOYBOT: brief 282, slice 5b. Every card, JoyBot's or the engine's own, is answered only in Joyfillia's own window.
// Before, a JoyBot card offered Approve and Decline and the engine's own Run and Reject; those tests are replaced by
// the ones below, and "answers once or deny when the Owner presses the matching button" by the last one.
function asksInOwnWindow() {
  expect(screen.getByText('Joyfillia asks you in its own window.')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Show the question' })).toBeTruthy()
  expect(screen.queryByRole('button', { name: /Approve|Decline|Run|Reject|Allow/ })).toBeNull()
  expect(screen.queryByRole('button', { name: /More approval options/ })).toBeNull()
  expect(screen.queryByText(/Always allow/)).toBeNull()
  expect(screen.queryByText(/Allow this session/)).toBeNull()
}

describe("the approval card for JoyBot's requests", () => {
  it('sends the Owner to Joyfillia\'s own window for a JoyBot request', () => {
    show({ command: '<terminal> (plugin approval rule)', description: SEND, choices: ['once', 'deny', 'session', 'always'] })

    asksInOwnWindow()
  })

  it('does the same for a change outside a Workspace\'s folder', () => {
    show({
      command: '<write_file> (plugin approval rule)',
      description: "JoyBot: outside the Workspace's folder\nChange C:\\notes.txt\nRequest 4",
      choices: ['once', 'deny', 'session', 'always']
    })

    asksInOwnWindow()
  })

  // JOYBOT: brief 140. A plugin's action that reaches nothing and an Agent's publish have their own first lines.
  it.each([
    ['a plugin\'s action', "JoyBot: a plugin's action\nThe plugin card-box: add_card\nWorkspace: Zz check\nInput: {}\nRequest 42", '<plugin_use> (plugin approval rule)'],
    ['a publish', 'JoyBot: publishing a copy\nPublish a copy to a link anyone can open\nSubject: Notes\nA copy of 1 file or folder from Zz check: notes.txt.\nRequest 44', '<publish_copy> (plugin approval rule)']
  ])('does the same for %s', (_kind, description, command) => {
    show({ command, description, choices: ['once', 'deny', 'session', 'always'] })

    asksInOwnWindow()
  })

  it('shows who it goes to and what it says', () => {
    show({ command: '<terminal> (plugin approval rule)', description: SEND })

    expect(screen.getByText(/Email to anna@example.com/)).toBeTruthy()
    expect(screen.getByText(/Subject: Quote for 40 boxes/)).toBeTruthy()
  })

  it.each([
    ["Hermes's own requests", { command: 'chmod -R 777 /tmp/x', description: 'dangerous command' }],
    ['another add-on that asks through the same gate', { command: '<terminal> (plugin approval rule)', description: 'Plugin requires approval for terminal: run\npwd' }],
    ['a command that merely quotes the marker', { command: 'echo "JoyBot: sending outside"', description: 'JoyBot: sending outside' }]
  ])('does the same for %s', (_kind, request) => {
    show(request)

    asksInOwnWindow()
  })

  it('answers nothing when the Owner presses Show the question, by either road', async () => {
    const respond = vi.fn()
    const request = vi.fn().mockResolvedValue({ resolved: true })
    const showApprovalQuestion = vi.fn(async () => 'shown' as const)

    window.hermesDesktop = { ...(window.hermesDesktop ?? {}), showApprovalQuestion } as typeof window.hermesDesktop
    $gateway.set({ request } as unknown as HermesGateway)
    rememberServerRequest({ fail: vi.fn(), id: 'srq-1', method: 'approval', params: {}, respond })

    try {
      show({ command: '<terminal> (plugin approval rule)', description: SEND })
      await act(async () => {
        fireEvent.click(screen.getByRole('button', { name: 'Show the question' }))
      })

      expect(showApprovalQuestion).toHaveBeenCalledExactlyOnceWith()
      expect(respond).not.toHaveBeenCalled()
      expect(request).not.toHaveBeenCalled()
    } finally {
      delete (window.hermesDesktop as { showApprovalQuestion?: unknown }).showApprovalQuestion
    }
  })
})
