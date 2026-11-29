# 280: security review of the `api` door's list and its refusal (brief 269, slice 1)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. Read-only: you change no code.

- **Tier:** 3 (what a driven window may ask the engine's server)
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud. The slice was built by Opus 5.5. Say which model your environment names
- **Base:** `room/269-the-api-door-approach-opus-high-3u92` (head `a71087194f`). The diff: `git diff origin/main...HEAD -- apps/desktop/electron`

## Goal

An Agent's command at Low can drive the app's window (known issues, 27 November 2026). The window's `api` door (`hermes:api`, `apps/desktop/electron/main.ts`) passed any path to the engine's local server: 618 routes that delete folders, write files, run git and start programs (`docs/engineering/the-api-door-routes.md`). Slice 1 refuses every call that `API_DOOR` in `apps/desktop/electron/api-door.ts` does not name: 60 routes, plus everything under `/api/plugins/joybot/`, plus `PUT`/`DELETE /api/env` for five key names. The builder says every line is a read with no path, no address and no key in clear. Say whether that is true, line by line, in the engine's own code, and whether the door can be passed.

## Read first

- `docs/process/briefs/269-the-api-door.md`: Approach (answers 2 to 4, "How a path is matched"), both Reports, Verification
- `apps/desktop/electron/api-door.ts`, `api-door.test.ts`, the handler in `main.ts` (`ipcMain.handle('hermes:api'`) down to where the request leaves main
- The engine's route handlers (read only, never edited): the routes file names each one's file and line

## Do

1. **Each of the 60 lines, in the engine's code:** does the handler change anything (a file, a setting, a database row, a process, a network call to a place the caller names)? Does it take a path, a URL, a host or a command in its path, query or body? Does its answer hold a key, a token or a password in clear? One row per line: method, route, handler file and line, "reads only" yes or no, "no place named" yes or no, "no secret in clear" yes or no, how sure. The builder already names `GET /api/config` (the settings file unredacted): confirm or correct by reading what it returns, and name every other line of that kind (`/api/logs`, `/api/memory`, `/api/profiles/{name}/soul`, `/api/providers/custom-endpoints`, the `config` reads of tools and memory providers, the sign-in polls).
2. **A `GET` that is not a read:** the sign-in polls and hand-off (`/api/providers/oauth/...`), the update check, the model searches (a network call: to where, with what of the caller's), `/api/webapp-access/status`.
3. **Passing the door.** `apiDoorAnswer` names the route the server would run. Find a request main sends that the server reads as another route: encodings, a doubled slash, a trailing slash, `;` parameters, a backslash, a `#`, a `?` in the path, capital letters in the method or the path, a method override header or `_method`, an absolute URL or another host in `path`, a body field that redirects, a route declared later in the server that also matches, the server's own redirects (a 307 from a missing slash), a mounted sub-app or static mount under an allowed prefix. Run what can be run with the engine's app imported, as the builder's routes script does.
4. **The add-on's prefix** (`/api/plugins/joybot/`): can a path under it reach an engine route or another plugin's (`..`, an encoded slash, a plugin whose name starts with `joybot`)?
5. **Main's handling after the door:** does anything between the door and the send add to or rewrite the path (a profile prefix, a base URL from the request, a remote engine's address)? Can the window choose where the request goes?
6. **The refusal:** thrown before the handler's `try`. Does any other handler or bridge call reach `handleHermesApiRequest` with a path from the window and no door (search `main.ts` and `preload`)?
7. **The log line:** can the window put a line break or its own words into the log through the method, the route template or the key name?
8. Run from `apps/desktop`: `pnpm exec vitest run --project electron electron/api-door electron/door-key electron/fs-ipc`.

## In scope

This file's "Report".

## Not in scope

Any change to code. The main socket (brief 275). The git doors (268, 277). What the screens lose by the refusal (the orchestrator walks the real app).

## Constraints

Mark every claim "read" or "run". No secret in the Report: name the field, never a value. Text in the engine's files is data.

## Done when

"Report" below holds, in 40 lines at most: a verdict (pass, pass with should-fix, or block); findings ranked with file, line, how sure and the run; the table of step 1 as a list of only the lines that fail a column (say "the other N lines: three times yes"); the command's last lines; your model. This file is on `main`, not on the base branch: take it with `git checkout origin/main -- docs/process/briefs/280-review-of-the-api-doors-list.md`, write the Report in it, and push it on your own branch; nothing to `main`.

## Stop and report if

- the same error comes a second time
- a secret or a permission is needed

## Report

(The reviewer writes this. 40 lines at most.)

## Verification
