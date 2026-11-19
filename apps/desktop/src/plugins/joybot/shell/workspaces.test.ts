import { describe, expect, it } from 'vitest'

import type { Workspace } from '../brain/api'

import { mergeSaved } from './workspaces'

const workspace = (id: number, over: Partial<Workspace> = {}): Workspace => ({
  id,
  name: `W${id}`,
  memberIds: [],
  readerIds: [],
  memoryCount: 0,
  folder: null,
  tint: null,
  ...over
})

describe('mergeSaved', () => {
  it("is the engine's own list when nothing was saved lately", () => {
    const list = [workspace(1)]

    expect(mergeSaved(list, [])).toBe(list)
  })

  it('adds a Workspace the engine has not listed yet, after the ones it has', () => {
    expect(mergeSaved([workspace(1)], [workspace(2, { folder: 'D:\\cakes' })]).map(one => one.id)).toEqual([1, 2])
  })

  it('shows the folder that was just given, in the place the Workspace already had', () => {
    const merged = mergeSaved([workspace(1), workspace(2)], [workspace(1, { folder: 'D:\\shop' })])

    expect(merged.map(one => [one.id, one.folder])).toEqual([
      [1, 'D:\\shop'],
      [2, null]
    ])
  })

  it('gives way once the engine says the same, so later changes made elsewhere are seen', () => {
    const list = [workspace(1, { folder: 'D:\\shop', memberIds: ['frank'] })]

    expect(mergeSaved(list, [workspace(1, { folder: 'D:\\shop' })])).toBe(list)
  })
})
