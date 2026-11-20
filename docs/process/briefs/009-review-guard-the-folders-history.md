# 009: security review of 007, the guard on a folder's hidden history

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You review; you change no code.

- **Tier:** 3. The guard and Approval
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. The work was built by Opus 5.5
- **Base:** your worktree starts at `origin/main`; fetch nothing. The work is on the local branch `room/007-guard-the-folder-s-history-builder-o-6uyg`, commits `4ff9d83555` and `d3916561a7`, against `60f4c9b635`
- **Approach first:** no

## Goal

Find what is wrong in brief 007's code before it reaches `main`: any way an Agent can still change a Workspace folder's hidden `.git` (its settings, hooks, or a copy's `.git` file) without the Owner's Approval, by a file tool or a terminal command the guard reads; and anything ordinary that is now wrongly held.

## Read first

- `docs/process/briefs/007-guard-the-folders-history.md`: the brief, its threat note, its approach and its report (its list of known gaps)
- `docs/process/briefs/006-review-history-of-a-folder.md`, "Report": why this rule exists
- The diff: `git diff 60f4c9b635 d3916561a7 -- joybot-engine`
- `joybot-engine/addon/joybot/folder.py`, whole, and how `guard.py` calls it (`_outside_workspace`, from line 538)
- `joybot-engine/tests/test_folder_history.py`

## In scope

Reading, and running the code and its tests on temporary folders you make. You are read-only: you commit nothing. Your report is your final message; the orchestrator copies it under "Report".

## Not in scope

Every file. No fix: describe each finding with file, line, what goes wrong, and how it could be shown. Never run anything on a folder you did not make for the review.

## Constraints

Check by name: spellings of `.git` on Windows (capitals, trailing dots and spaces, short names, alternate data streams, `\?\` paths, forward and back slashes), `..` and links and junctions, a `.git` that is a file, a command run through another program (`cmd /c`, `powershell -c`, `bash -c`, `pwsh -Command`) and whether the existing folder rule unwraps these, `git -C`, `git --git-dir`, `GIT_DIR=`, `git config` in every writing form and `--file`, `git clone/init --template/--config`, `git submodule`, redirection forms (`>`, `>>`, `2>`, `Out-File`, `Set-Content`, `Add-Content`, `tee`), copy and move programs, archive tools that extract (`tar -x`, `Expand-Archive`), the card's words, and what happens where nobody can be asked. Also: ordinary work that is now wrongly held (`.gitignore`, `.github/`, reading `.git`, `git commit`, `git status`).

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

(Copied by the orchestrator from the reviewer's final message.)

## Verification

(The orchestrator writes this.)
