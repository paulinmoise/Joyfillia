# 109: join the third wave of 24 November into one branch

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You build nothing new: you merge finished, reviewed branches into one, keeping both sides, and prove the result.

- **Tier:** 3. The branches hold tier 3 work; a wrong resolution can drop a check
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local
- **Where:** the checkout `D:\VIBE CODING\jf-verify` (it has `node_modules`), on its branch `verify/wave-5`, which is `origin/main` plus brief 097 already merged. Work there, not in the worktree this thread was given. Nobody else uses that checkout until you report

## Goal

`verify/wave-5` holds, merged in this order with `git merge --no-ff`, one merge commit each:

1. `origin/room/098-stage-7-sign-in-and-your-account-bui-yecz`
2. `origin/room/099-stage-7-a-vendor-program-switched-of-4vnr`
3. `origin/room/094-stage-4-reading-back-a-note-builder-nqs9`
4. `origin/room/080-stage-5-the-inbox-on-screen-builder-fyzf`
5. `origin/room/039-reports-and-the-boss-acting-on-them-63et`
6. `origin/room/040-a-session-on-its-own-copy-a-mission-jcbr`
7. `room/100-stage-7-the-add-on-inside-the-packag-wjt2` (a local branch; only if `git log` shows its "main.ts wiring" commit after 150a1fe0a44, else leave it out and say so)

## Read first

- "Rules for every thread" in `CLAUDE.md`; `docs/process/known-issues.md` (the entries on worktrees, the commit hook, tests under load)
- The "Report" of each branch's brief (`docs/process/briefs/0NN-*.md` on that branch): what it added and which shared files it touched

## How to resolve

- **Both sides are kept, always.** No line of either side is dropped to make a conflict go away. If two sides cannot both stand (the same function changed two ways), stop on that file and report it: do not choose.
- `joybot-engine/addon/joybot/store.py`, `_SCHEMA`: the steps of `HEAD` first, in their order, then the incoming branch's steps; each step keeps its own closing `),`. A step is never renumbered, merged with another or reordered among `HEAD`'s.
- `VERSION`: after each merge, one more than before the merge. Say the final number.
- `dashboard/plugin_api.py`, `guard.py`, `__init__.py`, `online.py`: both sides' routes, imports and calls. In `BrainProvider.initialize` several branches each add a call at the start (the Library's trust check, the notices read, the notes' adoption): keep every one, each still unable to raise into a session.
- The plugin: `plugin.tsx` (every route), `shell/Sidebar.tsx` and `shell/Bar.tsx` (every tile, title and icon), `i18n/index.ts` (every words file, in alphabetical order), test files (every test of both sides).
- After each merge, before committing: `ruff check joybot-engine`, and the test files the incoming branch's Report names under its checks. A red test that was green on both sides before the merge is yours to understand: fix only the resolution, never the test and never the branch's code. If it cannot be fixed by the resolution, stop and report.
- The commit hook runs on every commit. Never `--no-verify`.

## Set-up

- In `D:\VIBE CODING\jf-verify`: `. $env:TEMP\joyfillia-worker-env.ps1 | Out-Null` (never print that file), `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`, `. .\activate.ps1 *> $null`. Python tests: `& $env:__HERMES_TEST_PYTHON -m pytest <files> -q -p no:cacheprovider`. The app's checks from `apps/desktop`: `pnpm run typecheck`, `pnpm run lint`, `pnpm exec vitest run --project ui src/plugins/joybot`.
- One test run at a time on this computer. Do not run the whole add-on suite or the platform tests: the orchestrator does, after you.
- Never start the app or touch the gateway. Never read, copy or print the data folder. No push to `main`; no force-push; push nothing but `verify/wave-5` (to `origin`, as it is, when done).

## Done when

- `git log --oneline origin/main..verify/wave-5` shows one merge commit per branch, in the order above.
- From `apps/desktop`: typecheck exit 0; lint 0 errors; the joybot vitest project all green. From the root: `ruff check joybot-engine` clean; the add-on test files named in the seven Reports all green (list the command and its last line).
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- The Report lists, per merge: the files that conflicted, how each was resolved in one line, and anything you were unsure of.

## Not in scope

New code, fixes to a branch's own bugs, any file not in conflict, the engine's folders, the real app.

## Report

(The worker writes this.)

## Verification

(The orchestrator writes this.)
