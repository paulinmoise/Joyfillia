// Joyfillia's rule for the engine app's own plugins folder (ledger, 23 November 2026; stage 6 design, threat
// row "The engine app's own plugins, unboxed"): a plugin found in `desktop-plugins` runs with the whole app's
// authority, so it starts switched off. The Owner's own switch still wins, and Joyfillia's bundled screens,
// which do not come from that folder, still load.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { HermesReadDirResult } from '@/global'

import { discoverBundledPlugins } from './plugins'
import { $pluginDecisions, $pluginRecords } from './plugins-store'
import { discoverRuntimePlugins } from './runtime-loader'
import { routeBlobImportsToDataUrls } from './runtime-loader.test-helpers'

const root = '/local/.hermes/desktop-plugins'
const readDir = vi.fn<(path: string) => Promise<HermesReadDirResult>>()
const readFileText = vi.fn<(path: string) => Promise<{ text: string }>>()

function stubDisk(folders: Record<string, Record<string, string>>) {
  readDir.mockImplementation(async dir => {
    if (dir === root) {
      return { entries: Object.keys(folders).map(name => ({ isDirectory: true, name, path: `${root}/${name}` })) }
    }

    const name = Object.keys(folders).find(entry => dir === `${root}/${entry}`)

    return {
      entries: Object.keys(name ? folders[name] : {}).map(file => ({ isDirectory: false, name: file, path: `${dir}/${file}` }))
    }
  })
  readFileText.mockImplementation(async file => {
    const name = Object.keys(folders).find(entry => file.startsWith(`${root}/${entry}/`))

    return { text: name ? (folders[name][file.slice(`${root}/${name}/`.length)] ?? '') : '' }
  })
}

let restore: () => void
const register = vi.fn()

beforeEach(() => {
  $pluginRecords.set({})
  $pluginDecisions.set({})
  register.mockReset()
  readDir.mockReset()
  readFileText.mockReset()
  ;(globalThis as unknown as { __offRegister: unknown }).__offRegister = register
  ;(window as unknown as { hermesDesktop: unknown }).hermesDesktop = {
    desktopPluginsRoot: vi.fn(async () => root),
    onPreviewFileChanged: vi.fn(),
    readDir,
    readFileText,
    stopPreviewFileWatch: vi.fn(async () => true),
    watchDirectory: vi.fn(async () => ({ id: 'd' })),
    watchPreviewFile: vi.fn(async () => ({ id: 'w' }))
  }

  restore = routeBlobImportsToDataUrls()
})

afterEach(() => {
  restore()
  delete (window as unknown as { hermesDesktop?: unknown }).hermesDesktop
  delete (globalThis as unknown as { __offRegister?: unknown }).__offRegister
})

const STANDALONE = 'export default { id: "dropped", register: globalThis.__offRegister }'

describe("a plugin in the engine app's desktop-plugins folder", () => {
  it('inventories switched off and never registers', async () => {
    stubDisk({ dropped: { 'plugin.js': STANDALONE } })

    await discoverRuntimePlugins()

    expect($pluginRecords.get().dropped).toMatchObject({ kind: 'disk', status: 'disabled' })
    expect(register).not.toHaveBeenCalled()
  })

  it('stays off even when it says it starts on', async () => {
    stubDisk({ eager: { 'plugin.js': 'export default { id: "eager", defaultEnabled: true, register: globalThis.__offRegister }' } })

    await discoverRuntimePlugins()

    expect($pluginRecords.get().eager).toMatchObject({ status: 'disabled' })
    expect(register).not.toHaveBeenCalled()
  })

  it("loads when the Owner switched it on himself", async () => {
    $pluginDecisions.set({ dropped: true })
    stubDisk({ dropped: { 'plugin.js': STANDALONE } })

    await discoverRuntimePlugins()

    expect($pluginRecords.get().dropped).toMatchObject({ status: 'loaded' })
    expect(register).toHaveBeenCalledTimes(1)
  })
})

describe("Joyfillia's own bundled screens", () => {
  it('still load', () => {
    stubDisk({})

    discoverBundledPlugins()

    expect($pluginRecords.get().joybot).toMatchObject({ kind: 'bundled', status: 'loaded' })
  })
})
