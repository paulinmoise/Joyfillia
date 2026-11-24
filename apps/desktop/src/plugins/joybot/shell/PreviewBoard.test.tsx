import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('@hermes/plugin-sdk', () => ({
  PreviewTab: ({ tabId }: { tabId: string }) => <div data-testid="page">{tabId}</div>
}))

import { boardScale, PreviewBoard } from './PreviewBoard'

const page = (id: string, label = id) => ({ id, label })
const THREE = [page('home', 'Home'), page('cakes', 'Cakes'), page('delivery', 'Delivery')]

afterEach(cleanup)

const frames = () => screen.getAllByRole('group')

describe('the preview board', () => {
  it('draws one frame for every open page, each with its page in it', () => {
    render(<PreviewBoard onPick={vi.fn()} pages={THREE} size="desktop" />)

    expect(frames()).toHaveLength(3)
    expect(frames().map(frame => within(frame).getByTestId('page').textContent)).toEqual(['home', 'cakes', 'delivery'])
    expect(screen.getByRole('button', { name: 'Show Cakes as one page' })).toBeTruthy()
  })

  it('draws every frame at the width of the size chosen for all', () => {
    const view = render(<PreviewBoard onPick={vi.fn()} pages={THREE} size="desktop" />)
    const widths = () => frames().map(frame => frame.getAttribute('data-width'))

    expect(widths()).toEqual(['1280', '1280', '1280'])

    view.rerender(<PreviewBoard onPick={vi.fn()} pages={THREE} size="tablet" />)
    expect(widths()).toEqual(['820', '820', '820'])

    view.rerender(<PreviewBoard onPick={vi.fn()} pages={THREE} size="phone" />)
    expect(widths()).toEqual(['390', '390', '390'])
  })

  it('hands back the page whose title is pressed', () => {
    const onPick = vi.fn()

    render(<PreviewBoard onPick={onPick} pages={THREE} size="phone" />)
    fireEvent.click(screen.getByRole('button', { name: 'Show Delivery as one page' }))

    expect(onPick).toHaveBeenCalledWith('delivery')
  })

  it('scales the frames together to the height there is, never above their own size', () => {
    expect(boardScale(844, 422)).toBe(0.5)
    expect(boardScale(800, 2000)).toBe(1)
    // Not measured yet, or nothing measurable: drawn at their own size, never at zero or below.
    expect(boardScale(844, 0)).toBe(1)
    expect(boardScale(844, Number.NaN)).toBe(1)
    expect(boardScale(844, -10)).toBe(1)
  })
})
