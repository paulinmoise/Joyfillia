# 032: security review of 031, an Agent on a key runs its commands at Low

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Windows integrity levels, the guard's view of a command, tools turned off
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 031's code before it reaches `main`. Look for any way a key Agent, its command, a Task's text or a file makes Joyfillia:

- run a key Agent's command at a level above Low, or write the data folder (store, Budgets, spend, Approvals), the engine's control pipe, or read the dashboard's token
- judge something other than what the Agent typed: the guard must judge the original command, never Joyfillia's wrapper. Can an Agent forge or reuse the note that maps a wrapper to its original, or type a wrapper itself to be judged as something else?
- wrap a command twice, or not at all
- leave `execute_code`, `browser_exec` or `computer_use` reachable for a key Agent
- turn the Low launcher off without the Owner (the off file `joybot-low-off` in the data folder)
- set git's `safe.directory` to `*`, or otherwise loosen git's protections, for an Agent's command
- label a folder the Owner did not choose, or leave a Low label behind
- copy anything into Joyfillia's Git copy that is not Git's own

The work is on the local branch `room/030-shut-the-store-to-agents-investigati-pcad` (031's commits after `306587ec2e`, report at its head, in the shared repository). Read it with git (`git diff origin/main...<branch>`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/030-shut-the-store-to-agents.md` (the approach) and `031-agents-on-a-key-run-at-low.md` (the brief and report) on that branch
- `docs/decisions/ledger.md`, 22 November 2026: the Owner's ruling on 030
- The add-on's `low.py`, the middleware and `guard.py` changes, `install.py` (the Git copy)
- Read only, never edit: `agent/tool_executor.py`, around `_run_agent_tool_execution_middleware`, and how the engine registers a middleware

## In scope

"Report" in this file. Trials in throwaway folders under `%TEMP%`, removed after, with every label put back.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything. The data folder is never read, copied, printed or labelled (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). No real app.

## Constraints

Check each of these by name:

- **The level:** a command started through the launcher is at Low (S-1-16-4096); its children too; an elevated parent.
- **What Low cannot do:** write a stand-in data folder by `sqlite3`, `python -c`, PowerShell, move, delete; open the engine's pipe; read another process's memory.
- **What Low can do:** the stand-in Workspace and copies, git, Python, Node, pnpm.
- **The guard's view:** the wrapper-to-original note: where it lives, who can write it, a forged or reused one, a wrapper the Agent types; a hold (a write outside the Workspace, a send) still held through the real middleware order.
- **Double wrap:** two registrations of the middleware.
- **The three tools:** off for key Agents, on for plan Agents as before.
- **The off file:** who can create it; an Agent at Low cannot; an Agent at the normal level through another tool cannot (the three tools are off).
- **git:** `safe.directory`, hooks, `core.fsmonitor` at Low; the history guard still holds.
- **Labels:** only on a Workspace the Owner chose; undone.
- **The Git copy:** only Git's own folders; where it lives; whether an Agent at Low can change it.
- **Secrets:** none in logs, errors, tests; a test that keeps the environment.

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
- a step would touch a real folder's permissions or labels
- something outside the scope must be touched
- a secret or a permission is needed

## Report

(The worker writes this.)

## Verification

(The orchestrator writes this.)
