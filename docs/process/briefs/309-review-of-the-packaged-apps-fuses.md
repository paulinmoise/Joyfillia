# 309: review of the packaged app's fuses being turned off (brief 307)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a scoped review of a change to how the packaged app is built and what its program can be made to do
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/307-the-packaged-app-s-fuses-are-turned-vja3` at `b8f3f7119c` or later. The diff to read is `origin/main...` that branch
- **Approach first:** no

## Goal

Brief 307 turns three build-time switches of the packaged program off (`runAsNode`, `enableNodeOptionsEnvironmentVariable`, `enableNodeCliInspectArguments`), keeps the list in `apps/desktop/electron-fuses.cjs`, and makes every package build read the switches back from the built program and fail when one is on.

Say whether a packaged Joyfillia can still be made to run someone else's code or open a debugger through these three roads, whether the read-back can pass while a switch is on, and whether anything Joyfillia itself does stops working with them off.

## Read first

- Brief 307 with the builder's Report, on the branch: `docs/process/briefs/307-the-packaged-apps-fuses.md`
- Brief 303 and review 305 on `main`; "The Approval window" in `docs/process/known-issues.md`
- The diff: `apps/desktop/electron-builder.config.cjs`, `apps/desktop/electron-fuses.cjs`, `apps/desktop/scripts/run-electron-builder.mjs`, the tests

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. The other fuses (archive integrity, cookie encryption, `file:` privileges): the builder lists them for a later brief. What review 305 and known issues already list.

## Constraints

Look for, by name:

1. **Who needs the switches on.** Every place in `apps/desktop` and `joybot-engine` that starts the app's own program as plain Node, sets `ELECTRON_RUN_AS_NODE`, passes `NODE_OPTIONS`, or forks a helper (`child_process.fork`, `utilityProcess`, the updater, the engine's launcher, the terminal's helper, any script run after install). With the switches off, what breaks, and is it only in a packaged build so that no test sees it?
2. **The read-back.** Can it pass on the wrong file (a helper program, a stale build, another platform's output), on a program with no fuse block, or when the tool that reads fails? Does every packaging road run it (`pack`, `dist`, each platform target, the bundled variant), and can a flag or a variable skip it? What does it do for a universal Mac build with two programs?
3. **The list.** One list on both sides (what is set, what is checked)? A fuse named wrongly is silently ignored: is that caught? Does the version of the fuse tool match the Electron version in use?
4. **What stays open.** With the three off: `--remote-debugging-port` and the other Chromium switches (brief 303 judges them: still so?), `process._debugProcess` and the Windows way of opening an inspector in a running process, a signal, `--require`/`--import` given on the command line, `ELECTRON_*` variables that still work, a replaced `app.asar` (archive integrity is off: say plainly what that leaves).
5. **The 303 refusal.** The builder saw that with `NODE_OPTIONS=--inspect` the 303 refusal no longer fires and the app starts. Is that safe (the variable is dropped before Node reads it), or is a person now started under something 303 would have refused?
6. **Dependencies and the build.** No new dependency and no lock-file change: check. Anything downloaded or run at build time that was not before.
7. **The tests.** Run them. Loosen each rule (a fuse left on, the read-back skipped, the wrong file read); does a test fail each time?

## Threat note (tier 3 only)

Wrong one way, the packaged app cannot start its own helpers and a person has no working Joyfillia after an update. Wrong the other way, a program at the person's level starts Joyfillia's signed program as plain Node, or with a debugger, and answers Approvals as if it were the app.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown, how sure, and the smallest fix; your answer to points 1, 2 and 5 even when nothing is found; what you could not check. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

**Verdict: pass with should-fix.** The three roads are closed and the read-back is sound. One Windows break was missed (1), and two behaviour changes are not written down (2, 3). Range `origin/main...b8f3f7119c`: 6 files, no lock or `package.json` change, no check weakened. I could not build or run Windows or macOS.

**Findings, most serious first**

1. **should-fix, likely: a terminal on Windows no longer kills what the shell started.** `node-pty@1.1.0` `lib/windowsPtyAgent.js:181-184` forks `conpty_console_list_agent` (`child_process.fork`) on every `pty.kill()` when `useConptyDll` is off. `terminal-ipc.ts:402` does not set it, and kill is called at `:265`, `:290`, `:435`. With `runAsNode` off, Electron's `lib/node/init.ts` (v44.9.3) makes `fork` throw: "child_process.fork() is not supported when the runAsNode fuse is disabled". Shown: a packaged-layout Electron 44.9.3, fuse flipped, `fork` returned a pid with the fuse on and threw with it off. The throw is inside a Promise, so `kill()` still closes the pty, but the console's process list is not killed (the case node-pty's own comment ties to vscode#26807) and an unhandled rejection is logged (`crash-forensics.ts:83`). No test sees it; the builder's "there is no `fork`" read only our own code. Sure of the throw and the call; unsure how often a child survives: on Windows, open a terminal, run `node -e "setInterval(()=>{},1e3)"`, close the tab, look for the process. Fix if one survives: kill the tree from `terminal-ipc.ts` (`taskkill /T /F /PID`) before `pty.kill()`, or `useConptyDll: true` (needs its own packaged check). Not a reason to turn `runAsNode` back on.
2. **should-fix, certain: `NODE_EXTRA_CA_CERTS` is removed from the app's environment**, and so from the engine and its tools. Electron `node_bindings.cc` (`SetNodeOptions`) unsets it and `NODE_OPTIONS` when the `NODE_OPTIONS` fuse is off. Shown: with the fuse on the app saw it, with the fuse off it did not. A person behind a TLS-inspecting proxy who set it loses trust in that CA for the app's Node and for anything the engine starts from the app's environment. Nothing in the repo reads it. Fix: write it down in known issues, or pass the file by a setting of ours. A note, not a block.
3. **note, certain: `e2e/core/packaged-smoke.spec.ts` can no longer run** (Playwright's `_electron.launch` needs `--inspect`; 303 already refused it; `fixtures.ts:465` still names `Hermes.exe`). It is in none of our checks. Name it in known issues.
4. **nit, certain: two lists in one file.** `electron-fuses.cjs:21` writes the names out again instead of `Object.keys(REQUIRED_OFF)`. The test pins both, so no drift can pass. Smallest fix: derive the config from `REQUIRED_OFF`.

**Point 1, who needs the switches.** Nothing in the shipped app except node-pty (finding 1). Checked: every `process.execPath` start (relaunch, `wslg-launch-process.ts:45`, the updater's `-RelaunchExe`) starts the app as the app; no `utilityProcess`, no `ELECTRON_RUN_AS_NODE` outside `probe-prepared-native.mjs` (raw Electron from the zip, never the packaged copy) and `main_desktop_apparmor.py:73` (strips it); MSIX aliases are Python launchers; the engine uses its own Python and `HERMES_NODE`; direct dependencies (`electron-updater`, `simple-git`, `get-windows`, `dbus-native`) hold no `fork`. Packaged-only: yes.

**Point 2, the read-back.** It cannot pass on a program with no wire (no program found, or "no fuse wire found"), on an absent, removed, strange or non-v1 byte, or on one of two slices on; a read error throws and the build exits non-zero. Arguments are strictly admitted (`validatePreparedBuilderArgs`), so the folder read is the target built, `-c.directories.output=` included (the stage-and-swap in `main_desktop.py:1512` and the release path `scripts/bundles/desktop.py:136` both go through it). Every road (`pack`, `dist*`, bundled, the engine's local build, the release build) calls `run-electron-builder.mjs`; no flag or variable skips it, but `--validate-only` builds nothing and a direct `electron-builder` call skips it (none found in `.github` or `scripts`). Universal: `app-builder-lib` flips on the merged app (`macPackager.js`, after the merge) and every wire is checked; source builds refuse `--universal`. Helpers are ignored on purpose; a second Electron copy would be checked. Real wire of Electron 44.9.3 is v1, length 9, and the reader parsed it. A stale folder is not read: a failed build returns first.

**Point 3, the list.** Names match `app-builder-lib@27.0.0-alpha.6` (`platformPackager.js:336-346`) and indexes match `@electron/fuses@2.1.3` (lock, `FuseV1Options`, 9 fuses). A wrong name is not caught by the packager, but it is by the read-back and by the test's literals.

**Point 4, what stays open.** Shown on the real binary with fuses off: `--inspect-brk` and `NODE_OPTIONS=--inspect` open no port; `kill -USR1` opens none; `--remote-debugging-port` still opens Chromium's port at once (unchanged; 303's refusal runs when `main.ts` loads, so the port is open until then; it gives no way into the main process, but nobody measured it). `--require`, `--import` and `--inspect*` are not on Electron's allowed list for a packaged app (`IsAllowedOption`). Other Chromium switches (`--js-flags`, `--renderer-cmd-prefix`, `--utility-cmd-prefix`, `--load-extension`) are not refused by 303 and review 305 did not check them. **Archive integrity is off**: a program that can write the install folder (a copied folder, an AppImage, or an unpacked `resources/app` that wins over `app.asar`) runs its own code inside the signed program; `dist/**` is outside the archive anyway. MSIX's read-only folder is the only guard on Windows. The three fuses do not touch this. `process._debugProcess` on Windows: not run; by Node's source the debug handler is not started (`kNoStartDebugSignalHandler`), so it should fail.

**Point 5, the 303 refusal.** Safe. Electron unsets `NODE_OPTIONS` from the environment (`node_bindings.cc`, else branch) and sets `kDisableNodeOptionsEnv`, so 303 sees nothing and Node never read it. Shown with `NODE_OPTIONS=--inspect=9355` and `--inspect-brk=9356` on a fuse-off binary: both ports closed. Nobody is started under something 303 would have refused. The NODE_OPTIONS test in `debugging-door.ts` is now defence in depth for a packaged start.

**Point 6.** No new dependency, lock file or download at build time; `@electron/fuses` was already run by the packager.

**Point 7, tests.** `vitest run --project electron scripts/electron-fuses scripts/run-electron-builder`: 14 passed. I loosened 11 rules (skip the read-back, only "on" fails, first wire only, wrong arch folder, no version check, inspect left on, no-program passes, no `electronFuses` in config, output override ignored, a misnamed key, no wire filter): each made a test fail. `tsc` on the config and eslint on the 5 files: exit 0. Engine check: nothing.

**Not checked:** Windows and macOS builds; finding 1's real effect; the updater and engine start on a packaged build; macOS signing order (fuses flip after `sign-nested-chromium`; the packager signs after).

## Verification

7 December 2026, the orchestrator. Read the Report from the reviewer's branch (`git diff --stat main...` showed this file only; the branch is not merged). Finding 1 (a terminal's kill forks a helper, which a packaged app with `runAsNode` off cannot do) and finding 4 sent back to brief 307's builder the same day. Findings 2 and 3 written in known issues. Not run by me: finding 1 on Windows (a packaged build has no debugging port to drive its terminal); the reviewer showed the throw on a fuse-flipped Electron 44.9.3.
