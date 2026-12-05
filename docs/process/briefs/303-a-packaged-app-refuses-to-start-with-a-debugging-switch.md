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

**The owner of the rule:** a new module `apps/desktop/electron/debugging-door.ts`. It takes over `debuggingOpen` and its patterns from `approval-window.ts` (moved, not copied) and adds `startRefusal(at)`: given `packaged`, `argv`, `hasSwitch`, `env` and the names of the switches `desktop.electron_flags` is about to add, it answers `null` or the refusal. `approval-window.ts` keeps `allowUnderDebugging` and its refusal of a yes; main hands it `debuggingOpen` from the new module, so the window and the start-up read one rule.

**Files:** `debugging-door.ts` and `debugging-door.test.ts` (new); `approval-window.ts` (the rule leaves it); `main.ts` (one `JOYBOT:` block and the import). Tests whose meaning moves: the two `debuggingOpen` tests in `approval-window.test.ts` (lines about 695 and 790) move to `debugging-door.test.ts` in the same commit, unchanged except the import; the main-text test at line 760 stays as is.

**Slices, each test first:**
1. Move `debuggingOpen` to the new module. Widen the prefix as review 301 asked: `--inspect*`, `--remote-debugging-*`, `--debug*` (today only `debug-port`), `_` for `-`, any case, one dash, two or `/`; the same for `NODE_OPTIONS`; `hasSwitch` also asked `debug` and `debug-brk`. The window gets stricter from the same rule.
2. `startRefusal`: refuses only when packaged (`IS_PACKAGED`: `app.isPackaged`, or the variable that can only add); an unpackaged run is never refused, the development port included. A switch from the config file is seen by its planned name (`planLaunchSwitches` from `renderer-heap-flags.ts`, already exported, called not changed), before it is applied, by the same prefix.
3. `main.ts`: inside the existing config block (about line 1370), before `applyLaunchSwitches`: if `startRefusal` answers, `dialog.showErrorBox` (Electron documents it as safe before `ready`; on Windows a native box), one fixed log line on stderr with no path and no argument echoed, then `app.exit(1)`. `app.exit` before `ready` ends the run before any window or the engine (the lock-loser path at `main.ts:17844` relies on the same). Nothing before that line makes a window or starts the engine (checked by reading lines 820 to 1385).
4. Tests: each switch shape (argv, `/` form, `_` form, `NODE_OPTIONS`, a config switch) packaged → refused, unpackaged → not; a fake `showBox`/`exit` sees box then exit, nothing else; a main-text test that the refusal stands before `applyLaunchSwitches`, before the first `app.whenReady()`, `createWindow(` and `startHermes(`.

**What the person sees** (for the Owner to approve the words): a native box before any window, title "Joyfillia cannot start", text: "Joyfillia was started with a setting that would let another program control it, so it will not open. Start Joyfillia from its icon; if this message comes again, ask whoever looks after this computer." Then the app closes.

**`ELECTRON_RUN_AS_NODE` and the fuses:** no fuse is flipped (`electron-builder.config.cjs` and `scripts/after-pack.mjs` set none). With the variable set, the packaged program runs as plain Node: no app, no windows, our code never runs, so it opens no way into a running Joyfillia; it only gives a Node a local program already could have. More important, and outside this brief: with `EnableNodeCliInspectArguments` left on, `--inspect-brk` stops the main process *before* our check runs and a debugger can run code there. The start-up refusal closes `--remote-debugging-*` and `--inspect` without `-brk` fully; for `--inspect-brk` only the fuse closes it. I propose a follow-up brief: flip `RunAsNode`, `EnableNodeOptionsEnvironmentVariable` and `EnableNodeCliInspectArguments` off with electron-builder's own `electronFuses` option (no new dependency; packaging config, the Owner's yes).

**Risks:** a harmless `--debug…` switch now stops the app (accepted by the threat note); no Electron binary or Windows here, so the box and the exit before `ready` are proven by tests and the code's own record, not seen: reported as not checked.

**The check:** the brief's "Done when", run as written, plus the new test file.

## Report

- **Built:** `debugging-door.ts` owns "is a debugging door open" (`debuggingOpen`, moved from `approval-window.ts`, widened to `--debug*`) and `refuseStartWhenDebugging`. Main asks it before `applyDesktopIdentity` and the single-instance lock (argv, slash and `_` forms, Chromium's `hasSwitch`, `NODE_OPTIONS`) and again for `desktop.electron_flags`, by planned name, before they are applied. Packaged only: `dialog.showErrorBox`, one fixed stderr line (no path, no switch), `app.exit(1)`. The Approval window reads the same rule.
- **The box's words, awaiting the Owner's yes:** "Joyfillia cannot start" / "Joyfillia was started with a setting that would let another program control it, so it will not open. Start Joyfillia from its icon; if this message comes again, ask whoever looks after this computer."
- **Correction 1, starts:** every in-app relaunch (`main.ts`, 8 sites; `linux-sandbox-relaunch.ts`; `bundle-swap.ts`; the NVIDIA fallback) carries the first start's argv, which already passed, plus only `--no-sandbox`, `--disable-gpu`, `--disable-gpu-compositing`, `--hermes-bundle-swap-relaunched` or `--use-angle=swiftshader`: tested to pass, and a test pins main's relaunch shapes. The updater starts the new package through `shell:AppsFolder\…` (no arguments). A protocol link: `setAsDefaultProtocolClient(protocol)` gives `"exe" "%1"`, a URL, never a switch. MSIX shortcuts and the tray add no arguments.
- **Correction 2, `--debug*`:** Node's `--debug`, `--debug-brk`, `--debug-port` (inspector aliases). Harmless Chromium ones I know of: `--debug-devtools`, `--debug-print`, `--debug-packed-apps`: developer switches, none common on a person's launch. Not checked against Electron 44's own switch list (no source here).
- **Correction 3, second instance:** a refused start never asks for the lock (`isPrimaryInstance = !START_REFUSED_BY_SWITCH && …`), so it sends nothing to a running Joyfillia and does not exit a second time with 0. Before the fix, it would have sent its argv; the running app's `second-instance` handler reads only a deep link and `--close-preview` and focuses a window: no switch is applied there, no port opens in it. An unpackaged second instance still does that, as today.
- **Correction 5, the gap (for the record):** no Electron fuse is flipped. `ELECTRON_RUN_AS_NODE=1` makes the packaged exe a plain Node: our code never runs, no app opens; it is no way into a running Joyfillia. `--inspect-brk` (and `NODE_OPTIONS` if its fuse stays on) is honoured by Node before `main.ts` runs: the debugger is attached, paused, before our check. Only `EnableNodeCliInspectArguments`, `EnableNodeOptionsEnvironmentVariable` and `RunAsNode` set off close it (electron-builder's `electronFuses`; packaging config, the Owner's yes).
- **Tests moved, same commit:** the two `debuggingOpen` tests of `approval-window.test.ts` ("a debugging switch, an inspector or the dev port counts…", "every form of a debugging switch counts…") now in `debugging-door.test.ts`, only the import changed.
- **Commands run** (from `apps/desktop`, Node 26.12.1, pnpm 12.15.0):
  - `pnpm run typecheck` (with `NODE_OPTIONS=--max-old-space-size=6144`: the default 2 GB heap ran out here) → exit 0.
  - `pnpm exec eslint` on the five files → first 1 error (import order) and 4 blank-line warnings, all mine; `--fix`, then exit 0, no output.
  - `pnpm exec vitest run --project electron electron/approval electron/dev-cdp electron/debugging-door` → `Test Files 6 passed (6)`, `Tests 144 passed (144)`.
  - Engine check from the root → printed nothing.
  - A mutation (config switches ignored, prefix back to `debug-port`) → 2 tests failed, as they should.
- **Files changed:** `electron/debugging-door.ts`, `debugging-door.test.ts` (new); `approval-window.ts`, `approval-window.test.ts`, `main.ts`.
- **Branch and commit:** `room/303-a-packaged-app-refuses-to-start-with-kejv`, `cfcea33288`.
- **Not done:** the box, the exit before `ready` and the closed port not seen on a packaged Windows build (no Electron binary run, no Windows). `pnpm run lint` (whole app), the screens' and add-on tests not run: nothing they cover changed.
- **Surprising:** a start refused only by the config file is refused after the lock (the data folder is resolved after it): it exits before `ready`, so no window or engine; on Linux the module's synchronous no-sandbox relaunch check still runs before the exit lands. `pnpm install` installed the repo's lefthook pre-commit hook, which needs `just`; the pinned copy under `~/.hermes/tools` was used, the hook passed.
- **Next change:** easier: one rule, one test file, both doors read it. No debt added; the fuse gap above belongs to a new brief (orchestrator).

## Verification

(The orchestrator writes this: what was run, the result, the date.)
