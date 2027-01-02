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

(2 January 2027. By reading only, on `842d2487c6a`; nothing was run.) Slice 3 of 406 stands. What 406's building and this reading changed in it:

1. **The owner stays `own_places`, with a kind of place of its own, not the Workspace's.** Used as it is, `workspace_verdict` would add refusals the brief forbids: a reviewer that names an earlier Task's file in `kanban_complete(artifacts=…)`, and a picture of another Task handed to a tool that only reads it, are both judged there as a write. So `Missions` gets its own kind: reading and copying from it go, a tool whose line says what its fields open is judged by that line alone, and the refusal is always sentence 3.
2. **The guard hands in the Task's own folder; `own_places` only asks `low.missions_place()`** (`task_folders` and the store would close an import loop). The guard gives the recorded folder of the running Task (`mission_books.task_folder`) only if it is in `Missions` and no link; that folder is then no part of the rule, so a Task in it is judged as today. A conversation, an accepted Mission and a team's worker have none. Whether the recorded folder may be used becomes one function in `guard.py`, which the plan's check (`_own_task_folder`) uses too.
3. **Asked apart from the Workspaces, and "cannot tell" raises nothing here.** In the same list, every line the reader cannot place would bring a new card, also in a Company with one Workspace. So: a second reading, only when `Missions` is there. The cost: a command is read once more (I measure it), and a write whose place cannot be told is held only by today's check on Joyfillia's own files.
4. **The Owner's word (point 2): there is no such way today.** A Workspace an Agent is no Member of is a plain refusal with no card; the one exception is the Chief of Staff in a watched Session that started in that Workspace (`access.works_in`), and `Missions` is no Workspace. So nothing goes before the rule, and an Agent asked to improve a finished report writes a new file in its own folder.
5. **A folder that became a link (point 4):** with no own folder handed in, every write through it is refused, wherever it leads. At the start of the turn, on a key and on the plan alike, the Task is stopped in words. Nothing is removed or mended by itself. A Task made before 406, or by hand, is not stopped by this on a key.
6. **Git Bash paths (point 3):** `handed._bash_drive`, made public, used first in `board._file_named`. `_offered` still lists only what is in the Company's folders, `_keep_copies` only what is in the Task's own.

**Slices, each test first:** (a) the rule and its roads, in `test_task_folder_writes.py`, with the ordinary rows from a Task's folder run on the old code first; (b) the link; (c) Git Bash paths; (d) the four unheld rules: `MOST_ROUNDS` and the early stop in `test_task_folders.py`, the recorded folder's link in `test_task_folder_writes.py`, the name that leads out in `test_board_own.py`. For each I break the rule once and see its test fail.

**Files:** `own_places.py`, `guard.py`, `handed.py`, `board.py`, `plan.py` or `task_folders.py` for the sentence, the tests. No new file, no dependency.

**Risks:** a folder above `Missions`: deleting or moving it, or unpacking into it from elsewhere, is refused as for a Workspace, one file put into it goes. A connector's tool that Joyfillia has no line for is refused another Task's file, since it may write it; its Agent copies the file into its own folder first.

**To decide:**
- The new sentence of 5: "JoyBot: this Task's folder, {path}, has become a link to another folder, so the Task was not started and nothing was written. Remove the link, then start the work again from the Mission." I recommend it. I have not seen where the Mission's page shows it: today that page shows one of its fixed lines for a Task that failed. Words on that page would be a new design.
- "Cannot tell" goes (3)? I recommend yes: the other answer puts a card on ordinary lines of every Agent.

**The two questions.** Today's problem: yes, except a program at Low and a place that cannot be told (known issues). The next change: easier, since a place with its own words and one way out of it is then a kind in the list, not a Workspace that is none.

## Report

**Written on 2 January 2027, and not run: no test, no probe** (the computer was the whole suite's). Nothing below is proven yet.

- **The rule** (`own_places.task_verdict`, asked by `guard._missions_places` on every tool that is not known only to read): `Missions` is a kind of place of its own. Everybody reads and copies there; only the Agent at work on a Task writes in the folder recorded for it; every other change gets sentence 3, in conversations and after "Accepted" too.
- **"Cannot tell"** is silent. The exception of the ruling is in: a word that cannot be read to its end is refused when its told start leads into `Missions`, or when `Missions` or `Mission-<n>` stands in what follows; so is a place named to a program put before a command that the reader does not read through (`flock`, `strace`). About 15 lines.
- **A folder that became a link** (`task_folders.led_away`): the turn is stopped in the approved sentence (its words of 413's N5, below), on a key and on the plan; any tool that acts gets the same words, except saying "done" or "stuck".
- **Git Bash paths:** `paths.shell_drive`, not `handed._bash_drive` as the approach said: importing `handed` would have made `board` a reader of commands to `test_guard_files.py`.
- **Tests:** the roads, the spellings, the reads, the lines that cannot be told and the link in `test_task_folder_writes.py`; the ordinary rows in `test_guard_ordinary_work.py` and `test_handed_ordinary.py`, each line answered with the rule and without it, and the two compared; the four unheld rules of 408, each with a test.
- **Found while writing:** read as a Workspace's, `sort < file` and `sed 's|a|../img|'` from a Task's folder would have been refused. Here what `<` takes is a read, and a word of a script or of code is a place only when it names `Missions` or lies in a Task's folder that is there.
- **The one new refusal of a reading** (the orchestrator's ruling on 413's F2): code in the command (`python -c`, `node -e`) that names another Task's file is refused even when it only reads, for nobody can tell. The sentence now says "Read it with the file tools if you need it"; `cat` and a script given the path go. Pinned by a test.
- **After review 413, part 1:** F1 mended: a Task whose folder became a link while it ran offers no file of it (`board._own_folder`), with a test. N1 taken: a line there is no time to read is refused, with a test. Its three lines for part 2 that take files one by one have a test.
- **Left, and named:** N2: a project's own `missions` or `mission-3` behind a variable nobody set gets these words (ruled). N3: a field that only moves where work stands (`kanban_create`, a schedule's `workdir`, `desktop_project`) may name a Task's folder; what is done there is judged then. N4: a folder copied into a folder above `Missions` (`cp -r photos ~`) is refused. N5 is mended: one sentence for a folder that became a link, true before the turn and in the middle of a Task: "…, so its Agent changes nothing. Remove the link, then start the work again from the Mission."
- **Still open, for known issues:** code that climbs to a Mission's folder without naming it, and a git alias, are not held by this rule.
- **To do:** the tests red on the old code, then green; each of the four rules broken once; the lists under "Done when"; the time of the second reading; what the Mission's page shows for a linked folder.

## Verification
