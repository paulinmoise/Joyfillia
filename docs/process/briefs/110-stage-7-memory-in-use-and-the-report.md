# 110: memory in use, and the report to copy (stage 7, phase 5)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Personal data in logs
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 5, "Memory in use, and the report to copy"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phase 4 is on `main` (`secretscan.py`: `check_text`, `Finding`, `SENTENCES`, `WAIVABLE`; read its first lines: it finds keys left by accident, and "refused" and "not read" are ordinary answers to show in plain words). The report is made from named fields only, is never uploaded, and log lines join it only on the Owner's press after the key check and the engine's own removal with `force=True` (stage 7 design, choice 13).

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

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests (about a minute, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import os;print(os.environ.get('__HERMES_TEST_PYTHON'))"`; the python to use is the test environment's venv (`/tmp/hh/installs/*/test-environment/*/venv/bin/python`, the one that has pytest), then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. Run the whole add-on suite before you report and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail or flip on Linux on main too; say which failures are yours).
- What only Windows can prove: write the test, let it skip off Windows with a reason, and list every such test under "Not done": the orchestrator runs them on Windows. A test id must stay short (Windows refuses an environment variable over 32767 characters: give long parameters an id). A timing test measures the process's CPU time, not the wall clock. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build it only if `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes; else build the add-on part and say under "Not done" exactly what is left.
- A security review by a different model follows: write the rule's owner module so that a thing it cannot fully read or understand is refused or asked about, never let through (ledger, 23 November 2026, the rulings on briefs 058 and 063).
- Commit on your branch and push the branch. Never push to `main`.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:frontend-ui-engineering`

## Done when

- The phase's "Check", its test part: `pytest joybot-engine/tests/test_health.py` and the plugin's `settings/Help` test; a made-up key planted in a log line is not in the report, and the report's text is searched for it; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase 5 as written; only where it is silent:

- **Which processes.** The engine is the add-on's own process and its children. An Agent's program is a process of this user whose command line is the engine's (`hermes`, `hermes_cli.main`, `tui_gateway`, matched by whole token) and selects a hired Agent's profile (`-p`/`--profile`), with its children. The app is the nearest ancestor named `Joyfillia` or `electron`, with its children that are neither. Command lines are read only to match, never kept; no process's environment is read. A figure that cannot be read is "not read", never guessed.
- **Which log.** The last 200 lines of the data folder's `logs/errors.log` (warnings and errors only, the least words of a conversation). Order on the press: the engine's `redact_sensitive_text(force=True)`, then `secretscan.check_text`; a line with a finding is left out with its sentence; a finding without a line, a second finding after that, a line over 2,000 characters, or a removal that cannot run leaves out every line. The final text is checked once more. No Vault match yet (stage 5).
- **Agent names stay out of the report** (shown on Help only): the report says "Agent 1: 310 MB".
- **Doors:** `GET /health` (memory) and `GET /health/report?logs=` in one block of `plugin_api.py`.
- **Departure, not built:** Help must be mounted on the Settings screen (`screens/Settings.tsx`, one import and one line), a file the plan does not name. Left for the orchestrator's yes; `settings/Help.tsx` is built and tested on its own.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)