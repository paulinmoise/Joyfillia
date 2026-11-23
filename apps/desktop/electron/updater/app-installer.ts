// updater/app-installer.ts — the win32 out-of-store MSIX strategy.
//
// The OS App Installer owns the apply. The package was installed from an
// .appinstaller, which registered the feed URI as the package's update source;
// the OS checks it and swaps the package wholesale. The app's only jobs:
//   check()  ask the OS whether an update is available (via the bundled
//            payload python's winrt), surfacing UNKNOWN honestly;
//   apply()  stage the descriptor, tear down, open it, and quit with
//            a pending-relaunch marker so Hermes comes back by itself.
//
// Pure-injectable: the impure pieces (python runner, shell, quit, relaunch
// marker) are injected, so vitest covers the arm without a payload.

import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'

import {
  type AppInstallerCheck,
  parseCheckOutput,
  type PayloadPythonRunner,
  triggerAppInstallerUpdate,
  win32AppInstallerFeedPath
} from '../app-updater'

import type { ChannelTarget } from './channel'
import { channelPublicBase } from './channel-protocol'
import { applyPackagedHandoff } from './packaged-handoff'
import type { RelaunchRegistration } from './relaunch'

import type { UpdaterApplyResultWire, UpdaterStatusWire } from './index'

// JOYBOT: the product is called Joyfillia in the interface; "Hermes" in this file's wording was replaced.

export interface AppInstallerStrategyDeps {
  /** Absolute path to the bundled payload python (tools/<entry>/python.exe). */
  python: string
  /** The checker's module name, run with the payload python. */
  module: string
  run: PayloadPythonRunner['run']
  /** Channel + variant from the baked install stamp. */
  channel: string
  /** Verification must bind descriptor, artifact digest, native identity and signer. */
  feed?: { url: string; version: string; verifyPrepared: (file: string) => Promise<void> }
  light: boolean
  /** The App Installer feed base URL; empty when nothing configured it. */
  feedBaseUrl: string
  installer: { prepare: (url: string) => Promise<string>; open: (file: string) => Promise<string> }
  /** Graceful backend teardown before the package swap. */
  teardownBundledBackend: () => void | Promise<void>
  restoreBundledBackend: () => Promise<void>
  /** Progress emitter for the updates overlay. */
  emitUpdateProgress: (payload: { stage: string; message: string; percent: number | null }) => void
  /** App version label for the status wire. */
  appVersion: string
  /** Quit the app (after handing the swap to the OS). */
  quit: () => void
  /** Retain marker and waiter ownership until the OS accepts the handoff. */
  registerPendingRelaunch: (fromVersion: string) => Promise<RelaunchRegistration>
}

export interface CheckOutcome {
  status: UpdaterStatusWire
}

/**
 * Ask the OS whether an App Installer update is available. `available: null`
 * (checker unavailable) is surfaced as an honest unknown on the wire —
 * NEVER as "no update".
 */
export function appInstallerCheckToStatus(check: AppInstallerCheck, appVersion: string): UpdaterStatusWire {
  return {
    supported: true,
    mechanism: 'app-installer',
    currentVersion: appVersion,
    updateAvailable: check.available ?? undefined,
    // null = unknown (checker unavailable) — surface honestly, never "no update".
    error: check.available === null ? check.error || 'update check unavailable' : undefined,
    fetchedAt: Date.now()
  }
}

export function createChannelAppInstallerStrategy(
  deps: AppInstallerStrategyDeps,
  target: ChannelTarget,
  verifyPrepared: (file: string, target: ChannelTarget) => Promise<void>
): AppInstallerStrategy {
  if (target.package.platform !== 'win32') {
    throw new Error('Expected Windows channel target')
  }

  return new AppInstallerStrategy({
    ...deps,
    channel: target.channel.name,
    feedBaseUrl: target.manifest.request.publicBase,
    feed: {
      url: target.feedUrl,
      version: target.package.version,
      verifyPrepared: (file: string): Promise<void> => verifyPrepared(file, target)
    }
  })
}

export class AppInstallerStrategy {
  readonly mechanism = 'app-installer' as const

  constructor(private readonly deps: AppInstallerStrategyDeps) {}

  async check(): Promise<UpdaterStatusWire> {
    if (this.deps.feed) {
      return {
        supported: true,
        mechanism: this.mechanism,
        currentVersion: this.deps.appVersion,
        updateAvailable: newerWindowsVersion(this.deps.feed.version, this.deps.appVersion),
        fetchedAt: Date.now()
      }
    }

    const { code, stdout } = await this.deps.run(this.deps.python, this.deps.module)
    const check = parseCheckOutput(code, stdout)

    return appInstallerCheckToStatus(check, this.deps.appVersion)
  }

  async apply(): Promise<UpdaterApplyResultWire> {
    const feedBaseUrl = this.deps.feedBaseUrl
    const feed = this.deps.feed
    let sourceUri: string | undefined = feed?.url

    if (sourceUri) {
      channelPublicBase(sourceUri)
      const base = channelPublicBase(feedBaseUrl)

      if (!sourceUri.startsWith(`${base}/`) || new URL(sourceUri).origin !== new URL(base).origin) {
        throw new Error('Native feed authority mismatch')
      }

      if (feed && !newerWindowsVersion(feed.version, this.deps.appVersion)) {
        return { ok: true, mechanism: this.mechanism }
      }
    }

    if (!feedBaseUrl && !sourceUri) {
      const { code, stdout } = await this.deps.run(this.deps.python, this.deps.module)
      sourceUri = parseCheckOutput(code, stdout).sourceUri

      if (sourceUri) {
        channelPublicBase(sourceUri)
      }
    }

    if (!feedBaseUrl && !sourceUri) {
      this.deps.emitUpdateProgress({
        stage: 'manual',
        message: 'bundled install: update by installing the new app release',
        percent: null
      })

      return { ok: true, manual: true, bundled: true, mechanism: this.mechanism }
    }

    this.deps.emitUpdateProgress({
      stage: 'restart',
      message: 'Applying the Joyfillia update — the window will close and the App Installer will finish.',
      percent: 100
    })

    return applyPackagedHandoff(
      {
        teardown: this.deps.teardownBundledBackend,
        restore: this.deps.restoreBundledBackend,
        emitProgress: this.deps.emitUpdateProgress,
        relaunch: {
          register: (): Promise<RelaunchRegistration> => this.deps.registerPendingRelaunch(this.deps.appVersion),
          onManual: (): void =>
            this.deps.emitUpdateProgress({
              stage: 'restart',
              percent: 100,
              message: 'Automatic relaunch could not be registered. Reopen Joyfillia after App Installer finishes.'
            })
        }
      },
      async (stop: () => Promise<void>): Promise<UpdaterApplyResultWire> => {
        await triggerAppInstallerUpdate(
          feedBaseUrl,
          this.deps.channel,
          this.deps.light,
          {
            prepare: async (url: string): Promise<string> => {
              const file = await this.deps.installer.prepare(url)
              await this.deps.feed?.verifyPrepared(file)

              return file
            },
            open: this.deps.installer.open
          },
          stop,
          sourceUri
        )
        this.deps.quit()

        return { ok: true, manual: false, bundled: true, handedOff: true, mechanism: this.mechanism }
      }
    )
  }
}

function newerWindowsVersion(target: string, current: string): boolean {
  const parse = (version: string): number[] => {
    if (!/^\d+\.\d+\.\d+\.\d+$/.test(version)) {
      throw new Error('Windows channel updates require native numeric versions')
    }

    const parts = version.split('.').map(Number)

    if (parts.some((part: number): boolean => part > 65535)) {
      throw new Error('Invalid Windows native version')
    }

    return parts
  }

  const left = parse(target)
  const right = parse(current)

  for (let index = 0; index < 4; index += 1) {
    if (left[index] !== right[index]) {
      return left[index] > right[index]
    }
  }

  return false
}

export { parseCheckOutput }

export { win32AppInstallerFeedPath }
export type { AppInstallerCheck, PayloadPythonRunner }

// JOYBOT: stage 7, 7a. Before App Installer opens a downloaded descriptor, it is
// checked against the identity this build was made with, after the engine's own
// pinned-channel check (channel-windows-host.ts): the descriptor's address is the
// one it was fetched from, it names exactly one main package with this build's
// Name and Publisher, served from the same origin, and it adds nothing else (no
// dependencies, optional or related packages, and no update settings, so Windows
// never updates by itself around this check). App Installer would otherwise
// install any package signed by any certificate the computer trusts. The reader
// takes only the small grammar a descriptor needs and refuses the rest, so it
// cannot read a value differently from Windows. A refused descriptor is deleted
// and never opened. The check runs again when the descriptor is opened, and
// what App Installer gets is a fresh copy of the bytes that passed, so a file
// changed during the backend's teardown is refused (review 086).

/** The package identity a descriptor must name: this build's, from its stamp. */
export interface DescriptorIdentity {
  packageName: string
  publisher: string
}

interface DescriptorElement {
  name: string
  attributes: Map<string, string>
  children: DescriptorElement[]
}

const DESCRIPTOR_NAMESPACES: ReadonlySet<string> = new Set([
  'http://schemas.microsoft.com/appx/appinstaller/2017',
  'http://schemas.microsoft.com/appx/appinstaller/2017/2',
  'http://schemas.microsoft.com/appx/appinstaller/2018',
  'http://schemas.microsoft.com/appx/appinstaller/2021'
])

const ENTITIES: Readonly<Record<string, string>> = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" }
const NOT_A_DESCRIPTOR: string = 'the descriptor is not in the form a descriptor takes'

function refused(reason: string): Error {
  return new Error(`Joyfillia refused this update: ${reason}`)
}

/** Reads the strict subset of XML a descriptor uses; throws on anything else. */
function readDescriptorXml(xml: string): DescriptorElement {
  let at: number = xml.startsWith('﻿') ? 1 : 0

  // eslint-disable-next-line no-control-regex
  if (/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/.test(xml)) {
    throw refused('the descriptor holds control characters')
  }

  const skipSpace = (): void => {
    while (at < xml.length && ' \t\r\n'.includes(xml[at])) {
      at += 1
    }
  }

  const name = (): string => {
    const match = /^[A-Za-z_][A-Za-z0-9._-]*/.exec(xml.slice(at, at + 128))

    if (!match) {
      throw refused(NOT_A_DESCRIPTOR)
    }

    at += match[0].length

    return match[0]
  }

  const attributes = (): Map<string, string> => {
    const found = new Map<string, string>()

    for (;;) {
      const before: number = at
      skipSpace()

      if (xml[at] === '>' || xml[at] === '/' || xml[at] === '?') {
        return found
      }

      if (at === before) {
        throw refused(NOT_A_DESCRIPTOR)
      }

      const key: string = name()
      skipSpace()

      if (xml[at] !== '=') {
        throw refused(NOT_A_DESCRIPTOR)
      }

      at += 1
      skipSpace()
      const quote: string = xml[at]

      if (quote !== '"' && quote !== "'") {
        throw refused(NOT_A_DESCRIPTOR)
      }

      const end: number = xml.indexOf(quote, at + 1)

      if (end < 0) {
        throw refused(NOT_A_DESCRIPTOR)
      }

      const raw: string = xml.slice(at + 1, end)
      at = end + 1

      // An XML reader folds a line break or a tab in a value into a space; refuse it instead.
      if (/[<\t\r\n]/.test(raw)) {
        throw refused('a value in the descriptor holds a character it may not')
      }

      const value: string = raw.replace(/&([^;]*);?/g, (whole: string, entity: string): string => {
        if (!whole.endsWith(';') || !Object.hasOwn(ENTITIES, entity)) {
          throw refused('the descriptor uses an entity of its own')
        }

        return ENTITIES[entity]
      })

      if (found.has(key)) {
        throw refused('the descriptor repeats an attribute')
      }

      found.set(key, value)
    }
  }

  const element = (): DescriptorElement => {
    if (xml[at] !== '<') {
      throw refused('the descriptor holds text or markup it may not')
    }

    at += 1
    const tag: string = name()
    const node: DescriptorElement = { name: tag, attributes: attributes(), children: [] }

    if (xml.startsWith('/>', at)) {
      at += 2

      return node
    }

    if (xml[at] !== '>') {
      throw refused(NOT_A_DESCRIPTOR)
    }

    at += 1

    for (;;) {
      skipSpace()

      if (xml.startsWith('</', at)) {
        at += 2

        if (name() !== tag) {
          throw refused(NOT_A_DESCRIPTOR)
        }

        skipSpace()

        if (xml[at] !== '>') {
          throw refused(NOT_A_DESCRIPTOR)
        }

        at += 1

        return node
      }

      node.children.push(element())
    }
  }

  if (xml.startsWith('<?xml', at) && ' \t\r\n'.includes(xml[at + 5] ?? '!')) {
    at += 5
    const declaration: Map<string, string> = attributes()

    if (
      !xml.startsWith('?>', at) ||
      [...declaration.keys()].some((key: string): boolean => !['version', 'encoding', 'standalone'].includes(key))
    ) {
      throw refused(NOT_A_DESCRIPTOR)
    }

    const encoding: string | undefined = declaration.get('encoding')

    if (encoding !== undefined && encoding.toLowerCase() !== 'utf-8') {
      throw refused('the descriptor is not written in UTF-8')
    }

    at += 2
  }

  skipSpace()
  const root: DescriptorElement = element()
  skipSpace()

  if (at !== xml.length) {
    throw refused('the descriptor holds more than one document')
  }

  return root
}

function onlyAttributes(element: DescriptorElement, allowed: string[], required: string[]): void {
  for (const key of element.attributes.keys()) {
    if (!allowed.includes(key)) {
      throw refused(`the descriptor's ${element.name} carries something it may not`)
    }
  }

  for (const key of required) {
    if (!element.attributes.get(key)) {
      throw refused(`the descriptor's ${element.name} lacks its ${key}`)
    }
  }
}

function fourNumbers(version: string | undefined): boolean {
  return (
    /^\d{1,5}\.\d{1,5}\.\d{1,5}\.\d{1,5}$/.test(version ?? '') &&
    (version ?? '').split('.').every((part: string): boolean => Number(part) <= 65535)
  )
}

/**
 * Throws unless the descriptor fetched from `fetchedFrom` names exactly this
 * build's package, at that address, and nothing else. With `feedBase`, the
 * descriptor and the package must both sit under the feed's own path.
 */
export function verifyJoyfilliaDescriptor(
  xml: string,
  fetchedFrom: string,
  expected: DescriptorIdentity,
  feedBase: string = ''
): void {
  const root: DescriptorElement = readDescriptorXml(xml)

  if (root.name !== 'AppInstaller' || !DESCRIPTOR_NAMESPACES.has(root.attributes.get('xmlns') ?? '')) {
    throw refused('the file is not an App Installer descriptor')
  }

  onlyAttributes(root, ['xmlns', 'Uri', 'Version'], ['xmlns', 'Uri', 'Version'])

  if (root.attributes.get('Uri') !== fetchedFrom) {
    throw refused('the descriptor gives another address than the one it came from')
  }

  if (!fourNumbers(root.attributes.get('Version'))) {
    throw refused('the descriptor gives a version that is not four numbers')
  }

  if (root.children.length !== 1 || !['MainPackage', 'MainBundle'].includes(root.children[0].name)) {
    throw refused("the descriptor adds something besides Joyfillia's package")
  }

  const main: DescriptorElement = root.children[0]

  if (main.children.length) {
    throw refused("the descriptor adds something besides Joyfillia's package")
  }

  onlyAttributes(
    main,
    ['Name', 'Publisher', 'Version', 'Uri', 'ProcessorArchitecture'],
    ['Name', 'Publisher', 'Version', 'Uri']
  )

  if (main.attributes.get('Name') !== expected.packageName) {
    throw refused('the descriptor names another package')
  }

  if (main.attributes.get('Publisher') !== expected.publisher) {
    throw refused('the descriptor names another publisher')
  }

  if (!fourNumbers(main.attributes.get('Version'))) {
    throw refused('the package version is not four numbers')
  }

  const packageUri: string = main.attributes.get('Uri') ?? ''

  try {
    channelPublicBase(packageUri)
  } catch {
    throw refused('the package address is not a safe address')
  }

  if (new URL(packageUri).origin !== new URL(fetchedFrom).origin) {
    throw refused('the package is served from another address than the feed')
  }

  if (feedBase) {
    const base: string = `${channelPublicBase(feedBase)}/`

    if (!fetchedFrom.startsWith(base) || !packageUri.startsWith(base)) {
      throw refused('the package is served from outside the feed')
    }
  }
}

/**
 * Wraps the installer so every descriptor it downloads is checked before App
 * Installer may open it, and checked again when it is opened: App Installer
 * gets a fresh copy, in a new folder, of the very bytes that passed. A refused
 * descriptor is deleted, and the update ends. `feedBase` is the feed the
 * strategy reads (empty when Windows' registered source is used).
 */
export function withJoyfilliaDescriptorCheck(
  installer: AppInstallerStrategyDeps['installer'],
  expected: DescriptorIdentity,
  feedBase: string = ''
): AppInstallerStrategyDeps['installer'] {
  const fetchedFrom = new Map<string, string>()

  const checked = async (file: string, url: string): Promise<string> => {
    try {
      const xml: string = await readFile(file, 'utf8')
      verifyJoyfilliaDescriptor(xml, url, expected, feedBase)

      return xml
    } catch (error) {
      await rm(file, { force: true }).catch((): void => {})

      throw error
    }
  }

  return {
    prepare: async (url: string): Promise<string> => {
      const file: string = await installer.prepare(url)
      await checked(file, url)
      fetchedFrom.set(file, url)

      return file
    },
    open: async (file: string): Promise<string> => {
      const url: string | undefined = fetchedFrom.get(file)

      if (url === undefined) {
        throw refused('the descriptor to open was not the one downloaded and checked')
      }

      const xml: string = await checked(file, url)
      const folder: string = await mkdtemp(path.join(path.dirname(file), 'checked-'))
      const copy: string = path.join(folder, 'update.appinstaller')
      await writeFile(copy, xml, { encoding: 'utf8', flag: 'wx' })

      return installer.open(copy)
    }
  }
}
