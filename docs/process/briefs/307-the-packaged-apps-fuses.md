# 307: the packaged app's fuses are turned off

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: packaging: build-time switches that decide whether a debugger can open before our own code runs
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, cloud, own branch
- **Base:** `origin/main`
- **Approach first:** yes. Write your approach under "Approach" and stop until it is approved

## Goal

Brief 303 makes a packaged Joyfillia refuse to start with a debugging switch, but three of Electron's fuses are still on in the packaged build: `RunAsNode`, `EnableNodeOptionsEnvironmentVariable` and `EnableNodeCliInspectArguments`. So `--inspect-brk` and `NODE_OPTIONS` act before our check, `--inspect` opens its port before the refusal box shows (seen on Windows, 6 December), and a program at the person's own level can open an inspector in the running app. The Owner said yes on 7 December 2026 (ledger, item 2): turn them off with the packager's own `electronFuses` setting.

Today's problem: a debugger can reach a packaged Joyfillia before our code runs. Next change: easier if the packaged build's fuses are stated in one place and a check reads them back from the built program.

## Read first

- `docs/process/briefs/303-a-packaged-app-refuses-to-start-with-a-debugging-switch.md` (Report: the fuse gap) and review 305
- The packaging config of `apps/desktop` (electron-builder: find it, with `scripts/run-electron-builder*`, `scripts/after-pack*`) and every script that starts the packaged program or its Electron as plain Node (`ELECTRON_RUN_AS_NODE`, `process.execPath` with a script, the updater, the engine's start, any helper)
- `docs/process/known-issues.md`, the entry on a debugging switch

## In scope

The packaging config's `electronFuses` and what it needs; a test or script that reads the fuses back; a `JOYBOT:` comment at each change outside the plugin. This brief's Approach and Report.

## Not in scope

The "Done when" check, existing tests except those whose meaning the change replaces (each named in the report, replaced in the same commit), CI config, the engine's folders, `design/screens/`, and every file not named above. No new dependency.

## Constraints

- Your approach must first list every place the app, the engine's start, the updater, the installer or a helper relies on any of the three fuses being on (for example running Electron as Node to run a script). If one does, stop and report it in the approach with what would replace it: that decides the brief.
- Say which other fuses you would also set and why (for example cookie encryption, ASAR integrity, only loading the app from ASAR), but change only the three unless the approach is approved for more.
- The packager's own option only: no new package, no change to lock files. If the installed packager version does not have `electronFuses`, stop and report.
- You cannot build a Windows package in the cloud: say exactly what the orchestrator runs on Windows to build one, and how the fuses are read back from the built program.
- A development (unpackaged) run is unchanged.

## Threat note (tier 3 only)

Wrong one way, the packaged app or its updater no longer starts. Wrong the other way, a local program attaches a debugger to Joyfillia's main process and answers an Approval itself.

## Skills to load

`agent-skills:security-and-hardening`, `tdd`.

## Done when

The approach is approved; then: the config sets the three fuses off; a check reads them from a built program and fails if one is on; `pnpm run typecheck`, eslint on changed files and the packaging scripts' own tests pass; the engine check prints nothing. Reported with the real output, and with the exact Windows steps for the orchestrator's packaged run.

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
