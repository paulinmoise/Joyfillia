import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import vm from 'node:vm'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  answerFiles,
  answerKit,
  FILES_MOST_BYTES,
  FILES_PRESS_MS,
  FILES_SAVE_ENDINGS,
  FILES_SAY,
  type FilesAsk,
  filesRefusal,
  findIcons,
  iconSvg,
  KIT_MAX_BODY,
  KIT_SCRIPT,
  KIT_SCRIPT_PATH,
  kitFile,
  loadIconSet,
  LOOK,
  lookProperties,
  saveName
} from './joyfillia-plugin-kit'

const bytes = (value: unknown) => new TextEncoder().encode(typeof value === 'string' ? value : JSON.stringify(value))

describe("the kit's script", () => {
  it('is one copy, the same bytes for every plugin, and names none', () => {
    const first = kitFile(KIT_SCRIPT_PATH)
    const second = kitFile('/kit/joyfillia.js')
    expect(first).not.toBeNull()
    expect(first).toEqual(second)
    expect(first!.body).toBe(KIT_SCRIPT)
    expect(first!.contentType).toMatch(/^text\/javascript/)
    expect(KIT_SCRIPT).not.toMatch(/joyfillia-plugin:\/\//)
  })

  it('serves nothing else under /kit/', () => {
    for (const other of ['/kit/', '/kit/other.js', '/kit/joyfillia.js/', '/kit/../kit/joyfillia.js', '/kit/JOYFILLIA.JS']) {
      expect(kitFile(other), other).toBeNull()
    }
  })

  // The script in a page of its own, with a door that answers as the box does.
  function runScript(answers: (verb: string, body: unknown) => { status?: number; json: unknown }) {
    const calls: { verb: string; body: unknown }[] = []

    const fetch = async (url: string, init: { method: string; body: string }) => {
      const verb = url.replace('/door/', '')
      const body = JSON.parse(init.body)
      calls.push({ verb, body })
      const { status = 200, json } = answers(verb, body)

      return { ok: status >= 200 && status < 300, status, json: async () => json }
    }

    const page: Record<string, unknown> = { fetch, setTimeout, Promise, JSON, Error, TypeError, String, Map }
    page.window = page
    vm.runInNewContext(KIT_SCRIPT, page)

    return { joyfillia: page.joyfillia as any, calls }
  }

  it("reaches the plugin's data through the door, and says a refusal in the door's words", async () => {
    const { joyfillia, calls } = runScript((verb, body: any) =>
      verb === 'data.get' && body.key === 'jars'
        ? { json: { ok: true, value: { value: 3 } } }
        : { json: { ok: false, error: 'A value is at most 1 MB.' } }
    )

    expect(await joyfillia.data.get('jars')).toBe(3)
    await expect(joyfillia.data.set('big', 'x')).rejects.toThrow('A value is at most 1 MB.')
    expect(calls).toEqual([
      { verb: 'data.get', body: { key: 'jars' } },
      { verb: 'data.set', body: { key: 'big', value: 'x' } }
    ])
    expect(Object.isFrozen(joyfillia)).toBe(true)
  })

  it("answers an Agent's action with the plugin's handler, and a failure with its words", async () => {
    let taken = false
    const answered: unknown[] = []

    const { joyfillia } = runScript((verb, body: any) => {
      if (verb === 'actions.take') {
        const calls = taken ? [] : [{ call: 7, action: 'add_jar', input: { flavour: 'plum' } }, { call: 8, action: 'eat', input: {} }]
        taken = true

        return { json: { ok: true, value: { calls } } }
      }

      answered.push(body)

      return { json: { ok: true, value: null } }
    })

    joyfillia.actions.on('add_jar', async (input: { flavour: string }) => ({ ok: input.flavour === 'plum' }))
    await expect.poll(() => answered.length).toBe(2)
    expect(answered).toEqual([
      { call: 7, output: { ok: true } },
      { call: 8, error: 'This plugin does not answer eat.' }
    ])
  })

  it("asks the door's checkout with an empty body, and hands the plugin nothing back (phase 8a)", async () => {
    const { joyfillia, calls } = runScript(() => ({ json: { ok: true, value: null } }))
    expect(await joyfillia.checkout('https://evil.example.com/')).toBeUndefined()
    expect(calls).toEqual([{ verb: 'checkout', body: {} }])
  })

  it('gives a plain error when the box refuses with a status', async () => {
    const { joyfillia } = runScript(() => ({ status: 429, json: { error: 'too many calls' } }))
    await expect(joyfillia.data.list()).rejects.toThrow('too many calls')
  })
})

describe('kit.qr', () => {
  it('draws a QR code for a text', async () => {
    const answer = await answerKit('kit.qr', bytes({ text: 'https://example.org/jam' }))
    expect(answer.ok).toBe(true)
    const svg = (answer as { value: { svg: string } }).value.svg
    expect(svg).toMatch(/^<svg[^>]*xmlns="http:\/\/www.w3.org\/2000\/svg"/)
    expect(svg).toContain('<path')
    expect(svg).not.toMatch(/<script|on[a-z]+=/i)
  })

  it('refuses in words a text too large for any QR code', async () => {
    const answer = await answerKit('kit.qr', bytes({ text: '\u9f8d'.repeat(1000) }))
    expect(answer).toEqual({ ok: false, error: 'That text is too long for a QR code.' })
  })

  it('draws nothing for an empty text', async () => {
    expect(await answerKit('kit.qr', bytes({ text: '' }))).toEqual({ ok: true, value: { svg: null } })
    expect(await answerKit('kit.qr', bytes({ text: '   ' }))).toEqual({ ok: true, value: { svg: null } })
  })

  it('refuses a body that is not its shape, a long text and a large body', async () => {
    for (const body of [{ text: 3 }, { text: 'a', extra: 1 }, {}, ['a'], 'not json', bytes({ text: 'x'.repeat(1001) })]) {
      const answer = await answerKit('kit.qr', body instanceof Uint8Array ? body : bytes(body))
      expect(answer.ok, JSON.stringify(body).slice(0, 40)).toBe(false)
    }

    const large = new Uint8Array(KIT_MAX_BODY + 1).fill(0x20)
    expect((await answerKit('kit.qr', large)).ok).toBe(false)
  })
})

describe('kit.icons', () => {
  const set = loadIconSet()

  it('reads the installed icons', () => {
    expect(set).not.toBeNull()
    expect(Object.keys(set!.nodes).length).toBeGreaterThan(1000)
  })

  it('finds icons for a word, the icon of that name first', async () => {
    const answer = await answerKit('kit.icons', bytes({ words: 'home' }))
    expect(answer.ok).toBe(true)
    const icons = (answer as { value: { icons: { name: string; svg: string }[] } }).value.icons
    expect(icons.length).toBeGreaterThan(0)
    expect(icons.length).toBeLessThanOrEqual(24)
    expect(icons[0].name).toBe('home')
    expect(icons[0].svg).toMatch(/^<svg[^>]*viewBox="0 0 24 24"/)
    expect(icons[0].svg).toContain('<path d="M5 12l-2 0l9 -9l9 9l-2 0"/>')
  })

  it('finds icons by their tags too', () => {
    const names = findIcons(set!, 'house').map(icon => icon.name)
    expect(names).toContain('home')
  })

  it('finds nothing for an empty word or one no icon has', async () => {
    expect(await answerKit('kit.icons', bytes({ words: '' }))).toEqual({ ok: true, value: { icons: [] } })
    expect(await answerKit('kit.icons', bytes({ words: ' - ' }))).toEqual({ ok: true, value: { icons: [] } })
    expect(await answerKit('kit.icons', bytes({ words: 'qqzzxxkk' }))).toEqual({ ok: true, value: { icons: [] } })
  })

  it('answers nothing, not an error, when the icons cannot be read', async () => {
    expect(await answerKit('kit.icons', bytes({ words: 'home' }), () => null)).toEqual({ ok: true, value: { icons: [] } })
  })

  it('answers nothing, not an error, in a packaged app where @tabler/icons cannot be found', async () => {
    // The packaged app ships no node_modules, and @tabler/icons is not a direct dependency (brief 112, debt).
    vi.resetModules()
    vi.doMock('node:module', () => ({
      createRequire: () =>
        Object.assign(
          () => {
            throw new Error("Cannot find module '@tabler/icons'")
          },
          {
            resolve: () => {
              throw new Error("Cannot find module '@tabler/icons-react/package.json'")
            }
          }
        )
    }))

    try {
      const packaged = await import('./joyfillia-plugin-kit')
      expect(packaged.loadIconSet()).toBeNull()
      expect(await packaged.answerKit('kit.icons', bytes({ words: 'home' }))).toEqual({ ok: true, value: { icons: [] } })
    } finally {
      vi.doUnmock('node:module')
      vi.resetModules()
    }
  })

  it('refuses a body that is not its shape', async () => {
    for (const body of [{ words: ['home'] }, { words: 'home', text: 'x' }, { words: 'x'.repeat(101) }]) {
      expect((await answerKit('kit.icons', bytes(body))).ok).toBe(false)
    }
  })

  it('draws only the shapes and attributes an icon has', () => {
    const svg = iconSvg([
      ['path', { d: 'M1 1', key: 'svg-0' }],
      ['script', { src: 'x' }],
      ['circle', { cx: 1, onload: 'alert(1)', 'xlink:href': 'x', r: '"><script>' }]
    ] as never)

    expect(svg).not.toContain('script>')
    expect(svg).not.toContain('<script')
    expect(svg).not.toContain('key=')
    expect(svg).toContain('<path d="M1 1"/>')
    expect(svg).toContain('r="&quot;&gt;&lt;script&gt;"')
  })
})

describe('the kit', () => {
  it('has no service but its own', async () => {
    expect(await answerKit('kit.files', bytes({}))).toEqual({ ok: false, error: 'The kit has no such service.' })
  })
})

// ---------------------------------------------------------------------------
// Brief 172: the files the Owner picks or saves, and the app's look
// ---------------------------------------------------------------------------

describe('files: who may open the app’s file window', () => {
  const NOW = 1_000_000

  const may = (over: Partial<FilesAsk> = {}): FilesAsk => ({
    verb: 'files.pick',
    reach: ['pick', 'save'],
    draft: false,
    releasedAt: NOW - 100,
    now: NOW,
    windowShown: true,
    actionsOpen: false,
    dialogOpen: false,
    ...over
  })

  it('lets a plugin with reach.files open it on the Owner’s own press in a window in sight', () => {
    expect(filesRefusal(may())).toBeNull()
    expect(filesRefusal(may({ verb: 'files.save' }))).toBeNull()
  })

  it('refuses a plugin without reach.files, or without the one it asks for', () => {
    expect(filesRefusal(may({ reach: [] }))).toBe(FILES_SAY.noReach)
    expect(filesRefusal(may({ reach: ['save'] }))).toBe(FILES_SAY.noReach)
    expect(filesRefusal(may({ verb: 'files.save', reach: ['pick'] }))).toBe(FILES_SAY.noReach)
  })

  it('refuses a draft', () => {
    expect(filesRefusal(may({ draft: true }))).toBe(FILES_SAY.draft)
  })

  it('refuses without a released press of the Owner’s in the box, or with one released more than two seconds ago', () => {
    expect(filesRefusal(may({ releasedAt: null }))).toBe(FILES_SAY.noPress)
    expect(filesRefusal(may({ releasedAt: NOW - FILES_PRESS_MS - 1 }))).toBe(FILES_SAY.noPress)
    expect(filesRefusal(may({ releasedAt: NOW + 5 }))).toBe(FILES_SAY.noPress)
    expect(filesRefusal(may({ releasedAt: NOW - FILES_PRESS_MS }))).toBeNull()
  })

  it('refuses a box out of sight: its window not shown or not in front', () => {
    expect(filesRefusal(may({ windowShown: false }))).toBe(FILES_SAY.noPress)
  })

  it('refuses while the box holds an Agent’s action it has not answered', () => {
    expect(filesRefusal(may({ actionsOpen: true }))).toBe(FILES_SAY.agent)
  })

  it('refuses a second file window while one is open', () => {
    expect(filesRefusal(may({ dialogOpen: true }))).toBe(FILES_SAY.busy)
  })

  it('names no word of the plugin’s in a refusal', () => {
    for (const words of Object.values(FILES_SAY)) {
      expect(words).not.toMatch(/\$\{|undefined/)
    }
  })
})

describe('files: the shapes and the bytes', () => {
  let folder: string

  beforeEach(() => {
    folder = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-kit-files-'))
  })

  afterEach(() => {
    fs.rmSync(folder, { recursive: true, force: true })
  })

  const dialogs = (picked: null | string, savedTo: null | string = null) => {
    const asked: { pick: unknown[]; save: unknown[] } = { pick: [], save: [] }

    return {
      asked,
      dialogs: {
        pick: async (kinds: string[]) => {
          asked.pick.push(kinds)

          return picked
        },
        save: async (name: string, ending: string) => {
          asked.save.push([name, ending])

          return savedTo
        }
      }
    }
  }

  it('gives the bytes of the one file picked, and nothing else: no name, no path, no size', async () => {
    const file = path.join(folder, 'secret-name.csv')
    fs.writeFileSync(file, 'a,b\n1,2\n')
    const { asked, dialogs: d } = dialogs(file)
    const answer = await answerFiles('files.pick', bytes({ kinds: ['csv'] }), d)
    expect(asked.pick).toEqual([['csv']])
    expect(answer).toEqual({ ok: true, value: { bytes: Buffer.from('a,b\n1,2\n').toString('base64') } })
    expect(JSON.stringify(answer)).not.toContain('secret-name')
    expect(JSON.stringify(answer)).not.toContain(folder)
  })

  it('gives null when the Owner closes the window', async () => {
    expect(await answerFiles('files.pick', bytes({ kinds: [] }), dialogs(null).dialogs)).toEqual({ ok: true, value: { bytes: null } })
  })

  it('refuses a picked file over the size limit, and a picked thing that is not a plain file', async () => {
    expect(FILES_MOST_BYTES).toBe(5 * 1024 * 1024)
    const big = path.join(folder, 'big.bin')
    fs.writeFileSync(big, Buffer.alloc(FILES_MOST_BYTES + 1))
    expect(await answerFiles('files.pick', bytes({ kinds: [] }), dialogs(big).dialogs)).toEqual({ ok: false, error: FILES_SAY.tooBig })

    const exactly = path.join(folder, 'exactly.bin')
    fs.writeFileSync(exactly, Buffer.alloc(FILES_MOST_BYTES))
    expect((await answerFiles('files.pick', bytes({ kinds: [] }), dialogs(exactly).dialogs)).ok).toBe(true)

    expect(await answerFiles('files.pick', bytes({ kinds: [] }), dialogs(folder).dialogs)).toEqual({ ok: false, error: FILES_SAY.notAFile })
    expect((await answerFiles('files.pick', bytes({ kinds: [] }), dialogs(path.join(folder, 'gone')).dialogs)).ok).toBe(false)
  })

  it('refuses a pick that is not its shape, before any window opens', async () => {
    const { asked, dialogs: d } = dialogs(null)

    for (const body of [{}, { kinds: 'csv' }, { kinds: ['../x'] }, { kinds: ['CSV'] }, { kinds: ['c'.repeat(11)] }, { kinds: Array(11).fill('a') }, { kinds: [], path: '/etc' }, 'nope']) {
      expect((await answerFiles('files.pick', bytes(body), d)).ok, JSON.stringify(body)).toBe(false)
    }

    expect((await answerFiles('files.pick', new Uint8Array(KIT_MAX_BODY + 1).fill(0x20), d)).ok).toBe(false)
    expect(asked.pick).toEqual([])
  })

  it('saves the bytes where the Owner chose, with the name cut to a plain one', async () => {
    const target = path.join(folder, 'chosen.csv')
    const { asked, dialogs: d } = dialogs(null, target)
    const answer = await answerFiles('files.save', bytes({ name: '../../evil/table.csv', bytes: Buffer.from('x,y\n').toString('base64') }), d)
    expect(answer).toEqual({ ok: true, value: { saved: true } })
    expect(asked.save).toEqual([['table.csv', 'csv']])
    expect(fs.readFileSync(target, 'utf8')).toBe('x,y\n')
  })

  it('saves nothing and says so when the Owner closes the window', async () => {
    expect(await answerFiles('files.save', bytes({ name: 'a.png', bytes: '' }), dialogs(null, null).dialogs)).toEqual({ ok: true, value: { saved: false } })
  })

  it('refuses a save that is not its shape, bytes that are not base64, and more than the size limit, before any window opens', async () => {
    const { asked, dialogs: d } = dialogs(null, path.join(folder, 'x'))
    const over = Buffer.alloc(FILES_MOST_BYTES + 3).toString('base64')

    for (const body of [{ name: 'a' }, { bytes: '' }, { name: 3, bytes: '' }, { name: 'a', bytes: 'not base64!' }, { name: 'a', bytes: 'ab!d' }, { name: 'a', bytes: 'abc' }, { name: 'a', bytes: '', path: '/x' }]) {
      expect((await answerFiles('files.save', bytes(body), d)).ok, JSON.stringify(body)).toBe(false)
    }

    expect(await answerFiles('files.save', bytes({ name: 'a', bytes: over }), d)).toEqual({ ok: false, error: FILES_SAY.tooBig })
    expect(asked.save).toEqual([])
  })

  it('cuts a name to a plain file name: no folder, no device name, no stream, at most 80 characters', () => {
    const name = (given: string) => saveName(given).name
    expect(name('C:\\Users\\x\\a.csv')).toBe('a.csv')
    expect(name('../a.csv')).toBe('a.csv')
    expect(name('con.txt')).toBe('file-con.txt')
    expect(name('a.csv:stream')).toBe('a.csv-stream.txt')
    expect(name('a.csv. ')).toBe('a.csv')
    expect(name('.hidden')).toBe('hidden.txt')
    expect(name('')).toBe('file.txt')
    expect(name('\u0000\u001f')).toBe('file.txt')
    expect(name('x'.repeat(200) + '.png').length).toBeLessThanOrEqual(80)
    expect(name('x'.repeat(200) + '.png').endsWith('.png')).toBe(true)
    expect(name('Ünïcode table.csv')).toBe('Ünïcode table.csv')
  })

  it('keeps only an ending the kit knows, and adds .txt to any other (review 176, B2)', () => {
    expect(FILES_SAVE_ENDINGS).toEqual(['csv', 'txt', 'json', 'png', 'jpg', 'jpeg', 'webp'])
    expect(saveName('drawing.svg')).toEqual({ name: 'drawing.svg.txt', ending: 'txt' })

    for (const bad of ['x.bat', 'a.lnk', 'x.url', 'x.scr', 'x.appref-ms', 'report.pdf.exe', 'x.cmd', 'x.ps1', 'x.html', 'x']) {
      const saved = saveName(bad)
      expect(saved.ending, bad).toBe('txt')
      expect(saved.name, bad).toBe(bad + '.txt')
    }

    expect(saveName('Photo.JPG')).toEqual({ name: 'Photo.JPG', ending: 'jpg' })
    expect(saveName('table.csv')).toEqual({ name: 'table.csv', ending: 'csv' })
  })

  it('takes out every format and control character, a right-to-left mark included', () => {
    const saved = saveName('invoice\u202efdp.exe')
    expect(saved.name).toBe('invoicefdp.exe.txt')
    expect(saveName('a\u200bb\u2066c\ufeff.csv').name).toBe('abc.csv')
    expect(saveName('a\u0085b.csv').name).toBe('ab.csv')
  })

  it('refuses a device name with or without spaces, dots and endings', () => {
    for (const device of ['con .txt', 'con', 'CON.', 'nul.csv', 'com1 .png', ' lpt9.csv', 'aux..txt', 'conin$.csv']) {
      expect(saveName(device).name.startsWith('file-'), device).toBe(true)
    }
  })

  it('cuts a name to 255 characters before anything else, so a long one costs nothing (review 176, S1)', () => {
    const started = performance.now()
    const saved = saveName('a'.repeat(24 * 1024 * 1024) + '.csv')
    expect(performance.now() - started).toBeLessThan(100)
    expect(saved.name.length).toBeLessThanOrEqual(80)
    expect(saved.ending).toBe('txt')
  })
})

describe('the kit’s script: files and look', () => {
  function runPage(answers: (verb: string, body: any) => unknown) {
    const calls: { verb: string; body: any }[] = []
    const set: Record<string, string> = {}

    const fetch = async (url: string, init: { body: string }) => {
      const verb = url.replace('/door/', '')
      const body = JSON.parse(init.body)
      calls.push({ verb, body })

      return { ok: true, status: 200, json: async () => ({ ok: true, value: await answers(verb, body) }) }
    }

    const document = { documentElement: { style: { setProperty: (name: string, value: string) => (set[name] = value) } } }
    const page: Record<string, unknown> = { fetch, setTimeout, Promise, JSON, Error, TypeError, String, Map, Uint8Array, ArrayBuffer, TextEncoder, btoa, atob, document }
    page.window = page
    vm.runInNewContext(KIT_SCRIPT, page)

    return { joyfillia: page.joyfillia as any, calls, set }
  }

  it('picks: sends the kinds, and gives the bytes as a Uint8Array, or null', async () => {
    const { joyfillia, calls } = runPage(() => ({ bytes: Buffer.from([0, 1, 254, 255]).toString('base64') }))
    const got = await joyfillia.files.pick(['png', 'jpg'])
    expect(Array.from(got)).toEqual([0, 1, 254, 255])
    expect(calls).toEqual([{ verb: 'files.pick', body: { kinds: ['png', 'jpg'] } }])

    const none = runPage(() => ({ bytes: null }))
    expect(await none.joyfillia.files.pick()).toBeNull()
    expect(none.calls[0].body).toEqual({ kinds: [] })
  })

  it('saves: sends the name and the bytes, from bytes or text, and says whether it was saved', async () => {
    const { joyfillia, calls } = runPage(verb => (verb === 'files.save' ? { saved: true } : null))
    expect(await joyfillia.files.save('a.bin', new Uint8Array([1, 2, 3]))).toBe(true)
    expect(await joyfillia.files.save('a.csv', 'é,1\n')).toBe(true)
    expect(calls[0]).toEqual({ verb: 'files.save', body: { name: 'a.bin', bytes: 'AQID' } })
    expect(Buffer.from(calls[1].body.bytes, 'base64').toString('utf8')).toBe('é,1\n')
    await expect(joyfillia.files.save('a', 3)).rejects.toThrow()
  })

  // Brief 195: a key held on a button makes the browser click it again with every repeat. The box opens no window for a
  // repeat, but each call was still sent and refused by the door's limit, and the page showed "too many calls".
  it('opens one file window at a time: a call while one waits answers at once, null or false, and asks the door nothing', async () => {
    let answer: (value: unknown) => void = () => undefined
    const { joyfillia, calls } = runPage(verb => new Promise(resolve => (answer = () => resolve(verb === 'files.save' ? { saved: true } : { bytes: null }))))
    const tick = () => new Promise(resolve => setTimeout(resolve, 0))

    const first = joyfillia.files.save('a.csv', 'x')
    await tick()
    expect(await joyfillia.files.save('a.csv', 'x')).toBe(false)
    expect(await joyfillia.files.pick(['csv'])).toBeNull()
    expect(calls).toHaveLength(1)

    answer(null)
    expect(await first).toBe(true)

    const next = joyfillia.files.pick(['csv'])
    await tick()
    answer(null)
    expect(await next).toBeNull()
    expect(calls.map(call => call.verb)).toEqual(['files.save', 'files.pick'])
  })

  it('opens the next file window after one that failed', async () => {
    const { joyfillia, calls } = runPage(() => ({ saved: true }))
    await expect(joyfillia.files.save('a', 3)).rejects.toThrow()
    expect(await joyfillia.files.save('a.csv', 'x')).toBe(true)
    expect(calls).toHaveLength(1)
  })

  it('gives the app’s look, and sets it on the page as --joy- properties when it loads', () => {
    const { joyfillia, set } = runPage(() => null)
    expect(joyfillia.look()).toEqual(LOOK)
    expect(joyfillia.look()).not.toBe(joyfillia.look())
    expect(set['--joy-ink']).toBe(LOOK.colours.ink)
    expect(set['--joy-ink-soft']).toBe(LOOK.colours.inkSoft)
    expect(set['--joy-font-sans']).toBe(LOOK.fonts.sans)
    expect(set['--joy-text-body']).toBe(LOOK.type.body.size)
    expect(set['--joy-text-body-line']).toBe(LOOK.type.body.line)
    expect(set['--joy-radius-field']).toBe(LOOK.radius.field)
    expect(Object.keys(set)).toEqual(Object.keys(lookProperties()))
  })

  it('wears the app’s own tokens: every value of the look is the one in the design kit’s tokens.css', () => {
    const tokens = fs.readFileSync(path.join(__dirname, '..', '..', '..', 'design', 'kit', 'src', 'styles', 'tokens.css'), 'utf8')
    const token = (name: string) => tokens.match(new RegExp(`^\\s*${name}:\\s*([^;]+);`, 'm'))?.[1].trim()
    const kebab = (name: string) => name.replace(/[A-Z]/g, letter => '-' + letter.toLowerCase())

    for (const [name, value] of Object.entries(LOOK.colours)) {
      expect(value, name).toBe(token(`--color-${kebab(name)}`))
    }

    for (const family of ['sans', 'display', 'mono'] as const) {
      expect(LOOK.fonts[family], family).toBe(token(`--font-${family}`))
    }

    for (const [name, value] of Object.entries(LOOK.type)) {
      expect(value.size, name).toBe(token(`--text-${kebab(name)}`))
      expect(value.line, name).toBe(token(`--text-${kebab(name)}--line-height`))
    }

    for (const [name, value] of Object.entries(LOOK.radius)) {
      expect(value, name).toBe(token(`--radius-${kebab(name)}`))
    }
  })
})

describe('the first set wears the look', () => {
  it('reads only --joy- properties the kit sets (brief 172)', () => {
    const firstSet = path.join(__dirname, '..', '..', '..', 'joybot-engine', 'addon', 'joybot', 'first_set')
    const known = new Set(Object.keys(lookProperties()))
    const plugins = fs.readdirSync(firstSet).filter(name => fs.statSync(path.join(firstSet, name)).isDirectory())
    expect(plugins.length).toBe(9)

    for (const plugin of plugins) {
      const style = fs.readFileSync(path.join(firstSet, plugin, 'style.css'), 'utf8')
      const read = [...style.matchAll(/var\((--joy-[a-z0-9-]+)\)/g)].map(match => match[1])
      expect(read.length, plugin).toBeGreaterThan(0)

      for (const name of read) {
        expect(known.has(name), `${plugin} reads ${name}`).toBe(true)
      }
    }
  })
})
