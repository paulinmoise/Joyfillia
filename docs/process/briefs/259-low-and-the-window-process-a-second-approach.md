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

27 November 2026, by the worker (Opus 5.5, high). **Run** means run in this session, with the call and its answer. **Read** means read in the code. **Argued** means neither. The computer is Windows 11 build 26300, a build newer than today's public ones. Account control is off and the shell is High, as on the Owner's computer.

**The probes.** They used standard-library Python and stood in `%TEMP%\s259`, inside the profile, as 257 asked. Folders made at `C:\s259-root` and `D:\s259-root` served only the probes about a drive's root and about shut folders above a Workspace. The probes ran on:
- a scratch copy of Joyfillia's copy of Git's shell (`bash`, the runtime `msys-2.0.dll` 3.6.7, a few tools);
- a scratch copy of this computer's Python.

**The targets.**
- **The stand-in window process**: a Python program started through a copy of `_low_token` (`low.py:727-779`). Its list was set to the renderer's, as measured by 252: the user, Administrators and SYSTEM full, label Low. It owns a window and makes a new thread every second.
- **The second app**: the same Electron, 44.9.3, unzipped from this computer's cache. It has the app's window settings (`session-windows.ts:49-60`), a preload with one bridge call, and a page with an animation, a call to main every 200 ms and a worker every 5 s. A second window opens at a third of the session. The first window reloads at half. The second closes at three quarters. Its user data folder was in the scratch folder, with no port and no debugging port.

**The caller "at Low"** is today's launcher token. Each probe ran as `CreateProcessAsUserW` with that token, or with the variant named.

**Cleanup.** Everything is removed, and checked:
- the folders;
- the app container profiles `s259.probe` and `s259.medium` (`DeleteAppContainerProfile` answered 0);
- the scratch key `HKCU\Software\s259probe`.

No process of mine is left: listed by path and command line, count 0. Ports 5174 and 9222 were never touched. Brief 254's app was never opened: every probe of the second app found its processes as descendants of my own main's number, in one snapshot, before opening anything.

### 1. Why the shell fails, exactly, and whether it can be mended

| Step | What happens | Which object, which list, made by whom | Run or argued |
|---|---|---|---|
| a | Today's token: the shell starts. The runtime then rewrites its own security. The launcher sets the token's default list to the user and SYSTEM (`low.py:771-775`). Read back from the running shell, that list had become the user, Administrators and SYSTEM, and the shell's process list was the same: `D:(A;;0x1fffff;;;<user>)(A;;0x1fffff;;;BA)(A;;0x1fffff;;;SY)`, label Low | The runtime, at its own start, inside every program built on it | **Run** |
| b | Restricted token (Everyone, Users, Authenticated Users, RESTRICTED, one random SID): `NtCreateDirectoryObject(\BaseNamedObjects\msys-2.0S5-<key>): 0xC0000022`. The program ends with 0xC0000142, "a DLL failed to start" | The runtime makes a folder of named objects. The session's object folder lets only the user, Administrators, SYSTEM and the logon session make a sub-folder; Everyone gets query and traverse; RESTRICTED gets traverse. Read with `NtOpenDirectoryObject`. None of the restricting SIDs may make a sub-folder | **Run** |
| c | Restricted + the logon SID: the same error, in the global object folder this time. 256 saw this step pass with the logon SID. My copy chose a different folder and key under this token. Not traced | as b | **Run**; differs from 256 |
| d | **Write-restricted** + the logon SID: step b passes. Then `couldn't create signal pipe, Win32 error 5`, which is 256's second error. Without the logon SID it fails at step b | The runtime makes its signal pipe (`msys-<key>-<pid>-sigwait`, seen under today's token) with its own list: the user, Administrators, SYSTEM (step a). Opening its other end is a write. A write-restricted token needs one restricting SID granted for writes, and none is | **Run**. The pipe's own list could not be read from outside: every instance busy, error 231. Its list is argued from step a |
| e | Can it be set? The runtime's settings, read from the DLL itself: `winsymlinks`, `disable_pcon`, `enable_pcon`, `error_start`, `wincmdln`, `proc_retry`, `reset_com`, `pipe_byte`, `winjitdebug`, `glob`, `export`, and mount options `noacl`, `binary`, `cygdrive`. None touches the lists of its own objects | — | **Run** (the names read from the DLL) |
| f | A wrapper that makes the pipes: impossible. Each program built on the runtime makes them itself at start. `cat.exe` and `ls.exe` fail the same way, 0xC0000142 | — | **Run** |
| g | A build of the runtime whose lists also grant the data folder's identity: a fork of Git's runtime, rebuilt and checked at each Git release. Its licence is not MIT or Apache-2.0, so it is a dependency decision for the Owner | — | **Argued**; the licence was not checked in this session |

**So the shell cannot be mended without forking its runtime.** Every token that does not pass on the user's own entry breaks it: restricted, write-restricted, and an app container (part 3). The grants that let it start, the user, Administrators or SYSTEM, give back the window process (256, run there).

### 2. Commands without Git's shell, under a wall

What could run a command line then: Windows's `cmd`, PowerShell, or Python (the launcher already is Python). This was measured in an app container (part 3), from the launcher's own token. Brief 256's "direct" column has the restricted token.

| Work | Result in the container | Run or argued |
|---|---|---|
| A Python script: make, write, read and delete in the Workspace | works | **Run** |
| Python makes its own temp folder and writes in it (what pip does) | **refused**, PermissionError, with TEMP inside the Workspace. As 256 found: pip is gone | **Run** |
| `cmd`: write a file, read it, a pipe, `&&`, mkdir and rmdir, a variable | works | **Run** |
| `cmd`: `dir` and `del` in the Workspace | **refused**. It stayed refused with read-attributes on the folders above and with the Workspace labelled Low. Not traced further | **Run** |
| PowerShell `Set-Content` and `Get-Content` | refused; works once the folders above grant read-attributes | **Run** |
| PowerShell `Get-ChildItem` and `Remove-Item` | refused | **Run** |
| Every program built on Git's runtime: the shell, `ls`, `cat`, `grep`, `sed`, `awk`, `find`, `ssh` | **cannot start** (part 1) | **Run** for the shell, `cat` and `ls`; argued for the rest: same DLL |
| git: status, add and init | need read-attributes on every folder above the Workspace (256) | **Argued** from 256; Git's own folder was not copied here |
| git: commit and a local clone | start Git's `sh` inside them, so they cannot work (256) | **Argued** from 256 and part 1 |
| https from Python | 200 with the "internet client" capability | **Run** |

**Where the engine assumes the shell** (read; the engine's folders are never edited):
- `tools/environments/local.py:562-575`: `_find_bash` refuses to run without bash.
- `:1159`: every command is `[bash, -c, command]`.
- `agent/prompt_builder.py:797-804` and `:933`: the model is told its terminal is bash and to write POSIX, not PowerShell.
- `tools/file_operations.py:540-553`: paths are handed to the shell in its form.
- The add-on's own launcher is bash: `_INNER` (`low.py:56-58`) and `rewrite` (`:134-152`).

So the model would still be told to write bash, and every POSIX command it writes would fail.

**What of 256's table would pass:**
- **Pass**: files in a Workspace (2a-2h), Python scripts (4a), https from Python and Node (not curl).
- **Fail**: everything through the shell (0); git commit and clone (3c, 3g); pip and anything using Python's temp folders (4b-4d); per-user tools without grants (4i).
- **Need grants on the folders above a Workspace**: git status and log, Node (3, 4e).

### 3. A container of Windows's own (app container)

The container was started from the launcher's filtered token, as `CreateProcessAsUserW` with `SECURITY_CAPABILITIES`. The table compares today's Low with the container. A row with no mark was run.

| | Today's Low | App container |
|---|---|---|
| Git's shell starts | yes | **no**: `NtCreateDirectoryObject(\BaseNamedObjects\msys-2.0S5-…): 0xC0000022`. The same from the app's own level and from the filtered token |
| The less-privileged container | — | Python itself did not start (0xC0000022). Not pursued: it can only be narrower |
| The stand-in window process | all 15 rights; 7 of 7 threads open to every thread right | **no right at all**. Its threads could not even be listed |
| A scratch file in the profile; listing the profile | read; 210 entries | refused; refused |
| A file in a folder at the root of C: and of D: | read | **refused**. That is better than the restricted token, which left them readable (256) |
| The Workspace, granted by name, "change" | (needs the Low label) | make, write, read, delete: works (Python) |
| Loopback to a server at the app's level | connected | **refused** (timed out) |
| Loopback to its own server, from inside | connected | connected |
| Loopback from outside to the container's server | connected | **refused**. The Owner's browser and the app's preview cannot reach an Agent's local server. A loopback exemption is a machine-wide list that needs admin rights (argued; not run, because it changes the machine) |
| https | 200 | 200 with the "internet client" capability; without it the name lookup fails |
| The clipboard | opened, text there | **still opened, text handle given**. The content was not read |
| A message to a Low window of the user | text read; a posted message delivered | text read (`WM_GETTEXT` answered); **posted message refused, error 5** |
| A pipe for the user alone, made like the engine's control pipe (`gateway/runtime_bootstrap_windows.py:350`) | refused, error 5 | refused, error 5 |
| Making a named pipe | **made, and a program at the app's level opened it**. That is 257's T2, first half: a Low program can take a pipe's name | **refused**, error 5 |
| The scratch registry key | opened | refused |
| Starting a child | works; the child is in the same box | works |
| Administrators in the token | deny-only | **enabled** when started from the app's level; deny-only when started from the filtered token. It must start from the filtered token |

**The costs:**
- A profile takes 61 ms the first time and 14 ms after.
- An ordinary user at Medium makes one without admin rights in 109 ms (run, from a Medium child of the filtered token). No install step.
- Grants on four folders took 114 to 179 ms. On a Workspace of 5,000 files in 50 folders, 850 ms, because the grant is written on every file (run).
- Per data folder: one identity. Per Workspace: "another Workspace" becomes a wall, at one profile and one grant per Workspace (argued).

**A side effect, run and important.** Once a file, a folder or a process lists an app container's identity, an ordinary program at Low that is not in the container loses all access to it:
- Reading a file or starting the shell from such a folder: refused, error 5, or 0xC0000142.
- On the stand-in process: "no right", where the user's entry gave all 15.
- It did not happen with ALL APPLICATION PACKAGES, a capability SID, or an ordinary random SID.
- A program at Medium kept its access.

So a folder granted to the container is shut to today's Low commands. The two cannot share a folder, and turning the container off must take the entry off. **Seen on this build only.**

**What the container gives:**
- It shuts more than the token did: the window process, the profile, drive roots and other disks, the registry, pipe names, posted messages.
- It shuts loopback, which an Agent's local server needs.
- It keeps the clipboard open.
- **Git's shell cannot start in it.**

### 4. Relabelling the app's processes as a net

Each session ran the second app and an attacker at Low: today's token, polling the app's tree. At the first sight of each process it asks for create thread, write memory and memory operation. At the first sight of each thread it asks for set context and suspend. It closes each handle at once and keeps nothing.

| Session | The helper (at the app's level) | What the attacker got | Cost and side effects |
|---|---|---|---|
| None, 40 s | — | 3 of 3 low processes with taking-over rights; 52 of 55 threads. Its loop took 21 ms | The page answered 210 calls |
| **Labels** (252's way a), 90 s | It polls a snapshot every 10 ms. It labels each low process and each new thread Medium, no read, write or run up | 55 new threads, 37 a minute. Each was open before its label for 137 ms (median), 160 (90th), 176 (most). The attacker, at 16 ms a loop, took **the one new process (the second window's)** and **11 threads** | The page answered 635 calls: it kept working |
| **Default lists** (new), 60 s | On each low process it adds an entry for a container's identity (the side effect of part 3): to the process, to its threads, **and to its token's default list**. Each new thread is made from that list. It opened each token from outside to change it: "set" on 3 of 3 | **34 of 55 new threads were born shut.** The other 21 came before the helper reached a new process and were open 119 ms (median). The attacker again took **the new process** and **10 threads** | The page answered 423 calls in 60 s: it kept working |
| The helper's own cost | One snapshot of the computer every 10 ms used **78 % of one processor** (114 snapshots in 10 s) | — | An event-driven helper needs admin rights (argued) |

**What can make new threads inherit it:**
- **The label: nothing.** A new object's label comes from its maker's level: Untrusted or Low, never higher (argued).
- **The access list: yes, from outside** (run): the token's default list.
- Only the code that starts a window process could set either before the process runs. That is the browser engine's sandbox inside Electron: not ours (argued).
- A handle taken before the helper arrives stays good after it: Windows checks access only at open (argued).

**So relabelling is a net.** With default lists the race is no longer per thread but per new window process. A command that waits for a new window, a reload into a new process, or a plugin's guest wins it. It won 1 of 1 in each run.

### 5. The main process refusing what is most dangerous

| Bridge call | What a driven window gains | Used by Joyfillia's own screens today | A `JOYBOT:` edit, and what it breaks |
|---|---|---|---|
| `terminal.start` (`preload.ts:574` → `terminal-ipc.ts:369`, the shell made at `:402`) | A shell at main's level: High on the Owner's computer | **Yes**: the Tool panel shows the Owner's own terminal, which is the engine app's (`src/plugins/joybot/shell/ToolPanel.tsx:109`, `:305`; started at `src/app/right-sidebar/terminal/terminal-session-attempt.ts:165`) | Refusing it takes the Owner's terminal away. Asking with a dialog made by main is possible. But `terminal.write` (`terminal-ipc.ts:457`) does not check the sender and types into any open session. The Owner's own window is the sender, so main cannot tell the Owner's keys from a driven window's. **The only full answer is no Owner terminal in the beta**, or one opened only after main's dialog and closed when the tool is hidden. Read |
| `openExternal` with a local path (`preload.ts:465` → `main.ts:16748` → `external-open.ts:95-110` → `openLocalFilesystemPath`, `main.ts:2310`, which opens with `shell.openPath` at `:2328`) | Opens any file with its program, at main's level. A script a command wrote in a Workspace (Low may write there) runs at main's level | Joyfillia's five calls hand web addresses only (`licence/GetPro.tsx:204`, `plugins/PayTheMaker.tsx:263`, `screens/AccountCard.tsx:159`, `screens/ConnectedApps.tsx:306`, `shell/SaveAndShare.tsx:167`). Local paths come from the engine's chat, artifact and preview screens | Refuse programs and scripts by extension, and ask with main's dialog for any other local file. It breaks "open this file in its program" from the engine's preview inside the Tool panel (argued). Read; not run |
| `writeTextFile` (`preload.ts:527` → `fs-ipc.ts:262`) | Any text file main may write, including the off switch `joybot-low-off` in the data folder (`low.py:31`). Only the door key's name is refused (`fs-ipc.ts:277`). So the next command starts at the engine's level | Not by Joyfillia's screens. Only the engine's projects store (`src/store/projects.ts:1054`) | Refuse anything inside the data folder; the beta loses nothing (read) |
| `hermes:api` (`main.ts:15994`) | Every route with the app's standing: answering the Agent's own held cards, Budgets, the Vault's choices. A card that would turn Low off, or let a write into Joyfillia's own folder, waits for the Owner (`guard.py:1241-1251`, `own_places.py:101`), and a driven window can answer it | **Every screen**: it cannot be refused | Main could ask with its own dialog before passing the few answers that undo a wall. Main must then recognise those routes and cards: a new contract between the add-on and main (argued) |
| Installing a desktop plugin (`fs-ipc.ts:205`); the connections (`preload.ts:303`, `:312`) | Code or another engine | The engine's settings screens, which the beta hides (ruling of 27 November: "nothing of the engine's maker shows") | Refusing them costs the beta nothing (argued) |

**Can a driven window press main's dialog?** A Low program posting its own message, and a mouse click, to a window of a program at the app's level: both refused, error 5, and the window received nothing (**run**). A driven window is Untrusted, lower still (argued). Typed input into the foreground window was not tried: it would have typed into the Owner's desktop.

**What part 5 takes away, and what it leaves.**
- **Taken away**: the one-step roads from "drives the window" to "runs anything at main's level": a shell, a program opened, the off switch written.
- **Left**:
  - reading the window's memory, a key the Owner types included;
  - acting as the Owner on Joyfillia's screens;
  - through `hermes:api`, answering the Agent's own cards, unless main also asks for the few that undo a wall.

It narrows the hole. It does not close it.

### 6. The table

"Breaks" is against brief 256's list. "Keep" is the work at each engine release.

| Way | What it closes | What it breaks for an Agent | Build and keep | What the Owner must accept |
|---|---|---|---|---|
| e. Restricted token (256) | The window process and the profile (run, 256) | **Every command**: the shell cannot start (run) | Small; little to keep | — (cannot ship) |
| 1. A forked shell runtime | As e or the container | Nothing, if the fork works | A fork of Git's runtime, rebuilt each Git release; a licence outside MIT and Apache | A dependency against the licence rule (argued) |
| 2 + e. Token, without Git's shell | As e (run, 256) | Every POSIX command; `ls`, `grep` and every tool built on Git's runtime; git commit and clone; pip. Node and git status need grants on the profile's folders. The engine still tells the model to write bash (`prompt_builder.py:797`) | A runner in `low.py`; each tool's grants; kept against the engine's prompt at each release | Agents on Windows lose the shell their engine tells them to use |
| 2 + 3. Container, without Git's shell | **The most** (run): the window process, the profile, drive roots, other disks, the registry, pipe names, posted messages | As 2 + e, plus **loopback** both ways; `cmd` dir and del and PowerShell listing and delete (run). The clipboard stays open (run) | As 2 + e, plus one profile per data folder or Workspace and a grant per Workspace (850 ms for 5,000 files) | As 2 + e, plus no local server an Agent can show the Owner |
| 3. Container with Git's shell | — | **Cannot start** (run) | — | — |
| 4a. Labels by a helper | Old threads only; a race on every thread (run) | Nothing (run: the page kept working) | A helper at the app's level, 78 % of a processor polling; kept across Electron releases | A net, losing the race (run) |
| 4b. Default lists by a helper | Old threads, and new threads of processes it has reached (34 of 55, run); a race on every new window process (lost 1 of 1, run) | Nothing seen (run). It rests on a side effect seen on one build | As 4a | A net; it rests on an unwritten Windows behaviour |
| 5. Main refuses or asks | The one-step roads to main's level (read) | Nothing for Agents. The Owner's own terminal (refused, or behind a dialog) and opening local files from the engine's preview | Three or four small `JOYBOT:` edits with tests; checked at each engine merge | The driven window stays the Owner's screen |
| g. Another Windows user for Agents | Everything here, **with Git's shell kept** (argued: the runtime grants its own user, and that user is not granted on the Owner's processes) | A Workspace owned across two users; git's "dubious ownership"; per-user tools must be installed for that user | Admin at install, a password kept, a profile made. **Not measured** | An account on his computer |

### 7. Recommendation

**No way closes it for the beta without taking Git's shell from Agents** (run: the restricted token, write-restricted, the app container and the less-privileged one all stop the runtime). So I recommend an order of two: **a net now, and a measure of the wall before choosing it.**

**Now: way 5, the main process refusing or asking.** It is the most taken away for the least cost and breaks nothing an Agent does.

- **Slice 0, a measure, no product code.** On a second app, log which bridge calls Joyfillia's beta screens make in an ordinary session, to confirm the "used by" column on the real app.
- **Slice 1, tests first** (`apps/desktop/electron`, beside the existing `fs-ipc.test.ts`). Each is seen failing first.
  - `writeTextFile` refuses any path inside the data folder: the off switch, through a link and by a short name, as `refuseDoorKey` is tested today.
  - `openExternal` with a local path refuses programs and scripts (by extension, and by a link that resolves to one) and asks main's dialog for any other file; web addresses are unchanged.
  - `terminal.start` asks main's dialog, with the dialog injected in the test; with no "yes" no shell is spawned. `terminal.write` refuses a session another window started (attach checks this already; write does not, `terminal-ipc.ts:457`).
  - The code: one `JOYBOT:` edit per handler, each saying why.
- **Slice 2, an Owner decision.** Either the beta has no Owner terminal in the Tool panel, or it opens only after main's dialog and closes when the tool is hidden.
- **Slice 3, a design to approve.** For the cards that undo a wall (turning Low off, a write into Joyfillia's own folder), main asks with its own dialog before passing the answer on. The add-on marks such cards, and main reads the mark.
- **What the orchestrator runs on the real app.** On a second app, from the renderer's own developer tools, stand in for a driven window and call:
  - `terminal.start`: the dialog appears; "No" spawns nothing;
  - `openExternal` with a `.cmd` written in a Workspace: refused;
  - `writeTextFile` to the off switch: refused;
  - then, from a command at Low, 252's probe: the window process is still granted every right, as expected.

  Keep a picture of each.

**After the beta: measure another identity (g) before building it.** Do it the way 256 measured the token, with the lesson of 256: run the shell first. Measure:
- the shell, git, pip and Node as that user, in a Workspace granted to it;
- the window process refused;
- what the install step needs.

Way 4b is not recommended. It loses the race at every new window process (run), costs most of a processor, and rests on a Windows behaviour seen on one build. It is written down so no one has to measure it again.

**What the beta must then say about itself.** On Windows with Low on, an Agent's command cannot write outside its Workspace or touch Joyfillia's folder. It can still:
- reach Joyfillia's window;
- read what is in it, a key being typed included;
- act on it as the Owner would.

### Threat note: the sentence for the Owner

**After way 5:** an Agent's command at Low can no longer, in one step, open a terminal, start a program or write a file at the app's own level through Joyfillia's window. It still can:
- take over the window itself and the drawing process;
- read what is on screen and in its fields, including a key while it is typed;
- answer its own approval cards and raise Budgets as if it were the Owner (until slice 3);
- read most files outside Joyfillia's folder;
- use the network and the clipboard;
- stop the app.

**Everything else stays as today.**

## Report

27 November 2026, by the worker (Opus 5.5, high). Approach only. The brief is the one file changed in the repository; nothing of the add-on or the app changed. All probe processes are stopped (count 0, by path and command line). The scratch folders, the two app container profiles and the scratch registry key are removed (checked). **Least sure of:**
1. The side effect of part 3, where a container's identity on a list shuts plain Low out, was seen on Windows build 26300 only, and I do not know why Windows does it. Way 4b and the warning that the container and today's Low cannot share a folder rest on it.
2. The logon SID did not mend the first error here (part 1, c), though it did in 256. My copy chose another object folder under that token. The conclusion holds, because write-restricted plus the logon SID reaches 256's second error. The pipe's own list was argued from the runtime's default list, not read.
3. Why `cmd` dir and del, and PowerShell listing and delete, are refused in the container was not traced. A grant may mend them.
4. Part 5's roads through `openExternal` and `writeTextFile` are read, not run on the real app. Way g is entirely argued.
5. The attacker won the new-process race 1 of 1 in each of two runs: a small sample. The 78 % processor figure is from this computer's snapshot cost.

## Verification

27 November 2026, by the orchestrator. An approach, probed on this computer by the worker; none of it repeated by me. The diff is this file only. Taken: **no wall closes the hole for the beta without taking Git's shell from Agents** (the restricted token, its write-only kind, and both kinds of container all stop the shell's runtime; relabelling the app's processes lost the race at every new window). What is built now is the net of part 5, in two parts: the refusals that put nothing new on screen (brief 261), and the dialogs made by the app's main process, which are new on screen and wait for the Owner's yes to a drawing. Not checked by me: that a program at Low cannot press a dialog made by main (the worker ran it); the three one-step roads (read in the code by three workers now, not tried on the real app). Merged to `main` (docs only).
