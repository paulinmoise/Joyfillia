# GwizaApp: working in this repository

For the people and agents who build GwizaApp. Read this first, then [the ledger](docs/decisions/ledger.md) and [the roadmap](docs/plan/roadmap.md). Trust them and `git log` over memory.

How the app is put together is in [docs/engineering/foundations.md](docs/engineering/foundations.md). What is built, and what the checks gave, are in [docs/engineering/what-is-built.md](docs/engineering/what-is-built.md).

## Rules

1. **Nothing is built before its design is approved.** Each stage of the roadmap gets a design the Owner approves, then a plan, then the building.
2. **The engine is not edited.** Nothing under the engine's Python folders (`agent/`, `gateway/`, `tui_gateway/`, `hermes_cli/`, `tools/`, `plugins/`, `cron/`, and the `.py` files at the root) is changed. Check with:
   `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` (must print nothing).
3. **GwizaApp's own screens live in `apps/desktop/src/plugins/gwizabot/`.** The app finds them automatically as a bundled plugin.
4. **GwizaApp's own code for the engine lives in `gwizabot-engine/`.** It is installed by copying it into the data folder: `python gwizabot-engine/install.py`, then `python -m hermes_cli.main gateway restart --detach`. Run both again after changing it.
5. **Every edit to one of the engine app's desktop files carries a comment starting `GWIZABOT:`** that says why. List them with `git grep -n "GWIZABOT:"`. The marker is searched for by name: keep it as it is.
6. **Nothing runs on sample data.** A part with no real source shows an empty state or is not shown.
7. **No password, key or token** is printed, logged or written to a file by GwizaApp's code.
8. **Nothing from another product**: no code, file, wording, drawing or name. Only MIT and Apache-2.0 code inside.
9. **The app is GwizaApp; GwizaBot is the staff of Agents.** The documents name no other product.
10. **Every decision is written in the ledger** the day it is made, as a `Ruling:` line with what it costs if wrong.

## Start the app from source (Windows, PowerShell)

```powershell
$env:HERMES_HOME = '<the development data folder>'
$env:HERMES_RUNTIME_DIR = Join-Path $env:HERMES_HOME 'tools'
Set-Location '<this repository>'
. .\activate.ps1
# The checkout has no .venv, so the app must be told which Python runs the engine.
$env:HERMES_DESKTOP_PYTHON = (Get-Command python).Source
pnpm install --frozen-lockfile        # first time only, about 9 minutes
pnpm --dir apps/desktop run dev
```

`activate.ps1` supplies the pinned tools (node, pnpm, python). Any other pnpm is refused.

The data folder holds a Company: its Agents, their keys and the Brain. It is never inside this repository. On the Owner's computer the development data folder is `D:\VIBE CODING\GwizaBot\gwizabot-dev-home`, and a second one for trying a first run is `D:\VIBE CODING\GwizaBot\gwizabot-fresh-home`.

The app was first started from this repository's own folder on 19 November 2026, and the checks below were run here the same day.

Before starting it, make sure no app from another folder is running on the same data folder: the development server's address and the engine are shared, so a second app shows the first one's screens. Closing the app's window leaves the engine running; `python -m hermes_cli.main gateway stop` (with `HERMES_HOME` set and the tools active) stops it, and the next start of the app starts a new one from this folder.

## Checks

Run from `apps/desktop` with the tools active, one after another:

```powershell
pnpm run typecheck
pnpm run lint
pnpm run test:ui
pnpm run test:desktop:platforms
```

The add-on's tests run on the Python of the test environment, which activation provides:

```powershell
& $env:__HERMES_TEST_PYTHON -m pytest gwizabot-engine/tests -q -p no:cacheprovider
```

They never touch a real data folder.

What these checks gave on their first run from this folder, and which failures are known and not ours, is in [what is built](docs/engineering/what-is-built.md#the-checks-run-from-this-repositorys-folder-19-november-2026). A full `test:ui` takes about 40 minutes; `pnpm exec vitest run --project ui src/plugins/gwizabot` runs only our own screens' tests, in about a minute.

## Before any engine restart

Look at the Approvals screen. A request that waits for the Owner is lost by a restart. Never restart while one waits.

## Branches and remotes

- `main` is the line of work. `origin` is GwizaApp's own repository.
- `upstream` is the engine's source. Updates are taken from it as [foundations](docs/engineering/foundations.md) describes.
- Commit, then pull with rebase, then push. Never force a push.

## To try a first run

Prepare a new data folder with `python gwizabot-engine/install.py` (with `HERMES_HOME` pointing at it) **before** the first start, and give the app storage of its own with `HERMES_DESKTOP_USER_DATA_DIR`. Otherwise storage from earlier use is seen.
