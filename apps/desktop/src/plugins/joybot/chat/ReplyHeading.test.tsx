import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { setSpeakers } from '../conversations'

import { ReplyHeading } from './ReplyHeading'

afterEach(() => {
  cleanup()
  setSpeakers({})
})

describe('the heading over an Agent reply', () => {
  it("names the Agent in that Agent's standing conversation", () => {
    setSpeakers({ 'chat-frank': { id: 'frank', name: 'Frank' } })
    render(<ReplyHeading conversationId="chat-frank" />)

    expect(screen.getByText('Frank')).toBeTruthy()
  })

  it("is nothing in a conversation that is no Agent's standing one", () => {
    setSpeakers({ 'chat-frank': { id: 'frank', name: 'Frank' } })
    const { container } = render(<ReplyHeading conversationId="some-other-chat" />)

    expect(container.firstElementChild).toBeNull()
  })

  it('is nothing before the conversation has an id', () => {
    setSpeakers({ 'chat-frank': { id: 'frank', name: 'Frank' } })
    const { container } = render(<ReplyHeading conversationId={null} />)

    expect(container.firstElementChild).toBeNull()
  })

  it('takes up a new name when the Owner renames the Agent', () => {
    setSpeakers({ 'chat-frank': { id: 'frank', name: 'Frank' } })
    const { rerender } = render(<ReplyHeading conversationId="chat-frank" />)

    setSpeakers({ 'chat-frank': { id: 'frank', name: 'Kezia' } })
    rerender(<ReplyHeading conversationId="chat-frank" />)

    expect(screen.getByText('Kezia')).toBeTruthy()
  })
})
