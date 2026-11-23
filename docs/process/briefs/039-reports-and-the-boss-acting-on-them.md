# 039: reports, and the Boss acting on them (stage 3, phase 5)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It sends messages into a Boss's conversation by itself, which spends, and it touches Missions
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes. Write it under "Approach", commit it, and stop for the orchestrator's yes before any code

## Goal

Stage 3, phase 5, as approved on 21 November 2026 (`docs/plan/stage-3-design.md`, item 3; `docs/plan/stage-3-plan.md`, phase 5): a worker's report reaches the Boss's conversation. With "acts on reports by itself" on, the Boss goes on by itself, at most 6 times an hour; the next report waits above the message box. With it off, each report waits for the Owner's click. A switch per worker says whether it reports at all. Workers are kept as Sessions when the Boss steps down.

The two questions. Today's problem: a team's workers finish and the Boss never hears of it. The next change: the plan says "what reacts by itself looks at a Mission's state from the plugin every 10 seconds while the app is open". Phase 6's problems to the Chief of Staff (027, on `main`) already react to a Mission's state, and stage 5's Loops and Inbox will too. Find what 027 built, and put the watching in one place that owns it, with a clock that tests can drive, so the next thing that reacts is a few lines and not a second timer. The cap of 6 an hour is a rule about spending without the Owner: say which module owns it and why it cannot be got round from the screen.

## Read first

- `docs/plan/stage-3-design.md` and `stage-3-plan.md` (phase 5, and "Where the code goes")
- The ledger, 21 November 2026: the ruling on phase 4's dialog (the "acts on reports by itself" switch and the "reports to" line were left out of `screens/SplitDialog.tsx` until this phase) and 22 November on 027
- `design/screens/JF-02-team-terminal.png` and `JF-12-set-up-a-team.png`: what is drawn for reports, the switch and the waiting report
- The plugin: `team/` (all of it), `shell/TeamPanes.tsx`, `shell/Sessions.tsx`, `screens/SplitDialog.tsx`, `send.ts`, `chat/queue.ts`, `missions/`
- The add-on: `teams.py`, `missions.py`, `mission_books.py`, `board.py`, the team doors in `dashboard/plugin_api.py`
- `docs/process/briefs/016-a-session-becomes-a-boss.md` and `027-a-budget-for-one-mission.md`, their "Approach" and "Report"

## Questions the approach must answer

1. What a worker's report is (what it did, which files) and where it is read from. Is it there today when a board Task completes, on a key and on the plan?
2. Where the watching lives and what owns the cap of 6 an hour; what survives the app closing and opening (a report must not be sent twice, and none may be lost).
3. How a report enters the Boss's conversation: with the switch on (a message sent for the Owner, marked as a report so the Owner sees it was not typed by him) and off (a line that waits for his click). What the Boss is told it may do with it.
4. What it costs: each report the Boss acts on is a paid turn or a run on the plan. How the Mission's Budget (027) and the Company's Budget hold it.
5. The switch per worker and the switch on the Boss: where they are kept, what the dialog and the list show, exactly as drawn. Anything not drawn: say so and propose the smallest thing that follows the built screens; do not invent a new look.
6. "Workers are kept as Sessions when the Boss steps down": what stepping down is today, and what is listed after.
7. Files, slices, tests, the real-app proof. Which files you share with phase 8 (brief 040 runs at the same time in `chat/NewSession.tsx`, `screens/Home.tsx`, `history_copies.py`) and with 016b.

## In scope

The plugin (`apps/desktop/src/plugins/joybot/`), the add-on and its tests, a store step if one is needed, `VERSION` one above `origin/main`'s (the orchestrator may renumber it at the merge). "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment, and only if the approach said so.
- The data folder: never read, copied or printed. No token in any output.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings.

## Constraints

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files and the joybot vitest project freely; ask before the full add-on suite. The real-app proof (Done when 2) is run by the orchestrator, or by you when it says so.
- **Set up first** (only after the approach is approved), in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`, then say so in your report: it rewrites the shared commit hook (known issue).
- A test must never print or keep the process environment.

## Threat note

- A worker's report is text written by an Agent. It reaches the Boss as data: it cannot switch "acts by itself" on, raise the cap, or change which worker reports.
- The cap cannot be passed by closing and opening the app, by two windows, or by many workers ending together.
- With the switch off, nothing is sent without the Owner's click.
- A report that cannot be read is shown as such and nothing is sent.
- The review is done by a different model.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. Tests with a clock that the test drives: the seventh report in an hour waits; with the switch off nothing is sent; a report is sent once across a restart of the watcher; a worker whose switch is off sends none.
2. **On the real app,** a finished worker's report appears in the Boss's conversation; a picture under `%TEMP%\jf-checks\039-*.png`, named in "Report" or in "Verification".
3. From the root: `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes (when the orchestrator gives the turn).
4. From `apps/desktop`: `pnpm run typecheck`, `pnpm run lint` with no new error, `pnpm exec vitest run --project ui src/plugins/joybot` pass.
5. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the only way needs the engine changed
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
