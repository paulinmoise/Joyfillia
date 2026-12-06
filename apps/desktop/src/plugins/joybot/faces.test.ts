// Brief 282, slice 6a: the face an Agent wears is one rule, read by the app's screens (agents.ts) and by main's Approval
// window (approval-door.ts), so the window shows the same mascot as the app.
import fs from 'node:fs'
import path from 'node:path'

import { describe, expect, it } from 'vitest'

import * as agents from './agents'
import { assignFaces, faceInList, isMascot, mascotFor } from './faces'

describe('faces', () => {
  it('imports nothing but the mascot names and the Chief of Staff\'s id, so main can read it', () => {
    const source = fs.readFileSync(path.join(__dirname, 'faces.ts'), 'utf8')

    expect([...source.matchAll(/^import .* from '([^']+)'/gm)].map(found => found[1]).sort()).toEqual(['./agentName', './ui/mascots/names'])
  })

  it('is the rule the app\'s screens use', () => {
    expect(agents.assignFaces).toBe(assignFaces)
    expect(agents.mascotFor).toBe(mascotFor)
  })

  it('gives an Agent in the engine\'s list the face the app gives it: saved first, no two alike, the Chief of Staff Stella', () => {
    const rows = [
      { name: 'default', ui_meta: {} },
      { name: 'frank', ui_meta: { joybot: { mascot: 'teta' } } },
      { name: 'zed', ui_meta: { joybot: { mascot: 'teta' } } },
      { name: 'ganza', ui_meta: null }
    ]

    expect(faceInList('default', rows)).toBe('stella')
    expect(faceInList('frank', rows)).toBe('teta')
    expect(faceInList('zed', rows)).not.toBe('teta')
    expect(faceInList('ganza', rows)).toBe('ganza')
    expect(faceInList('zed', rows)).toBe(assignFaces(rows.map(row => ({ id: row.name, saved: (row.ui_meta as { joybot?: { mascot?: string } } | null)?.joybot?.mascot }))).zed)
  })

  it('an Agent the list does not hold, or a list that is not one, wears its stable default', () => {
    expect(faceInList('frank', [])).toBe('frank')
    expect(faceInList('default', 'not a list' as never)).toBe('stella')
    expect(faceInList('someone', [{ name: 5 }, null] as never)).toBe(mascotFor('someone'))
  })

  it('a mascot is only a name on the fixed list', () => {
    expect(isMascot('frank')).toBe(true)
    expect(['Frank', '../frank', 'frank.svg', '', 5].map(isMascot)).toEqual([false, false, false, false, false])
  })
})
