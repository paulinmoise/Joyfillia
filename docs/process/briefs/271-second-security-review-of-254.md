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

(The worker writes this.)

## Verification