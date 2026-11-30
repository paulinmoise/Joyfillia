// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, renderHook } from '@testing-library/react'
import type { ReactNode } from 'react'
import { expect, it, vi } from 'vitest'

const { listCanonicalRooms } = vi.hoisted(() => ({ listCanonicalRooms: vi.fn(async () => []) }))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useQuery } = await import('@tanstack/react-query')
  const { pluginSdkMock } = await import('./group-test-utils')

  const sdk = await pluginSdkMock({
    state: { connectionId: atom<null | string>('local'), gateway: atom('open'), profile: atom<null | string>('default') }
  })

  return { ...sdk, useQuery }
})
vi.mock('./canonical-groups', () => ({ disbandCanonicalGroup: vi.fn(), discoverCanonicalGroups: vi.fn(), listCanonicalRooms }))

const { useGatewayGroupRooms } = await import('./canonical-group-registry')

// JOYBOT: brief 275, slice 2, the Owner's ruling of 30 November 2026. Joyfillia never shows the Bots pane, but keeps
// it mounted out of sight (joybot/hermes.tsx RosterKeeper): its roster's room list must not read `groups.list` on an
// open socket nor every ten seconds. Main's relay refuses the method.
it('in Joyfillia, the roster reads no gateway Group Chats, on an open socket or on the poll', async () => {
  vi.useFakeTimers()
  const client = new QueryClient()
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={client}>{children}</QueryClientProvider>

  try {
    const { result } = renderHook(() => useGatewayGroupRooms(), { wrapper })
    await act(async () => { await vi.advanceTimersByTimeAsync(25_000) })

    expect(listCanonicalRooms).not.toHaveBeenCalled()
    expect(result.current).toEqual([])
  } finally {
    client.clear()
    vi.useRealTimers()
  }
})
