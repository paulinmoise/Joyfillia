/**
 * Brief 412: every page keeps its columns inside a narrow window. The test runner draws no
 * stylesheet, so this reads each page's source for what its widths hang on.
 */
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

const here = dirname(fileURLToPath(import.meta.url))
const source = (file: string) => readFileSync(join(here, file), 'utf8')

describe('the Brain in a narrow window', () => {
  it('takes its columns, in the list and in the notes, from the one pattern', () => {
    expect(source('Brain.tsx')).toContain('<Split')
    expect(source('BrainNotes.tsx')).toContain('<Split three')
    expect(source('Brain.tsx')).not.toContain(' w-[328px]')
    expect(source('BrainNotes.tsx')).not.toMatch(/ w-\[(260|328)px\]/)
  })
})

describe('a page whose columns wrap', () => {
  const pages: string[] = ['Inbox.tsx', 'Approvals.tsx', 'Settings.tsx', 'AiAccounts.tsx', 'ConnectedApps.tsx', 'Vault.tsx']

  it.each(pages)('%s never holds a column wider than the page', file => {
    expect(source(file)).toContain('WIDE_COLUMN')
    expect(source(file)).not.toContain('min-w-[340px]')
  })
})

describe('a page with columns that must stay wide', () => {
  it('scrolls the Roadmap’s five inside itself', () => {
    const page = source('Roadmap.tsx')

    expect(page).toContain('overflow-x-auto')
    expect(page).toContain('min-w-[170px]')
  })
})

describe('Loops in a narrow window', () => {
  it('scrolls the week inside itself and lets a Loop’s row wrap', () => {
    const page = source('Loops.tsx')

    expect(page).toContain('grid-cols-[repeat(7,minmax(130px,1fr))]')
    expect(page).toContain('overflow-x-auto')
    expect(page).toContain('flex-wrap items-center gap-4')
  })
})

describe('the tool panel beside a conversation', () => {
  it('covers it where the conversation would be under 360 px: 102 of side, 420 of panel', () => {
    const css = source('../ui/shell.css')

    expect(css).toMatch(/@media \(max-width: 881px\) \{[^@]*\[data-joy-tool-panel\] \{\s*left: calc\(var\(--joy-left\) \+ 6px\);/)
    expect(source('../shell/Sidebar.tsx')).toContain("'clamp(420px, 40vw, 720px)'")
  })
})
