# 022: a narrow sandbox for board Tasks on the plan (an investigation, then an approach)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The plan's sandbox, the board's own tool, and the place a worker may write
- **Way of working:** turn-based. Find out, propose; build nothing yet
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief, with 021's branch (`room/021-board-tasks-run-on-the-plan-builder-8iew`, at `af8d0cafae`) to read
- **Approach first:** yes. This job ends with the approach

## Goal

Board Tasks on the plan stay off (ledger, 21 November 2026). Brief 021 found two things on the real board:

1. **The sandbox is too wide.** The engine gives the plan's program the folder that holds the board's file as the one place it may write outside its work (`agent/transports/codex_app_server.py:128-136`). For the default board that is the data folder's root: other Agents' folders, the Brain, and the plan's own sign-in.
2. **A Task cannot report done.** The board's own tool (`kanban_complete`) needs an approval, and Joyfillia's settings for the plan's program say `approval_policy = "never"` (`joybot-engine/addon/joybot/plan.py`, near lines 203 to 207). So every Task's report is refused.

Find a way, from Joyfillia's side and without editing the engine, for board Tasks on the plan to work with a narrow place to write. Propose it.

## What to look at

- **A board of Joyfillia's own.** The engine keeps a named board in its own folder (`<root>/kanban/boards/<slug>/`, `hermes_cli/kanban_db.py` lines 1 to 10). If Joyfillia's Missions ran on such a board, the sandbox's folder would be that board's folder only.
  - What it would take: Joyfillia's board code (`board.py`, `mission_books.py`, `teams.py`, the doors), the dispatcher (does it serve every board?), moving or keeping today's Missions, and the screens.
  - Prove on the real board, from the command line (`hermes kanban --board <slug> ...`), that a Task for Frank (`keza`, on the plan) on a named board gets a sandbox folder of only that board's folder. Use 021's respelling installed, and the watcher 021 used to capture the launch settings.
- **The board's own tool without an approval nobody can give.** Find whether the plan's program can be told, narrowly, that the engine's own tool server needs no approval, or only its board calls, while everything else keeps today's rules. Read the plan program's settings as Joyfillia writes them (`plan.py`), and the engine's launch line. Never weaken the sandbox or the network rule to get there.
- **The one-line engine fix**, for comparison only: what it would change, and whether it narrows anything. It needs the Owner.

## Read first

- `docs/process/briefs/020-plan-tasks-crash.md` and `docs/process/briefs/021-plan-tasks-run.md`, "Report" (on 021's branch)
- `docs/decisions/ledger.md`, the last three rulings of 21 November 2026
- `joybot-engine/addon/joybot/plan.py`, `board.py`, `mission_books.py`

## In scope

- Reading, and probe Tasks on the real board: at most 6, each tiny, on a named board you make for the job (`--board j022`). Archive it when done.
- Installing 021's add-on only for a probe, then `origin/main`'s again. Say in "Report" when you did both.
- "Approach" in this file: the options found, with evidence; the one you recommend; its files, slices, risks and the check; and what it costs if wrong.

## Not in scope

- Any change to code on a branch meant to be merged
- The engine's folders, always
- The data folder: never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). The board's own commands may be used. No token in any output.
- Signing in or out of the plan

## Constraints

- The app runs from the orchestrator's checkout, with the engine's gateway. Do not stop the gateway or start another app.
- Another worker (016c) may run the add-on's full test suite. Run none.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`

## Threat note

The plan's program runs with the Owner's sign-in. Any option must keep:
- the network off for board Tasks;
- writes outside the Task's own folder limited to one board's folder, which holds no sign-in, no other Agent's files and no Brain;
- every other approval rule as today.

A probe that shows a wider folder ends the probe; say so.

## Skills to load

`diagnosing-bugs`, `agent-skills:security-and-hardening`

## Done when

"Approach" holds:
- the sandbox folder captured for a plan Task on a named board, with its Task id;
- whether the board's tool can be allowed narrowly, with evidence;
- one recommended plan, with its files, slices and check.

## Stop and report if

- a probe shows the sandbox wider than one board's folder
- the only way needs the engine changed
- a secret or a permission is needed

## Approach

(The worker writes this.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
