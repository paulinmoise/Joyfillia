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

## Verification
