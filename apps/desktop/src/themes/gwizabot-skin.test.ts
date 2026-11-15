// GWIZABOT: the app opens in GwizaBot's own light skin, whatever the PC's
// light/dark setting is and whatever was chosen before.
import { describe, expect, it } from 'vitest'

import { BUILTIN_THEMES, DEFAULT_SKIN_NAME } from './presets'

/** Relative brightness of a `#rrggbb` colour, the same sum the theme code uses to choose light or dark. */
function brightness(hex: string): number {
  const [r, g, b] = [1, 3, 5].map(at => parseInt(hex.slice(at, at + 2), 16) / 255)

  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

describe('the GwizaBot skin', () => {
  const skin = BUILTIN_THEMES.gwizabot

  it('exists and is the default', () => {
    expect(skin).toBeDefined()
    expect(DEFAULT_SKIN_NAME).toBe('gwizabot')
  })

  it('is called GwizaBot', () => {
    expect(skin.label).toBe('GwizaBot')
  })

  it("paints GwizaBot's canvas and ink", () => {
    expect(skin.colors.background).toBe('#d3cabc')
    expect(skin.colors.foreground).toBe('#17141f')
    expect(skin.colors.primary).toBe('#17141f')
    expect(skin.colors.primaryForeground).toBe('#ffffff')
    expect(skin.colors.mutedForeground).toBe('#5e587a')
  })

  it('stays light on a PC set to dark mode', () => {
    // The dark palette is the light one, and a background this bright never gets the `.dark` class.
    expect(skin.darkColors).toEqual(skin.colors)
    expect(brightness(skin.colors.background)).toBeGreaterThan(0.5)
  })

  it('sets body text in Figtree', () => {
    expect(skin.typography?.fontSans).toMatch(/^"Figtree Variable", "Figtree", /)
  })
})
