// updater/app-installer-strategy.test.ts — the apply-flow contract: the
// relaunch registration (marker + detached waiter) completes BEFORE the OS
// hand-off. Teardown finishes before the descriptor opens.

import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { describe, expect, it } from 'vitest'

import { AppInstallerStrategy, verifyJoyfilliaDescriptor, withJoyfilliaDescriptorCheck } from './app-installer'
import type { AppInstallerStrategyDeps, DescriptorIdentity } from './app-installer'

interface StrategyFixture {
  deps: AppInstallerStrategyDeps
  calls: string[]
}

function makeDeps(over: Partial<AppInstallerStrategyDeps> = {}): StrategyFixture {
  const calls: string[] = []

  const deps: AppInstallerStrategyDeps = {
    python: 'python.exe',
    module: 'check.module',
    run: async () => ({ code: 0, stdout: '{"available": true}' }),
    channel: 'stable',
    light: false,
    feedBaseUrl: 'https://updates.example/hermes-desktop',
    installer: {
      prepare: async () => {
        calls.push('prepare')

        return 'update.appinstaller'
      },
      open: async () => {
        calls.push('open')

        return ''
      }
    },
    teardownBundledBackend: async () => {
      calls.push('teardown')
    },
    restoreBundledBackend: async () => {
      calls.push('restore')
    },
    emitUpdateProgress: () => {},
    appVersion: '0.18.2',
    quit: () => {
      calls.push('quit')
    },
    registerPendingRelaunch: async () => {
      calls.push('relaunch-marker')

      return { automatic: true, cancel: async () => {} }
    },
    ...over
  }

  return { deps, calls }
}

describe('AppInstallerStrategy.apply', () => {
  it('fails open: a marker-write failure never blocks the update', async () => {
    const progress: string[] = []

    const { deps, calls } = makeDeps({
      registerPendingRelaunch: async () => ({ automatic: false, cancel: async () => {} }),
      emitUpdateProgress: event => {
        progress.push(event.message)
      }
    })

    const result = await new AppInstallerStrategy(deps).apply()
    expect(result.ok).toBe(true)
    expect(calls).toContain('quit')
    expect(progress.some(message => message.includes('Reopen Joyfillia'))).toBe(true)
  })

  it('uses the package registered source when no feed override is configured', async () => {
    const prepared: string[] = []

    const { deps, calls } = makeDeps({
      feedBaseUrl: '',
      run: async () => ({
        code: 2,
        stdout: JSON.stringify({ available: true, source_uri: 'https://registered.example/channel.appinstaller' })
      }),
      installer: {
        prepare: async url => {
          prepared.push(url)

          return 'registered.appinstaller'
        },
        open: async () => ''
      }
    })

    expect((await new AppInstallerStrategy(deps).apply()).manual).toBe(false)
    expect(prepared).toEqual(['https://registered.example/channel.appinstaller'])
    expect(calls).toEqual(['relaunch-marker', 'teardown', 'quit'])
  })

  it.each([
    'http://external.example/update.appinstaller',
    'https://user:pass@registered.example/update.appinstaller',
    'https://registered.example/../update.appinstaller'
  ])('rejects an unsafe registered source URI before staging: %s', async (sourceUri: string): Promise<void> => {
    const { deps, calls } = makeDeps({
      feedBaseUrl: '',
      run: async () => ({ code: 2, stdout: JSON.stringify({ available: true, source_uri: sourceUri }) })
    })

    await expect(new AppInstallerStrategy(deps).apply()).rejects.toThrow()
    expect(calls).toEqual([])
  })

  it('uses an exact descriptor without a Python check, and rejects unverified prepared packages before teardown', async (): Promise<void> => {
    const { deps, calls } = makeDeps({
      run: async (): Promise<never> => {
        throw new Error('Dynamic channels do not query the registered moving feed')
      },
      feed: {
        url: 'https://updates.example/releases/channel-builds/abc/win32/update.appinstaller',
        version: '0.0.2.0',
        verifyPrepared: async (): Promise<void> => {
          calls.push('verify')
          throw new Error('wrong signature')
        }
      },
      appVersion: '0.0.1.0',
      feedBaseUrl: 'https://updates.example',
      installer: {
        prepare: async (url: string): Promise<string> => {
          calls.push(url)

          return 'pinned.appinstaller'
        },
        open: async (): Promise<string> => {
          calls.push('open')

          return ''
        }
      }
    })

    const strategy = new AppInstallerStrategy(deps)
    expect(await strategy.check()).toMatchObject({ updateAvailable: true })
    await expect(strategy.apply()).rejects.toThrow('wrong signature')
    expect(calls).toContain('https://updates.example/releases/channel-builds/abc/win32/update.appinstaller')
    expect(calls).not.toContain('teardown')
    expect(calls).not.toContain('open')
  })

  it('no feed URL → manual card, no teardown, no quit', async () => {
    const { deps, calls } = makeDeps({ feedBaseUrl: '' })
    const result = await new AppInstallerStrategy(deps).apply()
    expect(result).toEqual({ ok: true, manual: true, bundled: true, mechanism: 'app-installer' })
    expect(calls).toEqual([])
  })
})

it.each([
  [0, '{"available":true,"availability":"Available"}', true, undefined],
  [0, '{"available":false}', false, undefined],
  [2, '{"available":null,"error":"winrt missing"}', undefined, 'winrt missing'],
  [0, '', undefined, 'checker returned no availability'],
  [1, 'boom', undefined, 'checker exited 1'],
  [0, '{"available":"yes"}', undefined, 'checker returned no availability']
] as const)(
  'checker %s %s → available=%s error=%s',
  async (code: number, stdout: string, available: boolean | undefined, error: string | undefined): Promise<void> => {
    const { deps }: ReturnType<typeof makeDeps> = makeDeps({
      run: async (python: string, module: string): Promise<{ code: number; stdout: string }> => {
        expect([python, module]).toEqual(['python.exe', 'check.module'])

        return { code, stdout }
      }
    })

    expect(await new AppInstallerStrategy(deps).check()).toMatchObject({
      supported: true,
      mechanism: 'app-installer',
      currentVersion: '0.18.2',
      updateAvailable: available,
      error
    })
  }
)

it.each([
  ['stable', false, 'win32/stable/stable.appinstaller'],
  ['canary', false, 'win32/canary/canary.appinstaller'],
  ['stable', true, 'win32/light/stable/stable.appinstaller'],
  ['canary', true, 'win32/light/canary/canary.appinstaller']
] as const)(
  'stages %s light=%s from its feed and reports open errors',
  async (channel: 'stable' | 'canary', light: boolean, suffix: string): Promise<void> => {
    const { deps, calls }: ReturnType<typeof makeDeps> = makeDeps({
      channel,
      light,
      installer: {
        prepare: async (url: string): Promise<string> => {
          expect(url).toBe(`https://updates.example/hermes-desktop/${suffix}`)

          return 'update.appinstaller'
        },
        open: async (file: string): Promise<string> => {
          expect(file).toBe('update.appinstaller')

          return 'No file association'
        }
      }
    })

    await expect(new AppInstallerStrategy(deps).apply()).rejects.toThrow('No file association')
    expect(calls).toEqual(['relaunch-marker', 'teardown', 'restore'])
  }
)

// JOYBOT: stage 7, 7a. Before App Installer opens a descriptor, it must name Joyfillia's
// package, at the feed's own address, and nothing else; a refused one is never opened.
describe('Joyfillia: the descriptor is checked before App Installer opens it', () => {
  const feed: string = 'https://feed.joyfillia.example/updates'
  const descriptorUrl: string = `${feed}/win32/latest/latest.appinstaller`
  const expected: DescriptorIdentity = { packageName: 'Joyfillia.JoyfilliaTest', publisher: 'CN=Joyfillia Test, O=Joyfillia' }

  function descriptor(over: { uri?: string; main?: string; extra?: string; head?: string } = {}): string {
    const main: string =
      over.main ??
      `<MainBundle Name="Joyfillia.JoyfilliaTest" Publisher="CN=Joyfillia Test, O=Joyfillia" Version="1.0.2.0" Uri="${feed}/win32/latest/Joyfillia-1.0.2.msixbundle" />`

    return `${over.head ?? '<?xml version="1.0" encoding="utf-8"?>'}
<AppInstaller xmlns="http://schemas.microsoft.com/appx/appinstaller/2017/2" Uri="${over.uri ?? descriptorUrl}" Version="1.0.2.0">
  ${main}${over.extra ?? ''}
</AppInstaller>
`
  }

  async function applyWith(xml: string): Promise<{ result: Promise<unknown>; calls: string[] }> {
    const dir: string = await mkdtemp(join(tmpdir(), 'joyfillia-descriptor-'))
    const file: string = join(dir, 'update.appinstaller')

    const { deps, calls } = makeDeps({
      channel: 'latest',
      feedBaseUrl: feed,
      installer: withJoyfilliaDescriptorCheck(
        {
          prepare: async (url: string): Promise<string> => {
            calls.push(`prepare ${url}`)
            await writeFile(file, xml, 'utf8')

            return file
          },
          open: async (): Promise<string> => {
            calls.push('open')

            return ''
          }
        },
        expected
      )
    })

    const result = new AppInstallerStrategy(deps).apply()
    result.catch(() => {}).finally(() => rm(dir, { recursive: true, force: true }))

    return { result, calls }
  }

  it('opens a descriptor that names exactly Joyfillia’s package at the feed’s address', async () => {
    const { result, calls } = await applyWith(descriptor())
    await expect(result).resolves.toMatchObject({ ok: true, handedOff: true })
    expect(calls).toEqual([`prepare ${descriptorUrl}`, 'relaunch-marker', 'teardown', 'open', 'quit'])
  })

  it.each([
    ['another Name', descriptor({ main: `<MainBundle Name="Other.App" Publisher="CN=Joyfillia Test, O=Joyfillia" Version="1.0.2.0" Uri="${feed}/win32/latest/x.msixbundle" />` })],
    ['another Publisher', descriptor({ main: `<MainBundle Name="Joyfillia.JoyfilliaTest" Publisher="CN=Someone Else" Version="1.0.2.0" Uri="${feed}/win32/latest/x.msixbundle" />` })],
    ['another descriptor address', descriptor({ uri: 'https://other.example/updates/win32/latest/latest.appinstaller' })],
    ['a package at another address', descriptor({ main: `<MainBundle Name="Joyfillia.JoyfilliaTest" Publisher="CN=Joyfillia Test, O=Joyfillia" Version="1.0.2.0" Uri="https://other.example/x.msixbundle" />` })],
    ['a package over plain http', descriptor({ main: `<MainBundle Name="Joyfillia.JoyfilliaTest" Publisher="CN=Joyfillia Test, O=Joyfillia" Version="1.0.2.0" Uri="http://feed.joyfillia.example/x.msixbundle" />` })],
    ['an extra main package', descriptor({ extra: `<MainPackage Name="Other.App" Publisher="CN=Someone Else" Version="1.0.0.0" Uri="${feed}/y.msix" />` })],
    ['a dependency', descriptor({ extra: `<Dependencies><Package Name="Other.Lib" Publisher="CN=Someone Else" Version="1.0.0.0" ProcessorArchitecture="x64" Uri="${feed}/z.msix" /></Dependencies>` })],
    ['an optional package', descriptor({ extra: `<OptionalPackages><Package Name="Other.App" Publisher="CN=Someone Else" Version="1.0.0.0" Uri="${feed}/z.msix" /></OptionalPackages>` })],
    ['update settings of its own', descriptor({ extra: '<UpdateSettings><OnLaunch HoursBetweenUpdateChecks="0" /></UpdateSettings>' })],
    ['an attribute it does not know', descriptor({ main: `<MainBundle Name="Joyfillia.JoyfilliaTest" Publisher="CN=Joyfillia Test, O=Joyfillia" Version="1.0.2.0" Uri="${feed}/x.msixbundle" Extra="1" />` })],
    ['a document type', descriptor({ head: '<?xml version="1.0" encoding="utf-8"?><!DOCTYPE AppInstaller [<!ENTITY p "CN=Joyfillia Test, O=Joyfillia">]>' })],
    ['an entity of its own', descriptor({ main: `<MainBundle Name="Joyfillia.JoyfilliaTest" Publisher="&p;" Version="1.0.2.0" Uri="${feed}/x.msixbundle" />` })],
    ['a comment', descriptor({ extra: '<!-- hidden -->' })],
    ['a prefixed element', descriptor({ extra: '<x:MainPackage xmlns:x="urn:x" />' })],
    ['text between elements', descriptor({ extra: 'loose text' })],
    ['a line break inside a value', descriptor({ main: `<MainBundle Name="Joyfillia.JoyfilliaTest" Publisher="CN=Joyfillia Test,\nO=Joyfillia" Version="1.0.2.0" Uri="${feed}/x.msixbundle" />` })],
    ['another encoding', descriptor({ head: '<?xml version="1.0" encoding="utf-16"?>' })],
    ['a second root', `${descriptor()}<AppInstaller />`]
  ])('refuses %s and never opens it', async (_label: string, xml: string) => {
    const { result, calls } = await applyWith(xml)
    await expect(result).rejects.toThrow(/Joyfillia refused this update/)
    expect(calls).toEqual([`prepare ${descriptorUrl}`])
  })

  it('reads the five plain entities and compares the Publisher exactly', () => {
    const publisher: string = 'CN="Joyfillia & Co", O=Joyfillia'
    const xml: string = descriptor({ main: `<MainPackage Name="Joyfillia.JoyfilliaTest" Publisher='CN=&quot;Joyfillia &amp; Co&quot;, O=Joyfillia' Version="1.0.2.0" ProcessorArchitecture="x64" Uri="${feed}/x.msix" />` })
    expect(() => verifyJoyfilliaDescriptor(xml, descriptorUrl, { packageName: 'Joyfillia.JoyfilliaTest', publisher })).not.toThrow()
    expect(() => verifyJoyfilliaDescriptor(xml, descriptorUrl, { packageName: 'Joyfillia.JoyfilliaTest', publisher: publisher.toLowerCase() })).toThrow(/Joyfillia refused this update/)
  })
})

// JOYBOT: stage 7, 7a, send back 1 (review 086). What App Installer opens is what was checked;
// the package sits under the feed's own path; the versions are four numbers.
describe('Joyfillia: the descriptor opened is the one checked', () => {
  const feed: string = 'https://feed.joyfillia.example/updates'
  const descriptorUrl: string = `${feed}/win32/latest/latest.appinstaller`
  const expected: DescriptorIdentity = { packageName: 'Joyfillia.JoyfilliaTest', publisher: 'CN=Joyfillia Test' }

  const good = (over: { version?: string; mainVersion?: string; packageUri?: string } = {}): string =>
    `<?xml version="1.0" encoding="utf-8"?>
<AppInstaller xmlns="http://schemas.microsoft.com/appx/appinstaller/2017/2" Uri="${descriptorUrl}" Version="${over.version ?? '1.0.2.0'}">
  <MainBundle Name="Joyfillia.JoyfilliaTest" Publisher="CN=Joyfillia Test" Version="${over.mainVersion ?? '1.0.2.0'}" Uri="${over.packageUri ?? `${feed}/win32/latest/Joyfillia-1.0.2.msixbundle`}" />
</AppInstaller>
`

  const forged: string = good().replace('Name="Joyfillia.JoyfilliaTest"', 'Name="Other.App"')

  async function run(swapDuringTeardown: string | null): Promise<{ result: Promise<unknown>; calls: string[]; opened: string[]; dir: string }> {
    const dir: string = await mkdtemp(join(tmpdir(), 'joyfillia-swap-'))
    const file: string = join(dir, 'update.appinstaller')
    const opened: string[] = []

    const { deps, calls } = makeDeps({
      channel: 'latest',
      feedBaseUrl: feed,
      teardownBundledBackend: async () => {
        calls.push('teardown')

        if (swapDuringTeardown !== null) {
          await writeFile(file, swapDuringTeardown, 'utf8')
        }
      },
      installer: withJoyfilliaDescriptorCheck(
        {
          prepare: async (): Promise<string> => {
            await writeFile(file, good(), 'utf8')

            return file
          },
          open: async (path: string): Promise<string> => {
            calls.push('open')
            opened.push(path)

            return ''
          }
        },
        expected,
        feed
      )
    })

    const result = new AppInstallerStrategy(deps).apply()
    result.catch(() => {})

    return { result, calls, opened, dir }
  }

  it('refuses a descriptor changed between the check and the opening, and never opens it', async () => {
    const { result, calls, dir } = await run(forged)

    try {
      await expect(result).rejects.toThrow(/Joyfillia refused this update/)
      expect(calls).not.toContain('open')
    } finally {
      await rm(dir, { recursive: true, force: true })
    }
  })

  it('opens a copy of the very bytes it checked, not the downloaded file', async () => {
    const { result, opened, dir } = await run(null)

    try {
      await expect(result).resolves.toMatchObject({ ok: true, handedOff: true })
      expect(opened).toHaveLength(1)
      expect(opened[0]).not.toBe(join(dir, 'update.appinstaller'))
      expect(await readFile(opened[0], 'utf8')).toBe(good())
    } finally {
      await rm(dir, { recursive: true, force: true })
    }
  })

  it.each([
    ['a package outside the feed’s path', good({ packageUri: 'https://feed.joyfillia.example/elsewhere/x.msixbundle' })],
    ['a descriptor version that is not four numbers', good({ version: '1.0.2' })],
    ['a package version that is not four numbers', good({ mainVersion: '1.0.2.0-beta' })],
    ['a version part above 65535', good({ mainVersion: '1.0.2.70000' })]
  ])('refuses %s', (_label: string, xml: string) => {
    expect(() => verifyJoyfilliaDescriptor(xml, descriptorUrl, expected, feed)).toThrow(/Joyfillia refused this update/)
  })

  it('accepts the package under the feed’s own path', () => {
    expect(() => verifyJoyfilliaDescriptor(good(), descriptorUrl, expected, feed)).not.toThrow()
  })
})
