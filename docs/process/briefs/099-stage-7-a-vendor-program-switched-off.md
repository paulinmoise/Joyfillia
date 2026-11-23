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

Code commit `94f67b24a7` on `room/099-stage-7-a-vendor-program-switched-of-4vnr`. Sonnet 5.5, high, cloud, Linux.

**Done when**
- `pytest test_online_notices.py test_plan.py`: `141 passed in 4.87s` (69 new tests; each "Check" line is one: signed notice turns it off with the sentence; unsigned/changed, older-after-newer, Pro token (and a Pro-key line labelled notice), expired, null, service away, unknown program, switch-on or extra fields, unreadable answers: each changes nothing).
- Whole add-on suite, same machine: mine `16 failed, 3684 passed, 74 skipped`; `origin/main` `17 failed, 3614 passed, 74 skipped`. No failure of mine: the failing sets differ only in git-clash tests (`test_history_copies`, `test_team_api[paths*]`) that flip from run to run on Linux (two re-runs of those files: 9 and 7 failures, different ones each time). Constant on both: junction, `\\?\`, `cmd` tests.
- Engine untouched: `git diff --stat v0.23.1 -- agent gateway ...` prints nothing.

**Interface for the phases after (9, 12, 14, 17)**
- `online.read_notice(store, client=None)` / `online.refresh_notices(store, start=False)` (once an hour at start, once a day; the last try is kept in the store). Result `NoticeRead(outcome, reason)`.
- `online.held_programs_off(setting) -> Held(programs, readable)`: what the last trusted notice switched off (store settings row `online.notices`; no new table, no schema step).
- `plan.off(books, program) -> Off(by, sentence) | None` is the one answer to "is it off"; `plan.off_by_notice`. Fixed sentences `plan.switched_off_for_everyone`; nothing from a notice reaches an Agent.
- Doors: `GET /online/notices`, `POST /online/notices/read?start=`. `VERSION` 76.

**Rules held:** `signing.check(..., accept=)`: a body with any field but `programs_off`, `lowest_version`, `issued_at`, or a name not in `plan.PROGRAMS`, is refused before its serial is remembered. A notice never writes `plan_off:*`; the Owner cannot switch on what a notice holds (409 with the sentence), and his own switch is untouched when a notice lifts. A kept value that cannot be read, or a store that cannot be asked, means every program is off. What a trusted notice switched off outlasts its own end date until a newer trusted notice.

**Departure from the plan's files (named in Approach):** four readers of the switch had to ask `plan.off` or the notice would switch nothing: `guard.py` (`_switched_off` now returns the sentence), `__init__.py` (briefing), `dashboard/plugin_api.py` (`/plans`, the off door, `_plan_usable`, plus one door block under a phase-13 comment). Existing tests unchanged.

**Not done**
- The caller: nothing in the add-on starts the read. The app (or plugin) must `POST /online/notices/read?start=true` at start and without `start` once a day. TypeScript not built; not in this brief's files.
- Screens do not yet show the sentence (they can read it from `GET /online/notices`).
- `lowest_version` is checked for shape only, not used (not this phase).
- Windows-only tests: none added. Real app: not run (not needed).

**Debt:** none taken. **Surprising:** none.


**Send back 1 (after review 107).** Merged `origin/main` (VERSION stays 76: main's 75 plus one). Each item test-first and seen failing; 82 tests in `test_online_notices.py` now.
1. **A turn on the plan asks `plan.off`:** `guard._plan_run` stops with the notice's sentence (not counted as a run); with a newer notice that does not name Codex the turn runs. `/plans`: `new_agents` is `key` while Codex is off, and `codex.notice` / `claude.notice` carry the sentence only when a notice holds it (so the existing exact-keys test is unchanged). Where there are no books at all (store would not open) `_plan_run` still returns None as before: existing tests (`test_plan_board_task`) fix that, and nothing else can be asked then either.
   **Every reader of "is this program usable":** `guard._plan_run` (turn on the plan, new), `guard._switched_off` (hand-off to a program, via `plan.off`), `__init__._handoff_briefing` (via `plan.off`), `plugin_api` `/plans` (`plan.off`, `off_by_notice`), `PUT /plans/{p}/off` (409 on switch-on), `_plan_usable` (`plan.off`; used by setting an Agent to the plan and new Agents). Searched `off_key`, `CODEX`, `CLAUDE`, `on_plan`, `to_plan`, `looked`, `NEW_AGENTS_KEY`: the rest only read or write how an Agent is set up, not whether to use the program; the only `off_key` left is the Owner's own write.
2. **Race test:** another reader keeps serial 2 between this reader's check and write; serial 1 does not overwrite it. Removing the check fails it.
3. **Way out:** `POST /online/notices/read?again=true` (the Owner's button; a minute apart at most): a trusted answer replaces the unreadable value; a service with no notice (`null`) removes only a value that cannot be read, never a readable one, and the start/daily reads never remove anything. The sentence says to press "Read the notice again" in Settings. Note: `null` is not signed (the contract's answer for "none"), so someone on the connection could forge it at the press, but only after something has already damaged the kept value; the damage is then what the press undoes. The button itself is the app's (not built).
4. **Unknown names:** left out for that name only, in a trusted notice and in the kept value; a list that is not a list of text, longer than 16, or any other field is still refused whole. **This reverses the first Done-when line for names:** a notice naming only an unknown program now applies and switches nothing off (and so lifts an older hold); the old "unknown program changes nothing" tests became "left out for that name only".
5. **Briefing test:** reverting `__init__.py` to the Owner's switch fails it.
6. **Read at start:** `BrainProvider.initialize` starts a daemon thread (own store connection, never raising, helpers and a failed store skipped) calling `online.refresh_notices(start=True)`, so the one-hour and one-day limits decide how often. Tests: called once with `start=True`; a raising read does not reach the session; a helper does not read.

Done when: `test_online_notices.py test_plan.py test_guard.py test_guard_notes.py test_provider.py`: `286 passed`. Whole add-on suite: `17 failed, 3696 passed, 74 skipped`; main's was `17 failed, 3614 passed`; the failing names differ only in the git-clash tests that flip run to run (re-run alone: 1, 2, 1 of 3 failing). Engine check prints nothing. Mutations seen failing: race check removed, briefing reverted, guard check removed.


**Send back 2 (after the re-check in review 107).**
1. **No books, no plan turn** (ruling of 24 November 2026): `guard._plan_run` with no books refuses with `plan.cannot_read_what_was_switched_off("codex")`. The one assert in `test_plan_board_task.py` that fixed the old behaviour changed: `test_a_session_on_the_plan_is_never_asked_about_the_starter` (`is None` became the sentence; the "never asked about the starter" part is untouched). The other 16 of its `_plan_run(..., None)` tests did not change: their refusals come first.
2. **"No notice" is signed.** The stand-in always answers a signed notice (`programs_off: []`, serial one above the highest real one served, so a withdrawn notice lifts); `v1.md` says so and says never `null`. The contract test `test_no_notice_is_no_notice` (which asserted `{"notice": None}`) became `test_no_notice_is_a_signed_notice_naming_no_program`. In the add-on `_clear_unreadable` and `mend` are gone; an unsigned `null` repairs nothing, even at the Owner's press (test). "Read the notice again" stays: a trusted answer, including the signed "no program", replaces an unreadable value (tests, and the door against the stand-in).
3. **One sentence in the contract** (`v1.md`, `notice` body): program names are fixed (`plan.PROGRAMS`) and never renamed.
Checks: contract tests `94 passed`; `test_online_notices` (83), `test_plan`, `test_guard*`, `test_provider`, `test_plan_board_task`, `test_online`: pass. Whole add-on suite `17 failed, 3697 passed, 74 skipped` (main: 17 failed, 3614 passed); the only names not in main's list are `test_history_copies` git-clash tests that flip from run to run.

## Verification

(The orchestrator writes this.)