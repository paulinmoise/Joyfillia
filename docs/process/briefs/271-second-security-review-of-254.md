# 271: second security review of brief 254 (the door key), after its send-back

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3. **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, cloud (the builder was Opus 5.5)
- **Base:** `room/254-the-door-key-kept-in-the-vault-the-b-kdh6` (head `f98a1e33db6`)

## Goal

Review 266 (`docs/process/briefs/266-security-review-of-254.md` on `main`, Report) passed brief 254 with should-fix findings 1 to 5. They went back to the builder; the answer is the commits after `b5cf98c83d3` on this branch (brief 254's Report, its last part). Say whether each is closed and whether the fixes opened anything.

## Do

1. `git diff b5cf98c83d3..HEAD`.
2. **Finding 1, sockets.** The voice and plugin sockets to the held engine now carry the key; `/api/ws` never does. Try to make the key go to `/api/ws` or to anything that is not the held engine: every path spelling (percent-encoding once and twice, mixed case, doubled and back slashes, dot segments, a trailing dot or slash, a semicolon parameter, a query that looks like a path, a fragment, an overlong UTF-8 form, a null byte), a host that is the same port on another loopback name (`localhost`, `[::1]`, `127.1`, `0.0.0.0`), `wss:`, a redirect or an upgrade answered by a stand-in. Does the engine's own router read the path the same way the app's check does (compare with how the server matches `/api/ws`)? Which sockets carry it now: list them, and what a plugin's page that opens a socket of its own gets.
3. **Finding 2, tests off Windows.** Run `test_door.py`, `test_door_anywhere.py` and `door-key.test.ts` on your system: do they pass, and does each refusal at the door have a proof that runs here? Is anything faked at the seam so widely that the test proves nothing (name each)?
4. **Finding 4.** The builder says each named line taken out fails a test (7 on the app's side, 9 in the add-on). Repeat it for every line review 266 named.
5. **Findings 3 and 5.** Row 25 of `docs/engineering/threat-model.md`: is what it now says true and complete?
6. Anything else changed since `b5cf98c83d3`: scope, existing tests, a skip, a secret, debug code.
7. Run: the three test files above, the Vault's files, `test_system.py`, `test_api.py`; from `apps/desktop` `pnpm exec vitest run --project electron electron/door-key electron/local-gateway`; ruff.

## Known and not to be reported again

What review 266 settled; the renderer hole; the `VERSION` pin (the orchestrator moves it at the merge; `main` is at 153 now, this branch says 152).

## Done when

"Report" below holds, in 25 lines at most: a verdict; findings with file, line, how sure and the run that shows it; numbered steps for Windows and the real app; the commands' last lines. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

27 November 2026, by the reviewer (Fable 5.2, high), on Linux. Read: the whole of `git diff b5cf98c83d3..HEAD` (9 files, 2 commits) and the engine's server beside it. Run here: the commands at the foot; in a scratch copy outside the repository, 69 changes of one line or one check (34 in the add-on, 35 in the app); the app's real check beside a real uvicorn server carrying the engine's own test for the main socket. **Nothing was run on Windows or on the real app**: each such point is a numbered step. No code changed. No instruction was found in the code or tests. The diff holds no key, no dependency change and no debug code; the engine's folders are untouched; no test was deleted or skipped (one new `pytest.skip`, `test_door_anywhere.py:343`, where the account may not make a link; one test's allowed environment grew by `LC_CTYPE`, which Python sets for itself).

**Verdict: pass with should-fix.** Findings 1, 2, 3 and 5 are closed. Finding 4 is closed for every line review 266 named; two lines the fix itself rests on are held by no test (1 and 2 below). I found no spelling, host or redirect that sends the key to `/api/ws` or away from the held engine. The fix opened one thing, and it fails closed (3 below).

**The findings of 266**
- **1, sockets: closed (certain, run).** The app's check is stricter than the engine's. The engine takes the main socket only when the path, decoded once, is exactly `/api/ws` on a socket (`gateway/run_api.py:399`, `:443`); nothing there folds case, slashes or dots. The probe sent 1,622 real requests: every spelling in step 2 and all 729 ways to percent-encode `/api/ws`, over `http` and `ws`, as Node writes them and as written. The server took 751 for the main socket; none carried the key. Hosts: `localhost`, `[::1]`, `0.0.0.0`, `[::ffff:127.0.0.1]`, `wss:`, `https:`, another port, no port, the address before an `@`: nothing. `127.1`, `0x7f.0.0.1`, `2130706433` and `127.0.0.1.` are 127.0.0.1 itself and connect there. A redirect's next hop is stripped (`door-key.test.ts:83`, the hook's function; not Chromium itself); the main process follows none (read). **What carries it now:** every socket from the app's own window to the held engine but the main one, not only voice and plugin: `/api/audio/*`, `/api/plugins/*`, and also `/api/pty`, `/api/host-terminal`, `/api/console`, `/api/events`, `/api/pub`, `/api/display/ws`, the relay's. The comment at `main.ts:8294` names two. A page plugin's own socket passes the door as it does at Medium and never sees the key. A Plugin's box page and a preview page have partitions of their own with no hook (`main.ts:8285`): closed, as before.
- **2, tests off Windows: closed (certain, run).** The three files pass here; no test sets the real `os.name`. Every refusal of this job has a proof that runs here. Two older lines of brief 031 have none (`plugin_api.py:218`, `:225`: turned round, four test files still pass). Faked, and what it costs: `vault.keep_door_key` whole (`test_door_anywhere.py:67`) and `door.unprotect` (`:271`), so "what the engine writes is what the helper reads" still runs on Windows only; `lstat` forged for the link and reparse cases, with a real link beside it. None empties a test. One test reads only text: 2 below.
- **4, each line fails a test: closed for the lines named (certain, run).** The builder's 7 and 9, each taken out: a test fails, 16 of 16. So do 266's others: the port in the file, ids stripped from answers, the key shown once, Low with the right key, the id told only to a hidden caller.
- **3 and 5, row 25: true by reading (W1 and W2 still not run), short of two things.** "Makes the engine keep no key" holds only when the stand-in listens before the key is made. After that the engine keeps it and an app that holds it goes on; a newly started app is refused by the helper (`door.py:138`). And the row does not say that what the screen can be made to reach above Medium now includes the sockets, the terminal's among them.

**New, most serious first**
1. **No test holds the key off `[::1]` on the same port (should fix; certain, run).** `door-key.ts:65` made to return the port alone, or `:61` without its host check: 15 of 15 pass. That is the stand-in's address in 266's finding 5. The code is right today (probe). Add: held for `127.0.0.1:P`, `http://[::1]:P` and `ws://[::1]:P` get nothing; a refusal from a host that is not loopback, with `local` true, holds nothing.
2. **The line that hands the hook's headers on fails no test (should fix; certain, run).** `main.ts:8307` with `callback` alone: 15 pass. `applyRemoteRequestHeaders` answers `{}` for a local engine (`remote-ws-headers.ts:191`), so without that line no call or socket of the screen carries the key. The test at `door-key.test.ts:241` matches the source's text up to `door ?`: it proves the words are there, not that the hook works. Only W7 would notice.
3. **A name with a percent sign in a path gets no key (note; certain for the header, likely for the app, W9).** `mainSocket` decodes up to four times and counts what will not decode as the main socket (`door-key.ts:73-84`): `/api/mcp/servers/50%25%20off` carries none, so above Medium that call is refused. Names go in paths at `/api/mcp/servers/`, `/api/webhooks/`, `/api/profiles/` and Joyfillia's `/apps/<entry>`. The engine decodes once; once is enough here.
4. **Notes (run).** (a) The helper's error output set to `inherit` passes here: Node's pipes are sockets on Linux, so the stand-in's "not a pipe, not a file" is true of anything; `pipe` is caught only by a 15 second stall. (b) Fail no test: `mainSocket`'s back slash, dot segments after decoding, trailing slash and second slash fold (`:86-95`, each beyond what the engine matches); `DOOR_ID` at `:161`; the answer's length (`:233`); the log word's shape (`:242`). In the add-on, off Windows: an id or a key with a good head and a tail (`door.py:77`, `:115`, `match` for `fullmatch`; Windows' test has the id), the data folder's shape (`door.py:162`).

**For Windows and the real app**
- W1, W2, W5 and W6 of review 266, as written there: still open.
- W7. The app above Medium: dictate, open a plugin's live screen (the board) and a terminal. Expected: all work. In the network log the `/api/ws` upgrade has no `X-Joyfillia-Door`; the voice socket has one.
- W8. The three test files on Windows; then `door-key.ts:224` with `inherit` in a scratch copy. Expected: that one fails there.
- W9. Above Medium, add a connector or a server named `50% off` and open it. Expected today: refused (3).

**Commands, last lines** (Python 3.14.7 from the lock file, Node 26.13.1, pnpm 12.23.0, all outside the repository; not run on Python 3.11)
- `test_door.py test_door_anywhere.py`: "32 passed, 20 skipped in 2.07s". With the Vault's 7 files, `test_system.py` and `test_api.py`: "621 passed, 252 skipped in 69.44s". ruff on the six Python files: "All checks passed!". The engine check prints nothing.
- `pnpm exec vitest run --project electron electron/door-key electron/local-gateway`: "Test Files  12 passed | 1 skipped (13)", "Tests  71 passed | 1 skipped (72)" (the skip is `local-gateway-python-native.test.ts`, not this job's); `door-key.test.ts` alone: "15 passed (15)".

## Verification

27 November 2026, by the orchestrator. Taken as written: **pass with should-fix**; none of it repeated by me. The two missing tests, the percent-sign path, the comment and row 25 went back to 254's builder (its second and last send-back). W1, W2, W5 to W9: not run. Only this file is on `main`.
