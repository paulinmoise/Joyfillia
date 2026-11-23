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
- **Which log.** The last 200 lines of the data folder's `logs/errors.log` (warnings and errors only, the least words of a conversation). Order on the press: the engine's `redact_sensitive_text(force=True)`, then `secretscan.check_text`; a line with a finding is left out with its sentence; a line over 2,000 characters is left out whole; a finding without a line, anything still found after that, or a removal that cannot run leaves out every line. The final text is checked once more. No Vault match yet (stage 5).
- **Agent names stay out of the report** (shown on Help only): the report says "Agent 1: 310 MB".
- **Doors:** `GET /health` already exists (the add-on's version check, in existing tests), so it stays as it is; the new doors are `GET /health/memory` and `GET /health/report?logs=`, in one block of `plugin_api.py`.
- **Departure, not built:** Help must be mounted on the Settings screen (`screens/Settings.tsx`, one import and one line), a file the plan does not name. Left for the orchestrator's yes; `settings/Help.tsx` is built and tested on its own.

## Report

- **Built:** `health.py` (owner of both rules): memory of the app, the engine and each Agent at work, read with psutil for this user's processes, by whole-token command-line match and `-p`/`--profile`; command lines only matched, never kept; no environment read; an unreadable figure is None ("not read"). The report: named fields only (add-on, engine, Python, system, memory with Agents numbered not named, Agents at work and hired, light mode), each value checked against a narrow form or written "not read". On the press: last 200 lines of `logs/errors.log`, then the engine's `redact_sensitive_text(force=True)`, then `secretscan.check_text`; a line with a finding or over 2,000 characters is left out whole with its sentence; a removal that cannot run, a finding with no line, or anything found after that leaves out every line; the whole report is checked once more. Help card `settings/Help.tsx`: the design's memory line, "Copy a report" (no logs), "Add the last log lines" shows the whole text and what was left out before "Copy this report".
- **Interface for 6b and later:** `health.memory_in_use(root) -> Memory(app, engine, agents: (AgentMemory(id, bytes)...), total)`, `.in_use`, `.as_dict()`; `health.make_report(root, *, with_logs=False) -> Report(text, log_lines, left_out)`; `health.SENTENCES`, `health.APP_NAMES`. Doors: `GET /health/memory`, `GET /health/report?logs=true`. Plugin: `Help({agents})`, `askMemory`, `askReport`, `memoryLine`, `size`, `toMemory`, `toReport` from `settings/Help.tsx`.
- **Departures (in Approach):** `GET /health` already existed (version check, used by `test_api`, `test_low_api`), so it is unchanged and the new doors sit under it. Help is mounted on Settings after `BudgetsCard`, on the orchestrator's yes (send-back 1).
- **Commands run:**
  - `pytest joybot-engine/tests/test_health.py`: `17 passed in 0.69s`. With `-s -k planted_key`, the last lines: `Log lines (the last 200 of logs/errors.log, keys removed): 3` / `WARNING start` / `ERROR call failed with sk-ant...E5OI` / `WARNING end` / `1 passed`. The test searches the text for the whole key and its last 24 characters. The key check alone also holds when the engine's removal is replaced by a no-op.
  - vitest `settings/Help.test.tsx`: `9 passed`. Whole `--project ui src/plugins/joybot`: `107 files, 1358 passed`. `tsc -p . --noEmit`: clean (needed `--max-old-space-size=6144`; the full `typecheck` script ran out of memory at the default). eslint and ruff (pre-commit hook): passed.
  - Whole add-on suite: branch `18 failed, 3989 passed, 76 skipped`; `origin/main` `16 failed, 3974 passed, 76 skipped`. 6 branch-only names (`test_history_copies` x3, `test_team_api` x3, git merges) flip on main too: run alone on main they gave 1 failed, then 3 failed; on the branch, 3 failed. None of them touches `health`.
  - `git diff --stat v0.23.1 -- agent gateway ...`: prints nothing.
- **Files:** `health.py`, `test_health.py`, `dashboard/plugin_api.py` (one block), `VERSION` 78, `settings/Help.tsx`, `settings/Help.test.tsx`, `i18n/en/settings.ts`, this brief.
- **Branch and commit:** `room/110-stage-7-memory-in-use-and-the-report-45ge`, code `3b3b1acf51`.
- **Not done, owed:** the real-app part (copy, paste into a file, read it; a picture of Help), which the orchestrator does on Windows. No Windows-only test was needed. No Vault match (stage 5).
- **Surprising:** the engine's forced removal keeps the first 6 and last 4 characters of a key (`sk-ant...E5OI`); fixed in send-back 1. `pnpm install` needs Node 26 and the repo's pinned pnpm, run through `scripts/run-in-hermes-env`. The commit hook needs `uv` on PATH for ruff.
- **Send-back 1:** (1) `screens/Settings.tsx` imports `Help` and shows `<Help agents={agents} />` after `BudgetsCard`; new `screens/Settings.help.test.tsx` checks the Help region, its memory line by Agent name and "Copy a report" (seen failing first). (2) Ruling: no part of a key in the report. `health._marked` compares each line before and after the engine's removal; the span from the first to the last changed character, widened to the ends of the words it touches, is written `[a key was removed]`; a change that only adds (nothing to place) leaves the line out, counted under `not-placed`; a removal that changes the count of lines leaves out every line. Tests (5 seen failing first): the planted key's first 6 and last 4 characters absent with the removal on, off in config, and a no-op (ids `on`, `off`, `nothing`; key tests run 15 times, all passed); the plain words; unplaceable change; changed line count. `test_health.py`: `23 passed`; last lines `ERROR call failed with [a key was removed]` / `WARNING end`. vitest `src/plugins/joybot`: `108 files, 1359 passed`; `tsc -p .`, eslint, ruff: clean. Add-on suite: `19 failed, 3994 passed, 76 skipped`; the 3 names not seen before (`test_history_copies` x2, `test_team_api[paths5]`) flip run alone (1, 2, 1 failed of 3), none imports `health`. Engine diff: prints nothing. Code commit `73ceb99ffa`.
- **Review 115, send-back (all eight findings, in `health.py`, each test seen failing first; 56 new tests failed before the code):** (1) the lines beside a line the removal changed or the key check found are left out (`beside`), and every run of lines that holds a key only when read joined with no break, from 160 characters around each break, losing a line at an end only while the findings, by id (the value found), stay the same (`split`). The 61-character key in 2 and 3 pieces with all 11 breaks (`lf cr crlf vt ff fs gs rs nel ls ps`) leaves no 8-character piece, also with the engine's removal a no-op. (2) `_NAMED_VALUE` (pass*, pwd, secret*, token*, api key*, auth*, credential*, then within 3 characters a value, anywhere in a line, without case) leaves the line out whole: the reviewer's 10 lines and a bare 40-character secret. It fails closed, so it also takes ordinary lines ("passed", "author", random text holding "Pwd"). (3) `<data>`, `<home>`, `<user>` in one pass, longest first, without case, both slashes, doubled backslashes, the 8.3 form (`GetShortPathNameW`, Windows only). (4) `test_the_engines_removal_is_forced_on_with_its_switch_off` fails with `force=False`; `test_the_last_scan_holds_when_a_field_gives_a_key` fails with the last scan off. (5) `_read_log`: `logs` must be a plain folder (lstat, no link or reparse point); opened beside the folder's handle with `O_NOFOLLOW|O_NONBLOCK`, and on Windows looked at before and after by identity; the opened handle must be a regular file with one link. Tests: a linked `logs`, a linked log, a second hard link, a pipe (no wait), a handle that is not a file. (6) every log line begins `| `; the header is `Log lines, the last 200 of logs/errors.log: N shown, R with a key removed, L left out.`, counted by code. (7) a command line is read only for python*/hermes* (test with 12 names). (8) NFKC before splitting: a key in full-width letters is gone. Every rule broken once on purpose: each break fails at least one test. 200 lines of hostile log: at most 0.39 s CPU. **Warning on Help:** the words did not say it, so one sentence is added to `logsNote`: "What you and your Agents wrote may be in these lines." Results: `test_health.py` `79 passed, 2 skipped` (6 runs). The skipped two are Windows-only, for the orchestrator to run: `test_win_a_logs_folder_that_is_a_junction_is_refused`, `test_win_a_log_with_a_second_hard_link_is_refused`. vitest `Help.test.tsx` + `Settings.help.test.tsx` `10 passed`; ruff `All checks passed!`; eslint clean; engine diff prints nothing. Code commit `56c1ef90c6`. Not run this round: the whole add-on suite and the whole vitest project.
- **Send-back 2 (re-check of 115; each test seen failing first, 27 of them):** (1) **Records:** a record opens at a line matching `\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}` (the engine's `%(asctime)s` first, `hermes_logging._LOG_FORMAT`) or a level word (`DEBUG|INFO|WARNING|ERROR|CRITICAL`); the lines up to the next opening are part of it, and a log with no opening is one record. A record that the removal changed or the key check found anything in is left out whole, with the record before and after; the joined check stays. Tests: head, then 1 filler line, 30 short lines, gaps of 100, 161 and 400 characters, then the tail: no 8-character piece. **Changed from send-back 1:** a line the removal changed is now always left out, so `[a key was removed]` is never shown; `_marked`, `REMOVED` and `not-placed` are gone, and the header is `N shown, L left out.` (my own tests from this brief updated to match). (2) **Order:** the removal, the name rule and the key check read the raw text; `<data>`, `<home>`, `<user>` are written only in the kept lines, then the kept text is checked again; a user name under 4 letters (`SHORTEST_NAME`) is not written. Tests: 400 made-up keys holding the name `ab`, none leaks; `/home/ab/x` becomes `<home>/x` and "abby" stays; a test catches the checks being given the text with places written in (fails if places come first). (3) `_NAMED_VALUE` adds `key`, `private_key`/`privatekey`, `session*`, `cookie*`, `pin`, `otp`, `bearer`. key, pin and otp count only as words of their own: "keyboard", "ping", "monkey" are kept (test). `_AWS_SHAPED`: a bare 40-character value with both cases of letter, anywhere (git's lower-case 40-character ids are not caught). Each new rule broken once on purpose fails a test. Results: `test_health.py` `100 passed, 2 skipped` (3 runs); ruff `All checks passed!`; engine diff prints nothing; 200-line log at most 0.41 s CPU. **Noisy, as ruled:** any line saying "session" or "token" goes (the engine's own session tag is ` [id]`, not the word). **Known limit (debt, `health.py`):** with the engine's removal not working, a key head too short for the key check, on a line of its own in a record away from its tail, is not seen. I dropped that variant of the gap test: no check here can see it. Code commit `7159ebbcd2`.
- **Merge of `origin/main` `f11793273e` (third wave):** one conflict, `VERSION`, set to 83; no two files differ only by case. Checks again: `test_health.py` `100 passed, 2 skipped`; vitest `Help`, `Settings.help`, `Settings` `52 passed`; whole `src/plugins/joybot` `123 files, 1473 passed`; `tsc -p .` clean; ruff/eslint (hook) passed; engine diff prints nothing. Add-on suite: merge `18 failed, 4439 passed, 93 skipped`; `origin/main` `17 failed, 4340 passed, 91 skipped`. The 5 branch-only names (`test_history_copies` x1, `test_team_api` clash x4) run alone fail on main too (2 of 5, three runs); none uses `health`. Merge commit `60c2537d30`.
- **The two questions:** today, Help can show memory in use and copy a report that holds no key. The next change is easier: one module decides, the screens only show its words, and 6b can read `memory_in_use` without knowing about processes. Debt (owner `health.py`, revisit with stage 5): no Vault match yet. A reused parent PID can put a process in the wrong group. Agent processes of another install with the same id and the same user are counted too.

## Verification

(The orchestrator writes this.)