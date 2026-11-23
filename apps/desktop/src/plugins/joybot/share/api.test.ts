import { describe, expect, it } from 'vitest'

import { toChecked, toLink } from './api'

describe('reading the check door', () => {
  it('is ready to publish only when the add-on said so, with a check and nothing in the way', () => {
    const wire = { check: 'c1', ok: true, files: 2, size: 10, left_out: ['.git'], names: [], findings: [], sentence: '' }

    expect(toChecked(wire)).toEqual({ check: 'c1', ok: true, files: 2, size: 10, leftOut: ['.git'], names: [], findings: [], sentence: '' })
    expect(toChecked({ ...wire, ok: 'yes' }).ok).toBe(false)
    expect(toChecked({ ...wire, check: undefined }).ok).toBe(false)
    expect(toChecked({ ...wire, names: ['a#b'] }).ok).toBe(false)
    expect(toChecked({ ...wire, findings: [{ id: 'f', path: 'x', line: 1, kind: 'key', waivable: true, sentence: 'Looks like a key.' }] }).ok).toBe(false)
  })

  it('reads anything not of its shape as nothing, never as a pass', () => {
    expect(toChecked({}).ok).toBe(false)
    expect(toChecked({ findings: [null, 5, { waivable: 'true' }] }).findings).toEqual([
      { id: '', path: '', inside: '', line: 0, kind: '', waivable: false, sentence: '' }
    ])
  })

  it('reads a link and the Workspace it came from', () => {
    expect(toLink({ id: 'a', title: 'T', url: 'http://127.0.0.1:1/a/', files: 1, size: 2, workspace_id: 7 })).toEqual({
      id: 'a', title: 'T', url: 'http://127.0.0.1:1/a/', files: 1, size: 2, workspaceId: 7
    })
    expect(toLink({ workspace_id: '7' }).workspaceId).toBeNull()
  })
})
