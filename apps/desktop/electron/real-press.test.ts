// JOYBOT: brief 308, slice 1. What main itself saw a person do on one window: the one reading of a pointer press and a
// key press that the Approval window and the Owner's terminal share.
import assert from 'node:assert/strict'

import { test } from 'vitest'

import { isKeyDown, isMouseActivity, pointerStep, watchPresses } from './real-press'

type Listener = (event: unknown, input: Record<string, unknown>) => void

function makeContents() {
  const listeners = new Map<string, Listener[]>()

  return {
    on(name: string, listener: Listener) {
      listeners.set(name, [...(listeners.get(name) ?? []), listener])
    },
    fire(name: string, input: Record<string, unknown>) {
      for (const listener of listeners.get(name) ?? []) {listener({}, input)}
    },
    count: (name: string) => listeners.get(name)?.length ?? 0
  }
}

test('a left button down then up is a press, at the moment it comes up', () => {
  const state = { down: false, pressedAt: 0 }

  pointerStep(state, { type: 'mouseDown', button: 'left' }, 10)
  assert.deepEqual(state, { down: true, pressedAt: 0 })
  pointerStep(state, { type: 'mouseUp', button: 'left' }, 25)
  assert.deepEqual(state, { down: false, pressedAt: 25 })
})

test('a touch down then up is a press', () => {
  const state = { down: false, pressedAt: 0 }

  pointerStep(state, { type: 'touchStart' }, 10)
  pointerStep(state, { type: 'touchEnd' }, 30)
  assert.equal(state.pressedAt, 30)
})

test('a right button, an up with no down, and a move are not presses', () => {
  const state = { down: false, pressedAt: 0 }

  pointerStep(state, { type: 'mouseDown', button: 'right' }, 10)
  pointerStep(state, { type: 'mouseUp', button: 'right' }, 20)
  pointerStep(state, { type: 'mouseUp', button: 'left' }, 30)
  pointerStep(state, { type: 'mouseMove' }, 40)
  assert.deepEqual(state, { down: false, pressedAt: 0 })
})

test('a left down let go as a right up is not a press, and ends the down', () => {
  const state = { down: false, pressedAt: 0 }

  pointerStep(state, { type: 'mouseDown', button: 'left' }, 10)
  pointerStep(state, { type: 'mouseUp', button: 'right' }, 20)
  pointerStep(state, { type: 'mouseUp', button: 'left' }, 30)
  assert.deepEqual(state, { down: false, pressedAt: 0 })
})

test('only a keyDown is a key press; held repeats are key presses too, marked as such', () => {
  assert.equal(isKeyDown({ type: 'keyDown', key: 'a' }), true)
  assert.equal(isKeyDown({ type: 'keyDown', key: 'a', isAutoRepeat: true }), true)
  assert.equal(isKeyDown({ type: 'keyUp', key: 'a' }), false)
  assert.equal(isKeyDown({ type: 'char', key: 'a' }), false)
  assert.equal(isKeyDown(undefined), false)
})

test('mouse activity is a button or a touch going down, or the wheel; never a move', () => {
  for (const type of ['mouseDown', 'mouseWheel', 'touchStart']) {
    assert.equal(isMouseActivity({ type }), true, type)
  }

  for (const type of ['mouseMove', 'mouseUp', 'mouseEnter', 'keyDown']) {
    assert.equal(isMouseActivity({ type }), false, type)
  }
})

test('a window is watched once, and keeps when main last saw a key, a mouse and a press', () => {
  let clock = 1_000
  const contents = makeContents()
  const seen = watchPresses(contents, () => clock)

  assert.equal(watchPresses(contents, () => clock), seen)
  assert.equal(contents.count('before-input-event'), 1)
  assert.equal(contents.count('input-event'), 1)
  assert.deepEqual([seen.lastKeyAt(), seen.lastMouseAt(), seen.pointer.pressedAt], [0, 0, 0])

  contents.fire('before-input-event', { type: 'keyDown', key: 'a' })
  clock = 1_200
  contents.fire('input-event', { type: 'mouseDown', button: 'left' })
  clock = 1_300
  contents.fire('input-event', { type: 'mouseUp', button: 'left' })
  clock = 1_400
  contents.fire('before-input-event', { type: 'keyUp', key: 'a' })

  assert.deepEqual([seen.lastKeyAt(), seen.lastMouseAt(), seen.pointer.pressedAt], [1_000, 1_200, 1_300])
})

test('main keeps the keys it saw for a second, with their facts, and marks the key after a dead key', () => {
  let clock = 5_000
  const contents = makeContents()
  const seen = watchPresses(contents, () => clock)

  contents.fire('before-input-event', { type: 'keyDown', key: 'Dead', code: 'BracketLeft' })
  clock += 10
  contents.fire('before-input-event', { type: 'keyDown', key: 'é', code: 'KeyE' })
  clock += 10
  contents.fire('before-input-event', { type: 'keyDown', key: 'a', code: 'KeyA', control: true, isAutoRepeat: true })

  assert.deepEqual(
    seen.keys().map(key => [key.key, key.afterDead, key.control, key.isAutoRepeat, key.at]),
    [['Dead', false, false, false, 5_000], ['é', true, false, false, 5_010], ['a', false, true, true, 5_020]]
  )

  clock = 6_015
  assert.deepEqual(seen.keys().map(key => key.key), ['a'])
})

test('a spent key and every key before it are gone', () => {
  const contents = makeContents()
  const seen = watchPresses(contents, () => 1_000)

  for (const key of ['a', 'b', 'c']) {contents.fire('before-input-event', { type: 'keyDown', key })}

  seen.spend(seen.keys()[1])
  assert.deepEqual(seen.keys().map(key => key.key), ['c'])
})

test('main keeps at most 64 keys', () => {
  const contents = makeContents()
  const seen = watchPresses(contents, () => 1_000)

  for (let i = 0; i < 100; i += 1) {contents.fire('before-input-event', { type: 'keyDown', key: 'x' })}

  assert.equal(seen.keys().length, 64)
})

test('any pointer input counts as the pointer being there, a move included', () => {
  let clock = 1_000
  const contents = makeContents()
  const seen = watchPresses(contents, () => clock)

  contents.fire('input-event', { type: 'mouseMove' })
  assert.deepEqual([seen.lastPointerAt(), seen.lastMouseAt()], [1_000, 0])
  clock = 2_000
  contents.fire('input-event', { type: 'keyDown' })
  assert.equal(seen.lastPointerAt(), 1_000)
})

test('a window with no input events to listen to sees nothing, and fails closed', () => {
  const seen = watchPresses({} as never, () => 1_000)

  assert.deepEqual([seen.keys(), seen.lastKeyAt(), seen.lastMouseAt(), seen.lastPointerAt()], [[], 0, 0, 0])
})
