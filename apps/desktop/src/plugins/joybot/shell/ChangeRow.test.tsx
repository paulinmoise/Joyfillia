import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import type { FolderChange } from '../history'

import { ChangeRow } from './ChangeRow'

afterEach(cleanup)

const row = (change: FolderChange) => {
  render(
    <ul>
      <ChangeRow change={change} />
    </ul>
  )

  return screen.getByRole('listitem')
}

describe('one change since the last save', () => {
  it('writes out the hidden signs of the file’s name, its place and its earlier name', () => {
    const shown = row({ path: 'a\u200bb/invoice\u202egpj.txt', was: 'old\u202e.txt', kind: 'renamed' })

    expect(shown.textContent).toContain('invoice[U+202E]gpj.txt')
    expect(shown.textContent).toContain('a[U+200B]b/')
    expect(shown.textContent).toContain('old[U+202E].txt')
    expect(shown.textContent).not.toMatch(/[\u200b\u202e]/)
  })

  it('says the Agent’s sentence, with the real file, its kind and who made it', () => {
    const shown = row({ path: 'site/index.html', kind: 'changed', said: { sentence: 'The order button is bigger and pink', by: 'Frank' } })

    expect([...shown.querySelectorAll('span')].map(one => one.textContent).filter(Boolean)).toEqual(
      expect.arrayContaining(['The order button is bigger and pink', 'site/index.html', 'Frank', 'Changed'])
    )
    expect(screen.queryByText('index.html')).toBeNull()
  })

  it('never cuts the file’s path when a sentence stands where its name was', () => {
    row({ path: 'site/checkout/payment-details.html', kind: 'changed', said: { sentence: 'Fixed a typo in the notes file', by: 'Frank' } })

    expect(screen.getByText('site/checkout/payment-details.html').className).toContain('wrap-anywhere')
    expect(screen.getByText('site/checkout/payment-details.html').className).not.toContain('truncate')
  })

  it('shows the file’s name and nobody’s when nothing was said', () => {
    const shown = row({ path: 'site/index.html', kind: 'new' })

    expect(shown.textContent).toBe('index.htmlsite/index.htmlNew')
  })

  it('draws a sentence as text, whatever is in it', () => {
    const sentence = '<img src=x onerror="alert(1)"> [open](https://example.org)'
    const shown = row({ path: 'a.md', kind: 'renamed', was: 'b.md', said: { sentence, by: '<b>Frank</b>' } })

    expect(screen.getByText(sentence)).toBeTruthy()
    expect(shown.querySelector('img, a, b')).toBeNull()
    expect(screen.getByText('was b.md')).toBeTruthy()
  })
})
