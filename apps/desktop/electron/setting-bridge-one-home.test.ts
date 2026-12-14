// JOYBOT: brief 319. The setting door's answer and ask were typed four times (setting-door.ts, preload.ts, global.d.ts,
// loosen.ts) and the copy in preload.ts lacked 'moved'. They are typed once, in src/plugins/joybot/setting-bridge.ts,
// which both the main process and the window import. This fails if a second file spells the answer out again as a
// union of words (a file that only returns or compares one word is a user of the type, not a copy).
import fs from 'node:fs'
import path from 'node:path'

import { expect, it } from 'vitest'

const DESKTOP = path.join(__dirname, '..')

function sources(dir: string): string[] {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const file = path.join(dir, entry.name)

    if (entry.isDirectory()) {
      return entry.name === 'node_modules' ? [] : sources(file)
    }

    return /\.tsx?$/.test(entry.name) && !/\.test\.tsx?$|\.test-helpers\.ts$/.test(entry.name) ? [file] : []
  })
}

it("the setting door's answer is typed in one file, which both sides import", () => {
  const spelled = ['electron', 'src']
    .flatMap(folder => sources(path.join(DESKTOP, folder)))
    .filter(file => /'not-needed'\s*\||\|\s*'not-needed'/.test(fs.readFileSync(file, 'utf8')))
    .map(file => path.relative(DESKTOP, file).replace(/\\/g, '/'))

  expect(spelled).toEqual(['src/plugins/joybot/setting-bridge.ts'])
})
