# 239: the key between the app and its engine: an app above Medium works again

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The door that keeps a program at Low out of Joyfillia's own settings
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (it needs Windows and real processes), its own worktree
- **Base:** `main`
- **Approach first:** no. The approach is approved: `docs/process/briefs/238-an-app-above-medium-and-its-engine.md`, "Approach", part 4, option B, slices 1 and 2 (the orchestrator's ruling of 27 November 2026 in the ledger, on the Owner's word that this fault is fixed before the path module's callers move). Build exactly that. Where it and the code disagree, stop and report

## Goal

On a computer where the app runs above Medium (Windows's account control off, as on the Owner's own computer, or "Run as administrator"), every call of the app to its engine is refused, and Joyfillia is dead. After this job: a caller whose level Windows will not let the engine read passes the door only if it shows a key the app made at that engine's start; a caller whose level can be read is judged exactly as today.

Today's problem: solved for the app above Medium. The next change: the verdict keeps one owner, `dashboard/plugin_api.py` `_below_medium`; the level keeps one owner, `low.caller_level`, unchanged; the key is made in one place, `apps/desktop/electron/backend-env.ts`.

## Read first

- Brief 238, whole: the reproduction (part 1), the table of options, part 4 (your plan), part 5
- `docs/process/briefs/236-the-fifth-real-app-round.md`: how a second app is started beside the open one
- `joybot-engine/addon/joybot/dashboard/plugin_api.py:181-230`, `low.py` (`caller_level`), their tests
- `apps/desktop/electron/backend-env.ts`, and in `main.ts` the request helper and the session's request hook that part 4 names
- `JOYFILLIA.md` rule 5: every edit in the engine's app carries a `JOYBOT:` comment that says why

## In scope

- Slice 1, the add-on: `dashboard/plugin_api.py` (and the add-on's load, where the key is taken out of the environment), new tests in `joybot-engine/tests`, `VERSION` raised by one
- Slice 2, the app: `apps/desktop/electron/backend-env.ts` and the fewest marked edits in `apps/desktop/electron/main.ts`, with tests beside them
- "Report" in this file

## Not in scope

`low.caller_level` and `_process_level` (unchanged). Any existing test (none changed, skipped or deleted). The renderer (`apps/desktop/src`): the key never reaches it. The engine's Python folders. Option C. The renderer and GPU-process hole of part 5 (its own brief). Known issues, the ledger, the threat model, the board. The app that is open on this computer and its engine: never stopped, never restarted; the Owner's data folders: never read.

## Constraints

- Tests first, on Windows, with real processes, through public behaviour, as part 4 lists them: Low with and without the key → 403; an unreadable caller without a key or with a wrong one → 403, with the key → 200; a readable caller → as today; the route behind never sees the header; the key is gone from the engine's environment after load, and a command started the way the engine starts commands does not have it. In the app: a fresh key at each engine start; the header goes to the local engine's address only, never to a remote connection.
- 32 random bytes; compared with `hmac.compare_digest`; never logged, printed, written to a file, shown in an error, or put in a test's output. No key in the environment → behaviour exactly as today.
- "Cannot be found" stays a refusal. A readable Low caller is refused even with the right key.
- No new dependency.
- Two commits at least: slice 1, then slice 2. Slice 1 alone must leave everything as today.

## Threat note

Who gains if this is wrong: an Agent's command at Low, which must not reach Joyfillia's settings, Budgets, Approvals or the Vault through the local web API. Ways to think about: the key leaking into a command's environment, a log, an error, the renderer, a secondary profile, a plugin's route; a Low program that hides its own level and replays a header it saw; the header sent to a remote engine. The tests above prove the door's answers for real processes; they do not prove the renderer cannot be made to ask for the app (part 5): say so in the Report.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`.

## Done when

- From the root: `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider -k "<your new tests' file>"` passes on Windows, and the files `test_low*.py` and the existing tests of `_below_medium` pass unchanged.
- From `apps/desktop`: `pnpm run typecheck`, `pnpm run lint`, the tests beside your edits, and `pnpm exec vitest run --project ui src/plugins/joybot` pass.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing; `git grep -n "JOYBOT:"` shows a comment on each edit in the engine's app.
- **On the real app**, a second app on its own new data folder and its own ports (not 5174, 9222, 5195, 9345), started from a shell at High with its program file unlabelled: Home reads Missions, a message to the Chief of Staff sends (with no model key the app's own "connect a model" answer counts), `desktop.log` holds 0 lines "only from the app" over two minutes; a request to the engine's port from a program at Low still gets 403. A picture of Home, kept outside the repository, its path in the Report. Every process you started is stopped by PID.
- The Report (30 lines at most) with the two questions, the commands and their last lines.

## Stop and report if

- the same error or failed check comes a second time
- a call path from the app to its local engine cannot carry the header without touching the renderer
- something outside the scope must be touched

## Report

27 November 2026, by the worker (Opus 5.5, high). **Stopped before building**, under "Where it and the code disagree, stop and report". No code, no test, no process started; this file is the only change.

**The disagreement (read, not run).** Part 4 of 238 has the app make the key "at each engine start" in `backend-env.ts`. The app never starts the engine. It runs a short client, `gateway ensure`, that **attaches to an engine already running** or starts one (`electron/local-gateway.ts:16-24`, "the gateway this starts outlives a dev session"; `main.ts` ~11344, "the per-host gateway Desktop attaches to (it never owns that process)"; `hermes_cli/gateway_runtime.py:414`, attach first, an existing service next). So a key made by the app matches only when that one client started the engine. It does not match:

1. **The app closed and opened again while its engine runs** (`JOYFILLIA.md`: closing the window leaves the engine running). The new app has a new key; the engine has the old one. On the Owner's computer the app would be dead again after the first close.
2. An engine started from a shell (`gateway restart --detach` after `install.py`, rule 4) or as a service: no key at all, so as today.
3. A second profile's `gateway ensure` in the same session, if the key is made per call: it attaches to the same engine with a different key.

A key made once per app process fixes 3 only. Building it would ship a fix that fails in the most common use, so I did not.

**Options for the orchestrator (read, not run; none probed):**

- **B1. The engine makes the key, not the app.** The add-on makes it at its own load and keeps it in the data folder behind the Medium "no read up" label, the wall that already keeps the Vault and the engine's ticket pointer (`gateway.sock.path`, `local-gateway.ts:605`) from Low. Main reads it for the engine it is talking to, adds the header as part 4 says. The key lives exactly as long as the engine that checks it: attach, restart, shell and service all work. Costs: it breaks this brief's "never written to a file"; it holds only while the wall holds (the launcher already refuses commands when it does not: `low.DATA_FOLDER_OPEN`). **My recommendation.**
- **B2. Part 4 as written, plus a repair:** one key per app process; when the attached engine answers "only from the app" although the key was sent, restart it once with `restartLocalGatewayOwner` (exists). Costs: a restart at every app start above Medium when the engine outlived the app (a restart drains, but an Approval waiting is at risk: known issues); a service engine never gets the key.
- **B3. The door accepts the engine's own one-use grant** (`nativeGatewayHttpHeaders`, minted in main over a SID-checked pipe). Needs the engine's ticket check from inside the add-on; 238 ruled tickets out because the renderer holds the interactive ones. Least known.

**Does it solve today's problem?** Not yet: nothing is built. **Does it make the next change easier or harder?** Stopping keeps it easier: the key's owner should be the one process that checks it, and that is a ruling, not a build detail.

Skills `tdd` and `agent-skills:security-and-hardening` not loaded: no building started. Checks not run: nothing changed to check. Nothing outside this file touched; `C:\j238` (238's folder) was listed, not used.

## Verification

27 November 2026, by the orchestrator. Nothing was built; the branch changes this file only. The worker stopped, rightly: the plan of brief 238 has the app make a key each time it starts the engine, and the app does not start the engine. Read by me: `apps/desktop/electron/local-gateway.ts:16-40` runs a short command that joins an engine already running and starts one only if none is, and the engine outlives the app's window ("The gateway this starts outlives a dev session"). So a reopened app would hold a new key and the running engine the old one. My brief and my ruling of this morning missed this; brief 238's worker tested with one start of one app. Not run: a test that shows the refusal after a reopen. The choice between its three ways (the engine makes the key and keeps it behind the data folder's wall; a key per app session with one restart; the engine's own tickets) is put to the Owner, because the first lifts a written rule ("no key is written to a file by Joyfillia's code") for this one key. No builder runs until he answers.