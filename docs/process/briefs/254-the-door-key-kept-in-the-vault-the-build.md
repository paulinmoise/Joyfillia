# 254: the key between the app and its engine, made by the engine and kept in the Vault: the build

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The door that keeps a program at Low out of Joyfillia's own settings, and the Vault
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (it needs Windows and real processes), its own worktree
- **Base:** `main`
- **Approach first:** no. The approach is approved: brief 250's "Approach" **with every change of review 253** (both on `main`; the Owner's ruling of 27 November 2026 in the ledger: the engine makes the key, kept in the Vault). Where they and the code disagree, or two of them disagree with each other, stop and report

## Goal

On a computer where the app runs above Medium, every call of the app to its engine is refused and Joyfillia is dead. After this job: a caller whose level Windows will not let the engine read passes the door only if it shows the key the running engine made; a caller whose level can be read is judged exactly as today; a program at Low cannot get the key, cannot stand in for the engine to be handed it, and is refused at the door even with it.

Today's problem: solved for the app above Medium. The next change: the verdict keeps one owner (`plugin_api._below_medium`), the level one owner (`low.caller_level`, unchanged), the key's keeping one owner (the Vault's module), the app's reading of it one place.

## Read first

- Brief 250, "Approach", whole; brief 253, "Report" and "Verification", whole: its two blocking points and its seven smaller changes are requirements here, each one
- Briefs 238 (part 1) and 239 (Report)
- `docs/process/briefs/236-the-fifth-real-app-round.md`: how a second app is started beside the open one
- `JOYFILLIA.md` rule 5: every edit in the engine's app carries a `JOYBOT:` comment that says why

## The requirements review 253 adds, by name

1. **The key is tied to its engine:** the file holds its engine's port and process number; the helper gives the key only when the process listening on the dialled port is that process; the app sends the key to that port only. No key is kept when the engine is not bound to a loopback address. (Finding 2; W1 held on Windows, so the approach stands.)
2. **The helper** runs isolated (`-I`), in the closed folder of brief 223, with the least environment that works; it is handed the id only, never the key on a command line; it gives the key to its parent only.
3. **The main socket** (`/api/ws`) and every other road that does not pass the door: the header is never sent there, or is stripped; say which, per road, with a test.
4. **The Vault's own check** must not fail a hand-over (`LEFT_OPEN`) because door files come and go; the Vault's sweeps, counts and back-ups do not take the file for an entry.
5. The remaining smaller changes of review 253, each by its number, each with a test or a line in the Report saying why none is possible.
6. **The record:** row 25 of `docs/engineering/threat-model.md` does not say "Wall" for this door while the renderer hole (brief 252) is open: it says what the key buys (Joyfillia works above Medium) and what it does not.

## In scope

- Slice 1, the add-on: `dashboard/plugin_api.py`, the Vault's module for keeping the file, the add-on's load; the helper; new tests in `joybot-engine/tests`; `VERSION` raised by one
- Slice 2, the app: the fewest `JOYBOT:`-marked edits in `apps/desktop/electron/` (not `backend-env.ts`, as 250 says), with tests beside them
- The line in `threat-model.md`. "Report" in this file

## Not in scope

`low.caller_level` and `_process_level` (unchanged). Any existing test (none changed, skipped or deleted; if one must, stop). The renderer (`apps/desktop/src`): the key never reaches it. The engine's Python folders. The renderer hole. Known issues, the ledger, the board. The app that is open on this computer and its engine: never stopped, restarted or probed; before any gateway of your own is stopped, count Approvals as 0 on it. The Owner's data folders: never read, listed, or their paths written. Ports 5174, 9222, 5195, 9345.

## Constraints

- Tests first, on Windows, with real processes, through public behaviour: every row of 250's table of cases, plus W2 (a stand-in on a dead engine's port after a restart is not handed the key; it prints header names only), plus the app closed and opened again while the engine runs, plus an engine started from a shell.
- 32 random bytes; compared with `hmac.compare_digest`; never logged, printed, shown in an error, put on a command line, in the environment, or in a test's output. No key kept → the door behaves exactly as today, and the app's failure says so with the text it has today (if words on a screen must change, stop: that is a design).
- "Cannot be found" stays a refusal. A readable caller at Low is refused even with the right key.
- No new dependency. Two commits at least: slice 1, then slice 2. Slice 1 alone leaves everything as today.
- Kill only processes you started, by PID. Scratch folders outside the repository and not at a drive's root, removed when done.
- Another worker (brief 252) probes a scratch app of its own on this computer at the same time: own ports, own folders, never each other's processes.

## Threat note

Who gains if this is wrong: an Agent's command at Low. The ways review 253 names: a stand-in listener that is handed the key; the key seen where it travels (a proxy setting, a debugging port, a log, an error); the helper started or imitated by Low; the id on the refusal steering the app to a file of the attacker's choosing; the retry making a route's effect happen twice. The tests prove the door's answers for real processes. They do not prove the renderer cannot be made to ask for the app: say so in the Report.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`.

## Done when

- From the root, on Windows: your new test files pass; `test_low*.py`, the Vault's test files and the existing tests of `_below_medium` pass unchanged.
- From `apps/desktop`: `pnpm run typecheck`, `pnpm run lint` (0 errors, the warning count unchanged), the tests beside your edits, and `pnpm exec vitest run --project ui src/plugins/joybot` pass.
- The engine check prints nothing; every edit in the engine's app carries a `JOYBOT:` comment.
- **On a second app of your own**, own new data folder on a short path, own ports, started from a shell at High with its program file unlabelled: Home reads Missions; a message to the Chief of Staff sends (with no model key the app's own "connect a model" answer counts); the log holds 0 lines "only from the app" over two minutes; close the app, open it again while its engine runs: the same; a request to the engine's port from a program at Low gets 403, with and without the key. A picture of Home, kept outside the repository, its path in the Report. Every process you started is stopped by PID.
- The Report (30 lines at most): the requirements above one by one with file, line and test; the commands and their last lines; the two questions; what is not done.

## Stop and report if

- the same error or failed check comes a second time
- a call path from the app to its local engine cannot carry the header without touching the renderer
- words on a screen would have to change
- something outside the scope must be touched

## Report

27 November 2026, Opus 5.5, high. Base `9344a2fc10a`. Commits: `d112100aaa6` the Vault's `_ready` moved out of `Vault`, behaviour unchanged (change 7); `8b59063bee6` slice 1, the add-on, VERSION 152; `b123d213b9d` slice 2, the app; the next commit, this Report and row 25. Not pushed.
1. **Tied to its engine.** File holds key, port, pid (`vault.py:590` `keep_door_key`); the helper gives it only when the listeners on the dialled port are exactly that pid (`door.py` `read`); the app holds it per exact origin (`door-key.ts:58`). No key unless every listener on the port is this process on 127.0.0.1 (`plugin_api.py:246`). Tests `test_door.py:291` (W2), `:322`, `:338`; `door-key.test.ts:45`. No test of an engine bound off loopback: it would open a port to the network.
2. **Helper.** `door-key.ts:164`: `python -I`, cwd the closed folder of 223, env `SystemRoot` only (Node adds Windows' own 11 names, none of the app's), id and port on stdin, stderr dropped; `door.py` writes only into a pipe. Tests `door-key.test.ts:160`, `test_door.py:417` (W3), `:439`.
3. **Roads.** fetchJson and downloads: through `nativeGatewayHttpHeaders` (`local-gateway.ts:528`), sent. Renderer requests, plugin and voice sockets: the session hook (`main.ts:8296`), sent to the held origin, stripped everywhere else and on each redirect hop. `/api/ws`: never sent (`door-key.ts:58`). fetchPublicJson, OAuth: remote engines only, never sent. The door strips it before any route (`plugin_api.py:299`). Tests `door-key.test.ts:45`, `:57`; `test_door.py:205` (call and raw socket).
4. **The Vault's check.** Door files live in `vault/door/`, a folder of their own, swept by `vault.py:567`; not counted by `_handed`, unknown to the search (docstring, `vault.py` top). Tests `test_door.py:452` (W5: 2,000 hand-overs, 0 `NotSafe`), `:491`.
5. **Review 253.** 1: W1 held (the orchestrator) plus the loopback rule above. 2: point 1. 3: point 2. 4: point 3. 5: id random (`secrets.token_hex(8)`), id and reason stripped from answers behind the door `test_door.py:230`, a refused POST repeated does its work once `:238`, the app repeats only on the door's own sentence `door-key.test.ts:65`, `:84`. 6: point 4. 7: commit A; own salt `test_door.py:496`; plain file, no link, 4,096 bytes at most, a kind field (`door.py` `kept`). 8: reason word `unkept` `test_door.py:349`, logged by the app `door-key.test.ts:76`; a file gone is written again `test_door.py:277`. 9: in `vault.py`'s and `door.py`'s docstrings; the ledger is the orchestrator's.
6. **Row 25** of `threat-model.md`: "Not a wall while the app's screen is open to Low (brief 252)", what the key buys and what it does not; its foot row names the lines.
**Outside the named scope, flagged.** `system.py:499-590`: the helper's three Windows calls (`tcp_listeners`, `process_running`, `unprotect_for_user`), loaded by `door.py` by its exact path. Brief 168's seam test (`test_system.py`, unchanged) fails a system call in any other new file. Undo = put them back in `door.py` and add it to `LATER`, which changes that test.
**Checks, this session.** `test_door.py` (21), `test_low*` (3), the Vault's 7 files, every file naming the door or `_below_medium`, `test_system.py`, `test_api.py`, `test_paths.py`, `test_stand.py` (25 files): "1967 passed, 23 skipped in 1356.39s". On commit A alone, the Vault's 7 files and `test_system.py`: "680 passed, 14 skipped". The whole add-on (12,547 tests) was stopped by its one-hour limit at 39%, stuck in `test_history_online.py`; before that 12 failed, all `test_handed.py`'s real `cmd` and PowerShell spellings, which fail alone too ("12 failed, 668 passed"): this shell's `bash` is Windows' WSL `bash.exe`, and `handed.py` and its test are untouched here. Not run: the whole add-on to its end. `door-key.test.ts`: "11 passed (11)" (its environment check was wrong for Windows once, fixed). The 41 electron files beside the edits: "36 passed, 4 skipped", the 41st being door-key. typecheck exit 0. lint "0 errors, 431 warnings"; `main.ts`, `local-gateway.ts` 0 and 0 as at HEAD; the new files 0. `vitest --project ui src/plugins/joybot`: "2269 passed (2269)". Engine check: prints nothing. Every app edit has `JOYBOT:`.
**Second app.** Fresh data folder `C:\Users\WD\j254`, renderer 5254, debugging 9354, Electron copied unlabelled, started at High: Home reads Missions (`C:\Users\WD\brief254-pictures\home-1.png`). A message sent (`message-sent.png`: the engine's "The AI service returned an error", no key). First the engine refused every conversation over `/api/ws` (`storage_unavailable`: no model named in a fresh folder), not the door; a model name, no key, in the scratch settings fixed it. 0 door lines in every log 18:15:56-18:18:56. Closed and opened with the engine running: Home in 10 s, same key file (`home-reopened.png`). From Low: 403 with no key and with the real key, no id; a hidden caller 200 only with the key; a readable one 200 as today. The key in 0 of 4,140 files (logs, app storage with its crash folder, outputs). Seen once, cause not proven: `GET /api/model/info` timed out (5 s) just after the reopen while the first turn ran. Approvals 0 before my engine was stopped; every PID I started stopped.
**Two questions.** Today: yes, Joyfillia works with the app above Medium. Next change: easier: the verdict stays in `_below_medium`, the level in `low.caller_level` (unchanged), the keeping in `vault.py`, the reading in `door-key.ts`; the seam holds the Windows calls.
**Not done.** Words for an old engine ("restart the engine"): words on a screen, a design. W6's engine restarted with Home open, and an engine with today's add-on, on the real app. Downloads carry the key but are not repeated after a refusal; a socket refused before a key is held does not read one. `door-key.ts` was drafted before its tests. The tests do not prove the renderer cannot be made to ask for the app (brief 252).

**Send-back 1 (review 266), 27 November, Opus 5.5 high: `5ac9028be9e` and the next commit (row 25, this). Not pushed to `main`.**
- **Finding 1.** Point 3 above was wrong for sockets until now. `door-key.ts` holds the key per loopback host and port (`engineOf`), so `ws://` voice and plugin sockets to the held engine carry it; `/api/ws` never, judged on the decoded path (`mainSocket`: percent-decoded, doubled or backward slashes, dot segments, any case; undecodable counts). Tests `door-key.test.ts`: 16 spellings of the main socket, over `http` and `ws`; the hook on a voice socket. `main.ts` comment corrected.
- **Finding 2.** `_judge` asks `system.is_windows()` (`plugin_api.py:215`); no test sets the real `os.name` (the router test uses the seam). `door.py` checks for its pipe before the system. `LC_CTYPE` allowed in the helper test. `test_door_anywhere.py`, 30 cases on any system, the real door and helper with Windows' answers faked at the seam: Low refused with every key; unreadable caller only with the key; readable as today; sockets; ids stripped; no key off 127.0.0.1 or beside another listener; the port; the Vault's refusal and its minute; a gone file; off Windows; the router; the helper's `listener`, `port`, `id`, `gone`, kind, shape, size, link and reparse checks; W3 and the pipe as programs. Windows only, no twin: a level read from a real token, Low refused the door's folder, data protection and its salts, the real listener table and W2's stand-in, W5's race, the clean stop and the sweep.
- **Finding 4.** Each line taken out, a test fails (run): `door-key.ts` stderr and `mainSocket`; `main.ts` repeat, `doorId`, hook, helper's folder; `local-gateway.ts` header (`door-key.test.ts`, the wiring read from the two files); `plugin_api.py` host, listeners, port; `door.py` listener, table error, kind, plain file, size, reparse (`test_door_anywhere.py`); `test_door.py` adds a dead engine's file with another program on its port: `listener`.
- **Findings 3 and 5.** Row 25: refused with the key only if the engine can read the Low program; one that cannot be read is judged as the app is, the key's secrecy its whole wall; a listener at another address fails closed and turns the app above Medium off.
- **Checks, this session, Git's bash first:** the 25 files with `test_door_anywhere.py` and `test_handed.py`: "2678 passed, 23 skipped in 1434.25s". `door-key` and its 40 neighbours: "37 passed, 4 skipped (41)", "569 passed". typecheck exit 0; lint "0 errors, 431 warnings", 0 in the four files; `--project ui src/plugins/joybot`: "2269 passed (2269)"; engine check prints nothing.
- **Stays for your Windows run and the real app:** W1 (a self-shut Low program with the real key: 200 expected, as row 25 now says); W2 (real binds on `[::1]` and `0.0.0.0`); W4 dictation and a plugin's live screen above Medium (not run: no real app this round); W5 an installed build; W6 the whole suite; the twins off Windows (written for it, run here on Windows only).

**Send-back 2 (review 271), 27 November, Opus 5.5 high: the next commit. Not pushed to `main`.**
- **1.** A key held for `127.0.0.1:P` gives none to `http://[::1]:P` or `ws://[::1]:P` (and the reverse), `localhost`, `127.0.0.2`, `[::ffff:127.0.0.1]`; a refusal from an address that is not loopback, called local, reads nothing. The port alone (`door-key.ts:66`) and no host check (`:62`): each fails a test.
- **2.** The hook's work is `sendWithDoorHeader` (`door-key.ts`); `main.ts` hands it the dials' headers and `applyRemoteRequestHeaders`. A test runs it with those two: the key reaches calls and the voice, terminal, console, display and a native plugin socket, never `/api/ws`. The line that hands the headers on, the headers the dial is given, and each part `main.ts` passes, taken out one by one: each fails a test. `main.ts`'s own call is still read as text (it runs only inside Electron).
- **3.** `mainSocket` judges the path as written and at each of four decodings, done as the engine does (runs of `%XX` as UTF-8, a bad byte to U+FFFD, never failing). `50%25%20off`, `100%25`, `%2525`, `caf%C3%A9`, `a%2Fb` carry the key; every spelling of finding 1 stays refused, with `%252577s`, `/api/%77s/%E0` and `/api/%E0/../ws` added. One case changed sides by the rule as written: `/api/%E0%A4%A` is the main socket at no depth and now carries the key.
- **4, 5.** The `main.ts` comment names every socket but the main one. Row 25: no key only when the stand-in listens first; after that, a running app holding the key goes on and a new one is refused by the helper; above Medium a window a Low program drives reaches those sockets too (brief 252).
- **6.** The stand-in demands the null device: on Windows a character device (NUL; a pipe or a file is not), elsewhere the same file as `os.devnull`. Here `inherit` and `pipe` each fail it (run). Off Windows not run, no such system here (W8); there it would pass only where the test runner's own error output is the null device.
- **Checks, this session, Git's bash first:** `door-key.test.ts` "19 passed (19)"; it and its 41 neighbours "39 passed | 3 skipped (42)", "631 passed | 31 skipped (662)"; `test_door.py` and `test_door_anywhere.py` "52 passed"; typecheck exit 0; lint "0 errors, 431 warnings", none in the three files; the engine check prints nothing. The whole electron project: 25 files fail, none of them this job's; the three that name a changed file fail the same with and without it (run).
- **Stays for your run:** W1, W2, W5 to W9 of review 271, W8 now with item 6 off Windows; the add-on is unchanged since `f98a1e33db6`.

## Verification

27 November 2026, by the orchestrator. **Merged to `main`**; `VERSION` 154 and its pin. Two send-backs; three reviews by another model (266 pass with should-fix; 271 pass with should-fix; 273 pass with one test line, which I added and saw fail against the reviewer's change, then pass). `system.py` outside the named scope: accepted by ruling. Run by me on Windows on the merged result: the door, Low, Vault, system, api, paths, stand, tool-lines, chief and access files 1,669 passed, 19 skipped; ruff clean; the app's door-key, gateway, hardening, fs-ipc, external-open and terminal tests 189 passed, 26 skipped; types pass; lint 0 errors, 431 warnings; screens 2,269; the main-process project fails the same 41 tests as `main`; the engine check prints nothing. `test_handed.py` alone 680 passed and `test_history_online.py` alone 133 passed (the builder's 12 failures and its hang did not repeat). **On the real app:** the second app started above Medium (its level read back: High) on the merged build: Home reads its Workspaces and Missions; 0 refusals in its log. This morning the same start was dead. **Not run:** a message sent and a voice or plugin socket above Medium (the builder sent one message on its own second app); W1 (a program at Low that shuts its own process, holding the real key), W2 (binds on other addresses), W5 (an installed build), W7 to W10; the whole add-on suite. Known and recorded: the one line in `main.ts` that wires the hook is checked as text only.
