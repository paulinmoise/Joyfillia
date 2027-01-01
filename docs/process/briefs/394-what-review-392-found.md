# 394: what review 392 found in 388 (what is sent goes where it was asked)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high effort, cloud (why: no Windows needed to build; the computer is held by the whole suite)
- **Base:** `origin/joint-191` (384 to 386, 388 and 391 joined, not merged to `main` yet)
- **Approach first:** no. The fixes are ruled below; where the code shows one to be wrong, stop and say so

## Goal

Between the look and the send nothing in the folder can change where the saves go or make a program run, every folder that could share before still can, and every sentence is true. Today's problem: review 392's points 1 to 4 and 6. The next change: the judgement of the settings is one function, asked at each call that reaches out.

## Read first

- [Review 392](392-review-of-388.md), Report; brief [388](388-no-key-goes-online-unseen.md), Approach, conditions and Report
- `joybot-engine/addon/joybot/`: `history_online.py` (`share`, `_online_folder`, `_refuse_elsewhere`, `_pushed_to`, `_reach`), `history.py` (`one_call`, `_JUDGED`, `_refuse_unsafe_settings`, `UNSAFE_SETTINGS`), `share_look.py`, `secretscan._a_name`; on screen `shell/ShareQuestion.tsx`, `i18n/en/shell.ts` (`shareAsk`)

## In scope: what each becomes

1. **Point 1, the hole.** Directly before the send, after a look and after a yes alike, the folder's settings are judged again from the files (not from what this call judged before), the place is worked out again, and it must be the very address that was asked and looked at: else nothing is sent, in words. Send to that address in a way no setting written after that can turn, if git allows it: say what you chose, what gap is left and how wide it is in milliseconds. Look at "Get the latest" and the ask (`ls-remote`) for the same gap.
2. **Point 2.** A parent that is not on this computer at all does not stop the press: the online copy refuses what it lacks. A hidden one that is here still does. A shallow folder shares as before, with its look; and when the online copy then refuses, the words are true.
3. **Point 3.** "It has been taken out since, but the save still holds it." when the file is still there; today's sentence when the file is gone.
4. **Point 4.** After "and N more" the focus goes to "Do not share", and Escape closes.
5. **Point 6, by this ruling:** a body with no digit is a name only when each part between hyphens is small letters, one capital followed by small letters, or all capitals. Everything else 388's last slice ruled stays. Measure as the review did: 300,000 made-up keys in each form, and the false alarms on this project.
6. **Tests for the rules 392 found unheld,** the address check of a separate push destination first.

## Not in scope

`history_copies.py`, `teams.py`, `undo_all` and the looks in `history.py` (brief 393 changes them now): touch `history.py` only where the judging of the settings needs it, and name the lines. Point 5 of the review (a known issue). The guard. The engine's folders, CI config, "Done when", `VERSION`.

## Constraints

- No answer, error, log or test output holds a key or a part of one; made-up keys are put together in the test.
- git is run only through `history._run`. Plain, true sentences; never the word git. No new layout. No new dependency. The documents name no other product.
- No test is loosened; a changed count in `test_history_plants.py` is named in the Report, old and new.

## Threat note

An Agent that writes the folder's settings while the person waits for the look (`pushInsteadOf`, `insteadOf`, `pushurl`, `pushRemote`, `credential.helper`, `core.sshCommand`, an include, `config.worktree`), or changes them back and forth; one that moves the branch or the online mark meanwhile; a yes given ten minutes later.

## Your machine

A Linux sandbox. The add-on's tests need Python 3.12 or later with SQLite 3.42 or later; the screens' tests need the pinned node and pnpm, then `pnpm install --frozen-lockfile` at the root. Such tools go into your own sandbox, never into the project. Run only the test files of what you change, `ruff`, types and lint; the whole suite runs on Windows afterwards.

## Skills to load

`agent-skills:test-driven-development`, `agent-skills:security-and-hardening` (work on if your machine lacks them)

## Done when

- New tests for 1 to 5, each seen failing first; for 1, one for each setting named in the threat note, written while the look runs and written between the question and the yes: nothing is sent, and no program runs.
- `test_share_look`, `test_secretscan`, `test_history_online`, `test_publish`, `test_history_plants`, `test_api` pass but for what fails on the base; the screens' tests under `shell` and `history.test.ts` pass.
- `ruff check joybot-engine`, `pnpm run typecheck` and eslint on the changed files give no error; `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- "Report", 30 lines at most: what was built, the two questions, what was run with counts, what was not done or not seen. Push your own branch; never `main`.

## Stop and report if

- the same error or failed check comes a second time
- a ruled fix turns out wrong, or something outside the scope must be touched
- a secret or a permission is needed

## Report

- **Built**, commit `b7f1320dbc` on `room/394-what-review-392-found-bqt2`. All five points, and tests for the unheld rules. Nothing ruled turned out wrong.
- **1, the choice.** One function, `_online_folder`, judges the settings and the place anew from the files: at the press, again right before the send (after a look and after a yes), and after the fetch of "Get the latest". Another address or branch by then: nothing goes, in words. git is then handed the settings just judged and never opens the folder's own (`_settled`: `GIT_COMMON_DIR` is an empty place of ours, the settings go in the environment, no address in a file). The send names the remote, which there stands for the judged address alone, so the Owner's own settings count as before.
- **1, the gap left.** For the folder's settings: none, 0 ms. Between the last reading and the start of the send lie 4.8 ms (median of 12, most 5.6); each setting of the threat note, written just then, turned nothing and ran nothing. The ask and the fetch had the same gap and have the same cure. "Get the latest" had one more: a filter written during the fetch ran when the files were written. It is judged again now; what is left there is the few ms every save has.
- **1, what it leans on:** `GIT_CONFIG_COUNT`, git 2.31 or later. An older git should fail to share, not share elsewhere; not run. Our empty place is in the computer's temporary folder, as the empty hooks folder is: a program that can write there is not held.
- **2.** Done. It opened a hole that I closed: a save hidden during the look and back for the send went unseen. Where the saves begin is now read once and used for the ask, the look, the yes and the send. New words: `_NOT_ALL_HERE` (the online copy lacks the older saves too) and `_NOT_ONLINE_YET` ("Get the latest" on a branch not online yet said "could not be reached").
- **3, 4.** Done: a row now carries `still` (the file is there); the focus goes to "Do not share".
- **5.** 300,000 made-up keys in each of 11 forms. Passing before and now: 20 letters and digits 8,930 and 0; 48 of them 67 and 0; `proj-` 48 85 and 0; 20 with `-` and `_` 10,078 and 0; 20 small letters and digits 450 and 450; the other six 0 and 0. This project: 280 `sk-` strings, 198 flagged before and now, none new.
- **6.** Each rule was broken in a copy and a test failed: the 20 Python ones, and on screen the Workspace, the old question cleared and, with that, the fresh question. The `key` by id alone cannot be seen to matter: the old question is always gone first.
- **`history.py`, lines touched:** 50, 295, 303 to 310, 326 (`reaching` is an environment), 450 to 476 (`_settings`, was `_own_settings`), 501 to 512 (the judging gives back what it judged). Nothing else.
- **Counts changed in `test_history_plants.py`, old and new:** `online_status` 5, 4; `share` 16, 10; `get_latest` 11, 7; `review_address` 12, 4.
- **Seen failing first:** 43 of the new look tests and 11 of the online ones on the old code, 7 of the key check's, 2 on screen, 2 for the hole above. The rest guard what already worked, or a rule of point 6.
- **Ran** (Linux, Python 3.14, git 2.56): `test_share_look` 136 passed, 1 failed; `test_history_online` 149 passed, 2 skipped, 1 failed; `test_secretscan` 393 passed, 2 skipped; `test_publish` and `test_api` 224 passed; `test_history_plants` 1,611 passed, 19 xfailed; `test_history`, `_copies`, `_unsaved` 428 passed, 17 skipped; five small files 109 passed. Screens 472 passed. `ruff` passes; types exit 0, its four parts one by one; eslint 0 errors, 3 warnings (`document` in a test); engine diff empty.
- **The two that fail, fail on the base too:** `...finding_6_a_push_the_online_copy_declines...` (a hook without the run permission) and `test_older_saves_hidden_by_a_false_line...`: since 391 git no longer reads that false line, so the key is found and asked about instead. Safe, but the test needs your word; I did not touch it.
- **Old against new:** 11 kinds of folder (partial, single branch, borrowed saves, odd names, 300 branches) answer the same. A share takes 72 ms (73 before), "Get the latest" 30 (29). A partial folder's "Get the latest" stops part-way, before this brief too.
- **The two questions.** Today's problem: solved. The next change: easier, one function judges and one hands over, for every call that reaches out.
- **Changed tests:** two screen fixtures got the new field `still`. `VERSION` not raised (yours).
- **Not done, not seen:** Windows, the real app, a real online service and its sign-in, a git older than 2.56, how the question looks. The two named skills were not loaded.

## Verification

1 January 2027, the orchestrator. Every line of the add-on's and the screen's diff read; in scope, no new dependency, no key, no check loosened. Joined on `joint-191` (`3550f07474f`); `ruff` on the join passes.

- `test_older_saves_hidden_by_a_false_line…` held the rule from before brief 391. git reads no such line now, so nothing is hidden: the key is found and asked about, and nothing is sent. The test says that now (`test_a_false_line_hides_no_older_save_from_the_look`).
- The hook of `…finding_6_a_push_the_online_copy_declines…` got its run permission, so the test also holds on Linux.
- Read for what the new way of calling git could break: the branches stay the folder's own in spite of the empty common place (git's own file store does not go by `GIT_COMMON_DIR`), and a git older than 2.31 finds no such remote and fails.
- **Not run here:** any test of this branch, on Windows or not (the whole suite of 190 holds the computer); the real app; a real online copy. Owed before the merge as VERSION 191, after the review with 391 and 393 (brief 395).

**On Windows, night of 1 to 2 January 2027, the orchestrator; code `93eade8474b`, and `80b8a804248` for what was mended.** Every file of this work was run alone: `test_history` 129, `_undo` 54, `_back` 52, `_line_ends` 138, `_holds` 48, `_copies` with `copies_found` 190, `_online` 152, `_lock` 28, `_plants` 1,448 (19 xfailed), `share_look` 137, `secretscan` 387, `team_api` 117, `team_reports` 101, `session_copies` 46, `unsaved` 155, `api` 138, `notes` 116, `system` 83: no failure is left. The first run had 16 failures: one was a fault of the app (a copy that holds a folder with its own history could not be thrown away, mended), fifteen were the tests’ own, all mended; the mended tests were run again, not their whole files where the file is long. Types 0, lint 0 errors, 2,765 screen tests, build 0. Merged as `e1572d6a719`, `VERSION` 191. The whole suite over it runs the same night: see [what is built](../../engineering/what-is-built.md).
- **On the real app, 2 January:** the online address was changed while the question stood open. "Share anyway" then sent nothing to either place and asked again. An online copy that never answered was given up after two minutes, in words, with no git left running.
- **Seen, small:** the question that comes again does not say why.
