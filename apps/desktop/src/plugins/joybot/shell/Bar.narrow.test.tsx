/**
 * Brief 403, item 3: in a narrow window the bar is two rows, the face and title beside the window
 * buttons and the buttons under them. The test runner draws no stylesheet, so this pins what the
 * stylesheet hangs on, and reads shell.css as text.
 */
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('../hermes', () => ({ goTo: vi.fn() }))
vi.mock('./place', () => ({ usePlace: () => 'home' }))
vi.mock('./workspaces', () => ({ useAllWorkspaces: () => [] }))
vi.mock('../face', () => ({ AgentFace: () => <span data-testid="face" /> }))

import { Bar } from './Bar'

afterEach(cleanup)

const here = dirname(fileURLToPath(import.meta.url))
const source = (...path: string[]) => readFileSync(join(here, ...path), 'utf8')

const tools = { shown: 'preview' as const, previews: 1, files: true, onShow: vi.fn() }
const session = { title: 'A long title', agentId: 'frank', note: 'A note' }

const bar = (waiting = 0) =>
  render(
    <Bar conversationId={null} onList={vi.fn()} onSearch={vi.fn()} path="/c-1" session={session} tools={tools} waiting={waiting} />
  ).container.querySelector('[data-joy-bar]')!

const names = (scope: Element) => [...scope.querySelectorAll('button')].map(button => button.getAttribute('aria-label'))

describe('the bar in a narrow window', () => {
  it('holds the face and title apart from the buttons, which keep their order and their names', () => {
    const header = bar()
    const name = header.querySelector('[data-joy-bar-name]')!

    expect(name.contains(screen.getByRole('heading', { name: 'A long title' }))).toBe(true)
    expect(name.contains(screen.getByTestId('face'))).toBe(true)
    expect(name.querySelector('button')).toBeNull()
    expect(names(header.querySelector('[data-joy-bar-buttons]')!)).toEqual([
      'Preview',
      'Files',
      'Terminal',
      'Plugins',
      'Quick actions',
      'Inbox'
    ])
    expect(header.querySelector('[data-joy-bar-list]')).toBeTruthy()
  })

  it('marks the words that may go, and gives Inbox a picture for when its word is gone', () => {
    const words = (header: Element) => [...header.querySelectorAll('[data-joy-word]')].map(word => word.getAttribute('data-joy-word'))
    const idle = bar()

    expect(words(idle)).toEqual(['tool', 'search', 'inbox'])
    expect(idle.querySelector('[data-joy-inbox-icon]')).toBeTruthy()

    cleanup()
    // With something waiting, its number stands for it: no picture beside it.
    expect(bar(2).querySelector('[data-joy-inbox-icon]')).toBeNull()
  })

  it('has one height for the header, the bar and the top of the panel, and one place for the break', () => {
    const css = source('..', 'ui', 'shell.css')

    expect(css).toMatch(/--joy-head: 78px;/)
    expect(css).toMatch(/@media \(max-width: 859px\) \{\s*:root \{\s*--joy-head: 118px;/)
    expect(css.match(/max-width: 859px\)/g)).toHaveLength(1)
    expect(css).toMatch(/height: var\(--joy-head\) !important;/)
    expect(source('Bar.tsx')).toContain('h-[calc(var(--joy-head,78px)-24px)]')
    expect(source('ToolPanel.tsx')).toContain('top-[calc(var(--joy-head,78px)+12px)]')
  })
})
