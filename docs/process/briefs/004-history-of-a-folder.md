# 004: the history of a folder, at the bottom (stage 3, phase 1)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It runs a program (`git`) on the Owner's folders and can undo his work
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

Stage 3 needs Joyfillia to read and keep the history of a Workspace's folder in plain words: what changed, save, undo all, the list of saves. Build that as one module of the add-on, with its doors, and with tests. No screen in this job.

## Read first

- `docs/plan/stage-3-design.md`, "What stage 3 builds", items 6 and 2
- `docs/plan/stage-3-plan.md`, "Where the code goes" and "Phase 1"
- `docs/engineering/stage-3-ground.md`, sections 1 and 3
- `joybot-engine/addon/joybot/files.py`: the pattern for staying inside a folder (`_inside`, lines 29 to 41) and for its docstrings
- `joybot-engine/addon/joybot/dashboard/plugin_api.py` lines 339 to 410: the pattern for a door that takes a Workspace and works in its folder (`_folder_of`, `_refusals`)
- `joybot-engine/tests/test_files.py` and `test_api.py`: the patterns for tests on a temporary folder and for doors
- `apps/desktop/electron/git-worktree-ops.ts` lines 189 to 215: how the engine's app gives a folder a history (read only, do not call it)

## In scope

- New `joybot-engine/addon/joybot/history.py`
- New doors in `joybot-engine/addon/joybot/dashboard/plugin_api.py`, under `/folders/history/...`
- New `joybot-engine/tests/test_history.py`, and door tests added to `joybot-engine/tests/test_api.py`
- `joybot-engine/addon/joybot/VERSION`: raise it from 53 to 54
- "Approach" and "Report" in this file

## Not in scope

Every other file. No screen. No merge, no copies, no online copy (pull, push, review): those are later briefs. The engine's folders and the engine's app. Existing tests, CI config, lint and type rules.

## Constraints

- Functions, at least: `ensure_history(folder)` (gives a folder with none a history: `git init`, then a first save of what is there, with a line saying Joyfillia made it; returns whether it was made now), `changes(folder)` (each changed, new or removed file since the last save), `save(folder, line)`, `undo_all(folder)` (first keeps what is undone as a hidden save that the list does not show but that can be brought back; then the folder is as at the last save, new files included), `saves(folder, most=50)` (line, time, and whether each is only on this computer or also on the online copy).
- `git` runs through `subprocess.run` with a list of arguments, never `shell=True`, with a time limit, with `--` before every path, and with `-C <folder>`. Every path given from outside goes through the same check as `files._inside`. A name that starts with `-` must never be read as an option.
- The identity of a save: if the folder's git has no name and email, use `-c user.name=Joyfillia -c user.email=` with an empty or local value for that one call; never change the Owner's own git settings, global or of the folder.
- A missing `git` program gives a plain refusal in words, not a crash.
- Nothing is printed or logged that holds the content of a file.
- Plain words in every message a person can see; the glossary's words; no other product named.
- No new dependency.
- Set up first, in PowerShell, from your worktree's root: `. $env:TEMP\joyfillia-worker-env.ps1`, then `. .\activate.ps1`. Never print the first file's contents or write them anywhere. The add-on's tests need no `pnpm install`.

## Threat note

What could go wrong: a path from a screen leads outside the folder; a file name is read as an option of `git`; Undo all loses work the Owner wanted; a save is made under the Owner's own name or changes his git settings. The tests must prove: a path outside is refused; a file named `--output=x` or `-rf` is handled as a file; Undo all can be undone; the folder's and the global git settings are the same before and after.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

From the root, with the tools active:

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_history.py joybot-engine/tests/test_api.py -q -p no:cacheprovider` passes, and `test_history.py` holds a test for each line of the threat note.
2. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes (1,377 passed in the baseline, plus yours).
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
4. `git grep -n "shell=True" -- joybot-engine/addon/joybot/history.py` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, commits it, and stops until it is approved.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
