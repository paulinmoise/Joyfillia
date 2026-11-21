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

## Verification

(The orchestrator writes this.)
