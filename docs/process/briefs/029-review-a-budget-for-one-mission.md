# 029: security review of 027, a Budget for one Mission

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Budgets and the guard
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 027's code before it reaches `main`. Look for any way a worker, the Boss, an Agent, a Task's text or a screen makes Joyfillia:

- let a worker go on past its Mission's Budget, or raise, remove or reset that Budget
- let anyone but the Owner raise it, or raise it without the Owner's press
- loosen the Company's or an Agent's Budget in any case
- fail open when a Mission's Budget cannot be read
- show a problem line twice, or never, for a worker that failed twice; or retry a worker more than once
- count spend on a key or runs on the plan wrongly, or against the wrong Mission

The work is on the local branch `room/027-a-budget-for-one-mission-builder-opu-p4qi` (report at `8c724cd406`, in the shared repository). Read it with git (`git diff origin/main...<branch>`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/027-a-budget-for-one-mission.md` on that branch: the brief, the threat note, the approach and the report
- `docs/decisions/ledger.md`, 22 November 2026: the ruling on a Mission's Budget
- `budget.py`, `guard.py`, `mission_books.py`, `teams.py`, `dashboard/plugin_api.py` (the new door), the dialog and the Mission page in the plugin

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything. The data folder is never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). No real app, no real board.

## Constraints

Check each of these by name:

- **Where the Budget lives:** `budget.mission:<id>` in the settings table. Can a worker, an Agent's tool or a Task write that key? Can another Mission's key be read for this one?
- **The guard:** before a worker's turn and before each tool call; the order with the Company's and an Agent's checks; a Mission with no Budget (made before).
- **Fail closed:** a Budget that cannot be read; the store that cannot be opened at all. 027 lets a worker through when the store cannot be opened and the guard had not held it before, as the Company's Budget does. Judge whether that is safe here.
- **Counting:** spend on a key per Mission; $0.05 per run on the plan; a run counted twice or not at all; the overrun by one call.
- **The raise door:** the Owner only; its input checked; the amounts allowed; what restarts.
- **Retries and problems:** at most one retry whatever the engine's setting; a stall told from a failure; one line per worker failed twice; the Chief of Staff's fixed words hold no text from a Task or an Agent.
- **The screens:** the dialog's row, the Mission page's question, Needs you; text from Agents shown as text only.
- **Secrets:** none in logs, errors or tests.

Set up first, in PowerShell, from your worktree's root:

1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
2. Put Git's own bash first on the PATH.
3. `. .\activate.ps1`

Run only single test files, never the full suite (026 runs one now).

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
