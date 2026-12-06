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

- **Built:** `debugging-door.ts` owns "is a debugging door open": argv (`--inspect*`, `--remote-debugging-*`, `--debug*`; `_`, any case, one or two dashes, or `/` when the name holds no further `/` or `\`), Chromium's `hasSwitch`, `NODE_OPTIONS` with `"`, `'` and `\` stripped as Node does, the dev port, and `inspector.url()`. Main hands it `app`, `process` and `inspector` whole. It is asked once at start, before `applyDesktopIdentity`, the lock, the sandbox and GPU ladders and any `appendSwitch`, with the config file's `electron_flags` by planned name. On a packaged build: `dialog.showErrorBox`, one fixed stderr line (no path, no switch), `app.exit(1)`. The Approval window asks the same rule at each yes.
- **The box's words, awaiting the Owner's yes:** "Joyfillia cannot start" / "Joyfillia was started with a setting that would let another program control it, so it will not open. Start Joyfillia from its icon; if this message comes again, ask whoever looks after this computer." On Linux, Electron writes it to stderr only (review 305).
- **Review 305, the fixes (test first, each seen failing):**
  1. Quoted `NODE_OPTIONS`: `--insp"ect"=0`, `"--inspect=0"` and a single-quoted, backslashed form are refused.
  2. I chose to judge before the ladder, not to clear the marker. `HERMES_HOME` and `config.yaml` are now read at the top for the check; `resolveDesktopHermesHome` reads only the home path and env, and between the old and new places main sets only `TMPDIR` and `ELECTRON_DISABLE_SANDBOX`. A refused start writes no sandbox or GPU marker, runs no ACL repair and takes no lock. Clearing the marker would have needed the rule to know the ladder's files, and the repair would still run. Test: the one check stands before `writeSandboxMarker(`, `clearLinuxGpuBootMarker(` and every `appendSwitch(`.
  3. The window's `debugging.open` is now a function, asked at each yes. Node 26 here: `inspector.url()` went from `undefined` to open after `SIGUSR1`. Windows has no SIGUSR1. Its twin is `process._debugProcess(pid)` from another process, which starts a thread in the target; by Windows' integrity rules a program at Low cannot open a Medium process with that access, but a same-user program at Medium can. Not run on Windows.
  4. Both surviving mutations now fail a test, as rewritten for the new shape: `env: {}` and `isPackaged: false` handed to the check. So do: no quote strip, the inspector ignored, `env: {}` inside the rule, and the window's inspector stubbed.
  5. The `/` form counts only when the name before any `=` holds no further `/` or `\`. `/inspections/a.pdf`, `/debug/x` and `C:\inspect\a` pass. `/inspect=C:\a\b` is refused. Left as is: a root file such as `/debug.txt`, and arguments after `--`, still count. Both are stricter, and the app takes no file arguments today.
- **Correction:** `app.exit` stops the process at once (review 305, Electron 44.9.3). My earlier report and comment said JS runs on; that was wrong. The guards around the lock cost nothing and are kept, with the comment fixed.
- **Earlier corrections, unchanged:** the relaunch arguments pass the rule (tested; main's relaunch shapes pinned). The updater, protocol links, shortcuts and the tray add no switch. Harmless `--debug-*` Chromium switches (`--debug-devtools`, `--debug-print`, `--debug-packed-apps`) are developer switches, rarely used. A refused second instance never asks for the lock.
- **The gap, for the record (the fuse brief):** no Electron fuse is flipped. `ELECTRON_RUN_AS_NODE=1` gives a plain Node with no app, so it is no way into a running Joyfillia. `--inspect-brk` and `NODE_OPTIONS` are honoured before `main.ts` runs. A signal (or `_debugProcess`) opens the inspector of a running app; the window now refuses a yes then, but the inspector itself still runs code. Electron's docs say `EnableNodeCliInspectArguments` off also stops SIGUSR1; not checked. Fuses wanted off: that one, `EnableNodeOptionsEnvironmentVariable` and `RunAsNode`.
- **Tests changed:** two tests moved from `approval-window.test.ts` to `debugging-door.test.ts` (import changed, plus `inspectorUrl: undefined`). In `approval-window.test.ts`, `setUp`'s default and the two debugging tests pass `open: () => …`. The text test "main.ts tells the window…" now pins `open: () => debuggingOpenIn({ app, process, inspector, devPort: DEV_CDP.port })`. Added "the window asks at each yes whether debugging is open now".
- **Commands run** (from `apps/desktop`, Node 26.12.1):
  - `pnpm run typecheck` (`NODE_OPTIONS=--max-old-space-size=6144`) → exit 0.
  - `eslint --fix` on the five files → exit 0, no output.
  - `pnpm exec vitest run --project electron electron/approval electron/dev-cdp electron/debugging-door` → `Test Files 6 passed (6)`, `Tests 148 passed (148)`.
  - The engine check → nothing.
- **Files changed:** `electron/debugging-door.ts`, `debugging-door.test.ts`, `approval-window.ts`, `approval-window.test.ts`, `main.ts`.
- **Branch and commits:** `room/303-a-packaged-app-refuses-to-start-with-kejv`; `cfcea33288` (build), `910e9af64a` (review 305).
- **Not done:** nothing seen on a packaged Windows build (no binary, no Windows). The whole-app lint, the screens' tests and the add-on tests were not run: nothing they cover changed.
- **Next change:** easier: one rule, handed whole parts, one check at start, asked again at each yes. No debt added; the fuses are the next brief.

## Verification

- **6 December 2026, the orchestrator.** Review 305 by another model: pass with should-fix, answered in `910e9af64a`. My run of `78966124f5` merged with `main` (`d67ecd22eef`), on Windows: electron (the Approval files, `dev-cdp`, `debugging-door`, `renderer-heap-flags`, the door, the relay) 278 passed; ui `src/plugins/joybot/chat` 130 passed; typecheck 0; eslint 0 on 5 files; the engine untouched; the diff read for keys, packages, skipped tests.
- **By hand,** the development build told it is packaged (`HERMES_DESKTOP_IS_PACKAGED=1`), with a scratch home: `--remote-debugging-port=…`, `-remote_debugging_port=…` and `NODE_OPTIONS` holding a quoted `--inspect`: each time the box "Joyfillia cannot start" with the sentence and "OK", no child process, the port not answering, nothing written to the scratch home. Picture `docs/process/daily/2026-12-06-303-box.png`. The second app (unpackaged, with its development debugging port) starts as before, with the start-up's new order.
- **Seen:** with `--inspect` Node prints "Debugger listening" before the box: the inspector is open before our code runs. Only the fuses close that (known issues).
- **Not run:** a real packaged build; a refusal from the config file; an inspector opened in a running app on Windows. **Merged, 6 December 2026.**
