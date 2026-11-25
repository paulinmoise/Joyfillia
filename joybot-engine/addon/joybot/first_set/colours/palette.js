// The colours' rules, apart from the page so they can be tried alone. A colour is "#rrggbb" in lower case.
// Its names live inside this function, so the page's app.js may use the same names (brief 195).
;(function (root) {
  'use strict'


  // A colour code (#rgb or #rrggbb, the # optional) as "#rrggbb", or null when it is not one.
  function readColour(value) {
    if (typeof value !== 'string') return null
    const m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(value.trim())
    if (!m) return null
    const hex = m[1].length === 3 ? [...m[1]].map(c => c + c).join('') : m[1]
    return '#' + hex.toLowerCase()
  }

  const rgb = code => [1, 3, 5].map(i => parseInt(code.slice(i, i + 2), 16))
  const hex = parts => '#' + parts.map(n => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, '0')).join('')

  function toHsl(code) {
    const [r, g, b] = rgb(code).map(n => n / 255)
    const max = Math.max(r, g, b)
    const min = Math.min(r, g, b)
    const l = (max + min) / 2
    const d = max - min
    if (d === 0) return [0, 0, l]
    const s = d / (1 - Math.abs(2 * l - 1))
    let h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4
    h = (h * 60 + 360) % 360
    return [h, s, l]
  }

  function fromHsl(h, s, l) {
    const c = (1 - Math.abs(2 * l - 1)) * s
    const x = c * (1 - Math.abs(((h / 60) % 2) - 1))
    const m = l - c / 2
    const [r, g, b] = h < 60 ? [c, x, 0] : h < 120 ? [x, c, 0] : h < 180 ? [0, c, x] : h < 240 ? [0, x, c] : h < 300 ? [x, 0, c] : [c, 0, x]
    return hex([(r + m) * 255, (g + m) * 255, (b + m) * 255])
  }

  function luminance(code) {
    const [r, g, b] = rgb(code).map(n => {
      const v = n / 255
      return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4
    })
    return 0.2126 * r + 0.7152 * g + 0.0722 * b
  }

  // The standard contrast ratio of two colours, 1 to 21, to two places.
  function contrast(a, b) {
    const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
    return Math.round(((hi + 0.05) / (lo + 0.05)) * 100) / 100
  }

  function grade(ratio) {
    return ratio >= 7 ? 'AAA' : ratio >= 4.5 ? 'AA' : ratio >= 3 ? 'large text only' : 'too low'
  }

  // Nine swatches of one hue: four lighter, the base, four darker. Each has its code and a plain note on
  // how readable it is against white and against black.
  function palette(base) {
    const code = readColour(base)
    if (code === null) throw new Error('That is not a colour code. Use a code like #3366cc.')
    const [h, s, l] = toHsl(code)
    const codes = []
    for (let i = 4; i >= 1; i--) codes.push(fromHsl(h, s, l + ((0.96 - l) * i) / 5))
    codes.push(code)
    for (let i = 1; i <= 4; i++) codes.push(fromHsl(h, s, l - ((l - 0.08) * i) / 5))
    return codes.map(c => {
      const onWhite = contrast(c, '#ffffff')
      const onBlack = contrast(c, '#000000')
      return { code: c, onWhite, onBlack, note: `On white ${onWhite}:1, ${grade(onWhite)}. On black ${onBlack}:1, ${grade(onBlack)}.` }
    })
  }

  const rules = { readColour, contrast, palette, grade }
  if (typeof module !== 'undefined' && module.exports) module.exports = rules
  else root.ColoursRules = rules
})(typeof window !== 'undefined' ? window : globalThis)
