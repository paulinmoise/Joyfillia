# 341: the writes of a merge get a module of their own

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2: the code that writes a merge into a person's folder and puts it back on a refusal. No behaviour is meant to change: functions move, nothing else
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local (the Owner's computer, Windows), own worktree. One test file at a time, never the whole suite, and not `test_history_plants.py` more than once (25 minutes here). Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait). Never start the app. Never stop or touch the Owner's open app or its engine. The commit hook may say "Can't find lefthook in PATH": run `ruff check` on the touched files by hand.
- **Base:** `origin/main` (VERSION 180)
- **Approach first:** yes, short: which functions and constants move, the new module's name, which names other modules and tests reach today (`git grep -n "history_copies\._\|history_copies\.[A-Z]"`), and how each of those keeps working. Stop until it is approved

## Goal

`joybot-engine/addon/joybot/history_copies.py` holds 932 lines; the code standard's rule 4 says an older file shrinks when touched and never grows, and brief 337 grew it by 276 (recorded as debt). It does two jobs: it keeps the copies (make, list, describe, remove, merge, throw away), and it writes a merge into the folder and puts the folder back when the merge is refused (`_what_changes`, `_in_the_way`, `_move`, `_in_use`, `_left_by_a_check`, the kept bytes, `_as_they_are` and its helpers, `_put_back`, `_write`). The second job gets a module of its own, so the next change to the put-back is read in one file of about 400 lines.

The two questions. Today: yes, when both files are under 600 lines and every test passes untouched in what it proves. The next change: easier; the put-back has one owner module, named in the code standard's words (a module is named by its job).

## Read first

- `joybot-engine/addon/joybot/history_copies.py`, whole
- Briefs [326](326-the-merge-of-a-copy-holds-under-load.md) and [337](337-a-refused-merge-is-put-back-whole-on-windows.md), "Report" and "Verification": why each function is as it is
- [The code standard](../../engineering/code-standard.md), parts 1 to 4, and debt in part 5 if a line names this file
- The tests that reach into the file: `git grep -n "history_copies" joybot-engine/tests | cut -c1-160`

## In scope

- `history_copies.py` and one new module beside it (propose the name; by its job, like `merge_writes.py`).
- The modules that import the moved names (`history_online.py`, `session_copies.py`, `teams.py`, `dashboard/plugin_api.py`, `long_acts.py`, `folder.py`, `history.py`): the import line only.
- Tests: only where a test patches or reads a moved private name; then the patch points at the name's new home. What the test proves stays.
- `addon/joybot/VERSION` to 182 and the pin in `tests/test_tool_lines.py` (181 is taken by another branch). If `main` has moved when you finish, merge it and ask for the number.

## Not in scope

Any change inside a function's body beyond the names it must now import. Any new behaviour, new words for a person, new limit. A re-export kept "for safety" (`from .merge_writes import *`): each caller imports from the owner. The guard's files (`folder.py`'s rules, `handed.py`, `bash_reading.py`, `instructions.py`, `own_places.py`): another brief is in them now. The engine's folders. CI.

## Constraints

Move, do not rewrite: a function's body after the move is the same text as before, apart from qualified names. The one lock (`one_at_a_time`) and the module-level shared state (`_SHARED`) stay where they are and are imported, never copied: two copies of a lock is the fault this would make. No import cycle (the new module may import from `history_copies` or the other way, not both; say which and why). No new dependency.

## Skills to load

None beyond the rules.

## Done when

- `wc -l` of both modules is under 600.
- A check you write as a scratch script outside the repository and describe in the Report: for every moved function, its source on `origin/main` and after the move are equal once qualified names are normalised; the list of moved names and "0 bodies differ".
- These pass, one at a time: `test_history_copies.py`, `test_history_online.py`, `test_session_copies.py`, `test_team_api.py`, `test_team_report_doors.py`, `test_tool_lines.py`, and once `test_history_plants.py` (the fence: the number of git starts for a merge is unchanged, 40).
- `git grep -n "history_copies\._" joybot-engine` shows no name that now lives in the new module.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- Hosted: say "hosted: not run" (the hosted machine is stopped for now; do not wait for it).

## Stop and report if

- a body has to change for the move to work
- a test can only pass by proving less
- the same error or failed check comes a second time
- something outside the scope must be touched

## Approach

## Report

## Verification
