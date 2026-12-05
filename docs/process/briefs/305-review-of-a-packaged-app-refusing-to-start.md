# 305: review of a packaged app refusing to start with a debugging switch (brief 303)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a scoped review of a start-up rule that keeps a debugging door shut
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/303-a-packaged-app-refuses-to-start-with-kejv` at `46c91d95ca` or later. The diff to read is `origin/main...` that branch
- **Approach first:** no

## Goal

Brief 303 makes a packaged Joyfillia refuse to start when a debugging or inspection switch is present (command line, `NODE_OPTIONS`, or `desktop.electron_flags` in the config file): a native box, then exit, before the single-instance lock, any window or the engine. The rule moved to one module, `electron/debugging-door.ts`, which the Approval window also asks.

Say whether a packaged start with a debugging door open can still reach a window or the engine, and whether an ordinary start can be refused by mistake.

## Read first

- The builder's Report in `docs/process/briefs/303-a-packaged-app-refuses-to-start-with-a-debugging-switch.md` on the branch
- `apps/desktop/electron/debugging-door.ts`, its test, the changes in `main.ts` and `approval-window.ts`, `renderer-heap-flags.ts` (`planLaunchSwitches`, `applyLaunchSwitches`), `dev-cdp.ts`
- Review 301's finding 2 and point 3 (`docs/process/briefs/301-review-of-allow-made-real.md` on `main`)

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. The fuses of the packaged build (`RunAsNode`, `NODE_OPTIONS`, `--inspect`): known, a brief of their own.

## Constraints

Look for, by name:

1. **Shapes the rule misses.** Every way Chromium, Electron 44 and Node open a debugging or inspection door: switch spellings (`=` and space forms, case, `_`, one dash, `/`), `--remote-debugging-*`, `--inspect*`, `--js-flags`, `--enable-features` or any switch that turns one on indirectly, `ELECTRON_*` and `NODE_*` environment variables, a `.npmrc` or `electron` config read at start, `app.commandLine.appendSwitch` elsewhere in the code after the check, `inspector.open`, a signal. Which are noticed, which are not, and whether each missed one works on a packaged build.
2. **The order.** Between the process start and the refusal: does anything run that a debugger could use, is the lock or any IPC touched, can code after `app.exit` still open a window, start the engine or hand arguments to a running Joyfillia? The config-file case is judged later: what has run by then?
3. **Wrongly refused.** Ordinary starts: the installer's first run, the updater, a protocol link, a file path or link argument that begins with `/debug` or `--debug`, a relaunch, Windows' own arguments, a shortcut with `--no-sandbox`. Harmless `--debug-*` Chromium switches: is refusing them a real cost?
4. **`HERMES_DESKTOP_IS_PACKAGED`:** what it changes here, and whether a command at Low could use it or its absence.
5. **The Approval window** asks the same rule now: did its behaviour change in any way that lets a yes through, or refuses one that was allowed?
6. **The tests.** Run them. Loosen eight rules; does a test fail each time? The two moved tests: did they lose anything?

## Threat note (tier 3 only)

Wrong one way, a person's app does not start. Wrong the other way, a local program starts Joyfillia with a debugging port and presses Allow itself.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown, how sure, and the smallest fix; your answer to points 1, 2 and 3 even when nothing is found; what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

(The reviewer writes this.)

## Verification

(The orchestrator writes this.)
