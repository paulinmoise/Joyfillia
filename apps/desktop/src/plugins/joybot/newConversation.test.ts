// Brief 296, item 4: a new conversation starts in the Workspace the list shows (its folder and Agent, published by the
// sidebar); with none it opens the Chief of Staff's chat; with nothing bound the engine's own start runs.
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindChiefChat, setOpenWorkspace, startNewConversation, startNewConversationWith } from './newConversation'

const entry = { open: vi.fn(async () => undefined), send: vi.fn(async () => undefined), startIn: vi.fn() }
const MENYA = { agentId: 'frank', folder: 'D:\\menya' }

beforeEach(() => {
  vi.clearAllMocks()
  setOpenWorkspace(null)
  bindChiefChat(entry)
})

describe('startNewConversation', () => {
  it('with a Workspace open, starts a Session in its folder with its Agent, and does not touch the engine or the Chief', () => {
    setOpenWorkspace(MENYA)
    const engine = vi.fn()

    startNewConversation(engine)

    expect(entry.startIn).toHaveBeenCalledWith('D:\\menya', 'frank')
    expect(entry.open).not.toHaveBeenCalled()
    expect(engine).not.toHaveBeenCalled()
  })

  it('with none open (Home), opens the Chief of Staff\'s chat and does not start the engine\'s screen', () => {
    const engine = vi.fn()

    startNewConversation(engine)

    expect(entry.open).toHaveBeenCalledTimes(1)
    expect(entry.startIn).not.toHaveBeenCalled()
    expect(engine).not.toHaveBeenCalled()
  })

  it('follows the sidebar: a Workspace shown and then not', () => {
    setOpenWorkspace(MENYA)
    startNewConversation(vi.fn())
    setOpenWorkspace(null)
    startNewConversation(vi.fn())

    expect(entry.startIn).toHaveBeenCalledTimes(1)
    expect(entry.open).toHaveBeenCalledTimes(1)
  })

  it('before the plugin has bound anything, starts the engine\'s own as it always did', () => {
    bindChiefChat(null)
    setOpenWorkspace(MENYA)
    const engine = vi.fn()

    startNewConversation(engine)

    expect(engine).toHaveBeenCalledTimes(1)
  })
})

describe('startNewConversationWith (the quick entry)', () => {
  it('with no Workspace open, sends the words to the Chief of Staff and creates nothing', async () => {
    const engine = vi.fn(async () => 'created')

    expect(await startNewConversationWith('hello', engine)).toEqual({ kind: 'chief' })
    expect(entry.send).toHaveBeenCalledWith('hello')
    expect(engine).not.toHaveBeenCalled()
  })

  it('with a Workspace open, puts the words in the box of a new Session there and sends nothing', async () => {
    setOpenWorkspace(MENYA)
    const engine = vi.fn(async () => 'created')

    expect(await startNewConversationWith('hello', engine)).toEqual({ kind: 'draft' })
    expect(entry.startIn).toHaveBeenCalledWith('D:\\menya', 'frank', 'hello')
    expect(entry.send).not.toHaveBeenCalled()
    expect(engine).not.toHaveBeenCalled()
  })

  it('with nothing bound, runs the engine\'s create and gives its answer back', async () => {
    bindChiefChat(null)

    expect(await startNewConversationWith('hello', async () => 'created')).toEqual({ kind: 'engine', value: 'created' })
  })

  it('when the words cannot be sent, the failure reaches the caller', async () => {
    entry.send.mockRejectedValueOnce(new Error('not sent'))

    await expect(startNewConversationWith('hello', vi.fn())).rejects.toThrow('not sent')
  })
})
