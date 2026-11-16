import { cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// What React Query would hand back for "has the Owner been through the first run", set per test.
const world = vi.hoisted(() => ({
  setup: { data: undefined as boolean | undefined, isError: false },
  options: [] as { enabled: boolean; refetchInterval: number }[]
}))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')

  return {
    atom,
    useValue: useStore,
    useQuery: (options: { enabled: boolean; refetchInterval: number }) => {
      world.options.push(options)

      return world.setup
    },
    host: { state: { gateway: atom('open'), connectionId: atom('local') } }
  }
})

import { host as sdkHost } from '@hermes/plugin-sdk'

import { $setupDone, noteSetupDone, useHermesPickerAllowed, useSetupDone } from './useSetup'

const host = sdkHost as unknown as { state: { gateway: { set: (value: string) => void } } }
const asked = () => world.options.at(-1)

beforeEach(() => {
  world.setup = { data: undefined, isError: false }
  world.options = []
  host.state.gateway.set('open')
  $setupDone.set(null)
})

afterEach(cleanup)

describe('useSetupDone', () => {
  it('is not known until the engine has answered, and keeps asking', () => {
    const { result } = renderHook(() => useSetupDone())

    expect(result.current).toBeNull()
    expect(asked()?.enabled).toBe(true)
    expect(asked()?.refetchInterval).toBe(5_000)
  })

  it("takes the engine's answer", () => {
    world.setup = { data: false, isError: false }

    expect(renderHook(() => useSetupDone()).result.current).toBe(false)
  })

  it('is still not known when the engine cannot be asked', () => {
    world.setup = { data: undefined, isError: true }

    expect(renderHook(() => useSetupDone()).result.current).toBeNull()
  })

  it('does not ask while the engine is not connected', () => {
    host.state.gateway.set('connecting')
    renderHook(() => useSetupDone())

    expect(asked()?.enabled).toBe(false)
  })

  it('stops asking once it knows', () => {
    world.setup = { data: true, isError: false }

    const { rerender } = renderHook(() => useSetupDone())

    rerender()

    expect(asked()?.enabled).toBe(false)
  })

  it('counts a first run finished a moment ago at once, whatever the engine said before', () => {
    world.setup = { data: false, isError: false }

    const { result, rerender } = renderHook(() => useSetupDone())

    noteSetupDone(true)
    rerender()

    expect(result.current).toBe(true)
  })
})

describe("Hermes's own provider picker", () => {
  it('is not on screen at all until the first run is known to be done', () => {
    const { result, rerender } = renderHook(() => useHermesPickerAllowed(false))

    // Not known yet: a new Owner must never see Hermes's screen flash up before GwizaBot's.
    expect(result.current).toBe(false)

    $setupDone.set(false)
    rerender()
    expect(result.current).toBe(false)

    $setupDone.set(true)
    rerender()
    expect(result.current).toBe(true)
  })

  it('still opens when the Owner asks for it, or a message could not be sent for want of a model', () => {
    expect(renderHook(() => useHermesPickerAllowed(true)).result.current).toBe(true)

    $setupDone.set(false)
    expect(renderHook(() => useHermesPickerAllowed(true)).result.current).toBe(true)
  })
})
