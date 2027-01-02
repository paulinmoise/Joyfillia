/**
 * Brief 412: the one pattern for a page's columns in a narrow window. The test runner draws no
 * stylesheet, so this pins the classes the widths hang on.
 */
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { Split, WIDE_COLUMN } from './columns'

afterEach(cleanup)

describe('columns', () => {
  it('stand side by side only where the page itself has room, and stack otherwise', () => {
    const { container } = render(
      <Split>
        <p>one</p>
      </Split>
    )

    const page = container.firstElementChild!
    const columns = screen.getByText('one').parentElement!

    expect(page.classList.contains('@container')).toBe(true)
    expect(columns.classList.contains('flex-col')).toBe(true)
    expect(columns.classList.contains('@[760px]:flex-row')).toBe(true)
  })

  it('wait for more room where there are three', () => {
    render(
      <Split three>
        <p>one</p>
      </Split>
    )

    expect(screen.getByText('one').parentElement!.classList.contains('@[960px]:flex-row')).toBe(true)
  })

  it('that wrap are never held wider than their page', () => {
    expect(WIDE_COLUMN).toContain('min-w-[min(340px,100%)]')
  })
})
