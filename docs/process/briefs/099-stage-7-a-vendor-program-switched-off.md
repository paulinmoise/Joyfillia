# 099: a vendor program switched off for everyone (stage 7, phase 13)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. A signed notice changes what Agents may use
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 13, "A vendor program switched off for everyone"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: `online.py`, `signing.py` (brief 088: `check(..., accept=)`; read its header: a notice that is not verified never means "nothing switched off": what the last trusted notice switched off stays in force), the stand-in that signs notices. A notice can only switch off, and only a program by its name on the list `plan.py` already has; it can never switch anything on, change a setting, carry text that reaches an Agent, or name a file.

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

`tdd`, `agent-skills:security-and-hardening`

## Done when

- `pytest joybot-engine/tests/test_online_notices.py joybot-engine/tests/test_plan.py`: the phase's "Check"; a notice with an unknown program, a notice that tries to switch on, an unsigned one and a replayed older one each change nothing; with the service away the last trusted notice still holds; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

**Owner modules as the plan has them.** `online.py` reads (`refresh_notices`), `signing.py` checks (`check(..., accept=)`), `plan.py` owns the switch (`plan.off(books, program)`). No new store table: the notice's state is two rows in the store's existing `settings` table (`online.notices`, `online.notices_tried`), like `computer_id`.

**One departure, named:** the plan lists `online.py`, its test and `plan.py`. The switch's four readers (`guard.py`, `__init__.py`, `dashboard/plugin_api.py` twice) read `plan_off:<program>` themselves, so a change in `plan.py` alone would switch nothing. I change each to ask `plan.off(...)` instead, one line each, plus one door block under a phase-13 comment in `plugin_api.py` (`GET /online/notices`, `POST /online/notices/read`) and `VERSION`. Nothing else.

**Rules.**
- A notice is applied only when `signing.check(store, "notice", text, accept=...)` passes. `accept` refuses (so the serial is not raised) any body with a field other than `programs_off`, `lowest_version`, `issued_at`; a `programs_off` that is not a list of known program names (`plan.PROGRAMS`); a bad `lowest_version`/`issued_at`.
- The notice's state is its own: it never writes `plan_off:<program>`. A program is off if the Owner's switch OR the held notice says so. A newer trusted notice may list fewer programs (the vendor said yes again); an unsigned/old/expired/Pro-key/unknown-program/null/unreachable answer changes nothing.
- Held state is read fail-closed: a stored value that cannot be fully read means every program is off.
- The Owner cannot switch a program on while a notice holds it (the door says 409 with the sentence).
- The sentence is fixed text in `plan.py`; nothing from the notice reaches an Agent.
- Reading is rate-limited by the store (start: 1 hour apart; daily: 24 h) so many Agent processes do not each call the service.

**Slices (test first):** 1 read and apply (signed, tamper, replay, Pro key, expired, unknown program, switch-on fields, null, away); 2 `plan.off` and the four readers; 3 the doors.
**Check:** the plan's check plus the add-on suite against `origin/main`'s.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)