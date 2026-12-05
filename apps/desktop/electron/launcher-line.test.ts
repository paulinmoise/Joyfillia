// JOYBOT: brief 282, slice 2, send-back 1. The command an Agent typed, read back from the add-on's launcher line
// (joybot-engine/addon/joybot/low.py `rewrite`, the one place that line is made). The lines below were made by that
// `rewrite` itself, with the paths of a Windows account whose name has a space.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import { test } from 'vitest'

import { LAUNCHER_HEADER, LAUNCHER_TAIL, typedCommand } from './launcher-line'

const TAIL = " JOYFILLIA_LOW_HOME='C:\\Users\\Ann Lee\\AppData\\LocalLow\\Joyfillia\\frank' JOYFILLIA_CWD_FILE='C:\\Users\\Ann Lee\\AppData\\Local\\Temp\\cwd-1' 'C:\\Program Files\\Joyfillia\\python.exe' -I 'C:\\Program Files\\Joyfillia\\low_launch.py'; __joyfillia=$?; if [ -s 'C:\\Users\\Ann Lee\\AppData\\Local\\Temp\\cwd-1' ]; then builtin cd -- \"$(< 'C:\\Users\\Ann Lee\\AppData\\Local\\Temp\\cwd-1')\" 2>/dev/null; fi; command rm -f -- 'C:\\Users\\Ann Lee\\AppData\\Local\\Temp\\cwd-1' 2>/dev/null; (exit $__joyfillia)"
const HEAD = "# The command as the Agent typed it. It runs at Low, through Joyfillia's launcher on the last line.\n"

const ONE = `${HEAD}# rm -rf relay-check-s4\nJOYFILLIA_COMMAND_B64=cm0gLXJmIHJlbGF5LWNoZWNrLXM0${TAIL}`
const TWO = `${HEAD}# cd notes\n# ls -la\nJOYFILLIA_COMMAND_B64=Y2Qgbm90ZXMNCmxzIC1sYQo=${TAIL}`
const ODD = `${HEAD}# echo caf\u00e9 \n#  done\nJOYFILLIA_COMMAND_B64=ZWNobyBjYWbDqSDigKggZG9uZQ==${TAIL}`

test('the header is the one the add-on writes, word for word', () => {
  const low = fs.readFileSync(path.join(__dirname, '../../../joybot-engine/addon/joybot/low.py'), 'utf8')

  assert.equal(`${LAUNCHER_HEADER}\n`, HEAD)
  assert.ok(low.includes(`"${LAUNCHER_HEADER}\\n"`), 'low.py rewrite writes this header')
  assert.ok(low.includes('"\\n".join("# " + line for line in (command.splitlines() or [""]))'), 'and the typed lines as comments')
  assert.ok(low.includes('f"JOYFILLIA_COMMAND_B64={coded} JOYFILLIA_LOW_HOME='), 'and the command, coded, first on the last line')
  assert.ok(low.includes('base64.urlsafe_b64encode(command.encode("utf-8"))'), 'coded as URL-safe base64 of UTF-8')
})

test('a launcher line gives back exactly the command the launcher runs: what the Agent typed', () => {
  assert.equal(typedCommand(ONE), 'rm -rf relay-check-s4')
  assert.equal(typedCommand(TWO), 'cd notes\r\nls -la\n')
  assert.equal(typedCommand(ODD), 'echo caf\u00e9 \u2028 done')
  // A byte-order mark the Agent typed is kept: it is part of what runs.
  assert.equal(typedCommand(`${HEAD}# \ufeffls\nJOYFILLIA_COMMAND_B64=77u_bHM=${TAIL}`), '\ufeffls')
})

test('a command that is not a launcher line has no typed command of its own', () => {
  assert.equal(typedCommand('rm -rf relay-check-s4'), null)
  assert.equal(typedCommand(''), null)
  assert.equal(typedCommand(ONE.slice(HEAD.length)), null)
  assert.equal(typedCommand(`echo hi\n${ONE}`), null)
})

test('when the comment lines and the coded command differ, the coded one runs, so nothing short is shown', () => {
  assert.equal(typedCommand(ONE.replace('# rm -rf relay-check-s4', '# ls')), null)
  assert.equal(typedCommand(ONE.replace('# rm -rf relay-check-s4', '# rm -rf relay-check-s4\n# ls')), null)
  assert.equal(typedCommand(TWO.replace('# cd notes\n', '')), null)
  // The engine hid a secret in the comment it shows; the coded text still holds it, so neither is shown short.
  const secret = `${HEAD}# curl -H 'Authorization: Bearer ***'\nJOYFILLIA_COMMAND_B64=${Buffer.from("curl -H 'Authorization: Bearer abc123'").toString('base64url')}${TAIL}`

  assert.equal(typedCommand(secret), null)
})

test('a coded command that is not exactly what the add-on writes is not read', () => {
  const coded = (b64: string, lines = '# rm -rf relay-check-s4') => `${HEAD}${lines}\nJOYFILLIA_COMMAND_B64=${b64}${TAIL}`

  assert.equal(typedCommand(coded('cm0gLXJmIHJlbGF5LWNoZWNrLXM0=')), null, 'padding where there is none')
  assert.equal(typedCommand(coded('cm0gLXJmIHJlbGF5LWNoZWNrLXM')), null, 'cut short')
  assert.equal(typedCommand(coded('cm0+LXJm')), null, 'the other base64 alphabet')
  assert.equal(typedCommand(coded('/w==', '# \ufffd')), null, 'bytes that are not UTF-8')
  assert.equal(typedCommand(`${HEAD}# rm -rf relay-check-s4\nJOYFILLIA_COMMAND_B64=cm0gLXJmIHJlbGF5LWNoZWNrLXM0 rm -rf /`), null, 'no launcher after it')
})

// Brief 282, slice 3e (review 300, finding 4): the short form only when all after the coded command is exactly what
// `rewrite` writes, each place a quoted word; anything more, less or different shows the whole line.

test('the tail main reads is the one the add-on writes, word for word', () => {
  const low = fs.readFileSync(path.join(__dirname, '../../../joybot-engine/addon/joybot/low.py'), 'utf8')
  const body = low.slice(low.indexOf('def rewrite('), low.indexOf('def starts_launcher('))

  const written = [...body.slice(body.indexOf('return (')).matchAll(/f"((?:[^"\\]|\\.)*)"/g)].map(found => found[1]).join('')
    .replaceAll('\\"', '"')

  const after = written.slice(written.indexOf(' JOYFILLIA_LOW_HOME='))

  assert.ok(written.includes('JOYFILLIA_COMMAND_B64={coded} JOYFILLIA_LOW_HOME='))
  assert.ok(body.includes('q = shlex.quote'), 'each place is quoted by shlex.quote')
  assert.equal(after.replaceAll('{q(low_home)}', '{home}').replaceAll('{q(cwd_file)}', '{cwd}').replaceAll('{q(python)}', '{python}')
    .replaceAll('{q(launcher)}', '{launcher}'), LAUNCHER_TAIL)
})

test('a tail with anything added, missing or changed is not read: the whole line is shown', () => {
  const tails = [
    TAIL + '; rm -rf ~/Documents',
    TAIL + '\nrm -rf ~/Documents',
    TAIL.replace('; (exit $__joyfillia)', ''),
    TAIL.replace("JOYFILLIA_CWD_FILE='C:\\Users\\Ann Lee\\AppData\\Local\\Temp\\cwd-1'", "JOYFILLIA_CWD_FILE='C:\\other'"),
    TAIL.replace("'C:\\Program Files\\Joyfillia\\python.exe'", 'python.exe;rm -rf ~'),
    TAIL.replace("'C:\\Program Files\\Joyfillia\\python.exe'", "'python.exe' 'extra'"),
    TAIL.replace(' -I ', ' -c "import os" ')
  ]

  for (const tail of tails) {
    assert.equal(typedCommand(`${HEAD}# rm -rf relay-check-s4\nJOYFILLIA_COMMAND_B64=cm0gLXJmIHJlbGF5LWNoZWNrLXM0${tail}`), null, tail)
  }
})

test('the places may be any word shlex.quote writes: plain, quoted, or quoted with a quote inside', () => {
  const tail = (home: string, cwd: string) => ` JOYFILLIA_LOW_HOME=${home} JOYFILLIA_CWD_FILE=${cwd} /usr/bin/python3 -I /opt/low_launch.py; __joyfillia=$?; ` +
    `if [ -s ${cwd} ]; then builtin cd -- "$(< ${cwd})" 2>/dev/null; fi; command rm -f -- ${cwd} 2>/dev/null; (exit $__joyfillia)`

  assert.equal(typedCommand(`${HEAD}# ls\nJOYFILLIA_COMMAND_B64=bHM=${tail('/home/ann/low', '/tmp/cwd-1')}`), 'ls')
  assert.equal(typedCommand(`${HEAD}# ls\nJOYFILLIA_COMMAND_B64=bHM=${tail("'/home/ann o'\"'\"'neil/low'", "''")}`), 'ls')
  assert.equal(typedCommand(`${HEAD}# ls\nJOYFILLIA_COMMAND_B64=bHM=${tail("'/home/ann o'neil/low'", '/tmp/cwd-1')}`), null, 'a quote left open')
})
