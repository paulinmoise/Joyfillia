// Where a person lands when Joyfillia closes the Session they are in (brief 361).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({
  open: [] as { id: string }[],
  closeSession: vi.fn(),
  startSession: vi.fn(),
  goHome: vi.fn(),
  notify: vi.fn()
}))

vi.mock('@hermes/plugin-sdk', () => ({ host: { notify: world.notify, state: { sessions: { get: () => world.open } } } }))
vi.mock('./hermes', () => ({ closeSession: world.closeSession, startSession: world.startSession, goHome: world.goHome }))

import { closeAndLand } from './landing'

const LINE = 'Your work is now in MenyaAI’s folder.'
const NOT_CLOSED = `${LINE} This Session could not be closed. Close it from the list.`
const land = () => closeAndLand({ conversationId: 'c-done', agentId: 'frank', folder: 'D:\\Work\\MenyaAI', line: LINE })

beforeEach(() => {
  world.open = [{ id: 'c-done' }, { id: 'c-other' }]
  // As the engine's app does: a Session it closed leaves the list of open ones.
  world.closeSession.mockImplementation(async (id: string) => {
    world.open = world.open.filter(row => row.id !== id)
  })
  world.startSession.mockResolvedValue(null)
})

afterEach(() => vi.resetAllMocks())

describe('closing a Session and landing', () => {
  it('closes it, then starts a new Session with the Agent in the folder, and says the line', async () => {
    await land()

    expect(world.closeSession).toHaveBeenCalledWith('c-done')
    expect(world.startSession).toHaveBeenCalledWith('frank', 'D:\\Work\\MenyaAI')
    expect(world.closeSession.mock.invocationCallOrder[0]).toBeLessThan(world.startSession.mock.invocationCallOrder[0])
    expect(world.notify.mock.invocationCallOrder[0]).toBeGreaterThan(world.startSession.mock.invocationCallOrder[0])
    // Opening a new Session clears the app's messages a moment later: this one has to outlast that.
    expect(world.notify.mock.calls).toEqual([[{ kind: 'success', message: LINE, persistent: true }]])
    expect(world.goHome).not.toHaveBeenCalled()
  })

  it('goes to Home when there is no room for a new Session, and still says the line', async () => {
    world.startSession.mockResolvedValue('Free has room for three open Sessions in a folder.')

    await land()

    expect(world.goHome).toHaveBeenCalled()
    expect(world.notify).toHaveBeenCalledWith({ kind: 'success', message: LINE, persistent: true })
  })

  it.each([
    // The engine's close resolves even when it failed: it then puts the Session back on the list.
    ['the close resolves but the Session is still open', async () => undefined],
    ['the close is refused', async () => Promise.reject(new Error('the app is still starting'))]
  ])('starts nothing and tells the person when %s', async (_, close) => {
    world.closeSession.mockImplementation(close)

    await land()

    expect(world.startSession).not.toHaveBeenCalled()
    expect(world.goHome).not.toHaveBeenCalled()
    expect(world.notify.mock.calls).toEqual([[{ kind: 'error', message: NOT_CLOSED }]])
  })
})
