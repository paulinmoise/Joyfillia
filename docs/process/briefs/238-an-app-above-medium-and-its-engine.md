# 238: an app started above Medium cannot talk to its own engine: the approach

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It is the check that keeps a program at Low from calling Joyfillia's own doors
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (it needs Windows), its own worktree
- **Base:** `main`
- **Approach first:** yes, and only the approach. You write "Approach" and "Report" in this file and stop. No change to the add-on or the app. Small probe scripts outside the repository are allowed

## Goal

Found in real-app round 5 (brief 236, and "An app started at High cannot talk to its own engine" in `docs/process/known-issues.md`: read both first). On a computer where Windows's account control is off, or when a person starts Joyfillia "as administrator", the app runs at High. The engine's Python lies in the data folder, which carries a Medium label, so Windows starts the engine at Medium. The add-on finds who is calling by reading the caller's token (`joybot-engine/addon/joybot/dashboard/plugin_api.py:184-226`, `low.py` `caller_level` and `_process_level`); a Medium program may not read a High program's token, so the caller "cannot be found", counts as below Medium, and every call of the app is refused. The Owner's own computer is such a computer: an installed Joyfillia would not work there at all. The Owner's ruling of 27 November 2026: this is fixed before the path module's callers move.

Today's problem: the app is dead above Medium. The next change: the answer to "who is calling" must stay one function with one owner, and must not become "cannot tell means allowed". Name the module that owns it.

## Read first

- `docs/process/briefs/236-the-fifth-real-app-round.md`, Report, point 2 and "How a second app is started beside the first"
- `joybot-engine/addon/joybot/low.py` (`caller_level`, `_process_level`, `MEDIUM`, `label_medium` and why the data folder is labelled), `dashboard/plugin_api.py:181-230`, their tests (`test_low*.py`, the tests of `_below_medium`)
- `docs/engineering/threat-model.md`: the rows on the app's doors and the web API
- How the app starts the engine and what it hands it: `apps/desktop/electron/backend-env.ts`, `main.ts` around `ensureLocalGateway` (read only)
- The ledger's entries on review 032 (`git log -S"_below_medium"` finds why the check exists)

## In scope

"Approach" and "Report" in this file.

## Not in scope

Any change to the add-on, the app, a test, or another document. The engine's folders. The data folders of the Owner: never read, copied or printed. The app that is already open on this computer and its engine: never stopped, never restarted.

## Constraints

- **Reproduce first, the way a person meets it**, and say exactly how: this computer's shells run at High. A second app beside the open one is started as brief 236 describes (its own new data folder on a short path, its own ports). Only one thread drives a second app at a time: you are that one until you report. Stop every process you started, by PID, when done.
- Every option is tried in a probe on Windows before it goes into the Approach: what a Medium program can learn about a High caller (for example the process's own level through `PROCESS_QUERY_LIMITED_INFORMATION`, the caller's session, its parent, the image path), written as "run, with this output". A statement not run is marked "read, not run".
- "Cannot be found" must stay a refusal. A fix that lets a Low program through, or lets any local program claim to be the app, is not a fix.
- No new dependency. No secret in any output.
- Plain words; the engine is "the engine"; no other product named.

## Threat note

The check exists so that an Agent's command (at Low) cannot change Joyfillia's own settings, Budgets, Approvals or the Vault through the local web API. Every option must be judged against: a Low program on this computer; a Medium program that is not the app (another program of the Owner's, a browser page calling the local address); and, where account control is off, an Agent's command that is not at Low at all (say what level an Agent's command runs at on such a computer, by running it).

## Skills to load

`diagnosing-bugs`, `agent-skills:security-and-hardening`.

## Done when

"Approach" holds:

1. **The fault reproduced**: the steps, the levels read (app, engine, an Agent's command), and the refusals counted in the app's log.
2. **Why the engine is at Medium** and whether that is wanted (it keeps the engine from running at High; say what would change if the engine ran at the app's level).
3. **At least three options**, each with: what it changes and where (the one module that owns it), a probe's output showing it tells the app from a Low program and from another Medium program, what it costs, and how it fails closed. Among them: reading the caller's level by a road that works upward; a secret the app hands the engine at start that a Low program cannot read; the app lowering itself to Medium at start.
4. **Your recommendation**, the slices to build it, the tests (public behaviour, run on Windows), and what the orchestrator sees on the real app when it works: a second app started from a shell at High that sends a message and reads Missions.
5. **What it does not solve**, and questions only the Owner can answer (three at most).

And "Report" (12 lines at most) with the two questions answered.

## Stop and report if

- the fault does not reproduce
- reproducing it would need the open app or its engine to be stopped
- something outside the scope must be touched

## Approach

(The worker writes this.)

## Report

(The worker writes this. 12 lines at most.)

## Verification

(The orchestrator writes this.)
