# 011: Joyfillia looks at a folder's hidden history after an Agent's tool call (stage 3, phase 2, third part)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard and Approval
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

Reading an Agent's command before it runs can never catch every way to write a folder's hidden `.git`. An archive extracted into the folder gets past it, and so does a program the Agent wrote itself. So after each tool call an Agent makes in a Workspace, Joyfillia looks at the history itself. If a hook or an unsafe setting has appeared that was not there before, Joyfillia puts it out of action at once and asks the Owner, on the Approvals screen, whether to keep it.

## Read first

- `docs/decisions/ledger.md`, 21 November 2026: the ruling "reading an Agent's command is a tripwire, not the wall"
- `docs/process/briefs/009-review-guard-the-folders-history.md`, "Report", F4: the ways around that this job answers
- `joybot-engine/addon/joybot/guard.py`:
  - `after_tool` (line 712)
  - how hooks are registered (line 783)
  - how a held call becomes a card
- `joybot-engine/addon/joybot/history.py`:
  - `UNSAFE_SETTINGS` (line 57): the settings that make git run a program
  - `_own_settings` (line 146): how they are read safely
- `joybot-engine/addon/joybot/outside.py`: how a card's words are made
- `docs/engineering/stage-3-ground.md`, section 1: copies under `.worktrees/` share the folder's history

## In scope

- A new `joybot-engine/addon/joybot/history_watch.py`
- A call to it from `after_tool` in `guard.py`
- Card words in `outside.py`, if needed
- A door in `dashboard/plugin_api.py`, if the Owner's answer needs one
- Tests in a new `joybot-engine/tests/test_history_watch.py`
- `joybot-engine/addon/joybot/VERSION`: raise it from 55 to 58 (briefs 007 and 010 take 56 and 57)
- "Approach" and "Report" in this file

## Not in scope

- The reading of commands in `folder.py`: brief 007 is changing it.
- `history.py`'s behaviour. Read its list; do not change it. If it must export something, ask first.
- Every screen, beyond what the existing Approvals screen already shows for a card.
- The engine's folders.
- Existing tests: add, do not change.
- CI config, and lint and type rules.

## Constraints

- **What is looked at.** For each Workspace folder the call could have touched (the folder the work runs in):
  - its `.git`, which may be a folder or a file pointing to one
  - any history that a copy under `.worktrees/` points to
  - in each history: files in `hooks/` other than git's own `*.sample` files
  - settings from `UNSAFE_SETTINGS`, in the history's own config and in any file its config includes
- **Speed.** Look at a few files' times and sizes only. Run no git process when nothing has changed.
- **What was there before** is remembered per folder. The first look records it and holds nothing.
- **When something new appears** after an Agent's tool call:
  - Put it out of action at once, in a way that can be undone exactly: rename a hook aside, or move a setting aside with its value kept.
  - Show a card that asks: "An Agent's work added something to this folder's hidden history that would make git run a program", with what it is and where.
  - Keep puts it back and remembers it. Remove deletes it.
- **Where nobody can be asked** (a Task, a schedule, Approvals switched off): it stays out of action, and the Chief of Staff says so once in Needs you.
- **Not held:** Joyfillia's own history module, and the Owner's own changes made outside an Agent's turn.
- **A failure to look** is written to the log in plain words and never blocks the Agent's work. Nothing from the folder is printed whole into the log.
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `. .\activate.ps1`

  Other workers run tests on this computer: run only the add-on's tests, never the full `test:ui`.

## Threat note

What could go wrong:

- An Agent plants any of these, by any means (an archive or a program it wrote included), and the Owner's own terminal git or the engine app later runs it:
  - `hooks/pre-commit`
  - `core.hooksPath`
  - `core.fsmonitor`
  - `core.sshCommand`
  - a filter
  - `include.path`
- The watch misses a copy's history or an included config.
- The watch is slow enough to be felt on every call.
- Undoing "out of action" loses a hook the Owner put there himself.

The tests must show that:

- each planted kind is put aside and gets a card after one tool call
- a hook that was there before is untouched
- Keep restores it byte for byte
- a call with nothing new runs no git process

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_history_watch.py -q -p no:cacheprovider` passes, with a test for each line of the threat note.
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
