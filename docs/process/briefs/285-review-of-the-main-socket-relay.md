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

**Review 285, 29 November 2026, Sonnet 5.5, diff `main...616691a0ae`. Verdict: pass with should-fix.** Slice 1 does what it says: main holds the main socket's ticket, the window gets an address without one, nothing is refused, and I found no way for the window to reach `/api/ws` except the voice ticket (finding 1). Finding 1 means slice 2 alone closes nothing against a driver that can open a loopback socket.

1. **Should-fix, likely: the voice ticket is a full `/api/ws` ticket for any dialer without an Origin header.** `main.ts:14977` hands the window `...speak-stream?native_dial=N&ticket=<T>` (`local-gateway.ts:363`); T is minted `interactive`, scope `host` (the main socket's own kind). Main binds the path only for a dial from the window (`local-gateway.ts:376`). The engine binds it only on the voice path (`native_http.py:260`). `/api/ws` redeems by purpose alone (`run_api.py:493`; run on `TicketStore` alone: the same T gives the six rights, scope `host`). A program that reads T out of the window (a driven window can) and dials `/api/ws` from its own loopback socket, without Origin, gets all 142 methods outside main and outside slice 2's list. The window's own dial carries an Origin and goes to the web app instead (`run_api.py:473`, read, not run). Fix: slice 3 (voice through the relay) before slice 2 is called a close; until then say plainly that it closes only a script that stays inside the window.
2. **Should-fix, certain (run): main's memory is unbounded after the engine answers.** `socket-relay.ts:216-219` sends with no size or `bufferedAmount` check; the 16 MiB cap covers only frames queued before open (`:222-229`). With an engine that stops reading, 400 x 1 MiB frames raised main's RSS from 78 to 478 MiB and the relay never closed. Before, this memory was the window's; now it is the privileged process's. Fix: refuse a frame over 8 MiB (the engine's own limit) and close when `bufferedAmount` passes a cap. Also no cap on live relays per window (`open` has no count; each holds an engine connection).
3. **Should-fix, certain (run): a close with a non-ASCII reason leaves the engine socket open.** `socket-relay.ts:61` cuts the reason at 120 characters, but a close frame takes 123 bytes; `socket.close()` throws and `:178-183` swallows it. `reason: 'é'.repeat(62)` (124 bytes): port closed, engine socket still open (two of two such closes left sockets; ASCII 120 closed). A script can park engine sockets with nobody reading. Fix: cut the reason by bytes (`Buffer.byteLength` <= 123) and close the socket outside the same try as the port.
4. **Note, likely: reload, crash and navigation depend on the port's `close` event, which only a real window shows** (`main.ts:14938-14970`). Only `destroyed` calls `closeFor`; the tests simulate `gone()`. Not run: Electron. Listed in "could not check".
5. **Note, certain (read): the door's callers drift.** Of ten lines picked at random (seed 285), six point at the sender. Four do not: `profiles.list` -> `engine.ts:1` (a comment), `session.create` -> `client.ts:74` (a strip table), `session.info` -> `canonical-protocol.ts:628` (an event type), `complete.path` -> `completion-route.ts:9` (a doc comment). All four have a real caller elsewhere (`user-message.tsx:151`, `canonical-chat.ts:390`, `use-at-completions.ts:233`). Same debt the report names: name file and function.
6. **Note: no wall where the page already was.** `will-navigate` lets a main-frame go to any `file:` URL when packaged (`main.ts:12021`), and the preload runs there. Not new, not slice 1's.

**Answers by number.** (1) Page, plugin frames, nested frames and web pages get no relay: the preload exists only in the main frame (`nodeIntegrationInSubFrames: false`; plugin frames are opaque-origin iframes or webviews with no preload), and IPC goes to the main frame. Voice: path-bound at the engine (`/api/audio/*` only, exact match), and a `/api/ws` or encoded-path dial from the window keeps its Origin (`local-gateway.ts:378`); that answers "anything but voice" for the window only, not for finding 1. (2) Nonce is `randomUUID`, compared whole through a `Map`, single-use (deleted before the owner check, so a wrong window burns it), 25 s, 100 pending, tied to `webContentsId`; frame is not checked, which is fine only while no subframe has the preload. (3) The port is posted to the main frame's own `window`: any script in the main world receives it, and the nonce is in the event. A hostile script can already get a relay itself (`getGatewayWsUrl` + `openGatewayRelay`): the same reach as before, now through main, no new reach but no loss (before, it held the ticket). A child frame's forged message fails `event.source !== window`. (4) Close from either end, `destroyed`, engine close and dial failure all call `end` once (tests), except the leak in finding 3. No parse of a frame in slice 1; ports and sockets are not counted anywhere in the tests. (7) Logs: outcome lines only, no ticket, address, frame or path (tests and read). (8) Existing tests: no deleted or loosened line, no dependency, no `.github` change.

**Tests by hand (reverted).** Four relay mutations fail the right test: ownership check removed, nonce reuse allowed (2 fail), queue cap removed, `closeFor` removed. Three `main.ts` mutations pass all 104: no `closeFor` on `destroyed`, the audio path allowlist removed, the sender id ignored. The glue in `main.ts` (relay-open, destroyed, audio-ws-url) and the preload's port forwarding have no test; `BRIDGE_CALLS` reads source text with a regex. Dropping the voice path binding in `local-gateway.ts` fails 2 tests. Ran: `vitest --project electron electron/socket-door electron/api-door electron/socket-relay electron/local-gateway.test`: 4 files, 104 passed (as reported).

**Slice 2 must:**
- check at the top of `fromWindow`, before both the `send` (`:217`) and the `queued.push` (`:231`); `:261` also sends queued frames straight, so a check placed beside `:217` is skipped by every frame sent before open (the first one included). Better: one `send` helper that both use.
- forward the re-serialised object the door read, never the text (the door trims with JS rules, the engine with Python's `strip()`; the engine reads text only and a binary frame ends the connection, `ws.py:685`, read).
- keep refusing batches, answer frames (no `method`), non-objects and spelling variants; refuse and close on a frame it cannot read.
- narrow the lines that run code with no param rule: `mcp.servers.add` and `.test` (a program the engine starts), `skills.manage`, `cron.manage`, `slash.exec`, `command.dispatch`, `session.mutate`, `profiles.configure`, `display.start`. Each is the Owner's level with arbitrary params. Also `approval.respond once` stays open by design.
- count relays per window and cap frame size (finding 2) in the same place.
- not ship before finding 1 is closed, or say so.

**Could not check:** Windows and the real app (a reload, a crash and a navigation closing the relay; streaming speed with the extra hop); the engine's real answer to a ticket dialled from outside (the engine's Python packages are not installed here); `pnpm typecheck` and lint (not run).

## Verification

30 November 2026, the orchestrator: the Report read whole. (Its first line says 29 November; it was written on the 30th.)

- **Agrees with what I ran on the second app:** no ticket in the main address, a made-up id gets no port, a voice address for `/api/ws` is refused, the voice ticket dialled on `/api/ws` from the window is closed (1006). The reviewer's finding 1 is the other case, a dial from outside the window with no Origin header: read from the engine's code, not run by them or by me. It goes to the builder as the first thing of the next slice, with a run.
- **Findings 2 and 3** (main's memory without a bound; a close with a long reason leaves the engine's socket open) and the missing tests of the glue in `main.ts` go to the builder with slice 2, as does the whole "slice 2 must" list.
- **Notes 4 and 5:** a reload closing the relay was walked by me on the second app (the window came back and worked); a crash and a navigation were not. The door's callers named by line drift: known issues.
- Nothing blocks. Slices 0 and 1 merged to `main` on 30 November 2026: the window can do what it could before, no more.

