# 391: an older save comes back without a loss, a false word or a surprise (review 389)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3 (a person's files are written over)
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high effort, cloud (why: no Windows needed to build; the computer is held by the whole suite)
- **Base:** `origin/joint-191` (384, 385, 386 and 388 joined, not merged to `main` yet)
- **Approach first:** no. The fixes are ruled below; where the code shows one to be wrong, stop and say so

## Goal

"Bring it back" and "Bring them back" never write over a file nobody kept, never say something untrue about what happened, and the question says everything that will surprise the person. Today's problem: review 389's F1 to F6. The next change: each rule goes where every call gets it, not at one caller.

## Read first

- [Review 389](389-review-of-385-and-386.md), Report; briefs [384](384-no-work-is-lost-by-a-merge-or-an-undo.md) and [385](385-a-save-can-always-be-brought-back.md), Reports
- `joybot-engine/addon/joybot/history.py` (`_environment`, `_run`, `_go_to`, `_may_go_to`, `_to_a_save`, `look_back`, `_saves`, `_saved_rules`, `undo_all`), `history_back.py`, `history_lock.py`, `teams.py:225-260`; on screen `shell/Saved.tsx`, `shell/Undone.tsx`, `history.ts`, `i18n/en/shell.ts`, `i18n/en/team.ts`
- The ruling of 1 January 2027 on brief 391 in `docs/decisions/ledger.md`

## In scope: what each becomes

1. **F1, a false "part-way".** Every git of ours that only looks takes no lock: `GIT_OPTIONAL_LOCKS=0` in `_environment`, once. `back_to` meets a lock in the way before the first byte (384's `history_lock` says whose it is) and refuses in its words. "It stopped part-way" is said only when a file is not as it was to be; a list that could not be renewed afterwards is no such thing.
2. **F2, a file made meanwhile.** What is in the way is asked once more, directly before git writes. Say in the Report how wide the gap is now, in calls and in milliseconds on 5,000 files.
3. **F3, the lost edit.** Re-run the review's road on the joined code: an older save that holds a file left out by now, brought back, edited, then Undo all. The edit is in the hidden save, or the file stays. A test, whatever you find.
4. **F4, saves from inside a copy.** `back_to` and `look_back` take only a save of the folder's own line (first parent from the last save); `saves` says for each whether it can be brought back, and the screen offers it there only. Such a save keeps its row.
5. **F5, swapped objects.** `GIT_NO_REPLACE_OBJECTS=1` in `_environment`, once, for every call. A test that what is written is what the save holds.
6. **F6, older rules.** `look_back` also gives the files that are left out today and would not be after going back (by the older save's own rules, as 384 reads them for Undo all). The question names them, at most five and a count: they will show under "Not saved yet", and the next Save would take them in.
7. **The notes that are faults:** one broken hidden ref does not refuse the whole list; "First saves everything in it" and "goes on from where it was" become true sentences; a first save cut off by a killed program is not taken for a folder with unsaved changes when a team starts.
8. **Tests for the rules the review found unheld,** where one can be written on Linux: `refuse_names` is asked; the 16 MB left free; a hidden ref with two parents; a half-made history with a save is not taken back; the cut of a drawn summary; no first save with no board; the three on screen.

9. **`test_system.py`, two failures of 385's code:** `history_back.py` and one line of `_may_go_to` ask `os.name` by themselves. They ask `system.is_windows()`, as the rest does.

## Not in scope

`history_online.py`, `secretscan.py`, the question before a share (388, under review now). The guard. The engine's folders, CI config, "Done when", `VERSION`. Splitting `history.py` (its own brief, next).

## Constraints

- git is run only through `history._run`. No look walks the folder on the 4-second reading of the panel.
- Plain, true sentences; never the word git. No new layout. No new dependency. The documents name no other product.
- No test is loosened; a changed count in `test_history_plants.py` is named in the Report, old and new.

## Threat note

An Agent writing in the folder while the person presses; the panel open and asking every 4 seconds; an Agent that swapped objects, forged or broke a hidden ref; a folder with many left-out files (the answer for F6 is bounded); a person who reads the question once and trusts it.

## Your machine

A Linux sandbox. The add-on's tests need Python 3.12 or later with SQLite 3.42 or later; the screens' tests need the pinned node and pnpm, then `pnpm install --frozen-lockfile` at the root. Such tools go into your own sandbox, never into the project. Run only the test files of what you change, `ruff`, types and lint; the whole suite runs on Windows afterwards.

## Skills to load

`agent-skills:test-driven-development`, `agent-skills:security-and-hardening` (work on if your machine lacks them)

## Done when

- New tests for 1 to 7, each seen failing first; F1 by many presses with the panel's reading beside it, none of which says "part-way".
- `test_history`, `test_history_back`, `test_history_undo`, `test_history_holds`, `test_history_lock`, `test_history_plants`, `test_history_copies`, `test_session_copies`, `test_team_api`, `test_team_reports`, `test_api`, `test_system` pass but for what fails on the base; the screens' tests under `src/plugins/joybot/shell`, `chat`, `screens` and `history.test.ts` pass.
- `ruff check joybot-engine`, `pnpm run typecheck` and eslint on the changed files give no error; `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- "Report", 30 lines at most: what was built, the two questions, what was run with counts, what was not done or not seen. Push your own branch; never `main`.

## Stop and report if

- the same error or failed check comes a second time
- a ruled fix turns out wrong, or something outside the scope must be touched
- a secret or a permission is needed

## Report

1 January 2027, Opus 5.6, high, Linux. Commit `c76b26391f`. Everything in scope is built; no ruled fix turned out wrong.

**Built**
- **F1:** `GIT_OPTIONAL_LOCKS=0` in `_environment`. `back_to` meets a lock before the first byte, in 384's words. "Part-way" is judged by every file. If another program locks the list after the write, it is waited for (2 s); if it stays, a sentence names what the next Save will miss.
- **F2:** asked again directly before git writes, for both calls. The gap on 5,000 files: 7 git calls and 132 ms before, **0 calls and 0.1 ms now**. The look itself (18 ms) and git's own write (243 ms) stay open, as in a merge.
- **F3:** on the joined code the file stays with its edit; nothing had to change. Three tests (a rule in the folder's own list, in `.gitignore`, the computer's).
- **F4:** `_own_line` (first parent); `saves` says `back`, and the screen offers only there.
- **F5:** `GIT_NO_REPLACE_OBJECTS=1`. Added beside it: `GIT_GRAFT_FILE` set to nothing, because a forged `info/grafts` got round F4.
- **F6:** `look_back` gives `let_in` (five names, those that look like keys first) and `let_in_count`. Files of rules that no save holds (a `.venv` that leaves itself out) are reckoned with, or the question would be false. 50,000 left-out files: 2.4 s, an answer of 233 letters.
- **7:** a broken hidden save is passed over; both sentences are true now; a history with no save answers `history: false`, so the dialog and the Files panel offer the first save. **8:** all written. **9:** `os.name` is gone; the test also counts `_winapi`, so that call is now `system.held_by_another` (one function in `system.py`, which the brief does not name).

**The two questions.** Today's problem: yes. The next change: easier, each rule sits in one function every caller passes. Against it: `history.py` grew by 136 lines; its split is next.

**Ran** (Python 3.14, SQLite 3.55, Node 26.15.1)
- F1, 24 presses, 3,000 files, three panels reading without pause: the base said "part-way" falsely twice and refused 6 Saves; now 0 and 0.
- The twelve files of "Done when": 2,520 passed, 15 skipped, 19 xfailed, 0 failed (on the base two fail, both in `test_system`). Also `unsaved`, `watch`, `own_words`, `copies_found`, `import_cycles`: all passed. `online`: 130 passed, 1 failed (`…declines_says_so`, which fails on the base).
- Screens: 94 files, 1,199 passed. `ruff`, `typecheck`, eslint: no error. Engine diff: empty.
- 24 rules broken on purpose, 24 caught. New tests were seen failing first, but for F3, those of item 8 (they hold what was there), and two written beside their code (a link in place of a file of rules, `held_by_another`).

**Tests changed:** `test_history_plants.py`, git calls: `bring_back` 16 to 17, `undone` 6 to 7, `let_go` 4 to 5, `look_back` 12 to 15, `saves` 5 to 6. Four looks no longer run the Owner's own hooks: 23 xfailed to 19. `Saved.test.tsx` now says `back`; `SplitDialog.test.tsx` and `copies.test.ts` held the two untrue sentences.

**Good to know:** after "Get the latest", saves of the folder that somebody else merged in as the second parent are not offered either (the ruling's own words). `test_history_lock.py` must run alone: it sees every git on the computer.

**Not done or not seen:** Windows (a file held open, `held_by_another`, `GIT_GRAFT_FILE` as `nul`), the real app, the new sentences on a screen. An object file overwritten on the disk itself is not looked for. `VERSION` untouched.

## Verification

1 January 2027, the Boss.

- Report and whole diff read. In scope, with two additions I accept: `info/grafts` is not followed either (it went round F4), and the check for a file held open now stands in `system.py`, where `test_system` wants it. No test loosened; four looks no longer run the computer's own hooks.
- On Windows by hand: git takes `GIT_GRAFT_FILE=nul` and reads the history as before.
- Joined on `joint-191` (`46cec37261b`), no conflict.
- **Not run here:** every test, types, screens, the real app (the computer is held by the whole suite of 190).
- Waits for: review by another model, in one look at the whole of 191 after 390 and 392 are answered.

**On Windows, night of 1 to 2 January 2027, the orchestrator; code `93eade8474b`, and `80b8a804248` for what was mended.** Every file of this work was run alone: `test_history` 129, `_undo` 54, `_back` 52, `_line_ends` 138, `_holds` 48, `_copies` with `copies_found` 190, `_online` 152, `_lock` 28, `_plants` 1,448 (19 xfailed), `share_look` 137, `secretscan` 387, `team_api` 117, `team_reports` 101, `session_copies` 46, `unsaved` 155, `api` 138, `notes` 116, `system` 83: no failure is left. The first run had 16 failures: one was a fault of the app (a copy that holds a folder with its own history could not be thrown away, mended), fifteen were the tests’ own, all mended; the mended tests were run again, not their whole files where the file is long. Types 0, lint 0 errors, 2,765 screen tests, build 0. Merged as `e1572d6a719`, `VERSION` 191. The whole suite over it runs the same night: see [what is built](../../engineering/what-is-built.md).
- **On the real app, 2 January:** the list offers "Bring it back" only on the folder's own line of saves; the question says how many files change. The rest as in 385.
