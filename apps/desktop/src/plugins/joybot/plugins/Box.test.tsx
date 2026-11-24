// Stage 6, phase 5a (brief 125): the box element. The main process's box is the wall; what the renderer may ask of
// it is only this: the plugin family's partition, kept in memory, and the plugin's own start page, nothing else.
import { act, cleanup, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))

import { closeAllPlugins, lookAtWaiting, pluginsApi, pluginsOpen } from './api'
import { Box } from './Box'

const webviews = () => Array.from(document.querySelectorAll('webview'))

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
