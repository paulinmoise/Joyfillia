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

## Verification

(The orchestrator writes this.)
