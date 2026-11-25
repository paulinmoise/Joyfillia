// Stage 6, phase 5a (brief 125): the box element. The main process's box is the wall; what the renderer may ask of
// it is only this: the plugin family's partition, kept in memory, and the plugin's own start page, nothing else.
import { act, cleanup, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))

import { closeAllPlugins, lookAtWaiting, pluginsApi, pluginsOpen } from './api'
import { Box, HAND_OVER_MS, TAB_MS } from './Box'

const webviews = () => Array.from(document.querySelectorAll<HTMLElement>('webview'))

beforeEach(() => closeAllPlugins())
afterEach(cleanup)

describe('the box element', () => {
  it('is a webview on its own partition and the plugin scheme, and nothing more', () => {
    render(<Box id="notepad" workspace={3} />)

    const [view] = webviews()

    expect(webviews()).toHaveLength(1)
    expect(view.getAttribute('partition')).toBe('joyfillia-plugin-notepad-3')
    expect(view.getAttribute('src')).toBe('joyfillia-plugin://notepad/')
    expect(view.getAttributeNames().sort()).toEqual(['class', 'partition', 'src'])
  })

  it('has its partition before its page, so the page never loads in another session', () => {
    const order: string[] = []
    const make = document.createElement.bind(document)

    const spy = (tag: string, options?: ElementCreationOptions) => {
      const element = make(tag, options)

      if (tag === 'webview') {
        const set = element.setAttribute.bind(element)

        element.setAttribute = (name: string, value: string) => {
          order.push(name)
          set(name, value)
        }
      }

      return element
    }

    document.createElement = spy as typeof document.createElement

    try {
      render(<Box id="notepad" workspace={3} />)
    } finally {
      document.createElement = make
    }

    expect(order.indexOf('partition')).toBeLessThan(order.indexOf('src'))
  })

  it.each(['nodeintegration', 'nodeintegrationinsubframes', 'preload', 'allowpopups', 'disablewebsecurity', 'webpreferences', 'plugins', 'useragent', 'httpreferrer'])(
    'gives the guest no %s',
    attribute => {
      render(<Box id="notepad" workspace={3} />)

      expect(webviews()[0].hasAttribute(attribute)).toBe(false)
    }
  )

  it('keeps its partition in memory: never a persist: one', () => {
    render(<Box id="notepad" workspace={3} />)

    expect(webviews()[0].getAttribute('partition')).not.toMatch(/^persist:/)
  })

  it.each([
    ['an id with capitals', 'Notepad', 3],
    ['an id that leaves its scheme', 'a/../b', 3],
    ['an id of digits, read as an address', '1234', 3],
    ['no Workspace', 'notepad', 0],
    ['a Workspace that is not a whole number', 'notepad', 2.5]
  ])('draws no webview for %s', (_why, id, workspace) => {
    render(<Box id={id as string} workspace={workspace as number} />)

    expect(webviews()).toHaveLength(0)
  })

  it('is gone when it is stopped', () => {
    const view = render(<Box id="notepad" workspace={3} />)

    view.unmount()

    expect(webviews()).toHaveLength(0)
  })

  it('opens again on the other partition when the Workspace changes', () => {
    const view = render(<Box id="notepad" workspace={3} />)

    view.rerender(<Box id="notepad" workspace={4} />)

    expect(webviews().map(found => found.getAttribute('partition'))).toEqual(['joyfillia-plugin-notepad-4'])
  })

  it('shows nothing the page says outside its box: its title is never read', () => {
    render(<Box id="notepad" workspace={3} />)

    const title = Object.assign(new Event('page-title-updated'), { title: '<img src=x onerror="alert(1)">Joyfillia asks for your key' })

    webviews()[0].dispatchEvent(title)

    expect(document.body.innerHTML).not.toContain('onerror')
    expect(document.body.textContent).not.toContain('asks for your key')
  })

  it('as a tab, closes the box out of sight for the same plugin in that Workspace, and only that one', async () => {
    brain.call.mockResolvedValueOnce({
      plugins: [{ id: 'notepad', name: 'Notepad', description: '', version: '1.0.0', kind: 'simple', reach: { network: [], account: null, files: [], checkout: null }, actions: [], maker: 'Joyfillia', came_from: 'first_set' }],
      paused: false
    })
    await pluginsApi.list()
    lookAtWaiting(
      [
        { plugin: 'notepad', workspace: 3, draft: false },
        { plugin: 'notepad', workspace: 4, draft: false }
      ],
      0
    )

    render(<Box id="notepad" inTab workspace={3} />)

    expect(pluginsOpen().outOfSight.map(box => box.workspace)).toEqual([4])
  })
})

describe('files dragged over the window (review 176, S5)', () => {
  const drag = (type: string, types: string[], target: EventTarget = window) => {
    const event = new Event(type, { bubbles: true, cancelable: true })
    Object.defineProperty(event, 'dataTransfer', { value: { types } })
    Object.defineProperty(event, 'relatedTarget', { value: null })
    act(() => {
      target.dispatchEvent(event)
    })

    return event
  }

  const cover = () => document.querySelector('[data-joy-plugin-drop-cover]')

  it('covers the box while a drag carrying files is over the window, and takes the drop itself', () => {
    render(<Box id="notepad" workspace={3} />)
    expect(cover()).toBeNull()

    drag('dragenter', ['Files'])
    expect(cover()).not.toBeNull()
    const dropped = drag('drop', ['Files'], cover()!)
    expect(dropped.defaultPrevented).toBe(true)
    expect(cover()).toBeNull()
  })

  it('leaves a drag of text alone, and uncovers when the drag leaves the window', () => {
    render(<Box id="notepad" workspace={3} />)
    drag('dragenter', ['text/plain'])
    expect(cover()).toBeNull()
    drag('dragenter', ['Files'])
    drag('dragleave', ['Files'])
    expect(cover()).toBeNull()
  })
})

// Brief 195, fault 2. Measured on the real app: after a guest that held the keyboard is destroyed, a later click in a
// box gives its field the caret but the keys go to the app's page. The box hands its guest the keyboard by blurring and
// focusing its webview, and only when the webview took the focus with a press of the Owner's let go in that box (the
// box's main process tells the window, `BOX_PRESS_CHANNEL`).
describe('the keyboard, handed to the box only after the Owner presses in it (brief 195)', () => {
  let pressed: ((partition: string) => void)[] = []
  let active: Element | null = null
  const desktop = window as unknown as { hermesDesktop?: unknown }
  let before: unknown

  beforeEach(() => {
    pressed = []
    active = null
    before = desktop.hermesDesktop
    desktop.hermesDesktop = {
      ...(before as object),
      onPluginBoxPress: (callback: (partition: string) => void) => {
        pressed.push(callback)

        return () => {
          pressed = pressed.filter(listener => listener !== callback)
        }
      }
    }
    Object.defineProperty(document, 'activeElement', { configurable: true, get: () => active })
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-11-25T01:00:00Z'))
  })

  afterEach(() => {
    vi.useRealTimers()
    delete (document as unknown as Record<string, unknown>).activeElement
    desktop.hermesDesktop = before
  })

  function shown(id = 'notepad') {
    render(<Box id={id} workspace={3} />)
    const view = webviews()[0]
    const blur = vi.spyOn(view, 'blur').mockImplementation(() => undefined)

    const focus = vi.spyOn(view, 'focus').mockImplementation(() => {
      view.dispatchEvent(new FocusEvent('focus'))
    })

    return { view, blur, focus }
  }

  const takesFocus = (view: Element) => {
    active = view
    view.dispatchEvent(new FocusEvent('focus'))
  }

  const pressIn = (partition: string) => pressed.forEach(listener => listener(partition))

  it('hands the keyboard over once when the webview took the focus and a press in this box was let go', () => {
    const { view, blur, focus } = shown()
    takesFocus(view)
    pressIn('joyfillia-plugin-notepad-3')

    expect(blur).toHaveBeenCalledTimes(1)
    expect(focus).toHaveBeenCalledTimes(1)
    expect(blur.mock.invocationCallOrder[0]).toBeLessThan(focus.mock.invocationCallOrder[0])
  })

  it('does the same when the press is heard before the focus', () => {
    const { view, blur, focus } = shown()
    pressIn('joyfillia-plugin-notepad-3')
    takesFocus(view)

    expect(blur).toHaveBeenCalledTimes(1)
    expect(focus).toHaveBeenCalledTimes(1)
  })

  it("never on a focus with no press: a page's own script, or the app focusing the box", () => {
    const { view, blur, focus } = shown()
    takesFocus(view)
    vi.advanceTimersByTime(HAND_OVER_MS * 3)

    expect(blur).not.toHaveBeenCalled()
    expect(focus).not.toHaveBeenCalled()
  })

  it('never when a box is merely shown, nor on a press with no focus', () => {
    const { blur, focus } = shown()
    pressIn('joyfillia-plugin-notepad-3')

    expect(blur).not.toHaveBeenCalled()
    expect(focus).not.toHaveBeenCalled()
  })

  it('never on a press in another box, or in this plugin in another Workspace', () => {
    const { view, blur } = shown()
    takesFocus(view)
    pressIn('joyfillia-plugin-board-3')
    pressIn('joyfillia-plugin-notepad-4')

    expect(blur).not.toHaveBeenCalled()
  })

  it('never when the press and the focus are further apart than the hand-over allows', () => {
    const { view, blur } = shown()
    pressIn('joyfillia-plugin-notepad-3')
    vi.advanceTimersByTime(HAND_OVER_MS + 1)
    takesFocus(view)

    expect(blur).not.toHaveBeenCalled()
  })

  it('never when the focus has already left the box', () => {
    const { view, blur } = shown()
    takesFocus(view)
    active = document.body
    pressIn('joyfillia-plugin-notepad-3')

    expect(blur).not.toHaveBeenCalled()
  })

  it('hands over once per press and focus, not again on a later press in a box that kept the focus', () => {
    const { view, blur } = shown()
    takesFocus(view)
    pressIn('joyfillia-plugin-notepad-3')
    pressIn('joyfillia-plugin-notepad-3')

    expect(blur).toHaveBeenCalledTimes(1)
  })

  // Review 206, F6: the Owner's own Tab that moves the focus onto the box hands it the keyboard too. Measured on the
  // real app: in the Tab's own task the app's page loses the focus (a window blur); a few milliseconds later, in a task
  // of its own, the window blurs again with the webview active, then the webview's focus comes. A key the browser made
  // is `isTrusted`, which jsdom cannot make, so the window's own key listener is called with one.
  function shownWithKeys(id = 'notepad') {
    const add = vi.spyOn(window, 'addEventListener')
    const box = shown(id)
    const keydown = add.mock.calls.find(([type]) => type === 'keydown')?.[1] as ((event: Partial<KeyboardEvent>) => void) | undefined
    add.mockRestore()

    return { ...box, press: (key: Partial<KeyboardEvent>) => keydown?.({ isTrusted: true, key: 'Tab', ...key }) }
  }

  const windowBlurs = () => window.dispatchEvent(new FocusEvent('blur'))

  /** The Owner's Tab out of the app's page, then the focus settling on `view`, as measured. */
  function tabsOnto(view: Element, press: (key: Partial<KeyboardEvent>) => void, key: Partial<KeyboardEvent> = {}) {
    press(key)
    windowBlurs()
    vi.advanceTimersByTime(3)
    active = view
    windowBlurs()
    takesFocus(view)
  }

  it("hands the keyboard over when the Owner's Tab, or Shift+Tab, moves the focus onto the box", () => {
    const { view, blur, focus, press } = shownWithKeys()
    tabsOnto(view, press)

    expect(blur).toHaveBeenCalledTimes(1)
    expect(focus).toHaveBeenCalledTimes(1)
    expect(blur.mock.invocationCallOrder[0]).toBeLessThan(focus.mock.invocationCallOrder[0])

    active = document.body
    window.dispatchEvent(new FocusEvent('focus'))
    tabsOnto(view, press, { shiftKey: true })

    expect(blur).toHaveBeenCalledTimes(2)
  })

  it("never on a Tab a script made, on another key, or on Tab with Ctrl, Alt or the Windows key (the app's shortcuts)", () => {
    const { view, blur, press } = shownWithKeys()
    const scripted = () => window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Tab' }))
    tabsOnto(view, scripted)

    for (const key of [{ key: 'a' }, { ctrlKey: true }, { altKey: true }, { metaKey: true }]) {
      active = document.body
      tabsOnto(view, press, key)
    }

    expect(blur).not.toHaveBeenCalled()
  })

  it("never on a page's own focus(): a Tab that moved the focus inside the app's page, then the box focused", () => {
    const { view, blur, press } = shownWithKeys()
    press({})
    vi.advanceTimersByTime(3)
    windowBlurs()
    takesFocus(view)

    expect(blur).not.toHaveBeenCalled()
  })

  it('never when the Tab took the focus somewhere else first, and the box is focused after', () => {
    const { view, blur, press } = shownWithKeys()
    press({})
    windowBlurs()
    vi.advanceTimersByTime(3)
    active = document.createElement('webview')
    windowBlurs()
    takesFocus(view)

    expect(blur).not.toHaveBeenCalled()
  })

  it('never when the focus comes back to the app first, nor later than the Tab allows', () => {
    const first = shownWithKeys()
    first.press({})
    windowBlurs()
    window.dispatchEvent(new FocusEvent('focus'))
    takesFocus(first.view)

    expect(first.blur).not.toHaveBeenCalled()

    active = document.body
    first.press({})
    windowBlurs()
    vi.advanceTimersByTime(TAB_MS + 1)
    takesFocus(first.view)

    expect(first.blur).not.toHaveBeenCalled()
  })

  it('stops listening to the keys and the window when it is taken down', () => {
    const remove = vi.spyOn(window, 'removeEventListener')
    const shownBox = render(<Box id="notepad" workspace={3} />)
    shownBox.unmount()
    const types = remove.mock.calls.map(([type]) => type)
    remove.mockRestore()

    expect(types).toEqual(expect.arrayContaining(['keydown', 'blur', 'focus']))
  })

  it('gives the focus back before it is taken down while it holds it, and stops listening', () => {
    const shownBox = render(<Box id="notepad" workspace={3} />)
    const view = webviews()[0]
    const blur = vi.spyOn(view, 'blur').mockImplementation(() => undefined)
    active = view
    shownBox.unmount()

    expect(blur).toHaveBeenCalledTimes(1)
    expect(pressed).toHaveLength(0)
  })

  it('takes nothing down it does not hold: a box without the focus is removed without a blur', () => {
    const shownBox = render(<Box id="notepad" workspace={3} />)
    const blur = vi.spyOn(webviews()[0], 'blur').mockImplementation(() => undefined)
    active = document.body
    shownBox.unmount()

    expect(blur).not.toHaveBeenCalled()
  })
})
