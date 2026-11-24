import { describe, expect, it } from 'vitest'

import { toChecked, toLink, toLiveLink, toLiveTarget } from './api'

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

describe('the calls the dialog makes', () => {
  it('checks without letting anything through, and lets one finding through per call', async () => {
    const sent: { path: string; body: unknown }[] = []
    const { bindBrainApi } = await import('../brain/api')
    const { shareApi } = await import('./api')
    bindBrainApi(async <T,>(path: string, opts?: { body?: unknown }) => {
      sent.push({ path, body: opts?.body })

      return { check: 'c', ok: true } as T
    })

    await shareApi.check(7, ['site'])
    await shareApi.checkAgain('c', 'f1')
    await shareApi.checkAgain('c')

    expect(sent.map(one => [one.path.split('?')[0], one.body])).toEqual([
      ['/online/links/check', { workspace_id: 7, chosen: ['site'] }],
      ['/online/links/check/again', { check: 'c', waive: 'f1' }],
      ['/online/links/check/again', { check: 'c' }]
    ])
    bindBrainApi(null)
  })
})

describe('reading the live doors', () => {
  it('reads what a port would show and a running link; anything else as nothing', () => {
    expect(toLiveTarget({ address: 'localhost:5173', port: 5173, program: 'node', path: '/usr/bin/node', password: 'plum-river-42' })).toEqual({
      address: 'localhost:5173', port: 5173, program: 'node', path: '/usr/bin/node', password: 'plum-river-42'
    })
    expect(toLiveTarget({ port: '5173', program: 5 })).toEqual({ address: '', port: 0, program: '', path: '', password: '' })
    expect(toLiveLink({ id: 'l', url: 'http://127.0.0.1:1/l/', ends_at: 99, hours: 2, title: 'T', address: 'localhost:5173', port: 5173, program: 'node', path: '/usr/bin/node', by: 'Frank', password: '' }))
      .toEqual({ id: 'l', url: 'http://127.0.0.1:1/l/', endsAt: 99, hours: 2, title: 'T', address: 'localhost:5173', port: 5173, program: 'node', path: '/usr/bin/node', by: 'Frank', password: '' })
    expect(toLiveLink({ ticket: 'live_x' })).not.toHaveProperty('ticket')
  })
})
