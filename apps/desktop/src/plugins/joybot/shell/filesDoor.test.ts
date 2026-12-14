import { describe, expect, it, vi } from 'vitest'

import { askForFile, onFileAsked } from './filesDoor'

describe('the door to the Files tool', () => {
  it('says no while nobody answers', () => {
    expect(askForFile(1, 'brain/Prices.md')).toBe(false)
  })

  it('passes the Workspace and the path, and says what the sidebar said', () => {
    const listener = vi.fn(() => true)
    const stop = onFileAsked(listener)

    expect(askForFile(1, 'brain/Prices.md')).toBe(true)
    expect(listener).toHaveBeenCalledWith(1, 'brain/Prices.md')

    stop()
    expect(askForFile(1, 'brain/Prices.md')).toBe(false)
  })

  it('says no when the sidebar cannot show it', () => {
    const stop = onFileAsked(() => false)

    expect(askForFile(1, 'brain/Prices.md')).toBe(false)
    stop()
  })
})
