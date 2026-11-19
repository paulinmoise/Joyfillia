import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { setOwnerName, setSessionSpeakers, setSpeakers } from '../conversations'

import { OwnerHeading } from './OwnerHeading'
import { ReplyHeading } from './ReplyHeading'

afterEach(() => {
  cleanup()
  setOwnerName('')
  setSpeakers({})
  setSessionSpeakers({})
})

describe('the heading over what the Owner said', () => {
  it("shows the Owner's name and initial once they are known", () => {
    setOwnerName('Moses')
    render(<OwnerHeading />)

    expect(screen.getByText('Moses')).toBeTruthy()
    expect(screen.getByText('M')).toBeTruthy()
  })

  it('says "You" while the name is not known', () => {
    render(<OwnerHeading />)

    expect(screen.getByText('You')).toBeTruthy()
    expect(screen.getByText('Y')).toBeTruthy()
  })

  it('takes up the name when it arrives', () => {
    const { rerender } = render(<OwnerHeading />)

    setOwnerName('Moses')
    rerender(<OwnerHeading />)

    expect(screen.getByText('Moses')).toBeTruthy()
  })
})

describe('the heading over an Agent reply in a Session', () => {
  it('names the Agent the Session is with', () => {
    setSessionSpeakers({ 's-1': { id: 'teta', name: 'Teta' } })
    render(<ReplyHeading conversationId="s-1" />)

    expect(screen.getByText('Teta')).toBeTruthy()
  })

  it("keeps the standing conversation's Agent when both lists name the conversation", () => {
    setSpeakers({ 'c-1': { id: 'frank', name: 'Frank' } })
    setSessionSpeakers({ 'c-1': { id: 'frank', name: 'frank' } })
    render(<ReplyHeading conversationId="c-1" />)

    expect(screen.getByText('Frank')).toBeTruthy()
  })
})
