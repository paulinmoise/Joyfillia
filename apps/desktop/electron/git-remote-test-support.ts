// JOYBOT: an ssh remote for the tests of the app's push and fetch (brief 277, slice 3). The app talks only to https
// and ssh addresses (decision 18), so a test remote is a bare repository in scratch reached as
// `ssh://joyfillia-test/<path>`, through a stand-in ssh: Node runs a script that plays the server side (git's own
// upload-pack or receive-pack on that folder) and writes down the command git asked for. It is given to git as the
// Owner's own GIT_SSH_COMMAND, which beats any setting. No network, no real ssh.
import fs from 'node:fs'
import path from 'node:path'

export interface SshStandIn {
  /** The variables to stub (vi.stubEnv) so git uses the stand-in. */
  env: Record<string, string>
  /** The address of a bare repository in scratch. */
  url: (bare: string) => string
  /** The server commands git asked for, in order. */
  asked: () => string[]
}

const slash = (file: string) => file.replace(/\\/g, '/')

export function sshStandIn(scratch: string): SshStandIn {
  const script = path.join(scratch, 'stand-in-ssh.cjs')
  const log = path.join(scratch, 'stand-in-ssh.jsonl')

  fs.writeFileSync(
    script,
    [
      "const { spawnSync } = require('node:child_process')",
      "const fs = require('node:fs')",
      'const command = process.argv[process.argv.length - 1]',
      `fs.appendFileSync(${JSON.stringify(log)}, JSON.stringify(command) + '\\n')`,
      // Any program name that says upload or receive is served as that side: a folder may name its own.
      "const found = /^(\\S+) '(.*)'$/s.exec(command)",
      "const side = found && (/upload/.test(found[1]) ? 'upload-pack' : /receive/.test(found[1]) ? 'receive-pack' : null)",
      "if (!side) { process.stderr.write('stand-in ssh: not a git command\\n'); process.exit(1) }",
      "let dir = found[2].replace(/'\\\\''/g, \"'\")",
      "if (/^\\/[A-Za-z]:/.test(dir)) dir = dir.slice(1)",
      "const run = spawnSync('git', [side, dir], { stdio: 'inherit' })",
      'process.exit(run.status === null ? 1 : run.status)',
      ''
    ].join('\n')
  )

  return {
    env: { GIT_SSH_COMMAND: `"${slash(process.execPath)}" "${slash(script)}"`, GIT_SSH_VARIANT: 'simple' },
    url: bare => `ssh://joyfillia-test${slash(bare).startsWith('/') ? '' : '/'}${slash(bare)}`,
    asked: () =>
      fs.existsSync(log)
        ? fs
            .readFileSync(log, 'utf8')
            .split('\n')
            .filter(Boolean)
            .map(line => JSON.parse(line) as string)
        : []
  }
}
