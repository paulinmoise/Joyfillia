// JOYBOT: brief 275, part B, slice 3 (JF-32, approved 30 November 2026). The message box of a conversation started in the
// home folder is replaced by Joyfillia's box: the composer asks `readOnlyBoxFor` with its own conversation's stored id.
// Any other conversation keeps its input, and with nothing bound (the engine's own tests) the composer is unchanged.
import { AssistantRuntimeProvider, type ThreadMessageLike, useExternalStoreRuntime } from '@assistant-ui/react'
import { act, cleanup, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ChatBar } from '@/app/chat/composer'
import { COMPOSER_AREAS } from '@/app/chat/composer/contrib'
import type { ChatBarState } from '@/app/chat/composer/types'
import { stubThreadEnvironment, stubThreadViewportSize } from '@/components/assistant-ui/test-utils'
import { registry } from '@/contrib/registry'
import { I18nProvider } from '@/i18n'
import { bindReadOnlyBox, setReadOnlyConversation } from '@/plugins/joybot/readOnly'
import { $selectedStoredSessionId } from '@/store/session'

stubThreadEnvironment()
stubThreadViewportSize()

afterEach(() => {
  cleanup()
  bindReadOnlyBox(null)
  setReadOnlyConversation(null)
  $selectedStoredSessionId.set(null)
})

const chatBarState: ChatBarState = {
  model: { canSwitch: false, model: '', provider: '' },
  tools: { enabled: false, label: '' },
  voice: { enabled: false, active: false }
}

function Composer() {
  const runtime = useExternalStoreRuntime({
    convertMessage: (message: ThreadMessageLike) => message,
    isRunning: false,
    messages: [] as ThreadMessageLike[],
    onNew: async () => {}
  })

  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <MemoryRouter>
        <I18nProvider configClient={null} initialLocale="en">
          <ChatBar
            busy={false}
            disabled={false}
            gateway={null}
            onCancel={vi.fn()}
            onSubmit={vi.fn(async () => true)}
            state={chatBarState}
          />
        </I18nProvider>
      </MemoryRouter>
    </AssistantRuntimeProvider>
  )
}

const Box = ({ storedId }: { storedId: string }) => <div data-testid="read-only-box">{storedId}</div>
const input = (container: HTMLElement) => container.querySelector('[contenteditable="true"], textarea')

describe('the composer of a conversation that can only be read', () => {
  it('draws the bound box in place of the input, for that conversation only', async () => {
    bindReadOnlyBox(Box)
    setReadOnlyConversation('home-chat')
    $selectedStoredSessionId.set('home-chat')

    const { container } = render(<Composer />)

    expect((await screen.findByTestId('read-only-box')).textContent).toBe('home-chat')
    expect(input(container)).toBeNull()

    act(() => $selectedStoredSessionId.set('workspace-chat'))
    expect(screen.queryByTestId('read-only-box')).toBeNull()
    expect(input(container)).not.toBeNull()
  })

  it('draws nothing contributed above or below it: JF-32 shows the box alone', async () => {
    const off = registry.registerMany([
      { id: 'test-top', area: COMPOSER_AREAS.top, render: () => <div data-testid="above">above</div> },
      { id: 'test-bottom', area: COMPOSER_AREAS.bottom, render: () => <div data-testid="below">below</div> }
    ])

    try {
      bindReadOnlyBox(Box)
      setReadOnlyConversation('home-chat')
      $selectedStoredSessionId.set('workspace-chat')
      render(<Composer />)
      expect(await screen.findByTestId('above')).toBeTruthy()
      expect(screen.getByTestId('below')).toBeTruthy()

      act(() => $selectedStoredSessionId.set('home-chat'))
      expect(await screen.findByTestId('read-only-box')).toBeTruthy()
      expect([screen.queryByTestId('above'), screen.queryByTestId('below')]).toEqual([null, null])
    } finally {
      off()
    }
  })

  it('is unchanged while nothing is bound', () => {
    setReadOnlyConversation('home-chat')
    $selectedStoredSessionId.set('home-chat')

    const { container } = render(<Composer />)

    expect(screen.queryByTestId('read-only-box')).toBeNull()
    expect(input(container)).not.toBeNull()
  })
})
