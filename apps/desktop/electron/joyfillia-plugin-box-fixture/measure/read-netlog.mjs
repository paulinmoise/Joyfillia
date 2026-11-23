// Reads an Electron net log (--log-net-log) and prints every event that names a probe of the fixture:
// "jfbox-" (from inside the box: must be none), "jfctl-" (the positive control: must be some), and the
// listener's ports. Usage: node read-netlog.mjs <net log file>
import fs from 'node:fs'

const file = process.argv[2]

if (!file) {
  console.error('usage: node read-netlog.mjs <net log file>')
  process.exit(2)
}

// A log cut short by a closed app lacks its closing brackets.
let text = fs.readFileSync(file, 'utf8').trim()

if (!text.endsWith('}')) {
  text = text.replace(/,\s*$/, '') + ']}'
}

const log = JSON.parse(text)
const names = Object.fromEntries(Object.entries(log.constants?.logEventTypes ?? {}).map(([name, id]) => [id, name]))
const counts = { box: 0, control: 0, ports: 0 }

for (const event of log.events ?? []) {
  const params = JSON.stringify(event.params ?? {})
  const box = params.includes('jfbox-')
  const control = params.includes('jfctl-')
  const ports = /127\.0\.0\.1:4780[123]/.test(params)

  if (!box && !control && !ports) {
    continue
  }

  counts.box += box ? 1 : 0
  counts.control += control ? 1 : 0
  counts.ports += ports ? 1 : 0
  console.log(`${box ? 'BOX     ' : control ? 'CONTROL ' : 'PORT    '} ${names[event.type] ?? event.type} ${params.slice(0, 200)}`)
}

console.log(`\nevents naming jfbox- (must be 0): ${counts.box}`)
console.log(`events naming jfctl- (must be more than 0): ${counts.control}`)
console.log(`events naming the listener's ports: ${counts.ports}`)
process.exit(counts.box === 0 && counts.control > 0 ? 0 : 1)
