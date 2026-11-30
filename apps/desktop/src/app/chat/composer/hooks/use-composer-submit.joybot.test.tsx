// JOYBOT: brief 296, item 3 (the Owner's answer 11 of 30 November 2026). A slash command Joyfillia does not offer,
// typed by hand, is answered by the box: a note, the words stay, nothing is sent and no conversation is made.
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { rememberDesktopCommandsCatalog, slashNotOfferedAnswer } from '@/lib/desktop-slash-commands'
import { $notifications } from '@/store/notifications'

import { useComposerSubmit } from './use-composer-submit'

function renderBox(text: string, busy = false) {
  const draftRef = { current: text }
  const editor = window.document.createElement('div')
  editor.dataset.slot = 'composer-rich-input'
  editor.textContent = text
  const clearDraft = vi.fn()
  const onSubmit = vi.fn(async () => true)
  const queueCurrentDraft = vi.fn(() => true)
  const onSteer = vi.fn(async () => true)

  const hook = renderHook(() =>
    useComposerSubmit({
      activeQueueSessionKey: 'stored-session',
      activeQueueSessionKeyRef: { current: 'stored-session' },
      attachments: [],
      busy,
      busyInputMode: 'interrupt',
      clearDraft,
      disabled: false,
      draftScopeRef: { current: 'stored-session' },
      draftRef,
      drainNextQueued: vi.fn(async () => false),
      editorRef: { current: editor },
      exitQueuedEdit: vi.fn(() => false),
      focusInput: vi.fn(),
      inputDisabled: false,
      loadIntoComposer: vi.fn(),
      onCancel: vi.fn(),
      onSteer,
      onSteerHidden: vi.fn(async () => true),
      onSubmit,
      queueCurrentDraft,
      queueEdit: null,
      refuseSlash: slashNotOfferedAnswer,
      queuedPrompts: [],
      sessionId: 'runtime-session',
      setComposerText: vi.fn(),
      stashAt: vi.fn()
    })
  )

  return { clearDraft, hook, onSteer, onSubmit, queueCurrentDraft }
}

const notes = () => $notifications.get().filter(note => note.id === 'slash-not-offered')

describe('the message box and a slash command Joyfillia does not offer', () => {
  beforeEach(() => {
    rememberDesktopCommandsCatalog(undefined)
    $notifications.set([])
  })

  afterEach(() => {
    cleanup()
    $notifications.set([])
  })

  it.each([false, true])('answers /status with a note, keeps the words and sends nothing (busy: %s)', busy => {
    const { clearDraft, hook, onSteer, onSubmit, queueCurrentDraft } = renderBox('/status', busy)

    act(() => hook.result.current.submitDraft())

    expect(notes().map(note => note.message)).toEqual(['/status is not available in Joyfillia.'])
    expect(onSubmit).not.toHaveBeenCalled()
    expect(queueCurrentDraft).not.toHaveBeenCalled()
    expect(onSteer).not.toHaveBeenCalled()
    expect(clearDraft).not.toHaveBeenCalled()
  })

  it('names the command as typed, with its words after it left out', () => {
    const { hook, onSubmit } = renderBox('/My-Skill do the thing')

    act(() => hook.result.current.submitDraft())

    expect(notes().map(note => note.message)).toEqual(['/My-Skill is not available in Joyfillia.'])
    expect(onSubmit).not.toHaveBeenCalled()
  })

  it('answers the queue key the same way', () => {
    const { clearDraft, hook, onSubmit, queueCurrentDraft } = renderBox('/yolo', true)

    act(() => hook.result.current.queueDraft())

    expect(notes()).toHaveLength(1)
    expect(queueCurrentDraft).not.toHaveBeenCalled()
    expect(onSubmit).not.toHaveBeenCalled()
    expect(clearDraft).not.toHaveBeenCalled()
  })

  it.each(['/model', '/new', '/help', 'a plain message', 'what does /status mean?'])('lets %s go as before', text => {
    const { hook, onSubmit } = renderBox(text)

    act(() => hook.result.current.submitDraft())

    expect(notes()).toEqual([])
    expect(onSubmit).toHaveBeenCalledTimes(1)
  })
})
