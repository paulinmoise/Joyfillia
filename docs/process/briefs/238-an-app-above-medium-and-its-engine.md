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

27 November 2026, by the worker (Opus 5.5, high). Everything below marked "run" was run in this session; the probe scripts are in `C:\p238` (outside the repository), the second app's data folder is `C:\j238`. Nothing in the repository was changed but this file.

### 1. The fault, reproduced

**How.** This computer has account control off (`EnableLUA = 0`, read from the registry), so every shell is High (`probe.py me`: "level High elevated-token True"). A second app beside the open one, as brief 236 says: a new data folder `C:\j238`; `HERMES_HOME` and `HERMES_RUNTIME_DIR` set, `activate.ps1`, `python joybot-engine/install.py`, `pnpm install --frozen-lockfile` in this worktree; `HERMES_DESKTOP_PYTHON` = the Python of the environment under `C:\j238\installs\…\venv\Scripts`; the renderer served by hand on port 5196 (the `dev:renderer` script fixes 5174); `HERMES_DESKTOP_DEV_SERVER=http://127.0.0.1:5196`, `HERMES_DESKTOP_CDP_PORT=9346`, `HERMES_DESKTOP_USER_DATA_DIR=C:\j238-ud`, `HERMES_DESKTOP_IGNORE_EXISTING=1`. Ports 5195 and 9345 and the orchestrator's folder were left alone. The worktree's install had no Electron program (its download step did not run), so the app was started with an unlabelled copy of the same Electron (44.9.3), **straight from the High shell**: that is what a person meets who starts it "as administrator" or on a computer like the Owner's.

**Levels read (run):** app main process High; its network process High; its GPU process Low; its renderer Untrusted. Engine Medium (its Python carries `Medium Mandatory Level:(I)(NW,NR)`, inherited from the data folder). An Agent's command, through the add-on's launcher run by the engine's own Python: **Low**, admin rights dropped ("level Low elevated-token False"). With Low off, a command runs at the engine's level: **Medium, with the full admin token** ("level Medium elevated-token True").

**Refusals counted (run):** `C:\j238\logs\desktop.log` held **312 refusals in 66 seconds** (07:47:41 to 07:48:47), every one `403: {"detail":"Joyfillia's own settings can be changed only from the app."}`; most often `GET …/joybot/missions` (39), `/api/profiles` (23), `…/joybot/plugins` (22), and the message's own `POST …/joybot/agents/attach`. On screen (pictures `C:\p238\shot3.png`): Home's Missions says "Missions cannot be read right now."; a message to Stella answers "That didn't send. Try again."; Home's greeting and "Nothing needs you" show as if all were well.

**Smallest repro (run, `round3.py`):** the add-on's own `caller_level`, unchanged, in a server at Medium:

| Caller | `caller_level` | Verdict |
|---|---|---|
| Python at High | 0x3000 | allowed |
| Python at Medium | 0x2000 | allowed |
| Python at Low, through the launcher | 0x1000 | refused |
| Electron, file unlabelled, started from High | None (×3) | **refused** |
| The same Electron, file labelled Medium, started from High | 0x2000 (×3) | allowed |

**Two corrections to the record (run).** (a) Known issues says a Medium program "may not read a High program's token". Not in general: from Medium, a plain High Python's token and a High browser's network process read fine ("level High"). What is refused (error 5, from Medium and from Low) is **Electron's own** main and network process when they run at High; their image and parent stay readable. Why Electron's High processes are shut: not found. (b) The app open since 25 November works not because its `electron.exe` carries a label (`icacls` shows none) but because it was started by a `node.exe` at Medium (the tools of a data folder).

### 2. Why the engine is at Medium, and whether that is wanted

Windows starts a program at the lower of its starter's level and the label on its file. The engine's Python lies in the data folder, which the add-on labels Medium with "no read up" so that Low cannot read the keys (`low._label`, ruling of 24 November). So the engine is Medium whatever starts it. **It is wanted:** it keeps the engine, and everything that runs inside it or at its level (file tools, plan runs, commands with Low off), off High; on this computer High means the full admin token at High, able to open the Owner's other High programs (every app here runs High, Explorer included).

If the engine ran at the app's level: the check would work (run: from High, Electron's High network process reads "level High"), but every command with Low off and every plan run would run at High as administrator, and the Python would have to leave the labelled folder. **Rejected.** (Nor can the engine force the read: SeDebugPrivilege is not in its token. Run: "not held (1300)".)

### 3. The options

| | A. Read the caller another way (a road that works upward) | B. A key the app hands the engine at start | C. The app lowers itself to Medium |
|---|---|---|---|
| What changes, where | `low.caller_level` judges an unreadable caller by what can still be read: its image, its parent (the engine's own parent is the app), the token refused | One module owns the door: `dashboard/plugin_api.py` `_below_medium` (both the route check and `_OnlyFromTheApp` call it). A caller whose level is read is judged as today. One whose level **cannot** be read passes only with the key. The app mints the key per engine start (`electron/backend-env.ts`, the one place that builds the engine's environment) and puts it on every call to the local engine | The app, started above Medium, starts itself again at Medium; the door is unchanged |
| Tells the app from a Low program (run) | **No.** A Low program gets every right into the app's own GPU process (Low, same image, parent = the app): write, thread, create process. Code put there carries the app's image and parent, and a Low program can shut its own token against Medium (run: "token DACL emptied: True"; then error 5). So "image + parent + refused token" can be faked from Low | **Yes** (`round5.py`): app at High with the key: allowed; without: refused. Low, readable, *with* the key: refused (level wins). Low that hides itself (run: empty DACL on its process, then error 5): no key refused, wrong key refused | **Yes** (round 3 and the real app): the same app, labelled Medium, read as 0x2000 and allowed; Low still 0x1000 refused |
| Tells the app from another Medium program | No change: Medium passes the door today; the engine's own sign-in stops it | Same as today | Same as today |
| Cost | Fragile, and it reads more of other programs | A few `JOYBOT:` edits in the engine's app: the header on main's own requests (Node `http`, e.g. `main.ts` ~5280), on the network process's (`session.webRequest`, merged into the existing listener near `main.ts:8283`), sockets included; never on a remote connection. A call path that misses it fails only on a computer above Medium | Proven only for a program file Joyfillia may label. **The installed app is an MSIX package** (`electron-builder.config.cjs:256`): its files are owned by SYSTEM, Administrators have no right to relabel them (read with `icacls`, not changed). So it needs a relaunch with a lowered token: native code the app does not have (a new build piece, the Owner's call). Packaged apps here run at High (run: an Electron MSIX app and another packaged app, "level High"), so C cannot be skipped by "installed apps are Medium" |
| Fails closed | Badly: a mistake lets Low in | Missing, wrong or old key: an unreadable caller is refused, as today | If it cannot lower itself, the engine refuses it, as today |

Where the key may live (run, from Low): the engine's processes, the app's main and network process: every right refused (error 5). **The app's renderer and GPU process: every right granted** (vm_read, vm_write, create_thread), on the real second app, not only on the stand-in. So the key must never reach the renderer: it is added in the main process only. That rules out reusing the session token or the gateway tickets: the renderer holds tickets (`src/api/canonical-protocol.ts:21`).

### 4. Recommendation: B, the key, in three slices

The level stays the first answer and keeps one owner (`low.caller_level`, unchanged). The verdict keeps one owner (`plugin_api._below_medium`, same signature: the key rides in `scope["headers"]`). "Cannot be found" stays a refusal unless the caller proves, with a secret no Low program can read, that it is the app.

1. **The add-on (tier 3, test first).** On load, take the key out of the engine's environment (`os.environ.pop`), so no command ever inherits it: the engine's own strip list names its session token, not ours. `_below_medium`: level read → as today; level None → refused unless the header matches (`hmac.compare_digest`, key of 32 random bytes). `_OnlyFromTheApp` removes the header before the request goes on (plugins, secondary profiles, logs never see it) and leaves its verdict in the scope for the route check. No key in the environment → as today. Raise `VERSION`.
2. **The app (`JOYBOT:` edits).** Mint a fresh key at each engine start in `backend-env.ts`; one function gives the header for the local engine's address only; used by main's request helper and by the session's request hook, sockets included.
3. **The record.** Threat model row 25 and the ledger ruling; correct known issues (§1, both corrections).

**Tests (Windows, real processes, public behaviour)**, in `joybot-engine/tests`: a server behind `_OnlyFromTheApp` on a free port; clients as real programs: Low through the launcher, with and without the key → 403; a client that shuts its own process (unreadable) without key, with a wrong key → 403, with the key → 200; a readable client → as today; the route behind it never sees the header; the key is gone from the environment after load, and a command started the way the engine starts commands does not have it. In the app: the engine's environment carries a fresh key each start; the header goes to the local engine and never to a remote connection.

**What the orchestrator sees when it works:** a second app on its own folder and ports, started from a High shell with its program unlabelled (as in §1): Home's Missions read; a message to Stella sends; Settings opens; `desktop.log` shows **0** "only from the app" in two minutes. A command at Low (the launcher, then a request to the engine's port) still gets 403. The same app started at Medium behaves as before.

### 5. What it does not solve, and the Owner's questions

- **The app's renderer and GPU process are open to a Low program** (found here, run on the real second app): write memory and start threads in them. The renderer can ask the app's main process to call the engine, so an Agent's command at Low that injects code there passes the door on **every** computer, today, whatever is chosen here. It is a separate hole, tier 3, for its own brief. B adds one more way the same attacker could use it (read a key from where the renderer can reach it), which is why the key stays out of the renderer.
- A Low program that hid itself **and** held the key would pass. The key lives only where Low has no rights (shown above).
- Another Medium program, a plan run, a command with Low off: they pass the door as today (Medium or, here, Medium as administrator); the engine's sign-in is the only thing in front of them.
- C is not built: on the installed app it needs native code.
- **Seen, cause not found:** the open app's engine now runs under a new process (started 07:50:43, the open app as its parent; the one read at the start of this job is gone). No command of this job stopped it: every stop was by my own process numbers and their trees. The orchestrator's engine (process 41068) was also gone by then. Look at the open app's Approvals.

Questions only the Owner can answer:

1. Do you approve B, which edits the engine's app in a few marked places (a key made at each start, sent on every call to the local engine)?
2. The renderer finding: open its own tier-3 brief now, before the path module's callers move?
3. Later, should the door ask every caller for the key, so another program of yours at Medium is refused at the door too? The engine's own calls to itself would then need it as well.

## Report

27 November 2026. Approach only, as the brief says; this file is the only change. Probes and the second app ran outside the repository (`C:\p238`, `C:\j238`, ports 5196 and 9346); every process I started was stopped by its number.

- **Reproduced** on a second app started from a High shell: app and its network process High, engine Medium, an Agent's command Low; 312 refusals in 66 seconds; "Missions cannot be read right now." and "That didn't send. Try again." The add-on's own `caller_level` returns nothing for Electron at High, and 0x2000 for the same Electron labelled Medium (then the real app worked: 0 refusals, first run shown).
- **The record is wrong twice:** Medium can read a High token in general; it is Electron's High processes that refuse. The open app is Medium because a Medium `node.exe` started it, not because of a label.
- **Recommendation: B**, a key per engine start, needed only from a caller whose level cannot be read. A (read it another way) is fakeable from Low through the app's own GPU process. C (app at Medium) works where the file can be labelled, but the installed app is MSIX and runs at High here; it would need native code.
- **New, outside the scope:** a Low program has full rights into the app's renderer and GPU process, on every computer. It needs its own brief.
- **The open app's engine now runs under a new process (07:50:43);** none of my commands stopped it. Check its Approvals.
- **Does it solve today's problem?** Yes: it makes the app work above Medium and keeps "cannot be found" a refusal. **Does it make the next change easier?** Yes: the level and the verdict each keep one owner, and the key can later make the door stricter (question 3).

## Verification

27 November 2026, by the orchestrator. The branch changes this file only. The five parts of "Done when" are there; parts 2 to 5 read by me in full. It agrees with what round 5 saw (the same two sentences on screen, the same refusals in the log), and my own probe that morning agrees with its first correction: a Medium program read the level of my shell at High, and was refused only by the app's own processes. **Not run by me:** its probes of the three options, and its finding that a program at Low has every right into the app's renderer and GPU process. **One statement of its Report is wrong:** the open app's engine was not replaced; it is the same process as since 25 November, 22:29 (read by me at 07:52 and again after), and my second app's engine ran until I stopped it. Option B is accepted (the ledger, 27 November); it is built as brief 239. Merged to `main` (docs only).