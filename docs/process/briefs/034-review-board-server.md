# 034: security review of 033, the board server on the standard library

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The server is the guard's only door for a board Task on the plan
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 033's code before it reaches `main`: any way a plan Agent, a Task's text or a malformed message makes the board server call a tool other than `kanban_complete` or `kanban_block`, skip Joyfillia's guard, run a call the guard refused or could not check, write anything but the protocol on its standard output, or fail to start within the plan's 15 seconds.

The work is on the local branch `room/033-board-server-on-the-standard-library-xqb4` (commit `b0af1f192d`, in the shared repository). Read it with git (`git diff origin/main...<branch>`, `git show`). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/033-board-server-on-the-standard-library.md` and its Report (in the thread's message; the brief on the branch may not hold it)
- `joybot-engine/addon/joybot/plan_board_server.py` on main and on the branch; `plan_session_server.py` (the pattern)
- `joybot-engine/tests/test_plan_board_server.py` on the branch
- `docs/decisions/ledger.md`: the rulings on the small server (21 November) and 026's server (22 November)
- Read only: how the plan's program calls an MCP tool and how long it waits for a call (to judge the first call's cost: the engine's tool layer loads then)

## In scope

"Report" in this file only.

## Not in scope

Every other file. Do not fix anything. **Run no tests**: another worker's full suite is running on this computer. Reading only. The data folder is never read (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). No real app.

## Constraints

Check each by name: the tool list; an unknown or non-string name; arguments that are not an object; extra arguments; the guard's three failures (refuses, cannot load, raises); `board_call_done` failing; a result that is not a string; standard output (the `_wire` copy, a library or child that prints); a malformed line, a notification, a batch; the first call's load time against the plan's call timeout; that the written-out words match the engine's registry and the test that guards them; `build()` kept for one old test.

## Skills to load

`agent-skills:security-and-hardening`

## Done when

A finding list in "Report", most serious first, each with file and line, what goes wrong, how it was shown (reading), and how sure. Then a table with one row per name in "Constraints". Then a one-line verdict: block, should-fix, or pass.

## Stop and report if

- something outside the scope must be touched
- a secret or a permission is needed

## Report

(The worker writes this. 40 lines at most.)

## Verification

(The orchestrator writes this.)
