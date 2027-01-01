import { afterEach, describe, expect, it, vi } from 'vitest'

const rest = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: rest.call }))

import { onPromptsChanged, promptsApi, promptsChanges } from './api'

const wire = { id: 4, workspace_id: 2, name: 'Weekly order', words: 'Write the order.', created_at: '2026-11-23T08:00:00Z', updated_at: '2026-11-23T09:00:00Z' }

afterEach(() => vi.clearAllMocks())

describe("the Owner's saved prompts, as the engine's doors give them", () => {
  it("lists a Workspace's prompts in the shapes the screens use", async () => {
    rest.call.mockResolvedValue({ prompts: [wire] })

    expect(await promptsApi.list(2)).toEqual([
      { id: 4, workspaceId: 2, name: 'Weekly order', words: 'Write the order.', createdAt: '2026-11-23T08:00:00Z', updatedAt: '2026-11-23T09:00:00Z' }
    ])
    expect(rest.call).toHaveBeenCalledWith('/prompts/2')
  })

  it('saves a prompt with its name and words in the Workspace', async () => {
    rest.call.mockResolvedValue({ prompt: wire })

    expect((await promptsApi.save(2, 'Weekly order', 'Write the order.')).id).toBe(4)
    expect(rest.call).toHaveBeenCalledWith('/prompts/2', { method: 'POST', body: { name: 'Weekly order', words: 'Write the order.' } })
  })

  it('renames a prompt and sends only the name', async () => {
    rest.call.mockResolvedValue({ prompt: { ...wire, name: 'Order' } })

    expect((await promptsApi.rename(4, 'Order')).name).toBe('Order')
    expect(rest.call).toHaveBeenCalledWith('/prompts/item/4', { method: 'PATCH', body: { name: 'Order' } })
  })

  it('deletes a prompt', async () => {
    rest.call.mockResolvedValue({ ok: true })
    await promptsApi.remove(4)

    expect(rest.call).toHaveBeenCalledWith('/prompts/item/4', { method: 'DELETE' })
  })
})

describe('a change to the saved prompts is told', () => {
  it.each([
    ['a save', () => promptsApi.save(2, 'Weekly order', 'Write the order.')],
    ['a rename', () => promptsApi.rename(4, 'Order')],
    ['a delete', () => promptsApi.remove(4)]
  ])('after %s, so every list on screen asks again', async (_, change) => {
    rest.call.mockResolvedValue({ prompt: wire })
    const heard = vi.fn()
    const stop = onPromptsChanged(heard)
    const before = promptsChanges()

    await change()

    expect(heard).toHaveBeenCalledTimes(1)
    expect(promptsChanges()).toBe(before + 1)
    stop()
  })

  it('not when the engine refused it, and not to one that stopped listening', async () => {
    const heard = vi.fn()
    const stop = onPromptsChanged(heard)
    rest.call.mockRejectedValueOnce(new Error('refused'))

    await expect(promptsApi.remove(4)).rejects.toThrow('refused')
    expect(heard).not.toHaveBeenCalled()

    stop()
    rest.call.mockResolvedValue({ ok: true })
    await promptsApi.remove(4)
    expect(heard).not.toHaveBeenCalled()
  })
})
