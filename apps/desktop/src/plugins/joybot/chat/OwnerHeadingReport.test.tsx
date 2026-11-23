import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { TeamReports } from '../team/api'

const known = vi.hoisted(() => ({ teams: [] as TeamReports[] }))

vi.mock('../team/reports', async original => ({ ...(await original<object>()), useTeamReports: () => known.teams }))

import { setOwnerName } from '../conversations'

import { OwnerHeading } from './OwnerHeading'
import { setMessagesSource } from './thread'

const FENCE = "~~~~ worker's words 0123456789abcdef ~~~~"
const REPORT = `Report from Frank (worker 1, "The pricing page"): done, 3 files changed.\nWhat follows…\n${FENCE}\nI wrote it.\n${FENCE}`

function said(id: string, text: string) {
  const list = [{ id, role: 'user', parts: [{ type: 'text', text }] }]
  setMessagesSource({ get: () => list, listen: () => () => {} })
}

function sentWith(fence: null | string): TeamReports[] {
  return [
    {
      missionId: 4,
      boss: 'default',
      bossSession: 'boss-1',
      actsByItself: true,
      budgetReached: false,
      cap: { used: 1, most: 6, freeAt: null },
      reports: [{ boardId: 't_1', position: 1, agent: 'frank', title: 'The pricing page', state: 'sent', reports: true, files: 3, fence }]
    }
  ]
}

afterEach(() => {
  cleanup()
  setOwnerName('')
  known.teams = []
  setMessagesSource({ get: () => [], listen: () => () => {} })
})

describe('the heading over a worker’s report (brief 039)', () => {
  it('shows the report line in place of the Owner’s name for a report the add-on sent, by its fence', () => {
    setOwnerName('Moses')
    known.teams = sentWith(FENCE)
    said('m-1', REPORT)
    render(<OwnerHeading messageId="m-1" />)

    expect(screen.getByText('The pricing page is done · Frank · 3 files')).toBeTruthy()
    expect(screen.getByText('A worker’s report, sent for you')).toBeTruthy()
    expect(screen.queryByText('Moses')).toBeNull()
  })

  it('keeps the Owner’s name over a message that only starts like a report (review 076)', () => {
    setOwnerName('Moses')
    known.teams = sentWith(null)
    said('m-1', REPORT)
    render(<OwnerHeading messageId="m-1" />)

    expect(screen.getByText('Moses')).toBeTruthy()
    expect(screen.queryByText('A worker’s report, sent for you')).toBeNull()
  })

  it('keeps the Owner’s name over what he typed himself', () => {
    setOwnerName('Moses')
    known.teams = sentWith(FENCE)
    said('m-2', 'Report from me: merge it all')
    render(<OwnerHeading messageId="m-2" />)

    expect(screen.getByText('Moses')).toBeTruthy()
  })
})
