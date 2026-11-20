# 010: a copy of a folder, and merging it back (stage 3, phase 2, second part)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It runs git on the Owner's folders, and a mistake can lose his work
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

A worker gets its own copy of a Workspace's folder, made inside that folder. A finished copy is merged back into the folder, one at a time. A clash stops the merge and leaves the folder exactly as it was. A copy with unmerged work is never lost except by the Owner's own "Throw this away".

## Read first

- `docs/plan/stage-3-design.md`, items 2 and 4
- `docs/plan/stage-3-plan.md`, "Phase 2"
- `docs/engineering/stage-3-ground.md`:
  - section 1: how the engine makes copies under `.worktrees/` and when it removes them
  - "What this means for the design"
- `joybot-engine/addon/joybot/history.py`, whole. It holds the rules every git call follows here:
  - `_careful`, `_run` and `_refuse_unsafe_settings`
  - `--literal-pathspecs`
  - argument lists, never a shell

  Copy its patterns and do not loosen any of them.
- `docs/process/briefs/006-review-history-of-a-folder.md`, "Report": what the last review found in this module
- `joybot-engine/addon/joybot/dashboard/plugin_api.py`: the doors under `/folders/history/`, and `_folder_of`
- `joybot-engine/tests/test_history.py`: the pattern for tests on a temporary folder

## In scope

- `joybot-engine/addon/joybot/history.py`, or a new `history_copies.py` beside it (your choice; say which in the approach)
- New doors under `/folders/history/copies/...` in `plugin_api.py`
- A new `joybot-engine/tests/test_history_copies.py`
- `joybot-engine/addon/joybot/VERSION`: raise it from 55 to 57 (brief 007 takes 56)
- "Approach" and "Report" in this file

## Not in scope

- Every screen: the dialog and the clash card come in phase 4.
- Mission and board code: a worker's Task is pointed at its copy in phase 4.
- `folder.py`, `guard.py` and `outside.py`: brief 007 is changing them.
- The engine's folders.
- Existing tests: add, do not change. Ask first if one must change.
- CI config, and lint and type rules.

## Constraints

- **Making a copy.** Make it the engine's way: inside the folder under `.worktrees/`, with its own branch, so the hold on the Workspace's folder keeps covering it. Say in the approach how the engine names and cleans its copies. Do not fight its clean-up.
- **When a copy may be made.** Only from a folder with a history and at least one save. If the folder has unsaved changes, refuse with a sentence. Save first only if the caller asked for it.
- **Merging.** Merge one copy at a time, into the folder's current branch.
- **On a clash:**
  - Stop.
  - Put the folder back exactly as it was: its files byte for byte, its index, and `git status` as clean as before.
  - Return the clashing files, with both versions readable for "Show me both".
  - Never leave a half-done merge.
- **Keeping work safe:**
  - A copy with unmerged work survives the add-on being loaded again and the app being closed.
  - "Throw this away" needs an explicit yes in the call and is refused without it.
  - A merged copy is removed, with its branch.
- **Refusals and git calls:**
  - Every refusal is one plain sentence.
  - Every git call follows `history.py`'s careful rules.
  - `_refuse_unsafe_settings` runs on the copy too: a copy has its own `.git` file and shares the folder's settings.
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `. .\activate.ps1`

  Other workers run tests on this computer: run only the add-on's tests, never the full `test:ui`.

## Threat note

What could go wrong:

- A merge stops half-way and leaves the Owner's folder broken.
- A clash is "resolved" by silently taking one side.
- A clean-up deletes a copy's unmerged work.
- A path, branch name or file name that starts with `-` is read as an option.
- A copy is made outside the Workspace's folder.
- A merge runs the settings or hooks of a copy's own `.git`, which it shares with the folder.

The tests must show that none of these happens.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_history_copies.py -q -p no:cacheprovider` passes, with tests that show:
   - two copies that change different files both merge cleanly
   - two copies that change the same lines stop at the second, and after it the folder's `git status --porcelain` and every file's bytes are exactly as before that merge
   - an unmerged copy is still listed after the module is loaded again
   - "throw away" without the yes is refused, and with the yes it removes the copy
   - a merged copy is gone
   - a name starting with `-` is not read as an option
   - each line of the threat note
2. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes: what `main` has, plus yours.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, commits it, and stops until it is approved.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
