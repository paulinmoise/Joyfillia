# 043: notes from the store (stage 4, phase 1)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It writes files into the Owner's folders and changes what the folder's history sees
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach. Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 1, "Notes from the store"** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). 

The two questions. Today's problem: this part of stage 4 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-4-plan.md`: "How every phase is worked", "Where the code goes", "Files that several phases touch", "Names fixed now", and your phase
- `docs/plan/stage-4-design.md`: what stage 4 builds, and the choices made for the Owner
- `docs/engineering/stage-4-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files freely (and the joybot vitest project, if you change the plugin); ask before the full add-on suite. Every "On the real app" check of the plan is run by the orchestrator after your report.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`
  3. `. .\activate.ps1`
  4. Only if you change the plugin: `pnpm install --frozen-lockfile`, and say so in your report (it rewrites the shared commit hook, a known issue).
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases of stage 4 at the same time. The plan's section "Files that several phases touch" is the rule: append your own step to `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase and the design's choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different model follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_notes.py -q -p no:cacheprovider` passes, with a test for every case the phase's "Check" lists.
2. The tests of the files you changed still pass: `pytest joybot-engine/tests -q -p no:cacheprovider -k "history or recall or store or brain"`.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

No departure from the plan's owner module, files or check. Where the plan is silent:

- **Kept out when a folder first gets a history:** `history.ensure_history(folder, kept_out=...)` writes the exclusion after `git init` and before the first save; `/folders/history/start` passes `notes.kept_out(folder)`. History stays ignorant of notes; notes names the folder.
- **Every write** also calls `history.keep_out` first (plain file I/O when `.git` is a folder), so a history started some other way is caught at the next note.
- **Page names** are made safe once, when kept (`notes.page_for`), and checked again before a file is written. A topic past 30 goes to Notes. The Front page and Notes are never a kept page name (Notes is `''`).
- **A topic page with no Memory left** is taken away only if it still starts as Joyfillia writes a page; any other file in the notes folder is the Owner's and left alone (phase 3's fingerprints make this exact).
- **Who** is the name the Owner gave the Agent (`Staff`), else the id written as the screens write it ("Frank noted"); the Owner is "The Owner said" or "The Owner corrected". Days and times are on the computer's clock. "updated" is the newest Memory's time, not now, so a write with nothing changed is identical.
- **The Owner's doors** also take `page` (add, and PATCH to move a Memory to another page), for phase 4.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
