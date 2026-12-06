// JOYBOT: brief 282, slice 2. Builds the Approval window's page and preload into dist/: its script for the browser, its
// style with JoyBot's tokens on :root and the fonts inside (its content policy loads nothing from outside), its HTML,
// the preload, and the mascots drawn to still images (slice 6a). Called by bundle-electron-main.mjs.
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

/** The `--name: value;` lines of the tokens' `@theme` block, as plain variables on :root. */
export function themeVariables(css) {
  const block = /@theme\s*\{([\s\S]*?)\n\}/.exec(css)?.[1] ?? ''
  const lines = [...block.matchAll(/^\s*(--[a-z0-9-]+)\s*:\s*([^;]+);/gm)].map(([, name, value]) => `  ${name}: ${value.trim()};`)

  return `:root {\n${lines.join('\n')}\n}\n`
}

/** Brief 282, slice 6a: draws each mascot's small art (src/plugins/joybot/ui/mascots/art.tsx) to a still SVG in the
 *  page's folder, `mascots/<name>.svg`, with the app's own React; the page shows them as images (`img-src 'self'`). */
export async function drawMascots({ build, desktop, out }) {
  const target = join(out, 'approval-dialog/mascots')
  const scratch = mkdtempSync(join(tmpdir(), 'joyfillia-mascots-'))
  const drawer = join(scratch, 'draw.cjs')
  const entry = [
    "import { renderToStaticMarkup } from 'react-dom/server'",
    "import { SMALL } from './src/plugins/joybot/ui/mascots/art'",
    'export const drawn = Object.fromEntries(Object.entries(SMALL).map(([name, art]) =>',
    '  [name, renderToStaticMarkup(<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 128">{art(name)}</svg>)]))'
  ].join('\n')

  try {
    await build({
      absWorkingDir: desktop, bundle: true, logLevel: 'warning', platform: 'node', format: 'cjs', jsx: 'automatic',
      define: { 'process.env.NODE_ENV': '"production"' },
      stdin: { contents: entry, resolveDir: desktop, loader: 'tsx', sourcefile: 'draw-mascots.tsx' },
      outfile: drawer
    })
    const { drawn } = createRequire(import.meta.url)(drawer)

    mkdirSync(target, { recursive: true })
    for (const [name, svg] of Object.entries(drawn)) {writeFileSync(join(target, `${name}.svg`), svg)}
  } finally {
    rmSync(scratch, { recursive: true, force: true })
  }
}

export async function bundleApprovalDialog({ build, desktop, out, common }) {
  const page = join(desktop, 'electron/approval-dialog')
  const target = join(out, 'approval-dialog')

  mkdirSync(target, { recursive: true })
  await build({ ...common, entryPoints: [join(desktop, 'electron/approval-preload.ts')], format: 'cjs', outfile: join(out, 'approval-preload.js') })
  await build({
    absWorkingDir: desktop, bundle: true, logLevel: 'info', platform: 'browser', target: 'chrome120', format: 'iife',
    entryPoints: [join(page, 'dialog.ts')], outfile: join(target, 'dialog.js')
  })
  const theme = themeVariables(readFileSync(join(desktop, 'src/plugins/joybot/ui/tokens.css'), 'utf8'))

  await build({
    absWorkingDir: desktop, bundle: true, logLevel: 'info', loader: { '.woff2': 'dataurl', '.woff': 'dataurl' },
    stdin: { contents: `@import './dialog.css';\n${theme}`, resolveDir: page, loader: 'css', sourcefile: 'dialog-theme.css' },
    outfile: join(target, 'dialog.css')
  })
  copyFileSync(join(page, 'index.html'), join(target, 'index.html'))
  await drawMascots({ build, desktop, out })
}
