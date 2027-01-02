# 407: only the Agent at work on a Task writes in its folder

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: a rule of the guard that every command passes. A review by another model before the merge; the whole add-on suite with it
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high, local, own worktree (406's builder, who wrote the approach)
- **Base:** `origin/main` after 406 is merged
- **Approach first:** approved already: slice 3 of [406](406-a-missions-task-can-write-its-files.md), "Who may write" and sentence 3. Write under "Approach" only what 406's building changed in it, five lines

## Goal

What one Task handed over cannot be changed by another Agent before the person reads it. Since 406 a Mission's files stand in `<home>/Joyfillia/Missions`, and every Agent on a key can write there.

## In scope

1. `own_places.workspace_verdict` (or the module that owns the question after you looked): `Missions` is one more place that an Agent reads and copies from, and changes only in the folder recorded for the Task it is at work on (`mission_books.task_folder`). In conversations too, and after "Accepted". The words: "JoyBot: {path} belongs to a Mission's Task, and only the Agent at work on that Task changes it. Read it if you need it, and write in your own folder."
2. The Owner's own word goes before it, if a way for it exists today for a Workspace an Agent is no Member of; no new way is made.
3. A file handed over by its Git Bash path (`/c/Users/…/report.md`) is found like its Windows path (`board._file_named`; review 408, N6), through the reader of such paths that the add-on already has. Nothing outside the Company's folders is offered by it.
4. From review 408 (N7): a program at Low can turn an emptied Task folder into a junction to another Task's folder, and a write then lands there. The recorded folder is not written through once it is a link, on a key too, and the person is told in words instead of a Task that never starts. And a test that holds each of the four rules 408 broke without a test noticing (`MOST_ROUNDS`; the early stop in `_new_mission_folder`; the recorded folder's link check; a relative name that leads out in `_file_named`).

## Not in scope

What a program at Low writes inside another Task's folder (the label is the same for all: it stays in known issues). The engine's folders. Sends (357), skills (400). `VERSION`.

## Constraints

- Tests first, seen red. Each refusal by every road: `write_file`, `patch`, a command (`>`, `cp`, `mv`, `rm`, `sed -i`, `git -C`), a climb, a short name, a link, another Mission's folder, the folder of a Mission itself.
- **No new question and no new refusal for a Task standing in its own folder, nor for an Agent reading there.** New rows in `test_guard_ordinary_work.py` and `test_handed_ordinary.py`, run from a Task's folder; what they gave before and after.
- Judge a line at the hook, never run it. Never start the app. One test run at a time on this computer: ask before each long one.

## Skills to load

`mattpocock-skills:tdd`, `agent-skills:security-and-hardening`

## Done when

- The tests above pass; the files in `tests/guard_files.txt`, `test_task_folder*.py`, `test_board*.py`, `test_plan_board_task.py` pass; `ruff` 0; the engine's `git diff --stat v0.23.1` prints nothing.
- On the real app, by the orchestrator: an Agent asked in a Session to change a finished Mission's report says it may not, and reads it.

## Stop and report if

- the same error or failed check comes a second time
- a line that goes today for a Task in its own folder would ask or be refused

## Approach

## Report

(30 lines at most.)

## Verification
