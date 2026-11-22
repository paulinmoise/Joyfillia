# 026: a Boss on the plan can make a Plan

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. What tools an Agent on the plan gets, and the plan's settings
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes. Write it under "Approach" and stop for the orchestrator's yes before any code

## Goal

A Mission whose Boss is on the plan never gets a Plan. On 21 November 2026, Stella (the Chief of Staff, on the plan) was the Boss of Mission 24. She said `mission_plan` "isn't available in this session". On the plan an Agent gets only the engine's fixed list of tools (`agent/transports/hermes_tools_mcp_server.py`, `EXPOSED_TOOLS`), and Joyfillia's own tools are not on it. Make a Boss on the plan able to hand over a Plan, as a Boss on a key does.

## What is known

- **The small server pattern.** Briefs 023 and 025 gave a board Task on the plan a small tool server of Joyfillia's own (`joybot/plan_board_server.py`). It is added per launch by Joyfillia's starter (`plans/plan.cmd`), only when a flag is set. It is `required`, and its calls go through Joyfillia's guard. Read `docs/process/briefs/023-plan-tasks-on-joyfillias-own-board.md` and `025-plan-tasks-two-gaps.md`, Reports and Approaches.
- **The 15 s limit.** The engine gives a plan turn 15 s to start (`agent/transports/codex_app_server_session.py:292,308`). A `required` server must answer well inside that. The engine's whole server took 7.6 to 23 s, so it must never be `required`.
- **Where a Boss's turn runs.** Session turns and a Plan's hand-over run inside the engine's gateway, which loads the add-on when it starts (known issue: "A change to Missions shows only after the engine restarts").
- **Which tools a Boss needs.** At least `mission_plan` (`joybot/missions.py:362`). Find whether a Boss also needs others, such as reading the Workspace's Members, the roadmap, or a team's split, and name them.

## Questions the approach must answer

1. How does a Boss's planning turn on the plan reach a Joyfillia tool? Options to weigh:
   - the same starter, with a second flag for a Boss's turn, adding a small server of Joyfillia's offering `mission_plan`;
   - Joyfillia's server always offered, but not `required`, to every plan Session;
   - another way you find.
2. How is the flag set only for the right turn, and not by an Agent, a Task's text or a Session?
3. Is `mission_plan` asked through Joyfillia's guard, and is it approved without asking? Who could call it?
4. What a Session on the plan gets today stays the same, except for what you name.
5. How long the server takes to answer `initialize` on this computer.
6. The files, the slices, the tests, the real-app proof.

## In scope

The add-on and its tests (add tests). The plugin only if a screen must change; ask first. `VERSION`: one above `origin/main`'s. "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always.
- The data folder: never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). The board's own commands may be used. No token in any output.
- Existing tests: add, do not change. Ask first if one must change.
- Signing in or out of the plan.

## Constraints

- The app and the gateway are the orchestrator's. Tell it before a real-app proof, so it closes its app. At most 2 gateway restarts, with Approvals checked empty before each. Put back `main`'s add-on at the end.
- At most 4 tiny Tasks and 1 Mission on the real app.
- Run the full add-on suite only when the orchestrator says no other runs.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile` only if `node_modules` is missing. After it, tell the orchestrator: it rewrites the shared commit hook (known issue).
- A test must never print or keep the process environment.

## Threat note

- A Boss on the plan gains only the tools named in the approach, not the engine's others.
- `mission_plan` keeps every check it has on a key: the Boss, the Mission, the Workspace's Members, the Budget.
- No Agent can set the flag, and no Task's text can reach the launch.
- The plan's sandbox for a Session is unchanged.
- The review is done by a different model.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. **On the real app,** a Mission started from New Mission with Stella (on the plan) as Boss gets a Plan that the Owner sees and can accept. The Mission's number and the Plan's Tasks are named in "Report".
2. A Session on the plan with Frank still answers.
3. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes, with the new tests.
4. If the plugin changed: `pnpm run typecheck`, `pnpm run lint` with no error, and `pnpm exec vitest run --project ui src/plugins/joybot` pass.
5. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the only way needs the engine changed
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, then stops.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)

## Send back 1 (22 November 2026, from review 028, commit `21cd6884f4`)

Test-first, each test red on `909cca9447`:
1. `shut_in` says "not shut in" when the `joyfillia` entry is in the settings but `plan_session_server.py` is missing (`plan.py:460`, `522`). Add the tests for a missing server and a slow server, as the brief's constraints asked.
2. A Budget that cannot be read inside the `mission_plan` hook refuses the call, as the board path does (fail closed).
3. Settle whether a Helper's own plan program would reach the server as its parent, with one test or a reading of `delegate_task`. If it could, refuse a Helper.

The review's other notes go in "Report". No real-app run unless a fix changes what a Session meets. This is the first of at most two send-backs.
