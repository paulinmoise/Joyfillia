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

## Verification
