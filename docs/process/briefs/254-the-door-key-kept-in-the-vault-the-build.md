# 254: the key between the app and its engine, made by the engine and kept in the Vault: the build

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The door that keeps a program at Low out of Joyfillia's own settings, and the Vault
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (it needs Windows and real processes), its own worktree
- **Base:** `main`
- **Approach first:** no. The approach is approved: brief 250's "Approach" **with every change of review 253** (both on `main`; the Owner's ruling of 27 November 2026 in the ledger: the engine makes the key, kept in the Vault). Where they and the code disagree, or two of them disagree with each other, stop and report

## Goal

On a computer where the app runs above Medium, every call of the app to its engine is refused and Joyfillia is dead. After this job: a caller whose level Windows will not let the engine read passes the door only if it shows the key the running engine made; a caller whose level can be read is judged exactly as today; a program at Low cannot get the key, cannot stand in for the engine to be handed it, and is refused at the door even with it.

Today's problem: solved for the app above Medium. The next change: the verdict keeps one owner (`plugin_api._below_medium`), the level one owner (`low.caller_level`, unchanged), the key's keeping one owner (the Vault's module), the app's reading of it one place.

## Read first

- Brief 250, "Approach", whole; brief 253, "Report" and "Verification", whole: its two blocking points and its seven smaller changes are requirements here, each one
- Briefs 238 (part 1) and 239 (Report)
- `docs/process/briefs/236-the-fifth-real-app-round.md`: how a second app is started beside the open one
- `JOYFILLIA.md` rule 5: every edit in the engine's app carries a `JOYBOT:` comment that says why

## The requirements review 253 adds, by name

1. **The key is tied to its engine:** the file holds its engine's port and process number; the helper gives the key only when the process listening on the dialled port is that process; the app sends the key to that port only. No key is kept when the engine is not bound to a loopback address. (Finding 2; W1 held on Windows, so the approach stands.)
2. **The helper** runs isolated (`-I`), in the closed folder of brief 223, with the least environment that works; it is handed the id only, never the key on a command line; it gives the key to its parent only.
3. **The main socket** (`/api/ws`) and every other road that does not pass the door: the header is never sent there, or is stripped; say which, per road, with a test.
4. **The Vault's own check** must not fail a hand-over (`LEFT_OPEN`) because door files come and go; the Vault's sweeps, counts and back-ups do not take the file for an entry.
5. The remaining smaller changes of review 253, each by its number, each with a test or a line in the Report saying why none is possible.
6. **The record:** row 25 of `docs/engineering/threat-model.md` does not say "Wall" for this door while the renderer hole (brief 252) is open: it says what the key buys (Joyfillia works above Medium) and what it does not.

## In scope

- Slice 1, the add-on: `dashboard/plugin_api.py`, the Vault's module for keeping the file, the add-on's load; the helper; new tests in `joybot-engine/tests`; `VERSION` raised by one
- Slice 2, the app: the fewest `JOYBOT:`-marked edits in `apps/desktop/electron/` (not `backend-env.ts`, as 250 says), with tests beside them
- The line in `threat-model.md`. "Report" in this file

## Not in scope

`low.caller_level` and `_process_level` (unchanged). Any existing test (none changed, skipped or deleted; if one must, stop). The renderer (`apps/desktop/src`): the key never reaches it. The engine's Python folders. The renderer hole. Known issues, the ledger, the board. The app that is open on this computer and its engine: never stopped, restarted or probed; before any gateway of your own is stopped, count Approvals as 0 on it. The Owner's data folders: never read, listed, or their paths written. Ports 5174, 9222, 5195, 9345.

## Constraints

- Tests first, on Windows, with real processes, through public behaviour: every row of 250's table of cases, plus W2 (a stand-in on a dead engine's port after a restart is not handed the key; it prints header names only), plus the app closed and opened again while the engine runs, plus an engine started from a shell.
- 32 random bytes; compared with `hmac.compare_digest`; never logged, printed, shown in an error, put on a command line, in the environment, or in a test's output. No key kept → the door behaves exactly as today, and the app's failure says so with the text it has today (if words on a screen must change, stop: that is a design).
- "Cannot be found" stays a refusal. A readable caller at Low is refused even with the right key.
- No new dependency. Two commits at least: slice 1, then slice 2. Slice 1 alone leaves everything as today.
- Kill only processes you started, by PID. Scratch folders outside the repository and not at a drive's root, removed when done.
- Another worker (brief 252) probes a scratch app of its own on this computer at the same time: own ports, own folders, never each other's processes.

## Threat note

Who gains if this is wrong: an Agent's command at Low. The ways review 253 names: a stand-in listener that is handed the key; the key seen where it travels (a proxy setting, a debugging port, a log, an error); the helper started or imitated by Low; the id on the refusal steering the app to a file of the attacker's choosing; the retry making a route's effect happen twice. The tests prove the door's answers for real processes. They do not prove the renderer cannot be made to ask for the app: say so in the Report.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`.

## Done when

- From the root, on Windows: your new test files pass; `test_low*.py`, the Vault's test files and the existing tests of `_below_medium` pass unchanged.
- From `apps/desktop`: `pnpm run typecheck`, `pnpm run lint` (0 errors, the warning count unchanged), the tests beside your edits, and `pnpm exec vitest run --project ui src/plugins/joybot` pass.
- The engine check prints nothing; every edit in the engine's app carries a `JOYBOT:` comment.
- **On a second app of your own**, own new data folder on a short path, own ports, started from a shell at High with its program file unlabelled: Home reads Missions; a message to the Chief of Staff sends (with no model key the app's own "connect a model" answer counts); the log holds 0 lines "only from the app" over two minutes; close the app, open it again while its engine runs: the same; a request to the engine's port from a program at Low gets 403, with and without the key. A picture of Home, kept outside the repository, its path in the Report. Every process you started is stopped by PID.
- The Report (30 lines at most): the requirements above one by one with file, line and test; the commands and their last lines; the two questions; what is not done.

## Stop and report if

- the same error or failed check comes a second time
- a call path from the app to its local engine cannot carry the header without touching the renderer
- words on a screen would have to change
- something outside the scope must be touched

## Report

(The worker writes this.)

## Verification