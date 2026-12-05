// JOYBOT: brief 282, slice 2. The Approval window's page is built from JoyBot's own tokens.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { test } from 'vitest'

import { themeVariables } from './approval-dialog-build.mjs'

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
