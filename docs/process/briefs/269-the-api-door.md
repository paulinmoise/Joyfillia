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

Slice 0 only, 27 November 2026. `git merge origin/main`: already up to date (268 not on `main` yet).

- **Built:** `apps/desktop/electron/api-door.ts`: the list (`API_DOOR`, 27 engine routes, each with its caller's file and line under `src/`), the add-on's prefix `/api/plugins/joybot/`, `ENV_KEY_NAMES` (ruling 2), and `apiDoorAnswer`, which reads a path as it will be sent and names the route the server would run: the first in its order whose path and method match. `recordApiDoor` writes `[api-door] not on the list METHOD /route/{template}` once per line and never a value. `main.ts:16030`: the record, at the top of `hermes:api`; nothing is refused. `api-door-routes.ts`: the engine's 421 route templates, taken from the routes file so the record can name a template without its values.
- **The shell, read call by call** (on the list): `GET /api/status` (`app/shell/hooks/use-status-snapshot.ts:168`), `/api/profiles/active` (`store/profile.ts:253`), `/api/profiles/projects/tree` (`store/projects.ts:604`), `/api/auth/me` (`store/system-actions.ts:94`), `/api/config` (`i18n/context.tsx:33`), `/api/sessions/{id}` (`app/contrib/hooks/remembered-session.ts:21`), `/api/sessions/{id}/messages` (`store/composer-outbox-landed.ts:55`), `/api/hermes/update/check` (`store/updates.ts:606`), `/api/actions/{name}/status` (`:1079`), `/api/logs` (`app/shell/gateway-menu-panel.tsx:47`), `/api/local-models/hardware` (`app/shell/system-resources-statusbar.tsx:77`). **Off the list on purpose, because each changes something; the record shows whether the beta makes them:** `PUT /api/config` (the language save, `i18n/context.tsx:43`; it writes the whole settings file), `POST /api/hermes/update` (`store/updates.ts:1047`; restarts the engine), `POST /api/gateway/restart` (`gateway-menu-panel.tsx:196`), `PUT /api/mcp/servers` (an MCP install link, `app/contrib/mcp-install-deeplink-dialog.tsx:116`). `/api/ui-preferences` goes over its own bridge call in the app, not this door (`lib/ui-preferences/sync.ts:10`).
- **Env names** (ruling 2): `AGENTMAIL_API_KEY` (`keys.ts:18`) and the first name of each provider the add-on gives the Keys screen (`keycheck.py:36-48`, `plugin_api.py:1257`): `OPENROUTER_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GOOGLE_API_KEY`. `PUT` takes only `key`, `value`, `profile`, and `DELETE` only `key`, `profile`. A test reads both source files, so the list cannot drift from them.
- **Tests first:** 15 in `api-door.test.ts`, seen failing before the module existed. They cover every spelling in the Approach, the server's order (`GET /api/sessions/search` is not `{session_id}`), the env names and fields, the engine's routes against the routes file (421), each caller line existing, and the record holding no value. With the env check broken on purpose, 2 fail.
- **Commands** (from `apps/desktop`, Node 26.12.1 and pnpm 12.15.0 as `pm/lock.json` pins them, both hashes matched). `pnpm run typecheck`: `typecheck EXIT 0`. It ran out of Node's default 2 GB heap here, so it ran with `NODE_OPTIONS=--max-old-space-size=6144`. `pnpm run lint`: `✖ 431 problems (0 errors, 431 warnings)`. `pnpm exec vitest run --project electron electron/api-door electron/door-key electron/fs-ipc`: `Test Files 6 passed (6)`, `Tests 67 passed | 3 skipped (70)`. `pnpm exec vitest run --project ui src/plugins/joybot`: `Test Files 181 passed (181)`, `Tests 2269 passed (2269)`. Engine check (root): prints nothing. Commit hook (lefthook, eslint on staged files): passed.
- **Files changed:** `apps/desktop/electron/api-door.ts`, `api-door.test.ts`, `api-door-routes.ts` (new); `apps/desktop/electron/main.ts` (+8, two `JOYBOT:` comments).
- **Branch and commit:** `room/269-the-api-door-approach-opus-high-3u92`, code `dcac0fa2cd`.
- **Not done:** the record on the real app (the orchestrator's, on Windows). Slice 1 (refusing). The refusal sentence (ruling 3): there is nothing to refuse yet. In slice 1 it is `PLACE_BLOCKED` (`fs-ipc.ts:124`), re-exported as the one constant; importing it now would pull Electron into a module that is pure today.
- **Surprising:** the rule against encoded dots is a second guard: the address parser already turns `%2e%2e` into `..`, which is then refused. A call with a method the server does not know is logged without the method, so the window cannot write lines into the log. The two skills the brief names are not installed in this session.
- **Next change:** easier. A route the beta needs is one line in `API_DOOR`. On the engine's next release, the scripts in the routes file give the new table, and a test fails until `api-door-routes.ts` matches it. Debt: the table is copied by hand from the routes file (the test holds the two the same); owner: the orchestrator; revisit at the engine's next update.

**For the record on the second app:** look in `desktop.log` for `[api-door]`. Every line found is either a screen's call to add (give the file of its caller), or one of the four left off on purpose above, which is a decision for slice 1.

### Slice 1 (29 November 2026)

**For the Owner first.** No call that changes something or takes a path was added; the 33 new lines are all GETs. *(Corrected after review 280: not all of them only read. Some start a program or call a host on the internet; each line's note now says so.)* Three things need a decision:
- **`GET /api/config`** has been on the list since slice 0 (`i18n/context.tsx:33`, `use-hermes-config.ts:80`). It returns the settings file unredacted (`config_env.py:81-92`, read), and that file can hold copies of keys (`custom_providers[*].api_key`, `auxiliary.*.api_key`, `mcp_servers.*.env` and `headers`; the engine says so at `config_env.py:333`). *(Corrected after review 280: `model.api_key` is not returned.)*. A driven window can read them.
- **`POST /api/sessions/owner-backfill`** is refused (start-up, `lib/legacy-session-owner-backfill.ts:74`, from `api/sessions.ts:79`). It writes into an Agent's own sessions database: it stamps that Agent's name on old session rows that have no owner, never overwrites an owner, and takes no path (`sessions.py:895-929`, read). What a driven window gains: little. What refusing costs: with two or more connections, old conversations without an owner cannot be resumed; their read-only history still shows.
- **The engine's Settings screen, the session and the shell lose every save.** By screen:
  - Settings: `PUT /api/config` (appearance, font, language `i18n/context.tsx:43`, reset `app/settings/index.tsx:239`); `/api/env` for any other name, and `env/reveal` (shows a key in clear); custom endpoints and provider sign-in (`custom-endpoints-settings.tsx`, `store/onboarding.ts:1011-1360`); model mix, delegation, memory provider, terminal backend, a tool's model, provider and post-setup; the computer-use grant; web access start and stop; local models (download, runtime install, sideload, server).
  - Session: voice (`audio/transcribe`, `speak`, `stt-lease`, `tts-lease`, `voice-live/session`); `chat/image-upload` (remote or another file system only, `use-prompt-actions/index.ts:148`).
  - Sidebar: a job's pause, resume, delete or run; an Agent's description saved.
  - Shell: `hermes/update`, `gateway/restart` (`store/system-actions.ts:137`), the pull-request scan (`store/pull-requests.ts:96`, runs `gh`), Agent export and import (`store/profile-share.ts`), the skills hub, MCP enable (`store/mcp-health.ts:141`), the MCP install link.
  - What a driven window would gain from these: Approval or the terminal switched off, a provider pointed at another server, programs started, the engine opened to the network.
- **Reads kept refused:** `GET /api/audio/voice-config`, because it hands the voice providers' keys to the window in clear (`audio.py:152-181`); dictation then falls back to the relay, which is refused too. `fs/read-data-url` (takes a path: a picture in another Agent's tile, `lib/media.ts:171`). `media/proxy` (fetches an address the window names: a picture from the web, `hooks/use-media-image.ts:99`). `git/file-diff` and `fs/default-cwd` (remote mode only, `lib/desktop-fs.ts:254`, `:303`). And the engine screens the beta hides (messaging, webhooks, the jobs page, capabilities, the command centre).

- **Why my read of the shell missed all 13.** It searched a short list of the shell's own folders for the names of API helpers. The 13 callers live in stores and hooks that start-up effects set off (`store/voice-live.ts:37`, `store/terminal-backend-warning.ts:30`, `app/session/hooks/use-hermes-config.ts:80`, `use-session-list-actions.ts:319`, `:374`, `use-model-controls.ts:200`, `lib/legacy-session-owner-backfill.ts:74`), in the conversation view (`timeline-index.ts:74`), and in the engine's Settings screen (`app/settings/*`), which the beta shows. Some paths are built in variables, which a name search cannot see.
- **The route used instead (a machine count, not a second read):** every `/api/` path the renderer's code builds (244 sites, 186 routes), matched to the engine's 421 routes, then each helper's callers followed up to five hops. 153 routes reach code the beta loads. That is a superset: names match loosely. All 13 are in it. From that set I added only GETs with no path, no address from the window and no key in clear *(corrected after review 280: false. `local-models/search/files` puts its `repo` into an address, and `GET /api/config` returns keys)*, from the session, the start-up stores and the Settings tabs: 21 more, each line in `API_DOOR` with its caller. Hiring goes over the main socket (`hermes.tsx:600`, brief 275), not this door. The scripts are not committed.
- **Built:** `askApiDoor` (`api-door.ts`) refuses a call not on the list with `API_DOOR_REFUSED`, which is `PLACE_BLOCKED` (`fs-ipc.ts:124`), and still writes it down once per method and route. `main.ts:16030` asks it first, before the handler's `try`, whose `catch` would log the path. Fails closed. The list: 60 lines plus the add-on's prefix.
- **Tests first:** 7 new, seen failing. With a stand-in engine, 384 tries (24 refused routes, 16 spellings each) reach it 0 times; each of the 60 lines and the add-on reach it. Also: the sentence is `PLACE_BLOCKED`, the record keeps no value, unreadable input is refused, and in `main.ts` the door comes first, before `try`. With the throw removed, 3 fail. **An existing test changed:** two examples in slice 0's tests named `GET /api/sessions/search` and `GET /api/profiles/{name}/soul` as refused; both are now on the list. They became `GET /api/sessions/stats` and `PUT /api/profiles/{name}/soul`, which prove the same points.
- **Commands** (from `apps/desktop`). `pnpm run typecheck`: `typecheck EXIT 0`. `pnpm run lint`: `✖ 431 problems (0 errors, 431 warnings)`. `pnpm exec vitest run --project electron electron/api-door electron/door-key electron/fs-ipc`: `Test Files 6 passed (6)`, `Tests 74 passed | 3 skipped (77)`. `pnpm exec vitest run --project ui src/plugins/joybot`: `Test Files 181 passed (181)`, `Tests 2269 passed (2269)`. Engine check: prints nothing. Commit hook: passed.
- **Files changed:** `apps/desktop/electron/api-door.ts`, `api-door.test.ts`, `main.ts` (one `JOYBOT:` comment rewritten). **Branch and commit:** `room/269-the-api-door-approach-opus-high-3u92`, code `df7f151a47`, `main` merged in.
- **Not done:** the second-app walk. Still unwalked: the tabs inside the engine's Settings, sending a message, a key saved and removed, the Tool panel's preview and terminal, a Connected apps sign-in, hiring an Agent, the update check. Expect `[api-door]` lines there for the saves named above.
- **Next change:** easier. A route is one line, and the inventory tells which screen asks it. Debt: the inventory scripts live only in this thread's scratch folder; owner: the orchestrator, if they should be kept. Revisit when the Owner decides on the Settings saves.

### After review 280 (29 November 2026)

- **For the Owner first.** No line added. One line that changes something stays: `PATCH /api/sessions/{session_id}`. It now takes only hide (`sdk/index.ts:1694`) and the engine sidebar's archive, pin, read and rename (`api/sessions.ts:427-435`, `:723`); in slice 1 any body passed. Whether the sidebar keeps those four is your decision.
- **1, `model/set` and every change.** `API_DOOR_BODIES` names the body of each of the 6 lines that are not a GET; anything else refuses the call (`why: 'body'`, logged `(a body not on the list)`, never a value). `model/set`: `scope` `main`, `provider`, `model`, `profile`, all text. Sign-in and giving it up: no body. `/api/env`: as before. A test fails if a change line has no rule. Lost: the engine Settings' helper models and own endpoints (`api/models.ts:129`, another scope or an address).
- **Off the list:** `PUT /api/skills/toggle` and `PUT /api/tools/toolsets/{name}` (the second starts an installer). No Joyfillia screen calls them; the SDK's `setEnabled` has no caller. Lost: the switches in the engine's Capabilities tabs (`skills-tab.tsx:103`, `toolsets-tab.tsx:93`, `plugins-tab.tsx`).
- **2, control signs.** `plainPath` refuses a path whose decoded form holds a control sign. The spellings now include `%0a`, `%0d`, `%09`, `%00`, and a newline mid-path: 28 refused routes × 21 spellings = 588 tries, 0 reach the stand-in.
- **3, `GET /api/config`.** Kept: seven callers read more than the language (personality, effort, voice, fonts, the repo scan, app servers on or off; listed above `CONFIG_FIELDS`). Main passes only those fields, plus each app server's `enabled` and its address's origin (`apiDoorShape`, called in `main.ts` on the plain answer). Keys, commands, env, headers, and the address's path or query never pass. The engine's Settings screens see only these fields. `config/defaults` returns the built-in defaults, no saved value (`config_env.py:95`). `config/schema` returns field definitions, no value (`:100`). Both kept.
- **4, notes.** The list's top comment no longer calls every line a read. Notes now say what runs or calls out:
  - runs a program: `terminal/backends` (docker), `local-models/hardware` (nvidia-smi), `computer-use/status` (cua-driver);
  - loads a provider's code: the memory provider config;
  - calls out: `model/options`, `model/info`, `recommended-default`, `update/check`; `elevenlabs/voices` sends the saved key; Hugging Face for catalog, search and files.
- **5, `search/files`.** It takes one `repo`, `owner/name` in letters, digits, `-`, `_`, `.`, with no `..`; anything else in the query refuses the call (`why: 'query'`).
- **For known issues (unchanged, as asked).**
  - **Note 7:** `hermes:saveGatewayFile` sends a window-given path to `fs/download` or `read-data-url` with no door. A driven window can make the engine read any file it can read and offer it in a native Save dialog. Nothing is written until the Owner picks a place.
  - **Note 8:** `connectionId` and `profile` choose a registered connection or Agent, never an address: a listed call can go to another Agent. `upload` builds a form with one file field, which no listed route takes. `passive` and `timeoutMs` only change timing.
- **Tests first.** 6 new, and the record test extended. The runs for findings 1, 2, 3 and 5 failed before the fix (9 failed), and pass now. **Existing tests changed:**
  - "listed lines": the two switches left, and the PATCH example gained a body;
  - "each line reaches the engine": sends each caller's body and query;
  - my new finding-2 test first said `/api/sessions/stats` was listed. Wrong: it is the engine's own route, refused.
- **Second look, finding A (send-back 2).** In `model/auxiliary`, `providers/custom-endpoints` and `model/options`, every `base_url` and every `api_url` (at any depth) passes as scheme, host, port and path only. Anything that is not an http(s) address passes as empty text (`apiDoorShape`, `ADDRESS_ROUTES`). **`api_url` is beyond the brief:** the options answer carries the own endpoints' address under that name (`model_switch_providers.py:1013`), not `base_url`. A key written inside the path itself still passes.
  - **Who reads them, and what they show after:** the engine Settings' helper models row (`aux-task-rows.tsx:110`) and the own endpoints list and edit form (`custom-endpoints-settings.tsx:74`, `:374`) show the address without user, password or query. Saving either is refused already. Joyfillia's Keys screen reads only names and models from options (`keys.ts:180`): no change.
  - **Tests first:** one test per route with a planted address failed before (3 failed) and passes now. One test checks that an answer with no address is unchanged. Also: a server named `__proto__` in the settings stays an entry. Code `2f4e89d060`. Electron `85 passed | 3 skipped (88)`. Typecheck, lint, joybot and the engine check: as below, rerun.
- **Commands** (`apps/desktop`): typecheck `EXIT 0`; lint `431 problems (0 errors, 431 warnings)`; electron `api-door door-key fs-ipc`: `6 passed`, `81 passed | 3 skipped (84)` (door-key's Windows-only tests); joybot: `181 passed`, `2269 passed`; engine check: nothing. Code `fa5e22f467`, files `api-door.ts`, `api-door.test.ts`, `main.ts`. **Next change:** easier: a new change line fails a test until its body is named.

## Verification

**Slice 0, checked by the orchestrator on Windows, 29 November 2026** (the worker's branch with `main` merged, in the verification checkout; the same `apps/desktop/electron` tree as the merge, compared by hash).

- `pnpm exec vitest run --project electron electron/api-door electron/fs-ipc`: 51 passed. `pnpm run typecheck`: exit 0. `pnpm run lint`: 431 problems, 0 errors (the baseline's warnings). Bundle built. The engine check prints nothing. Not run again: our own screens' tests and the add-on's tests (slice 0 touches neither).
- The diff, read: three new files under `apps/desktop/electron/`, 8 lines in `main.ts` with two `JOYBOT:` comments, the routes document and this brief. No dependency, no test weakened, no secret, nothing refused yet.
- **The record on the real app** (the second app, its own data, started from that tree). Start-up, Home, Loops, Brain, Roadmap, Inbox, Library, Your account, AI accounts, The Vault, Connected apps, Plugins, both Settings screens and an open session. `desktop.log` holds 13 `[api-door] not on the list` lines, none with a value:
  - at start-up: `GET /api/model/info`, `GET /api/config/defaults`, `GET /api/audio/voice-live/status`, `GET /api/profiles/sessions/sidebar`, `POST /api/sessions/owner-backfill`, `GET /api/cron/jobs`, `GET /api/tools/terminal/backends`
  - opening a session: `GET /api/sessions/{session_id}/timeline`
  - the engine's Settings screen: `GET /api/config/schema`, `GET /api/audio/elevenlabs/voices`, `GET /api/model/auxiliary`, `GET /api/model/moa`, `GET /api/delegation/routing`
  - None of the four left off on purpose appeared. Not walked: every tab inside the engine's Settings (a second walk hung and was stopped), sending a message, saving a setting. Slice 1 must expect more lines there; the guess of 10 to 25 holds so far.
- Merged to `main` on 29 November 2026. Slice 1 (refusing) is next: each of the 13 gets its caller's file and line and the answer "what does a driven window gain", then is added or left refused.
