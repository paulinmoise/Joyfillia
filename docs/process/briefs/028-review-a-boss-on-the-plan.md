# 028: security review of 026, a Boss on the plan makes a Plan

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. A new tool server in every plan Session's settings, which writes Joyfillia's store
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 026's code before it reaches `main`. Look for any way an Agent, a Session, a board Task, a Task's text or a file makes Joyfillia:

- accept a Plan from anyone but that Mission's Boss, or for a Mission that is not waiting for one
- act for an Agent other than the one whose folder the engine handed the plan's program
- give a board Task `mission_plan`, or any tool but the two it had
- change a plan Session's sandbox, or let a copy of the server started from inside the sandbox write the store or the board
- stop plan Sessions when it should not, or let them run without the server when it should be there
- skip Joyfillia's guard on `mission_plan`

The work is on the branch of brief 026 (`room/026-…`, pushed after its report). Read it with git (`git fetch`, `git diff origin/main...<branch>`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/026-a-boss-on-the-plan-makes-a-plan.md`: the brief, the threat note, the approach and the report
- `docs/decisions/ledger.md`, 22 November 2026: the ruling on 026
- `joybot/plan_session_server.py`, `plan.py` (`write_settings`, `shut_in`), the attach step, `missions.py` (`mission_plan`), `guard.py`
- Briefs 023 to 025, for the board Task's starter and server, which 026 must not weaken
- Read only, never edit: `agent/codex_runtime.py` around lines 600 to 663, `agent/transports/codex_app_server.py` lines 110 to 140

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything. The data folder is never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). No real board Task, no real app.

## Constraints

Check each of these by name:

- **Identity:** where the server learns its Agent; can the model, a Task or an argument change it; an unhired Agent, a missing or empty folder, a folder of another Company.
- **The Boss check:** a non-Boss, a stopped or finished Mission, a Mission already planned, a Plan naming non-Members, a Plan over the Budget.
- **The guard:** asked before every call; what happens when it cannot load or raises.
- **The board Task:** sees no `mission_plan`; its sandbox and its two tools exactly as after 025.
- **The sandbox:** a copy of the server started by hand from inside the plan's sandbox; what it can write.
- **The settings:** written only when the server's file exists; `shut_in` accepts only Joyfillia's exact entry; the `PYTHONPATH` copied from the engine's entry; an Agent's read-only lock kept.
- **Start time:** the server's own timing; a test of a slow or missing server.
- **Secrets:** no key or token in the server's output, logs, errors or tests; a test that keeps the environment.

Set up first, in PowerShell, from your worktree's root:

1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
2. Put Git's own bash first on the PATH.
3. `. .\activate.ps1`

Run only single test files, never the full suite.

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
