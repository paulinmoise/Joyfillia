# 003: why five test files of the engine's app fail in the baseline

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1. A diagnosis, written down; no product code changes
- **Way of working:** goal-based, at most 4 rounds of "guess, test, read the output"
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree
- **Base:** `origin/main` at `8ebaf8ee79`
- **Approach first:** no

## Goal

In the baseline, seven tests in five files of the engine's app fail, and nobody knows why. Until the cause is known, every worker's test run carries noise. Find the cause of each, and write it down so the known issue can be closed or narrowed.

The five files: `use-keybinds-browser`, `terminal-ownership`, `browser-hints`, `sync-defaults`, `gateway-background-reconnect` (all under `apps/desktop`; find their exact paths).

## Read first

- `docs/engineering/what-is-built.md` lines 579 to 597: the baseline and what was seen
- `docs/process/known-issues.md`: "Five tests of the engine's app fail in the baseline" and "Two test runs at once fail each other"
- `CLAUDE.md`, "Checks"
- `JOYFILLIA.md`, "Checks"

## In scope

- Running those five files, alone and one at a time, as often as needed
- Reading any file to find the cause
- `git log -S` and `git blame` on the five files and what they test, and comparing with the engine's release tag `v0.23.1` (does the test fail there too?)
- A section of findings in "Report" below, and a new file `docs/process/findings/003-five-baseline-failures.md` with the full story (60 lines at most)

## Not in scope

The tests themselves, the code they test, every other file, the engine's folders, CI config. No fix is made in this job: if a fix is clear, describe it with file and line in the findings file. Never run the full `test:ui` or the platform tests.

## Constraints

- Set up first, in PowerShell, from your worktree's root: `. $env:TEMP\joyfillia-worker-env.ps1`, then `. .\activate.ps1`, then `pnpm install --frozen-lockfile` (about 4 minutes). The first file sets where the pinned tools live; never print its contents or write them anywhere.
- Run a file alone with `pnpm exec vitest run --project ui <path>` from `apps/desktop`. Write long output to a file with `cmd /c "... > file 2>&1"`; PowerShell redirection mangles it.
- Another worker may be reading code on this computer at the same time; no other test run is expected. Note the computer's load (`Get-CimInstance Win32_Processor | Select LoadPercentage`) beside each run.
- For each file decide one of: fails for a reason in the code (say which line and why), fails only under load or slow timing (show a pass on a quiet run and a fail under load), fails because of something on this computer (say what), or not found (say what was tried).
- Name no other product outside `docs/process/`.

## Skills to load

`diagnosing-bugs`

## Done when

`docs/process/findings/003-five-baseline-failures.md` exists, has one heading per file of the five, and under each a verdict from the four in "Constraints" with the evidence (the command run and the last lines of its output); and `git diff --stat 8ebaf8ee79 -- . ":(exclude)docs/process/findings/003-five-baseline-failures.md" ":(exclude)docs/process/briefs/003-five-baseline-failures.md"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time without new information
- something outside the scope must be touched
- a secret or a permission is needed
- the 4 rounds are used up: report what is known

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
