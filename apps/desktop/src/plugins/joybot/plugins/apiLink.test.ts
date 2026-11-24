// Stage 6, phase 7 (brief 137): the two doors of a plugin from a link, as the screens call them.
import { afterEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))

import { pluginsApi } from './api'

const COMMIT = 'a1b2c3d4e5f6a7b8c9d0a1b2c3d4e5f6a7b8c9d0'

const look = (over: Record<string, unknown> = {}) => ({
  plugin: {
    id: 'egg-timer',
    name: 'Egg timer',
    description: 'Counts down.',
    version: '1.1.0',
    kind: 'service',
    reach: { network: ['api.example.com'], account: null, files: [], checkout: null },
    actions: []
  },
  maker: 'git.example.org/ana/timer',
  came_from: 'link',
  commit: COMMIT,
  files: 3,
  size: 120,
  fingerprint: 'f'.repeat(64),
  update_of: '1.0.0',
  new: { network: ['api.example.com'], account: [], files: [], checkout: [] },
  removed: { network: [], account: [], files: [], checkout: [] },
  changed_actions: [],
  new_actions: [],
  choices: {},
  staged: '0123456789abcdef0123456789abcdef',
  ...over
})

afterEach(() => vi.clearAllMocks())

describe('a plugin from a link', () => {
  it('lookAtLink: POST /plugins/link/look with the address and the folder; the sheet gets the commit and the token', async () => {
    brain.call.mockResolvedValue(look({ update_of: null }))

    const looked = await pluginsApi.lookAtLink('https://git.example.org/ana/timer.git', 'plugins/timer')

    expect(brain.call).toHaveBeenCalledWith('/plugins/link/look', {
      method: 'POST',
      body: { address: 'https://git.example.org/ana/timer.git', folder: 'plugins/timer' }
    })
    expect(looked?.staged).toBe('0123456789abcdef0123456789abcdef')
    expect(looked?.cameFrom).toBe('link')
    expect(looked?.commit).toBe(COMMIT.slice(0, 12))
  })

  it('lookAtLink: an answer that cannot be read whole is null, so the sheet offers no Install', async () => {
    brain.call.mockResolvedValue(look({ staged: 'not a token' }))

    expect(await pluginsApi.lookAtLink('https://git.example.org/ana/timer.git', '')).toBeNull()
  })

  it('lookForUpdate: POST /plugins/<id>/update/look, the id as one piece; up to date says so with the commit', async () => {
    brain.call.mockResolvedValue({ up_to_date: true, commit: COMMIT })

    expect(await pluginsApi.lookForUpdate('egg/timer')).toEqual({ upToDate: true, commit: COMMIT })
    expect(brain.call).toHaveBeenCalledWith('/plugins/egg%2Ftimer/update/look', { method: 'POST' })
  })

  it('lookForUpdate: a newer commit comes back as the sheet, with the reach that is new', async () => {
    brain.call.mockResolvedValue(look())

    const found = await pluginsApi.lookForUpdate('egg-timer')

    expect(found.upToDate).toBe(false)
    expect(found.upToDate === false && found.look?.added.network).toEqual(['api.example.com'])
    expect(found.upToDate === false && found.look?.updateOf).toBe('1.0.0')
  })
})
