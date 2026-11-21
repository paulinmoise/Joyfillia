# 016: a Session becomes a Boss (stage 3, phase 4)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Workers run in copies of the Owner's folder, and merging writes into it
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes. This phase is large. Your approach cuts it into thin slices that each work end to end, and says which slices you build in this job and which you propose as later briefs.

## Goal

In any Session, the Owner asks for workers. The dialog of JF-12 opens, filled in with the Agent's proposed split, and starts a Mission:

- The Session's Agent is the Boss.
- Each worker's Task runs in its own copy of the Workspace's folder, made by `history_copies.py`.
- The Session is marked BOSS, with its workers folded under it, and each worker has one terminal pane, as on JF-02.
- "Merge what is done" brings each finished copy back one at a time. A clash shows the yellow card, as drawn.

## Read first

- `docs/plan/stage-3-design.md`, items 1, 2, 4 and 8, and `docs/plan/stage-3-plan.md`, "Phase 4"
- `design/screens/JF-12-set-up-a-team.png` and `JF-02-team-terminal.png`: approved and locked; match them
- `docs/engineering/stage-3-ground.md`:
  - section 2: Missions today
  - section 4: the task board
  - section 7: a worker on a plan
- `joybot-engine/addon/joybot/board.py`, line 120: a Mission Task runs in `scratch` today
- `joybot-engine/addon/joybot/history_copies.py`, whole: make, list, merge and throw away a copy. Read its brief's "Report" and review 013 for what it refuses, and why
- `apps/desktop/src/plugins/joybot/screens/Mission.tsx` with its test, and the Sessions list in `shell/Sessions.tsx`
- `docs/process/briefs/011-history-check-after-a-turn.md`: copies under `.worktrees/` are watched; a worker's copy must not raise a card by itself
- `design/README.md` "Rules for a new screen", `ui/tokens.css`, `docs/GLOSSARY.md`

## In scope

- The add-on: `board.py`, Mission code, new doors, and their tests
- The plugin: the dialog, the Session list's BOSS marking and folding, the terminal panes, "Merge what is done", the clash card, their words and tests
- `joybot-engine/addon/joybot/VERSION`: raise it to 62 (015 takes 61)
- "Approach" and "Report" in this file

Your approach names every file. Anything outside the plugin, the add-on or the files named here: stop and ask.

## Not in scope

- Phase 5 (reports and the Boss acting on them), phase 6 (a Mission's Budget, problems to the Chief of Staff) and phase 8 (a Session on its own copy). The dialog shows the Budget field as drawn, but it is kept and shown only: phase 6 makes it count. Say so on the screen honestly, or leave the field out; your choice in the approach.
- `history_copies.py`'s rules: use them. If a door is missing, stop and report.
- The engine's folders, the engine's app outside the plugin (each edit there needs a `JOYBOT:` comment and my yes).
- Existing tests: add, do not change.
- CI config, lint and type rules, the locked drawings.

## Constraints

- **Nothing starts without the Owner's press of "Start N workers".** The Agent's proposal only fills the dialog.
- **One copy per worker**, named from the Mission and the worker. A worker reads and changes only its copy, and the guard's hold on the folder still covers it.
- **Merge what is done** merges finished copies one at a time, through `history_copies`:
  - It stops at the first clash, with the yellow card ("Keep the …", "Show me both").
  - A copy with unmerged work is never thrown away without the Owner's "Throw this away" and yes.
- **Each worker's program and effort** come from the dialog's row: "On your plan" or "On a key", and how hard it thinks. Use the existing ways the plugin sets them.
- **The terminal panes** show each worker's commands, read-only, one pane each.
- **Nothing on sample data.** A Workspace whose folder has no history is told to start one first, in Save and share's words.
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`

  Other workers run tests on this computer: never run the full `test:ui`.

## Threat note

What could go wrong:

- A worker's Task runs in the real folder, or in another worker's copy.
- A worker's copy lies outside the Workspace's folder.
- Workers start without the Owner's press.
- "Merge what is done" merges an unfinished copy, or keeps going past a clash.
- A copy with work is removed.
- The history check (011) holds the copies' own normal files, and so blocks every worker with cards.

The tests must show that none of these happens.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:planning-and-task-breakdown`

## Done when

For the slices this job builds, as agreed in the approach:

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes: what `main` has, plus yours, with a test for each line of the threat note that your slices touch.
2. From `apps/desktop`:
   - `pnpm run typecheck` passes.
   - `pnpm run lint` shows no error.
   - `pnpm exec vitest run --project ui src/plugins/joybot` passes, with tests of the dialog and the list.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

The look and the end-to-end run on the real app are checked by the orchestrator: three workers, three copies, each changing only its own, and "Merge what is done" bringing all three in. Pictures go beside JF-02 and JF-12.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, commits it, and stops until it is approved.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
