# 065: the update settings behind the guard (stage 7, phase 7e)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Where an update may come from
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 7, slice 7e only, "the update settings behind the guard"** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). It is the second layer, not the stop (7a is the stop and is not yours). Briefs 031, 058 and 059 change `guard.py` at the same time: keep your change there to the lines that call your rule.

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

- The phase's "Check", its test part: the test file the phase names, with a test for every case the "Check" lists; show the last lines.
- The whole add-on suite, compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's owner module, files and check, unchanged. Where the plan is silent:

- **Is it held today?** No (read from `folder.py:867-937`, then shown by the first test): only work in a Workspace is held, and `hermes config set …` names no path. So the rule is added.
- **Which files.** The data folder's `config.yaml` (the app reads the feed setting from it, `main.ts:3667`) and every Agent's own `profiles/<id>/config.yaml` (phase 12's provider entry is in the engine's settings too, and `hermes config set` from a profile Agent writes its own). A file tool's write to any of them waits for the Owner, whatever it writes: a whole-file write can set any key, and a list of safe edits always misses one (as `SAFE_SETTINGS` says for git).
- **Which commands.** Held when a command, past the shells it hands work to: points an arrow at a settings file; gives a settings file, or a guarded key's name, to a program that is not a known reader (copies judged by where they write); names a `config.yaml` through a variable or with no known folder; or is the engine's `hermes config set|unset` on a guarded key, a parent or a child of one, or `hermes config edit`.
- **The interface** (`folder.py`): `GUARDED_SETTINGS` (phase 12 appends its key), `settings_change(tool, args, *, base, resolve, data_folder)` (pure) and `settings_held(kwargs, data_folder)` (what the guard calls), returning a `Settings` with the `path`, `headline()`, `explained()` and `refusal()` the guard already uses for a held call. Guard: one line in `_before_tool`, before the Workspace's hold.
- **When it cannot be checked**: Hermes's base and resolver are not there → the rule still runs on whole paths and command text; it never stops all work.
- **Not seen** (a tripwire, as `folder.py` says): a program the Agent writes and runs, an encoded command, `execute_code`. The stop is 7a's.

## Report

**Built** (commit `e95be859e3`, Approach `8c82ec1819`): phase 7e as the plan says. First test: today the settings were held only in a Workspace (as "outside the folder"), `hermes config set` nowhere, nothing outside a Workspace; so the rule was added. `folder.py` owns it; `guard.py` has one line calling it, before the Workspace's hold (`guard.py:908-909`); `VERSION` 66 → 67.
**Today's problem:** solved for what a call says: a file tool's write and a known command's write (the engine's `hermes config set|unset|edit`, an arrow, a writing or copying program, a `cd` first, a shell inside a shell, typed into a running program) to the data folder's or an Agent's `config.yaml` wait for the Owner, in a Workspace's Session and in the standing conversation. Where nobody can be asked (a Task, unattended, approvals off) it is refused, and nothing is left waiting.
**The interface for what follows** (phase 12 adds the credits provider's entry): `folder.GUARDED_SETTINGS` (append a dotted key; its last part must be a name ordinary commands don't say), `folder.settings_change(tool, args, *, base, resolve, data_folder) -> Settings | None` (pure), `folder.settings_held(kwargs, data_folder, note)` (what the guard calls), `folder.is_settings_file(path, data_folder)`. `Settings` has `path`, `headline()`, `explained()` and `refusal()`, the same members the guard already uses for the Workspace's hold.
**Next change:** easier: one key to add, no guard change.
**Checks run here (Linux, cloud):**
- `pytest joybot-engine/tests/test_folder.py`: `95 passed, 1 skipped in 3.33s` (the skip is the Windows short-name test).
- Whole add-on suite: mine `15 failed, 2556 passed, 44 skipped in 271.35s`; `origin/main` `17 failed, 2493 passed, 43 skipped in 237.39s`. 13 failures are on both lists. The others are git clash tests in `test_history_copies.py` and `test_team_api.py`, which are flaky on Linux on main too: run alone, twice on each side, a different 9 to 14 fail each time, and both failures that showed only on mine (`test_a_clash_where_one_side_removed_the_file_says_so`, `test_only_a_workers_own_copy_still_there_is_kept_into`) also fail on main. None touches the guard. The 62 extra tests are all `test_folder.py` (96 collected, 34 before).
- Neighbours (`test_guard`, `test_folder_history`, `test_team_hold`, `test_worker_wall`, `test_outside*`, `test_mission_guard`): `4 failed, 765 passed`; the same 4 fail on main (long-path and junction tests on Linux).
- `ruff check` on the three files: `All checks passed!`. Engine check `git diff --stat v0.23.1 -- …`: printed nothing.
**Choices where the plan was silent** (in Approach): every Agent's own `config.yaml` is held too, not only the data folder's. A file tool's write to it waits whatever it writes. A `config.yaml` whose place can't be worked out (a variable, no known folder) is held.
**Not done / for Windows:** `test_the_settings_by_the_data_folders_short_name_are_the_settings` skips off Windows. `test_the_settings_reached_another_way_are_the_settings` ran here with a symbolic link; on Windows it takes the junction branch. Run both there. Security review by a different thread (Sonnet 5.5, high), as the plan says: not run.
**Debt / not seen** (a tripwire, as `folder.py` says): a program the Agent writes and runs, an archive unpacked into the data folder (`tar -C`, `unzip -d`), PowerShell's encoded command, `execute_code`. The card's first line is `outside.py`'s fixed folder mark, "JoyBot: outside the Workspace's folder", even in the standing conversation. The second line names the settings. Owner of the fix: `outside.py` (not this brief's file). Revisit with phase 12.
**Surprising:** brief 057's set-up prints the bare runtime Python, which has no pytest. The suite ran with the venv's Python under `/tmp/hh/installs/…/venv/bin/python`.

## Verification

(The orchestrator writes this.)