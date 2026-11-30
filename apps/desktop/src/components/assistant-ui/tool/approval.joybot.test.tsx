// JOYBOT: one answer per send. A request to send something outside the Company is never
// allowed "for this session" or "always"; Hermes's own requests keep all their choices.
import { AssistantRuntimeProvider, type ThreadMessage, useExternalStoreRuntime } from '@assistant-ui/react'
import { cleanup, fireEvent, render as renderUi, screen, waitFor } from '@testing-library/react'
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

describe("the approval card for JoyBot's requests", () => {
  it('offers only Approve and Decline for a JoyBot request', () => {
    show({ command: '<terminal> (plugin approval rule)', description: SEND, choices: ['once', 'deny', 'session', 'always'] })

    expect(screen.getByRole('button', { name: /Approve/ })).toBeTruthy()
    expect(screen.getByRole('button', { name: /Decline/ })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /More approval options/ })).toBeNull()
    expect(screen.queryByText(/Always allow/)).toBeNull()
    expect(screen.queryByText(/Allow this session/)).toBeNull()
    expect(screen.queryByRole('button', { name: /^Run/ })).toBeNull()
  })

  it('offers only Approve and Decline for a change outside a Workspace\'s folder', () => {
    show({
      command: '<write_file> (plugin approval rule)',
      description: "JoyBot: outside the Workspace's folder\nChange C:\\notes.txt\nRequest 4",
      choices: ['once', 'deny', 'session', 'always']
    })

    expect(screen.getByRole('button', { name: /Approve/ })).toBeTruthy()
    expect(screen.getByRole('button', { name: /Decline/ })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /More approval options/ })).toBeNull()
  })

  // JOYBOT: brief 140. A plugin's action that reaches nothing and an Agent's publish have their own first lines.
  it.each([
    ['a plugin\'s action', "JoyBot: a plugin's action\nThe plugin card-box: add_card\nWorkspace: Zz check\nInput: {}\nRequest 42", '<plugin_use> (plugin approval rule)'],
    ['a publish', 'JoyBot: publishing a copy\nPublish a copy to a link anyone can open\nSubject: Notes\nA copy of 1 file or folder from Zz check: notes.txt.\nRequest 44', '<publish_copy> (plugin approval rule)']
  ])('offers only Approve and Decline for %s', (_kind, description, command) => {
    show({ command, description, choices: ['once', 'deny', 'session', 'always'] })

    expect(screen.getByRole('button', { name: /Approve/ })).toBeTruthy()
    expect(screen.getByRole('button', { name: /Decline/ })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /More approval options/ })).toBeNull()
  })

  it('shows who it goes to and what it says', () => {
    show({ command: '<terminal> (plugin approval rule)', description: SEND })

    expect(screen.getByText(/Email to anna@example.com/)).toBeTruthy()
    expect(screen.getByText(/Subject: Quote for 40 boxes/)).toBeTruthy()
  })

  it.each([
    ['once', /Approve/],
    ['deny', /Decline/]
  ])('answers "%s" when the Owner presses the matching button', async (choice, button) => {
    const respond = vi.fn()

    $gateway.set({ request: vi.fn().mockResolvedValue({ resolved: true }) } as unknown as HermesGateway)
    rememberServerRequest({ fail: vi.fn(), id: 'srq-1', method: 'approval', params: {}, respond })
    $activeSessionId.set('sess-1')
    setApprovalRequest({
      command: '<terminal> (plugin approval rule)',
      description: SEND,
      requestId: 'apr-1',
      serverRequestId: 'srq-1',
      sessionId: 'sess-1'
    })
    renderUi(
      <Runtime>
        <PendingApprovalStack />
      </Runtime>
    )

    fireEvent.click(screen.getByRole('button', { name: button }))

    await waitFor(() => expect(respond).toHaveBeenCalledWith({ choice }))
  })

  // JOYBOT: brief 275, slice 2. Main's relay passes once or deny only, so the engine's own requests lose "Always allow"
  // and "Allow this session" too (the Owner's ruling on decision 19); they keep Run and Reject.
  it("offers Run and Reject, and no choice main's relay refuses, for Hermes's own requests", () => {
    show({ command: 'chmod -R 777 /tmp/x', description: 'dangerous command' })

    expect(screen.getByRole('button', { name: /Run/ })).toBeTruthy()
    expect(screen.getByRole('button', { name: /Reject/ })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /More approval options/ })).toBeNull()
    expect(screen.queryByText(/Always allow/)).toBeNull()
  })

  it('offers Run and Reject for another add-on that asks through the same gate', () => {
    show({ command: '<terminal> (plugin approval rule)', description: 'Plugin requires approval for terminal: run\npwd' })

    expect(screen.getByRole('button', { name: /Run/ })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /Approve/ })).toBeNull()
    expect(screen.queryByRole('button', { name: /More approval options/ })).toBeNull()
  })

  it('does not mistake a command that merely quotes the marker for a JoyBot request', () => {
    show({ command: 'echo "JoyBot: sending outside"', description: 'JoyBot: sending outside' })

    expect(screen.getByRole('button', { name: /Run/ })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /Approve/ })).toBeNull()
  })
})
