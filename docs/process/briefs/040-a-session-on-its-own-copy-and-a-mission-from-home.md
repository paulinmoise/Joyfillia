# 040: a Session on its own copy, and a Mission from Home (stage 3, phase 8)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It runs an Agent in a copy of a Workspace's folder and merges it back
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes. Write it under "Approach", commit it, and stop for the orchestrator's yes before any code

## Goal

Stage 3, phase 8, as approved on 21 November 2026 (`docs/plan/stage-3-design.md`, items 5 and 10; `docs/plan/stage-3-plan.md`, phase 8):

- **A Session on its own copy.** Under a new Session's message box a chip offers "In the folder" or "On a copy" (described in the design's table of screens: one more chip beside "On your plan" on the approved drawing of a new Session, `design/screens/JF-07-new-session.png`). On a copy, the Agent tries something without touching the real folder; "Merge into the folder" or "Throw it away" closes it.
- **A Mission from the box on Home.** The box sends to the Chief of Staff as today. When what is asked is a job for a team, the Chief of Staff answers with a card: "This is a job for a team. Start a Mission in <the Workspace>?", with the split proposed. Nothing starts, and nothing is paid for, until the Owner presses it.

The two questions. Today's problem: both are missing. The next change: copies, the hold on a copy, the wall and merging back already exist for a team's workers (`history_copies.py`, `teams.py`, `worker_wall.py`, the guard). A Session on a copy must use the same module and the same hold, as a team of one or as a second caller of the same functions, and not a second way of making and merging copies. The card on Home must reuse the proposal a Session's split already uses (`team/proposal.ts`, `screens/SplitDialog.tsx`), not a second proposal format. Say in the approach which module owns each rule.

## Read first

- `docs/plan/stage-3-design.md` and `stage-3-plan.md` (phases 2, 4 and 8)
- The ledger, 21 November 2026: the rulings on copies, the hold on a worker's copy, the wall, merged copies with ignored files, "Throw this away"
- `docs/process/known-issues.md`: "What the wall for workers does not see", "The engine's tidy-up can archive a copy"
- The add-on: `history_copies.py`, `teams.py`, `worker_wall.py`, `guard.py` (how a worker is held to its copy), `folder.py`, the doors in `dashboard/plugin_api.py`
- The plugin: `chat/NewSession.tsx`, `chat/AsksFirst.tsx`, `sessions.ts`, `send.ts`, `team/` (all of it), `screens/SplitDialog.tsx`, `screens/Home.tsx`, `home.ts`, `shell/SaveAndShare.tsx`
- `design/screens/JF-04-home.png`, `JF-07-new-session.png`, `JF-02-team-terminal.png` (the clash card)
- `docs/process/briefs/010-copies-and-merge.md` and `016-a-session-becomes-a-boss.md`, their "Report"

## Questions the approach must answer

1. How a Session's Agent is made to work in a copy: the Session's folder is the copy from its first message. How the guard holds it there, on a key and on the plan, and what the wall does for it.
2. Where "this Session is on a copy" is kept, what the list and the Session show, and what happens to the copy when the Session is closed, the app is restarted, or the Owner never merges.
3. "Merge into the folder" and its clash: the same card and the same rules as a team's merge. "Throw it away" with the Owner's yes.
4. The chip: its place and words beside the chips already built under the box. Anything not drawn: the smallest thing that follows the built screens.
5. The card on Home: how the Chief of Staff's answer becomes a card (a tool the Chief of Staff calls, as `mission_plan` and the split proposal do, or a marked answer). That nothing starts until the press; what the press opens (the built dialog, filled in) and in which Workspace.
6. Files, slices, tests, the real-app proof. Which files you share with phase 5 (brief 039 runs at the same time in `team/`, `shell/TeamPanes.tsx`, `shell/Sessions.tsx`, `screens/SplitDialog.tsx`).

## In scope

The plugin (`apps/desktop/src/plugins/joybot/`), the add-on and its tests, a store step if one is needed, `VERSION` one above `origin/main`'s (the orchestrator may renumber it at the merge). "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment, and only if the approach said so.
- The data folder: never read, copied or printed. No token in any output.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings.

## Constraints

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files and the joybot vitest project freely; ask before the full add-on suite. The real-app proof (Done when 2 and 3) is run by the orchestrator, or by you when it says so.
- **Set up first** (only after the approach is approved), in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`, then say so in your report: it rewrites the shared commit hook (known issue).
- A test must never print or keep the process environment.

## Threat note

- An Agent on a copy cannot write the real folder, another copy, or the folder's hidden history, any more than a team's worker can.
- A merge never leaves the folder half changed; a clash leaves it byte for byte as before.
- A copy with unmerged work is never removed without the Owner's yes.
- The card on Home is made from an Agent's words: pressing it opens the dialog for the Owner to read and change. It starts nothing by itself, names only Workspaces and Agents that exist, and cannot set a Budget above what the dialog offers.
- The review is done by a different model.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. Tests: a Session on a copy leaves the folder's files unchanged until merged; merge and clash behave as for a team; "Throw it away" without the yes is refused; a request on Home that is a job for a team gives the card, and no Mission exists until it is pressed.
2. **On the real app,** a Session on a copy changes a file; the folder is untouched; "Merge into the folder" brings it in. A picture under `%TEMP%\jf-checks\040-*.png`.
3. **On the real app,** a request typed on Home gets the card, and no Mission exists until it is pressed. A picture beside `JF-04-home.png`.
4. From the root: `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes (when the orchestrator gives the turn).
5. From `apps/desktop`: `pnpm run typecheck`, `pnpm run lint` with no new error, `pnpm exec vitest run --project ui src/plugins/joybot` pass.
6. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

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
