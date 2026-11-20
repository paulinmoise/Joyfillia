# 013: security review of 010, a copy of a folder and merging it back

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It runs git on the Owner's folders and can throw work away
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 010's code before it reaches `main`. Look for any way that a screen, an Agent or a folder's content makes Joyfillia:

- lose or corrupt the Owner's work in the folder or in a copy
- leave a half-done merge
- take one side of a clash silently
- run a program a folder names
- read or change files outside the Workspace's folder

The work is on the local branch `room/010-copies-and-merge-builder-opus-high-4j7r`, with the report at `357c0c8adc`. Read it with git (`git show`, `git diff origin/main...357c0c8adc`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/010-copies-and-merge.md`: the brief, its threat note, its approach and its report
- `docs/process/briefs/006-review-history-of-a-folder.md`, "Report": what the review of the history module found
- `joybot-engine/addon/joybot/history_copies.py`, whole
- `joybot-engine/addon/joybot/history.py`: the careful runner it uses
- The doors under `/folders/history/copies/` in `dashboard/plugin_api.py`
- `docs/engineering/stage-3-ground.md`, section 1: the engine's copies and its clean-up

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything; report it.

## Constraints

Check each of these by name:

- **A merge that stops half-way:** a crash, a timeout, a file locked by another program, a disk-full error. Is the folder always left as it was?
- **Clashes:**
  - `.gitattributes` merge drivers (`merge=union`, a named driver) and filters
  - line endings (`core.autocrlf`, `text=auto`)
  - binary files
  - a rename on one side and a change on the other
  - a delete on one side and a change on the other
  - a file that differs only in capitals, on Windows
  - a submodule
- **What a merge may write into:**
  - ignored files (`.env`)
  - untracked files
  - a symlink or junction in the folder or in a copy
  - a path that leads out of the folder
- **Names that could be read as something else:** names, branch names and file names that start with `-`, contain `..`, or contain `:`; Windows reserved names (`con`, `nul`).
- **The copies themselves:**
  - a copy whose `.git` file points elsewhere
  - a copy made, listed or merged from outside the Workspace's folder
  - the engine's clean-up and Joyfillia's lock
  - two merges at once
- **Throwing away:** whether it can be called without the yes, or steered at another copy or another folder.
- **Settings and hooks:** settings or hooks in the folder's `.git` or a copy's run by any call.
- **The doors:** whether each one checks the Workspace, the copy's name and its own input.
- **Ordinary work refused by mistake:** a folder with per-copy settings (the report's note on `history.py`).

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
