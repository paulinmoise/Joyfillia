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

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)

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
