// Brief 275, part B, slice 3 (JF-32): which conversation on screen gets Joyfillia's box instead of the message box.
import { afterEach, describe, expect, it } from 'vitest'

import { $readOnlyConversation, bindReadOnlyBox, readOnlyBoxFor, setReadOnlyConversation } from './readOnly'

const Box = () => null

afterEach(() => {
  bindReadOnlyBox(null)
  setReadOnlyConversation(null)
})

describe('readOnlyBoxFor', () => {
  it('is the bound box for the conversation the sidebar published, and for no other', () => {
    bindReadOnlyBox(Box)
    setReadOnlyConversation('s1')

    expect(readOnlyBoxFor('s1', $readOnlyConversation.get())).toBe(Box)
    expect(readOnlyBoxFor('s2', $readOnlyConversation.get())).toBeNull()
    expect(readOnlyBoxFor(null, $readOnlyConversation.get())).toBeNull()
    expect(readOnlyBoxFor(undefined, $readOnlyConversation.get())).toBeNull()
  })

  it("is nothing while no conversation is published, or while nothing is bound (the engine's own tests)", () => {
    bindReadOnlyBox(Box)
    expect(readOnlyBoxFor('s1', null)).toBeNull()

    bindReadOnlyBox(null)
    setReadOnlyConversation('s1')
    expect(readOnlyBoxFor('s1', $readOnlyConversation.get())).toBeNull()
  })
})
