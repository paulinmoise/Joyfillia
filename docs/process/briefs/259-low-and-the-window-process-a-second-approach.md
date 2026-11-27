# 259: a command at Low and the app's window process: a second approach, after the restricted token failed its measure

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The most serious open hole
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (it needs Windows and real processes), its own worktree
- **Base:** `main`
- **Approach first:** yes. This job is the approach only: write it and stop. You may probe with real processes in scratch folders; no code of the add-on or the app changes

## Goal

Known issues, 27 November 2026: an Agent's command at Low is granted every right on the app's window process, and through that process can reach everything the app may do, a shell at the app's own level included (briefs 252, 257). The way first recommended, a restricted token on each command, was measured (brief 256, `docs/engineering/restricted-token-measure.md`): Git's shell, through which every command runs, cannot start under it, and every grant that lets it start gives the window process back. This job finds what can be built instead, **with each claim run, not argued**: the last plan failed on something nobody had run.

Today's problem: the hole is open and the one fix on the table does not work. The next change: whatever is chosen has one owner (the launcher in `low.py` for how a command starts; the app's main process for what it will do when asked).

## Read first

- Briefs 252 (parts 1, 3, 5), 256 (Report), 257 (Report: what a token misses; its three blocking changes), `docs/engineering/restricted-token-measure.md`
- `joybot-engine/addon/joybot/low.py`: the launcher, how the shell is copied and started, the labels
- `apps/desktop/electron/`: the preload's bridge; `terminal-ipc.ts:369-402` (`terminal.start`); how a `JOYBOT:` edit gates a call today (find one)
- `docs/engineering/threat-model.md`, rows 1, 2 and 25

## Approach (write this, then stop)

For each way below: **run it** on scratch processes of your own (a stand-in for the window process with the same access list as the real one, as brief 252 did, and a second app of your own where a stand-in cannot show it), and give the calls and their answers. Where you cannot run it, say so and why; an argued row is marked "argued".

1. **Why the shell fails, exactly, and whether that is fixable.** The two errors of brief 256 (the DLL that fails to start; the pipes that grant only the user, Administrators and SYSTEM): which object, which access list, made by whom. Can Joyfillia's own copy of the shell be started so that its pipes and sections grant the data folder's own identity (a build setting, an environment setting, a wrapper that makes the pipes), without granting the user?
2. **Commands without that shell under the restricted token:** what runs a command line then (a shell of Windows's own, a small runner of Joyfillia's), what breaks for Agents who write POSIX commands (the engine's tools assume it: say where, file and line), and what of brief 256's table then passes.
3. **A container of Windows's own** (an app container, or a less-privileged one): can the shell start in it; files (a Workspace granted by name); the network (loopback is shut by default: can the Agent's own local server be reached, and how); what it shuts that the token did not (the clipboard, window messages, the engine's control pipe: review 257's list); what it costs to make one per data folder or per Workspace; whether it needs an install step or admin rights.
4. **Relabelling the app's processes and threads** (252's way a), honestly as a net: how often a new thread or window is open before it is relabelled, measured over a real session of your second app; what a helper that does it costs; whether anything can make new threads inherit the label.
5. **The app's main process refusing what is most dangerous**, whoever asks: `terminal.start` and the handful of bridge calls that turn "drives the window" into "runs anything at main's level or writes any file". For each: who needs it in Joyfillia today (is it used by any of Joyfillia's own screens at all, or only by the engine's own that the beta hides), and what a `JOYBOT:` edit that refuses it, or asks the Owner with a dialog made by the main process (which a driven window cannot press), would break. This does not close the hole; say what it takes away from it.
6. **A table:** each way, what it closes (run or argued), what it breaks for an Agent's ordinary work (against brief 256's list), what it costs to build and to keep at each engine release, and what the Owner must accept.
7. **Recommend** one, or an order of two (a net now, the wall after), with slices, the tests on Windows with real processes written first, and what the orchestrator runs on the real app. If no way closes it for the beta, say that plainly and recommend what narrows it most, and what the beta must then say about itself.

## In scope

"Approach" in this file. Scratch probes outside the repository, not at a drive's root unless the probe is about a drive's root.

## Not in scope

Any code or test in the repository. The app that is open on this computer, its engine and its ports (5174, 9222: never connect). The Owner's data folders and his own files: never read, listed, or their paths written. Known issues, the ledger, the board.

## Constraints

- A probe opens a process you started, asks what it is granted, and at most reads memory of your own scratch app to show it can. No injected code is left running; no tool is downloaded; no new dependency.
- Kill only processes you started, by PID. Remove your scratch folders when done; say so. Another worker (brief 254) runs a second app of its own on this computer: own ports, own folders.
- No key or token in any output. Name no other product outside this file.
- Write for the Owner's record, not as a recipe: the road and the fix, not what only an attacker needs.

## Threat note

The attacker is an Agent's command at Low, as the same Windows user. The approach is itself sensitive. It must end with a sentence the Owner can read: what a command at Low can and cannot do after the recommended way, and what stays as today.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

The Approach holds the seven parts, each row marked run or argued, each claim about today's code with file and line; nothing else in the repository changed; every process you started is stopped and your scratch folders are gone.

## Stop and report if

- a probe would touch a process or a file you did not make
- something outside the scope must be touched

## Approach

(The worker writes this.)

## Report

(Five lines: what you are least sure of.)

## Verification