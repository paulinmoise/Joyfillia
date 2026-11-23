// Puts the hostile fixture into a data folder's installed layout (stage 6 plan, "The installed layout"),
// as the shelf of phase 2 would: <data>/joybot/plugins/box-fixture/1.0.0/ with files.json, and current.json.
// Usage: node install-fixture.mjs <data folder>        (writes only under joybot/plugins/box-fixture)
//        node install-fixture.mjs <data folder> --remove
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const [dataFolder, flag] = process.argv.slice(2)

if (!dataFolder || !fs.statSync(dataFolder, { throwIfNoEntry: false })?.isDirectory()) {
  console.error('usage: node install-fixture.mjs <data folder> [--remove]')
  process.exit(2)
}

const source = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'plugin')
const home = path.join(dataFolder, 'joybot', 'plugins', 'box-fixture')

fs.rmSync(home, { recursive: true, force: true })

if (flag === '--remove') {
  console.log(`removed ${home}`)
  process.exit(0)
}

const version = path.join(home, '1.0.0')
fs.mkdirSync(version, { recursive: true })
const files = []

for (const name of fs.readdirSync(source).sort()) {
  const bytes = fs.readFileSync(path.join(source, name))
  fs.writeFileSync(path.join(version, name), bytes)
  files.push({ path: name, size: bytes.length, sha256: crypto.createHash('sha256').update(bytes).digest('hex') })
}

fs.writeFileSync(path.join(version, 'files.json'), JSON.stringify({ files }, null, 2))
fs.writeFileSync(path.join(home, 'current.json'), JSON.stringify({ version: '1.0.0' }))
console.log(`installed ${files.length} files in ${version}`)
