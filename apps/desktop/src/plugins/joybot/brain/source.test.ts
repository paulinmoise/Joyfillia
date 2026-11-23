import { beforeEach, describe, expect, it, vi } from 'vitest'

import { brain } from '../i18n/en/brain'

import { bindBrainApi, brainApi, MEMORY_SOURCES, type Rest } from './api'

// Stage 4, phase 3: a Memory kept from a note changed outside Joyfillia comes from 'folder'.
describe('where a Memory came from', () => {
  let rest: ReturnType<typeof vi.fn>

  beforeEach(() => {
    rest = vi.fn()
    bindBrainApi(rest as unknown as Rest)
  })

  it('has words for every source, the folder among them', () => {
    expect(MEMORY_SOURCES).toContain('folder')

    for (const kind of MEMORY_SOURCES) {
      expect(brain.memory.source[kind]).toMatch(/\w/)
    }
  })

  it('reads a Memory kept from the folder as the folder\'s, not the Owner\'s', async () => {
    rest.mockResolvedValue({
      memories: [
        {
          id: 3,
          text: 'Birthday cake 27,000 RWF',
          layer: 'workspace',
          workspace_id: 2,
          recorded_by: 'folder',
          stated_by_owner: false,
          source_kind: 'folder',
          source_ref: '',
          recorded_at: '2026-11-23T09:00:00Z',
          edited_at: '2026-11-23T09:15:00Z',
          owner_reported: false
        }
      ]
    })

    const [memory] = await brainApi.memories({})

    expect(memory.sourceKind).toBe('folder')
    expect(memory.statedByOwner).toBe(false)
    expect(brain.memory.source[memory.sourceKind]).toBe(brain.memory.source.folder)
  })
})

// Stage 4, phase 3: a save sends back the version of the file it opened, so a note counts as the Owner's
// own hand only when what he opened is the note Joyfillia wrote.
describe('the version a file was opened at', () => {
  let rest: ReturnType<typeof vi.fn>

  beforeEach(() => {
    rest = vi.fn()
    bindBrainApi(rest as unknown as Rest)
  })

  const read = (text: string, opened: null | string) => ({
    path: 'brain/Prices.md',
    size: text.length,
    changed_at: '2026-11-23T09:00:00Z',
    kind: 'text',
    text,
    opened
  })

  it('sends back the version it last opened or saved, for that file only', async () => {
    rest.mockResolvedValueOnce(read('# Prices\n', 'v1'))
    expect((await brainApi.readFile(2, 'brain/Prices.md')).opened).toBe('v1')

    rest.mockResolvedValueOnce(read('# Prices\n- Cake\n', 'v2'))
    await brainApi.writeFile(2, 'brain/Prices.md', '# Prices\n- Cake\n')
    expect(rest).toHaveBeenLastCalledWith('/folders/file/write?profile=default', {
      method: 'POST',
      body: { workspace_id: 2, path: 'brain/Prices.md', text: '# Prices\n- Cake\n', new: false, opened: 'v1' }
    })

    rest.mockResolvedValueOnce(read('again', 'v3'))
    await brainApi.writeFile(2, 'brain/Prices.md', 'again')
    expect(rest.mock.lastCall?.[1].body.opened).toBe('v2')

    rest.mockResolvedValueOnce(read('x', 'w1'))
    await brainApi.writeFile(3, 'brain/Prices.md', 'x')
    expect(rest.mock.lastCall?.[1].body.opened).toBeNull()
  })
})
