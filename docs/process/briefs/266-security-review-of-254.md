# 266: security review of brief 254 (the door key, kept in the Vault's folder)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3. **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, cloud (the builder was Opus 5.5)
- **Base:** `room/254-the-door-key-kept-in-the-vault-the-b-kdh6` (head `b5cf98c83d3`)

## Goal

Brief 254 (`docs/process/briefs/254-the-door-key-kept-in-the-vault-the-build.md`, with its Report) built the plan of brief 250 with the changes of review 253 (both on `main`, in `docs/process/briefs/`): an app started above Medium proves itself to the add-on's door with a key the engine makes, keeps in the Vault's folder and ties to its own port and process; the app reads it through a helper. Find how a program at Low gets the key, gets past the door without it, or makes the app send it somewhere else; and what the change breaks.

## Do

1. Read `git diff main...HEAD`: `door.py`, `vault.py`, `system.py`, `dashboard/plugin_api.py`, `apps/desktop/electron/door-key.ts`, `local-gateway.ts`, `main.ts`, the tests.
2. **Each of review 253's changes (1 to 9): made as asked?** Take the line that makes each out in a scratch copy: does a test fail? Name every one that fails no test.
3. **The key's road.** Where is it in memory, on disk, on the wire, in a log, in an error, in a crash file? Every place the app sends the header: can a redirect, a second origin on the same port, a `Host` of the attacker's, a proxy setting, the renderer's own `fetch` with a header of that name, a plugin's page, or a webview make it go elsewhere or read it back? Is it compared in constant time? Can a caller learn it by asking many times (a rate limit, the id)?
4. **The tie to the engine.** The port and process check: a process that dies and whose number is reused; a second listener on the same port (IPv6 loopback, a wildcard address, address reuse); a stale door file from an engine that crashed; two engines; the helper asked for a port it was not started for. Fail closed everywhere?
5. **The helper.** `python -I`, its folder, its environment (the builder found Node passes 11 of Windows's own variables: which, and can a program at Low set any of them for the app? `PATH`, `PATHEXT`, `TEMP`, `PYTHON*`); what a planted file beside it or in its folder does; what it prints on every error.
6. **`system.py`.** The builder put the helper's three Windows calls there (outside its brief's named scope, because brief 168's seam test fails a system call in any other new file) and `door.py` loads it by its exact path. Is loading by path safe (who can write that path; what else of `system.py` runs on import)? Is this the right owner?
7. **The Vault.** The `_ready` move (commit `d112100aaa6`): behaviour unchanged? Door files in `vault/door/`: can they be confused with a secret, swept wrongly, or used to make the Vault's own check answer `LEFT_OPEN` or `NotSafe` for the Owner?
8. Tests: any existing test changed, skipped or deleted (two new `skipIf(!PYTHON)` and one `windows_only` mark: is any proof of a refusal behind a skip with no twin that runs)? `VERSION` is 152 and the pin in `joybot-engine/tests/test_tool_lines.py` was not moved: say so, the orchestrator moves it at the merge.
9. Run what runs off Windows: `python -m pytest joybot-engine/tests/test_door.py joybot-engine/tests/test_system.py joybot-engine/tests/test_api.py -q -p no:cacheprovider` and the Vault's files; from `apps/desktop`, `pnpm exec vitest run --project electron electron/door-key`; ruff.

## Known and not to be reported again

The renderer hole (a program at Low can drive the app's window, which holds the road to the key: known issues, briefs 252, 259, 261); what the builder lists under "Not done".

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, block); findings ranked, each with file and line, how sure, and the run or reading that shows it; the list of review 253's changes with made / not made / fails no test; what only Windows or the real app can show, as numbered steps; the commands' last lines. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

27 November 2026, by the reviewer (Fable 5.2, high), on Linux. Read: the whole of `git diff main...HEAD` (13 files, 4 commits). Run here: the commands at the foot; in a scratch copy, 15 one-line removals in `door-key.ts` and the door's wiring taken out of `main.ts`; the door's verdict with Windows' answers faked (a scratch script, outside the repository). **Nothing was run on Windows**: each such point is a numbered step. No code changed. No instruction was found inside the code or tests. The diff holds no key, no dependency change, no debug code; no existing test was changed, skipped or deleted.

**Verdict: pass with should-fix.** I found no road by which a program at Low gets the key, is handed it, or makes the app send it elsewhere; the tie to the engine, the helper and the Vault's part hold, by reading. What fails: one road the Report says carries the key does not; two new tests fail off Windows; parts of review 253's changes are held by no test; the record promises more than the door gives.

**Findings, most serious first**
1. **Sockets never carry the key (should fix; certain, run).** `door-key.ts:60` finds the key by the address's origin, held as `http://…` (`:134`); a socket's address is `ws://…`, another origin (run in Node). The branch's own test asserts a voice socket gets none (`door-key.test.ts:49`). The Report (point 3) and the comment at `main.ts:8294` say plugin and voice sockets carry it. Only `/api/ws` is served in front of the door (`gateway/run_api.py:443`), so above Medium the voice sockets (`/api/audio/…`) and every plugin socket are still closed by the door, and "Not done" does not say so. Fails requirement 3 ("say which, per road, with a test"). When it is fixed: `door-key.ts:62` matches `/api/ws` as written, and the engine's server decodes the path first, so `/api/%77s` would carry the key to the main socket, unstripped: match the decoded path.
2. **Two new tests fail off Windows (should fix; certain, run).** `test_door.py:364` sets the real `os.name` (`api.os` is the `os` module): on Python 3.14 the test fails inside `pathlib`; on 3.11 it stops pytest itself and the files after it never report. The pattern to keep is `test_low_api.py:96-100` (the Windows mark, `caller_level` faked). `door-key.test.ts:171` fails wherever Python runs off Windows: Python adds `LC_CTYPE` to its own environment. So off Windows no proof of a refusal at the door runs: 19 of 21 are behind the Windows mark with no twin, and the twin fails.
3. **The record promises more than the door gives (should fix; likely, W1).** "Refused at the door even with the key" (254's Goal; row 25 of the threat model; `test_door.py:169`) holds only for a Low program that lets itself be read. One can hide: shut its own process as `door_roles.py:31-46` does, or let the process that opened the connection end (`low.py:626`, "a program gone"). It is then judged as the app is (`plugin_api.py:229`): told the id, let in with the key. For it the key's secrecy is the whole wall. It can also make the engine make its key, and the Vault's folder, when and on the port it chooses (`plugin_api.py:264-284`, `vault.py:600`). No leak found; row 25 must say it.
4. **Parts of review 253's changes fail no test (should fix; certain: run for the app, reading for the add-on).** The list below; W3.
5. **A Low program can turn the app above Medium off (note; likely, W2).** Listening on the engine's port number at another address (`[::1]`, or every address) makes the engine keep no key (`plugin_api.py:254`) and the helper answer `listener` (`door.py:138`). It fails closed and nothing is worse than before this job. Each refused call starts the helper again with no wait (`door-key.ts:112`) and writes a log line.
6. **Notes.** (a) A key the app holds is never dropped (`door-key.ts:31`): after its engine is gone the app goes on sending the dead key to the old port. It opens nothing; drop it when the engine changes. (b) Two things are now called "the door key": this one and the Plugin box's (`plugin_door.py:53`; row 24 means that one). (c) A hidden caller's first refusal does the folder check, the labelling, the protection and a disk flush on the engine's event loop (`plugin_api.py:318`), again every 60 seconds while no key is kept. (d) An installed app starts the helper through `payload.shim` (`main.ts:4880`), not a Python by its path; the builder's run was a development app: W5.

**Review 253's changes** ("run" = a test fails here when the line is taken out; "W" = a Windows-only test would, by reading)
1. Made. No key off loopback or beside another listener (`plugin_api.py:251`, `:254`): **fails no test**, either line.
2. Made. The port in the file (`door.py:132`): W (`test_door.py:307`, `:330`). The listener is that process (`door.py:135-139`): **fails no test**; no test ever expects `listener`. The door's own port check (`plugin_api.py:206`): **fails no test** (it held in the faked run). The exact address in the app: run.
3. Made. `-I`, the folder, the environment, nothing on the command line: run (with that test's Linux fault put right in the scratch copy). Error output dropped (`door-key.ts:179`): **fails no test**. Which folder and Python `main.ts:11267-11271` hands it: **fails no test**.
4. Made for calls; **not made for sockets** (finding 1). `/api/ws` and the redirect: run. The hook and the repeat in `main.ts` (`:8296`, `:5255`): **fail no test** (taken out, the electron project fails the same 11 as with them in).
5. Made. Id and reason stripped from answers: W (`:230`), and the faked run. The door's sentence, the id's shape: run. A random id: read.
6. Made (`vault/door/`): W (`:452`, by the chance of a race). `:491` would pass with the files in the Vault's own folder.
7. Made. `_ready` moved unchanged (read; the Vault's files pass). Own salt: W (`:496`). The kind field, a plain file, no link, the size (`door.py:106`, `:114`): **fail no test**. The id whole: W (`:331`).
8. Made, but for the words for an old engine (under "Not done"). W (`:349`, `:277`); the log: run.
9. Made in the docstrings; the ledger is the orchestrator's. Row 25 overstates (finding 3).

**The other questions.** *The key's road:* the engine's memory, the protected file, the helper's pipe, the main process's memory, a header on loopback. In no log (read; run for the reason words), no error, no crash file (the crash reporter starts only in the Linux plan, `main.ts:1398`). The main process follows no redirect (`main.ts:5321`, `gateway-download-transport.ts:41`); the hook strips each hop. `localhost`, another port and a header the renderer sets get nothing (run). No proxy is set on the app's own session. Compared with `hmac.compare_digest`, one copy only (`plugin_api.py:209`); 256 random bits need no rate limit; the id says nothing. *The tie:* a reused process number keeps a dead engine's file and can be handed only that dead key; a stale file, two engines, a wrong port, a table that cannot be read: refused (read). *The helper:* run here with modules planted beside it, in its folder and on `PYTHONPATH`: none ran with `-I`. The 11 names are `HOMEDRIVE HOMEPATH LOGONSERVER PATH SYSTEMDRIVE SYSTEMROOT TEMP USERDOMAIN USERNAME USERPROFILE WINDIR`, copied from the app's own environment, which a program at Low cannot write (read, not run); `-I` ignores `PYTHON*`. It prints one word on every error, and nothing to a console or a file. *`system.py`:* loading by path is as safe as `door.py` itself (the same folder, written from Medium only); on import it runs standard imports alone (run). The right owner. *The Vault:* its check lists only the top of its folder (`low.py:425`), where `door/` stays; nothing sweeps or counts the folder. Where the folder cannot be shut, a hidden caller now leaves it made and open, so a hand-over says `LEFT_OPEN` and not "not in the Vault" (`vault.py:1390`): only where the Vault cannot work anyway.
`VERSION` is 152; the pin at `test_tool_lines.py:1097` still says 151 and fails (run): the orchestrator moves it at the merge.

**For Windows and the real app**
- W1. At Low: a program that shuts its own process (as `door_roles.hide`) calls with no key, then with the real key handed to it. Expected today: 403 naming the id, then 200. Then write row 25.
- W2. Engine on `127.0.0.1:P`. At Low: listen on `[::1]:P`, then on `0.0.0.0:P`. Is the bind allowed; does a call of the app ever reach it (expected: never); does the helper answer `listener`.
- W3. Take out, one at a time, `door.py:135-139`, `plugin_api.py:251` and `:254`, `door.py:106` and the kind check at `:114`; run `test_door.py`. Expected: all pass, so each needs a test (a killed engine's file with a stand-in on its port must answer `listener`).
- W4. The app above Medium: start dictation and a plugin's live screen. Expected today: both fail (finding 1).
- W5. An installed build above Medium: Home loads; the helper's process is at Medium and its command line shows `-I`.
- W6. The whole add-on on Windows to its end (the builder's run stopped at 39%).

**Commands, last lines** (Python 3.14 from the lock file, Node 26, both outside the repository)
- The brief's pytest line: "1 failed, 216 passed, 26 skipped" (`test_door.py::test_the_router_alone_names_no_id_and_makes_no_key`); on Python 3.11: "13 skipped", then INTERNALERROR. The Vault's 7 files and `test_low*`: "427 passed, 279 skipped". `test_tool_lines.py`: "1 failed, 513 passed, 9 skipped" (the pin). ruff on the six Python files: "All checks passed!"
- `pnpm exec vitest run --project electron electron/door-key`: "1 failed | 10 passed (11)". The whole electron project in the scratch copy, that test's fault put right: "11 failed | 4458 passed | 49 skipped", in 9 files the diff does not touch (the scratch copy is no git repository, no install scripts ran); not compared with `main`.

## Verification

27 November 2026, by the orchestrator. Taken as written: **pass with should-fix**; none of it repeated by me yet. Findings 1 to 4 went back to 254's builder (its first send-back), finding 5 as a sentence in the threat model. W1 to W6 of this report: not run. Only this file is on `main`.
