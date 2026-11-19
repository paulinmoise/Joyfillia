import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const sdk = vi.hoisted(() => ({ setDraft: vi.fn(async () => true) }))

vi.mock('@hermes/plugin-sdk', () => ({ host: { composer: { setDraft: sdk.setDraft } } }))

import { setLooks } from '../looks'

import { NewSession } from './NewSession'

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  setLooks({})
})

describe('a Session before its first message', () => {
  it('asks what to make, and says who will make it by the name the Owner gave', () => {
    setLooks({ keza: { name: 'Frank', mascot: 'frank' } })
    render(<NewSession draft={{ agentId: 'keza', folder: 'D:\\cakes' }} />)

    expect(screen.getByRole('heading', { name: 'What should we make?' })).toBeTruthy()
    expect(screen.getByText(/^Say it in your own words\. Frank works inside this Workspace’s folder/)).toBeTruthy()
  })

  it('names an Agent nobody named by its id, and the first Agent as the Chief of Staff', () => {
    render(<NewSession draft={{ agentId: 'teta', folder: 'D:\\cakes' }} />)
    expect(screen.getByText(/Teta works inside/)).toBeTruthy()

    cleanup()
    render(<NewSession draft={{ agentId: 'default', folder: 'D:\\cakes' }} />)
    expect(screen.getByText(/Stella works inside/)).toBeTruthy()
  })

  it('promises nothing the app does not hold yet', () => {
    const { container } = render(<NewSession draft={{ agentId: 'teta', folder: 'D:\\cakes' }} />)

    expect(container.textContent ?? '').not.toMatch(/asks before/i)
  })

  it('puts the first words of a start in the message box and sends nothing', () => {
    render(<NewSession draft={{ agentId: 'teta', folder: 'D:\\cakes' }} />)

    fireEvent.click(screen.getByRole('button', { name: 'Build a page' }))
    expect(sdk.setDraft).toHaveBeenLastCalledWith(null, 'Build a page for ')

    fireEvent.click(screen.getByRole('button', { name: 'Tidy this folder' }))
    expect(sdk.setDraft).toHaveBeenLastCalledWith(null, 'Look through this folder and tell me how you would tidy it. Change nothing yet.')
    expect(screen.getAllByRole('button')).toHaveLength(4)
  })
})
