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

- **Verdict: pass with should-fix.** Branch is `46c91d95ca`. The rule module is sound: all 12 mutations of it failed a test. Three holes remain, and the first two matter.
- **1. NODE_OPTIONS quoting is missed (should fix, certain).** `debugging-door.ts:13` (`DEBUG_IN_NODE_OPTIONS`) misses quoted options. Node strips quotes. In Node 24, `NODE_OPTIONS='--insp"ect"=0'` and `NODE_OPTIONS='"--inspect=0"'` both opened an inspector, and the regex says `false` for both. I did not run NODE_OPTIONS inside Electron. The packaged build leaves that fuse on, so I expect the same. The bypass also hides the open door from the Approval window. Fix: test the rule on `NODE_OPTIONS.replace(/["\\]/g, '')`, and add a test.
- **2. A config-file refusal can switch the sandbox off (should fix, likely).** The refusal is at `main.ts:1396`. Before it, `main.ts:1201` already wrote the boot marker `{state:'booting'}`, and nothing clears it. The ladder (`windows-sandbox-fallback.ts:60,256`, `BOOT_ABORTS_BEFORE_FALLBACK = 2`) counts each refused start as a boot abort. By reading, the third start sets a sticky `--no-sandbox` that survives fixing the config. Windows and Linux. Not run; the Linux GPU marker is unchecked. Fix: judge the config before the ladder (`HERMES_HOME` needs only `app.getPath('home')`), or clear the marker in the refusal.
- **3. A running app can be opened with a signal (should fix, certain, outside the brief's fuse scope).** Electron 44.9.3, Linux headless, `kill -USR1 <pid>`: `inspector.url()` went from `undefined` to `ws://127.0.0.1:9229/…`, with the app unpackaged. Neither the start rule nor the Approval window sees this. `main.ts:2029` computes `debugging.open` once. A same-user program can therefore press Allow in a packaged app that started clean. Windows' `process._debugProcess` is the likely twin; not run. Fix: `debuggingOpen` also asks `node:inspector`'s `url()`, and `approval-window.ts:320` asks it at each yes (make `open` a function). Add this to the fuse brief and check whether `EnableNodeCliInspectArguments` off also closes SIGUSR1; I did not check.
- **4. The `/` form refuses POSIX paths (note, certain).** `debugging-door.ts:11`: a start with `/inspections/a.pdf` or `/debug/x` is refused. The shape also applies after a `--` terminator. I found no file association or file-argument feature, so the cost is low today. Fix: `/` only on win32, and stop at `--`.
- **5. Linux shows no box (note, certain by Electron's docs).** `electron.d.ts` says `showErrorBox` before `ready` goes to stderr only on Linux. A Linux person sees the app not open. Windows and macOS not seen.
- **6. Wiring tests are text matches (note, certain).** Setting the config-check call to `packaged: false` (`main.ts:1394`) passed all 11 tests. So did `env: {}` in the first check (`main.ts:828`), which means the real NODE_OPTIONS path is untested. The other main.ts mutations all failed a test (`packaged:false` in the first call, `configSwitches: []`, the lock kept, and `exit` or `showBox` replaced with no-ops). Fix: move the two argument lists into `debugging-door.ts` as one function and test it, or pin both lines by regex.
- **7. A wrong comment (note).** The builder says JS runs on after `app.exit`. In Electron 44.9.3, `app.exit(1)` at top level before `ready` stopped the process at once (exit 1, the next line never ran). So nothing runs after a refusal, and the `!START_REFUSED_BY_SWITCH` guards and comments at `main.ts:855` and `main.ts:17877` are belt and braces. They are harmless but misleading.
- **Point 1, shapes.**
  - Noticed: argv `--remote-debugging-*`, `--inspect*`, `--debug*`, in the `=`, `_`, case, one-dash and `/` forms; Chromium's `hasSwitch`; unquoted NODE_OPTIONS; `electron_flags` by planned name.
  - Not noticed: quoted NODE_OPTIONS (finding 1) and a signal (finding 3). Neither is blocked by the rule or the fuses.
  - `--inspect-brk` and NODE_OPTIONS run before any check (the fuse brief).
  - No `.npmrc` or electron config is read at start, and no `inspector.open` or `app.commandLine.appendSwitch` of a debug switch exists after the check. `main.ts:985` is dev only, and a packaged build is closed by `resolveDevCdpPort`.
  - Switches like `--js-flags` and `--enable-features`, and weakening ones like `--load-extension`: I did not check them against Chromium's source.
- **Point 2, order.**
  - Before the first check run the ~800 imports' top-level code and `entry.ts`: proxy env, working directory, a config read on Linux, and a WSL parent that spawns a child with the same argv, which then refuses. I found no lock, IPC, window or engine start, but I did not audit every module's top level.
  - The first check is before the lock and before any `app.on`. A refused start does not touch a running Joyfillia.
  - The config case is late (finding 2): the lock is held, the userData path is set, the sandbox marker is written, and on Windows an ACL repair may have run. No window or engine, because the exit is immediate.
- **Point 3, wrongly refused.** Ordinary starts pass: the in-app relaunches (tested), the updater, protocol links by reading, `--no-sandbox`. The only wrong refusal I found is finding 4. Refusing harmless `--debug-*` Chromium switches costs little: rare, and refused loudly.
- **Point 4, `HERMES_DESKTOP_IS_PACKAGED`.** `scripts/bundle-electron-main.mjs:57` bakes it as `true` into stamped packaged bundles. So the check is always on there, and the env can only add strictness in dev. A Low command gains nothing from its absence. I did not check when the stamp is missing; then it falls back to `app.isPackaged`.
- **Point 5, Approval window.** The new rule is a strict superset of the old (`debug[-_]port` is inside `debug`). `allowUnderDebugging` is unchanged. No yes is let through. A dev run with a `/debug…` argument now refuses a yes. `open` is still a start-time snapshot (finding 3).
- **Point 6, tests.** I ran `vitest --project electron electron/approval electron/dev-cdp electron/debugging-door` with Node 26.14: 6 files and 144 tests passed. I mutated 12 rules (unpackaged refused, config, NODE_OPTIONS, `/`, `_`, case, `hasSwitch`, `debug`, exit code, one dash, `hasSwitch` names, argv slice) and each failed a test. The two moved tests lost nothing: the bodies are identical and only the import changed; the doubled blank line was dropped.
- **Not checked:** Windows and macOS (box, exit, the signal twin); a packaged build; NODE_OPTIONS inside Electron; typecheck, lint, the engine check; Chromium's full switch list.

## Verification

- **6 December 2026, the orchestrator:** the Report read (taken with `git show`; the reviewer's branch changes only this file). Pass with should-fix. Findings 1 (quoted `NODE_OPTIONS`), 2 (a config-file refusal counted as a failed boot, leading to `--no-sandbox`), 3 (an inspector opened by a signal: the Approval window to ask at each yes) and the two surviving mutations sent to brief 303's builder before the merge.
