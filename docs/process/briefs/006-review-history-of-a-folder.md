# 006: security review of 004, the history of a folder

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You review; you change no code.

- **Tier:** 3. The code runs a program on the Owner's folders and can undo his work
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. The work was built by Opus 5.5
- **Base:** your worktree starts at `origin/main`; fetch nothing. The work is on the local branch `room/004-history-of-a-folder-builder-opus-hig-d4wu`, commits `a2612ced92` and `64123a82e5`, against `origin/main` at `269123e5a2`
- **Approach first:** no

## Goal

Find what is wrong in brief 004's code before it reaches `main`: anything that lets a screen, an Agent or a folder's content make Joyfillia read, change or lose files outside a Workspace's folder, lose the Owner's work, run something it should not, or write his git settings.

## Read first

- `docs/process/briefs/004-history-of-a-folder.md`: the brief, its threat note, its approach and its report
- The diff: `git diff 269123e5a2 64123a82e5 -- joybot-engine`
- `joybot-engine/addon/joybot/history.py`, whole
- The doors under `/folders/history/` in `joybot-engine/addon/joybot/dashboard/plugin_api.py`, and `_folder_of` and `_refusals` in the same file
- `joybot-engine/tests/test_history.py`

## In scope

Reading, and running the code and its tests on temporary folders you make. You are read-only: you commit nothing. Your report is your final message; the orchestrator copies it under "Report".

## Not in scope

Every file. No fix: describe each finding with file, line, what goes wrong, and how it could be shown. Never run anything on a folder you did not make for the review.

## Constraints

Check by name: argument injection into `git` (a name or line beginning with `-`, a ref, an id), path traversal and links (a Workspace folder that is a link, a file inside that is a link to outside, a `.git` file pointing elsewhere), a folder inside a larger history, hooks and settings inside the folder's own `.git` that `git` would run or obey (`core.hooksPath`, `core.fsmonitor`, filters, `commit` hooks), what Undo all can lose (ignored files, files in use, a failed step half-way), the bring-back id, time limits, what reaches a message or a log, and the identity used for a save.

Set up first, in PowerShell, from your worktree's root: `. $env:TEMP\joyfillia-worker-env.ps1`, then `. .\activate.ps1`. Never print the first file's contents. The add-on's tests need no `pnpm install`. Another worker runs tests on this computer: run only `test_history.py` and your own trials.

## Skills to load

`security-review`

## Done when

"Report" lists every finding with a severity (must fix before `main`, should fix, note), file and line, and a way to show it; or says plainly that none was found for a heading of "Constraints", heading by heading.

## Stop and report if

- the same error comes a second time
- something outside the scope must be touched
- a secret or a permission is needed

## Report

(The worker writes this. 40 lines at most.)

## Verification

(The orchestrator writes this.)
