# 129: the hidden save and the guard's command reader on Windows: 14 tests fail (briefs 085 and 108)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard, and the copy of unsaved work kept before an Agent's command
- **Way of working:** goal-based, 6 rounds at most; one log line per round in the Report. Stop when the bar is met, when two rounds bring no progress, or when a decision is needed
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** the branch `origin/room/108-the-hidden-save-holds-builder-opus-h-8t4p` (head `b86fcc1ecd`). Make your own branch from it; push that branch; never `main`

## Goal

Briefs 085 and 108 were built and reviewed on Linux (three reviews, the last a pass). Joined with `main` and run on this Windows computer on 24 November, the add-on's suite gave 14 failures, all in their tests, and one test ran for over 40 minutes. Find the cause of each on Windows, fix the code where the code is wrong for Windows, and fix a test only where the test asks for something no Windows computer can do; say which is which and why.

The failures (`& $env:__HERMES_TEST_PYTHON -m pytest <file> -q -p no:cacheprovider`):

- `test_guard_actions.py`: `test_the_wall_that_fails_asks_and_what_fails_is_noted`, `test_the_wall_says_when_its_budget_ended_early_once_per_workspace`, `test_send_back_1_the_note_counts_the_folders_of_packages_left_out`, `test_send_back_2_the_reviewers_three_inputs_at_8_kb_take_under_half_a_second` (three cases), `test_108b_a_versions_wall_that_fails_is_refused_where_nobody_can_answer` (two cases), `test_108b_without_a_history_dependency_folders_do_not_ask_but_a_secret_in_one_does`
- `test_history_unsaved.py`: `test_a_hundred_thousand_new_files_do_not_keep_a_small_one_out` ("the hidden save never finished", line 333), `test_the_oldest_of_three_thousand_files_is_kept_when_the_others_were_all_touched`, `test_108_at_most_twenty_nested_repositories_are_held_and_the_rest_are_named`, `test_108_three_hundred_thousand_new_files_ask_once_then_a_later_step_finds_them_all_held` (over 40 minutes: `git update-index --stdin` on 300 000 new files)
- `test_versions.py`: `test_the_wall_stops_at_its_budget_of_cpu_time_and_says_so` (line 213)

## Read first

- `diagnosing-bugs` (the skill): reproduce each failure first, one at a time, and write the exact output
- `docs/decisions/ledger.md`: the rulings of 23 and 24 November 2026 on the guard ("a net, not a wall"; "the wall is a hidden save by git"; the one of 24 November on briefs 108 and 114)
- `docs/process/briefs/085-*.md` and `108-*.md` on the base branch: the Reports, and the list each left "for Windows"
- `joybot-engine/addon/joybot/history.py`, `versions.py`, `actions.py`, `guard.py`

## What matters most

The Owner's computer is Windows. A hidden save that takes minutes there is not a slow test, it is a slow product: every Agent's command that changes something waits for it or asks. So measure on this computer and write the numbers in the Report: the first hidden save and a later one for folders of 1 000, 20 000, 100 000 and 300 000 small files, and say where the time goes (git's object writes, the antivirus, the index). The bar from the reviews is: a step never waits more than 5 seconds (then the save goes on in the background and the step asks once), a later step in an unchanged folder is fast, nothing raises, nothing is let through unasked. If a save of an ordinary folder (20 000 files) cannot finish in the background within a few minutes on Windows, say so plainly and propose the change to the design (for example: a size at which the hidden save leaves the bulk out and names it, as it already does for files over 50 MB); do not build a new design without my yes.

A test that needs more than 2 minutes on this computer cannot stay in the everyday suite. For such a test: keep the rule proved in the everyday suite at a size that runs here in seconds (the limit set small by the test, as `test_108_a_save_that_goes_on_after_the_limit...` already does), and keep the large size as a test that runs only when `JOYFILLIA_SLOW_TESTS=1` is set, with a reason in its skip. Nothing else is skipped, deleted or loosened.

## Set-up

- In your worktree: `. $env:TEMP\joyfillia-worker-env.ps1 | Out-Null` (never print that file), `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`, `. .\activate.ps1 *> $null`. Python tests: `& $env:__HERMES_TEST_PYTHON -m pytest <files> -q -p no:cacheprovider`. Ruff: `& $env:__HERMES_TEST_PYTHON -m ruff check joybot-engine`.
- One test run at a time on this computer; never the whole add-on suite (I run it). Another worker may be running tests: if your timings jump, say so and measure again.
- Never start the app or touch the gateway. Never read, copy or print the data folder; its path is never written in the repository. Never edit the engine's folders. No new dependency. Never `--no-verify`. Kill only your own processes, by PID.
- A test must never print a key or a token.

## Done when

- Each of the 14 passes on this computer, three runs in a row, and `test_guard_actions.py`, `test_history_unsaved.py`, `test_history*.py`, `test_versions.py`, `test_folder*.py`, `test_guard*.py` together finish in under 10 minutes with nothing failing that passes on `origin/main`.
- `ruff check joybot-engine` clean; `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- The Report gives: per failure, the cause in one line and whether code or test changed; the table of timings; what you propose if the bar cannot be met; VERSION (main's plus one after merging `origin/main`).

## Not in scope

New features, the screens, the engine's folders, the real app.

## Report

**Built.** The causes, with **code** or **test** for what changed:
- `guard_actions` (6: wall fails, budget once, send-back-1 note, 108b ×2, dependency folders): the test helper could not delete git's read-only objects. **test** (the `onexc` of test_low.py:65).
- 8 KB CPU (3): `realpath` opens every path on Windows (8 000 opens, ~2 s), and `_program` ran again for every word. **code** (memo, `lru_cache`). Versions CPU budget (1): the Windows clock moves in 16 ms steps. **code** (`>=`).
- 100k, 3 000, 300k: git writes each object as its own file (~10 ms each under the antivirus), Python first opened every file (~6 ms each), and secrets were listed before the first pass. **code**: one pack (`core.bigFileThreshold=1`, `core.autocrlf=false`), no opens, secrets counted only when something changed. 20 nested: ~17 calls per history plus 44 refused retries ≈ 19 s. **code**: 8 at a time, and a history with no save is skipped. 100k, 300k and 22 nested still take minutes. **test**: each rule is proved small; the large size runs only with `JOYFILLIA_SLOW_TESTS=1`.

**Timing** (final code, real 5 s limit, git's system settings, computer 26–38% busy):

| Files | First step | Background | Next | Unchanged |
|---|---|---|---|---|
| 1 000 | 5.1 s, goes on | 1.8 s | 0.43 s, whole | 0.37 s, whole |
| 20 000 | 5.2 s, goes on | 25 s | 1.5 s, whole | 3.2 s, whole |
| 100 000 | 5.1 s, goes on | 107 s | 5.1 s, asks | 5.1 s, asks |
| 300 000 | 5.1 s, goes on | 450 s | 5.1 s, asks | 5.1 s, asks |

- 1 000 files took 2.9 s, whole, on a quiet computer earlier today.
- Where the time goes at 100k: update-index ~0.9 ms a file (the antivirus reads each one), each listing 2.1–2.2 s, the changed-file check ~1 s per 20k files, and write-tree 27 s for 1 000 folders.
- The bar holds for the 5 s step, for nothing raising and for nothing let through. It fails for unchanged steps at 100k files and more: they still take 5 s and ask every time. A folder of 20 000 files is held in about 30 s.

**Proposals (need the Owner's yes):** (a) git's own fsmonitor for the hidden save's calls, or a size past which the bulk is left out and named. (b) Fewer nested histories on Windows (say 5), or save one only when it changed. (c) Call git's real binary, not its launcher: about 40 ms a call against 55 ms.

**Commands run** (this session):
- The 14, three runs in a row at 47b7f3b068a: each gave `14 passed, 3 skipped` (the three skipped are the slow large sizes).
- The Done-when set at 7eb61c4eb03 gave `1 failed, 1420 passed, 26 skipped in 2043.44s (0:34:03)`. The 10-minute bar is **not met**. The one failure was my new autocrlf test: it asked for a whole save on a busy computer. Fixed in 47b7f3b068a; run alone it gave `3 passed`. I did not time the same set on origin/main.
- `ruff check joybot-engine` gave `All checks passed!`. The engine check printed nothing.

**Rounds:** 1 causes found, guard and versions fixed; 2 one pack, autocrlf, no opens; 3 fewer calls, nested 8 at a time; 4 merged main, secrets recount; 5 set run, autocrlf test, timings.

**Files:** history.py, folder.py, outside.py, actions.py, versions.py, VERSION, test_guard_actions.py, test_history_unsaved.py.

**Branch:** `room/129-the-hidden-save-on-windows-builder-o-5thy`; VERSION 89 (main is 88).

**Not done:** the 10-minute set; fast unchanged steps at 100k files and more (needs (a)).

**Surprising:** git for Windows' `core.autocrlf=true` quietly turned off the pack path. Python's opens pay the antivirus; git's opens of the same files do not.

**Next change:** easier. Fewer calls and one pack help every later step. **Debt:** (1) the secrets count can lag when only a secret file changed, until the next change; (2) folder.py, stage 4's module, was touched for speed. Owner: the orchestrator. Revisit with (a).

### Report, send back 1 (review 144)

**Found running review 144's list, not fixed (stage 4's hold, a brief of its own):** `rm elsewhere/theirs.txt`, where `elsewhere` is a junction to a folder outside every Workspace, runs without asking, and the file cannot be brought back. The same file named by its own path asks ("outside the Workspace's folder"). `folder.py` reads a command's path as written; `actions.lost` leaves places outside every Workspace to that hold. The hidden save also holds the outside files, because git follows a junction.

**Built** (each test seen failing first):
1. **Exit (code):** nested saves run on daemon threads behind a semaphore of 8 (`_together`); a pool's threads were waited for at the end. Test: a child engine ends within 2 s of its answer while nested saves sleep (it ran 120 s before), and the next step makes them whole.
2. **Bytes (code):** `--attr-source=<empty tree>` and `core.attributesFile=` go on every hidden-save call. Git here is 2.54; a git before 2.42 stops at the word, so the save fails and the step asks (tested). `.git/info/attributes`, which git always reads, sets the hidden save aside and the versions keep the folder. Tests: LF, CRLF, mixed and `$Id$` under `text=auto eol=crlf`, `-text`, `ident` and `filter=`; a filter never runs.
3. **Pack (code).** It writes into the Owner's `.git` because the hidden saves are a ref there (`refs/joyfillia/unsaved`), and the folder's own git must find their objects. A store of its own (alternates) cost 0.8 ms more a file (3 000 files: 2.5 s against 4.9 s, the best of six) and broke the 5 s rule, so I took it back. Now packing is for Windows only. After a packed call dies, only a `tmp_pack_*` made since it began that nobody holds open (an exclusive open) is removed. Test: a file held open among 150; another git's `tmp_pack` stays.
4. **Memo (test):** a junction changed between two calls is seen by the second. 5. **Cap (test):** `UNSAVED_NESTED == 20` pinned; the 22-nested test runs on Windows with the slow flag. Also a budget test with the clock held still, which fails with `>`.

**Review 144's list for Windows:** (1) the 14 ×3, twice: 13, 14, 14 passed, then 13, 13, 14; not three clean in a row. What fails is the 3 000-file save at 65–100% busy: it takes 3.9 s at best (3.6 s before this send back, five rounds each) against a 5 s limit. (2) slow flag: 22 nested passed (15 s). 100 000: the small file was not held within 5 s under load. 300 000: the later step was not whole (5.1 s). Both are the job left for later. (3) `>` put back: the old test still passed 3 of 3, the new one fails. (4)–(6) and (9): the tests of 1, 2, 3 and 4 above. (7) same size with the time put back, then `rm`: asks; the save still holds the Owner's bytes. (8) `taskkill /T` mid-pack: the next step is whole, no `index.lock` is left, fsck is clean; the killed engine's `tmp_pack` stays (debt). (10) 100 000 unchanged files: steps 1 to 3 each asked (5.1 to 5.5 s). The unattended step ran: its save was whole in 4.8 s, so it was held, not let through. (11) short name `CREDEN~1.JSO` asks like the long one; mode 000 means nothing on Windows; held open: tests; junction: the finding above.

**Time, same session, main and branch file by file, alternating** (computer median 65% busy, at times 99%): main's 10 shared files took 18.3 min, the branch's same 10 took 22.1 min (`test_history_online` 523 s against 707 s, under heavier load). Then `test_guard_actions` 15.2 min and `test_history_unsaved` 13.4 min. So main's files alone are past the 10-minute bar here. The costliest tests of 085, 108 and 129, with what a smaller size would prove the same:
- thinning, 113 s: 105 saves; a most of 5 and 3 days would do.
- 60 000 package files, 55 s: a small `MOST_FILES_LOOKED` would do.
- 66 ordinary commands, 51 s, and the net, 36 s: each runs a real save; the list itself is the rule.
- a big new folder, 16 s; the engine's exit, 12 s.

**Done when:** the set at `412cbeda582` gave `4 failed, 1428 passed, 27 skipped in 2630.69s (0:43:50)`, with the computer median 70% busy. All four are speed: three saves not whole within 5 s (3 000 files, nested histories at an unchanged step, no opens) and 0.516 s of CPU against 0.5 s. Each passes run alone. This is the second time, so it is reported, not loosened. Ruff: `All checks passed!`. Engine check: prints nothing. VERSION 92.

**Debt:** (1) a killed engine leaves its unfinished pack until git's own clean-up; (2) the secrets count lag; (3) `folder.py` touched. Owner: the orchestrator. Next change: easier for the save, which keeps one owner module; `_keep_once` still remembers ten facts.

### Report, send back 2 (tests only)

**Built.** No code changed: only tests, and VERSION. The hold lives in one place, `tests/conftest.py`. An autouse fixture sets `history.UNSAVED_SECONDS` and `versions.MOST_CPU_SECONDS` to `HELD` (600) for every add-on test. A test of a limit sets its own value after that. `slow` and `within(took, most)` gate a speed behind `JOYFILLIA_SLOW_TESTS=1`. `LIMIT` is read at import, so the slow tests use the real 5 s.

**Each rule and its everyday test.** Each one cannot fail by load. Each was seen failing with the rule taken out of the code, then the code was put back (`git diff -- joybot-engine/addon` empty):

| Rule | Everyday test (how it is held) | Rule taken out: result |
|---|---|---|
| A save not whole within the limit asks | `send_back_2_a_hidden_save_that_runs_out_of_time_asks_on_the_delete_card`, `..._where_nobody_can_answer_a_step_unkept_is_refused` ×2, `108_a_save_that_goes_on_asks_once_…` (limit 0); `when_time_runs_out…`, `108_a_save_that_goes_on_after_the_limit…`, `108_one_save_at_a_time…` (0, or 0.5 s on a lock nobody frees) | `if not done.whole` → `if False`: 4 failed |
| Nothing let through unasked | `send_back_2_a_hidden_save_that_fails_asks_and_is_noted`; refused where nobody answers (above) | `unkept.append` removed on a failure: 1 failed |
| Small folders are held first | `a_big_new_folder_still_being_added…`: limit 0. The big pass is held on an Event until the test sees `mine.txt` held and `junk/d29/f99.txt` not yet | the `_FIRST` branch off: 1 failed |
| The budget is a limit | `the_wall_stops_at_its_budget_of_cpu_time…` (0 s), `129_a_budget_of_no_time…` (the clock held still) | `spent()` ignores time: 2 failed |
| Thinning | the thinning test at a tenth (newest 5, 4 days, past 10; 10 days plus 8 saves today), and a pin of 50, 14, 100 | `_thin` never runs: 1 failed. `UNSAVED_KEPT = 40`: the pin failed |
| Packages do not starve the Owner's file | 6 000 package files with the list cut to 2 000 and the files looked at to 200 (the same 3 : 1); CPU budget held; adds `not done.ended_early` | `node_modules` taken out of `DEPENDENCIES`: 1 failed |
| The engine ends at once | the child's limit is 0 and it waits for the nested save to begin. Bound 20 s against a 60 s sleep | nested threads not daemons: 1 failed |
| Ordinary commands do not ask | the 66 and the net: the folder never changes (the commands are read, not run), so one real save answers every step (`one_save`) | every step not whole: 2 failed |
| The limit is 5 s | pinned on `LIMIT` | `= 6`: 1 failed |

**The speed tests: only with `JOYFILLIA_SLOW_TESTS=1`.** Each one is listed with its reason. The rule it measures keeps the everyday test above:
- `test_the_oldest_of_three_thousand_files_is_kept…`: 3 000 files whole within the real 5 s (one of the four that failed in the set). Everyday: small folders first.
- `test_a_hundred_thousand_new_files…`, `test_108_three_hundred_thousand…`: minutes to make and save. Everyday: small folders first, and `108_many_new_files…` (3 000 files, limit 0).
- `test_108_at_most_twenty_nested…`: about 240 git calls. Everyday: `108_at_most_a_few_nested…` and the pin of 20.
- `test_send_back_2_the_reviewers_three_inputs_at_8_kb…` ×3: the 0.5 s of CPU, measured for real (0.516 s in the set). Also `test_net_the_two_long_inputs…` ×2 and `test_net_the_whole_hook_answers…` ×3 (2 s of CPU).
- In two tests only the timing waits for the flag (`within`); their outcome stays everyday: `test_net_a_command_over_32_kb_asks…` (2 s) and `test_send_back_1_a_megabyte…` ×4 (1 s).
- The other two of the set's four, nested histories at an unchanged step and no opens, are rules, not speeds. Under the hold they run every day.

Run them alone, from the root, on a quiet computer:
`$env:JOYFILLIA_SLOW_TESTS = "1"; & $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_history_unsaved.py joybot-engine/tests/test_guard_actions.py -q -p no:cacheprovider -k "three_thousand_files or hundred_thousand or at_most_twenty_nested or three_inputs_at_8_kb or two_long_inputs or whole_hook_answers or over_32_kb_asks_without or megabyte_of_any_word"`

Not moved: `test_folder.py`'s `one_long_word_is_split_in_under_two_seconds` (2 s of CPU). It is outside this brief's list.

**Smaller sizes:** thinning 113 s → 23 s, 60 000 package files 55 s → 6 s, the 66 commands 51 s → 10 s, the net 36 s → 3 s. Each file alone, this session (computer median 59% busy, at times 91%): `test_guard_actions.py` `122 passed, 22 skipped in 337.79s (0:05:37)` (it was 15.2 min); `test_history_unsaved.py` `150 passed, 12 skipped in 454.73s (0:07:34)` (it was 13.4 min). **The 4-minute aim is not met.** What is left is spread across the files: about 2.5 s a test, mostly making a folder with a history under load. The costliest left is thinning at 23 s.

**Done when:** the set at `1d648703a0a` (merged with origin/main, VERSION 93) gave `1424 passed, 36 skipped in 2241.46s (0:37:21)`, **0 failed**. The computer was median 71% busy (p90 100%) the whole time. No test failed by load, so nothing more was moved. The 10-minute bar is still not met on a busy computer: `test_history_online` and `test_history_copies`, which this brief did not touch, take 10 to 15 s a test. The slow command above collects 17 tests (checked with `--collect-only`). Ruff: `All checks passed!`. Engine check: prints nothing. The mutants were run on the code at `d78f38b2d13`, before the merge; the merge touched none of these files.

**Main moved again (the ninth wave, VERSION 92); merged at `ba2e9ccdeb9`, VERSION 93.** Only `guard.py`'s imports conflicted (both kept). The set again: `4 failed, 1420 passed, 36 skipped in 2268.77s (0:37:48)`, with the computer median 83% busy. The four are one test, `test_send_back_1_a_megabyte_of_any_word_answers_in_under_a_second_and_asks` ×4. They do not fail by load: `IndexError`, because the answer has one line. The Vault rule (brief 153, now on main) refuses a command longer than `vault._LONGEST_COMMAND` (200 000) with `NOT_CHECKED` before brief 085's ask (`actions.TOO_LONG`) is reached. So a megabyte is now refused where 085 asked. It fails closed. Neither the code nor the test was changed: which answer is right is a decision between 153 and 085, the orchestrator's. Everything else passed.

**After the ruling (refused over 200 000, asks past `MOST_READ` = 8 192 and up to that):** the megabyte test's four inputs expect `{"action": "block", "message": vault.NOT_CHECKED}`. A new test, `test_129_any_word_past_the_holds_limit_and_under_the_vaults_asks`, sends the same four inputs at 100 000 characters and expects the `TOO_LONG` ask. With `_LONGEST_COMMAND` lowered to 50 000 the new test fails 4 of 4; the code was put back, diff empty. The set at `03603397a61`: `1428 passed, 36 skipped in 1715.46s (0:28:35)`, **0 failed**, with the computer median 31% busy. Ruff: `All checks passed!`. Engine check: prints nothing.

**Next change:** easier. A new test of a limit sets its own value; a new speed goes behind `slow` or `within`. **Debt:** none new.

## Verification

Verified by the orchestrator on 24 November 2026, joined with two others in `jf-verify` (the eleventh wave of the day). Run there on Windows: typecheck exit 0; lint 0 errors; our screens' tests 1,970 passed; the whole add-on suite 7,472 passed and 2 failed, both the seam test of brief 168 meeting system calls built beside it (`actions.py`'s command words; five in `history.py`): named in the test's list with their counts and written as debt in known issues; the file run again, 64 passed and 5 skipped; platform tests 42 in 26 as `main`. Diff read: the engine untouched, no package changed, no test deleted or skipped but by platform or behind `JOYFILLIA_SLOW_TESTS`, no key. On `main` as `e8c9138f7a5`, add-on 113. Not run: the 17 slow tests (the computer was not quiet); the real app.
