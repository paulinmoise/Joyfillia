// @vitest-environment node
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

const TOKENS = readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'tokens.css'), 'utf8').replace(
  /\/\*[\s\S]*?\*\//g,
  ''
)

/** The value a custom property is given, or null when the file never sets it. */
function value(property: string): string | null {
  const match = new RegExp(`${property}:\\s*([^;]+);`).exec(TOKENS)

  return match ? match[1].trim() : null
}

describe("GwizaBot's design tokens inside the Hermes app", () => {
  it('never switches a Tailwind or Hermes token group off', () => {
    // `--color-*: initial` in the standalone preview would blank every Hermes screen here.
    expect(TOKENS).not.toMatch(/:\s*initial\s*;/)
  })

  it.each([
    ['--color-ink', '#17141f'],
    ['--color-ink-quiet', '#5e587a'],
    ['--color-signal', '#ffc400'],
    ['--color-canvas', '#eae4da'],
    ['--color-canvas-dot', '#b9b1a2'],
    ['--color-agent-gwiza', '#ff6a3d'],
    ['--radius-card', '20px'],
    ['--text-title', '20px'],
    ['--text-title--line-height', '26px']
  ])('defines %s as %s', (property, expected) => {
    expect(value(property)).toBe(expected)
  })

  it.each(['--color-muted', '--color-white', '--font-sans', '--font-mono'])(
    'leaves %s to Hermes and Tailwind',
    property => {
      expect(value(property)).toBeNull()
    }
  )

  it('keeps the display font for headings', () => {
    expect(value('--font-display')).toContain('Outfit')
  })

  it.each(['glass', 'glass-hero', 'glass-group', 'glass-field', 'glass-chip'])('defines the %s surface', name => {
    expect(TOKENS).toMatch(new RegExp(`@utility ${name}\\s*\\{`))
  })

  it("does not restyle the page itself, which is Hermes's to style", () => {
    expect(TOKENS).not.toMatch(/@layer base/)
  })
})
