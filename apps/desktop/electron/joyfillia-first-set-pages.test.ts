// Brief 195, fault 1: each first-set plugin's page, loaded as its box loads it. The add-on's own tests load each file
// alone, as a module, so two files of one page that declare the same name could not be seen there: in the box they
// are classic scripts of one page, and a name declared twice at the top stops the second file at load. Here the kit
// and the page's files run in one window, in the page's own order, each as a script of its own in the same global
// scope (`vm.Script`, the scope a browser gives classic scripts), and the page must load with no error and reach the
// kit's `actions.on` for every plugin that has actions.
import fs from 'node:fs'
import { createRequire } from 'node:module'
import path from 'node:path'
import vm from 'node:vm'

import { describe, expect, it } from 'vitest'

import { KIT_SCRIPT, KIT_SCRIPT_PATH } from './joyfillia-plugin-kit'

// jsdom is already the app's test page (the ui project runs in it); it ships no types, so only the parts used here
// are named.
interface PageConsole {
  on: (event: 'error' | 'jsdomError', listener: (...words: unknown[]) => void) => void
}

interface PageWindow {
  close: () => void
  HTMLCanvasElement: { prototype: { getContext: unknown } }
}

interface Page {
  window: PageWindow
  getInternalVMContext: () => vm.Context
}

const { JSDOM, VirtualConsole } = createRequire(__filename)('jsdom') as {
  JSDOM: new (html: string, options: { runScripts: 'outside-only'; url: string; virtualConsole: PageConsole }) => Page
  VirtualConsole: new () => PageConsole
}

const FIRST_SET = path.resolve(__dirname, '../../../joybot-engine/addon/joybot/first_set')

/** Every plugin the first set holds: each folder with a manifest. */
function firstSet(): string[] {
  return fs
    .readdirSync(FIRST_SET, { withFileTypes: true })
    .filter(entry => entry.isDirectory() && fs.existsSync(path.join(FIRST_SET, entry.name, 'plugin.json')))
    .map(entry => entry.name)
    .sort()
}

/**
 * The page's scripts in the order a browser runs them: the plain ones as they come, then the deferred ones as they
 * come. A script with no `src` never runs in a box (its content policy allows only the plugin's own files), and a
 * module or an async script is not a shape the first set uses: both are refused here so the order stays known.
 */
function pageScripts(html: string): string[] {
  const plain: string[] = []
  const deferred: string[] = []

  for (const tag of html.match(/<script\b[^>]*>/gi) ?? []) {
    const src = /\bsrc\s*=\s*"([^"]+)"/i.exec(tag)?.[1]

    if (!src || /\btype\s*=\s*"module"/i.test(tag) || /\basync\b/i.test(tag)) {
      throw new Error(`a script the box would not load in order: ${tag}`)
    }

    ;(/\bdefer\b/i.test(tag) ? deferred : plain).push(src)
  }

  return [...plain, ...deferred]
}

interface Loaded {
  errors: string[]
  doorCalls: string[]
}

/** The door's answers a page reads at its start: nothing kept yet, no action waiting. */
function doorAnswer(verb: string): unknown {
  if (verb === 'data.get') {
    return { value: null }
  }

  if (verb === 'data.list') {
    return { keys: [] }
  }

  if (verb === 'actions.take') {
    return { calls: [] }
  }

  return {}
}

async function loadPage(plugin: string): Promise<Loaded> {
  const folder = path.join(FIRST_SET, plugin)
  const html = fs.readFileSync(path.join(folder, 'index.html'), 'utf8')
  const errors: string[] = []
  const doorCalls: string[] = []
  const pageConsole = new VirtualConsole()
  pageConsole.on('jsdomError', (...words: unknown[]) => errors.push(words.map(String).join(' ')))
  pageConsole.on('error', (...words: unknown[]) => errors.push(words.map(String).join(' ')))

  const dom = new JSDOM(html.replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, ''), {
    runScripts: 'outside-only',
    url: `joyfillia-plugin://${plugin}/`,
    virtualConsole: pageConsole
  })

  const { window } = dom

  // jsdom draws nothing: a canvas's 2D context is a stand-in whose every call does nothing, as a browser's would
  // draw. What is judged here is whether the page loads, not what it draws.
  const drawsNothing: object = new Proxy(() => undefined, { get: () => drawsNothing, apply: () => drawsNothing })
  window.HTMLCanvasElement.prototype.getContext = () => drawsNothing

  Object.assign(window, {
    fetch: async (address: string) => {
      const verb = String(address).replace(/^\/door\//, '')
      doorCalls.push(verb)

      return { ok: true, json: async () => ({ ok: true, value: doorAnswer(verb) }) }
    }
  })

  const context = dom.getInternalVMContext()

  try {
    for (const src of pageScripts(html)) {
      const code = src === KIT_SCRIPT_PATH ? KIT_SCRIPT : fs.readFileSync(path.join(folder, src), 'utf8')

      try {
        new vm.Script(code, { filename: `${plugin}/${src}` }).runInContext(context)
      } catch (error) {
        errors.push(`${src}: ${String(error)}`)
      }
    }

    // What the page starts at load (its first draw, its first look at the door) runs before anything is judged.
    await new Promise(resolve => setTimeout(resolve, 100))
  } finally {
    window.close()
  }

  return { errors, doorCalls }
}

function actionsOf(plugin: string): unknown[] {
  const manifest = JSON.parse(fs.readFileSync(path.join(FIRST_SET, plugin, 'plugin.json'), 'utf8')) as { actions?: unknown[] }

  return manifest.actions ?? []
}

describe("the first set's pages, loaded as the box loads them (brief 195)", () => {
  it('holds the nine', () => {
    expect(firstSet()).toEqual(['board', 'colours', 'data-table', 'icons', 'notepad', 'pictures', 'qr-codes', 'timeline', 'timer'])
  })

  it.each(firstSet())('%s: its files load together in one scope with no error, and its actions reach the kit', async plugin => {
    const loaded = await loadPage(plugin)

    expect(loaded.errors).toEqual([])

    if (actionsOf(plugin).length > 0) {
      expect(loaded.doorCalls).toContain('actions.take')
    }
  })
})

describe('pageScripts', () => {
  it('runs the plain scripts as they come, then the deferred ones', () => {
    const html =
      '<script src="/kit/joyfillia.js"></script><script src="app.js" defer></script><script src="rules.js"></script>'

    expect(pageScripts(html)).toEqual(['/kit/joyfillia.js', 'rules.js', 'app.js'])
  })

  it('refuses a script it cannot place: inline, a module, async', () => {
    expect(() => pageScripts('<script>go()</script>')).toThrow()
    expect(() => pageScripts('<script type="module" src="a.js"></script>')).toThrow()
    expect(() => pageScripts('<script async src="a.js"></script>')).toThrow()
  })

  it('finds two files of one page that declare the same name, as a browser does', () => {
    const page = new JSDOM('', { runScripts: 'outside-only', url: 'joyfillia-plugin://probe/', virtualConsole: new VirtualConsole() })
    const context = page.getInternalVMContext()

    try {
      new vm.Script('function clean() {}').runInContext(context)

      expect(() => new vm.Script('const { clean } = {}').runInContext(context)).toThrow(/already been declared/)
    } finally {
      page.window.close()
    }
  })
})
