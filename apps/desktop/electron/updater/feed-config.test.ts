import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { describe, expect, it } from 'vitest'

import {
  type JoyfilliaRelease,
  joyfilliaReleaseFromStamp,
  readUpdatesFeedBaseFromConfig,
  resolveFeedBaseUrl,
  resolveJoyfilliaFeedBaseUrl
} from './feed-config'

it('reads only the updates feed across equivalent YAML representations', (): void => {
  const home: string = mkdtempSync(join(tmpdir(), 'hermes-feed-config-'))
  const config: string = join(home, 'config.yaml')
  const expected: string = 'https://mirror.example/updates'

  const documents: string[] = [
    `updates:\n  desktop_feed_base_url: ${expected} # mirror\n`,
    `updates: {desktop_feed_base_url: '${expected}'}\n`,
    `other:\n  desktop_feed_base_url: https://other.example\nupdates:\n  desktop_feed_base_url: "${expected}"\n`,
    `updates:\n  desktop_feed_base_url: >-\n    ${expected}\n`,
    `\uFEFFupdates:\n  desktop_feed_base_url: ${expected}\n`
  ]

  try {
    for (const document of documents) {
      writeFileSync(config, document)
      expect(readUpdatesFeedBaseFromConfig(config)).toBe(expected)
    }
  } finally {
    rmSync(home, { recursive: true, force: true })
  }
})

it('leaves fallback selection available for missing, invalid or non-string config', (): void => {
  const home: string = mkdtempSync(join(tmpdir(), 'hermes-feed-config-'))
  const config: string = join(home, 'config.yaml')

  const documents: string[] = [
    '',
    'updates: [',
    'null',
    'updates: null',
    'updates: []',
    'other: {desktop_feed_base_url: https://other.example}',
    'updates: {desktop_feed_base_url: false}',
    'updates: {desktop_feed_base_url: 123}',
    'updates: {desktop_feed_base_url: [https://mirror.example]}'
  ]

  try {
    expect(readUpdatesFeedBaseFromConfig(config)).toBe('')

    for (const document of documents) {
      writeFileSync(config, document)
      expect(readUpdatesFeedBaseFromConfig(config)).toBe('')
    }
  } finally {
    rmSync(home, { recursive: true, force: true })
  }
})

it('holds a configured feed base to the update-origin rule and refuses the rest', (): void => {
  expect(resolveFeedBaseUrl('')).toBe('')
  expect(resolveFeedBaseUrl('  ')).toBe('')
  expect(resolveFeedBaseUrl('https://mirror.example/updates')).toBe('https://mirror.example/updates')
  expect(resolveFeedBaseUrl('http://127.0.0.1:8443/feed')).toBe('http://127.0.0.1:8443/feed')

  for (const bad of [
    'http://evil.example/feed',
    'https://user:pw@mirror.example/feed',
    'https://mirror.example/../feed'
  ]) {
    expect((): string => resolveFeedBaseUrl(bad)).toThrow()
  }
})

// JOYBOT: stage 7, 7a. Where an update may come from: a release reads only its stamp's feed.
describe('Joyfillia: where an update may come from', () => {
  const stampFeed: string = 'https://feed.joyfillia.example/updates'

  function withConfig(document: string | null, run: (config: string) => void): void {
    const home: string = mkdtempSync(join(tmpdir(), 'joyfillia-feed-rule-'))
    const config: string = join(home, 'config.yaml')

    try {
      if (document !== null) {
        writeFileSync(config, document)
      }

      run(config)
    } finally {
      rmSync(home, { recursive: true, force: true })
    }
  }

  const releaseStamp = {
    payload: 'bundled',
    joyfillia: { release: true, feedBaseUrl: stampFeed, packageName: 'Joyfillia.Joyfillia', publisher: 'CN=Joyfillia Signer' }
  }

  const testStamp = {
    payload: 'bundled',
    joyfillia: { release: false, feedBaseUrl: '', packageName: 'Joyfillia.JoyfilliaTest', publisher: 'CN=Joyfillia Test' }
  }

  it('a release-stamped build ignores a feed setting in config.yaml and reads its stamp', (): void => {
    const release: JoyfilliaRelease = joyfilliaReleaseFromStamp(releaseStamp)
    expect(release).toEqual({ ...releaseStamp.joyfillia, serviceUrl: '', publicKeys: null })

    for (const document of [
      'updates:\n  desktop_feed_base_url: http://127.0.0.1:8765/feed\n',
      'updates:\n  desktop_feed_base_url: https://mirror.example/updates\n',
      null
    ]) {
      withConfig(document, config => {
        expect(resolveJoyfilliaFeedBaseUrl(release, config)).toBe(stampFeed)
      })
    }
  })

  it('a non-release build honours a loopback feed setting', (): void => {
    const release: JoyfilliaRelease = joyfilliaReleaseFromStamp(testStamp)
    expect(release.release).toBe(false)

    withConfig('updates:\n  desktop_feed_base_url: http://127.0.0.1:8765/feed\n', config => {
      expect(resolveJoyfilliaFeedBaseUrl(release, config)).toBe('http://127.0.0.1:8765/feed')
    })
    withConfig('updates:\n  desktop_feed_base_url: http://evil.example/feed\n', config => {
      expect((): string => resolveJoyfilliaFeedBaseUrl(release, config)).toThrow()
    })
  })

  it('a stamped build without release values counts as a release with no feed and refuses', (): void => {
    for (const stamp of [
      { payload: 'bundled' },
      { payload: 'bundled', joyfillia: null },
      { payload: 'bundled', joyfillia: { release: 'false', feedBaseUrl: '', packageName: 'x', publisher: 'y' } },
      { payload: 'bundled', joyfillia: { release: false, feedBaseUrl: '', packageName: 1, publisher: 'y' } }
    ]) {
      const release: JoyfilliaRelease = joyfilliaReleaseFromStamp(stamp)
      expect(release.release).toBe(true)
      expect(release.feedBaseUrl).toBe('')

      withConfig('updates:\n  desktop_feed_base_url: http://127.0.0.1:8765/feed\n', config => {
        expect((): string => resolveJoyfilliaFeedBaseUrl(release, config)).toThrow(/no feed/)
      })
    }
  })

  it('a release refuses a stamp feed that is not a canonical https base', (): void => {
    for (const feedBaseUrl of ['http://feed.joyfillia.example/updates', 'http://127.0.0.1:8765/feed', 'https://u:p@feed.example/x', 'https://feed.example/x?y=1', 'not a url']) {
      const release: JoyfilliaRelease = joyfilliaReleaseFromStamp({ ...releaseStamp, joyfillia: { ...releaseStamp.joyfillia, feedBaseUrl } })

      withConfig(null, config => {
        expect((): string => resolveJoyfilliaFeedBaseUrl(release, config)).toThrow()
      })
    }
  })

  it('an unstamped run (from source, tests) is not a release and carries the test identity', (): void => {
    expect(joyfilliaReleaseFromStamp(null)).toEqual({
      release: false,
      feedBaseUrl: '',
      packageName: 'Joyfillia.JoyfilliaTest',
      publisher: 'CN=Joyfillia Test',
      serviceUrl: '',
      publicKeys: null
    })
  })

  // JOYBOT: stage 7, 7a, last slice. The service address and the public keys by purpose, for the
  // add-on's client. Optional: a release without them is offline. Read here and nowhere else.
  const key: string = Buffer.alloc(32, 1).toString('base64url')
  const keys = { pro: [{ id: 'pro-1', key }], notice: [], store: [] }
  const onlineStamp = {
    payload: 'bundled',
    joyfillia: { ...releaseStamp.joyfillia, serviceUrl: 'https://service.joyfillia.example', publicKeys: keys }
  }

  it('reads the service address and the public keys of a release', (): void => {
    const release: JoyfilliaRelease = joyfilliaReleaseFromStamp(onlineStamp)
    expect(release.serviceUrl).toBe('https://service.joyfillia.example')
    expect(release.publicKeys).toEqual(keys)
    expect(joyfilliaReleaseFromStamp({ payload: 'bundled', joyfillia: { ...onlineStamp.joyfillia, publicKeys: { pro: keys.pro } } }).publicKeys).toEqual(keys)
  })

  it('a release without a service address or keys is offline', (): void => {
    for (const stamp of [releaseStamp, { payload: 'bundled', joyfillia: { ...releaseStamp.joyfillia, serviceUrl: '', publicKeys: null } }]) {
      const release: JoyfilliaRelease = joyfilliaReleaseFromStamp(stamp)
      expect(release.release).toBe(true)
      expect(release.feedBaseUrl).toBe(stampFeed)
      expect(release.serviceUrl).toBe('')
      expect(release.publicKeys).toBeNull()
    }
  })

  it('a trial build reads a service on this computer, and a stamp naming any other plain-http service is a release with nothing', (): void => {
    const trial = { ...testStamp.joyfillia, publicKeys: keys }
    expect(joyfilliaReleaseFromStamp({ payload: 'bundled', joyfillia: { ...trial, serviceUrl: 'http://127.0.0.1:8700' } }).serviceUrl).toBe('http://127.0.0.1:8700')
    const elsewhere: JoyfilliaRelease = joyfilliaReleaseFromStamp({ payload: 'bundled', joyfillia: { ...trial, serviceUrl: 'http://service.joyfillia.example' } })
    expect(elsewhere.release).toBe(true)
    expect(elsewhere.serviceUrl).toBe('')
    expect(elsewhere.publicKeys).toBeNull()
  })

  it('a malformed service address or key list makes the stamp a release with nothing', (): void => {
    for (const changed of [
      { serviceUrl: 'http://service.joyfillia.example' },
      { serviceUrl: 'https://u:p@service.joyfillia.example' },
      { serviceUrl: 7 },
      { publicKeys: [] },
      { publicKeys: 'keys' },
      { publicKeys: { licence: [] } },
      { publicKeys: { pro: [{ id: 'pro-1' }] } },
      { publicKeys: { pro: { id: 'pro-1', key } } }
    ]) {
      const release: JoyfilliaRelease = joyfilliaReleaseFromStamp({ payload: 'bundled', joyfillia: { ...onlineStamp.joyfillia, ...changed } })
      expect(release, JSON.stringify(changed)).toEqual({
        release: true,
        feedBaseUrl: '',
        packageName: 'Joyfillia.Joyfillia',
        publisher: release.publisher,
        serviceUrl: '',
        publicKeys: null
      })
    }
  })
})
