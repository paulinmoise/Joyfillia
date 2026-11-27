# 256: a command started with a restricted token: what still works and what breaks (measure only)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The launcher of every command an Agent runs. This job measures; no line of the add-on changes
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (it needs Windows and real processes), its own worktree
- **Base:** `main`
- **Approach first:** no. This is slice 0 of brief 252's approach (on `main`), as written there

## Goal

Brief 252 found that an Agent's command at Low can open the app's window process and, through it, everything the app may do; and that starting each command with a restricted token closes it. The cost: a command reads the Owner's own files only where a folder is granted. Before the Owner is asked to accept that, he needs the list: which ordinary work of an Agent still runs under the restricted token, which breaks, and what each broken thing would need.

Today's problem: the Owner cannot weigh a cost nobody has measured. The next change: slice 1's tests and slice 2's grants are written from this list, not guessed.

## Read first

- `docs/process/briefs/252-low-reaches-the-renderer-approach.md`: "Approach", parts 3 (way e) and 4
- `joybot-engine/addon/joybot/low.py`: `_low_token` (about line 727), `label_low`, `copy_shell`, `low_home`, `main`
- `joybot-engine/tests/test_low*.py`

## What to do

In a scratch copy of the launcher outside the repository (the add-on in the repository is not changed), make the token as part 4, slice 2 describes, with a Workspace folder, the Agent's Low home and Joyfillia's copy of Git's shell granted. Then run, each with today's launcher and with the restricted one, and record the exit code and the first line of any error:

1. The add-on's own Low tests against the scratch launcher, where they can be pointed at it.
2. In a granted Workspace folder: make, read, change and delete files and folders; a file with a long path; a file in a folder made by the command.
3. Git: `init`, `add`, `commit`, `status`, `log`, `diff`, `clone` of a local repository, `clone` and `fetch` over https from a public address, and what git says about the folder's ownership (brief 236, point 9: "dubious ownership").
4. Python: run a script, make a virtual environment in the Workspace, `pip install` one small pure-Python package into it, import it. Node: run a script, `npm init -y`, `npm install` one small package, run it. Whichever of these tools is on this computer; say which were not.
5. The network: `curl` to a listener of your own on this computer, and one `curl` to a public https address.
6. Ordinary shell work: `ls`, `cat`, `grep`, a pipe, a redirect, `&&`, a here-document, an environment variable, a temp file, `where`/`which` of a program on the path.
7. What must now fail and does: reading a file in the user's profile outside every granted folder (a scratch file you put there and remove; never a real file of the Owner's), listing the profile, opening a process of the same user (a target you start), ending it.
8. Time: how long a command takes to start with each launcher (20 starts each, the middle value).

For each thing that breaks: the smallest grant that would mend it (which folder, read or write), and whether that grant gives back what the restriction was for.

## In scope

Scratch files outside the repository and not at a drive's root. "Report" in this file, and one table in a new file `docs/engineering/restricted-token-measure.md` if the Report cannot hold it.

## Not in scope

Any file of the add-on or the app. Any test in the repository. The app that is open on this computer, its engine and its ports (5174, 9222; never connect to them). The Owner's data folders and his own files: never read, listed, or their paths written; "a file in the profile" is always one you made for the test. Known issues, the ledger, the board.

## Constraints

- Kill only processes you started, by PID. Remove your scratch folders and any file you put in the profile when done; say so.
- A package installed for a test goes into the scratch Workspace only. No new dependency in the repository.
- One other worker (brief 254) runs a second app of its own on this computer: own ports, own folders, never each other's processes.
- No key or token in any output. Name no other product outside `docs/process/`: in the engineering page say "the version tool", "the package tools" where a name is not needed, and tool names only where the table needs them (git, pip, npm, curl are tools, not products of a competitor: they may be named).

## Threat note

The scratch launcher is the thing under test and is made to be stricter than today's; it is deleted at the end. Nothing made here may be left where an Agent's command could use it.

## Skills to load

None.

## Done when

The Report gives the table (each item of 1 to 8: today, restricted, the error, the smallest grant), says in three lines what an Agent loses, names anything a common tool cannot do at all under the restricted token, and confirms every process stopped and every scratch file removed. `git diff --stat origin/main` shows only the docs named above.

## Stop and report if

- a common tool cannot work at all under the restricted token, after you have looked for the smallest grant
- a probe would touch a process or a file you did not make
## Report

27 November 2026, by the worker (Opus 5.5, high). Commit `2f63187545a`: the table is in `docs/engineering/restricted-token-measure.md`, with where each folder stood. The Workspace was inside the profile (the orchestrator's three additions are in it). **Stopped by "Stop and report if": a common tool cannot work at all.**

**What an Agent loses, in three lines:**
1. Every command. Git's shell cannot start under the token: 48 of 48 probes fail with 0xC0000142. Git's own commit and local clone start that shell inside them. pip cannot write in the temp folder it makes (this Python gives each one its own closed access list).
2. Replacing the shell would not be enough. Git and Node also need read-attributes on every folder above a Workspace in the profile (run: that mends them). Each per-user tool and the tools store need read and run. Git needs its identity handed in and its own TLS: Windows's TLS refuses the token (`SEC_E_NO_CREDENTIALS`), so Windows's curl over https has no mend.
3. Kept: Workspace files, Python scripts, npm, loopback, `cmd` and PowerShell. Refused as meant: the profile, its listing, the profile through `\\127.0.0.1\C$`, a Low target's every right. Still readable: folders at a drive's root and other disks. A start costs 11 ms more (153 → 164 ms, median of 20).

**What cannot work at all, after looking for the smallest grant:**
- Git's shell: the logon SID mends its first error (object directory), not its second. Its pipes are made for user, Administrators and SYSTEM only (run: other end refused, error 5). Adding SYSTEM let the shell start, and the stand-in renderer then granted **every right** (run). The user or Administrators would do the same: the renderer grants all three.
- pip and anything using Python's temp folders: owner rights in the list did not help (run).
- So way e, as written, cannot ship. What could come next is the Owner's and the orchestrator's choice: an app container (review 257: next step), commands without Git's shell, or way a (the label race) as debt.

**Item 1:** today 86 passed, 2 failed (two guard tests, the same on both: this computer's Python, not the token). Restricted: 60 passed, 28 failed. Of the 26 more, 14 are the shell, 7 are the data folder's check reading "shut" when it is not (review 257, change 1, now measured), 1 is the tools store, 1 is git, and 3 were not traced. `test_low_api.py` was not run: this Python has no `fastapi`, and the worktree was not activated (`__HERMES_TEST_PYTHON` empty).

**Surprising:** icacls cannot grant a SID that maps to no account ("No mapping…"): slice 2 needs the Windows call, as `_label` uses. The set-up's tools store (`%LOCALAPPDATA%\hermes\tools`) is refused at Low already, today. I listed only its tool folders' names and ran nothing there. This computer's `%TEMP%` carries the inherited entries of other tools' sandboxes. Messages from the orchestrator came in through the chat and were followed, as its role is.

**Cleanup:** every process I started was stopped by its number (none left; checked by command line). `%TEMP%\s256`, `C:\s256-root`, `D:\s256-root`, the Low home `s256-home` and the profile's scratch file are removed (checked). Joyfillia's real copy of Git was not touched (no entry of the scratch SID; last written 24 November). Ports 5174 and 9222 were never used; my listener was on 47256.

**The fast loop** was not run: only docs changed. `git diff --stat origin/main` (after rebasing on it): `restricted-token-measure.md | 62 +`, `256-…md | 20 +-`, "2 files changed".

## Verification

27 November 2026, by the orchestrator. A measure, done on this computer by the worker; none of it repeated by me. Read: the Report and `docs/engineering/restricted-token-measure.md` (62 lines; one path that named the engine's folder reworded by me). The diff is those two files. The worker stopped where the brief says to stop, rightly: under the restricted token Git's shell, through which every command of an Agent runs, cannot start, and each grant that lets it start gives the window process back. **So the way recommended by brief 252 and passed with changes by review 257 cannot be built as written.** Neither the planner nor the reviewer had run the shell under the token; the planner had run Python and `cmd` only and said so. What stands from the measure: without the shell the token does shut every Low process of the user and the profile; a command starts 11 ms slower; "cannot read your files" would cover the profile only. Next: brief 259, a second approach. Merged to `main` (docs only).
