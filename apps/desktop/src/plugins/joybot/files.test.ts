import { describe, expect, it } from 'vitest'

import { changedToday, fileRows, matchingFiles, newFilePath, sizeLabel } from './files'

const file = (path: string, changedAt = '2026-11-20T08:00:00Z', size = 10) => ({ path, size, changedAt })

const FILES = [file('site/index.html'), file('logo.png'), file('site/css/style.css'), file('notes/Price list.md'), file('Brand.md')]

describe('fileRows', () => {
  it('puts folders first, then files, by name, each folder followed by what is in it', () => {
    expect(fileRows(FILES).map(row => `${'  '.repeat(row.depth)}${row.kind === 'folder' ? `${row.name}/ ${row.count}` : row.name}`)).toEqual([
      'notes/ 1',
      '  Price list.md',
      'site/ 2',
      '  css/ 1',
      '    style.css',
      '  index.html',
      'Brand.md',
      'logo.png'
    ])
  })

  it('leaves out what is in a folded folder, and keeps its count', () => {
    const rows = fileRows(FILES, new Set(['site/']))

    expect(rows.map(row => row.path)).toEqual(['notes/', 'notes/Price list.md', 'site/', 'Brand.md', 'logo.png'])
    expect(rows[2]).toMatchObject({ kind: 'folder', count: 2 })
  })

  it('is nothing for an empty folder', () => {
    expect(fileRows([])).toEqual([])
  })
})

describe('matchingFiles', () => {
  it('keeps the files whose path holds every word typed, whatever the capitals', () => {
    expect(matchingFiles(FILES, 'SITE css').map(found => found.path)).toEqual(['site/css/style.css'])
    expect(matchingFiles(FILES, 'price').map(found => found.path)).toEqual(['notes/Price list.md'])
    expect(matchingFiles(FILES, '  ')).toHaveLength(FILES.length)
    expect(matchingFiles(FILES, 'nothing like it')).toEqual([])
  })
})

describe('changedToday', () => {
  it("goes by the computer's own day", () => {
    const now = new Date(2026, 10, 20, 15, 0)

    expect(changedToday(file('a', new Date(2026, 10, 20, 0, 5).toISOString()), now)).toBe(true)
    expect(changedToday(file('a', new Date(2026, 10, 19, 23, 55).toISOString()), now)).toBe(false)
  })
})

describe('sizeLabel', () => {
  it('reads in the unit that fits', () => {
    expect([812, 14_336, 2_411_725].map(sizeLabel)).toEqual(['812 B', '14 KB', '2.3 MB'])
  })
})

describe('newFilePath', () => {
  it('takes a name, with folders, and tidies its slashes and spaces', () => {
    expect(newFilePath('  notes \\ week 1.md ')).toBe('notes/week 1.md')
    expect(newFilePath('plan.md')).toBe('plan.md')
  })

  it('takes nothing that leads out of the folder or that no computer takes as a name', () => {
    expect(['', '  ', '../x.md', 'a/../../x', './x', 'what?.md', 'C:\\x.md'].map(newFilePath)).toEqual([null, null, null, null, null, null, null])
  })
})
