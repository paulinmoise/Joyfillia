// JOYBOT: stage 8, phase 3 (brief 168). Stage 7's feed rule holds for the Mac updater too: a release-stamped
// build gives the Mac strategy only the feed of its stamp and ignores `updates.desktop_feed_base_url` in
// config.yaml; a stamp with no feed (or no release values at all) gives it nothing, and no strategy is made.
// main.ts hands the Mac strategy the same `resolveDesktopFeedBaseUrl()` as App Installer
// (joyfillia-wiring.test.ts); this runs the two pieces together.

import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, describe, expect, it, vi } from 'vitest'

const { client } = vi.hoisted(() => ({
  client: {
    autoDownload: true,
    autoInstallOnAppQuit: true,
    autoRunAppAfterInstall: false,
    channel: '',
    allowPrerelease: true,
    allowDowngrade: true,
    currentVersion: { version: '9.9.9' },
    on: vi.fn(),
    setFeedURL: vi.fn(),
    checkForUpdates: vi.fn(async () => null)
  }
}))

vi.mock('electron', () => ({ autoUpdater: {} }))
vi.mock('electron-updater', () => ({
  default: {
    MacUpdater: class {
      constructor() {
        return client
      }
    }
  }
}))

import { joyfilliaReleaseFromStamp, resolveJoyfilliaFeedBaseUrl } from './feed-config'
import { createMacStrategy } from './mac-client'

afterEach((): void => {
  vi.clearAllMocks()
})

const stampFeed: string = 'https://feed.joyfillia.example/updates'

const releaseStamp = {
  payload: 'bundled',
  joyfillia: { release: true, feedBaseUrl: stampFeed, packageName: 'Joyfillia.Joyfillia', publisher: 'CN=Joyfillia Signer' }
}

/** What main.ts does for the Mac: the feed from the Joyfillia rule, then the strategy on it. */
function macStrategyFor(stamp: unknown, document: string | null): ReturnType<typeof createMacStrategy> {
  const home: string = mkdtempSync(join(tmpdir(), 'joyfillia-mac-feed-'))
  const config: string = join(home, 'config.yaml')

  try {
    if (document !== null) {
      writeFileSync(config, document)
    }

    return createMacStrategy({
      channel: 'stable',
      light: false,
      feedBaseUrl: resolveJoyfilliaFeedBaseUrl(joyfilliaReleaseFromStamp(stamp), config),
      appVersion: '0.28.0',
      log: vi.fn(),
      emitProgress: vi.fn(),
      beforeInstall: vi.fn(),
      onInstallFailure: vi.fn()
    })
  } finally {
    rmSync(home, { recursive: true, force: true })
  }
}

describe('Joyfillia: the Mac updater and where an update may come from', () => {
  it('a release-stamped Mac strategy ignores a feed setting in config.yaml and uses its stamp', (): void => {
    for (const document of [
      'updates:\n  desktop_feed_base_url: https://mirror.example/updates\n',
      'updates:\n  desktop_feed_base_url: http://127.0.0.1:8765/feed\n',
      null
    ]) {
      client.setFeedURL.mockClear()
      macStrategyFor(releaseStamp, document)

      expect(client.setFeedURL).toHaveBeenCalledTimes(1)
      expect(client.setFeedURL.mock.calls[0]?.[0]).toMatchObject({ provider: 'generic', url: `${stampFeed}/releases/darwin/stable/` })
      expect(JSON.stringify(client.setFeedURL.mock.calls)).not.toMatch(/mirror\.example|127\.0\.0\.1/)
    }
  })

  it('a non-release Mac strategy honours a loopback feed setting', (): void => {
    macStrategyFor(
      { payload: 'bundled', joyfillia: { release: false, feedBaseUrl: '', packageName: 'Joyfillia.JoyfilliaTest', publisher: 'CN=Joyfillia Test' } },
      'updates:\n  desktop_feed_base_url: http://127.0.0.1:8765/feed\n'
    )

    expect(client.setFeedURL.mock.calls[0]?.[0]).toMatchObject({ url: 'http://127.0.0.1:8765/feed/releases/darwin/stable/' })
  })

  it('a stamp without a feed, or without release values, makes no Mac strategy at all', (): void => {
    const document: string = 'updates:\n  desktop_feed_base_url: http://127.0.0.1:8765/feed\n'

    for (const stamp of [
      { payload: 'bundled', joyfillia: { ...releaseStamp.joyfillia, feedBaseUrl: '' } },
      { payload: 'bundled' },
      { payload: 'bundled', joyfillia: null }
    ]) {
      expect((): unknown => macStrategyFor(stamp, document)).toThrow(/no feed/)
    }

    expect(client.setFeedURL).not.toHaveBeenCalled()
  })

  it('a release-stamped Mac strategy refuses a feed setting that is not https, even from a stamp', (): void => {
    const stamp = { payload: 'bundled', joyfillia: { ...releaseStamp.joyfillia, feedBaseUrl: 'http://feed.joyfillia.example/updates' } }

    expect((): unknown => macStrategyFor(stamp, null)).toThrow()
    expect(client.setFeedURL).not.toHaveBeenCalled()
  })
})
