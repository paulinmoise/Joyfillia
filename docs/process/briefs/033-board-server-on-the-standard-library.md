# 033: the board's small server starts on the standard library

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The server is the guard's only door for a board Task on the plan
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

A board Task on the plan must not fail to start because Joyfillia's board server is slow. Today `plan_board_server.py` loads the engine's server library and tool layer before it answers; under load it took 26.7 s, and a plan turn has 15 s to start. Brief 026's `plan_session_server.py` answers on the standard library in under 0.4 s. Make the board server start the same way.

## Read first

- `docs/process/known-issues.md`: "the board server slow under load"
- `joybot-engine/addon/joybot/plan_board_server.py` (all of it) and `plan_session_server.py` (the pattern to copy)
- `joybot-engine/tests/test_plan_session_server.py`, `test_plan_board_task.py`, `test_plan_board_path.py`
- `docs/decisions/ledger.md`: the rulings on the small server (21 November) and on 026's server (22 November)
- Read only: `tools/kanban_tools.py` for the two tools' schemas, `agent/transports/hermes_tools_mcp_server.py` for the server's name

## In scope

- `joybot-engine/addon/joybot/plan_board_server.py`
- New tests in `joybot-engine/tests/` (a new file, or new tests added to an existing file; no existing test changed)
- `joybot-engine/addon/joybot/VERSION` raised by one

## Not in scope

The engine's folders. `guard.py` and `plan.py` (the guard's checks stay exactly as they are). Every existing test. The app. Every other file.

## Constraints

- Copy `plan_session_server.py`: the protocol on the standard library; nothing of the engine loaded until a tool is called.
- The server's name and the two tools' names, descriptions and parameters stay what the engine's registry gives today. If they are written into the file, a test compares them with the engine's registry so they cannot drift.
- On a call, keep today's order: Joyfillia's guard first (refused, not loadable or raising: the call is not made, and the same words as now), then the engine's own `handle_function_call`, then `board_call_done`.
- Only `kanban_complete` and `kanban_block` are offered; any other name is refused.
- Nothing printed on stdout except the protocol. No secret in a log or error.
- No new dependency.

## Threat note

A Task's text reaches this server through the Agent's call. If the rewrite offered another tool, skipped the guard on some path, or ran the call when the guard failed, a plan Agent could change the board for another Task or Mission. The tests prove: the guard is asked on every call; a refusal, an import error and a raise each stop the call; an unknown tool is refused; the tool list holds only the two.

## Skills to load

`agent-skills:test-driven-development`

## Done when

1. A test that times the server from start to its answer to `initialize` and `tools/list`, under 2 s, failing on today's file.
2. Tests for each line of the threat note.
3. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes.
4. The engine check prints nothing.
5. **Real app: do not do this step yourself.** Stop after 1 to 4 and report. The orchestrator runs the board Task on the plan on the real app, because another worker is using it now.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Report

(The worker writes this. 30 lines at most.)

- **Built:** three lines
- **Commands run:** each with the last lines of its real output
- **Files changed:**
- **Branch and commit:**
- **Not done:**
- **Surprising:**

## Verification

(The orchestrator writes this: what was run, the result, the date.)
