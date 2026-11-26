# 240: "send diagnostics" is switched off until the Owner decides

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3 by the list (it is about data leaving the computer), small in size: it only removes a way out
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, cloud, its own branch
- **Base:** `main`
- **Approach first:** no. One switch, as below. If it cannot be done with one switch, stop and report

## Goal

The Owner's direction of 27 November 2026, item 8, and his answer that day: the engine's "send diagnostics" feature is switched off after real-app round 5, until he decides. Today a person who presses "Send diagnostics" (on a failed answer, on the error screen, on a failed update) and then Upload sends a bundle (a system report, settings, the last 200 log lines, the app's log, the error, up to four files, with secrets blanked by the engine) to the engine maker's portal. After this job no screen of Joyfillia offers that, and the app cannot be made to send it.

Today's problem: solved when nothing in the app can start the upload. The next change: one constant owns the answer, so the Owner's later yes is one line. Follow the pattern already there: `JOYBOT_ASKS_ABOUT_USAGE_STATISTICS` in `apps/desktop/src/app/chat/composer/status-stack/index.tsx:50-53`.

## Read first

- `docs/process/known-issues.md`, "Send diagnostics"; the ledger's entry of 27 November 2026
- `apps/desktop/src/store/send-diagnostics.ts`; `src/components/send-diagnostics-dialog.tsx`; the three places that offer it: `src/components/assistant-ui/thread/assistant-message.tsx` (near line 1062), `src/components/error-boundary.tsx` (near 191), `src/app/update-error-report.tsx` (near 64); where the dialog is mounted: `src/app/contrib/wiring.tsx` (near 1424)
- `JOYFILLIA.md` rule 5: every edit in the engine's app carries a `JOYBOT:` comment that says why

## In scope

The fewest `JOYBOT:`-marked edits in the files above, and tests beside them. "Report" in this file.

## Not in scope

The engine's Python (the upload code stays; nothing reaches it). The wording of the failure screens (design first, another job). "Share usage stats" (already never asked). Existing tests: none deleted or skipped; a test that asserts the button is there is changed only where this job makes it untrue, each one named in your Report with the line. Known issues, the ledger, the board.

## Constraints

- One constant, off, in the store that owns the feature. With it off: the three buttons are not drawn; `requestSendDiagnostics` does nothing; the dialog is not mounted or cannot open; no code path calls the engine's `diagnostics.share_nous`.
- Tests first: one that fails today for each of the four statements above.
- No new dependency. Nothing else on the three screens changes.

## Threat note

What could still send: a keyboard shortcut, a command-palette entry, a menu item, a deep link, or another caller of the store. Search for every caller of the store and of the RPC name and list them in the Report, each with what it does now.

## Skills to load

`tdd`.

## Done when

From `apps/desktop`, with the tools active: `pnpm run typecheck` and `pnpm run lint` pass; your new tests and the existing tests of the files you touched pass (`pnpm exec vitest run --project ui <those files>`); `pnpm exec vitest run --project ui src/plugins/joybot` passes. `git grep -n "share_nous" -- apps/desktop/src` shows no caller that can run with the constant off (explain each hit). The engine check prints nothing. The Report (20 lines at most) with the two questions and the list of callers.

## Stop and report if

- the same error or failed check comes a second time
- a caller exists that cannot be closed from these files
- something outside the scope must be touched

## Report

Commit `a0affa9f71`. `JOYBOT_SENDS_DIAGNOSTICS: boolean = false` in `src/store/send-diagnostics.ts:25`. While it is false: the three buttons are not drawn (`assistant-message.tsx`, `error-boundary.tsx`, `update-error-report.tsx`), `requestSendDiagnostics` returns at once, `confirmSendDiagnostics` returns at once, and `SendDiagnosticsHost` returns null. The mount in `wiring.tsx` is unchanged. The engine's Python is unchanged.
1. Today's problem: solved. Nothing in the app can start the `share_nous` upload, not even code that sets the store's state directly (tested). 2. Next change: easier. The yes is one line. But 8 existing tests were made untrue and were changed to check the "off" behaviour (each is marked `JOYBOT:`), so on a yes they must be restored from this commit's parent (debt, owner: the orchestrator, revisit at the Owner's decision): `send-diagnostics.test.ts` :41, :55, :78, :95, :112, :129 and `updates-overlay.report.test.tsx` :32, :69.
New tests, each seen failing first: store "is off", "does nothing", "never calls share_nous" (:169-191); `send-diagnostics-dialog.test.tsx` (new); `error-boundary.test.tsx:322`; `assistant-message.test.tsx:482`; `updates-overlay.report.test.tsx` (last test).
Callers: `requestSendDiagnostics` is called by the three buttons only (none drawn now). `confirm` is called by the dialog and the inline update box (both gated). `$sendDiagnostics` is read by the dialog and `update-error-report`. No shortcut, command-palette entry, menu or deep link calls them (`git grep` over `src` and `electron`).
`git grep share_nous -- apps/desktop/src` gives 5 hits: comments at `update-error-report.tsx:4` and `send-diagnostics.ts:5` and `:23`; a test at `send-diagnostics.test.ts:179`; the one call at `send-diagnostics.ts:133`, which sits after the guard at `:108`.
**Stop and report: a second way out, outside scope.** the Command center's Maintenance panel has a "Debug share" button (`src/app/command-center/maintenance.tsx:143,230`, which calls `runDebugShare` → `POST /api/ops/debug-share`, `src/api/system.ts:304`). It uploads "a redacted report + logs" to the engine's paste service and returns share links. It does not use `share_nous`, so this switch does not close it. Closing it means touching `maintenance.tsx`, so I left it alone. It needs its own brief, which could reuse the same constant.
Checks (Linux cloud sandbox, 26 November 2026):
- `pnpm run typecheck`: rc=0, but only with `NODE_OPTIONS=--max-old-space-size=6144`. Without it, tsc ran out of heap on this 7 GB sandbox (exit 134).
- `pnpm run lint`: 0 errors, 431 warnings. Before the change it gave the same 431 warnings.
- The touched tests (5 files): 70 passed.
- `vitest src/plugins/joybot`: 181 files, 2269 passed.
- Engine check: prints nothing.
- Not run: the real app (no Windows here).

## Verification

27 November 2026, by the orchestrator, on Windows, briefs 240 and 241 joined on `main` together. `pnpm run typecheck`: exit 0. `pnpm run lint`: 0 errors, 431 warnings (as before). The tests of every touched file: 9 files, 79 passed. `pnpm exec vitest run --project ui src/plugins/joybot`: 181 files, 2,269 passed. The engine check prints nothing. The diff read: only `apps/desktop/src` and the two briefs; every edit carries a `JOYBOT:` comment; no test deleted or skipped; no dependency; no key. Eight existing tests of the upload flow were rewritten by 240 to assert that nothing happens (named in its Report): accepted, because the behaviour they described is the one the Owner switched off; they come back with the switch. **Not seen on the real app:** no picture of the three places without the button, nor of the Maintenance panel. **Stays open:** the engine's own `debug share` command, which no rule of the guard names (known issues). Debt from 241: the constant's import makes a loop through `api/system.ts`; harmless today, cleaner in a file with no imports. Merged to `main`.
