// JOYBOT: brief 282, slice 2. Builds the Approval window's page and preload into dist/: its script for the browser, its
// style with JoyBot's tokens on :root and the fonts inside (its content policy loads nothing from outside), its HTML,
// and the preload. Called by bundle-electron-main.mjs.
import { copyFileSync, mkdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

/** The `--name: value;` lines of the tokens' `@theme` block, as plain variables on :root. */
export function themeVariables(css) {
  const block = /@theme\s*\{([\s\S]*?)\n\}/.exec(css)?.[1] ?? ''
  const lines = [...block.matchAll(/^\s*(--[a-z0-9-]+)\s*:\s*([^;]+);/gm)].map(([, name, value]) => `  ${name}: ${value.trim()};`)

  return `:root {\n${lines.join('\n')}\n}\n`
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
}
