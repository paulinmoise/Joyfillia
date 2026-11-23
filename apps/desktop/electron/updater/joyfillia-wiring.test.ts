// JOYBOT: stage 7, 7a, send back 1 (review 086). main.ts cannot be loaded in a test, so this reads
// its text: the updater must take its feed from the Joyfillia rule (a release reads only its stamp)
// and every descriptor must pass through the check before App Installer opens it. Putting the old
// `resolveFeedBaseUrl(readUpdatesFeedBaseFromConfig(...))` back, or dropping the wrapper, fails here.

import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { expect, it } from 'vitest'

const main: string = readFileSync(join(import.meta.dirname, '..', 'main.ts'), 'utf8')

it('main.ts reads the feed only through the Joyfillia rule', () => {
  expect(main).not.toMatch(/\bresolveFeedBaseUrl\s*\(/)
  expect(main).not.toMatch(/\breadUpdatesFeedBaseFromConfig\s*\(/)
  expect(main).toMatch(
    /function resolveDesktopFeedBaseUrl\(\): string \{\s*return resolveJoyfilliaFeedBaseUrl\(joyfilliaRelease\(\), path\.join\(HERMES_HOME, 'config\.yaml'\)\)\s*\}/
  )
  expect(main).toMatch(/function joyfilliaRelease\(\): JoyfilliaRelease \{\s*return joyfilliaReleaseFromStamp\(INSTALL_STAMP\)\s*\}/)
  // The Mac updater and App Installer both take that feed, and nothing else.
  expect(main.match(/\bfeedBaseUrl:\s*resolveDesktopFeedBaseUrl\(\)/g)).toHaveLength(2)
  expect(main.match(/\bfeedBaseUrl:/g)).toHaveLength(2)
})

it('main.ts hands App Installer only descriptors that passed the check', () => {
  expect(main.match(/\bstageAppInstallerFile\(/g)).toHaveLength(1)
  expect(main.match(/\bshell\.openPath\(file\)/g)).toHaveLength(1)
  expect(main).toMatch(
    /installer:\s*withJoyfilliaDescriptorCheck\(\s*\{\s*prepare: url => stageAppInstallerFile\([^\n]*\),\s*open: file => shell\.openPath\(file\)\s*\},\s*joyfilliaRelease\(\),\s*resolveDesktopFeedBaseUrl\(\)\s*\)/
  )
  expect(main).toMatch(/startUpdateRelaunchWaiter\(joyfilliaRelease\(\)\.packageName,/)
})
