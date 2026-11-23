# 044: the nightly tidy-up, its rules (stage 4, phase 5, slice a)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It deletes Memories
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach. Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 5, slice a only ("the rules")** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Slice b (the night: the script, `install.py`, the scheduler's job) is another brief and is not yours; build the run so that slice b only has to call it, and so that writing the notes again is one call to a function that phase 1 (`notes.py`, built at the same time by another worker) will provide: take it as a parameter, do not import it.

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

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_tidy.py -q -p no:cacheprovider` passes, with a test for every case the phase's "Check" lists for the rules and the routes.
2. `pytest joybot-engine/tests -q -p no:cacheprovider -k "store or recall or brain or access"` still passes.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, when asked above.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
