import assert from 'node:assert/strict'
// JOYBOT: brief 308, review 313 N2. A folder's name reaches a remote shell inside a quoted string. PowerShell reads
// U+2018 to U+201B as single quotes too, so `psLiteral` doubles all five quote signs, as it doubles `'`; the remote POSIX
// command quotes with `'\''`. Either way the folder stays one literal and never ends the string.
import { execFileSync, spawnSync } from 'node:child_process'

import { test } from 'vitest'

import { buildInteractiveSshArgs } from './ssh-connection'
import { buildWindowsInteractiveCommand, decodePowerShellCommand, encodedPowerShell, psLiteral } from './windows-remote-lifecycle'

const QUOTES = "'\u2018\u2019\u201a\u201b"

/** PowerShell's tokenizer for a single-quoted string (ScanStringLiteral): a quote sign followed by another is one sign,
 *  the second; a quote sign alone ends the string. Returns the value and where the string ended. */
function readPowerShellLiteral(source: string): { value: string; end: number } {
  assert.ok(QUOTES.includes(source[0]), 'starts with a quote sign')

  let value = ''

  for (let at = 1; at < source.length; at += 1) {
    const sign = source[at]

    if (QUOTES.includes(sign)) {
      const next = source[at + 1]

      if (next === undefined || !QUOTES.includes(next)) {
        return { value, end: at + 1 }
      }

      at += 1
      value += source[at]
    } else {
      value += sign
    }
  }

  throw new Error('the string never ends')
}

test('psLiteral is one PowerShell literal for each of the five quote signs, holding the folder as it is', () => {
  for (const sign of QUOTES) {
    const folder = `C:\\Maria${sign}s files${sign};calc;${sign}`
    const literal = psLiteral(folder)

    assert.deepEqual(readPowerShellLiteral(literal), { value: folder, end: literal.length }, `U+${sign.charCodeAt(0).toString(16)}`)
  }
})

test("the remote Windows command keeps a folder with ’ inside its literals", () => {
  const folder = 'C:\\Maria’s files’;calc;’'
  const script = decodePowerShellCommand(buildWindowsInteractiveCommand(folder))
  const at = script.indexOf('-LiteralPath ') + '-LiteralPath '.length
  const { value, end } = readPowerShellLiteral(script.slice(at))

  assert.equal(value, folder)
  assert.match(script.slice(at + end), /^ -PathType Container\)/)
})

// Where PowerShell is installed (Windows), the real parser says the same.
const powershell = ['powershell.exe', 'pwsh'].find(name => spawnSync(name, ['-NoProfile', '-Command', 'exit 0']).status === 0)

test.runIf(powershell)('real PowerShell reads each psLiteral back as the folder, sign for sign', () => {
  for (const sign of QUOTES) {
    const folder = `C:\\Maria${sign}s files${sign};exit 7;${sign}`
    const script = `$s=${psLiteral(folder)};[Console]::Out.Write((($s.ToCharArray() | ForEach-Object { [int]$_ }) -join ','))`
    const out = execFileSync(powershell!, ['-NoProfile', '-NonInteractive', '-EncodedCommand', encodedPowerShell(script)], { encoding: 'utf8' })

    assert.equal(out.trim(), [...folder].map(c => c.charCodeAt(0)).join(','), `U+${sign.charCodeAt(0).toString(16)}`)
  }
})

test("the remote POSIX command quotes the folder with '\\'' and sh reads it back as one word", () => {
  const folder = "/srv/it's here'; touch /tmp/zz-308-pwned; '"
  const args = buildInteractiveSshArgs({ controlPath: '/tmp/ctl', host: 'h', user: 'u' }, folder)
  const command = args.at(-1)!

  assert.match(command, /^cd '.*' 2>\/dev\/null; exec "\$SHELL" -l$/)

  const shown = execFileSync('sh', ['-c', `cd() { printf '%s' "$1"; exit 0; }; ${command}`], { encoding: 'utf8' })

  assert.equal(shown, folder)
})
