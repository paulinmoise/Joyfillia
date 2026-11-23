import { act, cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', () => brain)

import { askLicence, forgetLicence, refusalBefore, useLicence, useLicenceFor } from './useLicence'

const answer = (used: number | null, limit: number | null, may = true, sentence: null | string = null) => ({ used, limit, may, sentence })

const wire = (workspaces = answer(2, 3)) => ({
  pro: false,
  workspaces,
  agents: answer(1, 4),
  sessions: answer(null, 5),
  workers: answer(null, 3)
})

function Reader({ on }: { on?: number }) {
  const licence = useLicence(on)

  return <p>{licence ? `${licence.workspaces.used} of ${licence.workspaces.limit}` : 'unknown'}</p>
}

beforeEach(forgetLicence)

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('askLicence', () => {
  it('asks the add-on, and hands the sessions and workers it is asked about in', async () => {
    brain.call.mockResolvedValue(wire())

    await askLicence({ openSessions: 4, workers: 2 })

    expect(brain.call).toHaveBeenCalledWith('/licence?open_sessions=4&workers=2')
  })

  it('asks for the counts it does not need to be told when nothing is handed in', async () => {
    brain.call.mockResolvedValue(wire())

    await askLicence()

    expect(brain.call).toHaveBeenCalledWith('/licence')
  })

  it('answers null, never throws, when the add-on cannot be asked or answers with something else', async () => {
    brain.call.mockRejectedValueOnce(new Error('the Brain was not started'))
    expect(await askLicence()).toBeNull()

    brain.call.mockResolvedValueOnce({ pro: 'maybe' })
    expect(await askLicence()).toBeNull()
  })
})

describe('useLicence', () => {
  it('is unknown until the add-on has answered, then reads its answer', async () => {
    brain.call.mockResolvedValue(wire())
    render(<Reader />)

    expect(screen.getByText('unknown')).toBeTruthy()
    await waitFor(() => expect(screen.getByText('2 of 3')).toBeTruthy())
  })

  it('asks again when what it was told to watch changes, so the line moves when a Workspace is made', async () => {
    brain.call.mockResolvedValue(wire())
    const shown = render(<Reader on={2} />)
    await waitFor(() => expect(screen.getByText('2 of 3')).toBeTruthy())

    brain.call.mockResolvedValue(wire(answer(3, 3, false, 'On Free, you can have 3 Workspaces. Get Pro for more.')))
    await act(async () => shown.rerender(<Reader on={3} />))

    await waitFor(() => expect(screen.getByText('3 of 3')).toBeTruthy())
  })

  it('keeps the last answer when a later one cannot be had', async () => {
    brain.call.mockResolvedValueOnce(wire())
    const shown = render(<Reader on={1} />)
    await waitFor(() => expect(screen.getByText('2 of 3')).toBeTruthy())

    brain.call.mockRejectedValue(new Error('down'))
    await act(async () => shown.rerender(<Reader on={2} />))

    expect(screen.getByText('2 of 3')).toBeTruthy()
  })
})

describe('refusalBefore', () => {
  const FULL = 'On Free, you can have 4 Agents, the Chief of Staff included. Get Pro for more.'

  it("gives the add-on's sentence when a step it is asked about may not run", async () => {
    brain.call.mockResolvedValue({ ...wire(), agents: answer(4, 4, false, FULL) })

    expect(await refusalBefore('agents')).toBe(FULL)
  })

  it('gives the sentence for the open Sessions it is told of', async () => {
    const sentence = 'On Free, a Workspace has 5 open Sessions. Close one, or get Pro.'
    brain.call.mockResolvedValue({ ...wire(), sessions: answer(5, 5, false, sentence) })

    expect(await refusalBefore('sessions', { openSessions: 5 })).toBe(sentence)
    expect(brain.call).toHaveBeenCalledWith('/licence?open_sessions=5')
  })

  it('lets the step go on when there is room, and when the add-on cannot be asked', async () => {
    brain.call.mockResolvedValueOnce(wire())
    expect(await refusalBefore('agents')).toBeNull()

    brain.call.mockRejectedValueOnce(new Error('down'))
    expect(await refusalBefore('agents')).toBeNull()
  })
})

describe('useLicenceFor', () => {
  function Sessions({ open }: { open: number }) {
    const licence = useLicenceFor({ openSessions: open })

    return <p>{licence ? (licence.sessions.may ? 'room' : licence.sessions.sentence) : 'unknown'}</p>
  }

  it('asks with the count it is given, and again when the count changes', async () => {
    brain.call.mockResolvedValue({ ...wire(), sessions: answer(4, 5) })
    const shown = render(<Sessions open={4} />)
    await waitFor(() => expect(screen.getByText('room')).toBeTruthy())
    expect(brain.call).toHaveBeenCalledWith('/licence?open_sessions=4')

    brain.call.mockResolvedValue({ ...wire(), sessions: answer(5, 5, false, 'On Free, a Workspace has 5 open Sessions. Close one, or get Pro.') })
    await act(async () => shown.rerender(<Sessions open={5} />))

    await waitFor(() => expect(screen.getByText(/5 open Sessions/)).toBeTruthy())
    expect(brain.call).toHaveBeenLastCalledWith('/licence?open_sessions=5')
  })
})
