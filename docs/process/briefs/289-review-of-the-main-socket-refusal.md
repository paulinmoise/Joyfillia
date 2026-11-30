# 289: security review of the main socket's refusal (275, slice 2)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of what the app's window may ask the engine to do
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** the diff `main...origin/room/275-the-main-socket-measure-and-approach-kfw2` (head `231ce08834` or later). Slices 0 and 1 are on `main` and were reviewed in brief 285
- **Approach first:** no

## Goal

The engine's main socket runs anything at the app's level. Since slice 1 the main process holds that connection and the window talks to it through a relay. Slice 2 makes main refuse what a list does not name: each method the window may send, with a rule for its params where the method can run or change something; answers only to a request the engine really sent; voice through main too, so no ticket of any kind reaches the window. The aim: a script that drives the window (an Agent's command at Low can reach it, brief 252) can ask the engine for no more than a person can through Joyfillia's own screens. Say how far that is true, method by method, and whether refusal can be gone round.

## Read first

- `docs/process/briefs/285-review-of-the-main-socket-relay.md`: its Report and "slice 2 must"
- `docs/process/briefs/275-the-main-socket.md`: the Approach, the Report's "Slice 2", the Verification
- `docs/engineering/the-main-socket-methods.md`
- The diff: `apps/desktop/electron/socket-door.ts` (the list, `SOCKET_DOOR_PARAMS`, the answer rule, the slash rule), `socket-relay.ts` (`fromWindow`, the one `send`, caps, request ids), `socket-relay-ipc.ts`, `relay-port-forward.ts`, `main.ts`, `preload.ts`, the fixture `socket-door.window-sends.json`, the tests
- The engine, read only: the handler of every method on the list (`tui_gateway/`, `gateway/`): what it does with each param the rule lets through

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests, the workflow or other documents.

## Constraints

Look for, by name:

1. **The list, line by line.** For every method on it: what the engine does, which params pass, and the worst a driven window gets from it. Sort into "read of its own state", "changes something inside the Company", "runs a program, writes a file, opens a network place or changes who may do so". For the third kind, is the rule as narrow as what the caller sends, and is that still too wide? Named by the builder as open or widened: `session.create` and a move to a project (any folder: not held to a Workspace yet), `profiles.configure` (the group sync key), `process.kill`, `projects.list` and `projects.tree`, `rollback.list`, `slash.exec` and `command.dispatch` (`goal`, `retry`, `undo`, `compress`, `compact`, `title`, `branch`, `agents`), `mcp.servers.add` and `.test`, `skills.manage`, `cron.manage`, `session.mutate`, `display.start`, `config.set`, `reload.env`, `prompt.submit` with attachments or paths, `complete.path`, anything that takes a path, a URL, a command, an environment or a model address.
2. **Going round.** A frame that reaches the engine without the check: the first frame, frames queued before open, binary frames, a batch, a frame the door reads one way and the engine another (duplicate keys, `__proto__`, numbers as strings, unicode escapes in method names, a `method` with spaces or capitals, extra top-level keys such as `profile`, `session_id`, `jsonrpc`, an `id` that is an object), re-serialising that changes meaning, very deep or very large frames, a param the rule checks at one level and the engine reads at another.
3. **Answers.** A window's answer passes only to an open request id the engine sent on this relay, once, in the kind's shape. Can the window open an id, reuse one, answer another relay's, answer a kind with another kind's shape, or answer `always`, "for this conversation" or `all` by a spelling the rule misses? For each kind the window may still answer (the card until brief 282, an Agent's question, sudo, a secret, the first run): what does a driven window gain?
4. **Voice.** No ticket reaches the window; the voice relay's id is refused at `/api/ws`. Is there any path, encoding or handler left that hands out something redeemable on the main socket? What can the voice relay itself be made to do (which paths, how much data, can it reach a non-voice endpoint)?
5. **Other doors.** What the window can still reach that is not this relay: the `api` door (brief 269), other `ipcMain` handlers that call the engine, plugin frames, the engine's HTTP on loopback with no ticket. Name any that undoes slice 2.
6. **Caps and life.** Frame size, queue, relays per window, close reasons, request ids kept without bound, a window that opens and drops relays in a loop, what main logs (never a frame's contents, a path, a ticket).
7. **What a person loses.** The slash commands no longer offered, the card's "Always allow", the usage counters no longer sent, the Settings button hidden. Anything a person needs that is now refused with no other way to do it? Any ordinary screen that can still show the refusal sentence?
8. **The tests.** The fixture test: does it fail when a new name is sent that is on neither list (try it)? Does each param rule's test fail when the rule is loosened (try eight)? The engine app's own tests that were changed to expect the new menu and the missing counter: was any assertion about safety lost with them? A dependency, a secret, debug code?

## Threat note (tier 3 only)

Wrong one way, a screen a person uses stops working with a sentence they cannot act on. Wrong the other way, the list is a list in name only: one method on it that takes a command, a path or a server address of the caller's choosing gives a driven window the Owner's level again.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 50 lines at most: a verdict (pass, pass with should-fix, or block); a table of the methods of the third kind with the worst each allows; each finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the diff is not what this brief describes

## Report

## Verification
