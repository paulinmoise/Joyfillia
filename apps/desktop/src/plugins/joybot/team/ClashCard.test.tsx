// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'

import { ClashCard } from './ClashCard'

afterEach(cleanup)

it('draws the letters a person could not see in a clashing file’s name, and hands back the name itself', async () => {
  const path = 'a\u202egnp.b'
  const onKeep = vi.fn().mockResolvedValue(undefined)
  const version = { is: 'text', text: 'Sponge 11' } as const
  const { container } = render(<ClashCard files={[{ path, folder: version, copy: version }]} name="Frank" onKeep={onKeep} />)

  fireEvent.click(screen.getAllByRole('button')[1])
  expect(container.textContent).toContain('a[U+202E]gnp.b')
  expect(container.textContent).not.toContain('\u202e')
  fireEvent.click(screen.getAllByRole('button')[0])
  expect(onKeep).toHaveBeenCalledWith([path])
})
