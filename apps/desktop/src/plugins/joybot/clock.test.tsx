import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useNow } from './clock'

beforeEach(() => {
  vi.useFakeTimers()
  vi.setSystemTime(new Date(2026, 10, 16, 9, 0, 0))
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

describe('useNow', () => {
  it('moves on by itself, so a screen left open does not show a stale time', () => {
    const { result } = renderHook(() => useNow(15_000))
    const start = result.current

    act(() => {
      vi.advanceTimersByTime(3 * 60_000)
    })

    expect(result.current - start).toBeGreaterThanOrEqual(3 * 60_000 - 15_000)
  })

  it('stops ticking when the screen goes away', () => {
    const { unmount } = renderHook(() => useNow(15_000))

    unmount()
    expect(vi.getTimerCount()).toBe(0)
  })
})
