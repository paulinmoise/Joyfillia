# 048: the shelf of plugins (stage 6, phase 2)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It installs software and handles files from outside
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 2, "The shelf"** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). The first set's folders (`first_set/`) do not exist yet: build the first-start install so that an empty or missing `first_set/` installs nothing and says nothing.

The two questions. Today's problem: this part of stage 6 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-6-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-6-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-6-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files freely; ask before a full suite. Every "On the real app" check of the plan waits: report when the tests pass, and the orchestrator runs it or gives you the turn.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`
  3. `. .\activate.ps1`
  4. Only if you change the app or the plugin: `pnpm install --frozen-lockfile`, and say so in your report (it rewrites the shared commit hook, a known issue).
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_plugin_shelf.py -q -p no:cacheprovider` passes with a test for every case the phase's "Check" lists.
- `pytest joybot-engine/tests -q -p no:cacheprovider -k "store"` still passes.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner `plugin_shelf.py`, files as listed. Where the plan is silent, fixed here so later phases can build on it:

- **The first set's ids** (phase 9 uses them): `board`, `colours`, `icons`, `data-table`, `pictures`, `qr-codes`, `timer`, `notepad`, `timeline`, as `plugin_shelf.FIRST_SET`.
- **An action's field** in `plugin.json`: `{"type": "text", "longest": 1..4000}`, `{"type": "number"}`, `{"type": "yes_no"}`, `{"type": "one_of", "of": [...]}`, `{"type": "list", "of": <one of the four>, "most": 1..100}`, each with `"optional": true` allowed. Unknown keys in `reach` or in a field are refused; other unknown top-level keys (a `maker`, say) are ignored.
- **A host** in `reach.network` is a bare host name or `https://host`; an IP address, a port, a path, `localhost` or a one-word name is refused.
- **The Owner's choice per action**: `allowed`, `asks_first`, `not_allowed`.
- **The data table** `plugin_data` (plugin, Workspace, key, value as JSON) is made by the shelf's store step, because remove-with-data is this phase's check; phase 3 owns its caps and its reading and writing.
- **Staging** (after briefs 050 and 054): `stage(folder)` copies to `plugins\.staging\<token>\`, checks and hashes the copy and returns the sheet's facts with the token and a fingerprint; `install_staged(token, seen=)` installs exactly that copy, once. The manifest that counts is the copy's.
- **Hard links** are refused like links (a hard-linked file could carry a file from outside the folder).
- **The maker** of a Workspace's plugin is kept as its source (the Workspace whose folder holds it, found from the folder) and shown "Made in <its name now>"; a folder in no Workspace is refused.
- **An update**: a changed action goes back to its starting choice (corrected plan); an update that adds a host, an account or a checkout also turns any remaining Allowed into Asks first.
- **Doors** read a Workspace's folder only by `workspace_id` and a path inside it; no door takes an absolute folder. The first set is installed by the list door, once per id, never after a removal; a first-set plugin found broken is skipped and noted as a problem.
- The first set's own updates: not in this phase (nothing updates by itself).

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)