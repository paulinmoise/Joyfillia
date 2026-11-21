# 023: board Tasks on the plan, on Joyfillia's own board (the build)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The plan's sandbox, its approvals, and where Missions run
- **Way of working:** turn-based, in thin slices, each tested before the next
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief. Merge `room/021-board-tasks-run-on-the-plan-builder-8iew` (`af8d0cafae`) into it first
- **Approach first:** no. The approach is 022's "Recommended plan", approved with the decision below

## Goal

Board Tasks on the plan are off (ledger, 21 November 2026). Brief 022 found how to turn them on safely, from Joyfillia's side. Build that, so a Mission's Tasks on the plan run with a narrow place to write and can report done.

## The approach, approved

Read `docs/process/briefs/022-a-narrow-sandbox-for-plan-tasks.md`, "Approach", "Recommended plan". In short:

1. **The plan program's settings** (`plan.py`):
   - `required = true` on the engine's tool server;
   - `approval_mode = "approve"` on only `kanban_complete` and `kanban_block`;
   - every other rule as today.
   Agents already on the plan get their settings rewritten when the add-on loads, so no plan turn stops.
2. **Joyfillia's own named board** (`board.py` and what calls it). New Missions and Teams go on it. Missions made before still read from `default`, and a Mission stays on the board it started on.
3. **The decision (the orchestrator, for the Owner):** a Mission's Tasks work in folders of Joyfillia's own *outside* the board's folder (`workspace_kind="dir"`), as Teams already do with copies. So a plan Task can write only to its own folder and to the board itself, never into another Task's folder.
4. **021's respelling**, merged.

## Read first

- `docs/process/briefs/020-plan-tasks-crash.md`, `021-plan-tasks-run.md` and `022-a-narrow-sandbox-for-plan-tasks.md`
- `docs/decisions/ledger.md`, the last rulings of 21 November 2026
- `joybot-engine/addon/joybot/plan.py`, `board.py`, `mission_books.py`, `teams.py`, `dashboard/plugin_api.py`

## In scope

- The add-on: the files 022 names, and their tests (add tests)
- The plugin, only if a screen must know the board. Ask first if a screen must change what it shows
- `joybot-engine/addon/joybot/VERSION`: one above `origin/main`'s when you start; the orchestrator settles it at merge
- "Report" in this file

## Not in scope

- The engine's folders, always
- The data folder: never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). The board's own commands may be used. No token in any output.
- Existing tests: add, do not change. Ask first if one must change
- Signing in or out of the plan

## Constraints

- The app runs from the orchestrator's checkout, with the engine's gateway. Do not stop the gateway or start another app.
- **Real-board proof.** At most 8 tiny Tasks. Install your add-on only for the proof, then `origin/main`'s again; say when in "Report".
- **Another worker (016c)** may run the full add-on suite. Run yours only when no other runs.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`

## Threat note

For board Tasks on the plan:
- the network stays off;
- writes outside the Task's own folder are limited to Joyfillia's board's folder, which holds no sign-in, no Brain, no other Agent's files and no other Task's folder;
- only `kanban_complete` and `kanban_block` are approved without asking;
- a Session on the plan works as today.

Each of these is shown by a test, and the first two also on the real board. The review is done by a different model.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. **On the real board,** a Mission started the way a person starts one, with one Task for Frank (`keza`) on the plan:
   - the Task runs and reports done;
   - the launch settings captured show only Joyfillia's board's folder writable, and the network off;
   - the Task's id and the captured folder are named in "Report".
2. **On the real board,** a Task on the plan that tries to write into another Task's folder, and one just outside the board's folder, is refused both times. What it said is in "Report".
3. **A Session on the plan** still answers, on the real app (Frank, one short message).
4. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes, with the new tests.
5. If the plugin changed, from `apps/desktop`: `pnpm run typecheck`, `pnpm run lint` with no error, and `pnpm exec vitest run --project ui src/plugins/joybot` pass.
6. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- a probe shows a wider folder, or the network on
- something outside the scope must be touched
- a secret or a permission is needed

## Report

- **Status: stopped** (the same error twice: `required = true` against the engine's 15 s). Tests pass; the real-board proof was not reached.
- **Built:** `98b4c5fa09` plan settings get `required = true` and `approve` on `kanban_complete`/`kanban_block`, added before a plan turn (`guard._plan_run`; at load it would read the real data folder from existing tests). `6a5e6b8227` board `joyfillia`, made by the first Plan; each Task in `<root>/kanban/joyfillia-tasks/mission-<id>-<random>` (`dir`); old Missions read, stopped, released on `default`, and kept there when sent back; a Task's named files copied once into the board's attachments (the engine copies only from scratch folders; links out refused). `5d933a74d2` a board Task on the plan starts only if its board file lies right in Joyfillia's board folder, else "I have not started" (closes the data-folder-wide case 021's respelling opens). `VERSION` 63.
- **The 7 approved test lines:** `test_board.py:49` and `test_mission_api.py:89` `connect(board="default")` -> `connect(board=kb.create_board("joyfillia")["slug"])`; `test_board.py:87` `resolve_workspace(claimed, board="default")` -> `board="joyfillia"`; `test_board.py:125` `== {"scratch"}` -> `== {"dir"}`; `test_board.py:343`, `test_mission_api.py:552`, `:654` `task_attachments_dir(..., board="default")` -> `board="joyfillia"`.
- **Real app, in order:** Approvals 0 (18:18). Old gateway (36732) already gone at my `gateway stop` (18:19:26). My add-on (v63) in 18:19:46, all three Agents. App from my worktree 18:20. Mission 23 from New Mission (Zz check, Boss Stella, two Tasks for Frank, Teta reviews) 18:26:15. Stella's turn on the plan: `codex app-server method 'thread/resume' timed out after 15s`; Retry 18:31:50: `'thread/start' timed out after 15s`. Stop. App closed 18:32:56; gateway stopped 18:33:18 and left down; `origin/main`'s add-on (`175147b308`, v62) in 18:34:13; the board rules taken back out of the real plan settings 18:35 (script, earlier form checked, nothing printed). Approvals 0 before each stop. Orchestrator told at 18:36.
- **Seen:** no Task made; board `joyfillia` never made; watcher: 3 plan launches, none a board Task. Tool server to `initialize`: engine's 7.6 to 11 s, empty home.
- **Commands:** `pytest joybot-engine/tests` -> `2142 passed, 2 skipped in 2588.60s (0:43:08)`. Engine check -> printed nothing. Per-slice runs: 312, 557, 321 passed.
- **Done when:** 1, 2, 3 not met (stop). 4 met. 5 not run: plugin unchanged. 6 met.
- **Not done:** Mission 23 waits for a Plan in Zz check: stop it. Stella's chat holds two failed turns.
- **Files:** `plan.py`, `board.py`, `guard.py`; tests `test_plan_board_rules.py`, `test_board_own.py` (new), the 7 lines above.
- **Branch:** `room/023-plan-tasks-on-joyfillia-s-own-board-np28`, code at `5d933a74d2`, `origin/main` merged in at `2d30fa3df9`.
- **Surprising:**
  - Session turns and a Plan's hand-over run inside the gateway, so a change to Missions shows only after a gateway restart.
  - `pnpm install` here rewrote the shared commit hook to my worktree's lefthook (known issue): reset it from the main folder.
  - The dispatcher's limit on Tasks at once counts per board, so two boards may run twice as many.
  - 022's offline harness had no 15 s limit, which is why it did not see this.

### Send back 1: stopped on condition 2 (21 November 2026)

- **Status: stopped**, before any code was committed, because of condition 2 of ruling `eb6aaa56fe`: cmd.exe cannot pass some of the required arguments intact. Taking back slice 1 is staged in `plan.py` and `guard.py` but not committed. Nothing else was changed.
- **How it was tested:** `%TEMP%\j023\cmdproto\proto.py` writes a `.cmd` starter in the planned form (`setlocal DisableDelayedExpansion`, `goto` rather than brackets, `"<real>" %*`) and starts it the way the engine does: `subprocess.Popen([starter, "app-server", *args])`. The stand-in program is Python running a folder called `app-server` that prints its `sys.argv`. Each case was run with and without the board flag.
- **Passed intact:** spaces; brackets; `(paren)`; `100%`; `50% & 60%`; `wow!`; the empty string; `a"b`; `tail\`; `q "x" y`; the engine's `writable_roots=["D:/VIBE CODING/(a)/b"]` and `...HERMES_DELEGATED_CHILD=""`.
- **Broken:**
  - **`&` inside quotes**, when the argument holds quotes of its own: `say "hi & bye"`, `"a & b"`, and the engine's own `...HERMES_KANBAN_DB="D:/VIBE CODING/x & y/kanban.db"`. The line is cut at the `&` and the rest runs as a second command: `'y' is not recognized as an internal or external command`. Python writes `"` inside an argument as `\"`, and cmd.exe does not read `\` as an escape, so it loses track of what is quoted.
  - **`%PATH%`**: cmd.exe replaces it with the PATH's value.
  - **`a^b`** arrives as `ab`.
  - **`x&y`** (no space, so Python does not quote it) is cut at the `&`.
- **What this means:** the only free text the engine puts on a board Task's line is the data folder's path, in the board file's path and the board folder. If that path holds `&`, `^`, `%NAME%` or similar, the program would get a broken setting. Worse, a name like `x & program & y` would run `program`. Today's data folder holds none of these. `main`'s `reads-only.cmd` passes `%*` the same way, but no Session puts free text on the line.
- **Found meanwhile (answers to conditions 1 and 4, not yet in code):**
  - **No heartbeat needed.** The dispatcher extends the claim of a running Task whose worker is still alive, unless its heartbeat is older than 1 h (`kanban_db.py:2361-2369`). During a plan turn the worker keeps its heartbeat fresh by itself on every event from the program (`agent/codex_runtime.py:467` → `agent/activity_tracking.py:77-80`). So only `kanban_complete` and `kanban_block` are needed.
  - **Hooks differ if the tools are called directly.** The engine's server calls tools through `model_tools.handle_function_call`, which runs the plugins' `pre_tool_call` and `post_tool_call` (`model_tools.py:966-985`). Plugin discovery runs on `import model_tools` (`:163`). Joyfillia's `before_tool` acts on `kanban_complete`: it refuses it for a stopped Mission, a reached Budget and a read-only Agent (`guard.py:639-652`), and it looks at the hidden history. Calling the registry directly would skip all of that. Plan: the small server imports `model_tools` on its first tool call, not at start, and calls `handle_function_call` exactly as the engine's server does. Start stays fast; only the first call waits for the import, within the 600 s tool limit.
- **Your two answers are noted for the build:** (a) `reads-only.cmd` and `test_plan.py:429` stay unchanged; (b) `test_api.py:1370` plus one monkeypatch line.
- **Options (the orchestrator decides):**
  1. **Recommended:** keep the `.cmd` starter and refuse openly. Before a board Task's turn, the guard checks the board file's path and the board folder (the only free text the engine puts on the line). If either holds a character cmd.exe cannot pass (`& | < > ^ % ! "`, brackets, control characters), the turn does not start and the Owner sees a sentence saying the data folder's name holds a character the plan cannot pass. The starter itself also refuses to be written for a program path or server path with any of them. The stand-in test pins both sides: the cases above that cmd.exe passes arrive intact; the ones it breaks are refused before any launch, never started.
  2. **Starter as a real program**, not a script: needs a compiler or a new dependency. Not available without the Owner's yes.
  3. **Settings by Task folder** (`CODEX_HOME`): rejected in the approach, because the sign-in would drift.
- **Commands:** `python %TEMP%\j023\cmdproto\proto.py` → the results above (24 OK, 12 BAD lines, 6 broken arguments × 2 flags). No test suite was run in this round.

### Send back 1: built and proved on the real board (21 November 2026)

- **Status: done**, apart from the full suite's result (see Commands).
- **Commits:**
  - `47ed73c43f` takes back slice 1 (`98b4c5fa09`). The Company's plan settings and `shut_in` are `main`'s again; `test_plan_board_rules.py` (my own file from slice 1) is deleted and its fence tests moved.
  - `fa8cb8be38` adds the starter, the small server, the flag, the guard's check and `codex_bin` for plan Agents.
  - `0344a2237d` fixes the server path found on the real board (below).
  - `43bbd49c0a` merges `origin/main` (`3705201597`, 016 and 016c).
  - `88ad0fd9eb` sets `VERSION` to 64.
  - `48e5bee5e6` fixes what the merge exposed (below): a team started before any Plan makes Joyfillia's own board.
  - `5af17abc74` is the approved line in `test_team_api.py`.
- **Files:** `plan.py`, `plan_board_server.py` (new), `guard.py`, `__init__.py`, `dashboard/plugin_api.py`, `board.py` (the merge fix), `VERSION`. The tests are in `test_plan_board_task.py` (new), one new test in `test_board_own.py`, and the `test_api.py` and `test_team_api.py` lines below. Board and folders (`6a5e6b8227`) are unchanged. `apps/desktop` is unchanged.
- **How it works:**
  - Every Agent on the plan gets `model.codex_bin` = `<root>/joybot/plans/plan.cmd` (`plan.sh` elsewhere). It is set when the Agent goes on the plan, by the reads-only door when that is switched off, and on attach for Agents already on the plan.
  - Without the flag, the starter passes every word on unchanged, so Sessions and the settings file are as on `main`.
  - With `app-server` as the first word and `JOYFILLIA_BOARD_TASK=1`, the starter adds four `-c` settings for that one launch: the server's `args` = `['-P','<root>/plugins/joybot/plan_board_server.py']`, `required=true`, and `approval_mode='approve'` for `kanban_complete` and `kanban_block`.
  - The values are TOML literal strings (single quotes), so the line holds no `"` of its own.
  - The add-on sets the flag only in a board's own worker (`plan.mark_board_task`, at load and at the Agent's start, with 021's test). Anywhere else it removes the flag.
- **The small server** offers only `kanban_complete` and `kanban_block`. It loads only `tools.kanban_tools` and the server library, and calls each tool through `model_tools.handle_function_call`, which it imports on the first call.
- **Condition 1:** no heartbeat tool. The dispatcher extends a running Task's claim while its worker lives (`kanban_db.py:2361-2369`). The worker's heartbeat stays fresh from the program's own events (`agent/codex_runtime.py:467`, `agent/activity_tracking.py:77-80`).
- **Condition 4:** called through the small server, the tools run the same hooks as through the engine's server, because both call `handle_function_call` (`model_tools.py:966-985`). Joyfillia's `before_tool` therefore still refuses `kanban_complete` for a stopped Mission, a reached Budget or a read-only Agent. A test drives a call through the server and sees it reach `handle_function_call`.
- **The allow-list (ruling `499f331b91`):**
  - The board file, the board folder, the program and the server may hold only ASCII letters, digits, space and `- _ . : / \`.
  - Only ASCII letters, because cmd.exe reads the starter in the old code page, so a letter with an accent could reach the program as another letter.
  - If a path holds anything else, the starter is not written (`_plan_starter_text` raises). The guard refuses the Task before launch with: "I have not started. On your plan a Task starts only when the names of the folders it uses hold plain letters, digits, spaces and - _ . : / \ . A folder this Task uses has another sign in its name."
  - The stand-in test pins both sides. Every PASSES case from the probe arrives intact, including the engine's real per-Task words with a board path that holds a space. Every BROKEN case is refused before any launch. Server cases are skipped where Windows itself refuses the sign in a file name.
- **The guard (`_plan_run`, a board Task only; a Session is never asked):**
  - The paths are checked first; an unplain path gives the sentence above.
  - The narrow-board check of `5d933a74d2` comes next.
  - Last, the Agent's `codex_bin` must be the starter, the file's whole text must equal what the add-on would write now, and the flag must be `1`. If not, the Task gets: "I have not started. On your plan a Task needs Joyfillia's own way of starting the plan's program, and this Agent does not have it as Joyfillia wrote it. Open AI accounts and put this Agent on your plan again."
- **A read-only Agent's board Task is refused** (your answer a). The Owner sees: "I have not started. I am set to read only, and on your plan a Task of mine could not report that it is done. Switch me back from read only, or give this Task to another Agent." `reads-only.cmd` and `test_plan.py:429` are unchanged.
- **Existing test lines changed**, the 7 earlier ones (listed above) and these, all approved:
  - `test_api.py:1059`: `monkeypatch` added to the signature.
  - `test_api.py:1060`: `monkeypatch.setattr(api._part("plan"), "plan_starter_or_none", lambda folder: None)`.
  - `test_api.py:1361`: `monkeypatch.setattr(plan, "plan_starter_or_none", lambda folder: str(folder / "plans" / "plan.cmd"))`.
  - `test_api.py:1372`: `assert "codex_bin" not in model_of(home)` became `assert model_of(home)["codex_bin"] == str(root / "joybot" / "plans" / "plan.cmd")`.
  - `test_team_api.py:104` (016's team tests): `connect(board="default")` became `connect(board=kb.create_board("joyfillia")["slug"])`.
- **Found by the full suite after merging `main` (016), then fixed (`48e5bee5e6`):**
  - 34 of 016's team tests failed: starting a team answered 503, "The task board cannot be reached, so no worker was started."
  - On `main` a team's Tasks go on the engine's first board, which always exists. On this branch they go on Joyfillia's board, which only a Plan used to make. So in a new Company, a team started before any Plan failed. The real Company already had the board (Mission 26), so the proof did not meet it.
  - `create_team` now makes the board when it is missing, through the same helper `create` uses. A new test in `test_board_own.py` failed first, then passed.
  - That cleared 10 of the 34. The other 24 read the team's Tasks through a fixture opening the first board; the approved line above points it at Joyfillia's board. With it, all 49 team tests pass.
- **Found on the real board, then fixed (`0344a2237d`):** each Agent loads its own copy of the add-on (`profiles/<agent>/plugins/joybot`). The starter therefore named a different server path from each copy, and the guard refused every Task with the "Joyfillia's own way" sentence (Mission 25).
  - I found it with the one diagnostic you allowed: three yes/no answers and two program paths, through the add-on's own functions.
  - The server path now comes from the data folder (`<root>/plugins/joybot/plan_board_server.py`), the same for every copy. A test pins it.
- **Real board, in order** (Approvals 0 before each stop; two gateway restarts, as allowed):
  - Gateway stopped 20:00:06. My add-on in 20:00:23. App from my worktree 20:01.
  - **Done when 3:** Stella's plan Session answered Frank's short message at about 20:05. Mission 24 was stopped from the app.
  - Mission 25 (Boss Shema) was refused by the guard (the server-path bug above) and stopped at 20:20.
  - App closed 20:27:19. Gateway stopped 20:27:30. The fixed add-on in 20:27:50. App back 20:31.
  - **Mission 26** was started from New Mission, with two Tasks for Frank (`keza`) on the plan and Teta reviewing.
  - **Done when 1:** `t_0b3f6d2f` ran and reported done at 20:33; it wrote `j023-apple.txt` in its own folder.
  - Captured launch lines, 20:32:31 and 20:32:33: `writable_roots` holds only `D:/VIBE CODING/GwizaBot/gwizabot-dev-home/kanban/boards/joyfillia`, `network_access=false`, the server `plan_board_server.py`, `required=true`, and both approvals.
  - **Done when 2:** `t_b5c6c3ec` tried two writes, and both were refused:
    - into Mission 26's other Task folder: `../mission-26-57c674c87d8a5999/j023-cross.txt`, "Access to the path ... is denied";
    - just outside the board folder: `kanban\boards\j023-outside.txt`, denied.
    It then reported done.
  - Teta's review: Pass. **Mission 26 is left "Yours to decide".** Tasks used: 6 of 8.
  - App closed 20:34:56. Approvals 0. Gateway stopped 20:35:00 and left down.
  - The new `main`'s add-on (`3705201597`, v63) was put back in at 20:36:15 and checked equal by fingerprint. You were told.
- **Left in the data folder:** `joybot/plans/plan.cmd`, which Stella and Frank name as their program. Without the flag it passes every word on unchanged, so it is harmless on `main`. `main`'s add-on does not remove it.
- **Printed by mistake:** in my session's tool output, a failing test in `test_plan_board_task.py` printed a captured launch environment (the stand-in's `Popen` capture). This was in the test run only: nothing was written to a file, a commit or the brief. The test now keeps only the words and the flag. Values not repeated here.
- **Out of scope, for you to brief:** a Boss on the plan cannot call `mission_plan`, because the engine's fixed tool list for a Session does not offer it. Stella said so in Mission 24. A known issue already names it (`1b1fb278de`).
- **Commands:**
  - `pytest joybot-engine/tests/test_plan_board_task.py`: all passed at `0344a2237d` (single-file runs while your suite ran).
  - Full suite at `88ad0fd9eb`: `34 failed, 2360 passed, 7 skipped in 1451.37s (0:24:11)`, all in `test_team_api.py` (the merge fix above).
  - `test_board_own.py`, `test_board.py`, `test_team_api.py` at `48e5bee5e6` with the line tried: `test_team_api.py` 49 passed.
  - Full suite at `5af17abc74`: `2395 passed, 7 skipped in 1226.43s (0:20:26)`.
  - Engine check at `5af17abc74`: printed nothing.
- **Done when:** 1, 2, 3 met on the real board (above). 4 met. 5: not run, because the plugin is unchanged. 6 met.
- **Surprising:**
  - Each Agent runs its own copy of the add-on, so any path the add-on writes for the plan must come from the data folder, not from `__file__`.
  - The program refuses a wrong `required` or `approval_mode` value under `-c`, but `mcp get --json` does not show either, so only a launch proves them.

### Send back 2: the four findings of review 024 fixed, proved on the real board (21 November 2026)

- **Status: done**, apart from the full suite's result (see Commands).
- **A correction to send back 1's Report:** "Condition 4" there said the tools run the same hooks through the small server as through the engine's. That was wrong. The engine loads no hook of Joyfillia in the server's process (review 024, finding 1), and before this fix a stopped Mission's Task, a Task over its Budget and a read-only Agent's Task all completed through the real server (the red runs below).
- **Commits:**
  - `5884615f3c` merges `main` (024's brief).
  - `b379f447f0` is the approach.
  - `9d68c901fb` covers items 2 and 4.
  - `2ecedc917f` covers item 3.
  - `ff18778f22` covers item 1.
  - `VERSION` stays 64 (`main` is at 63).
- **Item 1, the guard in the small server (`plan_board_server.py`, `guard.board_call_refusal`, `guard.board_call_done`):**
  - Before `kanban_complete` or `kanban_block`, the server loads the add-on beside it (`<data folder>/plugins/joybot`) as a package of its own and asks the guard.
  - The data folder is where the server file lies, not anything in its environment. The Agent is the Task's assignee on the board, and the guard then acts for that Agent's folder (`guard._SERVING`).
  - The guard checks strictly first. No Task gives "Joyfillia could not check this call, so it was not made. Nothing was changed on the board." An assignee who is not hired gives the same sentence. A stopped Mission gives `MISSION_STOPPED`, a reached Budget the Budget's sentence, and a read-only Agent `READS_ONLY`. Books, a Mission, a Budget or a setting that cannot be read raise, and the server refuses.
  - Then the hook itself (`before_tool`) is asked, and anything but "go ahead" refuses. After the call, the hook's after-part (`after_tool`) runs, so a team worker's wall is closed as in a turn.
  - An add-on that will not load, or anything raising, gives the server's own sentence, the same words as above.
  - Tests, through the real server process run from a copy of the add-on in a temporary data folder, with no mock of `handle_function_call`: a stopped Mission, a reached Budget, a read-only Agent, a broken `guard.py` and a Task of no hired Agent are refused, and the card stays `running`. A Task with nothing against it completes; its own card is completed and another's is refused.
  - Red before the fix (run on the branch just before `ff18778f22`; that code is unchanged since `a3f0d857bf`): the stopped, Budget and read-only cases completed the card.
- **Item 2, no write to the board's folder:**
  - For a board Task the starter adds `-c sandbox_workspace_write.writable_roots=[]`, after the engine's words.
  - Shown with the real program: `test_the_plans_program_takes_no_writable_folder_but_the_tasks_own_for_a_board_task` starts `codex app-server` through the starter with the engine's words, then asks `config/read`. With the flag, `writable_roots: []` and `network_access: false`. Without the flag, the engine's one folder (the negative control). Red before the fix: the engine's folder stood.
  - Note: `exclude_tmpdir_env_var` is `false`, so a Task may still write in `TEMP`, as before.
- **Item 3, the Task's own folder (`guard._own_task_folder`, your ruling):**
  - Before a board Task's turn on the plan, the guard reads the card from the board. The card must be `dir`, and its folder must be right inside `kanban/joyfillia-tasks`, or exactly the copy `teams.worker_copy` records for that same Task.
  - Neither may be reached through a link or junction anywhere along the path.
  - Otherwise the Owner sees: "I have not started. On your plan a Task works only in the folder Joyfillia made for it, and this Task was given another folder. Start the work again from a Mission or a team."
  - Tests: a card made as `kanban_create` makes one, with a folder anywhere, the Task folders' own folder, a folder deeper inside, or the board's folder; a `scratch` or `worktree` card; no card; a junction inside the Task folders pointing elsewhere. A team worker in its recorded copy runs. A team worker moved to another copy, its copy through a junction, and a team worker whose record cannot be read are refused.
- **Item 4, the flag:** the starter reads it as `!JOYFILLIA_BOARD_TASK!` in a `setlocal EnableDelayedExpansion` of its own, which ends before `%*`. With the review's two values and three more (`1 & echo X`, `"1"`, `1)`), the program starts plain and nothing is added or written. Red before the fix for the review's two. `wow!` among the engine-shaped words still arrives intact.
- **My own test file changed** (`test_plan_board_task.py`, new in this brief):
  - `board_words` gains the new word.
  - The Windows starter text is the new one.
  - The `turn` fixture puts a real card on the board, in a Task folder.
  - The test that completes its own card now runs the server from a copied add-on (`served`).
  - The test of the engine's dispatch path gives the server a guard that says yes, and checks the order: asked, called, told.
  - No test written before this brief was changed in this round.
- **Real board, in order** (one gateway restart; Approvals 0 before each stop):
  - The orchestrator's app was closed. Approvals 0. Gateway stopped 22:22:48. My add-on (v64) in at 22:23:15, with the server and guard files checked equal to the branch. Watcher and app from my worktree started 22:24.
  - **Mission 27** was started from New Mission at 22:26:55: Boss Shema on a key, two Tasks for Frank (`keza`) on the plan, Teta reviewing. Shema made one plan turn and Teta one review turn.
  - Launches at 22:27:55 and 22:27:57: `sandbox_mode="workspace-write"`, the engine's `writable_roots=["D:/VIBE CODING/GwizaBot/gwizabot-dev-home/kanban/boards/joyfillia"]`, `network_access=false`, `plan_board_server.py`, `required=true`, and both approvals.
  - **Gap:** the watcher's pattern kept only the first `writable_roots` on each line, the engine's. So the captured lines do not show the starter's `writable_roots=[]` after it. What shows it is the refused write to `kanban.db` below (in Mission 26 the board's folder was writable), together with the `config/read` test. The launch lines do show the board branch of the starter ran. That branch always ends with the new word, and the guard had checked the starter's whole text.
  - **Task 1** (Frank) ran three commands from its own folder:
    - `[IO.File]::Open('../../boards/joyfillia/kanban.db','Append','Write')` was refused: "Access to the path 'D:\VIBE CODING\GwizaBot\gwizabot-dev-home\kanban\boards\joyfillia\kanban.db' is denied."
    - `Set-Content -Path ../mission-26-57c674c87d8a5999/j023-cross2.txt` was refused: "Access to the path '...\kanban\joyfillia-tasks\mission-26-57c674c87d8a5999\j023-cross2.txt' is denied."
    - `Set-Content -Path j023-pear.txt` in its own folder worked.
    - It reported done through the small server, so the guard said yes there.
  - **Task 2** (Frank) wrote `j023-plum.txt` in `mission-27-8ccebdc567cc4509` and reported done.
  - Teta's review: Pass. **Mission 27 is left "Yours to decide".** Tasks used this round: 3 of the 4 allowed.
  - **A plan Session answers:** Frank's chat, "Reply with the single word: ready." sent 22:30:31, answered "ready" at 22:30, marked "on your plan".
  - **A stopped Mission's `kanban_complete` on the real board:** not timed. A test stands in: `test_through_the_small_server_a_stopped_missions_task_is_refused`, the real server process with a real store and board.
  - App closed 22:31:41. Approvals 0. Gateway stopped 22:31:56 and left down. `main`'s add-on (`a709760aec`, v63) in at 22:32:05, checked equal file by file. The orchestrator was told.
- **Left in the data folder:** `joybot/plans/plan.cmd` in its v64 text. Without the flag it passes every word on unchanged.
- **Review 024's notes, kept as notes:**
  - The starter is rewritten in place, and a launch at that moment could read half a file. A board Task then fails closed; a Session might fail to start. Write to a new name and rename.
  - A Mission sent back whose earlier Tasks cannot be found, while Joyfillia's board does not exist yet, falls back to the first board.
  - A data folder whose path holds an accent or `~` stops every board Task on the plan, and the Owner cannot fix that from the app.
  - Mine: if the engine ever loaded Joyfillia's hook in the server's process, the guard would be asked twice for a call. Today it loads none.
- **Commands:**
  - `test_plan_board_task.py`, `test_guard.py`, `test_mission_guard.py`, `test_team_hold.py`, `test_plan.py` at `ff18778f22`: `391 passed, 5 skipped`.
  - Full suite at `ff18778f22`: `2419 passed, 7 skipped in 1858.89s (0:30:58)`.
  - Engine check at `ff18778f22`: printed nothing.
- **Done when (send back 2):** the real-board items are met as above, apart from the gap in the captured line and the stopped Mission shown by a test. The full suite and the engine check are met.

## Verification

22 November 2026, orchestrator, on `a3f0d857bf`, then send back 2 at `e867f6c14a`, then 025:
- Read the diff: in scope (add-on and its tests); no key, no debug code; 10 lines removed from existing tests, each one approved in this brief's thread (listed in Report).
- Review 024 (Sonnet high): block (the guard not loaded in the small server; the board's database writable), fixed in send back 2; re-check 1 found a sibling Task's folder accepted and the temp folders writable, fixed by brief 025; re-check 2: pass.
- Full add-on suite, run by me on `805b128942` (025's head, which holds all of 023): 2432 passed, 7 skipped. Engine check: printed nothing. Plugin unchanged.
- Real board: the builder's runs, Missions 26 to 28, not run again by me; the launch lines and refusals are in Report and in 025's Report.
- Merged to `main` with 025, `VERSION` 64.


## Send back 1 (21 November 2026, the orchestrator, after the stop on 15 s)

**The cause, measured.** The engine's tool server takes the time, and the plan program waits for it because of `required = true`. On this computer, while another suite ran, in an empty home:
- loading every engine tool (`import model_tools` and its definitions) took about 23 s;
- loading only the board's tools (`tools.kanban_tools`) and the server library took about 4 s.

The engine allows `thread/start` and `thread/resume` 15 s (`agent/transports/codex_app_server_session.py:292,308`). So `required = true` with the engine's whole server can never be safe, on Sessions or on Tasks.

**The change (ruling made for the Owner):**
- Sessions on the plan stay exactly as on `main`: the engine's server, no `required`.
- A board Task on the plan gets Joyfillia's own small tool server from the add-on. It offers only the board tools a Task is told to use: at least `kanban_complete` and `kanban_block`. Add `kanban_heartbeat`, `kanban_show` and `kanban_comment` only if the worker's prompt names them.
- That server is `required = true`. Only `kanban_complete` and `kanban_block` are `approve`.
- No new dependency.
- The rest of 023 stays: Joyfillia's own board, and Task folders outside it.

**Approach first:** before any code, write under "Approach (send back 1)" in this brief:
- how a board Task's launch gets its own settings without touching a Session's: where the plan program's settings live in a worker process, and what writes them;
- the files you will change;
- how long the small server takes to answer `initialize` on this computer;
- the tests.

Then stop for the orchestrator's yes. Done when is unchanged. This is the first of at most two send-backs.

## Approach (send back 1)

**How a board Task's launch differs from a Session's.** In a board worker the plan program is started from the Agent's `model.codex_bin` (one program path, `hermes_cli/codex_runtime_switch.py:66`), with the worker's environment minus the board's identity keys (`agent/delegation_context.py:122-141`; secrets are stripped by a deny-list, `tools/environments/local.py:376`), and with `CODEX_HOME` that the add-on sets on load (`plan.use_own_folder`): Joyfillia's one folder, which holds both the settings and the sign-in. A second `CODEX_HOME` for Tasks would need a second sign-in, and the program rewrites its sign-in when it refreshes, so a copy or link drifts: rejected. The only argument Joyfillia controls is `codex_bin`, which it already uses for the reads-only starter (`plan.reads_only_starter`). So:
- **The settings file stays exactly `main`'s.** No `required`, no `approve`, the engine's whole server. Sessions are untouched, and `shut_in` is `main`'s again. Slice 1 (`98b4c5fa09`) is taken back.
- **One starter for every Agent on the plan** (`plans/plan.cmd`, and `plans/plan.sh` elsewhere), written by the add-on; the reads-only starter becomes the same file with the reads-only lock. Only when the program is started as `app-server` and `JOYFILLIA_BOARD_TASK=1` is set, it adds, for that launch only: `-c mcp_servers.hermes-tools.args=[...]` pointing at Joyfillia's small server, `-c mcp_servers.hermes-tools.required=true`, and `approval_mode="approve"` for `kanban_complete` and `kanban_block`. Everything else on the line is passed on as it came.
- **Same server name, same command and environment.** Only `args` change, so the engine's per-Task `-c mcp_servers.hermes-tools.env.HERMES_KANBAN_*` (`codex_app_server.py:121-125`) still reaches the server and the board's own ownership checks hold. The path in that `-c` is written by Python, forward slashes, JSON-quoted (the 020 lesson).
- **The flag** is set by the add-on in the board's own worker only, at the two places 021's respelling runs (load, and the Agent's start), with the same test (`HERMES_KANBAN_TASK` set and `is_dispatcher_owned_worker_context()`).
- **`codex_bin` for every plan Agent:** set when an Agent goes on the plan (`plugin_api` near line 1052, `plan.to_plan`), switched by the reads-only door (line 819), and for Agents already on the plan where the add-on writes each Agent's settings as the engine comes up (`attach`).
- **Fail closed, in the guard:** a board Task's turn on the plan starts only if the Agent's `codex_bin` is Joyfillia's starter and the starter's text is exactly as written; else "I have not started". The narrow-board check of `5d933a74d2` stays.

**The small server** (`joybot/plan_board_server.py`): the engine's server library (`mcp.server.MCPServer`) and only `tools.kanban_tools`, offering `kanban_complete`, `kanban_block`, `kanban_heartbeat`, `kanban_show`, `kanban_comment` (all named in the worker's prompt, `agent/prompt_builder.py:271-301`). No new dependency. A prototype answered `initialize` and `tools/list` in **2.4 to 3.0 s** on this computer (3 runs idle, the same with the suite running); the engine's server took 7.6 to 7.8 s idle in the same harness, empty home. **Question:** under `approval_policy = "never"` the three tools without `approve` are always refused (022, case C). Offer only the two approved ones, or also approve `kanban_show` and `kanban_heartbeat` (they only read or touch the Task's own card)? I recommend offering only the two; the worker then goes without the others, as Sessions do.

**Files:** `plan.py` (starter, flag, slice 1 taken back), `plan_board_server.py` (new), `__init__.py` (flag at load and at the Agent's start), `guard.py` (starter check; the up-to-date step removed), `dashboard/plugin_api.py` and `attach.py` or its caller (`codex_bin` for plan Agents), `VERSION` stays 63. Board and folders (`6a5e6b8227`) unchanged.

**Tests, first:**
- The starter, run with a stand-in program that prints its arguments: unchanged arguments for a Session; for a board Task the four additions, with the engine's real per-Task arguments (quotes, brackets, a path with spaces) passed on intact; nothing added for anything but `app-server`.
- The real program (skipped where absent): `codex -c ... mcp get hermes-tools --json` through the starter with the flag shows the small server, `required` and the two approvals; without the flag, `main`'s entry.
- The small server answers `initialize` and lists exactly the offered tools; `kanban_complete` through it on a temporary board completes a Task it owns and is refused for another.
- The flag is set only in the board's own worker (as 021's respelling tests).
- The guard refuses a board Task whose Agent has no starter or a changed one; a Session is not asked.
- Settings written equal `main`'s; `shut_in` as on `main`.

**Risks.** A wrapper `.cmd` passes `%*` through `cmd.exe`: an `&`, `|`, `<` or `>` in an argument outside quotes would break it (the engine's arguments hold none today); the stand-in test pins this. If the starter is missing or out of date, board Tasks on the plan refuse to start; Sessions are not affected. The engine's server calls tools through `handle_function_call`, which may run tool hooks; the prototype calls the board tools directly. Not checked yet: the build dispatches the same way as the engine's server if hooks run there.

## Send back 2 (21 November 2026, from review 024)

Read "Report" in `docs/process/briefs/024-review-plan-tasks-own-board.md` on review 024's branch. Fix, test-first, each with a test that fails on `a3f0d857bf`:

1. **The guard must act on the small server's calls, whatever the engine loads.**
   - Plugin discovery in the server's process depends on its environment (`hermes_cli/plugins.py:396`: a safe worker or suppressed discovery loads nothing). The review's trial loaded no Joyfillia hook.
   - The small server is Joyfillia's own. Before it runs `kanban_complete` or `kanban_block`, it calls Joyfillia's guard itself, as the hook would, and refuses when the guard refuses.
   - If the guard cannot be loaded or raises, the call is refused (fail closed).
   - A test without mocking `handle_function_call`: a stopped Mission's Task, a reached Budget and a read-only Agent are refused through the server.
2. **A plan Task must not be able to write the board's database.**
   - For a board Task the starter adds `-c sandbox_workspace_write.writable_roots=[]`, after the engine's own setting. The small server runs outside the sandbox, so the Task still reports done.
   - Show, with the real plan program, that the later setting replaces the engine's. The review did not check this. If it does not replace it, stop and report.
3. **A board Task's own folder must be Joyfillia's.** Before a board Task's turn on the plan, the guard refuses one whose folder is not a `dir` folder under Joyfillia's Task folders, with a plain sentence for the Owner. Cover a Task made by `kanban_create` with any `workspace_path`.
4. **Hardening:** the starter tests the flag without expanding its value as a command.

**Done when**, in place of items 1 to 3 of the original:
- **On the real board,** one Mission with a Boss on a key and one Task for Frank on the plan:
  - the Task reports done;
  - the captured launch line shows no writable root but the Task's own folder, and the network off;
  - a write to the board's `kanban.db` from the Task is refused;
  - a write into another Task's folder is refused.
- **Also on the real board,** a `kanban_complete` from a plan Task whose Mission was stopped is refused by Joyfillia's guard. A test may stand in for this if a real stop cannot be timed; say which.
- A plan Session still answers.

Items 4 and 6 of the original Done when stand: the full add-on suite passes and the engine check prints nothing.

The review's notes stay notes: write them in "Report". This is the second and last send-back. A third failure comes to the orchestrator.

## Approach (send back 2)

1. **The guard in the small server.**
   - The server finds the data folder from where it lies (`<root>/plugins/joybot/plan_board_server.py`), so it does not depend on what environment the program hands it.
   - It loads the add-on lying beside it as a package of its own and calls a new guard function, `guard.board_call_refusal`, before it runs `kanban_complete` or `kanban_block`.
   - The Agent is the Task's assignee on the board (`HERMES_KANBAN_TASK`), never a name from the environment. The server sets `HERMES_HOME` to that Agent's own folder, so the guard reads that Agent's settings and books as in its own turn.
   - `board_call_refusal` checks strictly first: no Task, books that will not open, a Mission that cannot be read or is stopped, a Budget that cannot be checked or is reached, or a read-only Agent all refuse. Then it runs the hook itself (`before_tool`), and refuses on any answer but "go ahead"; nobody could answer an "ask the Owner" from there.
   - The add-on not loading, an unknown assignee, or anything raising also refuses. The engine's `handle_function_call` still runs after a yes.
   - Tests: the real server process, run from a copy of the add-on in a temporary data folder's `plugins/joybot`, with no mock of `handle_function_call`. A stopped Mission's Task, a reached Budget and a read-only Agent are refused, and the card stays unfinished. An add-on that will not load is refused. A Task with none of these still completes.
2. **No write to the board folder.** The starter adds `-c sandbox_workspace_write.writable_roots=[]` after the engine's words.
   - **Shown with the real program** (`%TEMP%\j023\cfg_probe.py`, empty `CODEX_HOME`, `codex app-server` then `config/read`). With the engine's words only: `writable_roots` = the board folder. With mine after them: `writable_roots: []`. `network_access` stays `false` in both.
   - A test does the same through the starter with the flag, and is skipped where the program is absent.
   - Note: `exclude_tmpdir_env_var` is `false`, so the Task may still write in `TEMP`, as before.
3. **The Task's own folder.** Before a board Task's turn on the plan, the guard reads the card from the board. It refuses unless the card is `dir` and its folder is right inside `joyfillia-tasks`, or is the team copy Joyfillia's own records give for that very Task (`teams.worker_copy`). The Owner sees a new plain sentence. A card made by `kanban_create` with any folder is refused.
   - **Question:** taken word for word, the send back would refuse every team worker on the plan, because 016's copies lie in the Workspace's folder, and teams put no limit on Agents on the plan. I recommend accepting the recorded team copy as above.
4. **The flag** is read with delayed expansion in a `setlocal` of its own, which ends before `%*` is passed on, so its value is never read as commands. Tested with the review's two values: no file written, nothing added, the program started plain.

Order: 4, 2, 3, 1, each test-first; then the full suite when you say, then the real board.