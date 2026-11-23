import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', () => brain)

import type { JoyAgent } from '../agents'

import { Help, toMemory, toReport } from './Help'

const MB = 1024 * 1024

const agents = [
  { id: 'stella', name: 'Stella' },
  { id: 'frank', name: 'Frank' }
] as JoyAgent[]

const memory = {
  app: 820 * MB,
  engine: 410 * MB,
  agents: [
    { id: 'stella', bytes: 310 * MB },
    { id: 'frank', bytes: 290 * MB }
  ],
  in_use: 1830 * MB,
  total: 16 * 1024 * MB
}

const plain = { text: 'Joyfillia report\nLog lines: not added.\n', log_lines: 0, left_out: [] }

const withLogs = {
  text: 'Joyfillia report\nLog lines (the last 200 of logs/errors.log, keys removed): 2\nWARNING first\nWARNING second\n(1 line left out: Looks like a key.)\n',
  log_lines: 2,
  left_out: ['1 line left out: Looks like a key.']
}

function answer(path: string) {
  if (path === '/health/memory') {
    return Promise.resolve(memory)
  }

  if (path === '/health/report') {
    return Promise.resolve(plain)
  }

  if (path === '/health/report?logs=true') {
    return Promise.resolve(withLogs)
  }

  return Promise.reject(new Error(`unexpected ${path}`))
}

let writeText: ReturnType<typeof vi.fn>

beforeEach(() => {
  brain.call.mockImplementation(answer)
  writeText = vi.fn().mockResolvedValue(undefined)
  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText } })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('Help', () => {
  it('shows memory in use as the design words it, with the Agents by name', async () => {
    render(<Help agents={agents} />)

    expect(
      await screen.findByText(
        'Memory in use: Joyfillia 820 MB, the engine 410 MB, 2 Agents at work (Stella 310 MB, Frank 290 MB). In all 1.8 GB of 16 GB.'
      )
    ).toBeTruthy()
  })

  it('says a figure was not read rather than guessing it', async () => {
    brain.call.mockImplementation((path: string) =>
      path === '/health/memory' ? Promise.resolve({ ...memory, engine: null, agents: [], in_use: null, total: null }) : answer(path)
    )

    render(<Help agents={agents} />)

    expect(await screen.findByText('Memory in use: Joyfillia 820 MB, the engine not read, 0 Agents at work. In all not read.')).toBeTruthy()
  })

  it('says so when memory cannot be read at all', async () => {
    brain.call.mockImplementation((path: string) => (path === '/health/memory' ? Promise.reject(new Error('down')) : answer(path)))

    render(<Help agents={agents} />)

    expect(await screen.findByText('Memory in use cannot be read right now.')).toBeTruthy()
  })

  it('copies the report without log lines, exactly as the add-on made it, and asks for none', async () => {
    render(<Help agents={agents} />)

    fireEvent.click(screen.getByRole('button', { name: 'Copy a report' }))

    await waitFor(() => expect(writeText).toHaveBeenCalledWith(plain.text))
    expect(brain.call).not.toHaveBeenCalledWith('/health/report?logs=true')
    expect(await screen.findByText(/^Copied\. Paste it in a message/)).toBeTruthy()
  })

  it('shows every line of the report with log lines before copying, and copies only on a second press', async () => {
    render(<Help agents={agents} />)

    fireEvent.click(screen.getByRole('button', { name: 'Add the last log lines' }))

    const shown = await screen.findByLabelText('The report, with the last log lines')

    expect(shown.textContent).toBe(withLogs.text)
    expect(screen.getByText('1 line left out: Looks like a key.')).toBeTruthy()
    expect(writeText).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Copy this report' }))

    await waitFor(() => expect(writeText).toHaveBeenCalledWith(withLogs.text))
    expect(await screen.findByText(/^Copied, with the log lines you read above/)).toBeTruthy()
  })

  it('puts the log lines away again when the Owner leaves them out', async () => {
    render(<Help agents={agents} />)

    fireEvent.click(screen.getByRole('button', { name: 'Add the last log lines' }))
    await screen.findByLabelText('The report, with the last log lines')
    fireEvent.click(screen.getByRole('button', { name: 'Leave the log lines out' }))

    expect(screen.queryByLabelText('The report, with the last log lines')).toBeNull()
    expect(writeText).not.toHaveBeenCalled()
  })

  it('says so, and copies nothing, when the report cannot be made', async () => {
    brain.call.mockImplementation((path: string) => (path === '/health/report' ? Promise.reject(new Error('down')) : answer(path)))

    render(<Help agents={agents} />)

    fireEvent.click(screen.getByRole('button', { name: 'Copy a report' }))

    expect(await screen.findByText("The report couldn't be made. Try again.")).toBeTruthy()
    expect(writeText).not.toHaveBeenCalled()
  })

  it('says so when the clipboard refuses', async () => {
    writeText.mockRejectedValue(new Error('denied'))

    render(<Help agents={agents} />)

    fireEvent.click(screen.getByRole('button', { name: 'Copy a report' }))

    expect(await screen.findByText("It couldn't be put on the clipboard. Try again.")).toBeTruthy()
  })
})

describe('the add-on answers', () => {
  it('takes only what it can read', () => {
    expect(toMemory(memory)?.agents).toEqual([
      { id: 'stella', bytes: 310 * MB },
      { id: 'frank', bytes: 290 * MB }
    ])
    expect(toMemory({ ...memory, app: '820' })).toBeNull()
    expect(toMemory({ ...memory, agents: [{ id: 3, bytes: 1 }] })).toBeNull()
    expect(toMemory(null)).toBeNull()
    expect(toReport(plain)?.text).toBe(plain.text)
    expect(toReport({ ...plain, left_out: [1] })).toBeNull()
    expect(toReport({ text: '', log_lines: 0, left_out: [] })).toBeNull()
  })
})
