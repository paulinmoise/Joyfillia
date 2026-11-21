# 020: why board Tasks on the plan crash at once (a diagnosis)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The plan's sign-in and the program it runs are near
- **Way of working:** turn-based. Find the cause and report it; build nothing
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Every board Task of an Agent on the plan stops within a minute with "Codex app-server turn failed: codex app-server stdout closed. Fall back to default runtime with `/codex-runtime auto`." The same Agent answers on the plan in an ordinary Session. Missions on the plan are stage 2's promise, and stage 3's proof workflow needs them. Find why, and say what would fix it and where.

## What is known (21 November 2026, the orchestrator)

- **Probes A to D,** Frank (`keza`) on the plan: a Task in the folder, in a plain folder and in a scratch place all crash the same way.
- **Probe E:** the add-on from before stage 3 (commit `64123a82e5`) crashes the same way. So stage 3's add-on is not the cause.
- **On a key, board Tasks run** (probes H, I, J).
- **A Session with Frank on the plan answered** ("ready").
- **The last plan Tasks that worked** ran on 19 November 2026 (Mission 16, `t_e30e72dd`).
- Since then on this computer:
  - stage 2's later work on the plan, 20 November: "A hole in the shutting-in on the plan" in `docs/engineering/what-is-built.md`, and the ledger of that day;
  - a restart of the PC;
  - the main folder renamed (`docs/process/known-issues.md`).

## Read first

- `docs/engineering/what-is-built.md`: stage 2's sections, and "A hole in the shutting-in on the plan"
- `docs/decisions/ledger.md`, 20 November 2026
- `docs/process/known-issues.md`
- The engine's plan runtime and board worker: find them with `rg "codex app-server"` and `rg "stdout closed"`. Read only; never edit the engine.

## In scope

- **Reproduce:** `hermes kanban create "<title>" --assignee keza --tenant probe --body "Finish at once with kanban_complete, summary: done."`, then `hermes kanban show <id>`.
- **Find what the plan program says when it stops.** Start the board's worker command yourself, the way the dispatcher does, with its error output captured in a file under `%TEMP%`. Never print a token or a key.
- **Compare** with how a Session starts the same program: environment, working folder, arguments, the folder Joyfillia keeps for the plan's program.
- **Bisect** where it helps, as probe E did: install the add-on from an older commit, or check out the engine's app at an older commit in a temporary folder. Put back what was installed when you are done: `python joybot-engine/install.py` from `origin/main`.
- Write the cause, the evidence, and the fix you propose, with where it would go, in "Report".

## Not in scope

- Any change to code. The engine's folders, always.
- The data folder: never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). The board's own commands may be used.
- Signing in or out of the plan. If the cause is the sign-in, stop and say so: that is the Owner's.

## Constraints

- Another worker (016c) runs the real app and installs its own add-on. Run no full test suite. Run at most 10 probe Tasks, each tiny.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`

## Threat note

The plan's program runs with the Owner's sign-in. Nothing you capture may hold a token. If a captured output holds one, delete the file, and say only that it did.

## Skills to load

`diagnosing-bugs`

## Done when

"Report" names:
- the cause, with the evidence: a captured error, or a bisect step that turns it on and off;
- the fix proposed, and the file it would change;
- whether that file is the engine's (then it needs the Owner) or Joyfillia's.

If the cause cannot be found in 10 probes, say what was ruled out.

## Stop and report if

- the same error comes a second time with no new evidence
- the cause is the plan's sign-in
- a secret or a permission is needed

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
