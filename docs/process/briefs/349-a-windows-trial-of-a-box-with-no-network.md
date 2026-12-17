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

- **Stopped at the stop rule:** two rounds, no progress on Git's bash in the box. T2–T4 not run: moot, as the brief says. Run 17 December 2026, Windows 11 Pro 10.0.26300, as a user with no rights used beyond his own (the session is elevated; the box was started from a restricted token with Administrators deny-only, as `low.py` does).
- **Scratch:** `C:\Users\WD\joy349-box\` (outside the repository): `box.py` the launcher, `NOTES.md` the calls and every result, `tools\` the probes.
- **T1, does work still work (seen):**
  - Runs in the box with one granted folder: `git.exe`, `curl.exe` (Git's `mingw64\bin`), `node.exe` (`Program Files\nodejs`), `cmd`, and a copy of Python in a folder granted read and run.
  - `C:\Python314\python.exe` fails (`0xC0000135`): its folder gives nothing to "ALL APPLICATION PACKAGES", and only an administrator can add it. A tools store the user owns can be granted; an installed Python cannot.
  - **Git's bash and every MSYS program fail** (`echo.exe`, `bash.exe`: `0xC0000142`, DLL start failed; `LoadLibrary(msys-2.0.dll)` from the box: error 1114). `whoami` fails the same way.
  - Why (seen): from the box, `\Sessions\1\BaseNamedObjects` and `\Sessions\BNOLINKS\1` give "access denied" (`0xC0000022`). The MSYS runtime holds those paths and keeps its shared memory under `\BaseNamedObjects\msys-2.0S5-<key>`, with no ACE an AppContainer matches.
  - Round 2: the user may change the session folder's permissions and owns the MSYS folder and its user section. With an ACE for the box on all three, the folders opened from the box; bash still failed `0xC0000142`. Every ACE was removed after and checked (`tools\unbox.py`).
  - A grant on a Workspace must be: `icacls <dir> /grant *<box SID>:(OI)(CI)F` and the Low label `(OI)(CI)low`; a tools folder `(OI)(CI)RX`.
- **T2, T3, T4:** not run (the stop rule).
- **The verdict: do not build (c) as designed.** Every Agent's command starts through Git's bash (`low.py`'s `shell_bash()`), and bash cannot start in a box. It could be built only with a named condition that changes the product: a shell that is not MSYS-based in the box (cmd and PowerShell are Windows'; no new download without the Owner's yes), with Python and Node from a tools store the user owns. Even then the network wall itself (T2, T3) is still untried. Brief 346's fallback stands: (a) closes the eleven as debt, and the Owner decides (d).
- **The calls the launcher needed:** `CreateAppContainerProfile` (or `DeriveAppContainerSidFromAppContainerName`); `CreateRestrictedToken`; `InitializeProcThreadAttributeList`; `UpdateProcThreadAttribute` with `SECURITY_CAPABILITIES` (`0x20009`, no capability, or `S-1-15-3-1` for a yes) and `HANDLE_LIST` (`0x20002`); `CreateProcessAsUserW` with `EXTENDED_STARTUPINFO_PRESENT`. Then a job object, and `icacls` for the grants. The restricted token and the box attribute work together with no privilege.
- **Incident (mine):**
  - My first try at round 2 replaced the open (null) permissions of two MSYS shared objects with box-only ones. For about three minutes, ending 11:39 KST, every new Git-bash process in this Windows session failed to fork: `CreateFileMapping shared.5, Win32 error 5`.
  - That may include the Owner's app and other agents' threads, if any started a command then. Not checked; I did not touch the app.
  - Restored to the original `D:NO_ACCESS_CONTROL` and checked. The second try added ACEs only and refused any object with open permissions.
  - Lesson: never write a DACL on a shared object by text replacement; prepend an ACE, and verify the old ACEs are still there.
- **Left behind:** the box's profile was deleted (`DeleteAppContainerProfile`, `0x0`). The box's ACEs stay only on the scratch folder. No process of mine is still running.
- **Files changed:** this brief (Report). No product code, no test.
- **The standard:** today's problem: answered. The box cannot carry today's shell, so the decision is not the box as written. Next change: easier. The calls are known, and the cause is named.
- **Surprising:**
  - `C:\Program Files\nodejs` worked although its own permissions list no app package.
  - This session runs elevated. A product launcher must not rely on that.

## Verification

17 December 2026, the orchestrator, on this computer (Windows 11). The branch's diff is this file only (`git diff --stat main...` before the merge: 1 file).

- **Rerun by me with the worker's scratch launcher** (`C:\Users\WD\joy349-box\box.py`, read first: it grants only on its own scratch folder), started in the box with no network capability: `git.exe --version` exit 0; `bash.exe -c 'echo hi'` exit `0xC0000142`; Git's `echo.exe hi` exit `0xC0000142`. So the worker's T1 result holds here: Git's bash and its Unix programs do not start in the box. The box's profile made by my rerun was deleted after (`DeleteAppContainerProfile`, `0x0`).
- **Bash outside the box after the incident:** starts and forks (`ls` from it), checked by me.
- **Not rerun:** the installed Python's failure, round 2's grants, the cause the worker names (the session's shared-object area). **Not run by anyone:** T2, T3, T4: whether the box refuses the network at all is still untried.
- **The incident is the worker's and so mine:** for about three minutes every new Git-bash process in this Windows session could not start a child. Recorded in known issues with the rule that follows from it.
- **Decision (ledger, 17 December):** the box is not built for the beta; the open sends go to the list as recorded debt.

Score: done-when=1 scope=1 checks=2 proof=2 strategic=2 record=2
