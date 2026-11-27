# 275: the window's main socket runs commands at the app's level

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: running a shell command and the engine's command line at the Owner's level
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud
- **Base:** `main`
- **Approach first:** yes. Measure, write "Approach" below, push this file on your own branch, and stop. No code before it is approved

## Goal

A command at Low can drive the app's window (known issues). Briefs 261, 262, 268 and 269 put a check in the app's main process on what the window asks: files, programs, the terminal, git, the server's routes. Brief 269's approach found one road beside all of them, by reading: the window opens the engine's main socket (`/api/ws`) itself, with a ticket from main, and that socket carries 142 methods, among them `shell.exec` (a shell command in a session's folder, at the engine's level) and `cli.exec` (the engine's own command line with any arguments), with `config.set` and `approval.respond` beside them. If that holds when run, a driven window still runs any command at the Owner's level, and answers its own Approval cards.

Today's problem: say what a driven window can do through this socket, proven by running it, and how it is closed for the beta. The next change: one module owns "may the window send this method", as 269's `api-door.ts` owns the routes.

## Read first

- `docs/process/briefs/269-the-api-door.md` on branch `origin/room/269-the-api-door-approach-opus-high-3u92`: "Approach", answer 5, with its files and lines. Start there
- `apps/desktop/electron/main.ts`: `hermes:gateway:ws-url` and how the ticket is made; `apps/desktop/electron/door-key.ts`
- The engine, to read only: `gateway/run_api.py`, `gateway/session_shell.py`, `tui_gateway/` (the methods), `hermes_cli/web_server.py`
- `joybot-engine/addon/joybot/guard.py` and `dashboard/plugin_api.py` (`_OnlyFromTheApp`): what the add-on already puts in front of the engine without editing it
- `docs/engineering/threat-model.md`; `docs/engineering/the-bridge-and-who-calls-it.md`

## The approach must answer

1. **Run it.** On the engine's own server with scratch folders (as 269 did), over the real socket with a ticket made the way main makes one: does `shell.exec` run a command? `cli.exec`? What level does the child run at; does the guard (the add-on's hooks, Low, Approval cards) see it at all? What does the "pattern list" in front of `shell.exec` stop, and what passes it? Each claim marked "run" or "read"
2. **The whole list.** Every method the socket carries: what it changes or reads, whether a screen of the beta sends it (file and line), what a driven window gains. Made by a script kept in the page, as 269's was. Name every method that starts a program, writes a file or a setting, answers an Approval or a card, reads a key, or sends something out
3. **`approval.respond` and its like:** can the window answer a card that the guard raised for an Agent's tool call? If yes this is the most serious line of the page: say exactly what a program at Low can then do end to end
4. **Where a check can stand.** The window holds the socket itself, so main does not see the frames. Compare: (a) main owns the socket and the window talks to main (how much of the app's code moves; streaming); (b) the add-on wraps the socket's handler in the engine's process without an engine file edited (`_OnlyFromTheApp` is the pattern: can it see and refuse a method?); (c) the ticket carries a scope the engine already honours; (d) the methods are switched off by a setting the engine already has. For each: what it closes, what it costs, what the engine's next release breaks. Recommend one
5. **Allow by name:** the methods the beta's screens need, each with its caller, and what is refused. The same shape as `api-door.ts`
6. **The other sockets** the window can open (`/api/pty`, `/api/host-terminal`, `/api/console`, `/api/events`, `/api/pub`, voice, display, plugins): which is a shell, how the window gets its ticket, and whether 269's list already closes that ticket's route
7. **Slices,** each working end to end, tests first, with its check and the numbered steps on a second app that show it. And what stays open after the last, in plain words

## In scope

For the approach: this file's "Approach", and one page `docs/engineering/the-main-socket-methods.md` for the list.

## Not in scope

Code. The engine's folders (never edited). 269's files. Existing tests, CI config, "Done when".

## Constraints

No new dependency. Nothing runs on the Owner's data folder: scratch folders only. No key or token in any output. Words a person reads are the Owner's: propose, do not decide.

## Threat note

The caller is a program at Low that drives the window and so holds what the window holds: the socket, or the means to open one. It gains a shell at the Owner's level, outside every wall the guard keeps for Agents, and perhaps the answer to its own Approval cards. The measure proves or disproves each of these by running it; the approach says which check closes it and what is left.

## Done when

"Approach" holds the seven answers in 80 lines at most, every claim with file and line and marked "run" or "read"; the list is in its page with the script that makes it. Pushed on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time
- a secret or a permission is needed
- the socket cannot be run in your environment (say what was tried)

## Approach

(The worker writes this.)

## Report

(The worker writes this after the build. 30 lines at most.)

## Verification