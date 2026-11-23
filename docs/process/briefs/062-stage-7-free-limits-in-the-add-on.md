# 062: Free's limits in the add-on (stage 7, phase 3a)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. Limits held on the computer
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 3, slice 3a only, "Free's limits in the add-on"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). The limits and prices come from `docs/product/free-and-pro.md` and from nowhere else.

The two questions. Today's problem: this part of stage 7 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-7-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-7-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-7-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests the way brief 057 proved (52 seconds, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import sys;print(sys.executable)"`, then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. The whole add-on suite takes about three minutes there: run it before you report, and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail on Linux on main too; say which failures are yours, which are not).
- What only Windows can prove (paths, junctions, short names, labels, a program at Low): write the test, let it skip off Windows with a reason, and list every such test under "Not done" so the orchestrator runs it on Windows. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build the add-on part only, and say under "Not done" exactly what is left, unless `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes: then build it all.
- Commit on your branch and push the branch. Never push to `main`.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part: the licence test file the phase names, with a test for every case the "Check" lists; show the last lines.
- The whole add-on suite, compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase is followed as written. Where it is silent:

- **Pro's state in 3a** is one store setting, `licence.pro` = "1", read by `licence.py`. No door writes it. 3c replaces the reader with the signed token, so nothing else changes.
- **Sessions and a team's workers** are not in the add-on's store, so `GET /licence` takes `open_sessions` (open Sessions of the Workspace) and `workers` (workers a team is about to start) as query numbers and answers for them. Not asked means `used: null, may: true`.
- **The 402 refusal.** A limit met at `/workspaces` or `/teams` answers HTTP 402 with the sentence as `detail`, so a screen tells it from a 422 and offers Get Pro.
- **Agents on Pro:** Free and Pro say "up to 100", so Pro's limit for Agents is 100, the other three have none.
- **A team's limit is per team:** "1 Boss with 3 workers" read as at most 3 workers in a team started.
- **Limits are read from the table in `docs/product/free-and-pro.md`** by a test, so the code cannot drift from it.

## Report

**Built:** phase 3a, Free's limits in the add-on. Work commit `826140ce1d` (the orchestrator's wip commit of my files; the tree was clean after it). Tier 2, turn-based, test-first.

**The interface the next phases build on** (3b, 3c read this, not my insides):
- `licence.py` owns every number and sentence. `FREE`, `PRO` (`Limits`), `PRO_KEY = "licence.pro"` (store setting, exactly "1" means Pro), `Licence(books).is_pro()`, `.limits()`, `.may(kind, used, adding=1) -> Answer(may, used, limit, sentence)`, `.report(...)`. Kinds: `workspaces`, `sessions`, `workers`, `agents`. 3c replaces only `is_pro`.
- `GET /licence?open_sessions=N&workers=N` answers `{pro, workspaces, sessions, workers, agents}`, each `{used, limit, may, sentence}`. Not asked about: `used: null, may: true`. Reads only; changes nothing.
- `POST /workspaces` and `POST /teams` refuse with **HTTP 402**, the sentence in `detail` (a mistake stays 422). A lock holds the count and the make together at `/workspaces`.
- Pro: no limit on Workspaces, Sessions, workers; Agents up to 100. Pro ended: what exists stays and works (11 Workspaces still open, a 12th refused).

**Check (the test part):** `pytest joybot-engine/tests/test_licence.py` → `38 passed in 7.77s`. A test reads the limits from the table in `free-and-pro.md`. Two mutations (lock removed; refusal switched off) each made tests fail, so the tests do bite.

**Whole add-on suite, against `origin/main` in the same place (Linux):** main `18 failed, 2492 passed`; mine `21 failed, 2527 passed` (earlier run 16). Nothing fails here that passes on main by cause: the extra names are the same git merge-clash family (`test_history_copies`, `test_team_api` clash tests) that fail in a changing subset on main too (they need Windows' `cmd`). One of mine did fail at first (an existing test of 7 workers expecting 422 in the engine's words); fixed by asking the licence only up to the engine's own most (6).

**Engine untouched:** `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` printed nothing. `VERSION` 66 → 67.

**Strategic:** (1) Today's problem solved at the two add-on doors plus `/licence`. (2) Next change easier: one owner module, one setting for Pro, one answer shape for 3b's screens.

**Debt / for the orchestrator:**
- Sessions and Agents are a check, not a wall (design, choice 5): `/licence` is only asked by the plugin (3b). Agent count is the profiles on disk, no wall at the engine's hire step.
- The 402 is new to the plugin: 3b must read it from `detail`.
- Pro cannot be switched on by any door yet (3c); tests set the setting in the store.

**Not done:** TypeScript (3b/3c, other briefs). No Windows-only test was needed; none skipped. The store's `_SCHEMA` was not touched.

**Surprising:** nothing in the files asked me to do anything.

## Verification

(The orchestrator writes this.)