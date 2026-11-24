import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { t } from '../i18n'

import { InstallSheet } from './InstallSheet'
import { parseLook } from './sheetApi'

const words = t.installSheet
const FINGERPRINT = 'ab'.repeat(32)

/** What `/online/sync/look` answers: stage 6's sheet facts for a synced or shared copy. */
const wire = (over: Record<string, unknown>) => ({
  plugin: {
    id: 'jam-jar',
    name: 'Jam jar',
    description: 'Jars.',
    version: '1.0.0',
    start: 'index.html',
    kind: 'simple',
    reach: { network: [], account: null, files: [], checkout: null },
    actions: [{ name: 'add_jar', says: 'Add a jar', input: {}, output: {}, changes: true }]
  },
  commit: FINGERPRINT,
  files: 3,
  size: 120,
  fingerprint: 'f'.repeat(64),
  update_of: null,
  new: { network: [], account: [], files: [], checkout: [] },
  removed: { network: [], account: [], files: [], checkout: [] },
  changed_actions: [],
  new_actions: [],
  choices: { add_jar: 'asks_first' },
  staged: 'a1b2c3d4e5f60718293a4b5c6d7e8f90',
  ...over
})

function show(over: Record<string, unknown>) {
  const look = parseLook(wire(over))

  expect(look).not.toBeNull()
  render(<InstallSheet busy={false} look={look} onCancel={vi.fn()} onInstall={vi.fn()} />)
}

describe('the install sheet, for a plugin from sync (stage 7, phase 14b)', () => {
  afterEach(cleanup)

  it('says a synced plugin is from the other computer, and shows no fingerprint as a commit', () => {
    show({ came_from: 'sync', maker: 'Your other computer' })
    expect(screen.getByText(words.fromOtherComputer)).toBeTruthy()
    expect(screen.queryByText(words.commit(FINGERPRINT.slice(0, 12)))).toBeNull()
  })

  it('frames the sender of a shared plugin apart from its own words', () => {
    show({ came_from: 'shared', maker: 'ana@example.test' })
    const sender = screen.getByText('ana@example.test')

    expect(sender.tagName).toBe('Q')
    expect(sender.parentElement?.textContent).toBe(`${words.sharedBy} ana@example.test`)
    expect(screen.queryByText(words.by('ana@example.test'))).toBeNull()
  })

  it('reads no source the shelf does not name', () => {
    expect(parseLook(wire({ came_from: 'elsewhere', maker: 'x' }))).toBeNull()
  })
})
