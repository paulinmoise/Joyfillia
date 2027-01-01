import { cleanup, renderHook, waitFor } from '@testing-library/react'
import { act } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const rest = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: rest.call }))

import { promptsApi } from './api'
import { useWorkspacePrompts } from './usePrompts'

const wire = (id: number, name: string) => ({ id, workspace_id: 2, name, words: 'w', created_at: '2026-11-23T08:00:00Z', updated_at: '2026-11-23T08:00:00Z' })

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe("a Workspace's prompts on a screen", () => {
  it('are asked again after a change, the old list standing until the new one arrives', async () => {
    rest.call.mockResolvedValue({ prompts: [wire(1, 'Weekly order'), wire(2, 'Price list')] })
    const seen: number[] = []

    const { result } = renderHook(() => {
      const prompts = useWorkspacePrompts(2)
      seen.push(prompts.length)

      return prompts
    })

    await waitFor(() => expect(result.current).toHaveLength(2))
    seen.length = 0
    rest.call.mockResolvedValue({ prompts: [wire(2, 'Price list')] })
    await act(() => promptsApi.remove(1))

    await waitFor(() => expect(result.current.map(prompt => prompt.name)).toEqual(['Price list']))
    expect(seen).not.toContain(0)
  })
})
