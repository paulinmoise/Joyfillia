// Brief 402: Joyfillia closes a Session and says so itself, so the app's own "Archived" is not shown.
import { act, cleanup, render } from '@testing-library/react'
import type { MutableRefObject } from 'react'
import { afterEach, beforeAll, beforeEach, expect, it, vi } from 'vitest'

import { type SessionInfo, setSessionArchived } from '@/hermes'
import { notify, notifyError } from '@/store/notifications'
import { setSessions } from '@/store/session'

import type { ClientSessionState } from '../../../types'

import { useSessionActions } from './index'

vi.mock('@/hermes', async importOriginal => ({
  ...(await importOriginal<Record<string, unknown>>()),
  setSessionArchived: vi.fn()
}))

vi.mock('@/store/notifications', async importOriginal => ({
  ...(await importOriginal<Record<string, unknown>>()),
  notify: vi.fn(),
  notifyError: vi.fn()
}))

type Archive = ReturnType<typeof useSessionActions>['archiveSession']

function Harness({ onReady }: { onReady: (archive: Archive) => void }) {
  const ref = <T,>(value: T): MutableRefObject<T> => ({ current: value })

  const actions = useSessionActions({
    activeSessionId: null,
    activeSessionIdRef: ref<string | null>(null),
    busyRef: ref(false),
    creatingSessionRef: ref(false),
    ensureSessionState: () => ({}) as ClientSessionState,
    getRouteToken: () => 'token',
    getRoutedStoredSessionId: () => null,
    navigate: vi.fn() as never,
    requestGateway: vi.fn().mockResolvedValue(undefined),
    resetViewSync: vi.fn(),
    routedSessionId: null,
    runtimeIdByStoredSessionIdRef: ref(new Map<string, string>()),
    selectedStoredSessionId: null,
    selectedStoredSessionIdRef: ref<string | null>(null),
    sessionStateByRuntimeIdRef: ref(new Map<string, ClientSessionState>()),
    syncSessionStateToView: vi.fn(),
    updateSessionState: () => ({}) as ClientSessionState
  })

  onReady(actions.archiveSession)

  return null
}

const archiving = () => {
  let archive!: Archive
  render(
    <Harness
      onReady={value => {
        archive = value
      }}
    />
  )

  return archive
}

beforeAll(() => {
  window.hermesDesktop = {} as typeof window.hermesDesktop
})

beforeEach(() => {
  vi.clearAllMocks()
  setSessions([{ id: 'tip', profile: 'frank', message_count: 2, source: 'desktop', started_at: 1, title: 'chat' } as SessionInfo])
})

afterEach(() => {
  cleanup()
  setSessions([])
})

it('archives with no message when the caller says it itself', async () => {
  vi.mocked(setSessionArchived).mockResolvedValue({ ok: true })
  const archive = archiving()

  await act(() => archive('tip', { quiet: true }))

  expect(setSessionArchived).toHaveBeenCalledWith('tip', true, 'frank')
  expect(notify).not.toHaveBeenCalled()
})

it('shows no message of a failure either', async () => {
  vi.mocked(setSessionArchived).mockRejectedValue(new Error('no'))
  const archive = archiving()

  await act(() => archive('tip', { quiet: true }))

  expect(notifyError).not.toHaveBeenCalled()
})

it("still says it for the app's own screens", async () => {
  vi.mocked(setSessionArchived).mockResolvedValue({ ok: true })
  const archive = archiving()

  await act(() => archive('tip'))

  expect(notify).toHaveBeenCalledWith(expect.objectContaining({ kind: 'success' }))
})
