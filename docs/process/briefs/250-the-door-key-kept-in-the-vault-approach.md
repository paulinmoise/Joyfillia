# 250: the key between the app and its engine, made by the engine and kept in the Vault: the approach

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The door that keeps a program at Low out of Joyfillia's own settings, and the Vault
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (it needs Windows and real processes), its own worktree
- **Base:** `main`
- **Approach first:** yes. This job is the approach only: write it and stop. You may probe with real processes in a scratch folder; no code of the add-on or the app changes

## Goal

On a computer where the app runs above Medium (Windows's account control off, as on the Owner's own, or "Run as administrator"), every call of the app to its engine is refused and Joyfillia is dead (brief 236, point 2; brief 238). Brief 239 stopped rightly: the app does not start its engine, it joins one that may already run, so a key the app makes cannot work. The Owner ruled on 27 November 2026 (the ledger): **the engine makes the key and it is kept in the Vault**; the rule "no key is written to a file by Joyfillia's code" is lifted for this one key only.

After the job that follows this approach: a caller whose level Windows will not let the engine read passes the door only if it shows the key the running engine made; a caller whose level can be read is judged exactly as today; a program at Low cannot get the key.

## Read first

- Briefs 238 (the reproduction, the options, part 4, part 5) and 239 (its Report: options B1 to B3)
- `joybot-engine/addon/joybot/dashboard/plugin_api.py:181-230` (`_below_medium`), `low.py` (`caller_level`, `DATA_FOLDER_OPEN`, how the data folder is labelled)
- `vault.py`, `vault_keys.py`, and their tests: how the Vault keeps a value, who may open it, what it needs to be opened (the Owner present? a Windows protection tied to the user?), and `vault.tool_refusal`
- `apps/desktop/electron/local-gateway.ts:16-40` and `:605`, `backend-env.ts`, and in `main.ts` the request helper and the session's request hook that 238's part 4 names
- `docs/process/briefs/236-the-fifth-real-app-round.md`: how a second app is started beside the open one

## Approach (write this, then stop)

1. **"In the Vault", exactly.** The ways it can be meant (an entry kept by the Vault's own code; a file in the Vault's folder; something else), and for each: who can read it and how (the engine's process at Medium; the app's main process at Medium or High; a program at Low; an Agent's tool), what the Vault needs to open, what happens before the Owner has made a Company or when the Vault cannot be opened, and whether the app's main process can read it **without** going through the door the key is for. Recommend one. If "in the Vault" as the Vault is built today cannot serve the app's main process, say so plainly with the evidence and give the nearest thing that keeps the Owner's intent (the Vault's protection and the Vault's rule over this key).
2. **The life of the key:** made when (the add-on's load), replaced when (each engine start), read by the app when (each start, each reconnect, after an engine restart), and what the app does when the key it holds is refused (read again once; then the failure screen).
3. **The door:** `_below_medium` stays the one owner of the verdict and `low.caller_level` unchanged. The key's check (constant-time compare; the header never reaches the route behind; never sent to a remote engine; never to the renderer). A readable caller at Low is refused even with the right key.
4. **Proof with real processes** (the tests to be written first): Low with and without the key; an unreadable caller without, with a wrong one, with the right one; a readable caller as today; app closed and opened again while the engine runs (the case that stopped 239); an engine started from a shell; a second profile. And: a program at Low cannot read the key from where it is kept (try it), nor from the engine's environment, a log, an error, a command's environment.
5. **What it does not fix:** the renderer and GPU process open to Low (238, part 5; its own brief). Say whether that hole lets a program at Low use the key through the app, and how.
6. **Slices,** each working end to end, the add-on first; files; the check for each; what the orchestrator runs on the real app (a second app above Medium on its own folder and ports: Home reads Missions, a message sends, 0 "only from the app" lines in two minutes, Low still gets 403).
7. **Risks,** most serious first, and what would make you stop.

## In scope

"Approach" in this file. Scratch probes outside the repository.

## Not in scope

Any code or test in the repository. The app that is open on this computer and its engine (never stopped, never restarted; before any gateway of your own is stopped, count Approvals as 0 on it). The Owner's data folders: never read, never listed, their paths never written. Ports 5174, 9222, 5195, 9345. Known issues, the ledger, the board.

## Constraints

- No key or token in any output, file or picture: say where, never the value.
- Kill only processes you started, by PID. No new dependency.
- Name no other product outside this file.

## Threat note

Who gains if this is wrong: an Agent's command at Low, which must not reach Joyfillia's settings, Budgets, Approvals or the Vault through the local web API. Putting the door's key in the Vault ties two walls together: say what breaks in each if the other fails.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

The Approach holds the seven parts, each claim about today's code with file and line, each claim about Windows with what you ran and its output; nothing else in the repository changed; every process you started is stopped.
## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

27 November 2026, by the worker (Opus 5.5, high). "Run" means run in this session; the probes are in `C:\p250`, the scratch data folder is `C:\j250` (made with `install.py`, no Company, no model key). The probes are stand-ins: a small server at Medium that keeps a key the way slice 1 would (with the add-on's own `vault._ready`, `vault._crypt`, `vault._shut`, `low.caller_level`, loaded from `C:\j250\plugins\joybot`) and judges callers as the proposed door would. Nothing in the repository changed but this file. No key value appears below or in any probe's output.

This computer: account control off (`EnableLUA` = 0), the shell at High (`whoami /groups`: "High Mandatory Level"). The engine's Python of `C:\j250` runs at **Medium, admin token** ("venv … level Medium elevated True"); the tools store's Python at **High**; a program started by the add-on's launcher at **Low** ("level Low elevated False").

### 1. "In the Vault", exactly

What the Vault is today (read): each value is a file of its own in `<data folder>/joybot/vault/`, protected with Windows' data protection for the Owner's user (`vault.py:489-520`), made inside a folder labelled Medium with "no read up" so it takes the label (`_ready` `vault.py:1030`, `_write` `:1051`). The label is the only wall against Low (`vault.py:5`). Opening needs Windows, the folder still shut to Low (`_still_shut` `:1297`), and, for an entry, its row in the store (`_row` `:1082`). It needs no Owner present and no password: data protection is tied to the user's logon.

| Reading | Who can read it | What it needs | Verdict |
|---|---|---|---|
| **a. An entry of the Vault** (row + protected file, `Vault.add`) | as b, plus the Owner's Vault page | the store open (`store.py:1086-1091`: missing, not the one, witness busy all raise) and a row written at every engine start | **Rejected.** It shows on the Vault's page (`entries_shown` `:1207`); the Owner can remove or change it (`:1185`, `:1152`) and kill the app; once chosen for a Workspace (`choose` `:1232`), `for_command` (`:1337`) hands it to every command there as `$VAULT_…`: a straight road from an Agent to the door's key |
| **b. A file of the Vault's own in its folder**, kept by `vault.py` with the Vault's protection, under a name no entry can have (`door-<id>.key`; entries are 32 hex signs and `.vault`, `:74`), no row in the store | below | the data folder and Windows; no store, no Company | **Recommended** |
| c. Elsewhere: Windows' credential store, or the engine's own control pipe | — | — | Rejected: not the Vault; the pipe is the engine's code, never edited |

Who can read b (run, `lowtest.py`, `door_engine.py`):

| Reader | Result |
|---|---|
| A program at Low (the launcher) | list the Vault's folder: "refused (PermissionError, winerror 5)"; open the key file: "refused"; list the data folder: "refused" |
| An Agent's tool | refused by the Vault's rule: any tool call that names a path into the folder gets `KEPT_OUT` (`tool_refusal`, `vault.py:439`; read, not run) |
| A command when Low is off (`low.is_on`, `low.py:101`), or a plan run: Medium | "list: 1 entries; read 326 bytes; unprotect it: True". The wall is down there, as for every Vault value. Such a command is readable at Medium and passes the door today with no key, so the key adds nothing for it |
| The engine at Medium | made it and reads it |
| The app's main process at High | **reads the bytes** (High may read a Medium "no read up" file; main already reads the ticket pointer in the data folder, `local-gateway.ts:605-622`) **but cannot unprotect them**: Node has no call to Windows' data protection, no dependency may be added, and the app's own safe storage uses a key of its own (read, not run). So it reads through a **helper**: the engine's own Python, which Windows starts at Medium whoever starts it (run, above), the same road the app already takes on Windows for the engine's tickets (`TicketBridge`, `local-gateway-python.ts:63-75`). Run: the helper answered in 0.46 to 0.55 s. **It does not go through the door**: the helper opens the file itself |

**Before a Company**: works. Run: on `C:\j250` right after `install.py` ("Data folder shut to programs at Low: yes"; `icacls`: `Medium Mandatory Level:(OI)(CI)(NW,NR)`), with no `brain.db` and no Vault folder, the stand-in engine made the folder with the Vault's own `_ready` and kept the key: "vault folder existed before: False; … folder and files shut to Low: True; open at Low: []".

**When the Vault cannot be opened** (its folder cannot be shut: a drive with no labels, a restored copy left open, `LEFT_OPEN` `vault.py:85`; or data protection refuses): the engine keeps no key and leaves none of its own behind; the door judges as today. At Medium nothing changes; above Medium the app is refused, as today, and must say so in one plain sentence on its failure screen (for example "Joyfillia's engine could not lock away the key the app needs, because its own folder could not be shut to other programs."), with Retry. Never "cannot tell means allowed".

So "in the Vault" is kept: the Vault's protection (its folder's label and Windows' data protection) and the Vault's rule (no Agent's tool reaches the folder). Only the Owner's page and the store are left out, on purpose. It becomes a sixth named road out of the Vault (today five, `vault.py:16`): to the app's helper, and nowhere else.

### 2. The life of the key

- **Made** by the process that serves the engine's web app, at the moment the door is put in front of it (`guard_the_engine`, `plugin_api.py:229`, from `_guard_the_engine_on_load` `:248`), and only there: the add-on loads in every Agent (`__init__.py:3`), in the plugin host and in the command line, and none of those may replace it. Run on the real engine of `C:\j250` (`gateway ensure --json`: "state ready"): the process listening on its port is the owner `gateway run`, at Medium, outliving the client that started it; a call from Low to `/api/status` and `/api/plugins/joybot/health` answered "403 … can be changed only from the app": the door runs in that process. So an engine started from a shell or as a service makes its key all the same.
- 32 random bytes in that process's memory and in the file. **Never in the environment** (so no command inherits it), never on a command line, never logged. Its **id** is 16 hex signs of a hash of it; the file holds, protected, the key, the engine's home and its process number.
- **Replaced** at each engine start: a new key, a new file. Run: after a restart both files were there (`door-100c…`, `door-7b66…`), so the new engine removes door files whose process is gone, and a clean stop removes its own.
- **Read by the app by the engine's own word.** After each `ensure` (each start of the app, each reconnect or redial, after `restartLocalGatewayOwner`, `main.ts:11346`) the app calls without a key. At Medium that call passes and no key is ever read (run: readable High and Medium got 200). Above Medium the door answers 403 with the header `X-Joyfillia-Door-Id`; main runs the helper with that id; checks that the file's home is the home of the engine it dialled (`control_home || profile_id`, `local-gateway.ts:88-92`); keeps the key for that engine's address only; repeats the call once.
  Why by id and not "the newest file": during a graceful restart the old owner still holds its parked turns, an Approval among them (`local-gateway.ts:239-242`; read, not run), so two engines of one home can be alive at once. With the id the app always holds the key of the engine that answered.
- Repeating is safe for any method: the door refuses before any route runs (`_OnlyFromTheApp`, `plugin_api.py:212`).
- **Refused while holding a key**: read again once, by the new id; if still refused, or no id, or the helper fails, or the home differs: the failure screen. Never a loop.
- **Sockets**: a socket refused before it opens carries no id. The app's first call after `ensure` is HTTP, so the key is held before any socket; a socket refused while a key is held makes one HTTP call to learn the id, then one new dial.

Run (`client.py`, `restart.py`; "the app" is a High program that shuts its own token, so the door cannot read its level, as with the app's own processes in brief 238):

```
the app:                        call 1: 403 | helper 0.54s, its home is this engine's: True | call 2: 200 | call 3: 200
the app closed and opened again: call 1: 403 | helper 0.46s | call 2: 200 | call 3: 200
the engine replaced:            old key: 403 | read again once: 200
```

### 3. The door

- `low.caller_level` and `_process_level` unchanged. `_below_medium(scope)` (`plugin_api.py:184`) stays the one verdict, same signature. Level read: as today, and a key is ignored, so **a readable caller at Low is refused even with the right key**. Level not read: refused unless the request holds exactly one `X-Joyfillia-Door` equal to the engine's key, compared with `hmac.compare_digest` on bytes. No key kept: refused, as today. Another computer, no address, not Windows: as today. It writes its verdict into the scope so the router's check (`_from_the_app`, `:206`) reads it, rather than judging again a request whose header is gone.
- `_OnlyFromTheApp` takes every `X-Joyfillia-Door` out of `scope["headers"]` before the engine's app runs, whatever the verdict. Needed: the forward to a secondary profile's plugin host copies every header but its own list of the engine's credentials (`web_server_plugin_profiles.py:35-36`, `:247`). A 403 carries the id only when the level could not be read.
- In the app the key lives in the main process only, added by one function for an address that is **exactly** the address of a local engine the app ensured and whose key it read (not "any loopback": another program listening on this computer must not get it); never for a remote engine (it has no local endpoint, `main.ts:11371-11379`). Paths that call the engine: `fetchJson` (`main.ts:5250`), `fetchPublicJson` (`:5369`, `/api/status` is behind the door too: run, 403 from Low), and the session's request hook (`:8283`, both branches, the socket dials of `local-gateway.ts:362` included), which also carries `electronNet.request` (`:7291`). Headers set in that hook are added in the network process, which a Low program cannot open (238, run there: error 5). **Never in the renderer.**
- The helper gets the data folder and the id on its standard input. Command lines are readable from Low (run: "its command line: readable, 155 signs, holds the key file's id: True"): the id is no secret, the key never goes there. Its answer comes back over a private pipe; Low cannot read the helper's memory (run: "refused (error 5)"). The id is checked as 16 lower-case hex signs in the app and in the helper, so nothing from the network becomes a path.

Run (`door_engine.py` log):

```
caller Low, key none -> 403 | key wrong -> 403 | key right (handed by a High parent) -> 403
caller unreadable, key none -> 403 | key wrong -> 403 | key right -> 200
caller High (readable), none -> 200 | caller Medium, none -> 200 | every 200: route_saw_header False
```

### 4. Proof with real processes: the tests, written first

In `joybot-engine/tests`, on Windows: a server behind the real `_OnlyFromTheApp` on a free port, its key kept in the real Vault folder of a temporary data folder labelled as `install.py` labels it; callers are real programs.

1. Low through the launcher: no key, a wrong key, the right key: 403 each, no id.
2. An unreadable caller (a program that shuts its own token): no key 403 with an id; wrong 403; right 200.
3. Readable High and Medium, no key: 200, no id: as today.
4. The route behind never sees the header, on HTTP and on a socket.
5. The Vault's folder cannot be shut: no key kept, no file left; unreadable refused, readable as today.
6. The app closed and opened again: two separate client programs, each reading by id: 200 (the case that stopped 239).
7. The engine replaced: the old key 403 with the new id, read again, 200; the dead engine's file removed.
8. An engine started from a shell: the key is made in the process that serves the door, and in no other process that loads the add-on (an Agent, the plugin host, the command line).
9. A second profile and a second data folder: two engines, two files; each client gets the key of the engine it called; a file whose home differs is refused by the reader.
10. Leaks, from Low: cannot list the folder, open the file, read the engine's or the helper's memory; the key is not in the engine's environment, not in a command's environment (started as the engine starts one), not in any file of the data folder's logs or the app's log after a session, not in a 403's body, not on any command line.

In the app (tests beside the new module): the header goes only to an ensured local engine's exact address, never to a remote one or another loopback port; 403 with an id calls the helper once and repeats once; a second refusal shows the failure and stops; the helper gets the id on standard input; a malformed id is refused.

Of these, run here on the stand-in: 1, 2, 3, 4 (HTTP), 6, 7 and the Low part of 10. Not run: 5, 8, 9, sockets, logs after a session, anything in the app.

### 5. What it does not fix

- **The app's renderer and GPU process, open to Low** (238, part 5; its own brief, the Owner's item 4). Does the hole let a Low program use the key? **Yes, without holding it**: code put into the renderer makes the renderer's own calls; the network process adds the key; the door passes. That is exactly what the same hole gives at Medium today (the network process is readable there, so it passes with no key): above Medium the key restores today's state, it does not widen it. The renderer never holds the key, so the hole cannot carry it off for use from elsewhere.
- **A development run** with the renderer's debugging port on (`main.ts:891-905`) lets any program on this computer, Low included, drive the renderer and watch the requests it sends, headers included (read, not run). Never in a packaged build.
- Commands with Low off and plan runs: Medium, readable, they pass the door with no key, as today.
- **Found, outside this job**: in a secondary profile's plugin host every Joyfillia route is refused on Windows, key or not. Run: `_below_medium` of the request scope that host makes (client `('127.0.0.1', 123)`, server `plugin-host`, `plugin_host_child.py:349-355`) returned True. For known issues.
- Another program of the Owner's at Medium passes the door, as today (238, question 3).

### 6. Slices

1. **The add-on (tier 3, tests first).** `vault.py`: keep the door key, read it by id, remove the dead engines' files, all through `_ready`, `_crypt` and `_shut`; the docstring names the sixth road. `dashboard/plugin_api.py`: make the key in `guard_the_engine` once the door is in place; `_below_medium` with the key; `_OnlyFromTheApp` strips the header, keeps the verdict, adds the id. The helper: one small script in the add-on the app runs with the engine's Python, reading the data folder and the id on standard input and printing one line. `VERSION` raised. Check: the new tests, `test_low*.py`, the existing tests of `_below_medium` unchanged, the fast loop. Slice 1 alone leaves the app as today: the only change seen is an id on a 403 to an unreadable caller.
2. **The app (`JOYBOT:` edits).** One new module in `apps/desktop/electron` (the key per engine, the helper on the `TicketBridge` pattern, the id check, read once and repeat once) with its tests; marked edits in `main.ts` at the three paths above. `backend-env.ts` needs no change: the key no longer passes through the engine's environment. Check: typecheck, lint, the new tests, `vitest … src/plugins/joybot`, the engine untouched, `git grep -n "JOYBOT:"`.
3. **The record** (the orchestrator): the threat model row, the ledger ruling (the Vault's sixth road; the id), known issues (the plugin host finding; the debugging port).

**On the real app** (the orchestrator): a second app above Medium on its own new data folder and ports (not 5174, 9222, 5195, 9345), its program file unlabelled, started from a High shell. Home reads Missions; a message sends; `desktop.log` holds 0 "only from the app" lines over two minutes (the one expected refusal per engine is answered by main, not logged as a failure: slice 2 must make it so); close the app and open it again while its engine runs: it works with no engine restart; restart the engine from Settings: it works; a request from Low still gets 403. The same app started at Medium never starts the helper.

### 7. Risks, most serious first

1. **The key in reach of the renderer** (a later edit sends it over IPC or sets it in page code): any Low program in the renderer would carry it off and, shutting its own token, pass the door from anywhere. One module owns it; a test checks the renderer's code never names the header. Stop if any part of the work needs the key in the renderer.
2. **Two walls tied together** (the threat note). If the label fails (the folder open to Low), the Vault refuses to hand out any value (`LEFT_OPEN`) and keeps no key: above Medium the app is dead, but safe. If Low could still read the folder anyway, it would get every Vault value and the door key with them; the key adds the web API on top. If the door fails open (a fault lets an unreadable caller through without the key), the Vault's own files stay shut, but the Vault's routes are behind that door (`vault_api.py:82-185`, `/vault/choose` among them; whether it needs the Owner's press: not read), so a Vault value could be chosen for a Workspace and reach a command. Each wall must be tested on its own.
3. **A call path that misses the header** fails only above Medium, the Owner's own computer. The tests name each path; the real-app run is the proof.
4. **Another program answers on a port the app dials** (an engine gone, its port taken) and names another engine's id: the reader's home check keeps that engine's key from it.
5. The helper's half second on the first call per engine above Medium; the engine's Python not found in an installed app: the helper finds it the way tickets do (`main.ts:13-14`).

Stop if: the key has to cross into the renderer; the door has to accept the key from a readable caller; the same error comes a second time.

Every process I started is stopped by its number: the stand-in engines (18640 and 30692; 6484 and 35304), the holding helpers, and the real engine of `C:\j250` (13636 and 21884, by `gateway stop` on `C:\j250` only, after checking it had no store, so 0 Approvals). Checked afterwards: none alive. The open app, its engine and the Owner's data folders were not touched.

## Report

27 November 2026, by the worker (Opus 5.5, high). Approach only; this file is the only change in the repository. Probes in `C:\p250`, scratch data folder `C:\j250`, one port of my own (47250) and the scratch engine's own port; every process I started was stopped by its number and none is alive.

- **"In the Vault" means a file of the Vault's own in its folder**, kept with the Vault's protection (its label, Windows' data protection) and under the Vault's rule (no Agent's tool reaches the folder), but **not an entry**: an entry shows on the Owner's page, can be removed, and once chosen for a Workspace is handed to every command there. It works before a Company (run on a new folder). When the folder cannot be shut, no key is kept and the door is as today.
- **The app's main process cannot unprotect it itself** (no call for it in Node, no new dependency). It reads it through the engine's own Python as a helper, the road it already takes for the engine's tickets on Windows: 0.5 s, never through the door.
- **The engine makes the key where the door runs** (run: the real engine's door is in its `gateway run` process), keeps it out of its environment, and names it by an id on the 403 it gives an unreadable caller. The app reads that one key, checks it is that engine's, repeats the call once. Run on a stand-in: the app 403 then 200; reopened 403 then 200; engine replaced 403 then 200; Low with the right key 403; a hidden caller without it 403.
- **Low cannot reach the key** (run): not the folder, not the file, not the engine's or the helper's memory. It can read command lines, so the key never goes on one.
- **The renderer hole** lets Low use the key through the app without ever holding it, which is what the same hole gives at Medium today.
- **Found outside the scope**: in a secondary profile's plugin host every Joyfillia route is refused on Windows (run). For known issues.
- **Departures from 238's part 4**: no key in the engine's environment, and `backend-env.ts` is not touched.
- **Does it solve today's problem?** Yes, once built: it works with the app closed and opened again, an engine started from a shell, and a restart, which is where 239 stopped. **Does it make the next change easier or harder?** Easier: the key's owner is the one process that checks it, the verdict keeps one owner, and the Vault names every road out of it.

Not run: the add-on's and the app's real code (none written), sockets, a second profile, the real app.

## Verification