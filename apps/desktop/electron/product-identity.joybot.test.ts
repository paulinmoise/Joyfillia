// JOYBOT: the app built from this fork is called Joyfillia. These tests hold
// that: every name the Owner or Windows can see is Joyfillia's, while the
// engine's own command keeps its Hermes name because the engine is unmodified.
import { createRequire } from 'node:module'

import { afterEach, beforeEach, expect, test } from 'vitest'

import type { ProductIdentity } from './product-identity'

const require: NodeJS.Require = createRequire(import.meta.url)

const BUILD_SELECTORS = ['HERMES_DESKTOP_VARIANT', 'HERMES_PAYLOAD_TAG', 'HERMES_BUILD_COMMIT'] as const

function clearSelectors(): void {
  for (const key of BUILD_SELECTORS) {
    delete process.env[key]
  }

  delete require.cache[require.resolve('../product-identity.cjs')]
}

function defaultIdentity(): ProductIdentity {
  clearSelectors()

  return require('../product-identity.cjs') as ProductIdentity
}

beforeEach(clearSelectors)
afterEach(clearSelectors)

test('the default build is named Joyfillia', (): void => {
  const identity = defaultIdentity()

  expect(identity.displayName).toBe('Joyfillia')
  expect(identity.appId).toBe('com.joyfillia.desktop')
  expect(identity.appNamePascal).toBe('Joyfillia')
  expect(identity.artifactNamePascal).toBe('Joyfillia')
  expect(identity.windowsExecutableName).toBe('Joyfillia')
  expect(identity.msixAppIdWithOrg).toBe('Joyfillia.Joyfillia')
})

test('no name the Owner or Windows can see mentions Hermes or Nous', (): void => {
  const identity = defaultIdentity()

  const visible = [
    identity.displayName,
    identity.appId,
    identity.appNamePascal,
    identity.artifactNamePascal,
    identity.windowsExecutableName,
    identity.msixAppIdWithOrg
  ]

  for (const name of visible) {
    expect(name).not.toMatch(/hermes|nous/i)
  }
})

test("the engine's command keeps its Hermes name", (): void => {
  expect(defaultIdentity().cliName).toBe('hermes')
})
