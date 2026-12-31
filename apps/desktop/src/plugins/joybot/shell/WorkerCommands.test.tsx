import { act, cleanup, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as TeamApi from '../team/api'
import type { WorkerCommands as Answer, TeamWorker } from '../team/api'

const api = vi.hoisted(() => ({ commands: vi.fn() }))

vi.mock('../team/api', async original => ({ ...(await original<typeof TeamApi>()), teamApi: { commands: api.commands } }))

import { WorkerCommands } from './WorkerCommands'

const worker = (over: Partial<TeamWorker> = {}): TeamWorker => ({
  position: 2,
  agent: 'shema',
  title: 'Questions page',
  copy: 'mission-7-2',
  copyEnded: null,
  status: 'running',
  failedReason: null,
  ...over
})

const ran = (id: string, command: string, output = '', over: object = {}) => ({ id, command, output, running: false, failed: false, refused: false, ...over })
const answer = (commands: Answer['commands'], onPlan = false): Answer => ({ onPlan, commands })

/** The pane, and the next answer of the team's own poll: a new list, with that worker in it. */
function pane(first: TeamWorker = worker()) {
  const drawn = (one: TeamWorker) => <WorkerCommands missionId={7} name="Shema" poll={{}} worker={one} />
  const { container, rerender } = render(drawn(first))

  return { container, poll: (one: TeamWorker = first) => act(async () => rerender(drawn(one))) }
}

const log = () => screen.getByRole('log', { name: 'Shema’s commands' })
const FIRST_KEY = 'No command to show yet.'
const FIRST_PLAN = 'No command to show yet. A worker on your plan shows its commands when it has finished.'
const NONE = 'It ran no command.'
const UNREADABLE = 'Its commands cannot be read now.'

beforeEach(() => {
  api.commands.mockResolvedValue(answer([]))
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  api.commands.mockReset()
})

describe('a worker’s commands in its pane', () => {
  it('shows each command with what it printed, the newest at the foot', async () => {
    api.commands.mockResolvedValue(answer([ran('1', 'npm run build', 'built 3 pages'), ran('2', 'npm test', '1 failed', { failed: true }), ran('3', 'npm run dev', '', { running: true })]))
    pane()

    await waitFor(() => expect(within(log()).getByText('built 3 pages')).toBeTruthy())
    expect(api.commands).toHaveBeenCalledWith(7, 2)
    expect(log().textContent).toBe('$ npm run buildbuilt 3 pages$ npm testDid not work1 failed$ npm run devRunning')
  })

  it('shows a command that was not let through as not run', async () => {
    api.commands.mockResolvedValue(answer([ran('1', 'git push', 'Not allowed, so it was not run.', { failed: true, refused: true })]))
    pane()

    await waitFor(() => expect(log().textContent).toBe('$ git pushNot runNot allowed, so it was not run.'))
  })

  it('takes no typing: nothing in it can be pressed or written in', async () => {
    api.commands.mockResolvedValue(answer([ran('1', 'npm run build', 'built')]))
    const { container } = pane()

    await waitFor(() => expect(screen.getByText('built')).toBeTruthy())
    expect(container.querySelectorAll('input, textarea, button, select, a, [contenteditable], [role="textbox"]')).toHaveLength(0)
  })

  it('draws what a command printed as text, never as a page or a sign to act on', async () => {
    const printed = '<img src=x onerror=alert(1)><b>bold</b> [U+001B][31mred \u001b[31mraw'

    api.commands.mockResolvedValue(answer([ran('1', 'cat <i>page</i>', printed)]))
    const { container } = pane()

    await waitFor(() => expect(container.querySelector('pre')?.textContent).toBe(printed))
    expect(container.querySelectorAll('img, b, i')).toHaveLength(0)
    expect(container.querySelector('pre')?.children).toHaveLength(0)
  })

  it('says there is none yet, and that the plan’s come at the end only for a worker on the plan', async () => {
    pane()
    await waitFor(() => expect(screen.getByText(FIRST_KEY)).toBeTruthy())
    cleanup()

    api.commands.mockResolvedValue(answer([], true))
    pane()
    await waitFor(() => expect(screen.getByText(FIRST_PLAN)).toBeTruthy())
  })

  it('says a finished worker ran none', async () => {
    pane(worker({ status: 'done' }))

    await waitFor(() => expect(screen.getByText(NONE)).toBeTruthy())
  })

  it('says when they cannot be read, and keeps what it last showed', async () => {
    api.commands.mockResolvedValueOnce(answer([ran('1', 'npm run build', 'built')]))
    const { poll } = pane()
    await waitFor(() => expect(screen.getByText('built')).toBeTruthy())

    api.commands.mockResolvedValueOnce(null)
    await poll()
    await waitFor(() => expect(screen.getByText(UNREADABLE)).toBeTruthy())
    expect(screen.getByText('built')).toBeTruthy()

    api.commands.mockRejectedValueOnce(new Error('no answer'))
    await poll()
    expect(screen.getByText(UNREADABLE)).toBeTruthy()

    api.commands.mockResolvedValueOnce(answer([ran('1', 'npm run build', 'built'), ran('2', 'npm test', 'passed')]))
    await poll()
    await waitFor(() => expect(screen.getByText('passed')).toBeTruthy())
    expect(screen.queryByText(UNREADABLE)).toBeNull()
  })
})

describe('how often a pane asks', () => {
  it('asks once for each answer of the team’s own poll while the worker works', async () => {
    const { poll } = pane()

    for (let asked = 1; asked <= 20; asked += 1) {
      await waitFor(() => expect(api.commands).toHaveBeenCalledTimes(asked))
      await poll()
    }
  })

  it('never asks while its last ask is still out', async () => {
    let come: (value: Answer) => void = () => undefined

    api.commands.mockImplementationOnce(() => new Promise<Answer>(resolve => (come = resolve)))
    const { poll } = pane()
    await poll()
    await poll()
    expect(api.commands).toHaveBeenCalledTimes(1)

    await act(async () => come(answer([ran('1', 'npm test', 'passed')])))
    expect(screen.getByText('passed')).toBeTruthy()
    await poll()
    expect(api.commands).toHaveBeenCalledTimes(2)
  })

  it('asks for one more minute after a worker finished, then no more until its state changes', async () => {
    api.commands.mockResolvedValue(answer([ran('1', 'npm test', 'passed')]))
    const { poll } = pane(worker({ status: 'done' }))

    for (let answers = 0; answers < 30; answers += 1) {
      await poll()
    }

    expect(api.commands).toHaveBeenCalledTimes(12)
    await poll(worker({ status: 'done', copyEnded: 'merged' }))
    expect(api.commands).toHaveBeenCalledTimes(13)
  })

  it('goes on asking for a finished worker on the plan until its commands come', async () => {
    api.commands.mockResolvedValue(answer([], true))
    const { poll } = pane(worker({ status: 'done' }))

    for (let answers = 0; answers < 30; answers += 1) {
      await poll()
    }

    expect(api.commands).toHaveBeenCalledTimes(31)
    api.commands.mockResolvedValue(answer([ran('1', 'git status', 'nothing to save')], true))
    await poll()
    await waitFor(() => expect(screen.getByText('nothing to save')).toBeTruthy())
  })

  it('counts an answer that could not be read as none', async () => {
    api.commands.mockResolvedValue(null)
    const { poll } = pane(worker({ status: 'done' }))

    for (let answers = 0; answers < 15; answers += 1) {
      await poll()
    }

    expect(api.commands).toHaveBeenCalledTimes(16)
  })
})
