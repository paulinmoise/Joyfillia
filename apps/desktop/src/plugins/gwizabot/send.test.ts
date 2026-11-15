import { describe, expect, it, type Mock, vi } from 'vitest'

import { createSender, type SenderDeps } from './send'

function deps(over: Partial<SenderDeps> = {}): SenderDeps & { clock: { t: number }; stop: Mock<() => void> } {
  const clock = { t: 0 }
  const stop = vi.fn<() => void>()

  return {
    clock,
    stop,
    open: vi.fn(async () => ({ openedId: 'chief-1' })),
    ready: vi.fn(() => true),
    submit: vi.fn(() => true),
    watch: vi.fn(() => ({ taken: () => true, stop })),
    saveDraft: vi.fn(async () => {}),
    notifyFailure: vi.fn(),
    now: () => clock.t,
    sleep: vi.fn(async (ms: number) => {
      clock.t += ms
    }),
    ...over
  }
}

describe('createSender', () => {
  it("sends the text to the opened conversation's own message box", async () => {
    const d = deps()

    await createSender(d)('Find three cake sellers')

    expect(d.submit).toHaveBeenCalledTimes(1)
    expect(d.submit).toHaveBeenCalledWith('chief-1', 'Find three cake sellers')
    expect(d.notifyFailure).not.toHaveBeenCalled()
  })

  it('keeps trying while the message box is not on screen yet', async () => {
    let tries = 0
    const d = deps({ submit: vi.fn(() => ++tries >= 4) })

    await createSender(d)('hello')

    expect(d.submit).toHaveBeenCalledTimes(4)
    expect(d.saveDraft).not.toHaveBeenCalled()
  })

  // Found on the first real send: a conversation that has just been created is on screen
  // before it is connected, and its message box says yes to a send and then drops it.
  it('holds the message until the conversation is connected to the engine', async () => {
    let polls = 0
    const d = deps({ ready: vi.fn(() => ++polls >= 5) })

    d.submit = vi.fn(() => {
      expect(polls).toBeGreaterThanOrEqual(5)

      return true
    })

    await createSender(d)('hello')

    expect(d.ready).toHaveBeenCalledWith('chief-1')
    expect(d.submit).toHaveBeenCalledTimes(1)
  })

  it('gives a slow computer time to connect the conversation', async () => {
    const d = deps()

    d.ready = vi.fn(() => d.clock.t >= 30_000)

    await createSender(d)('hello')

    expect(d.submit).toHaveBeenCalledTimes(1)
    expect(d.notifyFailure).not.toHaveBeenCalled()
  })

  it('leaves the words in the message box and says so when it cannot send in time', async () => {
    const d = deps({ submit: vi.fn(() => false) })

    await expect(createSender(d)('hello')).rejects.toThrow()

    expect(d.saveDraft).toHaveBeenCalledWith('chief-1', 'hello')
    expect(d.notifyFailure).toHaveBeenCalledTimes(1)
    expect(d.clock.t).toBeGreaterThanOrEqual(45_000)
  })

  it('never sends when the conversation does not connect in time, and says so', async () => {
    const d = deps({ ready: vi.fn(() => false) })

    await expect(createSender(d)('hello')).rejects.toThrow()

    expect(d.submit).not.toHaveBeenCalled()
    expect(d.saveDraft).toHaveBeenCalledWith('chief-1', 'hello')
    expect(d.notifyFailure).toHaveBeenCalledTimes(1)
  })

  it('waits for the conversation to show the message going out', async () => {
    let checks = 0
    const d = deps()

    d.watch = vi.fn(() => ({ taken: () => ++checks >= 3, stop: d.stop }))

    await createSender(d)('hello')

    expect(checks).toBe(3)
    expect(d.submit).toHaveBeenCalledTimes(1)
    expect(d.notifyFailure).not.toHaveBeenCalled()
  })

  it('does not call it sent when the message box says yes and nothing goes out', async () => {
    const d = deps()

    d.watch = vi.fn(() => ({ taken: () => false, stop: d.stop }))

    await expect(createSender(d)('hello')).rejects.toThrow()

    // Sent once only: a second try could deliver the same words twice.
    expect(d.submit).toHaveBeenCalledTimes(1)
    expect(d.saveDraft).toHaveBeenCalledWith('chief-1', 'hello')
    expect(d.notifyFailure).toHaveBeenCalledTimes(1)
  })

  it('is watching before it sends, so a reply that comes at once is not missed', async () => {
    const order: string[] = []
    const d = deps()

    d.watch = vi.fn(() => {
      order.push('watch')

      return { taken: () => true, stop: d.stop }
    })
    d.submit = vi.fn(() => {
      order.push('submit')

      return true
    })

    await createSender(d)('hello')

    expect(d.watch).toHaveBeenCalledWith('chief-1')
    expect(order).toEqual(['watch', 'submit'])
  })

  it.each([
    ['the message goes', {}],
    ['the conversation never connects', { ready: () => false }],
    ['nothing goes out', { watch: 'never' }]
  ] as const)('stops watching when %s', async (_name, over) => {
    const d = deps()

    if ('ready' in over) {
      d.ready = vi.fn(over.ready)
    }

    if ('watch' in over) {
      d.watch = vi.fn(() => ({ taken: () => false, stop: d.stop }))
    }

    await createSender(d)('hello').catch(() => {})

    expect(d.stop).toHaveBeenCalledTimes(1)
  })

  it('fails and says so when the conversation does not open', async () => {
    const d = deps({ open: vi.fn(async () => null) })

    await expect(createSender(d)('hello')).rejects.toThrow()

    expect(d.submit).not.toHaveBeenCalled()
    expect(d.notifyFailure).toHaveBeenCalledTimes(1)
  })

  it('says so when opening throws', async () => {
    const d = deps({
      open: vi.fn(async () => {
        throw new Error('engine said no')
      })
    })

    await expect(createSender(d)('hello')).rejects.toThrow('engine said no')
    expect(d.notifyFailure).toHaveBeenCalledTimes(1)
  })

  it('refuses a second message while the first is still on its way', async () => {
    let release: (value: { openedId: string }) => void = () => {}
    const d = deps({ open: vi.fn(() => new Promise<{ openedId: string }>(resolve => (release = resolve))) })
    const send = createSender(d)

    const first = send('one')

    await expect(send('two')).rejects.toThrow()
    release({ openedId: 'chief-1' })
    await first

    expect(d.submit).toHaveBeenCalledTimes(1)
    expect(d.submit).toHaveBeenCalledWith('chief-1', 'one')
  })

  it('accepts a new message once the first has gone', async () => {
    const d = deps()
    const send = createSender(d)

    await send('one')
    await send('two')

    expect(d.submit).toHaveBeenCalledTimes(2)
  })
})
