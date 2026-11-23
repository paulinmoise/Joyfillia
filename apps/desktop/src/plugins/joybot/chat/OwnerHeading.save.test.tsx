import { cleanup, render, screen } from '@testing-library/react'
import { act } from 'react'
import { afterEach, describe, expect, it } from 'vitest'

import { OwnerHeading } from './OwnerHeading'
import { type MessagesSource, setMessagesSource } from './thread'

function hand(list: unknown[]) {
  const listeners = new Set<() => void>()

  const source: MessagesSource = {
    get: () => list,
    listen: listener => {
      listeners.add(listener)

      return () => listeners.delete(listener)
    }
  }

  act(() => setMessagesSource(source))
}

afterEach(() => {
  cleanup()
  hand([])
})

describe('"Save as a prompt" in the heading of an Owner message', () => {
  it('is offered over a message that has words', () => {
    hand([{ id: 'm1', role: 'user', parts: [{ type: 'text', text: 'Write the weekly order.' }] }])
    render(<OwnerHeading messageId="m1" />)

    expect(screen.getByRole('button', { name: 'Save as a prompt' })).toBeTruthy()
  })

  it('is not offered over a message with no words, or when the message is not known', () => {
    hand([{ id: 'm1', role: 'user', parts: [{ type: 'image' }] }])
    render(<OwnerHeading messageId="m1" />)
    expect(screen.queryByRole('button', { name: 'Save as a prompt' })).toBeNull()

    cleanup()
    render(<OwnerHeading />)
    expect(screen.queryByRole('button', { name: 'Save as a prompt' })).toBeNull()
  })
})
