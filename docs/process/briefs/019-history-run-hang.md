# 019: a slow git call ends on time on Windows (stage 3, a fix)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1. One function, an existing pattern to copy, easy to undo
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), medium effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief. Brief 015 must be merged into it first: `history_online.py` must exist
- **Approach first:** no

## Goal

`history._run` gives git a time limit through `subprocess.run(timeout=…)`. On Windows, when the limit passes, only git itself is stopped. A program git started (a credential helper, ssh, `pack-objects`) keeps the output pipes open, and the call waits on them with no limit. The folder's history then hangs instead of saying "took too long". Brief 015's report found this (`015-get-the-latest-and-share.md`, "Report", "Surprising").

Make `_run` end on time on Windows, the same way `history_online.py` already does.

## Read first

- `joybot-engine/addon/joybot/history.py`, `_run` (near line 95), `_QUICK` and `_SLOW`
- `joybot-engine/addon/joybot/history_online.py`: the function that starts git with `Popen`, kills the whole process tree with `taskkill /T /F` on Windows when the limit passes, and limits the wait after the kill (`_ENDING`)
- Its tests in `joybot-engine/tests/test_history_online.py` that make `taskkill` time out
- `docs/process/briefs/015-get-the-latest-and-share.md`, "Send back 1: report", item 8

## In scope

- `history.py`: `_run` ends the whole process tree when its limit passes, and its wait after the kill has a limit
- One shared helper for both modules, if that is shorter. Then `history_online.py` uses it, with its behaviour unchanged
- New tests in `joybot-engine/tests/test_history.py`
- `joybot-engine/addon/joybot/VERSION`: raise it by one from what `origin/main` holds
- "Report" in this file

## Not in scope

- What `_run` runs, its refusals and their words
- The `_QUICK` and `_SLOW` limits
- Existing tests: add, do not change. Ask first if one must change
- The engine's folders, CI config, lint and type rules

## Constraints

- On every system, a timed-out call still raises "The folder's history took too long to answer. Nothing more was done; try again."
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`

  Other workers run tests on this computer: never run the full `test:ui`.

## Skills to load

`tdd`

## Done when

1. A new test starts a git call whose child keeps the pipes open past the limit. Use a small time limit in the test. Before the fix, `_run` does not return in time; after it, it raises the "took too long" sentence within the limit plus 15 s. On Windows this is the real case: run it there.
2. A new test makes the tree kill itself time out, and the call still ends with the same sentence.
3. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes.
4. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- something outside the scope must be touched
- a secret or a permission is needed

## Report

**Done. Committed.**

Built (test first, red then code):
- `history.py`: new `_ENDING`, `_end_all`, `_start_and_wait` (Popen, whole tree ended on the limit, limited wait after). `_run` uses it and still raises "The folder's history took too long to answer. Nothing more was done; try again."
- `history_online.py`: its own copies removed; `_run_reaching` calls `_history._start_and_wait`; its sentences are unchanged.
- `test_history.py`: two new tests, run on Windows (a helper that keeps the pipes open; the tree kill itself times out). Both failed before the fix. VERSION 61 to 62.

Existing tests changed, with the Owner's condition (only where they spy, no assertion changed), in `test_history.py`:
- `test_git_that_takes_too_long_gets_a_refusal_in_words`: the stand-in now replaces `history._start_and_wait` (was `history.subprocess.run`). Same `match="too long"`.
- `test_git_is_never_run_through_a_shell_and_always_with_a_time_limit`: spies `history.subprocess.Popen` for the command and `shell` checks, and wraps `_start_and_wait` for the limit (`> 0`). The old `kwargs["timeout"]` became the `limit` argument.
- `test_every_call_turns_off_what_could_start_a_program`: spies `Popen` (was `run`). Same assertions.
Why: `_run` no longer calls `subprocess.run`.

Checks run on Windows, 21 Nov 2026: the 2 new tests and the 3 changed ones together, 5 passed; `pytest joybot-engine/tests` 2082 passed, 2 skipped; the engine diff check printed nothing. The suite ran only when no other suite was running.

## Verification

21 November 2026, orchestrator, in the worker's worktree at `3b8077d08d`: add-on tests `2082 passed, 2 skipped`; the engine diff printed nothing. The diff:

- The three changed tests change only what they spy on, as approved. The time-limit assertion moved to the `limit` argument.
- No test was skipped or removed, and no dependency was added.
- `history_online.py`'s sentences are unchanged.

Nothing on screen changes; not seen on the real app. Accepted.
