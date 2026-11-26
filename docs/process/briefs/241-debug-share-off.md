# 241: "Debug share" is switched off with "send diagnostics"

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3 by the list (data leaving the computer), small in size
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, cloud, its own branch
- **Base:** `room/240-send-diagnostics-off-opus-medium-uusc` (brief 240's branch: its constant is there)
- **Approach first:** no

## Goal

Brief 240 found a second upload that its switch does not close: the Command center's Maintenance panel has a "Debug share" button (`apps/desktop/src/app/command-center/maintenance.tsx`, near lines 149 and 230) that calls `runDebugShare` (`apps/desktop/src/api/system.ts:304`, `POST /api/ops/debug-share`). It uploads a report and a data folder's logs and settings to the engine's paste service and returns links. The Owner switched diagnostics off until he decides (the ledger, 27 November 2026). After this job the same constant, `JOYBOT_SENDS_DIAGNOSTICS` in `apps/desktop/src/store/send-diagnostics.ts`, closes this road too: the button is not drawn and `runDebugShare` cannot run while it is false.

Today's problem: solved when no screen of the app can start this upload. The next change: one constant still owns both answers.

## Read first

- `docs/process/briefs/240-send-diagnostics-off.md`, its Report (the pattern to follow, test by test)
- `maintenance.tsx`, `api/system.ts:270-310`, and their tests

## In scope

`JOYBOT:`-marked edits in `maintenance.tsx` and `api/system.ts`, tests beside them, "Report" in this file.

## Not in scope

The engine's Python. Anything else in the Maintenance panel. Existing tests: none deleted or skipped; one that asserts the button or the call is changed only where this job makes it untrue, each named in the Report. Known issues, the ledger, the board.

## Constraints

- Tests first: one that fails today for "the button is not drawn" and one for "`runDebugShare` does not call the engine while the constant is false" (it rejects or returns without a request; say which and why).
- Search for every other caller of `/api/ops/debug-share` and of `runDebugShare` in `apps/desktop/src` and `apps/desktop/electron`, and for any other upload of logs or settings in the app (search "paste", "upload", "share" in `src/api` and `electron`): list each in the Report with what it does. Do not close ones outside these two files: report them.
- No new dependency.

## Threat note

What stays after this: an Agent's command, or a person in a terminal, can still run the engine's own `debug share` command. That is the guard's road, not this job's. Say in the Report whether you found any rule of the guard that names it (search `joybot-engine/addon/joybot` for "debug"); do not add one.

## Skills to load

`tdd`.

## Done when

From `apps/desktop`: `pnpm run typecheck` and `pnpm run lint` pass (lint: 0 errors, the warning count unchanged); your tests and the existing tests of the two files pass; `pnpm exec vitest run --project ui src/plugins/joybot` passes; the engine check prints nothing. The Report (15 lines at most) with the two questions and the list of callers.

## Stop and report if

- the same error or failed check comes a second time
- something outside the scope must be touched

## Report

(The worker writes this.)

## Verification

(The orchestrator writes this.)
