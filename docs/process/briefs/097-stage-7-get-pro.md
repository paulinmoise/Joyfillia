# 097: Get Pro and the Pro code (stage 7, phase 3c)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. What makes a computer Pro
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 3, slice 3c, "Get Pro and the Pro code"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: `licence.py` (3a), the screens of 3b with `openGetPro(why?)` in the plugin's `licence/getPro.ts` left empty for you, `online.py` (phase 2), `signing.py` with `verify`, `commit` and `check(..., accept=)` (brief 088: always pass `accept`, here the check that the token is for this computer; never pass `keys`), the stand-in that issues Pro tokens in that one format. The drawing is `design/screens/JF-27-get-pro.png`. Read `signing.py`'s header for what 3c must know: a renewed token lost before it is saved, and the clock rule. "Buy on the website" opens the address the service gives, in the person's browser, and nothing else.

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

- The phase's "Check" for 3c, its test part: `pytest joybot-engine/tests/test_licence.py joybot-engine/tests/test_online.py joybot-engine/tests/test_signing.py` and the plugin's `licence/` tests; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's owner modules, files and check, kept. Where the plan is silent or a rule of its own needs more:

- **Files beyond the plan's list**, both required by the plan's own rules: `dashboard/plugin_api.py` (the dialog reaches `licence.py` only through add-on doors: `GET /licence/pro`, `POST /licence/pro/activate`, `/renew`, `/remove`, in one block under a 3c comment) and `VERSION` (every add-on change raises it; 76). In the plugin: `licence/getPro.ts` (the brief names it), `i18n/en/licence.ts` (the dialog's words), `plugin.tsx` only if the dialog needs a host mounted.
- **Where the token lives**: the store's `settings` (`licence.pro_token`, `licence.pro_lost`, `licence.renew_tried_at`). No schema step.
- **A renewed token lost before it is saved** (signing's note): the token is saved inside `accept`, so `commit` runs only after it is kept; a save that fails is a refusal and nothing is remembered.
- **Reads do not write**: `is_pro()` uses `verify` plus the same computer check as `accept`; `check(..., accept=)` runs at activation and renewal only.
- **Buy on the website**: the contract has no field for a buying address. The dialog opens the handed service address plus `/pro`, read by `online.py` (`online.page("pro")`), and nothing else. Recorded as debt for phases 1/16: the contract should name that page.
- **Lifetime**: the same 30 days as monthly and yearly until Needs the Owner 11.
- **Remove**: with a Pro token alone the add-on can remove this computer; removing the other computer by id needs the account (phase 9), so `remove(computer_id, account_token=)` is there for it.
- **A question for the orchestrator**: 3a's tests make Pro by writing `licence.pro = "1"` (`test_licence.py` fixtures `pro`, `make_workspaces(pro=True)`, `set_pro`). 3c replaces that reader with the signed token, as brief 062 planned, so those tests must write a token signed for the run instead. That is a change to existing tests; asked in the report, not done without a yes.

## Report

**Ruling of 24 November 2026 (the orchestrator, on this brief's question): yes.** Existing lines changed in `joybot-engine/tests/test_licence.py`, three helpers and no assert: `pro` (lines 77-82: takes `monkeypatch`, sets `HERMES_HOME` to its folder, `store_pro_token(store)` in place of `set_setting(PRO_KEY, "1")`), `make_workspaces` (line 169: `store_pro_token(store)`), `set_pro` (line 175: on, `store_pro_token`; off, the token removed). Added: `_RUN_KEY`, the autouse `run_keys_handed`, and `store_pro_token` (lines 390-408). `licence.pro` is no longer a way to Pro: `test_an_old_setting_that_says_pro_is_not_pro_without_a_token` (module) and `test_writing_the_old_setting_licence_pro_gives_free_at_the_doors` (doors). The four 3a tests now pass with their asserts unchanged. Commits: `fc50fcf8da` (add-on), `704466a4a2` (plugin), and `09e3e0ace2` (the helpers).

**Send-back 1 after review 105 (`03c2dcb96a`, `origin/main` merged first; VERSION 76 = main's 75 + 1).** Each test was seen failing first, except where noted.
(1) A clock held back is not Pro: an active read asks `signing.commit` to remember the time, at most once an hour (`NOTED_KEY`), and renewal does too. `signing.py`'s one clock rule refuses a clock more than a day behind; nothing is written twice. Tests: `test_a_clock_held_back_more_than_a_day_after_pro_was_read_is_not_pro`, `test_renewal_remembers_the_time_too` (passed at once: renewal already commits), and `test_reading_pro_remembers_the_time_at_most_once_an_hour` (replaces 3c's "reading writes nothing"). The limit still stands: a clock set back by less than a day passes, so someone resetting it every day before the token ends keeps Pro.
(2) `test_another_computers_newer_token_from_activate_or_renew_is_refused_and_nothing_is_kept` passed with the code as it was, and failed with the id check in `accept` removed (checked, then put back).
(3) An unsigned "not Pro any more" keeps the reason and leaves the token in place until its own end (`LOST_SOON`, then `LOST`). `test_an_unsigned_not_pro_answer_keeps_a_token_valid_by_its_own_end` is new. 3c's own move and replaced-code tests now expect Pro until the token ends.
(4) The Pro state says "Without an internet connection, Pro holds until <date>. It renews by itself whenever this computer is online." (`offline_until`), plus the service's reason when Pro is ending here.
(5) `test_a_caller_at_low_is_refused_at_the_pro_doors[pro|activate|renew|remove]` skips off Windows, for the orchestrator to run there.
Checks: the three done-when files `296 passed, 4 skipped`; plugin `licence/` `46 passed`; typecheck exit 0; eslint and ruff clean. The whole add-on suite was not rerun after the send-back.

**Today's problem:** done. Get Pro (D2) opens from every existing `openGetPro(why)` call. "I have a Pro code" unlocks Pro. The token is checked by `signing.py` with the Pro key and read in full by `licence.py`. Renewal runs every 7 days and Pro holds 30 days offline (lifetime too, until Needs 11). Two computers, the move question, at most one move in 7 days, "Remove this computer", and the computer that lost Pro reads why.

**Interface for the next phases (9, Your account):** `licence.Licence(books)` has `.pro_state()` → `{pro, plan, until, offline_until, sentence}`, `.activate(code=None, *, account_token=None, move=False)`, `.renew(force=False)` and `.remove(computer_id=None, *, account_token=None)`. Each answers `{ok, …}` and never raises for what the service did. Doors: `GET /licence/pro?why=`, `POST /licence/pro/activate|renew|remove`. `online.page("pro")` gives the buying address. Plugin: `openGetPro(why?)`, `closeGetPro()`, `renewPro()`; `GetPro.tsx` exports `askPro`, `unlockPro`, `removePro`.

**Checks (seen in this session):**
- `pytest test_licence.py test_online.py test_signing.py`, after the ruling: `292 passed in 22.09s`.
- Plugin `licence/`: `Test Files 3 passed (3) / Tests 44 passed (44)`. Whole joybot project: `103 files, 1332 tests passed`. Typecheck: exit 0. Lint (eslint, ruff): clean.
- Engine diff since v0.23.1: prints nothing.
- Whole add-on suite, Linux: mine `22 failed, 3656 passed, 74 skipped`; `origin/main` `18 failed, 3613 passed, 74 skipped`. Failing only on mine (before the ruling): the four 3a tests, now passing, plus five from `test_history_copies` and `test_team_api` (the git clash family). Rerun on `origin/main` alone, two of those five fail there too (2, then 1). Main has five failures of its own from the same family.

**Departures:** `plugin_api.py`, `VERSION` 76, `getPro.ts`, `useLicence.ts` (one line: `renewPro()`), `i18n/en/licence.ts`, and an optional `lead` prop on `ui/components/Dialog.tsx` (Stella beside the title). The Pro state inside the dialog (plan, Remove, Done) and the two-computers question are not on D2: kept to the design system's text and buttons.

**Debt:** (1) The contract names no website address. "Buy" opens the handed service address plus `/pro` (`online.PAGES`). Phases 1 and 16 should name that page. (2) The dialog's Free/Pro table and prices live in the plugin's words. A test holds the rows to `free-and-pro.md`, but nothing holds the prices to it.

**Not done:** the real-app proof (run from source against the stand-in, a code unlocks Pro, a picture beside JF-27). There is no app here. Windows-only: the four Low tests in (5).

**Surprising:** nothing found as an instruction in files or tool output.

## Verification

(The orchestrator writes this.)