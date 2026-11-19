import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindBrainApi, type Rest } from '../brain/api'

import { emailApi } from './email'

const rest = vi.fn()

beforeEach(() => {
  rest.mockReset()
  bindBrainApi(rest as unknown as Rest)
})

describe('emailApi', () => {
  it('lists the Agents that have their email tools', async () => {
    rest.mockResolvedValue({ connected: ['default', 'frank'] })

    expect(await emailApi.connected()).toEqual(['default', 'frank'])
    expect(rest).toHaveBeenCalledWith('/agents/email?profile=default', undefined)
  })

  it('reads an answer without a list as nobody', async () => {
    rest.mockResolvedValue({})

    expect(await emailApi.connected()).toEqual([])
  })

  it('gives one Agent its email tools and says whether anything changed', async () => {
    rest.mockResolvedValue({ agent: 'frank', connected: true, changed: true })

    expect(await emailApi.setConnected('frank', true)).toBe(true)
    expect(rest).toHaveBeenCalledWith('/agents/frank/email?profile=default', { method: 'PUT', body: { connected: true } })
  })

  it('takes them away', async () => {
    rest.mockResolvedValue({ agent: 'frank', connected: false, changed: false })

    expect(await emailApi.setConnected('frank', false)).toBe(false)
    expect(rest).toHaveBeenCalledWith('/agents/frank/email?profile=default', { method: 'PUT', body: { connected: false } })
  })

  it('never lets an Agent id reach into another path', async () => {
    rest.mockResolvedValue({ changed: false })
    await emailApi.setConnected('../budgets', true)

    expect(rest.mock.calls[0][0]).toBe('/agents/..%2Fbudgets/email?profile=default')
  })
})
