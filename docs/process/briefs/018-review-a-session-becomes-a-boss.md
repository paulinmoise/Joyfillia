# 018: security review of 016, a Session becomes a Boss

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It changes the guard's hold on a folder, runs workers in copies and merges into the Owner's folder
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 016's code before it reaches `main`. Look for any way that a worker, the Boss, a screen or a folder's content makes Joyfillia:

- let a worker write the real folder, another worker's copy, or outside the Workspace without a card
- start workers without the Owner's press
- merge an unfinished copy, or go on past a clash
- throw away a copy with work without the Owner's yes
- let "Keep the folder's version" write anything but the clashing files of that worker's copy
- weaken the guard for work that is not in a copy

The work is on the local branch `room/016-a-session-becomes-a-boss-builder-opu-vcgn`, with the report at `e81e01c687`. Read it with git (`git show`, `git diff origin/main...e81e01c687`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/016-a-session-becomes-a-boss.md`: the brief, its threat note, its approach and its report
- `docs/decisions/ledger.md`, 21 November 2026: the rulings on phase 4
- The guard's change: how a worker in a copy is held to its copy (`folder.py`, `guard.py`, or wherever the report says)
- `joybot-engine/addon/joybot/history_copies.py`: `keep_folders_version`, and the merge step it shares with `merge_copy`
- `board.py` and the new Mission and team doors in `dashboard/plugin_api.py`
- The plugin's `team/` folder, the proposal reader (`proposal.ts`), and the dialog

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything; report it.

## Constraints

Check each of these by name:

- **The hold on a worker:**
  - a worker's file tool or terminal command aimed at the folder, at another copy, or at `..`
  - an absolute path
  - a link or junction inside its copy
  - `git -C` and `GIT_DIR`
  - whether work outside any copy, an ordinary Session, is held exactly as before
- **Starting:**
  - can an Agent's proposal block, or a crafted reply, start workers, set their program or effort, or pick their copies' names without the Owner's press?
  - is the dialog's text from the Agent shown as text only?
- **Copies:**
  - names from the Mission and the worker: collisions, `-`, `..`, reserved names
  - a copy made outside the Workspace's folder
- **Merge what is done:**
  - an unfinished worker
  - a clash
  - a worker that finishes during the merge
  - two presses at once
- **Keep the folder's version:**
  - files not named by the clash
  - paths through links
  - a clash that changed after the card was shown
- **Throw this away:** without the yes, on a worker still running or waiting to start, on another team's copy.
- **The history check:** whether a worker's copy raises cards by itself, and whether a merge does.
- **The doors:** each one checks the Workspace, the Mission, the worker and its own input.
- **The store migration:** a store upgraded from every earlier version opens cleanly.

Set up first, in PowerShell, from your worktree's root:

1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print the first file's contents.
2. Put Git's own bash first on the PATH if `bash` resolves to WSL.
3. `. .\activate.ps1`

Another worker runs tests on this computer: run only single test files, never the full suite or `test:ui`.

## Skills to load

`agent-skills:security-and-hardening`

## Done when

A finding list in "Report", most serious first. Each finding gives:

- where it is (file and line)
- what goes wrong
- how it was shown (a trial that was run, or a reading, said which)
- how sure you are

Then a table with one row per heading in "Constraints", saying what was found or "none found".

## Stop and report if

- the same error or failed check comes a second time
- something outside the scope must be touched
- a secret or a permission is needed

## Report

(Copied by the orchestrator from the reviewer's final message.)

## Verification

(The orchestrator writes this.)
