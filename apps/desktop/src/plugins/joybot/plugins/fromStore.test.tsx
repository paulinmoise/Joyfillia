// Stage 7, phase 14a, send back 1 (brief 131, review 133): a plugin from the store is said to come from the
// store in Joyfillia's own words, never with the bare "by <maker>" line Joyfillia's own plugins carry.
import { act, cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))
const shelf = vi.hoisted(() => ({ usePlugins: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))
vi.mock('./usePlugins', () => shelf)
vi.mock('../shell/place', () => ({ usePlace: () => 'home' }))
vi.mock('../shell/workspaces', () => ({ useAllWorkspaces: () => [] }))

import { closeAllPlugins, openPlugin, type Plugin, pluginsApi, pluginsOpen } from './api'
import { InstallSheet } from './InstallSheet'
import { pluginHeading } from './PluginTabs'
import { parseLook } from './sheetApi'
import { Shelf } from './Shelf'

const STORE_PLUGIN: Plugin = {
  id: 'booking',
  name: 'Booking calendar',
  description: 'Bookings.',
  version: '1.0.0',
  kind: 'simple',
  reach: { network: [], account: null, files: [], checkout: null },
  actions: [],
  maker: 'Kagabo Studio',
  cameFrom: 'store',
  link: '',
  commit: 'a'.repeat(64),
  installedAt: '',
  updatedAt: ''
}

const sheet = {
  plugin: {
    id: 'booking',
    name: 'Booking calendar',
    description: 'Bookings.',
    version: '1.0.0',
    start: 'index.html',
    kind: 'simple',
    reach: { network: [], account: null, files: [], checkout: null },
    actions: []
  },
  maker: 'Kagabo Studio',
  came_from: 'store',
  commit: 'a'.repeat(64),
  files: 2,
  size: 100,
  fingerprint: 'f'.repeat(64),
  update_of: null,
  new: { network: [], account: [], files: [], checkout: [] },
  removed: { network: [], account: [], files: [], checkout: [] },
  changed_actions: [],
  new_actions: [],
  choices: {},
  staged: 'a1b2c3d4e5f60718293a4b5c6d7e8f90'
}

afterEach(() => {
  cleanup()
  closeAllPlugins()
  vi.clearAllMocks()
})

describe('a plugin from the store says so in Joyfillia’s words', () => {
  it('on the install sheet', () => {
    render(<InstallSheet look={parseLook(sheet)} onCancel={vi.fn()} onInstall={vi.fn()} />)

    expect(screen.getByText('From the store, by Kagabo Studio')).toBeTruthy()
    expect(screen.queryByText('by Kagabo Studio')).toBeNull()
  })

  it('on the Plugins page', () => {
    shelf.usePlugins.mockReturnValue({
      shelf: { plugins: [STORE_PLUGIN], unreadable: 0 },
      unreachable: false,
      refresh: vi.fn()
    })
    render(<Shelf />)

    expect(screen.getByText('From the store, by Kagabo Studio · version 1.0.0')).toBeTruthy()
  })

  it('in the heading of its tab', async () => {
    brain.call.mockResolvedValueOnce({ plugins: [{ ...STORE_PLUGIN, came_from: 'store', actions: [] }], paused: false })
    await act(async () => {
      await pluginsApi.list()
    })
    act(() => openPlugin('booking'))

    expect(pluginHeading(pluginsOpen()).note).toBe('Plugin from the store, by Kagabo Studio')
  })
})
