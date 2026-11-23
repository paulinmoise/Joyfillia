import assert from 'node:assert/strict'

import { test } from 'vitest'

import { deepLinkProtocol, deepLinkSchemes, registerDeepLinkProtocol } from './deep-link-protocol'

function run(env: NodeJS.ProcessEnv, defaultApp = true) {
  const calls: unknown[][] = []
  const log: string[] = []
  registerDeepLinkProtocol({
    app: { setAsDefaultProtocolClient: (...args: unknown[]) => { calls.push(args);

 return true } },
    protocol: 'hermes',
    env,
    defaultApp,
    argv: ['/electron', '.'],
    execPath: '/electron',
    resolve: entry => `/checkout/${entry}`,
    log: line => log.push(line)
  })

  return { calls, log }
}

test('the E2E/dev guard leaves the OS hermes:// handler untouched; normal launches still register', () => {
  const skipped = run({ HERMES_DESKTOP_SKIP_PROTOCOL_REGISTRATION: '1' })
  assert.deepEqual(skipped.calls, [])
  assert.match(skipped.log.join('\n'), /registration skipped/)

  assert.deepEqual(run({}).calls, [['hermes', '/electron', ['/checkout/.']]])
  assert.deepEqual(run({}, false).calls, [['hermes']])
})

// JOYBOT: stage 7, 7a. Joyfillia registers its own scheme, so an install never takes the engine's links.
test('Joyfillia registers joyfillia://, never hermes://, packaged and from source', () => {
  assert.equal(deepLinkProtocol(false), 'joyfillia')
  assert.deepEqual(deepLinkSchemes(false), ['joyfillia'])
  assert.equal(deepLinkProtocol(true), 'joyfillia-dev')
  assert.deepEqual(deepLinkSchemes(true), ['joyfillia-dev', 'joyfillia'])

  for (const dev of [false, true]) {
    assert.ok(!deepLinkSchemes(dev).some(scheme => /hermes/i.test(scheme)))
  }

  const calls: unknown[][] = []
  registerDeepLinkProtocol({
    app: { setAsDefaultProtocolClient: (...args: unknown[]) => { calls.push(args);

 return true } },
    protocol: deepLinkProtocol(false),
    env: {},
    defaultApp: false,
    argv: ['/joyfillia.exe'],
    execPath: '/joyfillia.exe',
    resolve: entry => entry,
    log: () => {}
  })
  assert.deepEqual(calls, [['joyfillia']])
})
