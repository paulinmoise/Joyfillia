// Brief 296, item 4: a new conversation that would have no folder goes to the Chief of Staff's chat; with a folder
// the engine's own start runs as before.
import { beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ noFolder: true }))

import { bindChiefChat, startNewConversation, startNewConversationWith } from './newConversation'

const chief = { noFolder: () => world.noFolder, open: vi.fn(async () => undefined), send: vi.fn(async () => undefined) }

beforeEach(() => {
  vi.clearAllMocks()
  world.noFolder = true
  bindChiefChat(chief)
})

describe('startNewConversation', () => {
  it('with no folder, opens the Chief of Staff\'s chat and does not start the engine\'s screen', () => {
    const engine = vi.fn()

    startNewConversation(engine)

    expect(chief.open).toHaveBeenCalledTimes(1)
    expect(engine).not.toHaveBeenCalled()
  })

  it('with a folder (inside a Workspace), starts the engine\'s new session and leaves the Chief\'s chat alone', () => {
    world.noFolder = false
    const engine = vi.fn()

    startNewConversation(engine)

    expect(engine).toHaveBeenCalledTimes(1)
    expect(chief.open).not.toHaveBeenCalled()
  })

  it('before the plugin has bound the Chief\'s chat, starts the engine\'s as it always did', () => {
    bindChiefChat(null)
    const engine = vi.fn()

    startNewConversation(engine)

    expect(engine).toHaveBeenCalledTimes(1)
  })
})

describe('startNewConversationWith (the quick entry)', () => {
  it('with no folder, sends the words to the Chief of Staff and creates nothing', async () => {
    const engine = vi.fn(async () => ({ runtimeSessionId: 'r', sessionId: 's' }))

    expect(await startNewConversationWith('hello', engine)).toBeNull()
    expect(chief.send).toHaveBeenCalledWith('hello')
    expect(engine).not.toHaveBeenCalled()
  })

  it('with a folder, runs the engine\'s start and gives its answer back', async () => {
    world.noFolder = false
    const engine = vi.fn(async () => ({ runtimeSessionId: 'r', sessionId: 's' }))

    expect(await startNewConversationWith('hello', engine)).toEqual({ runtimeSessionId: 'r', sessionId: 's' })
    expect(chief.send).not.toHaveBeenCalled()
  })

  it('when the words cannot be sent, the failure reaches the caller', async () => {
    chief.send.mockRejectedValueOnce(new Error('not sent'))

    await expect(startNewConversationWith('hello', vi.fn())).rejects.toThrow('not sent')
  })
})
