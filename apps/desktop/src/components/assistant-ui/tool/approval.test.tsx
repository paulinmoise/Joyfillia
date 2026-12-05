import { AssistantRuntimeProvider, type ThreadMessage, useExternalStoreRuntime } from '@assistant-ui/react'
import { act, cleanup, fireEvent, render as renderUi, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import type { HermesGateway } from '@/hermes'
import { handleApprovalKey, releaseApprovalKey } from '@/lib/keybinds/approval-keys'
import { $gateway } from '@/store/gateway'
import {
  $approvalRequest,
  clearAllPrompts,
  sessionApprovalRequests,
  setApprovalRequest
} from '@/store/prompts'
import { hasOpenServerRequest, rememberServerRequest, resetServerRequestsForTests } from '@/store/server-requests'
import { $activeSessionId } from '@/store/session'
import { stubMenuDomApis, stubResizeObserver } from '@/test/jsdom'

import { PendingApprovalStack } from './approval'

function Runtime({ children }: { children: ReactNode }) {
  const runtime = useExternalStoreRuntime<ThreadMessage>({ messages: [], isRunning: false, onNew: async () => {} })

  return <AssistantRuntimeProvider runtime={runtime}>{children}</AssistantRuntimeProvider>
}

function render(children: ReactNode) {
  return renderUi(<Runtime>{children}</Runtime>)
}

beforeAll(() => {
  stubMenuDomApis()
  stubResizeObserver()
})

function setRequest(
  command = 'rm -rf /tmp/x',
  allowPermanent?: boolean,
  extra: { choices?: string[]; requestId?: string; serverRequestId?: string; smartDenied?: boolean } = {}
) {
  $activeSessionId.set('sess-1')
  setApprovalRequest({ allowPermanent, command, description: 'dangerous command', sessionId: 'sess-1', ...extra })
}

/** A live `approval` server request the card answers synchronously. */
function liveApproval(id = 'srq-approval') {
  const respond = vi.fn()
  rememberServerRequest({ fail: vi.fn(), id, method: 'approval', params: {}, respond })

  return respond
}

/** The main preload's door to Joyfillia's own window (electron/approval-window.ts bringForward). */
function withBridge() {
  const showApprovalQuestion = vi.fn(async () => 'shown' as const)
  window.hermesDesktop = { ...(window.hermesDesktop ?? {}), showApprovalQuestion } as typeof window.hermesDesktop

  return showApprovalQuestion
}

function mockGateway() {
  const request = vi.fn().mockResolvedValue({ resolved: true })
  $gateway.set({ request } as unknown as HermesGateway)

  return request
}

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
  delete (window.hermesDesktop as { showApprovalQuestion?: unknown } | undefined)?.showApprovalQuestion
})

describe('PendingApprovalStack', () => {
  it('retains an empty host without consuming keyboard input', () => {
    const { container } = render(<PendingApprovalStack />)

    expect(container.querySelector('[data-approval-stack]')).not.toBeNull()
    expect(container.querySelector('[data-stack-active="true"]')).toBeNull()
    expect(handleApprovalKey(new KeyboardEvent('keydown', { key: 'Enter', cancelable: true }))).toBe(false)
  })

  // JOYBOT: brief 282, slice 5b. A card is answered only in Joyfillia's own window, which main draws (drawing JF-31):
  // here the card says so and brings that window forward. Before, it offered Run and Reject.
  it("says the card is answered in Joyfillia's own window and offers Show the question, never Run or Reject", () => {
    setRequest('chmod -R 777 /tmp/x')
    const { container } = render(<PendingApprovalStack />)

    expect(screen.getByText('Joyfillia asks you in its own window.')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Show the question' })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /Run|Reject|Approve|Decline|Allow/ })).toBeNull()
    expect(container.querySelector('[data-approval-run], [data-approval-deny]')).toBeNull()
  })

  it('renders the description instead of a synthetic plugin-rule placeholder', () => {
    // A pre_tool_call plugin returning {"action": "approve"} escalates through
    // the same gate with a synthetic display target; the real command lives in
    // the description. The card must show what would actually run.
    setRequest('<terminal> (plugin approval rule)', undefined, { requestId: 'apr-synth' })
    // setRequest stamps a generic description; overwrite with the plugin one.
    $approvalRequest.get() &&
      setApprovalRequest({
        command: '<terminal> (plugin approval rule)',
        description: 'Plugin requires approval for terminal: run\npwd',
        requestId: 'apr-synth',
        sessionId: 'sess-1'
      })
    render(<PendingApprovalStack />)

    expect(screen.getByText(/Plugin requires approval for terminal: run/)).toBeTruthy()
    expect(screen.getByText(/pwd/)).toBeTruthy()
    expect(screen.queryByText(/plugin approval rule/)).toBeNull()
  })

  it('keeps showing the real command for ordinary dangerous-command approvals', () => {
    setRequest('chmod -R 777 /tmp/x')
    render(<PendingApprovalStack />)

    expect(screen.getByText('chmod -R 777 /tmp/x')).toBeTruthy()
  })

  it('falls back to the description when a request carries no command at all', () => {
    setRequest('', undefined, { requestId: 'apr-nocmd' })
    setApprovalRequest({
      command: '',
      description: 'Approve config change: allow SSH tunnel',
      requestId: 'apr-nocmd',
      sessionId: 'sess-1'
    })
    render(<PendingApprovalStack />)

    expect(screen.getByText('Approve config change: allow SSH tunnel')).toBeTruthy()
  })

  // JOYBOT: brief 282, slice 5b. Replaces "answers the live approval request with once / deny", "hands focus back…",
  // "leaves focus alone…" and "falls back to the approval.respond RPC…": the card answers nothing now, by either road.
  it('Show the question asks main to show its own window, with nothing in the call, and answers nothing', async () => {
    const request = mockGateway()
    const respond = liveApproval()
    const show = withBridge()
    setRequest('rm -rf /tmp/x', undefined, { requestId: 'apr-1', serverRequestId: 'srq-approval' })
    render(<PendingApprovalStack />)

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Show the question' }))
    })

    expect(show).toHaveBeenCalledTimes(1)
    expect(show.mock.calls[0]).toEqual([])
    expect(respond).not.toHaveBeenCalled()
    expect(hasOpenServerRequest('srq-approval')).toBe(true)
    expect(request).not.toHaveBeenCalled()
    expect($approvalRequest.get()?.requestId).toBe('apr-1')
  })

  it('a left swipe answers nothing: the card cannot be swiped away', () => {
    mockGateway()
    setRequest('rm -rf /tmp/x', undefined, { requestId: 'apr-1' })
    const { container } = render(<PendingApprovalStack />)

    expect(container.querySelector('[data-slot="tool-approval-card"]')).not.toBeNull()
    expect(container.querySelector('[data-slot="tool-approval-stack"] .cursor-grab')).toBeNull()
  })

  // JOYBOT: brief 275, slice 2. Main's relay passes a card's answer once or deny only (socket-door.ts); a choice it would
  // refuse is not drawn (the Owner's ruling on decision 19). Before, the options menu offered "Always allow" and
  // "Allow this session". Brief 282, slice 5b: no answer at all is drawn now, only Show the question.
  it.each([
    ['by default', undefined],
    ['when the backend allows a permanent allow', true],
    ['when the backend disallows a permanent allow', false]
  ])('offers neither "Always allow" nor "Allow this session" %s', (_when, allowPermanent) => {
    setRequest('chmod -R 777 /tmp/x', allowPermanent, { choices: ['once', 'session', 'always', 'deny'] })
    render(<PendingApprovalStack />)

    expect(screen.getByRole('button', { name: 'Show the question' })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /Run|Reject/ })).toBeNull()
    expect(screen.queryByRole('button', { name: /More approval options/ })).toBeNull()
    expect(screen.queryByText(/Allow this session/)).toBeNull()
    expect(screen.queryByText(/Always allow/)).toBeNull()
  })

  it('offers no answer for a Smart DENY owner override either', () => {
    setRequest('rm -rf /tmp/x', true, { smartDenied: true })
    render(<PendingApprovalStack />)

    expect(screen.getByRole('button', { name: 'Show the question' })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /Run|Reject/ })).toBeNull()
    expect(screen.queryByRole('button', { name: /More approval options/ })).toBeNull()
    expect(screen.queryByText(/Allow this session/)).toBeNull()
    expect(screen.queryByText(/Always allow/)).toBeNull()
  })

  it('offers no answer even for the choices the gateway event supplies', () => {
    setRequest('rm -rf /tmp/x', true, { choices: ['once', 'deny'] })
    render(<PendingApprovalStack />)

    expect(screen.getByRole('button', { name: 'Show the question' })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /Run|Reject/ })).toBeNull()
    expect(screen.queryByRole('button', { name: /More approval options/ })).toBeNull()
  })

  // JOYBOT: brief 282, slice 5b. Replaces "keeps a failed request in front and releases held Enter…", "drains exact
  // cards with held Enter…" and "answers only the front live server request on each held Enter event": Enter and
  // Escape found the card's Run and Reject (lib/keybinds/approval-keys.ts); with none drawn they answer nothing.
  it('Enter, held Enter and Escape answer no card, by either road, and leave the draft alone', async () => {
    const rpc = mockGateway()
    const responses = ['a', 'b'].map(id => ({ id, respond: liveApproval(`srq-${id}`) }))
    $activeSessionId.set('sess-1')

    for (const { id } of responses) {
      setApprovalRequest({ command: id, description: id, requestId: id, serverRequestId: `srq-${id}`, sessionId: 'sess-1' })
    }

    setApprovalRequest({ command: 'c', description: 'c', requestId: 'c', sessionId: 'sess-1' })
    render(
      <>
        <PendingApprovalStack />
        <input aria-label="Draft" />
      </>
    )
    const draft = screen.getByRole('textbox')
    fireEvent.change(draft, { target: { value: 'keep this' } })
    draft.addEventListener('keydown', event => handleApprovalKey(event as KeyboardEvent))
    fireEvent(draft, new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))

    act(() => {
      handleApprovalKey(new KeyboardEvent('keydown', { key: 'Enter', cancelable: true }))
      handleApprovalKey(new KeyboardEvent('keydown', { key: 'Enter', repeat: true, cancelable: true }))
      handleApprovalKey(new KeyboardEvent('keydown', { key: 'Enter', repeat: true, cancelable: true }))
    })
    releaseApprovalKey()
    act(() => {
      handleApprovalKey(new KeyboardEvent('keydown', { key: 'Escape', cancelable: true }))
    })
    await act(async () => {
      await Promise.resolve()
    })

    for (const { id, respond } of responses) {
      expect(respond).not.toHaveBeenCalled()
      expect(hasOpenServerRequest(`srq-${id}`)).toBe(true)
    }

    expect(rpc).not.toHaveBeenCalled()
    expect(
      sessionApprovalRequests('sess-1')
        .get()
        .map(request => request.requestId)
    ).toEqual(['a', 'b', 'c'])
    expect((draft as HTMLInputElement).value).toBe('keep this')
  })
})
