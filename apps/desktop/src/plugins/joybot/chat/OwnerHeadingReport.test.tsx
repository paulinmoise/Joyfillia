import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { setOwnerName } from '../conversations'

import { OwnerHeading } from './OwnerHeading'
import { setMessagesSource } from './thread'

function said(id: string, text: string) {
  const list = [{ id, role: 'user', parts: [{ type: 'text', text }] }]
  setMessagesSource({ get: () => list, listen: () => () => {} })
}

afterEach(() => {
  cleanup()
  setOwnerName('')
  setMessagesSource({ get: () => [], listen: () => () => {} })
})

describe('the heading over a worker’s report (brief 039)', () => {
  it('shows the report line in place of the Owner’s name, marked as sent for him', () => {
    setOwnerName('Moses')
    said('m-1', 'Report from Frank (worker 1, "The pricing page"): done, 3 files changed.\nWhat follows…')
    render(<OwnerHeading messageId="m-1" />)

    expect(screen.getByText('The pricing page is done · Frank · 3 files')).toBeTruthy()
    expect(screen.getByText('A worker’s report, sent for you')).toBeTruthy()
    expect(screen.queryByText('Moses')).toBeNull()
  })

  it('keeps the Owner’s name over what he typed himself', () => {
    setOwnerName('Moses')
    said('m-2', 'Report from me: merge it all')
    render(<OwnerHeading messageId="m-2" />)

    expect(screen.getByText('Moses')).toBeTruthy()
  })
})
