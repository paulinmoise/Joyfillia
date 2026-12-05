# 303: a packaged app refuses to start with a debugging switch

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: a start-up rule that keeps a debugging door shut on a packaged build
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, cloud, own branch
- **Base:** `origin/main`
- **Approach first:** yes. Write your approach under "Approach" and stop until it is approved

## Goal

A packaged Joyfillia started with a debugging or inspection switch (or with one in `NODE_OPTIONS`, or added through `desktop.electron_flags`) must not start: a debugging port lets any local program drive both windows, the Approval window included. Today only the Approval window refuses a yes while one is present (brief 282 slice 3c). The Owner said yes on 6 December 2026 (ledger, item 4).

Today's problem: a packaged app can be driven through a debugging port. Next change: easier if the rule "is a debugging door open" lives in one module that both the start-up and the Approval window ask; name it in your approach.

## Read first

- `apps/desktop/electron/approval-window.ts` (`debuggingOpen` and its tests), `dev-cdp.ts`, `main.ts` around the app's start and where `electron_flags` are applied (about line 1385) and `IS_PACKAGED`
- Review 301's finding 2 and point 3 in `docs/process/briefs/301-review-of-allow-made-real.md`
- `docs/process/known-issues.md`, "The Approval window: what is open…"

## In scope

`apps/desktop/electron/` (the start-up in `main.ts` with a `JOYBOT:` comment, the module that owns the rule, their tests). This brief's Approach and Report.

## Not in scope

The "Done when" check, existing tests except those whose meaning the change replaces (each named in the report, replaced in the same commit), CI config, the engine's folders, `design/screens/`, and every file not named above. No new dependency.

## Constraints

- One owner of the rule; the Approval window keeps refusing a yes as today, from the same rule.
- An unpackaged (development) build starts as today.
- The refusal is seen by the person: say what they see (a native message box before any window) and list its sentence for the Owner; do not invent a screen.
- Switches by prefix, as review 301 asked (`--inspect*`, `--remote-debugging-*`, `--debug*`, with `_` for `-`), `NODE_OPTIONS`, and a switch added through the config file. Say what `ELECTRON_RUN_AS_NODE` does on a packaged build and whether the fuse for it is set.
- Nothing is logged that names a path of the data folder.

## Threat note (tier 3 only)

Wrong one way, a person's app does not start because of a harmless switch. Wrong the other way, a local program starts Joyfillia with a debugging port and presses Allow itself.

## Skills to load

`agent-skills:security-and-hardening`, `tdd`.

## Done when

The approach is approved; then: tests that a packaged start with each switch shape exits before a window or the engine is made, and that an unpackaged start does not; `pnpm run typecheck`, eslint on the changed files and `pnpm exec vitest run --project electron electron/approval electron/dev-cdp` plus your new test file pass; the engine check prints nothing. Reported with the real output.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this: files, order of slices, risks, the check.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
