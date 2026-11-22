# 027: a Budget for one Mission, and problems to the Chief of Staff (stage 3, phase 6)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Budgets and the guard
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes. Write it under "Approach" and stop for the orchestrator's yes before any code

## Goal

Stage 3, phase 6, as approved on 21 November 2026 (`docs/plan/stage-3-design.md`, items 8 and 9; `docs/plan/stage-3-plan.md`, phase 6):

- **8. A Budget for one Mission.** Set in the dialog "Split this into workers", $2.00 unless changed, as drawn on `design/screens/JF-12-set-up-a-team.png` ("Budget for this Mission"). Work on a key counts against it; work on a plan counts as runs. When it is reached, every worker of that Mission pauses and the Owner is asked, as with the Company's Budget.
- **9. Problems go to the Chief of Staff.** A worker whose run fails or stalls is tried once more. If it fails again, the Chief of Staff says so in plain words in Needs you, and says whether it can try another way or what only the Owner can fix.

## Read first

- `docs/plan/stage-3-design.md` and `stage-3-plan.md`, phase 6
- `joybot-engine/addon/joybot/budget.py`, and where `guard.py` checks the Company's and an Agent's Budgets
- How a Mission is made from the dialog: `screens/SplitDialog.tsx`, the team door in `dashboard/plugin_api.py`, `teams.py`, `board.py`
- How the board retries a Task and parks it (the engine's dispatcher: read only), and how Needs you is fed today
- The ledger, 20 and 21 November 2026, on Budgets and runs on a plan

## Questions the approach must answer

1. Where a Mission's Budget is kept, and how a Task finds its Mission's Budget.
2. How spend on a key is counted per Mission, and what "runs" on a plan are and how many the Budget allows. If the design leaves this open, propose it.
3. What "pauses" means for a worker already running, and for one waiting to start; and how the Owner raises the Budget or stops.
4. How a second failure is told apart from the first, so one line reaches Needs you and not two; and who writes the Chief of Staff's words (an Agent turn, or a fixed sentence). Prefer the cheapest that meets the design.
5. That the Company's and an Agent's Budgets still hold, as today.
6. The dialog's new row, as drawn. Missions made before have no Mission Budget: what then.
7. Files, slices, tests, the real-app proof.

## In scope

The add-on and its tests, the plugin's dialog and what shows a paused Mission, the store migration if one is needed (the store is at 14 on `main`, from 025), `VERSION` one above `origin/main`'s. "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always.
- The data folder: never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). The board's own commands may be used. No token in any output.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Anything on screen not drawn on JF-12 or already built: ask first.

## Constraints

- Another builder (026) works on the plan's tools at the same time. If you both must change the same function, say so in the approach.
- The app and the gateway are the orchestrator's. Tell it before a real-app proof, so it closes its app. At most 2 gateway restarts, Approvals checked empty before each. Put back `main`'s add-on at the end.
- On the real app, Workers on a key cost money: at most 2 Missions, each with tiny Tasks and a Budget of a few cents.
- Run the full add-on suite only when the orchestrator says no other runs.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`, then tell the orchestrator: it rewrites the shared commit hook (known issue).
- A test must never print or keep the process environment.

## Threat note

- A worker cannot raise or remove its Mission's Budget, or escape it by its tool calls.
- A Budget that cannot be read holds the Mission's workers (fail closed) and says so.
- The Company's and an Agent's Budgets are never loosened.
- The review is done by a different model.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. Tests: a Mission over its Budget is held while the Company's and an Agent's Budgets still hold; a Task failed twice raises one line for the Chief of Staff, not two.
2. **On the real app,** a Mission with a Budget of a few cents pauses and asks the Owner; a picture of the dialog's Budget row and of the question, saved under `%TEMP%\jf-checks\027-*.png`, named in "Report".
3. **On the real app,** a worker made to fail twice reaches the Chief of Staff in Needs you; a picture.
4. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes.
5. From `apps/desktop`: `pnpm run typecheck`, `pnpm run lint` with no error, and `pnpm exec vitest run --project ui src/plugins/joybot` pass.
6. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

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
