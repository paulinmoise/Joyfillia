# 021: board Tasks run on the plan (a fix from Joyfillia's side)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It changes the folder the plan's sandbox lets a board worker write to
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

Every board Task of an Agent on the plan stops at once on Windows. Brief 020 found why:
- The engine writes the board's folder into the plan program's settings as `sandbox_workspace_write.writable_roots=["<path>"]`, without escaping it (`agent/transports/codex_app_server.py:135`).
- A Windows path's backslashes make the setting unreadable, and the program stops.
- Forward slashes, or escaped backslashes, let it start.

Make board Tasks on the plan run, from Joyfillia's side. The engine is never edited (ledger, 21 November 2026).

## Read first

- `docs/process/briefs/020-plan-tasks-crash.md`, "Report": the evidence, and option 2
- `agent/transports/codex_app_server.py`, lines 110 to 140: where `kanban_root` comes from (`HERMES_KANBAN_DB`, `HERMES_KANBAN_ROOT`, `HERMES_HOME`). Read only.
- The engine's board fence: how a worker's report to the board is checked against its paths. Find it from `HERMES_KANBAN_DB`. Read only.
- `joybot-engine/addon/joybot/__init__.py`, near line 355: where the add-on loads inside a board worker
- `joybot-engine/addon/joybot/plan.py`: Joyfillia's plan feature

## In scope

- `joybot-engine/addon/joybot/`: inside a board worker on Windows, give the engine the board's path in a spelling the plan's program accepts, before it starts that program.
  - Change the spelling only. Never the place: the same folder, and nothing wider.
  - Only for a board worker; Sessions are untouched.
- Tests in `joybot-engine/tests/`
- `joybot-engine/addon/joybot/VERSION`: raised by one from what `origin/main` holds when you merge
- "Approach" and "Report" in this file

## Not in scope

- The engine's folders, and the engine's app
- Existing tests: add, do not change. Ask first if one must change
- CI config, lint and type rules

## Constraints

- **Proof on the real board, not only tests.** One tiny Task for Frank (`keza`, on the plan) must finish: `hermes kanban create "<title>" --assignee keza --tenant probe --body "Finish at once with kanban_complete, summary: done."`. At most 6 such Tasks.
- **Another worker (016c) runs the real app and installs its own add-on.** Install yours (`python joybot-engine/install.py`) only for the proof. Install `origin/main`'s again right after, and say in "Report" when you did both.
- Never read, copy or print the data folder (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). The board's own commands may be used. No token in any output.
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`

## Threat note

- **What could go wrong:** the folder the sandbox lets a worker write to grows, or points somewhere else, through a spelling the program reads differently. A worker could then write outside the board's folder.
- **The opposite risk:** the engine's board fence compares spellings and refuses the worker's own report.
- **The check:**
  - A test shows the path given is the same folder, resolved, as before.
  - On the real board, the Task's own report reaches the board.
  - A worker's write to a file just outside the board's folder is still refused. Show it once on the real board, with a tiny Task that tries.
- The review is done by a different model.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. On the real board, a Task for Frank on the plan finishes with its summary. `hermes kanban show <id>` shows `completed`. The id is named in "Report".
2. On the real board, a Task on the plan that tries to write a file just outside the board's folder is refused. What it said is named in "Report".
3. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes, with the new tests. Run it only when no other full run is going.
4. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the fix cannot be made without editing the engine
- the board fence refuses the new spelling
- a secret or a permission is needed

## Approach

(The worker writes this, and stops until it is approved.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
