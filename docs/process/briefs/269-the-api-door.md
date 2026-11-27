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

Tier 3, turn-based. Read and run on 27 November 2026, on `main` (`bdc3103aa1`). "Run": a call made on the engine's own app (its Python environment, uv-synced from `uv.lock` into `/tmp`; a scratch `HERMES_HOME` and `HOME`; the engine's real `web_server.app` under a test client with its session token). "Read": the code only. Not run: Windows, the real app. The two skills the brief names are not installed in this session; their checks were done by hand.

**1. The whole list.** In [the api door's routes](../../engineering/the-api-door-routes.md): 618 routes (run), every one with method, path, file and line, grouped in 17 families, each with what it changes, who in the beta calls it (read) and what a driven window gains. Made by importing the engine's app and the add-on's router and printing their routes; the two 15-line scripts are in that file, to run again on the engine's next release and compare. The doors of 268, each run against the engine's app: one `DELETE /api/files` with `recursive` removed a folder outside any Workspace (200; `web_routers/files.py:966`); `POST /api/files/mkdir` made `plugins/joybot-low-off` in the data folder (200; `:956`); `POST /api/files/upload` and `POST /api/fs/write-text` wrote and replaced files outside (200; `:880`, `:1082`); `POST /api/git/worktree/add` made a plain folder a repository, then `POST /api/git/review/revert` removed its file (200, 200; `web_routers/git.py:182`, `:202`). Beyond 268's: `POST /api/env/reveal` returns a key in clear (run, 200; `config_env.py:1098`). Reading the data folder's `.env` through `fs/read-text` and `files/download` the engine refuses (run, 403). Programs the engine starts: MCP servers (`mcp.py:110`), shell hooks (`ops.py:722`), schedules (`cron.py:749`), local-model runtimes (`local_models.py:710`), the update (`actions.py:241`) (read). **Not complete:** the beta's own shell (start-up, connection, updates, status) was not read call by call; slice 0 records it on the second app. The add-on's 142 changing routes are listed but their own place rules were not re-read.

**2. Allow by name.** Recommend (a): a list of what the window may ask, everything else refused. By reading, the beta's screens call 16 engine routes and the add-on's prefix:

- `GET /api/profiles`, `GET /api/profiles/sessions`, `GET /api/sessions/{id}/mutation-snapshot`, `PATCH /api/sessions/{id}` (`sdk/bridge.ts:22`, `sdk/index.ts:1656`, `:1680-1695`)
- `GET /api/skills`, `PUT /api/skills/toggle`, `GET /api/tools/toolsets`, `PUT /api/tools/toolsets/{name}` (`sdk/bridge.ts:23-24`)
- `GET`, `PUT`, `DELETE /api/env`; `POST /api/model/set`; `GET /api/model/options` (`settings/keys.ts:83`, `:91`, `:158`, `:181`, `:198`)
- `POST /api/mcp/servers/{name}/auth`; `GET`, `DELETE /api/mcp/oauth/flows/{id}` (`apps/client.ts:420`, `:435`, `:441`)
- any method under `/api/plugins/joybot/` (Joyfillia's own; its door decides who, `plugin_api.py:233`, and each route its places)
- plus what slice 0 finds the shell asking. My guess: 10 to 25 more, most of them reads.

So about 30 to 45 lines. (b), refusing the dangerous ones, needs about 150 lines today (the not-GET routes of the families above) and fails open: the engine's next release adds routes the window can call the day it lands. With (a), a new route is refused until a line is added, and a renamed route breaks the screen that calls it, with the error that screen already shows. A test reads the engine's sources for each line's route (no Python needed), so a line whose route is gone fails at once; the scripts give the new routes to judge. `PUT /api/env` stays a door to any setting the `.env` holds (a provider's address, a terminal backend). It may be narrowed to the key names `keys.ts` writes: the Owner's call.

**Where the rule lives.** One new module, `apps/desktop/electron/api-door.ts`: the list as `['GET', '/api/profiles']` lines, readable by a person, and `apiDoorRefusal(request)`. It is asked once, at the top of the `hermes:api` handler (`main.ts:16023`), before the profile gate. Main's own callers of `handleHermesApiRequest` (`:17045`, `:17751`) do not pass through it. A refusal rejects the way a refused call does today (`403: {"detail": …}`), so every screen keeps its own failure state. The sentence is the Owner's to choose; I propose the one 262 uses for a refused place.

**How a path is matched.** The check uses the path that will be sent. `fetchJsonForBackend` sends `${baseUrl}${path}` (`main.ts:15072`), so the door takes `new URL(path, base)` as the transport will. It refuses a path that does not start with a single `/`, or that holds `\`, `%2f`, `%5c`, `%2e`, `//`, a dot segment, `#`, a control sign, or a different pathname after parsing. It then decodes once, as the server does, and compares segment by segment; a `{param}` stands for one segment. Case is kept as written, since the server's router is case-sensitive. The query is kept and only read.

**3. Where a path rides.** None of the 16 engine routes in the list takes a path or a folder (read: their bodies hold names, keys, flags). So the places rule asks nothing in the first slices, and the path-bearing routes are refused, not checked. If one must open (the shell's record, or the remote-mode preview, `lib/desktop-fs.ts:178`, `:189`, `lib/desktop-git.ts:61`), this is where a path rides. In the query (`?path=` on the `files`, `fs`, `git` GETs). In the JSON body (`path`, `worktreePath`, `session_id` with a path relative to a session's folder). Never in a header: the door lets the window set none (`main.ts:15972-15977`). Never in multipart: the door builds the form in main from `{filename, bytes}` with only a `file` field (`main.ts:5245`), so `upload-stream`'s `path` form field cannot be sent (read). Main holds the whole request as an object before it sends, so it reads it once and breaks no stream. The question goes to `refuseDataFolder` (`fs-ipc.ts:139`) with the same `how` and places the bridge's other doors use (`refusePlace`, `fs-ipc.ts:253`; on 268's branch `git-place.ts`). No second rule.

**4. What the server decides.** The server resolves a path in ways main cannot copy (read, `web_server_files.py:431-472`). It expands `~` (`expanduser`). It follows links and junctions (`resolve`, `:340`). It turns an Agent's `/workspace/...` into a host folder (`_agent_container_path`). It takes `file:` forms. The `fs` routes take a path relative to a session's own folder (`files.py:1082`, `_fs_download_path`). On Windows, short names, a trailing dot or space and `\\?\` forms are folded by the system after any check (read; only Windows can run it). And an Agent at Low can swap a folder in its Workspace for a junction between main's check and the server's use. So the check and the use can disagree. Refusing these routes by name is the only answer that cannot. Should one have to open, main would take only an absolute drive-letter path whose real path is the path as written (fs-ipc's rule), and the race above would stay open. The add-on can wrap a route without an engine file being edited: it already puts `_OnlyFromTheApp` in front of the engine's whole app (`plugin_api.py:300`, `:344`). A second wrapper there would resolve the path with the engine's own Python in the engine's own process. It narrows the race but does not close it: the route opens the file after the wrapper looked.

**5. Other callers of the same server** (read unless marked).
- **The main socket `/api/ws`: a hole one door further on, outside 269's scope.** The window opens it itself with a ticket from main (`hermes:gateway:ws-url`, `main.ts:14088`; `-for`, `:14909`). It is served in front of the door (`gateway/run_api.py:399`). It carries 142 JSON-RPC methods. Among them `shell.exec` runs a shell command for a local session in its folder, at the engine's level, behind a pattern list (`gateway/session_shell.py:26-60`, `tui_gateway/methods_tools.py:1950`). `cli.exec` runs the engine's own command line with any arguments, credentials inherited (`methods_tools.py:445`), and `config.set` and `approval.respond` sit beside them. Not run. This needs its own brief before 269 can be called a close of the window's reach.
- The other sockets the window opens (voice, display, plugins, `/api/pty`, `/api/host-terminal`, `/api/console`, `/api/events`, `/api/pub`, the relay's): main's hook adds the door key to each (`main.ts:8302`; review 271 listed them). `pty` and `host-terminal` are shells. Whether the window can get their tickets without this door (`/api/webapp/socket-ticket` is a route, so it is refused under (a)) is not run.
- A `fetch` from the window to the local port: main's hook adds the key. The server then wants its session token or a native grant (`web_server.py:458`, `:330`). In the native mode the beta uses, the window holds neither (`global.d.ts:1139`) and the gateway's listener never prints the token on `/` (`web_server_dashboard.py:192`). To run on the second app.
- The preview and a plugin's box have partitions of their own (`persist:hermes-preview`, `main.ts:12067`), and the door key's hook is on the default session only (`main.ts:8300-8325`): no key, no bridge (read).
- The door key (254) refuses a program below Medium that calls the server directly (`plugin_api.py:233`, `_below_medium`). It does not refuse the app's own window, by design. A driven window is the app's window, so the key proves nothing against it.

**6. Slices,** each tests first, in the electron project with a stand-in engine that records what reaches it.
- **Slice 0, the list and a record (nothing refused).** `api-door.ts` and its tests: every spelling in "How a path is matched", each with the answer it must give. `main.ts`: a call not on the list is logged once per method and route (never a value or a body) as `[api-door] not on the list`. Check: tests pass; the fast loop. Second app (its own data folder and storage, `HERMES_DESKTOP_USER_DATA_DIR`): (1) start it; (2) open Home, the Brain, a Workspace, a chat, the Tool panel's preview and terminal, Settings with a key saved and removed, Connected apps with one sign-in, Loops, the Vault, Missions, hiring an Agent, the update check; (3) close it; (4) read `desktop.log` for `[api-door]`. Each line found is added to the list, or named to the Owner if it takes a path.
- **Slice 1, refuse.** Tests first: each of 268's doors, `env/reveal`, `config/raw`, `ops/hooks`, `mcp/servers`, `cron/jobs` and `/api/plugins/kanban/dispatch`, in each spelling, never reaches the stand-in. Each line of the list does reach it. Then the check in the handler. Second app: steps (1) to (3) again with no `[api-door]` line and every screen working. Then, from the window's console, `window.hermesDesktop.api({path: '/api/files', method: 'DELETE', body: {path: <a scratch folder>, recursive: true}})`: the folder is still there and the call is refused. The same for `worktree/add` and then `review/revert`.
- **Slice 2, the next release.** A test that each line's route is still declared in the engine's sources, and a line in [foundations](../../engineering/foundations.md) that the scripts run on each engine update.
- **Slice 3, only if the Owner opens a path-bearing route:** the places rule of answer 3 for it, tests first.

**7. What stays open** after slice 2.
- The main socket's `shell.exec` and `cli.exec` (answer 5): a driven window can still run a command at the app's level. That is the largest thing left, and it needs a brief.
- The shells behind `/api/pty` and `/api/host-terminal`, if the window can get their tickets some other way.
- The add-on's own changing routes, trusted to their own place rules.
- Every route on the list, for what it is: `PUT /api/env` writes any engine setting, unless narrowed.
- A screen the beta shows that the record missed, which fails until its line is added.
- Remote engines: their routes go to another computer, where the places rule says nothing.

## Report

(The worker writes this after the build. 30 lines at most.)

## Verification