import { describe, expect, it } from 'vitest'

import type { Workspace } from './api'
import { changeLine, linksOf, newest, noteFile, notePath, notesOffered, RIGHT_TO_LEFT, sections, seenIn, tidyLine, updatedLabel, visible } from './notes'
import table from './unseen.cases.json'

const ws = (id: number, folder: null | string = `C:\\Work\\${id}`): Workspace => ({ id, name: `W${id}`, memberIds: [], readerIds: [], memoryCount: 0, folder })

const page = (name: string, count = 1) => ({ name, file: `${name}.md`, count, first: '' })

describe('notesOffered', () => {
  it('offers notes for the chosen Workspace with a folder', () => {
    expect(notesOffered(2, [ws(1), ws(2)])).toEqual({ workspace: ws(2), why: null })
  })

  it('offers the List only on Home', () => {
    expect(notesOffered('home', [ws(1)])).toEqual({ workspace: null, why: 'home' })
  })

  it('offers the List only for a Workspace with no folder', () => {
    expect(notesOffered(1, [ws(1, null)])).toEqual({ workspace: null, why: 'noFolder' })
    expect(notesOffered(1, [{ ...ws(1), folder: undefined }])).toEqual({ workspace: null, why: 'noFolder' })
  })

  it('offers the List only for a Workspace it does not know', () => {
    expect(notesOffered(9, [ws(1)])).toEqual({ workspace: null, why: 'home' })
  })
})

describe('sections', () => {
  it('splits the six fixed pages from the topic pages', () => {
    const pages = ['Front page', 'Mission', 'Goals', 'How we work', 'Decisions', 'Notes', 'Delivery', 'Prices'].map(name => page(name))
    const { fixed, topics } = sections(pages)

    expect(fixed.map(p => p.name)).toEqual(['Front page', 'Mission', 'Goals', 'How we work', 'Decisions', 'Notes'])
    expect(topics.map(p => p.name)).toEqual(['Delivery', 'Prices'])
  })
})

describe('linksOf', () => {
  const known = ['Front page', 'Prices', 'Delivery', 'Goals']

  it('finds pages linked in double brackets, in either direction, once', () => {
    const pages = [
      { name: 'Prices', text: '# Prices\n\nWritten · [[Front page]]\n\n- Delivery is free, see [[delivery]] · Frank noted · 21 Nov\n' },
      { name: 'Delivery', text: '- Prices on [[Prices|the price page]] · Frank noted · 21 Nov\n' }
    ]

    expect(linksOf(pages, known)).toEqual([['Delivery', 'Prices']])
  })

  it('leaves out the Front page, unknown pages and a page linking itself', () => {
    const pages = [{ name: 'Goals', text: '[[Front page]] [[Nowhere]] [[Goals]] [[ ]]' }]

    expect(linksOf(pages, known)).toEqual([])
  })
})

describe('updatedLabel', () => {
  const now = new Date(2026, 10, 23, 15, 0)

  it('says the time for today, the day otherwise, and nothing with no Memory', () => {
    const at = (d: Date) => ({ recordedAt: d.toISOString(), editedAt: null })

    expect(updatedLabel([at(new Date(2026, 10, 23, 9, 5)), at(new Date(2026, 10, 23, 12, 42))], now)).toBe('12:42')
    expect(updatedLabel([at(new Date(2026, 10, 21, 9, 5))], now)).toBe('21 Nov')
    expect(updatedLabel([{ recordedAt: new Date(2026, 10, 1).toISOString(), editedAt: new Date(2026, 10, 23, 8, 1).toISOString() }], now)).toBe('08:01')
    expect(updatedLabel([], now)).toBe('')
  })
})

describe('newest', () => {
  it('is the Memory that last took its words', () => {
    const one = { id: 1, recordedAt: '2026-11-20T09:00:00Z', editedAt: null }
    const two = { id: 2, recordedAt: '2026-11-19T09:00:00Z', editedAt: '2026-11-21T09:00:00Z' }

    expect(newest([one, two])?.id).toBe(2)
    expect(newest([])).toBeNull()
  })
})

describe('notePath', () => {
  it('joins with the folder’s own separator', () => {
    expect(notePath('C:\\Work\\Cakes', 'brain', 'Front page.md')).toBe('C:\\Work\\Cakes\\brain\\Front page.md')
    expect(notePath('/home/m/cakes/', 'Brain notes', 'Prices.md')).toBe('/home/m/cakes/Brain notes/Prices.md')
  })

  it('refuses a name that would lead out of the notes folder', () => {
    expect(notePath('C:\\Work', 'brain', '..\\x.md')).toBeNull()
    expect(notePath('C:\\Work', '..', 'x.md')).toBeNull()
    expect(notePath('C:\\Work', 'brain', 'a/b.md')).toBeNull()
    expect(notePath('C:\\Work', 'brain', '')).toBeNull()
  })
})

describe('noteFile', () => {
  it('is the note’s path from the Workspace’s folder, with a slash', () => {
    expect(noteFile('brain', 'Front page.md')).toBe('brain/Front page.md')
  })

  it('refuses a name that would lead out of the notes folder', () => {
    expect(noteFile('brain', '../x.md')).toBeNull()
    expect(noteFile('..', 'x.md')).toBeNull()
    expect(noteFile('brain', 'a\\b.md')).toBeNull()
    expect(noteFile('', 'x.md')).toBeNull()
  })
})

describe('changeLine', () => {
  it('says what became what, what is new and what was taken away', () => {
    expect(changeLine({ before: 'Cake 25,000 RWF', after: 'Cake 27,000 RWF', note: '' })).toBe('“Cake 25,000 RWF” became “Cake 27,000 RWF”')
    expect(changeLine({ before: '', after: 'Close at 6pm', note: '' })).toBe('New: “Close at 6pm”')
    expect(changeLine({ before: 'Open Sundays', after: '', note: '' })).toBe('Taken away: “Open Sundays”')
    expect(changeLine({ before: '', after: 'Close at 6pm', note: 'moved here from the page Mission' })).toBe('New: “Close at 6pm” (moved here from the page Mission)')
  })
})

describe('tidyLine', () => {
  it('counts what was merged and what waits', () => {
    expect(tidyLine({ merged: 3 }, 2)).toBe('Merged 3 copies · 2 things to look at')
    expect(tidyLine({ merged: 1 }, 1)).toBe('Merged 1 copy · 1 thing to look at')
    expect(tidyLine({ merged: 0 }, 2)).toBe('2 things to look at')
    expect(tidyLine({ merged: 2 }, 0)).toBe('Merged 2 copies')
    expect(tidyLine(null, 1)).toBe('1 thing to look at')
  })
})

describe('seenIn', () => {
  it('counts the Workspaces a Memory was found in', () => {
    expect(seenIn([{ workspaceId: 1 }, { workspaceId: 2 }, { workspaceId: 2 }])).toBe(2)
  })
})

// Review 201, finding 1: what the Owner cannot see is written as its code, as the add-on does (`shown.visible`).
describe('visible', () => {
  it('writes every character the eye cannot see or trust as its code in brackets', () => {
    expect(visible('Pay\u202e at once')).toBe('Pay[U+202E] at once')
    expect(visible('a\u2066b\u2069c\u200bd\u00ade\u2028f')).toBe('a[U+2066]b[U+2069]c[U+200B]d[U+00AD]e[U+2028]f')
    expect(visible('\u0301start and \uFE0Fafter a space')).toBe('[U+0301]start and [U+FE0F]after a space')
    expect(visible('tag \u{E0041} and private \uE000')).toBe('tag [U+E0041] and private [U+E000]')
    expect(visible('a\u3164b and c\uFE0Fd')).toBe('a[U+3164]b and c[U+FE0F]d')
  })

  it('leaves what is seen as it is, letters beyond Latin and accents on a letter too', () => {
    expect(visible('Café 25,000 RWF — 一次一个问题 · مرحبا')).toBe('Café 25,000 RWF — 一次一个问题 · مرحبا')
    expect(visible('Cafe\u0301')).toBe('Cafe\u0301')
  })

  it('is used for both sides of a changed line', () => {
    expect(changeLine({ before: 'Pay with my yes', after: 'Pay\u202e with my yes', note: '' })).toBe('“Pay with my yes” became “Pay[U+202E] with my yes”')
  })
})

// Review 201 round 2: one table of cases for the add-on (`test_shown.py`) and the screen, so the two cannot drift.
describe('visible, by the table both sides read', () => {
  it.each(table.cases.map(([given, written]) => [JSON.stringify(given).slice(0, 40), given, written]))('%s', (_name, given, written) => {
    expect(visible(given)).toBe(written)
  })
})

// Brief 328: text written in lines (a Memory, a line of a note) keeps a sign in its place, by the same table.
describe('visible in lines, by the table both sides read', () => {
  it.each(table.lines.map(([given, written]) => [JSON.stringify(given).slice(0, 40), given, written]))('%s', (_name, given, written) => {
    expect(visible(given, { lines: true })).toBe(written)
  })

  it('reads right to left the letters the table lists, and no others', () => {
    expect(RIGHT_TO_LEFT).toEqual(table.rightToLeft)
  })

  it('draws a card strictly: no sign stays without `lines`', () => {
    expect(visible('می‌خواهم')).toBe('می[U+200C]خواهم')
  })

  it('judges a line of twenty thousand tags at once', () => {
    const tags = (words: string) => Array.from(words, letter => String.fromCodePoint(0xe0000 + letter.charCodeAt(0))).join('')
    const started = performance.now()

    expect(visible(`\u{1f3f4}${tags('a'.repeat(20_000))}\u{e007f}`, { lines: true })).not.toContain('\u{e0061}')
    expect(visible(`\u{1f3f4}${tags('gbeng'.repeat(4_000))}\u{e007f}`, { lines: true })).not.toContain('\u{e0067}')
    expect(performance.now() - started).toBeLessThan(1000)
  })

  it('draws both sides of a changed line in lines too', () => {
    expect(changeLine({ before: 'می‌خواهم', after: 'می‌خواهم کتاب', note: '' })).toBe('“می‌خواهم” became “می‌خواهم کتاب”')
  })
})
