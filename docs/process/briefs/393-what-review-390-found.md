# 393: what review 390 found in 384 (a lost file, Undo all on Windows, work nobody named)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high effort, cloud (why: no Windows needed to build; the computer is held by the whole suite)
- **Base:** `origin/joint-191` (384 to 386, 388 and 391 joined, not merged to `main` yet)
- **Approach first:** no. The fixes are ruled below; where the code shows one to be wrong, stop and say so

## Goal

Undo all ends clean on every computer, no road is left on which a copy's work is deleted with "all is well", and a merge brings in only what was made in the copy. Today's problem: review 390's K1, K2 and S1 to S5. The next change: each rule stays with the one function that owns it.

## Read first

- [Review 390](390-review-of-384.md), Report; brief [384](384-no-work-is-lost-by-a-merge-or-an-undo.md), Approach and Report; brief [391](391-what-review-389-found.md), Report (`_write_rules`, its `beside`, `_go_to`)
- `joybot-engine/addon/joybot/`: `history.py` (`look`, `at_stake`, `undo_all`, `_everything_now`, `_environment`, `_careful`), `history_holds.py`, `history_copies.py` (`merge_copy`, `_at_stake`, `held`), `copies_found.py`, `teams.py` (`merge_done`, `_take_back`), `dashboard/plugin_api.py` (`_kept_after_merge`); `i18n/en/copies.ts`

## In scope: what each becomes

1. **K1.** Anything but an empty folder at a pointer's place holds something: a file, a link, a folder with anything in it. The copy stays and names it.
2. **K2.** After Undo all the folder's own list agrees with the files on the disk, whatever `core.autocrlf` and `core.eol` say in the folder's, the person's or the computer's settings. Nothing is listed as changed, "Bring them back" gives each file byte for byte as it was, and a new copy can be made. Look whether the same fault sits in every other place that writes files with a private list: `_go_to` (`back_to`, `bring_back`), a merge, "Get the latest", `keep_folders_version`, an archive brought back. Say of each what you found.
3. **S1.** A file of rules that no save holds and that hides itself (a folder that leaves itself out, as a language's environment does) counts as a rule for Undo all: that folder stays. A new file of rules that shows as a change is taken away like any new file, and what only it hides goes into the hidden save, as today. One reading of the rules for Undo all and for `look_back` (391's `_write_rules`).
4. **S2, by this ruling:** a copy that left its branch is merged when every save it would bring in was made in the copy: none is older than the copy itself, and none is already in the branch the folder follows online. Else nothing is merged, and the person reads how many saves are not its own and what to do: ask its Agent to put its work back where the copy began, or throw the copy away. The same for a Session's merge, "Merge what is done" and "Save, merge and close all"; the team's merge stops there and names the worker.
5. **S3.** The team panel's reading never walks a copy: the light look (`look`) says why it was kept. The walk stays before a removal alone.
6. **S4.** Every name in a refusal or an answer that reaches the screen is drawn by `shown.visible`, at the one place where the sentence or the answer is made.
7. **S5.** Both sentences are true in the state they are shown in.
8. **N1.** `teams._take_back` asks `at_stake` before it takes a copy back.
9. **git speaks English to us:** the one place that makes the environment sets the language, since two readers go by git's words.
10. **Tests for the rules 390 found unheld** that can be written on Linux: all but the ones only Windows can show; for `in_the_way`'s case rule hand the fold in.

## Not in scope

`history_online.py`, `share_look.py`, `secretscan.py`, `ShareQuestion.tsx` (brief 394 changes them now). Splitting `history.py` (its own brief, next). The guard. The engine's folders, CI config, "Done when", `VERSION`.

## Constraints

- No look walks the folder on a reading that repeats.
- git is run only through `history._run`. Plain, true sentences; never the word git. No new layout. No new dependency. The documents name no other product.
- No test is loosened; a changed count in `test_history_plants.py` is named in the Report, old and new.

## Threat note

An Agent that runs `git switch -c feature` in its copy, as they often do (its work must still merge without a word), one that switches to the person's own branch or stands on the online copy's; a file with line ends of either kind, mixed ones, and a picture; the three places a line-end setting can stand; a folder that leaves itself out with a link in it that leads out.

## Your machine

A Linux sandbox. The add-on's tests need Python 3.12 or later with SQLite 3.42 or later; the screens' tests need the pinned node and pnpm, then `pnpm install --frozen-lockfile` at the root. Such tools go into your own sandbox, never into the project. Run only the test files of what you change, `ruff`, types and lint; the whole suite runs on Windows afterwards.

## Skills to load

`agent-skills:test-driven-development`, `agent-skills:security-and-hardening` (work on if your machine lacks them)

## Done when

- New tests for 1 to 8, each seen failing first. For 2: with the setting given by the computer, by the person and by the folder, and for each place you looked at.
- `test_history`, `test_history_back`, `test_history_undo`, `test_history_holds`, `test_history_lock`, `test_history_plants`, `test_history_copies`, `test_copies_found`, `test_session_copies`, `test_session_hold`, `test_team_api`, `test_team_reports`, `test_api`, `test_system` pass but for what fails on the base; the screens' tests under `shell`, `chat`, `team` and `history.test.ts` pass.
- `ruff check joybot-engine`, `pnpm run typecheck` and eslint on the changed files give no error; `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- "Report", 30 lines at most: what was built, the two questions, what was run with counts, what was not done or not seen. Push your own branch; never `main`.

## Stop and report if

- the same error or failed check comes a second time
- a ruled fix turns out wrong, or something outside the scope must be touched
- a secret or a permission is needed

## Report

1 January 2027, Opus 5.6, high, Linux. Commit `ee34b3320a`, then `joint-191` with 394 merged in (`c49c80f9e1`; `_run`'s head and the counts' note met, both kept). Items 1 to 9 are built; no ruled fix turned out wrong.

**Built**
- **K1:** `_at_a_pointer` in `history.py`: only an empty folder, or nothing, holds nothing. A file, link or junction there is `Held.instead`: the copy stays and names it, and the panel has one more "Not in your saves" line.
- **K2:** the hidden save keeps each file byte for byte, and the folder's own list forgets the sizes before git writes. **Each place looked at:** the fault was in Undo all and "Bring them back" alone. Going back to an older save, a merge, Get the latest, keeping the folder's version and an archive brought back were right on the base too; they are held by tests now. `core.safecrlf=true` also stopped Undo all; it no longer does.
- **S1:** `_left_in` is the one reading of the rules, for Undo all and `look_back`. **S2:** `copies_found.why_not_merged`, asked by `merge_copy`, so by every door; the list of copies says it before the press; the team's merge stops and names the worker.
- **S3:** `at_a_glance` for the panel, `at_stake` before a removal. **S4:** names drawn where each sentence is made, and on the clash card. **S5:** both sentences. **N1:** `_take_back` asks `copies.held`, which is `at_stake`. **9:** `LC_ALL=C` in `_environment`. **10:** the rules that can be held on Linux are held.

**The two questions.** Today's problem: yes. The next change: easier, each rule sits in one function. Against it: `history.py` grew by 115 lines.

**Ran** (Python 3.14.9, Node 26.15.1)
- The 14 files of "Done when": 2,666 passed, 19 skipped, 19 xfailed, 0 failed. `line_ends`, `online`, `unsaved`, `watch`, `own_words`, `import_cycles`: 553 passed, 13 skipped, 1 failed (`…declines_says_so`, run on the base too: it fails there).
- **Joined with 394:** the same 20 files: 3,239 passed, 32 skipped, 19 xfailed, 0 failed (that one passes now); `share_look` and `secretscan`: 530 passed, 2 skipped. Screens: 65 files, 779 passed. `ruff`, `typecheck`, eslint and the engine diff again: clean.
- Before the join, screens: 65 files, 774 passed. `ruff`, `typecheck`, eslint: no error. Engine diff: empty. The diff read for keys: none.
- Seen failing on the base first: 44 tests for items 1 and 3 to 9, and 36 of the 111 in `test_history_line_ends.py` (computer, person, folder; the other 75 hold the places that were right). The lock tests hold what was there. 29 rules broken on purpose: 26 caught, and the other 3 after a test was added or put right.
- 50,000 files, base to now: undo one file 2.75 to 2.90 s, bring it back 0.94 to 1.19 s; undo 20,000 new files 7.15 to 7.40 s. The panel's look: about 0.2 s.

**Tests changed:** `test_history_plants.py`, git calls: `undo_all` 21 to 25, `bring_back` 17 to 20; public calls 41 to 44. `test_history_holds.py`, `test_team_api.py` and `TeamPanes.test.tsx` held S5's untrue sentences.

**Limits**
- S2 goes by the two signs ruled. A save made on the person's other branch after the copy was made, and not online, is not told apart. A copy on its own branch that merged another line in is not asked.
- Hidden saves made before this one come back by the folder's line-end settings, as before. So may new ones with a git older than 2.42 and a `.gitattributes` (by reading, not run).
- A file under an explicit `text` rule, saved with Windows line ends, may stay listed after Undo all until a Save (by reading, not run).
- "A file is open…" of Get the latest (`history_online.py`, not in scope) does not draw its name.

**Not done or not seen:** Windows, the real app, the new sentences on a screen. `VERSION` untouched.

## Verification

1 January 2027, the orchestrator. Every line of the add-on's and the screens' diff read, and every test line that went away: those are the counts of git's calls and S5's untrue sentences, as the Report says. In scope, no new dependency, no key, no check loosened. Joined on `joint-191` (`c3ab45cedb8`, with 394). `ruff` on the join passes; the engine diff is empty.

- **The gap in S2 that the builder names is accepted for now:** a save the person makes on another branch of theirs after the copy was made, with that branch in the copy too and not online, counts as the copy's own. git keeps no sign that tells them apart. In known issues with the merge of 191.
- **Not run here:** any test of this branch, on Windows or not (the whole suite of 190 holds the computer). The line-end faults were found because this computer has `core.autocrlf=true`, so `test_history_line_ends.py` and `test_history_undo.py` on Windows decide K2. The real app is owed too. All before the merge as VERSION 191, after review 395.

**On Windows, night of 1 to 2 January 2027, the orchestrator; code `93eade8474b`, and `80b8a804248` for what was mended.** Every file of this work was run alone: `test_history` 129, `_undo` 54, `_back` 52, `_line_ends` 138, `_holds` 48, `_copies` with `copies_found` 190, `_online` 152, `_lock` 28, `_plants` 1,448 (19 xfailed), `share_look` 137, `secretscan` 387, `team_api` 117, `team_reports` 101, `session_copies` 46, `unsaved` 155, `api` 138, `notes` 116, `system` 83: no failure is left. The first run had 16 failures: one was a fault of the app (a copy that holds a folder with its own history could not be thrown away, mended), fifteen were the tests’ own, all mended; the mended tests were run again, not their whole files where the file is long. Types 0, lint 0 errors, 2,765 screen tests, build 0. Merged as `e1572d6a719`, `VERSION` 191. The whole suite over it runs the same night: see [what is built](../../engineering/what-is-built.md).
- **On the real app, 2 January:** with this computer's own git setting for line ends, "Undo all" and "Bring them back" gave every byte back. A copy's merge says what keeps the copy.
- **Not run on the real app:** the list of copies naming what stops a merge before the press.
