import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindBrainApi, type Rest } from '../brain/api'

import { staffApi } from './api'

const rest = vi.fn()

beforeEach(() => {
  rest.mockReset()
  bindBrainApi(rest as unknown as Rest)
})

describe('staffApi', () => {
  it("reads the Company's names", async () => {
    rest.mockResolvedValue({ company: { name: 'Kigali Bakes', owner: 'Moses', owner_email: 'moses@example.com' } })

    expect(await staffApi.company()).toEqual({ name: 'Kigali Bakes', owner: 'Moses', ownerEmail: 'moses@example.com' })
    expect(rest).toHaveBeenCalledWith('/company?profile=default', undefined)
  })

  it('sends only the names that are given', async () => {
    rest.mockResolvedValue({ company: { name: 'Kigali Bakes', owner: '', owner_email: '' } })

    expect(await staffApi.setCompany({ name: 'Kigali Bakes', ownerEmail: '' })).toEqual({ name: 'Kigali Bakes', owner: '', ownerEmail: '' })
    expect(rest).toHaveBeenCalledWith('/company?profile=default', { method: 'PUT', body: { name: 'Kigali Bakes', owner_email: '' } })
  })

  it('fetches what one Agent is to be told about itself', async () => {
    rest.mockResolvedValue({ text: '# Frank', replace: true, current: false })

    expect(await staffApi.soul('frank')).toEqual({ text: '# Frank', replace: true, current: false })
    expect(rest).toHaveBeenCalledWith('/staff/frank/soul?profile=default', undefined)
  })

  it('asks whether the Owner has been through the first run', async () => {
    rest.mockResolvedValue({ done: false })

    expect(await staffApi.setup()).toBe(false)
    expect(rest).toHaveBeenCalledWith('/setup?profile=default', undefined)
  })

  it('takes only a plain yes for a first run that is done', async () => {
    rest.mockResolvedValue({})

    expect(await staffApi.setup()).toBe(false)
  })

  it('marks the first run done', async () => {
    rest.mockResolvedValue({ done: true })

    expect(await staffApi.setSetupDone(true)).toBe(true)
    expect(rest).toHaveBeenCalledWith('/setup?profile=default', { method: 'PUT', body: { done: true } })
  })

  it('never lets an Agent id reach into another path', async () => {
    rest.mockResolvedValue({ text: '', replace: false, current: false })
    await staffApi.soul('../budgets')

    expect(rest.mock.calls[0][0]).toBe('/staff/..%2Fbudgets/soul?profile=default')
  })
})
