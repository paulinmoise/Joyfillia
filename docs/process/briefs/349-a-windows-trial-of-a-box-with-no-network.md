# 349: a Windows trial: a command started in a box with no network

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard, shell access, data leaving the computer
- **Way of working:** goal-based, 4 rounds at most: one round a trial (T1 to T4)
- **Runs on:** Opus 5.5, high, local, own worktree (the question is about Windows 11 itself)
- **Base:** `main` (add-on `VERSION` 185)
- **Approach first:** no. This job is a trial and its report. No product code is changed

## Goal

Find out, on this Windows 11 computer and with no administrator rights, whether a command started in a box of Windows' own with no network capability (an AppContainer) is a usable way to stop an Agent's command from sending data out. Brief 346 recommends it and says plainly it is unproven; the ledger (16 December 2026) rules that nothing is built before this trial.

The two questions: it solves today's problem if the Owner and the orchestrator can decide from your report alone, yes or no, whether to build it; it makes the next change easier if the scratch launcher you write shows the exact calls the product would need in `joybot-engine/addon/joybot/low.py`.

## Read first

- `docs/process/briefs/346-where-a-send-should-be-stopped.md`: Approach (option (c), the trials T1 to T4, the slices) and Report.
- `joybot-engine/addon/joybot/low.py`: how a command is started at Low today with ctypes (near lines 854 and 913), and `label_low`.
- `docs/process/known-issues.md`: "Sends and rewrites the guard has never asked about"; the rule on tests and the network.
- `docs/engineering/foundations.md`: what costs time on Windows here.

## In scope

"Report" in this file. A scratch launcher and its notes in a folder of your own outside the repository (say where). Nothing in the repository's code or tests.

## Not in scope

Any product code or test. The engine's folders. Anything that needs administrator rights, a new dependency, an install, or a change to the firewall or to Windows' settings: if a trial needs one, do not do it; write that it does.

## Constraints

- **Nothing may reach anyone.** A "refused" connection is tried only against `192.0.2.1` (an address kept for documentation, never routed) and against `127.0.0.1` on a port you opened yourself. No name of a real host is looked up; where T3 asks for a name lookup use only `example.invalid`, which cannot resolve. Never run a download, an upload or a sync.
- Python's standard library and ctypes only, as `low.py` does. No new package.
- Never read, copy or print the data folder. Never stop or restart the Owner's app or its engine. Stop only processes you started, by their id.
- Every trial says: what was run, what came back, and whether it was seen or reasoned.

## Threat note

An Agent, or text it read, wants a key or a file to leave the computer by any program, a program it wrote a moment ago included. The box is worth building only if the system refuses the connection whatever the program, and if no service outside the box does the sending for it. A trial that only shows `curl` refused proves nothing: T3 is the one that can sink the idea.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" answers each of these with what was seen on this computer:

- **T1, does work still work:** Git's bash, Python, Node and git, started in the box with one granted folder, each run a small local job there (list, write a file, `git init` and a commit, a Python and a Node one-liner). What fails, and what a grant on the folder must be.
- **T2, is the network refused:** from the box, a connect to `192.0.2.1:80` from bash's `/dev/tcp`, Python, Node and curl: refused or not, and how fast it fails (a hang of minutes is a failure for a person).
- **T3, the roads around:** from the box, each of: `bitsadmin`, `certutil -urlcache`, a name lookup of `example.invalid`, `explorer` or `start` with a URL (use `http://192.0.2.1/`), `wsl`, PowerShell's web call to `192.0.2.1`. For each: refused by the box, or done by a service outside it.
- **T4, the preview:** a small server started in the box on `127.0.0.1`: can a program outside the box reach it, and can a program in the box reach a server outside it. What that means for a person's `npm run dev`.
- **The verdict:** build it, do not build it, or build it only with a named condition; and the exact Windows calls the launcher needed.

## Stop and report if

- a trial needs administrator rights, an install or a settings change
- two rounds bring no progress on T1 (then the box cannot run the tools and the rest is moot)
- a secret or a permission is needed

## Approach

(Not needed.)

## Report

(The worker writes this. 40 lines at most for this brief.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
