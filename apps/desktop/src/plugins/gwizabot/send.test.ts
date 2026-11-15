import { describe, expect, it, vi } from 'vitest'

import { createSender, type SenderDeps } from './send'

function deps(over: Partial<SenderDeps> = {}): SenderDeps & { clock: { t: number } } {
  const clock = { t: 0 }

  return {
    clock,
    open: vi.fn(async () => ({ openedId: 'chief-1' })),
    submit: vi.fn(() => true),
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

  it('leaves the words in the message box and says so when it cannot send in time', async () => {
    const d = deps({ submit: vi.fn(() => false) })

    await expect(createSender(d)('hello')).rejects.toThrow()

    expect(d.saveDraft).toHaveBeenCalledWith('chief-1', 'hello')
    expect(d.notifyFailure).toHaveBeenCalledTimes(1)
    expect(d.clock.t).toBeGreaterThanOrEqual(8_000)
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
