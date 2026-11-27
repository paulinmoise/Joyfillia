# 273: third look at brief 254 (the door key): the diff of its last send-back

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3. **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, cloud (the builder was Opus 5.5)
- **Base:** `room/254-the-door-key-kept-in-the-vault-the-b-kdh6` (head `95700292649`)

## Goal

Review 271 (`docs/process/briefs/271-second-security-review-of-254.md` on `main`, Report) passed brief 254 with small should-fix points. The builder's answer is `git diff f98a1e33db6..HEAD`. Two of its choices changed code that was already reviewed; look at exactly those.

## Do

1. **The hook moved.** Its work went from `main.ts` into `sendWithDoorHeader` in `door-key.ts`; `main.ts` passes the dials' headers and `applyRemoteRequestHeaders`. Is the behaviour the same as before the move for every request the session sees (the app's own page, a plugin's page, a preview, a redirect hop, a request to another origin, a socket upgrade)? Is the key still stripped everywhere it was stripped? Can a request the window makes with a header of that name of its own keep its value or learn the real one? The one line in `main.ts` is checked as text only: say what breaks silently if it is wrong.
2. **Percent signs.** The key is kept back only when the path is the main socket's as written or at any of four rounds of decoding, "decoding the engine's way". Compare with how the engine's server really decides a path is `/api/ws` (find it in the code: the router, any middleware that rewrites or normalises the path, the WebSocket route's match). Find a path the engine takes for the main socket that the app's check does not: invalid UTF-8 (the builder moved `/api/%E0%A4%A` to "gets the key"), `+`, a matrix parameter, a trailing slash the router redirects or strips, a mounted sub-application, `root_path`, a five-times encoded path, an absolute-form request target, `//host/api/ws`. For each: the run that shows which side it lands on. If one carries the key to the main socket, that blocks.
3. The new tests of points 1, 2 and 6 of the send-back: take the fixing line out: does each fail?
4. Anything else in the diff: scope, an existing test changed, a skip, a secret.
5. Run: from `apps/desktop` `pnpm exec vitest run --project electron electron/door-key electron/local-gateway`; `python -m pytest joybot-engine/tests/test_door.py joybot-engine/tests/test_door_anywhere.py -q -p no:cacheprovider`.

## Done when

"Report" below holds, in 20 lines at most: a verdict (pass, pass with should-fix, block); findings with file, line, how sure and the run; the commands' last lines; which model your environment names. Push this file on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time

## Report

(The worker writes this.)

## Verification