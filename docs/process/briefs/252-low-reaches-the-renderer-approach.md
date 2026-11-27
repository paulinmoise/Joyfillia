# 252: a program at Low can reach the app's renderer and GPU process: the approach

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. A way round the wall that keeps an Agent's command at Low out of Joyfillia's own settings
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (it needs Windows and real processes), its own worktree
- **Base:** `main`
- **Approach first:** yes. This job is the approach only: write it and stop. You may probe with real processes in a scratch folder; no code of the add-on or the app changes

## Goal

Brief 238 (part 5) found that on Windows the app's renderer and GPU process are open to a program at Low: every right, by their own access lists. An Agent's command runs at Low so that it cannot reach Joyfillia's settings, Budgets, Approvals or the Vault; if it can drive the renderer, it can ask for anything the renderer may ask, with the app's own standing (brief 250: without ever holding the door's key). The Owner ruled on 27 November 2026 that this gets its own approach now.

Today's problem: nobody has shown how far the hole reaches or what closes it. The next change: the door key (250) and the Low wall mean what they say only once this is closed or its limit is written down.

## Read first

- `docs/process/briefs/238-an-app-above-medium-and-its-engine.md`, part 5 (how it was seen), and `250-…` (part 5: what the hole lets a Low program do with the door)
- `docs/engineering/threat-model.md`: the roads that pass through the app
- `apps/desktop/electron/main.ts`: how the windows are made (sandbox, context isolation, the preload, the session's request hook), which `JOYBOT:` edits are there; `hardening.ts`; the plugin box (`joyfillia-plugin-box.ts`)
- `joybot-engine/addon/joybot/low.py`: how a command is started at Low and what labels it sets
- `docs/process/briefs/236-the-fifth-real-app-round.md`: how a second app is started beside the open one

## Approach (write this, then stop)

1. **Reproduce and measure**, on a second app of your own (own data folder on a short path, own ports, never 5174, 9222, 5195 or 9345): for each of the app's processes (main, renderer, GPU, utility, the plugin box's, the engine's, a command's at Low) its integrity level, whether it is in a sandbox of the browser's own, and what a program at Low is granted on it (open with which rights; read or write memory; make a thread; duplicate a handle). The exact calls and their answers. Say what is the browser engine's own design (a renderer is meant to run low and be reachable by its peers) and what is ours to change.
2. **How far it reaches.** From a program at Low, what can actually be done through each open process, shown or argued from the code with file and line: read the page's memory (what secrets live there: tokens, the door's header once 250 is built, a key typed by the Owner); make the renderer call the app's bridge (`window.…` exposed by the preload: list each call and what it can do); reach the engine's web API with the app's standing; reach main. Stop at reading memory of your own scratch app; write nothing harmful, keep nothing.
3. **The ways to close or narrow it**, each with what it costs and what it breaks: an access list on the processes the app starts; the app's processes in a job or a different label; a "no read up / no write up" label on them; the browser engine's own switches; starting commands at Low under another identity or in a container of Windows's own (an app container, a restricted token) so they cannot open the user's processes at all; narrowing what the renderer may ask of main and of the engine so that driving it gains little. Which of these the engine's maker's app already has and we must not edit, and which need a `JOYBOT:` edit.
4. **Recommend one**, with slices, tests on Windows with real processes written first, and what the orchestrator checks on the real app. If nothing closes it without a new dependency or a change in the engine's folders, say so, and give what narrows it most.
5. **What stays open after it**, and who owns each.

## In scope

"Approach" in this file. Scratch probes outside the repository.

## Not in scope

Any code or test in the repository. The app that is open on this computer and its engine (never stopped, never restarted, never probed: probe only processes you started). The Owner's data folders: never read, never listed, their paths never written. Known issues, the ledger, the board.

## Constraints

- A probe opens a process, asks what it is granted, and at most reads memory of your own scratch app to show it can. No injected code is left running; no tool is downloaded; no new dependency.
- No key or token in any output: say where, never the value. Kill only processes you started, by PID, and remove your scratch folders when done.
- Name no other product outside this file.

## Threat note

The attacker is an Agent's command at Low, as the same user. What it gains today is the question of part 2. The approach itself is sensitive: it is written for the Owner's record, with calls and answers, not as a recipe; leave out anything that only an attacker needs.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

The Approach holds the five parts, each claim about today's code with file and line, each claim about Windows with what you ran and its answer; nothing else in the repository changed; every process you started is stopped and your scratch folders are gone.

## Stop and report if

- a probe would touch a process you did not start
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

27 November 2026, by the worker (Opus 5.5, high). "Run" means run in this session; "read" means read in the code, not run. The probes (standard-library Python) were in `C:\p252`; the scratch data folder was `C:\j252`, its app data `C:\j252-ud`. The renderer was served on port 5197 with the debugging port off. All of it is removed. There were two targets:

- **A stand-in**: the same Electron, 44.9.3, unzipped from this computer's own download cache (nothing downloaded). It has the app's window settings (`session-windows.ts:49-60`), a preload bridge, and a `<webview>` guest on an in-memory partition, as the plugin box makes.
- **The real app** of this worktree on `C:\j252`, started from the High shell, as on the Owner's computer.

The caller "at Low" is always the add-on's own launcher, `python -I low.py PROGRAM ARGS` (`_start_low`, `low.py:782`). On this computer account control is off and the shell is High.

### 1. Each process: its level, its sandbox, and what Low is granted

The calls:

- From the shell: `OpenProcessToken` (the level, `IsTokenRestricted`, app container or not), `IsProcessInJob`, and `GetSecurityInfo` (owner, access list, label).
- From Low: `OpenProcess`, once per right. The 15 rights are terminate, create thread, memory operation, memory read, memory write, duplicate handle, create process, set information, query information, suspend/resume, query limited, read control, write access list, write owner, and all access. Then `OpenThread` on each of its threads, for get context, set context, suspend/resume, set information, impersonate, direct impersonation and write access list.

The real app (run):

| Process | Level | The browser engine's sandbox | Access list (owner; who is granted; label) | What Low is granted |
|---|---|---|---|---|
| Main | High | none (a job only) | Administrators; Administrators and SYSTEM full, the logon session read and query; label High, no read up, no write up | terminate, query limited. Everything else: error 5 |
| Network process | High | none | as main | as main |
| GPU process | Low | yes: restricted token, job | the user; the user full, Administrators, SYSTEM, a random SID of the sandbox's own, owner rights read only; label Low | **all 15 rights; every thread right on 17 of its 17 threads** |
| Renderer (the app's window) | Untrusted | yes: restricted token, job | the user; the user, Administrators and SYSTEM full; label Low | **all 15; every thread right on 18 of its 18 threads** |
| Engine (`gateway run`), its child, the app's engine client | Medium | none | Administrators; as main; label Medium | terminate, query limited |
| A command at Low | Low | none | it is the caller | — |

The stand-in gave the same answers (run):

- The `<webview>` guest renderer, which is what a plugin's page runs in, is Untrusted with the same list: all 15 rights, every thread.
- Started at Medium, as on a normal computer: main and the network process are Medium with the user as owner, labelled Medium, and Low gets only terminate and query limited. The GPU process and the renderers are as above, with all rights. **So the hole is on every computer**, not only above Medium.

Memory, read from Low (run). The probe read every committed readable region with `ReadProcessMemory` and printed counts only:

- Stand-in renderer: 344 MB read. A word in the page's text and a word kept only in a page variable were both found. The guest renderer's memory read the same way.
- Real renderer: 489 MB in 1,119 regions; "Joyfillia" was found 2,050 times. No ticket-shaped value was there at that moment (tickets are used once, `canonical-protocol.ts:11-21`). I looked no further.

What is the browser engine's design, and what is ours:

- **Design** (Electron's, never edited): the renderer and the GPU process run Low or Untrusted, in a sandbox that keeps *them* away from the user. Nothing keeps the user's other programs away from *them*. Their access list is the user's default one. A program of the same user at Low, which a label does not stop going down, therefore gets every right. Every browser built on the same engine on this computer is the same (argued, not run: I probed only processes I started).
- **Ours**: an Agent's command is a program of that same user at Low. `_low_token` (`low.py:727-779`) uses the user's own token with Administrators deny-only, privileges dropped, label Low, and no restricting SIDs. The label keeps it out of main, the network process and the engine (no read up, no write up). It does not keep it out of processes that are themselves Low or below.
- **Also seen** (run): a Low program may **terminate** main, the network process and the engine. The logon session's entry grants it. That is a way to kill the app and lose parked work, not to take it over.

### 2. How far it reaches

**Through the renderer.** Every right is granted, so code can be made to run there. I did not do that; I stopped at reading memory.

- **Its memory** holds everything the screens hold: conversations, Missions, the settings shown. It holds a key the Owner types or pastes into the Vault's or Settings' page while it sits in the field: the key is in the renderer before `api` carries it to main. It holds the one-use gateway tickets main hands it (`main.ts:14059`, `preload.ts:73`). The door key of brief 250 is never there, by design (250, part 3).
- **The bridge** is `window.hermesDesktop` (`preload.ts:32`): about 240 calls (`ipcRenderer.invoke` and `send`). Main's handlers do not ask which code in the renderer is calling, and could not tell code put there from the page's own. The calls that matter:
  - `api` (`preload.ts:371`, handled at `main.ts:15994` and `handleHermesApiRequest`, `main.ts:15872`): any request to the engine's web API with the app's standing. That includes Joyfillia's own routes (`settings/keys.ts:7` names the bridge): answering Approvals, raising Budgets, the Vault's choices. The door lets it through because main and its network process add what the door needs (250, part 5).
  - `terminal.start` (`preload.ts:574`, handled at `terminal-ipc.ts:369`, the shell started at `:399-401`): a shell **started by main, at main's level**. That is High with the admin token on the Owner's computer, and Medium elsewhere. **It is the widest road: out of Low entirely, past every wall of the add-on.** (Read.)
  - `writeTextFile` (`preload.ts:527`, handled at `fs-ipc.ts:262`): a text file anywhere main may write. Only the door key's name is refused; otherwise the path is checked for its spelling only (`resolveRequestedPathForIpc`, `hardening.ts:422`). Main writes it, at main's level. (Read.)
  - Also read, but not each traced to its end: `readFileText` (`preload.ts:382`, handled at `main.ts:16151`); `openExternal` (`:465`, handled at `main.ts:16748`); the connections (`:303`, `:312`), which can point the app at another engine; installing a desktop plugin (`:623`, handled at `fs-ipc.ts:205`); the uninstall (`:725`).
- **Main itself** cannot be opened (error 5). It is reached only through the bridge. **The engine** cannot be opened either. It is reached only through `api`, as the app.

**Through the GPU process.** Every right is granted. It draws every window, so what the Owner sees, a key shown in a field among it, passes through it (argued). It speaks to main only over the browser engine's own GPU channel, which is narrower than the bridge (argued).

**Through a plugin's guest renderer.** It can speak as that plugin at the plugin's door. Main tells plugins apart by the box's session, not by what the page says (`joyfillia-plugin-box.ts`, the header). So it can be that one plugin and no other (argued).

**So, today, on every computer, an Agent's command at Low can become the app.** It can do everything the Owner can do on screen, and on the Owner's computer it can get a shell at High. The Low wall, the door (238, 250), Approvals and Budgets do not hold against it.

### 3. The ways to close or narrow it

| Way | What it does | What it costs and breaks | Whose code |
|---|---|---|---|
| **a. A Medium label on the app's own processes and threads**, "no read up, no write up, no run up" | **Run**, on the stand-in and on the real app. After `SetSecurityInfo` with the label on the renderer, the GPU process and their threads, Low got error 5 on all 15 rights and could not read memory. The app kept working: the window answered; the stand-in's page kept calling main (14 calls at 30 s, 294 at five minutes) | **It does not close the hole.** Threads the renderer makes after the label come out Untrusted with the user's full entry: from Low, 4 of the 4 new threads opened with set context (run). Each new window, each reload into a new process and each plugin guest starts open: the second window's two renderers gave all rights (run). It is a race on every thread and process, forever. Node has no call to set a label, so a helper (the engine's Python) would have to watch and set it again and again. A crash dump taken by a lower program would fail | A `JOYBOT:` edit in main, and a helper |
| b. A different access list on the same processes | As a. The owner, the user, keeps the right to change the list unless an owner-rights entry is added. Weaker than a, because Low passes any list that names the user (argued) | As a | As a |
| c. A job or a label of our own at start | The browser engine starts its own children, and no switch sets their security. A job does not stop a program opening them (argued) | It would need Electron's code | Not ours |
| d. The browser engine's switches | None known shuts its children to the user. `--no-sandbox` (the app's own fallback, `main.ts:1092-1107`) would put the renderers at main's level, shut to Low but outside the sandbox: much worse (read) | — | — |
| **e. The command started with a restricted token.** The launcher's token gets restricting SIDs: Everyone, Users, Authenticated Users, RESTRICTED, and one SID of the data folder's own. Every access then needs both the user and one of those | **Run.** Refused all 15 rights on main, the network process, the GPU process, the renderers (those started after it too) and the engine. No thread right on the 4 late threads. No terminate either. Without RESTRICTED in the list, Python could not load its own `ctypes` (the DLL's start failed), so the list needs care | **It changes what a command can read.** Run: a file in the user's own temp folder was refused, and the user's profile could not be listed. System files, Program Files, starting programs, loopback sockets, and writing, reading and making a folder in a Workspace granted to the SID all worked. Joyfillia's copy of Git's shell was refused until its folder grants the SID. Every tool an Agent needs from the user's profile (tools installed for this user only, `.gitconfig`, ssh keys) must be granted, or is lost. The network to the outside: not run | The add-on (`low.py`). No dependency, no change in the engine's folders |
| f. An app container | Keeps the command out of the user's processes and files, as e (argued, not run) | More breaks: every folder and the network must be granted by name. Windows shuts loopback to an app container by default, so an Agent's own local server could not be reached. One profile per container | The add-on |
| g. Another identity: a Windows account for the Agents | Closes the hole: another user's processes are not the Owner's (argued) | Making an account needs admin rights and a password to keep. A Workspace's files would be owned across two users. Not for the public beta | The add-on and the installer |
| h. Narrow what the renderer may ask | Defence in depth: for example, refuse `terminal.start` or `writeTextFile` for Joyfillia's windows | The renderer is the Owner's own screen: Approvals, Budgets and keys must stay askable, so whoever drives it still has the Owner's power, whatever is cut. Many `JOYBOT:` edits in the engine's app | `JOYBOT:` edits |

None of a to h is in the engine's maker's app today (read: `session-windows.ts:49-60`, `main.ts:816-1107`, the window settings at `main.ts:7204` and `:12491`).

### 4. Recommendation: e, the command's token restricted, in the add-on

Why e:

- It is the one way run here that closes the hole without a race.
- It covers every process of the Owner's at Low or below: the app's, its plugins', and any other program's.
- It needs no new dependency and no change in the engine's folders or the app.
- It also stops a Low command from killing the app.
- It puts the rule in the module that already owns how a command is started (`low.py`).

The cost is real: commands lose the Owner's own files unless a folder is granted. That changes what Agents can do, so the Owner must say yes. It also ends "It can still read most files the Owner can read" (`threat-model.md:9`).

The slices, all tier 3:

0. **First measure what breaks** (no product code). Run the add-on's existing Low tests (`joybot-engine/tests/test_low*.py`) and the common Agent commands under the restricted token: Git, Python, pip, Node, npm, and curl to loopback and to the internet. List each failure and the folder it needs. From that list the Owner decides what an Agent may still read in the profile; likely nothing but what is granted. Stop if a common tool cannot work at all.
1. **Tests first, on Windows, with real processes** (`joybot-engine/tests`), each seen failing on today's launcher:
   - Two targets stand in for a renderer: one started at Low with the user's ordinary access list, one at Untrusted. A command through the real launcher is refused every process right and every thread right, before and after the target makes a new thread.
   - The engine at Medium: terminate refused, memory unreadable.
   - What must keep working: writing, reading and making a folder in a Workspace; temp files and caches in the Agent's Low home; Joyfillia's copy of Git's shell; starting a child program; loopback.
   - `caller_level` still reads the command as Low at the door (the existing tests unchanged).
   - A file in the user's profile is refused (new).
2. **`low.py`**:
   - `_low_token` (`:727`) adds the restricting SIDs and puts the data folder's SID in the default access list.
   - The SID is made once per data folder and kept in it, shut to Low.
   - `label_low` (`:308`) adds the SID's entry on the Workspace, and on Workspaces already labelled at their next command.
   - `copy_shell` (`:211`) grants the SID read and run on Joyfillia's copy of Git; the Low home (`low_home`, `:120`) grants it writing.
   - `VERSION` raised. Check: the new tests, then the fast loop.
3. **The record** (the orchestrator): the threat model's rows 1 and 25 and its line 9; a ledger ruling; known issues (part 5).

**On the real app** (the orchestrator): a second app on a new data folder, above Medium, with a Company and an Agent on a key.

- The Agent runs a command in its Workspace: it works.
- A command that asks each of the app's processes for rights, with the probe of part 1: all refused, the renderer and the GPU process included.
- A command that reads a file in the Owner's profile: refused, and the Agent says so in plain words.
- Git in the Workspace: works.
- Pictures of the screens.

If the Owner does not want commands cut off from the profile, a is the fallback: a helper labels the app's processes and threads at each start. It narrows the hole and does not close it; that race goes in known issues as debt.

### 5. What stays open after it, and who owns it

| What stays open | Owner |
|---|---|
| Commands with Low off, and Plan runs, run at Medium: they reach the renderer and main as any of the Owner's programs does (threat model row 2) | The add-on; already known |
| The tools that run inside the engine's own program (rows 5 to 8) are not commands, and nothing here changes them | Unchanged |
| Any other program the Owner runs at Low, and any program at Medium, can open the renderer | The Owner's computer; not an Agent's road |
| The app's processes keep the browser engine's access list, so anything at the user's own level still gets them | Electron's design; not ours |
| A development run with the debugging port on (`main.ts:891-905`): anything on loopback can drive the renderer. A port of that kind is open on this computer, held by a process I did not start; not probed | The orchestrator; already known (250, part 5) |
| The bridge's breadth: whoever drives the renderer gets `terminal.start` at main's level (way h) | The orchestrator; worth its own look |
| Main and the engine answer terminate to plain Low until slice 2 lands | The add-on |

## Report

27 November 2026, by the worker (Opus 5.5, high). Approach only: this file is the only change in the repository. Every process I started was stopped by its number and none is alive; `C:\p252`, `C:\j252`, `C:\j252-ud` and my two temp items are removed. Joyfillia's shared copy of Git was not touched (last written 24 November).

**What I found:**

- **The hole is real on every computer.** The renderer, the GPU process and a plugin's guest give a Low program every right, and every thread right. Their memory reads from Low (run on the real app and the stand-in). Main, the network process and the engine refuse everything but terminate.
- **Reached through the bridge**, a driven renderer is the Owner's screen. `terminal.start` gives a shell at main's level, High on the Owner's computer (read).
- **Recommended: e.** Start commands with a restricted token, in `low.py`. Run: it refuses everything, late threads and new processes included. The cost: commands lose the Owner's own files unless granted. The Owner must say yes.

**What I am least sure of:**

1. Which common tools still work under the restricted token. Run: Python, cmd, loopback. Joyfillia's Git shell was refused until granted. Slice 0 must measure the rest.
2. The network to the outside under the restricted token: not run.
3. What driving the GPU process gains: argued, not run.
4. The bridge calls other than `api`, `terminal.start` and `writeTextFile`: read, not traced to the end.

**A slip, for the Owner:** one connect-and-close was made to port 5174 (the open app's renderer server) in a "can it connect" probe. No request was sent. After that, only my own listener, on port 47252, was used.

## Verification