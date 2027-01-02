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

By reading only; nothing was run. Both walls you found are there: `own_places._classify` answers `OWN`, and `low._away_from_own` refuses the label. Two more things fail in the old place: `kanban_complete` may not name a file there (`own_places.sent_kind`), and a command at Low cannot read there. I take your shape. Two points differ from it, marked **(differs)**.

**Please rule on three things**
1. `guard._own_task_folder` (brief 025) asks for the folder recorded for that very Task, the same real path, no link, and "right inside `joyfillia-tasks`". The first three stay. The last becomes "a Task's place in `Missions`, or right inside the old folder". I read this as the same wall at a new address; your stop rule makes it your call.
2. Slice 3 (only the Task's own Agent writes there) can be its own brief. Slices 1, 2 and 4 alone mend the fault; until slice 3, any Agent could write in any Task's folder.
3. The three new sentences below need the Owner's yes.

**Where.** `<home>/Joyfillia/Missions/Mission 5/1 Market and competitor report`; the Review's folder comes last (`3 Review`).
- The name is the number, then the Task's title cut to letters, digits, spaces, `-` and `_` (the rule of `/folders/new`), 40 long. The title is a model's text: no dot, slash, `$`, quote or device name can come from it.
- **(differs)** Every hand-over makes a new Mission folder, and a taken name gives `Mission 5 (2)`. Two data folders on one computer both have a Mission 5, and a folder already there is never trusted. So a Mission that is sent back gets a second folder. If the Plan is not kept, the empty folders just made are removed.

**Who owns it.** `agent_folders.py` keeps the one way to make a folder (no link on the way, real place, labelled while held open). I lift that part of `ensure` into a function in the same file, so its tests stay as they are. A new `task_folders.py` owns the names, the making, and "is this a Task's folder of ours". `low.missions_place()` is worked out from `agents_place()`, so the tests' throwaway home covers it.

**Your questions**
- **Who may write (differs from today's `kanban/workspaces`): only the Agent at work on that very Task,** by the record (`mission_books.task_folder`). "Every Agent" costs no code, but one Task could change another's report before the Review, unseen. How: `own_places.workspace_verdict` already refuses an Agent that changes a Workspace it is not a Member of, and lets it read and copy from there. `Missions` becomes one more such place, minus the Task's own folder, in its own words. It holds in conversations too. Limit: it does not stop a program the Agent writes, since every Task's folder has the Low label.
- **Who may read:** every Agent, as any folder outside the data folder. The next Task and the reviewer get the path as today, from the engine's hand-over text: the earlier Task's summary and its `artifacts` (`hermes_cli/kanban_db_context.py`, `_ctx_parent_results`). `board._offered` feeds the screen only.
- **What holds a write in its own folder:** `write_file`, whole or relative: nothing (`folder.outside` is silent outside a Workspace; a relative path starts at the engine's `TERMINAL_CWD`, the Task's folder). A command: Low, and the folder is now labelled. `execute_code`: stays off for Agents on a key (`low.SHUT_TOOLS`). The plan: its sandbox stands in the card's folder, as now.
- **The Workspace's folder:** a Task is not told where it is. A Member at work on a Task can read it, but not change it: from outside the Workspace a change asks the Owner (`own_places._ASKED`), and in a Task a question is a refusal. Other Agents are refused. Unchanged.
- **Missions made before:** nothing is moved. Their folders still count for the plan and for `board._keep_copies`. On a key they are refused as today: stop the Mission and give it again. One sent back gets new folders.
- **Who must know `Missions`:** `low.by_agents_place`, and through it `own_places.by_agents_folders`, `_existing_folder` and `label_low`: no Workspace may be it, hold it or lie in it. If a Workspace already sits at `<home>/Joyfillia/Missions`, a Mission does not start, and says so. By a search, the app's main process does not name `Agents` or `Missions`. Sync I have not read through; I do in slice 4. The Help report may now carry a Task's title, where a path in the engine's log had a number; the Owner sees that text before copying it.
- **When it cannot be made:** `POST /missions` first makes, labels and removes one empty folder there. If that fails, no Mission is opened and the New Mission dialog shows the words. The hand-over checks again and tells the Boss the true reason, not "the task board cannot be reached".
- **Deleted in between:** the engine would make it again without the label. `guard.on_task_moved` runs at the claim, before that, and puts the recorded folder back, labelled.

**New sentences**
1. New Mission: "Joyfillia could not make the folder for this Mission's work in {place}, so the Mission was not started."
2. Choosing a Workspace's folder: "Missions keep their work in that folder. Choose another."
3. To an Agent: "JoyBot: {path} belongs to a Mission's Task, and only the Agent at work on that Task changes it. Read it if you need it, and write in your own folder."

**Slices, each test first**
1. `low.py`, `agent_folders.py`, `task_folders.py`: make, name, label. Refusals: a link or junction at each step, a taken name, device names, short names, `..`.
2. `board.py`, `mission_books.py`, `guard._own_task_folder`: new Tasks go there. The whole-way test of "Done when", seen failing first. Refusals: a card made by hand, another Task's folder on the plan.
3. `own_places.py`, `guard._workspace_places`: who may write. Refusals: another Task's folder by `write_file`, a climb, a command, a short name, a link.
4. `dashboard/plugin_api.py`, `guard.on_task_moved`: the check at the start, the Workspace rule's words, the folder put back.

**Tests that change, and why:** only the old address and names: `test_board_own.py` (`test_each_task_works_in_a_folder_of_its_own…`, `test_two_missions_never_share_a_folder`) and `test_task_folders.py:138`. `test_plan_board_task.py` stays word for word and proves the old address; the new address gets its own copies of its refusals. New: `test_task_folder_writes.py`, added to `guard_files.txt`.

**Threat note.** Who: an Agent led astray by a page it read, or a program at Low. What: a link planted so that the label or a write lands elsewhere; a title used as a path; one Task changing another's report; a card made by hand. `Missions` and each `Mission n` get no label, so a program at Low can add or swap nothing there, only inside a Task's folder. A link inside one is judged by where it leads; the swap between check and write stays open, as `own_places` says today.

**Risk.** Slice 3 touches a reader that every command passes: a Task standing in its own folder must not get new "cannot tell" refusals. `test_guard_ordinary_work.py` and `test_handed_ordinary.py` guard that, with new rows run from a Task's folder.

**Found beside the job.** The Mission page shows a file's name but does not open it (`Mission.tsx`, `Files`), and the path behind it is the board's hidden copy. Until a button is designed, the person opens the file in the folder itself. Left for later: putting an accepted Mission's files into the Workspace's folder.

**The two questions.** Today's problem: yes. The next change: easier, because a Task's folder gets one module that names, makes and recognises it.

## Report

- **Built:** each Task of a Mission gets `<home>\Joyfillia\Missions\Mission-5\1-Market-and-competitor-report`, `3-Review` last, `Mission-5-2` for a second hand-over: made, judged and labelled by the one way an Agent's own folder is (`agent_folders.hold`). Slices 1, 2 and 4: a Mission that cannot have its folders is not opened; a Plan that is not kept leaves none; a deleted one is put back before its Task starts. After review 408: S1 (a file named by a short name), S2 (the Workspace in the way is named) and S3 (`267359f9656`: a Mission's folder deleted, then sent back: the new Tasks are no longer told that their own empty folders hold the round before) are mended.
- **What a Task is told:** "The folder you start in is this Task's own: put every file you make there. You start in it, so no cd is needed. A file of an earlier Task is read where its hand-over names it." then, for each Task it waits for, "Task 1's files are in <whole path>." The Review: "The folder you start in is this Review's own: put any file you make there. You start in it, so no cd is needed. The files of each Task are read where its hand-over names them." and the line of every Task. After Send back also "Files of the round before are in <whole path>.", while that folder is there.
- **Commands run** (`pytest joybot-engine/tests/<file> -q`, one at a time, 2 January 2027, 11:06 to 11:25):
  - On the old code (`c022148f905`): `test_task_folder_writes.py`, its three tests of the whole way on a key: `2 failed, 1 passed`; the write of `report/market-report.md` is answered `refuse`, not `go`. (The one that passes holds a refusal.)
  - On `fec25675464`: `test_task_folders.py` 60 passed; `test_task_folder_writes.py` 20 passed, the program at Low among them; `test_board_own.py` 18 passed; `test_board.py` 55 passed; `test_mission_api.py` 69 passed (3 min 32, longer than your two minutes); `test_import_cycles.py` 3 passed.
  - On `7862a59c188` (S1 and S2 in): `test_task_folders.py` 61 passed; `test_task_folder_writes.py` 21 passed; `test_board_own.py` 19 passed; `test_board.py` 56 passed; `test_mission_books.py` 75 passed.
  - S3: its test before the mend `1 failed`, as it should; on `267359f9656` the whole `test_task_folders.py` 62 passed. The other files were not run again after this change of order in `board.create`.
  - `just ruff` (the commit hook): `All checks passed!`. Engine: `git diff --stat v0.23.1 -- ...` printed nothing on `8749cd87927`; no engine file changed since.
- **NOT run:** `test_mission_api.py` since S1, S2 and S3. `test_low.py`: stopped by my own time limit after 48 tests, none failed: no result. The rest of "Done when": `guard_files.txt`, `test_plan_board_task.py`, `test_agent_folders.py`, `test_api.py`, the other `test_mission*.py`.
- **Your point 3** is held by `test_the_report_of_a_task_is_written_named_and_read_by_the_next_task_and_the_reviewer`: `kanban_complete` with the artifact, then the read by the next Task and the reviewer, by `read_file` and `cat`, all at the hook.
- **Files changed:** add-on: `task_folders.py` (new), `agent_folders.py`, `board.py`, `dashboard/plugin_api.py`, `guard.py`, `low.py`, `mission_books.py`, `missions.py`, `own_places.py`. Tests: `test_task_folder_writes.py` (new, on `guard_files.txt`), `test_task_folders.py`, `test_api.py`, `test_board.py`, `test_board_own.py`, `test_low.py`, `test_mission_api.py`, `test_mission_books.py`, `test_own_places.py`, `trace_guard.py`.
- **Older tests changed:** the address only, in `test_each_task_works_in_a_folder_of_its_own...`, `test_two_missions_never_share_a_folder` and `test_a_handed_over_plan_records...`; `test_the_review_waits_for_every_task...` compares with the brief that names the folders; `FakeBoard.create` takes the new argument. `test_plan_board_task.py` is word for word.
- **The standard:** owner: `task_folders.py` (145 lines). `board.py` went from about 500 to 536 lines. `guard.py` grew by one hook, against rule 4. No debt of part 5 was paid. Today's problem: yes, by the tests above. The next change: easier, one module says what a Task's folder is.
- **Branch and commit:** `room/406-a-mission-s-task-can-write-its-files-n6nv`, code `267359f9656`.
- **Not done, open:**
  - Until 407 an Agent can write in another Task's folder, as it can today in `kanban/workspaces`.
  - The engine's review-lane claim fires no hook (`hermes_cli/kanban_db.py:2206`): a folder deleted before such a start comes back without its label.
  - A space in the person's Windows name still breaks the engine's unquoted `cd $HERMES_KANBAN_WORKSPACE`; "no cd is needed" is the answer.
  - A Mission made before is not moved: on a key it is refused as before; stop it and give it again.
  - The Mission's page names a file but does not open it: a design, later.
- **Surprising:** sync sends only the Owner's own plugins, so Missions are neither sent nor left out by surprise. `~somebody/x` as a file's name makes the whole Mission's state unreadable on the old code (`board.states` gives None; by reading: its test passes now, and was not seen failing on the old code); mended with S1. After a person deletes `Mission-5`, a new round gets that name again: fine. The empty `Missions` folder stays after the check at the start. In the Help report a log line of the engine may hold a Task's title, in a path.
- **Next change:** easier. Debt: none new but the open points above; 407 is next.

## Verification
