// JOYBOT: stage 7, 7b. main.ts cannot be loaded in a test, so this reads its text: a bundled build
// must run Joyfillia's add-on step (bootstrap-runner.ts, joyfilliaAddonStep) before the engine starts,
// in ensureRuntime's branch for a runtime that needs no installer. Removing the call fails here.

import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { expect, it } from 'vitest'

const main: string = readFileSync(join(import.meta.dirname, 'main.ts'), 'utf8')

it('main.ts builds the add-on step once, from the stamp, the payload and the data folder', () => {
  expect(main).toMatch(/import \{[^}]*\bjoyfilliaAddonStep\b[^}]*\} from '\.\/bootstrap-runner'/)
  expect(main.match(/\bjoyfilliaAddonStep\(/g)).toHaveLength(1)
  expect(main).toMatch(
    /const joyfilliaAddonOnce = joyfilliaAddonStep\(\{\s*installStamp: INSTALL_STAMP,\s*payload: bundledPayload\(process\.resourcesPath\),\s*hermesHome: HERMES_HOME,\s*log: rememberLog\s*\}\)/
  )
})

it('ensureRuntime runs it for a bundled runtime before handing the runtime on', () => {
  const ensureRuntime = main.slice(main.indexOf('async function ensureRuntime('))
  const branch = ensureRuntime.slice(0, ensureRuntime.indexOf('return backend'))

  expect(branch).toMatch(/if \(!backend\.bootstrap\) \{/)
  expect(branch).toMatch(/if \(backend\.local === 'bundled'\) \{\s*await joyfilliaAddonOnce\(\)\s*\}/)
  expect(main.match(/\bjoyfilliaAddonOnce\(\)/g)).toHaveLength(1)
})
