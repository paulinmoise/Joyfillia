import { describe, expect, it, vi } from 'vitest'

import { createWatcher, WATCH_MS, type WatchClock } from './watch'

/** A clock the test turns by hand. */
function handClock() {
  const ticks: Array<{ ms: number; tick: () => void }> = []

  const clock: WatchClock = {
    every: (ms, tick) => {
      const one = { ms, tick }
      ticks.push(one)

      return () => ticks.splice(ticks.indexOf(one), 1)
    }
  }

  return { clock, ticks, turn: () => ticks.forEach(one => one.tick()) }
}

const settle = () => new Promise(resolve => setTimeout(resolve, 0))

describe('the watcher', () => {
  it('looks every 10 seconds on one timer, however many react', async () => {
    const hand = handClock()
    const look = vi.fn().mockResolvedValue('seen')
    const watcher = createWatcher({ look, clock: hand.clock })
    const first = vi.fn()
    const second = vi.fn()

    watcher.register(first)
    watcher.register(second)
    watcher.start()
    watcher.start()
    await settle()

    expect(hand.ticks).toHaveLength(1)
    expect(hand.ticks[0].ms).toBe(WATCH_MS)
    expect(look).toHaveBeenCalledTimes(1)
    expect(first).toHaveBeenCalledWith('seen')
    expect(second).toHaveBeenCalledWith('seen')

    hand.turn()
    await settle()
    expect(look).toHaveBeenCalledTimes(2)
    expect(watcher.latest()).toBe('seen')
  })

  it('never runs two looks at once', async () => {
    let answer: (value: string) => void = () => {}
    const look = vi.fn(() => new Promise<string>(resolve => (answer = resolve)))
    const watcher = createWatcher({ look, clock: handClock().clock })

    const one = watcher.tick()
    const two = watcher.tick()
    answer('seen')
    await Promise.all([one, two])

    expect(look).toHaveBeenCalledTimes(1)
  })

  it('reacts to nothing when the look fails, and keeps what it saw', async () => {
    const look = vi.fn().mockResolvedValueOnce('first').mockRejectedValueOnce(new Error('down'))
    const watcher = createWatcher({ look, clock: handClock().clock })
    const reactor = vi.fn()

    watcher.register(reactor)
    await watcher.tick()
    await watcher.tick()

    expect(reactor).toHaveBeenCalledTimes(1)
    expect(watcher.latest()).toBe('first')
  })

  it('goes on to the next reactor when one fails, and stops when told', async () => {
    const hand = handClock()
    const watcher = createWatcher({ look: vi.fn().mockResolvedValue('seen'), clock: hand.clock })
    const after = vi.fn()

    watcher.register(() => {
      throw new Error('broken')
    })
    watcher.register(after)
    await watcher.tick()
    expect(after).toHaveBeenCalled()

    watcher.start()
    watcher.stop()
    expect(hand.ticks).toHaveLength(0)
  })

  it('tells the screens of each new look, and a removed reactor hears no more', async () => {
    const watcher = createWatcher({ look: vi.fn().mockResolvedValue('seen'), clock: handClock().clock })
    const listener = vi.fn()
    const reactor = vi.fn()

    watcher.listen(listener)
    const remove = watcher.register(reactor)
    await watcher.tick()
    remove()
    await watcher.tick()

    expect(listener).toHaveBeenCalledTimes(2)
    expect(reactor).toHaveBeenCalledTimes(1)
  })
})
