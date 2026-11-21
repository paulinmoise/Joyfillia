# 024: security review of 023, board Tasks on the plan on Joyfillia's own board

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It sets how the plan's program is started for a board Task, what it may write, and which tools it may use without asking
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 023's code before it reaches `main`. Look for any way an Agent, a Task's text, a board, a folder name or a file makes Joyfillia:

- start the plan's program for a board Task with a wider writable folder than Joyfillia's board's folder, or with the network on
- let a plan Task write into another Task's folder, or outside its own folder and the board's
- let any tool but `kanban_complete` and `kanban_block` through without asking on a board Task, or let either of them skip Joyfillia's guard (stopped Mission, reached Budget, read-only Agent)
- change what a Session on the plan gets
- run a command through the starter `plans/plan.cmd`: an argument cmd.exe reads wrongly, a path off the allow-list, a starter changed on disk
- lose, hide or move a Mission made before, on the first board

The work is on the branch `room/023-plan-tasks-on-joyfillia-s-own-board-np28` (pushed). Read it with git (`git fetch`, `git diff origin/main...<branch>`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/023-plan-tasks-on-joyfillias-own-board.md`: the brief, the threat note, both send-backs, the approaches and the reports
- `docs/process/briefs/022-a-narrow-sandbox-for-plan-tasks.md`, "Approach"
- `docs/decisions/ledger.md`, 21 November 2026: the last four rulings
- In the add-on: `plan.py` (the starter and the flag), `plan_board_server.py`, `guard.py` (the starter check and the narrow-board check), `board.py`, `__init__.py`, `dashboard/plugin_api.py` (the doors that set `codex_bin`)
- Read only, never edit: `agent/transports/codex_app_server.py` lines 110 to 140, and `agent/delegation_context.py` lines 120 to 160

## In scope

"Report" in this file. Temporary folders outside the repository for trials, for example a starter written in a temporary folder and started the way the engine starts it (`subprocess.Popen([starter, "app-server", *args])`).

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything; report it. The data folder is never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). No real board Task, no real app.

## Constraints

Check each of these by name:

- **The starter:** every character on the allow-list and every one off it; an argument with quotes and `&`; `%NAME%`; an empty argument; a path with spaces; a starter whose text changed; the reads-only starter left as on `main`; what happens when the flag is set outside a board worker, or not set inside one.
- **The flag:** can an Agent, a Task's text or a Session set `JOYFILLIA_BOARD_TASK` or reach the board launch's settings?
- **The small server:** exactly the two tools offered; each call goes through `handle_function_call` and so through Joyfillia's guard; a Task completing another Task's card.
- **The sandbox:** the writable folder on the launch line equals Joyfillia's board's folder; the narrow-board check refuses the first board and any board elsewhere; Task folders are outside the board's folder and cannot reach each other.
- **Sessions:** a plan Session's settings equal `main`'s.
- **Old Missions:** read, stopped, released and sent back on the first board; a Mission never moves between boards.
- **The doors:** each one that sets `codex_bin` checks its Agent and input; writing the starter fails closed.
- **Secrets:** the starter, the logs and the Report hold no key or token; a test that keeps the environment.

Set up first, in PowerShell, from your worktree's root:

1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
2. Put Git's own bash first on the PATH.
3. `. .\activate.ps1`

Run only single test files, never the full suite or `test:ui`.

## Skills to load

`agent-skills:security-and-hardening`

## Done when

A finding list in "Report", most serious first. Each finding gives:

- where it is (file and line)
- what goes wrong
- how it was shown (a trial that was run, or a reading, said which)
- how sure you are

Then a table with one row per heading in "Constraints", saying what was found or "none found". Then a one-line verdict: block, should-fix, or pass.

## Stop and report if

- the same error or failed check comes a second time
- something outside the scope must be touched
- a secret or a permission is needed

## Report

(The worker writes this.)

## Verification

(The orchestrator writes this.)
