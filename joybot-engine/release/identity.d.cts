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
  readonly serviceUrl: string
  readonly publicKeys: Readonly<Record<string, readonly JoyfilliaPublicKey[]>> | null
}

/** A public half of a signing key, as signing.py reads it. */
interface JoyfilliaPublicKey {
  readonly id: string
  readonly key: string
}

/** The public keys by purpose, in signing.py's shape. */
interface JoyfilliaPublicKeys {
  readonly pro: readonly JoyfilliaPublicKey[]
  readonly notice: readonly JoyfilliaPublicKey[]
  readonly store: readonly JoyfilliaPublicKey[]
}

interface JoyfilliaReleaseValues {
  readonly release: boolean
  readonly packageName: string
  readonly publisher: string
  readonly feedBaseUrl: string
  /** The online service's address; '' on a build that is offline. */
  readonly serviceUrl: string
  /** The public keys by purpose; null on a build that is offline. */
  readonly publicKeys: JoyfilliaPublicKeys | null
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
