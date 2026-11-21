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
