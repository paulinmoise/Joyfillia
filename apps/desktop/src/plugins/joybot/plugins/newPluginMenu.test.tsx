// Stage 6, phase 6 (brief 136): "New plugin…" in the Plugins menu opens the dialog for the Session on screen, and Start
// puts the Owner's request in its message box for its Agent.
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const hermes = vi.hoisted(() => ({
  goTo: vi.fn(),
  putInMessageBox: vi.fn(async (_words: string) => true),
  useAgents: () => ({ agents: [{ id: 'frank', name: 'Frank' }], reach: {} }),
  useConversationRows: () => [{ id: 'c1', cwd: '/work/bakery', profile: 'frank' }],
  useOpenConversationId: () => 'c1'
}))

vi.mock('../hermes', () => hermes)
vi.mock('../brain/useBrain', () => ({
  useWorkspaces: () => [{ id: 3, name: 'Bakery', folder: '/work/bakery', memberIds: ['frank'] }]
}))
vi.mock('./usePlugins', () => ({ usePlugins: () => ({ shelf: { plugins: [], unreadable: 0 }, unreachable: false }) }))

import { pluginBuilds as words } from '../i18n/en/plugins'

import { requestFor } from './NewPlugin'
import { PluginsTool } from './PluginTabs'

afterEach(cleanup)

describe('New plugin… in the Plugins menu', () => {
  it("opens the dialog, and Start puts the request in the Session's message box", async () => {
    render(<PluginsTool onShow={vi.fn()} />)
    fireEvent.click(screen.getByRole('button', { name: 'Plugins' }))
    fireEvent.click(within(screen.getByRole('menu')).getByRole('menuitem', { name: words.menuItem }))

    const dialog = await screen.findByRole('dialog', { name: words.title })

    expect(screen.queryByRole('menu')).toBeNull()
    expect(within(dialog).getByRole('radio', { name: 'Frank' }).getAttribute('aria-checked')).toBe('true')

    fireEvent.change(within(dialog).getByRole('textbox'), { target: { value: 'A list of cake orders' } })
    fireEvent.click(within(dialog).getByRole('button', { name: words.start }))

    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(hermes.putInMessageBox).toHaveBeenCalledWith(requestFor('A list of cake orders', 'simple'))
  })
})
