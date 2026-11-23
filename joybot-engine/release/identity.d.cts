// Types for identity.cjs, for the app's TypeScript (it does not read .cjs files itself).

interface JoyfilliaIdentity {
  readonly displayName: string
  readonly publisherDisplayName: string
  readonly installerTitle: string
  readonly maintainer: string
  readonly synopsis: string
  /** The link scheme a packaged Joyfillia registers. */
  readonly scheme: string
  /** The link scheme a run from source registers. */
  readonly devScheme: string
  readonly releaseName: string
  readonly publisher: string
  readonly testName: string
  readonly testPublisher: string
  readonly feedBaseUrl: string
}

interface JoyfilliaReleaseValues {
  readonly release: boolean
  readonly packageName: string
  readonly publisher: string
  readonly feedBaseUrl: string
}

declare const joyfilliaRelease: {
  readonly identity: JoyfilliaIdentity
  readonly PLACEHOLDER_PUBLISHER: string
  releaseValues(env: NodeJS.ProcessEnv, values?: JoyfilliaIdentity): JoyfilliaReleaseValues
  isJoyfilliaVariant(env: NodeJS.ProcessEnv): boolean
  isJoyfilliaBuild(env: NodeJS.ProcessEnv, channelRequest: unknown): boolean
  assertStampAgrees(stamp: { joyfillia?: unknown } | null, env: NodeJS.ProcessEnv, channelRequest: unknown, values?: JoyfilliaIdentity): void
}

export = joyfilliaRelease
