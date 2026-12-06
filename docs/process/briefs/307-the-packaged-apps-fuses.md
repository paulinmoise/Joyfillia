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

**Who relies on the three fuses being on: nothing in the shipped app.** Searched `apps/desktop` (`electron/`, `scripts/`, config), the root `scripts/`, the engine and the add-on for `ELECTRON_RUN_AS_NODE`, `fork(`, `utilityProcess`, `process.execPath`, `NODE_OPTIONS`, `--inspect`:

- `RunAsNode`: no runtime user. Every `process.execPath` start runs the app as the app: the relaunch (`app-relaunch.ts`, `relaunch-target.ts`, `linux-sandbox-relaunch.ts`), the updater's hand-off (`updater/checkout.ts:604,735`: `-RelaunchExe` for the PowerShell waiter, `channel-native.ts:119`), the WSLg launcher (`wslg-launch-process.ts:45`, same argv, no `ELECTRON_RUN_AS_NODE`). There is no `fork` and no `utilityProcess`. The engine starts as Python; `HERMES_NODE` is a separate bundled Node, not Electron. The MSIX command-line aliases are Python launchers in `agent-payload/bin` (`before-build.mjs:168`). `hermes_cli/main_desktop_apparmor.py:73` only strips the variable. The one user is a build-time script, `scripts/probe-prepared-native.mjs:60`. It runs the raw Electron from the prepared zip, never the packaged copy. Fuses are flipped only on the packaged copy, so it is unchanged.
- `EnableNodeOptionsEnvironmentVariable`: the packaged app sets no `NODE_OPTIONS` for itself. The ones in `run-electron-builder.mjs` and `scripts/build/web.mjs` are for the build's own Node.
- `EnableNodeCliInspectArguments`: only the updater's relaunch filter (`updater-process.ts:475`) mentions `--inspect`, to drop it.
- Development run: `pnpm run dev` uses `node_modules/electron`. The packager flips fuses only in `appOutDir` (its copy, `platformPackager.js:375`), so dev is unchanged.

**The packager has it.** `app-builder-lib@27.0.0-alpha.6` (the installed pin, with `@electron/fuses@2.1.3` in the lock) reads `electronFuses` (`dist/configuration.d.ts:428`). It flips them after `afterPack` and before signing (`platformPackager.js:308-318`). So the order is: `afterExtract` stamp, `afterPack` sanitising and batch signing, fuses, the exe's own signature. Windows uses `win.executableName` for the exe (`appInfo.js:50`). No new package and no lock change.

**The change (files):**
1. `apps/desktop/electron-builder.config.cjs`: `electronFuses: { runAsNode: false, enableNodeOptionsEnvironmentVariable: false, enableNodeCliInspectArguments: false }`, with a `JOYBOT:` comment (brief 307, ledger item 2). Every other fuse is left unset, so Electron's default stays.
2. `apps/desktop/electron-fuses.cjs` (new, CommonJS beside `product-identity.cjs` and `update-feed.cjs` so the `.cjs` config can `require` it) is the one place that states the fuses that must be off. It reads the fuse wire from a built program: it finds the sentinel `dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX`, then reads the version byte, the length and one state byte per fuse (`0` off, `1` on, `r` removed). It reports by name and fails when a required one is on, absent or unreadable, or when the sentinel is missing or appears twice with different states. As a command: `node electron-fuses.cjs <exe or .app>`. The config imports the list from it, so the config and the check cannot drift. It is about 40 lines and uses no `@electron/fuses`, which is not our dependency.
3. `apps/desktop/scripts/electron-fuses.test.mjs` (new, beside the other packaging tests), test first. It uses synthetic binaries: all three off passes; each one on fails and names it; a missing sentinel, a short wire and a removed fuse fail. It also checks that the config's `electronFuses` sets exactly the three to `false`.

**Order of slices:** (a) reader and tests, each seen failing; (b) the config plus its test; (c) the real binary: a Linux `pnpm run pack` (`--dir`) here if the sandbox can build it, then the reader on `release/linux-unpacked/<exe>`, plus `ELECTRON_RUN_AS_NODE=1`, `NODE_OPTIONS=--inspect`, `--inspect-brk` and `kill -USR1` against it. If the full build is too heavy here, I say so and the Windows run below is the first real reading.

**Windows, for the orchestrator** (from `apps/desktop`, tools active): `pnpm run pack`. Then `node electron-fuses.cjs release\win-unpacked\<win executable>.exe`, which prints each fuse and exits 0. Then, by hand, on that exe:
- `$env:ELECTRON_RUN_AS_NODE=1; & .\<exe> -e "console.log(1)"` starts the app, not Node.
- `--inspect=9229` and `--inspect-brk` print no "Debugger listening", and port 9229 does not answer.
- `$env:NODE_OPTIONS='--inspect'` gives the same.

`process._debugProcess(<pid>)` from another Node is not proven closed by these fuses: try it and record it.

**Other fuses I would also set (not now; each needs its own yes and a test on Windows and Mac):**
- `enableEmbeddedAsarIntegrityValidation` + `onlyLoadAppFromAsar`: this blocks swapping the app's code on disk. But `asar.unpack` includes `dist/**`, so the main code sits outside the asar and integrity would not cover it. That needs repacking first. Highest value, highest risk.
- `enableCookieEncryption`: this is one-way. It would need a check that sign-in state survives.
- `grantFileProtocolExtraPrivileges: false`: only after checking that no window loads `file://`.

**Risks:**
- A fuse that never flipped would fail silently. The read-back check closes that.
- On Mac, the universal build skips fuses per slice (`macPackager.js:153`). We build per arch, but the check runs on whatever binary it is given.
- Electron's docs say `EnableNodeCliInspectArguments` off also stops SIGUSR1. Slice (c) tests that on Linux.
- The updater's relaunch passes no switch, as reviewed in 303.

**Check:** the "Done when" list, plus `pnpm exec vitest run` on the two new test files and `after-pack*`/`after-extract*`.

## Report

**Round 1** (`920708e1a8`; full report in `b8f3f7119c`): `electronFuses` turns the three fuses off, `electron-fuses.cjs` reads them back, and every strict package build fails when one is on. A Linux pack showed the three off and all four tries closed. Checked on Windows by the orchestrator, 7 December.

**Send-back 1** (`50d7b7bb0a`, on the same branch, after merging `origin/main`):
- **Finding 1, a closed Windows terminal.** New `electron/pty-kill.ts` owns how a pty ends. On Windows, while the shell still runs, it calls `taskkill /PID <shell pid> /T /F`: `%SystemRoot%\System32\taskkill.exe` (refused unless that is an absolute drive path), fixed arguments, no shell, hidden window, 5 s timeout. Exit 128 ("not found") is not an error; any other failure is logged. Then it replaces node-pty's `_agent._getConsoleProcessList` with an empty list, so node-pty's own `kill()` never forks, and closes the pty. Once node-pty has reported the exit, the tree kill is skipped: node-pty closed the shell's handle (`conpty.cc:105`), so the pid may already name another process. All four kill sites in `terminal-ipc.ts` (dispose, SSH teardown, shutdown through dispose, after exit) go through it, each with a `JOYBOT:` comment.
- **Why not `useConptyDll: true`:** in node-pty 1.1.0 its kill only closes the console (`windowsPtyAgent.js`, the DLL branch). It kills no process list, so it would not stop the children either, and it changes the console host of every terminal. I did not check the packaged files for the DLL because I did not choose it. By reading, `stage-native-deps.mjs:333` copies `prebuilds/<platform-arch>/conpty/`.
- **Shortcut, named:** the agent is reached through node-pty's private `_agent._getConsoleProcessList`. `pty-kill.test.ts` runs node-pty's real `WindowsPtyAgent.prototype.kill`, so a node-pty that renames it fails a test. If it is missing at run time, a log line says so. Revisit on a node-pty upgrade (owner: whoever upgrades it).
- **Tests, each seen failing first** (the module missing; the Windows dispose order): `pty-kill.test.ts` (8). One test is a control: node-pty's real kill with Electron's throwing `fork` forks once and leaves an unhandled rejection. Another fails if a kill calls `fork`: none, no rejection, and `tree 4242` before `pty closed`. The others: an exited shell gets no tree kill; a failed taskkill is logged and the pty still closes; a missing agent hook is logged; nothing changes outside Windows; the fixed program and arguments; exit 128. In `terminal-pty-dispose.test.ts` one new test covers the wiring on Windows (dispose: tree then close; after exit: no tree). The two existing tests there are unchanged; `startSession` takes `isWindows`, default `false`.
- **Finding 4:** `electronFusesConfig()` is now built from `Object.keys(REQUIRED_OFF)`. This is a refactor, so no new failing test; the existing literal tests still pin both.
- **Commands** (from `apps/desktop`, tools active):
  - `pnpm run typecheck` → exit 0 (the first run gave one TS2345 in `pty-kill.ts`, fixed).
  - eslint on the 5 changed files → exit 0 (the first run flagged an `import()` type, fixed).
  - `vitest run --project electron electron/pty-kill electron/terminal scripts/electron-fuses scripts/run-electron-builder scripts/after-pack scripts/after-extract scripts/before-pack scripts/prepared-packaging` → `Test Files 15 passed | 1 skipped (16)`, `Tests 65 passed | 2 skipped (67)`.
  - The engine check → nothing.
  - The commit hook (`just eslint`) passed with the tools active.
- **Not run:** Windows. The kill was not seen on a real console; a Linux sandbox cannot.
- **Windows steps** (on this branch: `pnpm run pack`, then start `release\win-unpacked\<exe>.exe`):
  1. Open a terminal tab and run `node -e "setInterval(()=>{},1e3)"` (or `ping -t 127.0.0.1`).
  2. In PowerShell outside the app, note the pid: `Get-CimInstance Win32_Process -Filter "Name='node.exe' OR Name='PING.EXE'" | Select ProcessId,ParentProcessId,CommandLine`.
  3. Close the tab, then run the same command again: the process is gone.
  4. Check that the app's log has no "runAsNode fuse is disabled" and no "could not end the shell's processes".
  5. Repeat with the app closed instead of the tab, then with `exit` typed in the shell (the shell ends on its own; no tree kill, no error).
  6. Control: the same on `main`'s package should leave the process running.
- **Next change:** easier. One module decides how a terminal ends, and a test fails if a kill forks or node-pty's hook moves. Debt: the private hook above.


**Send-back 2** (`bf9a513a01`, my test only):
- **Cause:** my fixture gave `readPackagingInputs` no Windows tool selection (`toolsets.winCodeSign`, `windows.dotnetRoot`; `prepared-packaging.mjs:117`). On a Windows host the target is `win32-*`, so it failed before the read-back. Reproduced on Linux by asking for the Windows target (`--win`): the same "Missing Windows tool selection".
- **Fix:** the fixture now has both (empty owned folders, digested by `publishPackagingInputs`). The test runs once per target, `--win`, `--linux` and `--mac`, on every host, so the Windows admission and the `win-unpacked` read-back are tested on Linux and Mac too. The engine's own "validate-only" test is unchanged; on Windows it still fails as you recorded. No other new test uses that fixture. With the read-back removed from `run-electron-builder.mjs` (by hand, then restored), all three failed (`3 failed | 5 passed`).
- **Commands** (from `apps/desktop`, Linux): `vitest run --project electron scripts/run-electron-builder.test.mjs` → `Tests 8 passed (8)`. With `scripts/electron-fuses`, the packaging tests, `electron/pty-kill` and `electron/terminal` → `Test Files 15 passed | 1 skipped (16)`, `Tests 67 passed | 2 skipped (69)`. `pnpm run typecheck` → 0. eslint on the file → 0. The engine check → nothing. **Not run:** Windows.
- **The one command on Windows** (from `apps/desktop`, tools active): `pnpm exec vitest run --project electron scripts/run-electron-builder.test.mjs -t "a strict"` → expect `3 passed`, with the engine's test skipped by the filter.

## Verification

(The orchestrator writes this: what was run, the result, the date.)

7 December 2026, the orchestrator, on Windows 11, the branch's head `337f61a20f` merged on `main`.

- `pnpm run pack`: exit 0, with the read-back inside it. `node electron-fuses.cjs release\win-unpacked\Joyfillia.exe`: `runAsNode`, `enableNodeOptionsEnvironmentVariable`, `enableNodeCliInspectArguments` all off, exit 0.
- On that package, scratch data only: `ELECTRON_RUN_AS_NODE=1 -e "console.log(1)"` printed no 1 and started the app as the app; `--inspect-brk=9241` and `--inspect=9243` gave the refusal box, no listening port, no "Debugger listening"; `NODE_OPTIONS=--inspect=9242` opened no port and the app started; `process._debugProcess(pid)` threw and 9229 stayed closed; an ordinary start reached "gateway is ready" and listed its Agents.
- Review 309 by another model: pass with should-fix. Its finding 1 (a terminal's kill forks) fixed by the builder; seen on the real app (development build): `ping -t` left running in a terminal was gone 4 s after the terminal was disposed, no error in the log. I read `pty-kill.ts`: one fixed program from System32, fixed arguments, a pid that is checked to be a whole number, no shell.
- Tests on Windows: `pty-kill`, the terminal files, `electron-fuses`, `run-electron-builder`, `debugging-door`: 60 passed, 1 failed. The one is the engine's own "validate-only admits real prepared inputs" and fails the same way on `main` (run the same day: "Missing Windows tool selection"). typecheck exit 0; eslint exit 0; the engine check prints nothing; no dependency or lock-file change.
- Not run: a terminal closed in the packaged build itself (it has no debugging port to drive); a Mac build; an update relaunch; an installed (not unpacked) build.
- Merged as `37c97e9562`.
