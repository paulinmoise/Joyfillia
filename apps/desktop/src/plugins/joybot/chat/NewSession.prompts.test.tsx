import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

interface Saved {
  id: number
  workspaceId: number
  name: string
  words: string
  createdAt: string
  updatedAt: string
}

const h = vi.hoisted(() => ({ setDraft: vi.fn(async () => true), prompts: [] as Saved[] }))

// Only the message box is given: a prompt that sent anything would find nothing to send with.
vi.mock('@hermes/plugin-sdk', () => ({ host: { composer: { setDraft: h.setDraft } } }))
vi.mock('../prompts/usePrompts', () => ({ useWorkspaceOfFolder: () => ({ id: 1 }), useWorkspacePrompts: () => h.prompts }))

import { NewSession } from './NewSession'

const FOLDER = 'D:\\cakes'

const saved = (id: number, name: string, words: string): Saved => ({
  id,
  workspaceId: 1,
  name,
  words,
  createdAt: `2026-11-0${id}T08:00:00Z`,
  updatedAt: `2026-11-0${id}T08:00:00Z`
})

const starts = () => within(screen.getByRole('group', { name: 'Ways to start' })).getAllByRole('button').map(button => button.textContent)

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  h.prompts = []
})

describe('the saved prompts among the ways to start', () => {
  it("are the Workspace's four newest, after the four built ones", () => {
    h.prompts = [1, 2, 3, 4, 5, 6].map(id => saved(id, `Prompt ${id}`, `words ${id}`))
    render(<NewSession draft={{ agentId: 'teta', folder: FOLDER }} />)

    expect(starts()).toEqual([
      'Build a page',
      'Write a document',
      'Turn a spreadsheet into a dashboard',
      'Tidy this folder',
      'Prompt 6',
      'Prompt 5',
      'Prompt 4',
      'Prompt 3'
    ])
  })

  it('fill the message box with their words and send nothing', () => {
    h.prompts = [saved(1, 'Weekly order', 'Write the weekly order\nfor the bakery.')]
    render(<NewSession draft={{ agentId: 'teta', folder: FOLDER }} />)

    fireEvent.click(screen.getByRole('button', { name: 'Weekly order' }))

    expect(h.setDraft).toHaveBeenCalledTimes(1)
    expect(h.setDraft).toHaveBeenCalledWith(null, 'Write the weekly order\nfor the bakery.')
  })

  it('add nothing when the Workspace has none', () => {
    render(<NewSession draft={{ agentId: 'teta', folder: FOLDER }} />)

    expect(starts()).toHaveLength(4)
  })
})

describe('the way to rename and delete them', () => {
  const lines = () => screen.queryAllByRole('button', { name: 'Rename or delete prompts' })

  it('is one line, outside the ways to start, when there is a saved prompt', () => {
    h.prompts = [1, 2, 3, 4, 5, 6].map(id => saved(id, `Prompt ${id}`, `words ${id}`))
    render(<NewSession draft={{ agentId: 'teta', folder: FOLDER }} />)

    expect(lines()).toHaveLength(1)
    expect(screen.getByRole('group', { name: 'Ways to start' }).contains(lines()[0])).toBe(false)
  })

  it('is not there when there is none', () => {
    render(<NewSession draft={{ agentId: 'teta', folder: FOLDER }} />)

    expect(lines()).toHaveLength(0)
  })
})
