// JOYBOT: brief 282, slice 2. The Approval window's page is built from JoyBot's own tokens.
import assert from 'node:assert/strict'
import { mkdtempSync, readdirSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { build } from 'esbuild'
import { test } from 'vitest'

import { drawMascots, themeVariables } from './approval-dialog-build.mjs'

test('the theme block of the tokens becomes plain variables on :root', () => {
  const css = '@import "x";\n@theme {\n  /* a note */\n  --color-ink: #17141f;\n  --text-body: 14px;\n  --font-display: \'Outfit Variable\', system-ui;\n}\n.other { --not-mine: 1px; }\n'

  assert.equal(themeVariables(css), ":root {\n  --color-ink: #17141f;\n  --text-body: 14px;\n  --font-display: 'Outfit Variable', system-ui;\n}\n")
})

test('every variable the page uses is one of the tokens', () => {
  const root = themeVariables(readFileSync(join(import.meta.dirname, '../src/plugins/joybot/ui/tokens.css'), 'utf8'))
  const page = readFileSync(join(import.meta.dirname, '../electron/approval-dialog/dialog.css'), 'utf8')
  const used = [...new Set([...page.matchAll(/var\((--[a-z0-9-]+)\)/g)].map(match => match[1]))]

  assert.ok(used.length > 10)
  for (const name of used) {assert.ok(root.includes(`${name}:`), name)}
})

// Brief 282, slice 6a: the page shows each Agent's mascot as a still drawing of its own, built from the app's art. A
// drawing is plain shapes: no script, no handler, no link out, every reference inside the drawing itself.
test('the eight mascots are drawn to still SVG files in the page\'s folder, with nothing in them that runs or loads', async () => {
  const out = mkdtempSync(join(tmpdir(), 'mascots-'))

  try {
    await drawMascots({ build, desktop: join(import.meta.dirname, '..'), out })
    const folder = join(out, 'approval-dialog/mascots')
    const names = ['stella', 'frank', 'shema', 'teta', 'ganza', 'mutoni', 'kagabo', 'helper']

    assert.deepEqual(readdirSync(folder).sort(), names.map(name => `${name}.svg`).sort())

    for (const name of names) {
      const svg = readFileSync(join(folder, `${name}.svg`), 'utf8')

      assert.ok(svg.startsWith('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 128"'), name)
      assert.ok(svg.endsWith('</svg>'), name)
      assert.ok(/<(path|circle|ellipse|rect)\b/.test(svg), `${name} draws something`)
      assert.ok(!/<script|<foreignObject|<image|<use\b|<a\b|<style|\son[a-z]+\s*=|href|javascript:|@import/i.test(svg), name)
      assert.deepEqual([...svg.matchAll(/url\(([^)]*)\)/g)].filter(found => !found[1].startsWith('#')), [], name)
    }
  } finally {
    rmSync(out, { recursive: true, force: true })
  }
})
