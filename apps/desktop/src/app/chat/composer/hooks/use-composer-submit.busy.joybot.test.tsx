// JOYBOT: brief 397. Words handed to the box from outside (a worker's report to its Boss) while the Agent works obey
// the setting a typed message obeys, `display.busy_input_mode`: the window's door refuses `session.redirect`.
import { act, cleanup, renderHook } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { BusyInputMode } from '@/store/busy-input-mode'
import { clearQueuedPrompts, getQueuedPrompts } from '@/store/composer-queue'

import { requestComposerSubmit } from '../focus'
import { ComposerScopeProvider, ComposerSurfaceProvider, MAIN_COMPOSER_SCOPE } from '../scope'

import { useComposerSubmit } from './use-composer-submit'

const SESSION = 'stored-session'
const SURFACE = 'boss-surface'
const REPORT = 'Report from Shema (worker 2, "Prices"): done.'

const Box = ({ children }: PropsWithChildren) => (
  <ComposerScopeProvider value={MAIN_COMPOSER_SCOPE}>
    <ComposerSurfaceProvider value={SURFACE}>
      <div data-composer-surface-id={SURFACE} data-composer-target="main">
        {children}
      </div>
    </ComposerSurfaceProvider>
  </ComposerScopeProvider>
)

function renderBusyBox(busyInputMode: BusyInputMode | null) {
  const onSteer = vi.fn(async (_text: string, _mode?: 'interrupt' | 'steer') => true)
  const onSubmit = vi.fn(async () => true)

  const view = renderHook(
    ({ mode }) =>
      useComposerSubmit({
        activeQueueSessionKey: SESSION,
        activeQueueSessionKeyRef: { current: SESSION },
        attachments: [],
        busy: true,
        busyInputMode: mode,
        clearDraft: vi.fn(),
        disabled: false,
        draftScopeRef: { current: SESSION },
        draftRef: { current: '' },
        drainNextQueued: vi.fn(async () => false),
        editorRef: { current: window.document.createElement('div') },
        exitQueuedEdit: vi.fn(() => false),
        focusInput: vi.fn(),
        inputDisabled: false,
        loadIntoComposer: vi.fn(),
        onCancel: vi.fn(),
        onSteer,
        onSteerHidden: vi.fn(async () => true),
        onSubmit,
        queueCurrentDraft: vi.fn(() => true),
        queueEdit: null,
        queuedPrompts: [],
        sessionId: 'runtime-session',
        setComposerText: vi.fn(),
        stashAt: vi.fn()
      }),
    { initialProps: { mode: busyInputMode }, wrapper: Box }
  )

  return { onSteer, onSubmit, setMode: (mode: BusyInputMode | null) => view.rerender({ mode }) }
}

const sendFromOutside = () =>
  act(async () => {
    expect(requestComposerSubmit(REPORT, { target: 'main' })).toBe(true)
  })

const queued = () => getQueuedPrompts(SESSION).map(entry => entry.text)

describe('words handed to the message box while the Agent works', () => {
  afterEach(() => {
    cleanup()
    clearQueuedPrompts(SESSION)
  })

  it.each([
    ['the setting is to queue', 'queue' as const],
    ['the setting is not known yet', null]
  ])('wait in the queue, once, and never ask to change the running turn: %s', async (_name, mode) => {
    const { onSteer, onSubmit } = renderBusyBox(mode)

    await sendFromOutside()

    expect(queued()).toEqual([REPORT])
    expect(onSteer).not.toHaveBeenCalled()
    expect(onSubmit).not.toHaveBeenCalled()
  })

  it('join the running turn as a steer, never as a redirect, where the setting is to steer', async () => {
    const { onSteer } = renderBusyBox('steer')

    await sendFromOutside()

    expect(onSteer.mock.calls).toEqual([[REPORT, 'steer']])
    expect(queued()).toEqual([])
  })

  it('obey the setting as it is when they arrive, not as it was when the box was drawn', async () => {
    const { onSteer, setMode } = renderBusyBox('interrupt')

    setMode('queue')
    await sendFromOutside()

    expect(queued()).toEqual([REPORT])
    expect(onSteer).not.toHaveBeenCalled()
  })
})
