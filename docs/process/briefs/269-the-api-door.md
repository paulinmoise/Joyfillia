# 269: the window's `api` door passes any path to the engine's local server

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: deleting data, file writes, running git at the Owner's level
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud
- **Base:** `main`
- **Approach first:** yes. Write "Approach" below, push this file on your own branch, and stop. No code before it is approved

## Goal

A command at Low can drive the app's window (known issues: "a command at Low can drive the window"). Briefs 261, 262 and 268 put a check on the window's file, program, terminal and git doors in the app's main process. One door is left with none: `hermes:api` forwards any path and method from the window to the engine's local server, and that server deletes a folder, writes text, makes folders, takes uploads and runs git, anywhere the Owner can. So the same calls 262 and 268 refuse are reachable one door to the side.

Today's problem: what the window asks of the engine's server is held to the same places the other doors are. The next change: one module owns "may the window ask the server this", as a list a person can read, so a new route is a line and not a new hole.

## Read first

- `docs/process/briefs/268-the-git-doors-take-a-folder-with-no-check.md`, Report, the paragraph "For brief 269 (read, not run)": the doors already found, with file and line. Start there and check each one by running it
- `docs/engineering/the-bridge-and-who-calls-it.md`
- `apps/desktop/electron/main.ts`: the `hermes:api` handler and `handleHermesApiRequest`; `apps/desktop/electron/door-key.ts` (how a request to the server is dressed)
- `apps/desktop/electron/fs-ipc.ts` (`refuseDataFolder`, `refusePlace`, `ownerPlaces`), `hardening.ts`, and on 268's branch `git-place.ts`: the places rule that exists. Use it; do not write a second one
- The engine's routes, to read only: `hermes_cli/web_server.py`, `hermes_cli/web_routers/`, `hermes_cli/web_git.py`, `hermes_cli/web_server_files.py`
- `docs/engineering/threat-model.md`; the ledger's rulings of 27 November 2026

## The approach must answer

1. **The whole list.** Every route of the engine's server the window can reach through this door, each with: method, what it changes or reads, whether any screen of ours or the engine's calls it today (file and line), and what a hostile caller gains. Not only files and git: sessions, settings, keys and providers, plugins, schedules, messaging, updates, anything that starts a program or reaches the network. Say how the list was made so it can be made again when the engine's next release adds routes
2. **Allow by name or refuse by name.** The Owner's direction is fewer rules, in one place. Compare: (a) a list of the routes the window may call, everything else refused, against (b) refusals for the dangerous ones. For (a): how many routes, and what breaks on the engine's next release. Recommend one
3. **Where a path or a folder rides in a request** (query, JSON body, multipart, a header) for each allowed route that takes one, and how the main process reads it without reading the body twice or breaking a stream. The places rule is asked with the same answer the other doors give
4. **What the server itself decides.** Where the server resolves a path differently from the main process (links, junctions, `..`, drive letters, UNC, short names, a trailing dot or space, another name for the same file): the check and the use must not disagree. If only the add-on can close that (it may wrap a route without the engine's files being edited: say how, or that it cannot), say so
5. **Other callers of the same server.** Does anything else in the window reach the server without this door (a `fetch` to the local port, a websocket, the preview, a `webview`)? The door key (254) is the server's own check: say what it already refuses and what it does not
6. **Slices,** each working end to end, tests first, with the check for each; what on the real app shows it (numbered steps from the window, on a second app, never the Owner's)
7. **What stays open** after the last slice, in plain words

## In scope

For the approach: this file's "Approach" only.

## Not in scope

Code. The engine's folders (never edited). The git doors (268), the terminal, the list of kinds that may open. Existing tests, CI config, "Done when".

## Constraints

No new dependency. No engine file edited: outside the plugin, a change in `apps/desktop` carries a `JOYBOT:` comment that says why. Words a person reads are the Owner's: propose, do not decide. Nothing runs on the Owner's data folder; scratch folders only. No key or token in any output.

## Threat note

The caller is a program at Low that drives the window and so calls `window.hermesDesktop.api` as the Owner's screen would. It gains what the server will do for it: delete a folder outside the Workspace, write a file the app later runs or reads as settings, plant a hook and then have git run it, read a key the server returns, switch Low off. The check proves that each such request is refused in the main process before it leaves, and that the screens people use still work.

## Skills to load

`agent-skills:security-and-hardening`, `agent-skills:doubt-driven-development`.

## Done when

"Approach" holds the seven answers, in 80 lines at most, each claim about a route with its file and line and marked "run" or "read". The table of routes may be a second file, `docs/engineering/the-api-door-routes.md`, linked from it. Pushed on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time
- a secret or a permission is needed
- the list cannot be made complete (say what is missing and why)

## Approach

(The worker writes this.)

## Report

(The worker writes this after the build. 30 lines at most.)

## Verification