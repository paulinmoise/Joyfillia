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

**Built** (`e95be859e3`; Approach `8c82ec1819`; review 071's fixes `e689f107e4`): phase 7e as planned. First test: before, the settings were held only inside a Workspace (as "outside the folder"), `hermes config set` nowhere. So the rule was added. `folder.py` owns it; `guard.py` has one line calling it (`:908-909`, unchanged by the fixes); `VERSION` 66 → 67.
**Today's problem:** an Agent's change to the data folder's or an Agent's own `config.yaml` waits for the Owner, in a Workspace's Session and in the standing conversation. That covers a file tool, the engine's `config set|unset|edit` however it is started, an arrow, a writing/copying program, `dd of=`, after a `cd`, nested shells, typed into a running program, and a folder copied/moved/removed/unpacked onto the data folder, `profiles` or an Agent's folder. Nobody to ask (Task, unattended, approvals off): refused.
**Interface for phase 12:** `folder.GUARDED_SETTINGS` (append a dotted key; its last part must be a name ordinary commands don't say), `settings_change(tool, args, *, base, resolve, data_folder) -> Settings | None` (pure), `settings_held(kwargs, data_folder, note)` (the guard's call), `is_settings_file(path, data_folder)`. `Settings` has `path`, `headline()`, `explained()`, `refusal()`, as the guard already uses. **Next change:** easier: one key, no guard change.
**Review 071's fixes (test-first, each seen failing):** 1 `config edit/set/unset` held whenever a word before `config` names the engine (`python -m hermes_cli`, `uv run hermes`, `hermes-agent`); `git`/`npm config` not. 2 `name=path` words read as paths; `dd` judged by `of=` only. 3 folder writes as above, by place, with archives that unpack into the current folder after a `cd`. Also found and fixed: `hermes config show > config.yaml` was let through (an early return skipped the arrow).
**Changed test (orchestrator's ruling):** `test_the_settings_rule_that_fails_is_noted_and_holds_nothing_by_itself` became `…_noted_and_holds_the_call`: a rule that raises now holds the call ("could not check" card, or refused where nobody can be asked). Reads never reach the rule.
**Checks run here (Linux, cloud):**
- `pytest joybot-engine/tests/test_folder.py`: `130 passed, 1 skipped in 3.46s` (the skip: Windows short names; the orchestrator ran it on Windows for `e95be859e3`: passed).
- Whole add-on suite after the fixes: `21 failed, 2585 passed, 44 skipped in 277.03s`; `origin/main` earlier: `17 failed, 2493 passed, 43 skipped`. Every extra failure is a git clash/online test in `test_history_copies.py`, `test_team_api.py` or `test_history_online.py`. Those files don't touch the guard and are flaky on Linux on main too (alone, a different 9 to 14 fail each run). The two not seen failing on main pass alone 3 of 3. Extra tests: all `test_folder.py`.
- `ruff check`: `All checks passed!`. Engine check `git diff --stat v0.23.1 -- …`: printed nothing.
**Choices where the plan was silent:** every Agent's own `config.yaml` is held too; a file tool's write is held whatever it writes; a `config.yaml` (or a folder saying `hermes`) named through a variable or with no known folder is held.
**For Windows:** run `test_folder.py` again (short names, junction).
**Debt (a tripwire; 7a is the stop), owner `folder.py`, revisit with phase 12:**
- Not seen: brace expansion (`{config,x}.yaml`), `python -c "open('…/config.yaml','w')"`, `find … -exec`, a link made and used in one command, an escaped name (`c\onfig.yaml`), PowerShell's encoded command, `execute_code`, a program the Agent writes and runs.
- `_command_words` is quadratic on one very long word, and now runs twice (review 071, 6): cap the length once, in the guard.
- The card's first line is `outside.py`'s fixed "JoyBot: outside the Workspace's folder", even in the standing conversation (owner `outside.py`).
**Surprising:** brief 057's set-up prints the bare runtime Python, which has no pytest. The suite ran with the venv's Python under `/tmp/hh/installs/…/venv/bin/python`.

## Verification

(The orchestrator writes this.)