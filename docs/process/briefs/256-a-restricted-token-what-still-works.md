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

(The worker writes this. 30 lines at most.)

## Verification