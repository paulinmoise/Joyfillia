// Stage 6, phase 6 (brief 136): the drawing card above the message box.
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { pluginBuilds as words } from '../i18n/en/plugins'

import { DrawingCard, isDrawingPicture } from './DrawingCard'

const PNG = 'data:image/png;base64,iVBORw0KGgo='

afterEach(cleanup)

describe('the drawing card', () => {
  it('shows the picture, the name, one line and the two buttons', () => {
    const onBuild = vi.fn()
    const onChange = vi.fn()

    render(<DrawingCard does="Cake orders for the week." name="Cake orders" onBuild={onBuild} onChange={onChange} picture={PNG} />)

    expect(screen.getByRole('img', { name: words.drawing.picture('Cake orders') }).getAttribute('src')).toBe(PNG)
    expect(screen.getByText('Cake orders')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: words.drawing.build }))
    fireEvent.click(screen.getByRole('button', { name: words.drawing.change }))
    expect(onBuild).toHaveBeenCalledOnce()
    expect(onChange).toHaveBeenCalledOnce()
  })

  it('draws the name and line as text, cut, never as markup', () => {
    render(<DrawingCard does={'<img src=x onerror=alert(1)>'} name={`<b>Cake</b>\u202e${'x'.repeat(200)}`} onBuild={vi.fn()} onChange={vi.fn()} picture={PNG} />)

    const card = document.querySelector('[data-joy-drawing-card]') as HTMLElement

    expect(card.querySelectorAll('b')).toHaveLength(0)
    expect(card.querySelectorAll('img')).toHaveLength(1) // the drawing only
    expect(card.textContent).toContain('<img src=x onerror=alert(1)>')
    expect(card.textContent).not.toContain('\u202e')
  })

  it.each([
    ['an address on the network', 'https://evil.example/p.png'],
    ['a file', 'file:///C:/Users/owner/secret.png'],
    ['a picture of another kind', 'data:image/svg+xml;base64,PHN2Zz4='],
    ['a page', 'data:text/html;base64,PGI+'],
    ['words after the picture', `${PNG}" onerror="x`]
  ])('takes no picture that is %s', (_why, src) => {
    expect(isDrawingPicture(src)).toBe(false)

    render(<DrawingCard does="" name="Cake orders" onBuild={vi.fn()} onChange={vi.fn()} picture={src} />)

    expect(document.querySelectorAll('img')).toHaveLength(0)
  })
})
