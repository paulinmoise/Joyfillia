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
    setSpeakers({ 'chat-keza': { id: 'keza', name: 'Keza' } })
    render(<ReplyHeading conversationId="chat-keza" />)

    expect(screen.getByText('Keza')).toBeTruthy()
  })

  it("is nothing in a conversation that is no Agent's standing one", () => {
    setSpeakers({ 'chat-keza': { id: 'keza', name: 'Keza' } })
    const { container } = render(<ReplyHeading conversationId="some-other-chat" />)

    expect(container.firstElementChild).toBeNull()
  })

  it('is nothing before the conversation has an id', () => {
    setSpeakers({ 'chat-keza': { id: 'keza', name: 'Keza' } })
    const { container } = render(<ReplyHeading conversationId={null} />)

    expect(container.firstElementChild).toBeNull()
  })

  it('takes up a new name when the Owner renames the Agent', () => {
    setSpeakers({ 'chat-keza': { id: 'keza', name: 'Keza' } })
    const { rerender } = render(<ReplyHeading conversationId="chat-keza" />)

    setSpeakers({ 'chat-keza': { id: 'keza', name: 'Kezia' } })
    rerender(<ReplyHeading conversationId="chat-keza" />)

    expect(screen.getByText('Kezia')).toBeTruthy()
  })
})
