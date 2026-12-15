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

**New module:** `joybot-engine/addon/joybot/merge_writes.py`, its job: write a worked-out merge into a folder, and put the folder back when the write is refused.

**What moves** (lines 363 to 736 today, about 375 lines, in the same order): `_plain_path`, `_what_changes`, `_in_the_way`, `_move`, `_ASIDE`, `_in_use`, `_left_by_a_check`, `MOST_KEPT`, `MOST_KEPT_IN_ALL`, `_raw_id`, `_keep_bytes`, `_a_version`, `_as_git_writes`, `_holds`, `_as_they_are`, `_one_as_it_is`, `_kept_versions`, `_write_file`, `_write_link`, `_put_one_back`, `_holds_the_merges_lines`, `_put_back`, `_named`, `_write`; and the constants only they read: `_GITLINK`, `_LINK`, `MOST_NAMED`. Estimate: `merge_writes.py` about 420 lines, `history_copies.py` about 570.

**What stays:** the lock `one_at_a_time` and `_SHARED` (the new module needs neither, so neither is imported nor copied); everything that works a merge out without writing (`_empty_attributes_file`, `_no_attributes`, `_new_enough`, `_refuse_merge_rules`, `_one_version`, `_clashes`, `_merge_tree`, `_EMPTY_TREE`); copies, `merge_copy`, `throw_away`, `keep_folders_version`.

**One direction, no cycle:** `history_copies` imports `merge_writes`; `merge_writes` imports only `history` (`_run`, `_text`, `_changes`, `_history.leads_outside`, `_history._AN_ID`, `_TRY_AGAIN = _history._TRY_AGAIN` as `history_copies` does today). Why this way: the copies call the writes, the writes never call the copies. That is why `_plain_path`, `_move` and `MOST_NAMED`, which both use, move to the lower module and `history_copies` reads them from there. `tests/test_import_cycles.py` checks it.

**How callers reach the moved names:** module-qualified, `from . import merge_writes as _writes`, then `_writes._in_use(...)`, as `history_online` does with `_copies` today. Not `from .merge_writes import _in_use`: a test's patch on the new home would then not reach `merge_copy`, which would make the tests prove less.

| Who reaches a moved name today | After |
|---|---|
| `history_copies.merge_copy` (`_left_by_a_check`, `_what_changes`, `_in_the_way`, `_in_use`, `_write`, `_put_back`, `MOST_NAMED`), `_remove` (`_move`), `_clash_paths` (`_plain_path`), `kept_files` (`MOST_NAMED`) | `_writes.<name>` |
| `history_online.py:355-364` (`_copies._what_changes`, `_in_the_way`, `_in_use`, `_write`, `_put_back`) | one import line added, and `_copies.` becomes `_writes.` on those 5 calls; its other `_copies.` uses stay |
| `session_copies.py`, `dashboard/plugin_api.py`, `teams.py`, `long_acts.py`, `folder.py`, `history.py` | nothing: they reach only names that stay (`_copy`, `_main_folder`, `_same`, `_remove`, `_admin`, the public calls, docstrings) |
| `test_history_copies.py`: patches of `_in_use` (12), `_as_they_are` (3), `MOST_KEPT` (1); a call of `_what_changes` (1); the 3 saved `copies._in_use` / `_as_they_are` | point at `part("merge_writes")` |
| `test_history_online.py:424`, patch of `_in_use` | `part("merge_writes")` |

**One test change to approve, outside "patches a moved name":** `test_history_plants.py` lists the history modules by name for two fences: `_ONE_DOOR` (no module starts a program except through `_run`) and `_HISTORY` (who reaches `_run` from outside the history modules must be listed and enter `one_call`). The moved code calls `_run`, so without a change the second fence fails ("a caller of `_run` outside the history modules, not listed") and the first stops looking at the moved code. I add `"merge_writes"` to `_HISTORY` and `"merge_writes.py": set()` to `_ONE_DOOR`, and its docstrings' "three" become "four". The fences then prove the same over the same code. The count of public calls stays 25 (the new module has none) and the git starts for a merge stay 40.

**Order:** 1. scratch check script outside the repository (moved names, bodies equal after normalising `_copies.`/`_writes.`), run on `origin/main` against itself; 2. make the move and the callers' qualifiers in one commit; 3. tests' patches; 4. VERSION 182 and its pin; 5. ruff, the scratch check, the listed tests one at a time, `test_history_plants.py` once, the engine check.

**Risks:** a patch left on the old home silently stops taking effect (guarded: after the move `history_copies` holds none of the moved names, so a stale patch raises `AttributeError` instead of passing quietly); the add-on loaded under two package names (no module state moves, so nothing is doubled).

## Report

- **Built:** `merge_writes.py` (404 lines) now holds the writing of a merge and the put-back: 24 functions and constants moved in their order (lines 363 to 736 of main), plus `_GITLINK`, `_LINK`, `MOST_NAMED`. `history_copies.py` is 551 lines (from 932). `history_copies` and `history_online` call `_writes.<name>`. No re-export. VERSION 182, and its pin.
- **The three constants:** `_GITLINK` and `_LINK` were read only by moved code, so they moved. Both sides read `MOST_NAMED` (`_named` moved; `kept_files` and `merge_copy`'s note stayed), so it has one home, `merge_writes`, and `history_copies` reads `_writes.MOST_NAMED`. It moved down because `merge_writes` may not import `history_copies` (that would be a cycle). `_plain_path` and `_move` work the same way: `_clash_paths` and `_remove` read them from `_writes`.
- **The fence (`test_history_plants.py`)** is shown three ways, all run here:
  - Without `merge_writes` in the lists, `test_every_caller_of_run_from_outside_is_listed_and_enters_one_call` fails with `AssertionError: a caller of `_run` outside the history modules, not listed`, followed by `('merge_writes.py', '_as_git_writes') … 6 more items` (1 failed, 2 passed).
  - Still without it in the lists, I planted a `subprocess.run(["git","status"])` function in `merge_writes.py`. `test_every_git_on_a_folder_goes_through_run` **passed**, so that check was silently covering less.
  - With the module in `_HISTORY` and `_ONE_DOOR`, that same plant goes red: `merge_writes.py: ['_planted_for_341'] start a program outside `_run``. I then removed the plant (`grep -c planted` = 0), and all three checks are green in the full run below.
  - Nothing else in that file changed except "three" becoming "four" in a comment and a docstring.
- **Commands run:**
  - Scratch check `%TEMP%/b341/compare.py`, outside the repository. It parses with `ast` each top-level function or constant (with its decorators and its docstring) in `origin/main:history_copies.py`, and compares it with the one in `merge_writes.py` or `history_copies.py`. It drops only the qualifiers `_writes.` and `_copies.`. It does the same for every name of `history_online.py`. Output: `moved: 27 MOST_KEPT, MOST_KEPT_IN_ALL, MOST_NAMED, _ASIDE, _GITLINK, _LINK, _a_version, _as_git_writes, _as_they_are, _holds, _holds_the_merges_lines, _in_the_way, _in_use, _keep_bytes, _kept_versions, _left_by_a_check, _move, _named, _one_as_it_is, _plain_path, _put_back, _put_one_back, _raw_id, _what_changes, _write, _write_file, _write_link` / `moved bodies that differ: 0` / `names on main found in neither file: []` / `stayed: 47 ; differ after normalising: 0` / `history_online names: 38 ; differ: 0 ; added: []` / `0 bodies differ`
  - `wc -l`: `551 history_copies.py`, `404 merge_writes.py`
  - `ruff check` on the 7 touched files: `All checks passed!`. `test_import_cycles.py`: `3 passed`.
  - One file at a time, in this order: `test_history_copies` `82 passed`; `test_history_online` `133 passed`; `test_session_copies` `28 passed`; `test_team_api` `52 passed`; `test_team_report_doors` `9 passed`; `test_tool_lines` `522 passed, 1 skipped`; `test_history_plants` (once) `1229 passed, 143 skipped, 18 xfailed in 1263.45s`. `MERGE_CHANGING_A_SAVED_FILE_CALLS = 40` is unchanged.
  - `git grep -n "history_copies\._" joybot-engine` shows only names that stay (`_admin`, `_copy`, `_no_attributes`, `_run`), and only in docstrings and comments.
  - The engine check prints nothing.
  - Hosted: not run.
- **Files changed:** `addon/joybot/merge_writes.py` (new), `history_copies.py`, `history_online.py` (one import line and 5 qualifiers), `VERSION`, and the tests `test_history_copies.py` (17 patches and reads point at `writes = part("merge_writes")`), `test_history_online.py` (1 patch), `test_history_plants.py` (the two lists), `test_tool_lines.py` (the pin).
- **The standard:** the put-back has one owner module, named by its job. The debt "`history_copies.py` over 600 lines" (known issues, line 1064) is closed: 551 lines. Today: yes, both files are under 600 and the tests pass as before. Next change: easier, because the put-back is read in one file of 404 lines.
- **Branch and commit:** `room/341-the-writes-of-a-merge-get-a-module-o-mpcq`, code `c9e0533bd73`, then `origin/main` (`77753748ba8`, docs only, VERSION still 180) merged in `94786b467a3`. Not pushed.
- **Not done:** the top docstring of `history_copies.py` still describes the clean write and the put-back as behaviour of a merge. That is still true, so it was left as it is. Known issues line 1064 is the orchestrator's to close.
- **Surprising:** `ruff` is not on PATH after `activate.ps1`; `python -m ruff` works.
- **Next change:** easier. No debt left by this brief.

## Verification

Run by the orchestrator, 16 December 2026, on this computer.

- **Bodies unchanged, by my own script** (not the builder's): every top-level function, class and constant of `history_copies.py` on `main` against the same name in `history_copies.py` or `merge_writes.py` on the branch, with the module prefixes taken off: 71 names, 28 moved, **0 differ, none lost**, none new. `_TRY_AGAIN` is named in both (each an alias of `history`'s one sentence).
- **Sizes:** `history_copies.py` 932 to 551 lines; `merge_writes.py` 404. Both under 600.
- **Tests,** in a clean checkout of the branch merged with `main`: `test_history_copies.py`, `test_history_online.py`, `test_session_copies.py`, `test_team_api.py`, `test_team_report_doors.py`, `test_tool_lines.py`, `test_import_cycles.py` and the fence file `test_history_plants.py`: **2,058 passed, 144 skipped, 18 xfailed** in 58 minutes. The engine-untouched diff printed nothing.
- **The diff, read:** in scope (the two modules, `history_online.py`'s import and five calls, the tests' patch targets, the fence's two lists, VERSION 182 and its pin); no test proves less; no dependency; no key shapes. The builder's "red without the module in the lists" is its claim; not re-run by me.
- **Hosted: not run** (the machine starts no job; [known issues](../known-issues.md)). Nothing visible on screen changes, so no picture.

Merged into `main` 16 December 2026 as VERSION 182.

Score: done-when=2 scope=2 checks=2 proof=2 strategic=2 record=2

