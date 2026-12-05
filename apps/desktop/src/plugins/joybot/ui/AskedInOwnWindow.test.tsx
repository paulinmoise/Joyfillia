// Brief 282, slice 5: an Approval card in the app's window says where it is answered, and brings that window forward.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { AskedInOwnWindow } from './AskedInOwnWindow'

const NOT_THERE = "Joyfillia's own window does not have this question. It may have been answered already; if not, try again in a moment."

function withBridge(answer: () => Promise<'none' | 'refused' | 'shown'>) {
  const showApprovalQuestion = vi.fn(answer)
  window.hermesDesktop = { ...(window.hermesDesktop ?? {}), showApprovalQuestion } as typeof window.hermesDesktop

  return showApprovalQuestion
}

afterEach(() => {
  cleanup()
  delete (window.hermesDesktop as { showApprovalQuestion?: unknown } | undefined)?.showApprovalQuestion
})

describe('AskedInOwnWindow', () => {
  it('says the question is asked in Joyfillia\'s own window, and answers nothing', () => {
    const show = withBridge(async () => 'shown')
    render(<AskedInOwnWindow />)

    expect(screen.getByText('Joyfillia asks you in its own window.')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Show the question' })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /allow|approve|run|decline|reject/i })).toBeNull()
    expect(show).not.toHaveBeenCalled()
  })

  it('"Show the question" asks main to bring its window forward, with nothing in the call', async () => {
    const show = withBridge(async () => 'shown')
    render(<AskedInOwnWindow />)

    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Show the question' })) })
    expect(show).toHaveBeenCalledTimes(1)
    expect(show.mock.calls[0]).toEqual([])
    expect(screen.queryByRole('alert')).toBeNull()
  })

  // The Owner's correction 3, case (a): the app's window shows a card that main's door does not hold.
  it('tells the person when Joyfillia\'s own window has no such question, or the call fails, or there is no bridge', async () => {
    for (const answer of [async () => 'none' as const, async () => 'refused' as const, async () => { throw new Error('gone') }]) {
      withBridge(answer)
      render(<AskedInOwnWindow />)
      await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Show the question' })) })
      expect(screen.getByRole('alert').textContent).toBe(NOT_THERE)
      cleanup()
    }

    delete (window.hermesDesktop as { showApprovalQuestion?: unknown } | undefined)?.showApprovalQuestion
    render(<AskedInOwnWindow />)
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Show the question' })) })
    expect(screen.getByRole('alert').textContent).toBe(NOT_THERE)
  })

  it('asks once while a call is on its way', async () => {
    let finish: (answer: 'shown') => void = () => {}
    const show = withBridge(() => new Promise(resolve => { finish = resolve }))
    render(<AskedInOwnWindow />)
    const button = screen.getByRole('button', { name: 'Show the question' })

    fireEvent.click(button)
    fireEvent.click(button)
    expect(show).toHaveBeenCalledTimes(1)
    expect((button as HTMLButtonElement).disabled).toBe(true)
    await act(async () => { finish('shown') })
    expect((button as HTMLButtonElement).disabled).toBe(false)
  })
})
