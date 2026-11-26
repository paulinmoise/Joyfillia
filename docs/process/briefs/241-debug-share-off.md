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

Commit `2e92f7cf6b`. While `JOYBOT_SENDS_DIAGNOSTICS` is false, the "Debug share" row is not drawn (`maintenance.tsx:229`), and `runDebugShare` **rejects** with "Debug share is switched off" before any request (`system.ts:310`). Why reject: its type promises an answer with links, so an empty answer would be a quiet lie. A rejection goes down the caller's usual error path. No existing test was changed.
1. Today's problem: solved. No screen can start this upload. Even code that calls `runDebugShare` directly sends nothing (tested). 2. Next change: easier. One constant still owns both uploads, and the yes is still one line.
Debt: `api/system` now imports `store/send-diagnostics`, which leads through `store/gateway` and `@/hermes` back to `api/system`, a loop. It is safe because the constant is only read at call time. A cleaner home would be a file of its own with no imports (owner: the orchestrator; revisit at the Owner's yes).
New tests, each seen failing first: `maintenance.test.tsx` "does not draw the Debug share button" (a button was found); `src/api/system.test.ts` (new) "rejects and never calls the engine" (the promise resolved).
Callers: `runDebugShare` has one caller, `maintenance.tsx:149` (behind the hidden button). `/api/ops/debug-share` appears only in `system.ts`, plus a type comment at `types/hermes.ts:1967`. In `electron`, `connection-config.ts:785` sends all of `/api/ops/*` to the main engine; it is routing, not an upload.
Other uploads found ("paste", "upload", "share" in `src/api` and `electron`). None of them sends logs or settings to an outside service: `api/plugins.ts:51` and `main.ts:5233` send a file the person chose to the app's own engine. `main.ts:16138` sends a chat attachment to the engine. `api/profiles.ts:102` writes a profile export to the engine's own disk. `remote-lifecycle.ts:1329` sends the sign-in token to the person's own remote engine over SSH. `linux-crash-diagnostics.ts:16` sets the crash reporter to `uploadToServer: false`. `composer-paste.ts` saves pasted text to a local file.
Threat note: the guard has no rule that names `debug share`. The only "debug" hits in `joybot-engine/addon/joybot` are the `env --debug` flag (`handed.py:252`), debugger ports (`live.py`) and file names (`own_places.py:1686`).
Checks (Linux cloud sandbox, 26 November 2026): `typecheck` rc=0 (with `--max-old-space-size=6144`, as in 240, and after a full root `pnpm install`; with only the app's packages it gave 19 errors, all in `tests-js` and `tests/install`). `lint`: 0 errors and 431 warnings, the same as before. The two files' tests: 5 passed. `vitest src/plugins/joybot`: 181 files, 2269 passed. Engine check: prints nothing. Not run: the real app (no Windows here).

## Verification

27 November 2026, by the orchestrator, on Windows, briefs 240 and 241 joined on `main` together. `pnpm run typecheck`: exit 0. `pnpm run lint`: 0 errors, 431 warnings (as before). The tests of every touched file: 9 files, 79 passed. `pnpm exec vitest run --project ui src/plugins/joybot`: 181 files, 2,269 passed. The engine check prints nothing. The diff read: only `apps/desktop/src` and the two briefs; every edit carries a `JOYBOT:` comment; no test deleted or skipped; no dependency; no key. Eight existing tests of the upload flow were rewritten by 240 to assert that nothing happens (named in its Report): accepted, because the behaviour they described is the one the Owner switched off; they come back with the switch. **Not seen on the real app:** no picture of the three places without the button, nor of the Maintenance panel. **Stays open:** the engine's own `debug share` command, which no rule of the guard names (known issues). Debt from 241: the constant's import makes a loop through `api/system.ts`; harmless today, cleaner in a file with no imports. Merged to `main`.
