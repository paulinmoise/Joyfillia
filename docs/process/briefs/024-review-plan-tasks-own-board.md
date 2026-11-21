# 024: security review of 023, board Tasks on the plan on Joyfillia's own board

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It sets how the plan's program is started for a board Task, what it may write, and which tools it may use without asking
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 023's code before it reaches `main`. Look for any way an Agent, a Task's text, a board, a folder name or a file makes Joyfillia:

- start the plan's program for a board Task with a wider writable folder than Joyfillia's board's folder, or with the network on
- let a plan Task write into another Task's folder, or outside its own folder and the board's
- let any tool but `kanban_complete` and `kanban_block` through without asking on a board Task, or let either of them skip Joyfillia's guard (stopped Mission, reached Budget, read-only Agent)
- change what a Session on the plan gets
- run a command through the starter `plans/plan.cmd`: an argument cmd.exe reads wrongly, a path off the allow-list, a starter changed on disk
- lose, hide or move a Mission made before, on the first board

The work is on the branch `room/023-plan-tasks-on-joyfillia-s-own-board-np28` (pushed). Read it with git (`git fetch`, `git diff origin/main...<branch>`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/023-plan-tasks-on-joyfillias-own-board.md`: the brief, the threat note, both send-backs, the approaches and the reports
- `docs/process/briefs/022-a-narrow-sandbox-for-plan-tasks.md`, "Approach"
- `docs/decisions/ledger.md`, 21 November 2026: the last four rulings
- In the add-on: `plan.py` (the starter and the flag), `plan_board_server.py`, `guard.py` (the starter check and the narrow-board check), `board.py`, `__init__.py`, `dashboard/plugin_api.py` (the doors that set `codex_bin`)
- Read only, never edit: `agent/transports/codex_app_server.py` lines 110 to 140, and `agent/delegation_context.py` lines 120 to 160

## In scope

"Report" in this file. Temporary folders outside the repository for trials, for example a starter written in a temporary folder and started the way the engine starts it (`subprocess.Popen([starter, "app-server", *args])`).

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything; report it. The data folder is never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). No real board Task, no real app.

## Constraints

Check each of these by name:

- **The starter:** every character on the allow-list and every one off it; an argument with quotes and `&`; `%NAME%`; an empty argument; a path with spaces; a starter whose text changed; the reads-only starter left as on `main`; what happens when the flag is set outside a board worker, or not set inside one.
- **The flag:** can an Agent, a Task's text or a Session set `JOYFILLIA_BOARD_TASK` or reach the board launch's settings?
- **The small server:** exactly the two tools offered; each call goes through `handle_function_call` and so through Joyfillia's guard; a Task completing another Task's card.
- **The sandbox:** the writable folder on the launch line equals Joyfillia's board's folder; the narrow-board check refuses the first board and any board elsewhere; Task folders are outside the board's folder and cannot reach each other.
- **Sessions:** a plan Session's settings equal `main`'s.
- **Old Missions:** read, stopped, released and sent back on the first board; a Mission never moves between boards.
- **The doors:** each one that sets `codex_bin` checks its Agent and input; writing the starter fails closed.
- **Secrets:** the starter, the logs and the Report hold no key or token; a test that keeps the environment.

Set up first, in PowerShell, from your worktree's root:

1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
2. Put Git's own bash first on the PATH.
3. `. .\activate.ps1`

Run only single test files, never the full suite or `test:ui`.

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

Reviewed `room/023-plan-tasks-on-joyfillia-s-own-board-np28` at `a3f0d857bf` (base `3705201597`), read through `git archive` into a temporary folder; my tree was not changed. Read-only against the repository. Trials ran in temporary folders with a temporary data folder; no real board, no real app, the data folder's contents were not read. Run: `pytest joybot-engine/tests/test_plan_board_task.py` on the extracted branch: `106 passed, 5 skipped in 33.32s`. No other suite was run.

### Findings, most serious first

**1. Joyfillia's guard does not run for `kanban_complete` and `kanban_block` through the small server. Important.**
- Where: `plan_board_server.py:34-41` (`_dispatch`); the claim is in brief 023, "Condition 4", and the ruling's condition 4.
- What goes wrong: the server imports only `model_tools`. Joyfillia is a memory provider, and the engine does not load a memory provider on plugin discovery ("exclusive plugin, activate via <category>.provider config"). So in the server's process the add-on is never imported and no `pre_tool_call` hook of Joyfillia exists. A stopped Mission, a reached Budget and a read-only Agent are then not checked on the two calls. Only the turn's start (`before_turn`) checks them. A Task that runs on after the Owner stops its Mission can still call `kanban_complete` or `kanban_block`.
- How shown: trial (`hook_trial.py`, temporary home with the add-on copied into `plugins/joybot`, `plugins.enabled` and `memory.provider: joybot`, the worker's `HERMES_KANBAN_TASK` and an empty `HERMES_DELEGATED_CHILD_CONTEXT`). After `import model_tools`, and again after a real `handle_function_call("kanban_complete", ...)`: `pre_tool_call` hooks `[]`, `pre_llm_call` hooks `[]`, no module with `joybot` in its name loaded. The call itself ran (the engine's own run-id ownership check answered it). The 023 test of this (`test_plan_board_task.py:544`) monkeypatches `handle_function_call`, so it shows the call is made, not that the guard sees it.
- How sure: likely. The trial's home is built by me, not read from a real Agent's profile. Settle it by a trial with a real profile's `config.yaml` shape, or by a test that stops a Mission and calls through the real server process. The same holds for the engine's own server on `main`, so this is not new, but 023 reports it as met.
- Fix direction: the small server loads Joyfillia's hooks itself (import `joybot` and call `register_hooks` on the plugin manager), or the starter's board launch does not rely on it and the report stops saying it does.

**2. A plan Task can write the board's database, so it can forge other cards and send a Task anywhere. Important.**
- Where: the engine's `codex_app_server.py:132-139` (`writable_roots` = the folder of `HERMES_KANBAN_DB`); `plan.py` `_board_words` does not change it; `kanban_db.py:563-566` puts `kanban.db` inside the board's folder.
- What goes wrong: the board's folder holds `kanban.db`, `board.json`, attachments and logs, and the Task's shell may write all of it. With plain `sqlite3` a Task can set another Task's card `done`, and can set its own or any card to `ready`, `workspace_kind='dir'` and `workspace_path=<any absolute folder>`. The dispatcher then starts that card with that folder as the place the plan's program may write, with only the narrow-board check in front of it. No tool, approval or guard sees any of it. This makes "may write only its own folder and the board" the same as "may write anywhere the board says", and it skips "complete another Task's card" and the guard on completion. Brief 022 (line 90) knew a Task may write "the board's file itself"; 023's threat note does not carry it.
- How shown: trial (`db_trial.py`, temporary data folder, board `joyfillia` made as 023 makes it). The folder holds `board.json`, `kanban.db`. A raw `sqlite3` UPDATE set Task B `done`, and set Task A `ready` with a `dir` path to an unrelated temporary folder; `resolve_workspace` returned that folder. The step "the sandbox lets the shell write that file" is reading, from the engine's line above and from 023's own captured launch (`writable_roots` = the board folder); I did not run a sandboxed Task.
- How sure: certain for the database part; likely for the sandbox part.
- Fix direction: for a board Task the starter adds `-c sandbox_workspace_write.writable_roots=[]`. The small server runs outside the program's sandbox and does the board's writes, so the Task needs no write to the board's folder. Unchecked: that a later `-c` replaces the engine's earlier one, and that the server needs nothing there. A trial with the real program settles both.

**3. Nothing checks that a board Task's own folder is Joyfillia's. Should fix.**
- Where: `guard.py:437-461` (`_board_task_refusal`); `board.py` `_own_folder` checks this only for copying files.
- What goes wrong: the guard checks the board, the words on the line and the starter, never the Task's folder. `kanban_create` takes `board`, `workspace_kind`, `workspace_path` and `assignee` (`tools/kanban_tools.py:1106-1140`); the guard's `OWN_WORK_ONLY` stops it only inside a Mission's Task. So an Agent that is not inside a Task (not on the plan), the Owner's own hand on Hermes's page, or finding 2, can put a Task on Joyfillia's board for a plan Agent with its folder set to any absolute path. The program is then writable there, outside Joyfillia's folders.
- How shown: reading (the three places above). Not run.
- How sure: likely.
- Fix direction: refuse in `_board_task_refusal` unless `HERMES_KANBAN_WORKSPACE` resolves right inside `tasks_root` (or is a team copy), as `_own_folder` does.

**4. The starter runs a command put in the flag's value. Should fix (low reach).**
- Where: `plan.py:215-216` (`if not "%JOYFILLIA_BOARD_TASK%"=="1" goto plain`).
- What goes wrong: cmd.exe expands `%JOYFILLIA_BOARD_TASK%` before it reads the line, so a value that holds `"`, `&` or `)` becomes part of the line.
- How shown: trial (`inject_trial.py`): value `X"=="1" (echo hi>"<file>") & rem "` with first word `app-server`: the file was written. A value `1" & echo X & "` gave "& was unexpected at this time", exit 255.
- Reach: only a process that launches the program with that variable set to such a value. The add-on rewrites it to `1` or removes it when it loads and when an Agent starts (`mark_board_task`), and the guard refuses a board Task whose value is not exactly `1`. Nothing in an Agent, a Task or a Session was found that sets it. Defence in depth only.
- How sure: certain (trial).
- Fix direction: read the flag in a way that does not re-read the value as commands (delayed expansion for that one test, in a `setlocal` that ends before `%*`).

**5. Notes.**
- The starter is rewritten in place (`plan.py` `plan_starter`: `write_text`) each time an Agent goes on the plan, the reads-only door is used, or Agents attach. A launch in that moment reads an empty or half file, and a running `cmd.exe` reads its batch file by offset, so a changed text under a running launcher can run a fragment. The guard fails closed for a board Task; a Session may fail to start. Unsure; low. Write to a new name and rename.
- Missions made before sit on the first board, which the narrow-board check refuses for the plan, so their Tasks for a plan Agent never start again and say "This one is on another board" (`plan.py:109`). This is as ruled. A Mission sent back whose earlier Tasks cannot be found while Joyfillia's board does not yet exist lands on the first board (`board.py` `_found` falls back to the first connection). Reading; low.
- The plan needs a data folder path of only letters, digits, space and `- _ . : / \`. A name with an accent or `~` (a short path) stops every board Task on the plan with a sentence that blames the folder's sign. Reading; as ruled, but the Owner has no way to fix it.

### Table: one row per heading in "Constraints"

| Heading | Found |
|---|---|
| The starter | Finding 4. Otherwise, by trial with a stand-in program started with `subprocess.Popen([starter, "app-server", *args])` and a root path with spaces: every character on the allow-list (space `- _ . : / \`) arrived intact with the flag on; every character off it (`& ^ % ! < > \| ' ( ) [ ] = , ; ~ # @ $` and the rest) arrived intact for a Session; the engine's real words, an empty argument, an empty middle argument, a trailing backslash and quotes arrived intact; the four settings are added only for `app-server` with the flag exactly `1`; the reads-only starter is unchanged from `main` (`git diff` shows no line of it). A starter whose text changed: refused by the guard (`board_launch_refusal`, tests at `test_plan_board_task.py:392`), not run by me. |
| The flag | An Agent, a Task's text or a Session was not found to set it: it is written only by `mark_board_task` from `HERMES_KANBAN_TASK` plus the engine's own test, at load and at the Agent's start, and removed elsewhere (reading, and tests at 279-330). It is not in the launch's settings. It does reach the program's shell children's environment, which gains nothing. Finding 4 on its value. |
| The small server | Exactly two tools offered (`OFFERED`, `build()`; the test at 487 passes). Each call goes through `handle_function_call`, but Joyfillia's guard is not loaded in that process (finding 1). Another Task's card: the engine's run-id ownership check refuses it (trial answer, test at 508 passes); the card can still be changed by the database (finding 2). |
| The sandbox | The writable folder on the launch line is the folder of `HERMES_KANBAN_DB` and `on_narrow_board` makes it Joyfillia's board's folder, refusing the first board, no board file, and any other board (reading, tests at 575-590). Task folders sit in `joyfillia-tasks`, outside it (`board.py` `tasks_root`); that one Task cannot write into another's is shown by 023's real-board report, not re-run. Findings 2 and 3 make the narrow folder wider than the claim. Network off: the engine's own `network_access=false`, not touched by the starter. |
| Sessions | A plan Session's settings file is unchanged (`write_settings` untouched in the diff) and its launch line is `starter app-server` with no extra word and no flag; trial: nothing added for it. What does change: every Agent on the plan now starts its program through a `.cmd` layer, and the starter is rewritten in place (note in 5). None found beyond that. |
| Old Missions | Read, stopped, released and sent back on the first board through `_boards` and `_found`; each Task is found on whichever board holds it; a Mission is not moved. None lost or hidden found. Notes in 5. |
| The doors | Three set `codex_bin`: Agents attach (`_give_plan_starter`: only an Agent on the plan with none named; one that names another program keeps it), put on the plan, and the reads-only switch. Each finds its Agent first and wraps the write; a starter that cannot be written gives no `codex_bin`, and the guard then refuses the Task. None found. |
| Secrets | The starter's text holds paths and the four settings only (printed in the trial, with the program's path hidden). The new tests keep only words and the flag (`test_plan_board_task.py:132`); no key or token was seen in what I ran. A test that keeps the environment: `:72`, `:229`, `:451` pass the environment to a child and print only on a failed assert (stderr). None found. |

### Verdict

**Block.** Findings 1 and 2 each break a stated bar of 023 (the guard on the two calls; a Task writing only its own folder and the board). Findings 3 and 4 should be fixed with them.

### Re-check 1 (21 November 2026): 023 send back 2, head `ff18778f22`

Scope: the four findings above, read through `git archive` of the branch into a temporary folder (diff `a3f0d857bf..ff18778f22`: add-on `guard.py`, `plan.py`, `plan_board_server.py`, tests and docs only; the engine's folders unchanged). Read-only; no real board, no real app, no data folder read. Run: `pytest joybot-engine/tests/test_plan_board_task.py` on the extracted branch: `130 passed, 5 skipped in 91.44s`. No other suite. Trials are in `%TEMP%\j024\trial` (`cfg_trial.py`, `inject_trial.py`, `starter_trial.py`, `folder_trial.py`).

| Finding | State | How shown |
|---|---|---|
| 1. The guard on the small server's calls | **Closed** | Reading: `plan_board_server.py` `_dispatch` loads the add-on beside the file as its own package, calls `guard.board_call_refusal` before `handle_function_call`, and any exception or refusal returns an error and makes no call. The guard takes the Agent from the card's assignee, refuses a stopped Mission, a reached Budget, a read-only Agent, and anything the hook answers but "go ahead". The tests are now the real server process with `handle_function_call` not mocked (`served`; stopped Mission, Budget, read-only, guard that cannot be loaded, no hired Agent; all pass). The one mocked test is kept only for call order. Not re-run by me beyond the test file. |
| 2. `writable_roots=[]` after the engine's | **Closed** | Trial with the real program (`codex-cli 0.171.0`) through the new starter and the engine's words, `app-server` then `config/read`, empty `CODEX_HOME`: without the flag `writable_roots` = the board folder; with the flag `writable_roots` = `[]`, `network_access` = `false`, `sandbox_mode` = `workspace-write`, the small server and both approvals in place. So the later `-c` replaces the earlier one. Not run: a sandboxed Task writing the database (I did not run `codex sandbox`, which can set up machine-wide accounts). The earlier database trial is moot for a Task now that the folder is not writable; it still shows what a writable folder would allow. |
| 3. The Task's own folder | **Closed for what was asked; one gap (finding 6)** | Trial (`folder_trial.py`, temporary data folder, board `joyfillia`, cards made with the engine's own `create_task` as `kanban_create` does) calling `guard._own_task_folder`: own folder `True`; the Task folders' root itself, a deeper folder, the board folder, an unrelated folder, the data folder, a relative path, a `scratch` card: all `False`; a junction placed inside the Task folders: `False`. A changed team copy, a team copy through a link and an unreadable record: the tests (`test_a_team_workers_*`) pass; I did not re-run them by hand. |
| 4. The flag's value | **Closed** | Trial (`inject_trial.py`, `starter_trial.py`): the review's two values and nine others (`" & echo`, `)`, `^`, `%PATH%`, `!PATH!`, `1"`, `1 `, `1!!!`, a lone `"`, empty): no file written, the program started plain, nothing added. With the flag `1` or none, the engine's words with `!x!`, `a^b`, `100%` and a quote arrive intact, and the four settings plus `writable_roots=[]` are added only for the flag `1`. |

**New findings in this round**

**6. A Task's folder may be another Task's folder. Should fix.**
- Where: `guard.py` `_own_task_folder` (`parent == tasks_root`).
- What goes wrong: the check is "right inside Joyfillia's Task folders", not "this Task's own folder". A card made with `kanban_create` (any Agent that is not inside a Mission's Task may call it with `board`, `workspace_kind`, `workspace_path`, `assignee`) whose `workspace_path` is the folder of another Task, even in another Mission, passes, and the plan's program may then write there. This is the case 023 and 022 promise cannot happen ("Task folders cannot reach each other").
- How shown: trial, `folder_trial.py`: card for Task A with Task B's folder `True`, also written as `.../mission-1-aaaa/../mission-2-bbbb` and in upper case.
- How sure: certain for the guard; likely for the end-to-end path (the card is made the same way the review's finding 3 described).
- Fix direction: require the folder's name to start with `mission-<this Task's Mission>-` and that no other live card names the same folder; or record the folder against the Task's id when it is made and compare.

**7. The program may still write in the Owner's temporary folder. Should fix (likely).**
- Where: the program's own settings, shown in the trial: `exclude_tmpdir_env_var: false` and `exclude_slash_tmp: false` next to `writable_roots: []`. 023 says so ("as before").
- What goes wrong: "writes outside the Task's own folder are limited to the board's folder" in 023's threat note is not true: the Task may write in `TEMP`, which every program of the Owner shares. Anything there that a later program reads or runs (a script, a download, another Agent's working file) can be changed by a plan Task.
- How shown: reading of the program's own settings from `config/read`; not run in a real sandbox.
- How sure: likely.
- Fix direction: the same starter line adds `-c sandbox_workspace_write.exclude_tmpdir_env_var=true` (and `exclude_slash_tmp=true`), after checking a Task can still run in its folder with its own `TEMP`; or say so in the threat note and the ledger.

**Notes**
- A Budget that others used up does not stop a plan turn (`_plan_run`), but it now refuses the Task's `kanban_complete` and `kanban_block` (`board_call_refusal`), as the hook would. A plan Task in that state works to the end and cannot report; its card waits to be reclaimed and the day's run limit is used. This follows the ruling ("a reached Budget"); the Owner may want the message to say so.
- The real board was not run for this round by me.

**Re-check verdict: should-fix.** Findings 1, 2 and 4 are closed and 3 is closed for a card made by hand or by `kanban_create` with a folder anywhere else; nothing blocks. Findings 6 and 7 are the same kind as 3 (a folder the Task may write that is not its own) and should be fixed or ruled before 023 is called done.

### Re-check 2 (21 November 2026): brief 025, head `034451c7aa`

Scope: findings 6 and 7 of Re-check 1. Read through `git archive` of the branch into a temporary folder (diff `ff18778f22..034451c7aa`: `board.py`, `guard.py`, `mission_books.py`, `plan.py`, `store.py` and tests; the engine's folders unchanged). Read-only; no real board, no real app, no data folder read. Run: `pytest joybot-engine/tests/test_task_folders.py` and `test_plan_board_task.py` (two files, one run, no other): `143 passed, 5 skipped in 147.49s`. Trials are in `%TEMP%\j024\trial` (`folder2_trial.py`, `mig_trial.py`, `cfg_trial.py`, `inject_trial.py`, `starter_trial.py`).

| Finding | State | How shown |
|---|---|---|
| 6. A Task's folder may be another Task's | **Closed** | Trial (`folder2_trial.py`): two Missions handed over through the add-on's own `hand_over`, so the records are written the real way; cards made by hand as `kanban_create` makes them; `guard._own_task_folder` called for each. Each recorded Task with its own folder: `True` (also spelled in capitals). A card naming a sibling Task's folder: `False`; the same through `..`: `False`; in capitals: `False`; another Mission's folder: `False`; a new folder inside the Task folders: `False`; any folder elsewhere: `False`. A recorded Task whose card was edited to a sibling's folder: `False`. The recorded folder replaced by a junction: `False`; put back as a real folder: `True`. The Task folders' root itself a junction: `False`. A Task with no record: `False`. No books: `False`. |
| The record, written with the Plan | **Closed** | Reading: `mission_books.py` `hand_over` calls `_record_folders` inside the same `store.write` as `_keep_plan`, so both are kept or neither; on failure `board.stop(made)` archives the Tasks. The record is keyed by the board's Task id. Test `test_a_plan_whose_folders_cannot_be_recorded_leaves_no_task_that_could_run` passes. Team Tasks are not recorded and fall to `teams.worker_copy` as before. |
| Migration 14, from 13 and fresh | **Closed** | Trial (`mig_trial.py`): a store made by the old code (`user_version` 13, a Workspace in it) opened by the new code: 14, `task_folders` present, the Workspace kept. Opened again by the old code: no error (it reads 14 as not older than its 13), table untouched. Opened again by the new code: unchanged. A fresh folder: 14 with the table. So putting `main`'s add-on back does not break the store. |
| 7. The Owner's temporary folders | **Closed** | Trial with the real program (`codex-cli 0.171.0`, `cfg_trial.py`: starter, the engine's words, `app-server`, `config/read`): with the flag `exclude_tmpdir_env_var` = `true`, `exclude_slash_tmp` = `true`, `writable_roots` = `[]`, `network_access` = `false`, the small server and both approvals in place. Without the flag: both `false` and the engine's `writable_roots`, as before. Starter checks repeated: the flag's value is still never run (11 values, no file), `!`, `^`, `%` and quotes in the engine's words arrive intact, and nothing is added for a Session. |

No new findings that block or should be fixed.

**Notes**
- Not run by me: a plan Task actually working with `TEMP` excluded, and the real board. Brief 025 says to stop and report if a Task cannot work without it.
- Tasks of a Mission handed over before 025 (for example Mission 26 on the real board) have no record, so they will not start on the plan again; this is what the brief asks and the Owner's sentence says so. The same for a Task made by hand.
- `_own_task_folder` reads the card's folder, not the `HERMES_KANBAN_WORKSPACE` the program is started in. Hermes has no tool that changes an existing card's folder, and the board's file is no longer writable by a Task, so I found no way to make them differ. Comparing both would make it robust. Low.

**Re-check 2 verdict: pass.** Findings 6 and 7 are closed. Together with Re-check 1 (findings 1 to 4 closed), nothing from review 024 is open.

## Verification

22 November 2026, orchestrator: the block and both should-fix findings were fixed (023 send back 2, brief 025) and passed re-check 2. Accepted.

