# 406: a Mission's Task can write its files

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: a place the guard lets Agents write, a Low label, and where files of a Mission live. A review by another model before the merge; the whole add-on suite after it
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high, local, own worktree (Windows paths and labels)
- **Base:** `origin/main` (add-on `VERSION` 193)
- **Approach first:** **yes.** Write it under "Approach" in this file (one page), push, and stop. No code before the orchestrator's word

## Goal

A person gives a Mission from Home; its Agents write a report; the person can open it. Today no Agent on a key can write one file in a Mission's Task.

## What was seen (the real app, 2 January 2027, free model, test data)

Mission 5, "Research the idea of … deliver a market and competitor report in report/market-report.md and a one-page plan …". Con researched for twelve minutes, then `write_file` into its Task's own folder (`<data folder>/kanban/joyfillia-tasks/mission-5-3b1c40923294ddb9/report/market-report.md`) was refused twice: "JoyBot: that is Joyfillia's own settings or plugins, and no Agent reads, changes, moves or removes it". The same by a command. Con saved it in its scratch folder, gave the Task back ("asked for help"), and the Mission can only be stopped.

## What the orchestrator found (by reading; check it)

1. `own_places.py` names what an Agent may write in the data folder: `H/cache/scratch/`, `D/kanban/workspaces/<Task>/`, `D/kanban/boards/<board>/workspaces/<Task>/` (`_agents`). The folder the add-on itself makes for a Mission's Task, `D/kanban/joyfillia-tasks/<folder>/` (`board._task_folder`, brief 023, 21 November), is not among them: it fell under `OWN` when brief 183 turned the list round (24 November, `036a93b2e6d`).
2. Opening it there is not enough: an Agent's commands start at Low, and nothing in the data folder has Low's label (`low.py`, top; `_may_label` refuses there on purpose), so `echo x > report.md` would fail as well.
3. An Agent's own chat met both walls and was moved out of the data folder: `<home>/Joyfillia/Agents/<id>` (`agent_folders.py`, brief 275: made as a real folder only, labelled while held open, never through a link; `own_places.by_agents_folders` keeps Workspaces away from it).
4. A team's workers (`create_team`) are not touched by this: they work in copies inside the Workspace's folder.

## The shape the orchestrator has in mind (argue with it in the approach)

**A Mission's Task folders move out of the data folder, beside the Agents' own,** made and labelled by the same code that makes those (one owner: widen `agent_folders.py` or lift what both need into one module; do not copy it). One folder for each Mission with a folder for each Task in it, with names a person understands (`<home>/Joyfillia/Missions/Mission 5/1 Market and competitor report`), since the person will open them. Nothing in the data folder is opened to anybody.

The approach answers, each in a line or two with the file it rests on:

- Who may write in a Task's folder: only the Agent at work on that very Task, as the record says (`mission_books.task_folder`, `guard._own_task_folder`)? Or every Agent, as `kanban/workspaces` today? What does each cost? Who may read: the next Task and the reviewer must read what an earlier Task handed over (how do they get the path today: `board._offered`, the engine's hand-over text?).
- What holds and cards a write there by: `write_file`, a relative path, a command at Low, `execute_code`, a program on the plan (its sandbox rests on the recorded folder: brief 023 to 025 must stay true, word for word where they test).
- The Workspace's own folder: what a Task is told about it (`board.task_body` says nothing of it today), and whether a Member at work on a Task may read and change it as in a Session (`access.works_in`). Do not widen it; say what is true.
- Missions made before: their recorded folders in the data folder. Nothing is moved or deleted; what do they answer.
- What a Workspace may not be, hold or lie in (`by_agents_folders`), sync, "Help"'s report, and every other place that knows `Agents` by name: does it need to know `Missions`?
- When the folder cannot be made or labelled: the Mission says so at the start in words, instead of after the work.
- Left for later and named only: putting an accepted Mission's files into the Workspace's folder.

## Read first

- `joybot-engine/addon/joybot/board.py`, `agent_folders.py`, `own_places.py:1-130` and `:426-495`, `guard.py:700-770`, `low.py:287-398`, `mission_books.py:150-290`
- The ledger, 21 November (Tasks on Joyfillia's own board; the small server) and 30 November (an Agent's own folder)
- `tests/test_task_folders.py`, `test_board_own.py`, `test_plan_board_task.py`, `test_own_places.py:480-500`

## In scope

What the approach names and the orchestrator approves.

## Not in scope

The engine's folders. Teams and copies. What a Mission costs. `send_roads.py`, `outside.py`, `handed.py` (brief 357 is in them), `skill_use.py`, `library*.py` (brief 400). Do not raise `VERSION`: the orchestrator does at the merge.

## Constraints

Tests first. Every new road that lets a write go has a test for its refusals too: a link or junction at the folder, another Task's folder, a card made by hand naming any folder, a climb out (`..`), a device name, a short name. No new dependency. No existing test weakened: list each one changed and why. **One test run at a time on this computer: write and commit first, then ask the orchestrator before the first run.** Never start the app. A probe judges a line at the hook and never runs it.

## Skills to load

`mattpocock-skills:tdd`, `agent-skills:security-and-hardening`

## Done when

- One test that goes the whole way, seen failing on the old code: a Plan handed over on a throwaway board, a Task's Agent on a key writes `report/market-report.md` in its folder by `write_file`, by a relative path, and by a command judged at the hook; a program at Low really writes a file there (on Windows); the next Task and the reviewer read it.
- The refusals above.
- The files in `joybot-engine/tests/guard_files.txt`, `test_task_folders.py`, `test_board*.py`, `test_plan_board_task.py`, `test_mission*.py`, `test_agent_folders*.py`, `test_low*.py` pass; `ruff` 0; the engine's `git diff --stat v0.23.1` prints nothing.
- On the real app, by the orchestrator: the same Mission again, to "Accepted".

## Stop and report if

- the same error or failed check comes a second time
- a wall of brief 023 to 025 (the plan's sandbox) would have to change

## Approach

## Report

(30 lines at most.)

## Verification
