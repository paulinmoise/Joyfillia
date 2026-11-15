# GwizaBot: working in this fork

This repository is a fork of Hermes Agent at release `v0.23.1` (remote `upstream`), on branch `gwizabot`. GwizaBot is built on top of it. The design, plans and research notes live in the sibling repository `..\gwizabot` (`docs/`).

## Rules

1. **The engine is not edited.** Nothing under the Python folders (`agent/`, `gateway/`, `tui_gateway/`, `hermes_cli/`, `tools/`, `plugins/`, `cron/`, and the `.py` files at the root) is changed. Check with:
   `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron "*.py"` (must print nothing).
2. **GwizaBot's own code lives in `apps/desktop/src/plugins/gwizabot/`.** It is found automatically as a bundled plugin.
3. **Every edit to a Hermes desktop file carries a comment starting `GWIZABOT:`** saying why, so Hermes updates can be merged later. List them with `git grep -n "GWIZABOT:"`.
4. **Nothing runs on sample data.** A part with no real source shows an empty state or is not shown.
5. **No password, key or token** is printed, logged or written to a file by GwizaBot's code.

## Start the app from source (Windows, PowerShell)

```powershell
$env:HERMES_HOME = 'D:\VIBE CODING\GwizaBot\gwizabot-dev-home'
$env:HERMES_RUNTIME_DIR = Join-Path $env:HERMES_HOME 'tools'
Set-Location 'D:\VIBE CODING\GwizaBot\gwizabot-desktop'
. .\activate.ps1
# The checkout has no .venv, so the app must be told which Python runs the engine.
$env:HERMES_DESKTOP_PYTHON = (Get-Command python).Source
pnpm install --frozen-lockfile        # first time only, about 9 minutes
pnpm --dir apps/desktop run dev
```

`activate.ps1` supplies Hermes's pinned tools (node 26.12.1, pnpm 12.15.0, python 3.14.9). Any other pnpm is refused.

## Checks

Run from `apps/desktop` with the tools active:

```powershell
pnpm run typecheck
pnpm run lint
pnpm run test:ui
pnpm run test:desktop:platforms
```

The results on the untouched release are recorded in `..\gwizabot\docs\research\2026-11-16-fork-first-run.md`. A failure listed there is not a GwizaBot regression.
