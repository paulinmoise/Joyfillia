import vm from 'node:vm'

import { describe, expect, it, vi } from 'vitest'

import { answerKit, findIcons, iconSvg, KIT_MAX_BODY, KIT_SCRIPT, KIT_SCRIPT_PATH, kitFile, loadIconSet } from './joyfillia-plugin-kit'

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
