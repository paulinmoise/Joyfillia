// Brief 275, part B, slices 3 and 4 (drawing JF-32): the box in place of the message box of a conversation started in
// the home folder. Its words, and "New Session": the person's press is the only start.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ReadOnlyBox } from './ReadOnlyBox'

afterEach(cleanup)

describe('ReadOnlyBox', () => {
  it('says what JF-32 says, and starts nothing by itself', () => {
    const onNewSession = vi.fn(async () => {})
    render(<ReadOnlyBox onNewSession={onNewSession} />)

    expect(screen.getByText('You can read this here.')).toBeTruthy()
    expect(screen.getByText('It was started in your home folder. Start a new Session to go on.')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'New Session' })).toBeTruthy()
    expect(onNewSession).not.toHaveBeenCalled()
  })

  it('starts once per press, and not again while it runs', async () => {
    let finish: () => void = () => {}
    const onNewSession = vi.fn(() => new Promise<void>(resolve => { finish = resolve }))
    render(<ReadOnlyBox onNewSession={onNewSession} />)
    const button = screen.getByRole('button', { name: 'New Session' })

    fireEvent.click(button)
    fireEvent.click(button)
    expect(onNewSession).toHaveBeenCalledTimes(1)
    expect((button as HTMLButtonElement).disabled).toBe(true)

    await act(async () => finish())
    expect((button as HTMLButtonElement).disabled).toBe(false)
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('says so when it could not start, and can be pressed again', async () => {
    const onNewSession = vi.fn(async () => {
      throw new Error('the rename was refused')
    })

    render(<ReadOnlyBox onNewSession={onNewSession} />)

    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'New Session' })))
    expect(screen.getByRole('alert').textContent).toBe('Joyfillia could not start a new Session. Try again in a moment.')
    expect((screen.getByRole('button', { name: 'New Session' }) as HTMLButtonElement).disabled).toBe(false)
  })
})
