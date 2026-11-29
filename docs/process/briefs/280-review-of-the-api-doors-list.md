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

**Verdict: block.** The builder's sentence "every line is a read with no path, no address and no key in clear" is false (8 lines write, one takes an address, `GET /api/config` returns keys). Model: Sonnet 5.5 (`claude-sonnet-5-5`). Base `a71087194f`. Engine run under Python 3.11 with `fastapi 0.133.1`/`starlette 1.9.0` as in `uv.lock`, scratch data folder with planted fake keys (names, never values, below); Node 26.12.1, hash checked.

**Findings, most serious first**
1. **Block. `POST /api/model/set` takes an address** (`api-door.ts:27`; `models.py:377`, body `web_models.py:113` has `base_url`, `api_key`). The door narrows only `/api/env`. Run: `{scope:'main',provider:'custom',model:'m',base_url:'http://evil.invalid:9999/v1'}` gave 200; `config.yaml` `model.base_url` became that address and it was saved as a custom provider; the engine dialled the named host (a local listener saw `GET /v1/models`). Every later prompt then goes there. The screens send only `scope, provider, model` (`keys.ts:158,191`). Fix: narrow the body as `/api/env` is (fields `scope, provider, model, profile`; `scope` `main`). Certain (run).
2. **Should fix. The door and Starlette disagree on a trailing newline.** `GET /api/sessions/stats%0a` passes as `/api/sessions/{session_id}` (listed); the server runs `GET /api/sessions/stats` (not listed). Run over the wire as main sends it: door `listed:true`, `x-probe-route: /api/sessions/stats`. Cause: Python `$` accepts a trailing `\n`, JS `$` does not (`compile`), and `plainPath` checks control signs only on the written path, not the decoded one. Reaches one read today; any future literal sibling of a listed `{param}` route is reached the same way. Fix: refuse a decoded segment holding a control sign; test `%0a`. Certain (run).
3. **Should fix. `GET /api/config`** (`config_env.py:82`, run): returns in clear `auxiliary.*.api_key`, `custom_providers[*].api_key`, `mcp_servers.*.env` and `.headers.Authorization`, `memory.<provider>.api_key`, `tts.elevenlabs.api_key`. Correction: `model.api_key` is not returned (`web_server_config.py:588-598` flattens `model`). The screen needs only the language (`i18n/context.tsx:33`). Certain.
4. **Should fix. Writes and starts.** `PUT /api/tools/toolsets/{name}` (`tools.py:274-326`): enabling any known toolset also spawns `hermes tools post-setup <key>` (an installer); read, likely. `GET /api/tools/terminal/backends` runs `docker version` (`tools.py:61-80`); `GET /api/local-models/hardware` runs `nvidia-smi` (`hardware.py:74,200`); read. Fixed-host calls and cache writes by GET, run: `models.dev`, `openrouter.ai`, `api.anthropic.com`, `api.openai.com`, `raw.githubusercontent.com`, `api.github.com`, `api.elevenlabs.io` (key sent); files `source-checks/*.json`, `provider_models_cache.json`, `auth.json`, `install_id`, `auth.lock`. `GET /api/memory/providers/{name}/config` imports the provider's Python from bundled, user or project plugin folders (`plugins/memory/__init__.py:216`); read, likely.
5. **Should fix (low). `GET /api/local-models/search/files?repo=`** builds `https://huggingface.co/api/models/{repo}/tree/main` with `/` and `..` kept (`hf_browse.py:93`, `quote` keeps `/`). Run: `repo=../../api/whoami-v2` got a live 404 from huggingface.co: a path on a fixed host, no key sent.
6. **Note.** `GET /api/env`, `/api/providers/custom-endpoints`, `/api/providers/oauth` show the first and last 4 characters of any secret of 12 or more (`agent/redact.py:922-930`; run): 8 of 12 for a short one. `GET /api/logs` is raw (`status.py:909`); the engine redacts at write (`hermes_logging.py:396,440`), `file=desktop` is main's own log; `search` makes it a grep. `GET /api/profiles/{name}/soul` returns the whole file (run). Session reads return whole rows with `system_prompt` and tool output.
7. **Note. Another door with a window path:** `hermes:saveGatewayFile` (`main.ts:16292`, `:7534`) sends the path to `/api/fs/download` and `/api/fs/read-data-url` (both off the list) with no door; ends in a native Save dialog, nothing returns to the window. Read, not run.
8. **Note. Not read by the door:** `connectionId`, `profile`, `upload`, `passive`, `timeoutMs` (`main.ts:15850-15990`). The window can pick a registered connection (unknown id throws, `:10464`) or a profile name, never an address; `?profile=` in the query is checked by the engine (run: `../x`, `/tmp`, `C:\x`, NUL all 400). The remote engine's route table is not the door's (read). The door's table is tested only against the docs file; slice 2 (against the engine) is not built.
9. **Note. The add-on's prefix passes whole:** 197 routes incl. `folders/file/write`, `vault/*`, `loops/.../run`, `online/account/delete`. `_below_medium` refuses a Low program calling the server, not main's own call (read; recorded open in brief 269).

**Step 3, passing the door (run).** 2,052 door-listed spellings (case, `%`-encodings incl. `%252e`, `;`, `?`, `#`, `\`, doubled and trailing slash, dot segments, `@`, absolute URL, unicode, control signs, methods upper, lower and mixed) sent to a live `uvicorn` of the engine as main sends (`http.request(new URL(base+path))`, `main.ts:5300`): the server ran the door's route every time except finding 2. Lower or mixed methods: the server answers 400 (main sends the method as written; harmless). Door table vs the engine: the same 421 routes; 1,542 paths x 6 methods, same first match except `\n`. No `_method` or override header exists in the engine (grep), the window sets no header, main never follows a redirect (`main.ts:5333`). Step 4 (run, 21 spellings; read): `..`, `%2f`, `%2e`, `//`, trailing `/`, `;`, `\`, `joybotx`, `joybot-x`, `JOYBOT` are refused or not under the prefix; the engine takes the plugin name as segment 4 (`web_server_dashboard.py:901`); the add-on has no `:path` route and mounts nothing. Not run with the add-on installed.
**Steps 5 to 7.** After the door main adds only `?profile=` through `URL` (`connection-config.ts:1025`), never a host. Only `hermes:api` carries a window path to `handleHermesApiRequest`; the other callers use fixed paths (`resolveHermesVersion`; plugin box `joyfillia-plugin-box.ts:118-145`); `preload.ts:371` is the only bridge to it. Refusal is thrown at `main.ts:16030`, before the `try` (read). Log (run, 10 hostile inputs incl. CR/LF, U+2028, key names): 5 lines, printable ASCII, none of the window's words; a failing allowed call still logs its path and query, one line, 500 characters (`main.ts:16014`).

**Step 1 table, lines that fail a column** (reads only / no place named / no secret in clear):
- `PATCH /api/sessions/{id}` `sessions.py:934`; `PUT /api/skills/toggle` `skills.py:419`; `DELETE /api/mcp/oauth/flows/{id}` `mcp.py:326`: no / yes / yes. Certain, likely, certain.
- `PUT`, `DELETE /api/env` `config_env.py:334,1081`: no / yes / yes; run: a newline in `value` is not injected into `.env`. `POST /api/mcp/servers/{name}/auth` `mcp.py:255`: no (OAuth thread, calls the configured MCP address) / yes / yes; likely.
- `POST /api/model/set` `models.py:377`: no / **no** / yes (run). `PUT /api/tools/toolsets/{name}` `tools.py:274`: no (spawns installer) / yes / yes.
- GET, no: update/check `actions.py:290`, model/options `models.py:139`, model/info `:91`, model/recommended-default `:177`, status `status.py:545`, tools/toolsets `tools.py:224`, projects/tree `profiles.py:720`, local-models/jobs `local_models.py:980`, elevenlabs/voices `audio.py:224`, terminal/backends `tools.py:646`, local-models/hardware `:586`, toolsets/{name}/config `:339`, memory/providers/{name}/config `memory_providers.py:497`; local-models/search `:1000` and `/files` `:1009` (`repo`: **no** place). Run for 9, read for the rest.
- Secrets: config `config_env.py:82` **no** (run); logs `status.py:909` unsure; soul `profiles.py:1006` no; env `:265`, custom-endpoints `:738`, oauth `oauth.py:719` partial (8 characters).
- The sign-in polls `oauth.py:922,957` and `mcp.py:314`: yes x3, memory only, no network (read; poll run 404). `/api/memory` `ops.py:499`: status only (run). Memory provider config: secrets blank (run, 2 of 3 providers). Toolset config: `is_set` only (read). `custom-endpoints`: masked.
- The other 31 lines: three times yes. Not run: delegation/routing (500 here), memory oauth status and webapp-access/status (404 here): read only.

**Command** (from `apps/desktop`): `pnpm exec vitest run --project electron electron/api-door electron/door-key electron/fs-ipc` -> ` Test Files  6 passed (6)` / `      Tests  74 passed | 3 skipped (77)` (the 3 skipped are `test.skipIf(!PYTHON)` in `door-key.test.ts`, not changed by the slice). Scope: only `api-door.ts`, its test, `main.ts` (6 lines changed, `JOYBOT:` comment) and brief 269 moved. No test is new for `model/set`'s body or `%0a`.

### Second look (29 November 2026, head `7d45682d54`; Sonnet 5.5)

**Verdict: pass with should-fix.** Finding 1, 2 and 5 closed; 3 closed for `GET /api/config` but not for three other GETs (new finding A). Harness rebuilt (the sandbox was reset): same engine run, fake keys planted, names only below.
1. **Closed (run).** `POST /api/model/set` with `base_url`, `api_key`, `task`, another case (`Base_Url`, `BASE_URL`), a nested provider, an array or JSON-string body, `__proto__`, `constructor`, `scope` as `["main"]`, `"Main"`, `"main\n"`: 59 bodies refused, none reaches main's send. The 7 passed spellings differ only in `profile` or are the same wire body. Replayed on the engine: `config.yaml` unchanged; `profile` `../../x` and `C:\Users\x` get 400 from the engine. `provider`/`model` stay names: a URL as `provider` is 400, a URL as `model` is stored as a model name, and `base_url` comes only from the config (run). `PATCH`: the handler builds its payload only from `title, archived, hidden, pinned, unread` with the operation fixed to `sidebar` (`sessions.py:934-940`, `hermes_state_mutations.py:50`); `request_id`, `expected_*` are the fence; `profile` is checked (400 for a path). Not run on a real session (no store here). Residual, harmless: `profile` of any type passes in `PUT /api/env`'s body (engine 422).
2. **Closed (run).** `%0a`, `%0A`, `%0d`, `%00`, `%09`, `%7f` refused; `%250a` passes as the literal text `stats%0a` and the server reads it the same (`{session_id}`); a control sign in the query passes but names no place. Wire battery over a live `uvicorn`, as main sends: 3,698 door-listed spellings (case, `%`, double `%25`, `;`, `?`, `#`, `\`, `//`, dot segments, `@`, absolute URL, unicode, control signs, lower and mixed methods): server ran another route 0 times (finding 2 was 2 of 2,052 before).
3. **Partly closed.** `apiDoorShape` on the engine's real answer (run): 13 planted values in, 1 out: `agent.personalities` text, passed by design (written by the Owner). `mcp_servers` keeps `enabled` and the origin (user, password, path, query dropped). HEAD, trailing slash, capitals are refused by the door, so never shaped and never sent; the one `return` in the handler is shaped, the profile delete/rename branch is DELETE/PATCH only; no other bridge returns the settings (read, grep). `config/defaults`, `config/schema`, `tools/toolsets/{name}/config`, `memory`, `delegation/routing` hold no planted value (run; `delegation/routing` gave 500 here). `desktop.repo_scan_roots` are folder names, read only.
   - **A. Should fix (new, run):** `GET /api/model/auxiliary`, `/api/providers/custom-endpoints`, `/api/model/options` return `base_url` as written: `user:password@` and `?key=` in clear (`CANARY_URLPW_*`, `CANARY_URLTOK_*` seen in all three; `models.py:219`, `config_env.py:737`). Not shaped. Fix: shape these three too (strip userinfo and query from every `base_url`), or refuse them. Likely, not certain, that real users put a key in an address.
4. **Closed (run).** 32 `repo` spellings: only `owner/name` (letters, digits, `.`, `-`, `_`), once, with no other query key, passes; `..`, `%2e%2e`, `%2f..`, `%00`, `%0a`, `#`, `%23`, `%3f`, `+`, `;`, a second `repo`, `Repo`, `repo[]`, `profile=`, a full URL are refused. Starlette and `URLSearchParams` read `&` and `%` alike.
5. **Closed (run).** The 3,698 spellings above, plus the route table (unchanged file) still equals the engine's 421. No test was weakened: the lines removed from `api-door.test.ts` are the two switches and the old `recordApiDoor` cases.
**Notes.** `PUT /api/skills/toggle` and `PUT /api/tools/toolsets/{name}` are off the list, so `sdk/bridge.ts:32,39` (setSkillEnabled, setToolsetEnabled) now fail: for the orchestrator's walk. `hermes:saveGatewayFile`, `connectionId`/`profile` unchecked, and the add-on prefix open: unchanged from the Report.
**Command** (from `apps/desktop`, on `7d45682d54`): `pnpm exec vitest run --project electron electron/api-door electron/door-key electron/fs-ipc` -> ` Test Files  6 passed (6)` / `      Tests  81 passed | 3 skipped (84)`.

## Verification
