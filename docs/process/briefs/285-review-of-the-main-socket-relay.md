# 285: security review of the main socket's relay (275, slices 0 and 1)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of who holds the engine's connection
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** the diff `main...origin/room/275-the-main-socket-measure-and-approach-kfw2` (head `616691a0ae9` or later)
- **Approach first:** no

## Goal

The window used to get a ticket and dial the engine's main socket itself, so anything that runs in the window could send any command at the app's level. Slice 0 wrote the list of what Joyfillia's window may send (`socket-door.ts`, a record only). Slice 1 moved the connection to the main process: the window gets a relay address with no ticket and a message port, and main carries the frames. Nothing is refused yet; slice 2 will refuse by the list. Say whether slice 1 does what it says, whether it opened anything, and what slice 2 must not get wrong.

## Read first

- `docs/process/briefs/275-the-main-socket.md`: the Approach, the Report (slices 0 and 1), the Verification
- `docs/engineering/the-main-socket-methods.md`
- The diff: `apps/desktop/electron/socket-relay.ts`, `main.ts` (the relay's handlers, `hermes:gateway:audio-ws-url`), `preload.ts`, `local-gateway.ts`, `socket-door.ts`, `apps/desktop/src/api/gateway-relay-socket.ts`, `canonical-protocol.ts`, and their tests

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests, the workflow or other documents.

## Constraints

Look for, by name:

1. **The ticket.** Is there any way left for code in the window (the page, a plugin's frame, a frame inside a frame, a web page shown in the app) to get a ticket that opens `/api/ws`, or to dial it with something else it holds? The voice address still hands a ticket until slice 3: can that ticket, or that handler with another path, spelling or encoding, open anything but a voice stream?
2. **Whose relay.** `reserve` ties an id to a `webContentsId`; `open` checks it. Can another window, a frame, a webview or a page after a navigation open or reuse a relay it did not reserve? Is the id single-use, does it expire, is it guessable, is it compared whole?
3. **The port.** The preload posts the port to the page with `window.postMessage(..., '*', ports)`. Who can receive it: a frame, an extension, a page navigated in between? The page's side checks `event.source` and the id: is that enough, and what does a hostile script already in the page gain that it did not have before (say plainly: before, it had the ticket)?
4. **Life and death.** Window closed, reloaded, crashed, navigated; engine restarted; the relay's socket closing first. Does every case close both ends, and can a closed window's relay keep sending? Are ports, sockets or reservations left behind (count them in the tests if you can)?
5. **What main carries.** Text and bytes: sizes, a flood, a frame that is not text or bytes, backpressure. Can the window make main use unbounded memory or block? Does main ever parse a frame in slice 1, and if so, safely?
6. **Where slice 2's check will sit** (`fromWindow`, before `send`): can anything reach the engine's socket without passing that place (a second path, binary frames, a frame split or batched, the first frame before the check is set)? Does `socket-door.ts`'s list match what the real callers send: pick ten lines at random and check each against its caller.
7. **Logs.** Does the relay or the record log a ticket, a frame's contents, a path under the data folder or anything personal?
8. **The tests.** Does each new test fail when the thing it guards is removed (try three by hand)? Was any existing test weakened, skipped or deleted? A dependency, a secret, debug code?

## Threat note (tier 3 only)

Wrong one way, the app does not connect and nothing works. Wrong the other way, the move changes nothing: a script in the window still commands the engine at the app's level, now through main, and slice 2's list is checked in a place a frame can go round.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 45 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; a short list "slice 2 must" of what the next slice has to hold; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the diff is not what this brief describes

## Report

## Verification
