# Stage 6, Plugins: the plan

Status: **written on 23 November 2026; corrected the same day after the second reading (brief 050; what changed is listed at the foot of the design).** It follows [the design](stage-6-design.md) and stands on [the ground](../engineering/stage-6-ground.md). Stage 6 is tier 3 as a whole: other people's code runs inside the app, it adds a door to the guard, it installs software and it fetches from addresses the Owner gives. Each phase still says its own tier.

## How every phase is worked

Each phase is cut into briefs in `docs/process/briefs/`, one per worker, each with a board row. A brief's "Done when" is a command, and for anything on screen a picture of the real app beside its drawing. The orchestrator runs every check again before a result counts. A phase ends with the fast loop of `CLAUDE.md`; the stage ends with the full run. A choice the Owner would have been asked is made, written in the ledger and shown at the end.

The fast loop, from `apps/desktop` unless said:

```
pnpm run typecheck
pnpm run lint
pnpm exec vitest run --project ui src/plugins/joybot
& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider     (from the root)
git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"   (from the root; prints nothing)
```

Where the rules live, so that builders working at once do not collide:

| Rule | The one module that owns it |
|---|---|
| The box: who a session is (fixed on attach, for the plugin and the draft families), the webview's settings, the permissions, the proxy and the network wall, the sandbox-fallback pause, serving the paths of `files.json`, the door's stamp of who is asking, its door key and its limits | `apps/desktop/electron/joyfillia-plugin-box.ts` (new) |
| The kit: `joyfillia.js` (one copy, served by the box at `/kit/`) and its `qr` and `icons` services | `apps/desktop/electron/joyfillia-plugin-kit.ts` (new, imported by the box file, no further marked line) |
| Plugins found in the engine app's own plugins folder start switched off | `apps/desktop/src/contrib/runtime-loader.ts`, one marked line (ledger, 23 November 2026), phase 1 |
| What a plugin is: the manifest (its host rules included), the files allowed, `files.json`, staging, install, copy, update (changed actions reset), remove, the maker | `joybot-engine/addon/joybot/plugin_shelf.py` (new) |
| A plugin's data (a draft's kept apart), the waiting actions, the shape of an answer, the one framing function for everything a plugin wrote that reaches an Agent, the door key, and the judging of `plugin_use` | `joybot-engine/addon/joybot/plugin_door.py` (new) |
| Fetching a plugin from a link, and the rules of its address | `joybot-engine/addon/joybot/plugin_link.py` (new), on the safe git runner of `history.py` |
| Plugins on screen: the tab, the box element, the menu, the Plugins page, the install sheet | `apps/desktop/src/plugins/joybot/plugins/` (new folder) |
| The first set | `joybot-engine/addon/joybot/first_set/<id>/`, one folder per plugin |
| The starting points | `joybot-engine/addon/joybot/plugin_starts/<kind>/` |

**Files more than one phase touches**: `joybot-engine/addon/joybot/VERSION`, `store.py`, `dashboard/plugin_api.py` and `__init__.py`; `plugin_shelf.py` (2, 6, 7, 8b); `plugin_door.py` (3, 4, 6, 8a); `guard.py` (4, 6); `electron/joyfillia-plugin-box.ts` and its test (1, 3, 8a, 8b); `shell/ToolPanel.tsx` and `ui/shell.css` (5a, 10, 11; 10 and 11 start together, so the second to merge takes the first in); `plugins/Shelf.tsx` (5b, 7); the plugin's `i18n` (5, 6, 8a, 10, 11). Each phase adds its own block and raises VERSION; the orchestrator merges in the order of the graph at the foot, and the later branch takes the earlier one in before its check. The engine app's files are touched only by phase 1, with three marked lines: two in `apps/desktop/electron/main.ts` and one in `apps/desktop/src/contrib/runtime-loader.ts`.

**The installed layout**, fixed now so that phases 1 and 2 can start together: a plugin's installed files are in `<data folder>\joybot\plugins\<id>\<version>\`, with `files.json` beside them (`{"files": [{"path": "index.html", "size": 1234, "sha256": "…"}]}`, paths with `/`, every installed file and nothing else), and `<data folder>\joybot\plugins\<id>\current.json` names the version in use (`{"version": "1.0.0"}`), both written by the shelf only. The shelf stages an install in `<data folder>\joybot\plugins\.staging\<token>\` and moves it into place on the yes. A draft box serves `<data folder>\joybot\plugins\.drafts\<workspace>\<id>\`, with its own `files.json`, on the partition family `joyfillia-draft-<id>-<workspace>`; installed plugins use `joyfillia-plugin-<id>-<workspace>`. The door key is `<data folder>\joybot\plugins\.door-key`, written by the add-on (phase 3). The box reads these and writes nothing.

## Phase D. The four drawings

The install sheet, New plugin, the preview board and comments on a page, drawn in the Owner's design file from the descriptions in the design, saved to `design/screens/` with the next free numbers (stages 4 and 5 draw at the same time, so numbers are given when drawn), and listed in `design/README.md`.

| | |
|---|---|
| Owner | `design/screens/`, `design/README.md` |
| Files | four new pictures; `design/README.md` |
| Check | each picture beside its description in the design; every word on it is in the description |
| Tier | 1 |
| Model | the orchestrator, Fable 5.2, medium (the design file is opened on this computer) |
| Review | the orchestrator's own reading against the description; a recorded design counts as the Owner's yes (ledger, 23 November 2026) |
| Waits on | nothing |
| Without the real app | yes |

## Phase 1. The box

The main-process file that walls a plugin, as "The box it runs in" of the design says: for partitions of the families `joyfillia-plugin-<id>-<workspace>` and `joyfillia-draft-<id>-<workspace>`, its own `will-attach-webview` listener that overwrites the guest's preferences, cancels any `src` but `joyfillia-plugin://<id>/` of an installed plugin (or a waiting draft), and records the session's identity in a `WeakMap`; every permission refused by the request, check and device handlers, except `clipboard-sanitized-write`; `will-download` cancelled; pop-ups refused; navigation away refused; a proxy that leads nowhere except the allowed hosts, and `disable_non_proxied_udp`; every request refused except the plugin's own scheme and https on 443 to an allowed host whose resolved address is not loopback, private or link-local; the scheme handled by `session.protocol.handle` on each plugin session, serving only the paths of `files.json` (the kit's `/kit/` path is reserved for phase 3), with the content policy header and `X-DNS-Prefetch-Control: off`; nothing opened while `windowsSandboxFallbackActive` is set; the door at `/door/<verb>` reading the plugin, the Workspace and `draft` from the recorded identity, with its limits (30 calls a second, 2 MB a call, `files.save` 25 MB). One marked line in `main.ts` starts it and hands it the window, the add-on's caller and the sandbox flag; one marked line adds the scheme to the privileged list (`main.ts:1804`) with exactly `standard`, `secure`, `supportFetchAPI`. One marked line in `src/contrib/runtime-loader.ts` starts every plugin of the engine app's own plugins folder switched off (`readFolderIdentity`, `runtime-loader.ts:679`), provided Joyfillia's own bundled screens are not affected. A hostile test plugin under `electron/joyfillia-plugin-box-fixture/` tries every way out.

First slice, before anything else: the hostile fixture opened in a bare webview of that partition on the real app, with the wall in place, Electron's net log on (`--log-net-log` or `netLog.startLogging`), and a server listening on this computer that logs every request, with a listener for WebRTC's traffic (UDP and TCP) beside it; then the **positive control**: the same fixture with the listener's host in its reach must be seen by the listener and the net log, or the measuring proves nothing. The slice also settles whether the one start line can hand over the window, the add-on's caller and the sandbox flag, none of which `main.ts` exports. **If the wall cannot hold without more than the three marked lines, the phase stops and reports** (the brief's stop rule).

| | |
|---|---|
| Owner | `apps/desktop/electron/joyfillia-plugin-box.ts` |
| Files | `electron/joyfillia-plugin-box.ts`, `electron/joyfillia-plugin-box.test.ts`, `electron/joyfillia-plugin-box-fixture/` (the hostile plugin), `electron/main.ts` (two lines, each with `JOYBOT:`), `src/contrib/runtime-loader.ts` (one line with `JOYBOT:`) and a new test beside it |
| Check | `pnpm exec vitest run --project electron electron/joyfillia-plugin-box.test.ts`: the wall refuses http, ws, another plugin's scheme, `file://`, `data:` navigation, a host not allowed, an allowed host on another port, an allowed host resolving to `127.0.0.1` or a private address, and a redirect off an allowed host, and lets through the own scheme and an allowed host; a partition name that is not of the two families gets nothing; an attach with `preload`, `nodeintegration`, `allowpopups`, `disablewebsecurity` or another `src` is overwritten or cancelled; the privileges are exactly `standard`, `secure`, `supportFetchAPI`; the scheme's handler is on the plugin sessions and not on the default session; only paths in `files.json` are served (`..`, `%2e%2e`, a drive letter, a back-slash, `nul.js`, `con`, `a.js:x`, `a.js.`, `PROGRA~1` and any unlisted path refused); the door's id comes from the recorded session even when the request or the URL names another, and a draft's says `draft`; the 31st call in a second and a 2 MB + 1 body are refused; with the sandbox flag set no box opens; `clipboard-sanitized-write` is granted and every other permission refused, by all three handlers. The runtime loader's new test: a plugin in `desktop-plugins` inventories switched off, and Joyfillia's own bundled screens still load. On the real app: the fixture opens, every one of its tries is refused (fetch, socket, outside picture, CSS `url()`, `dns-prefetch` and `preconnect` links, WebRTC over UDP and over TURN on TCP, navigating itself away, `window.open`, `alert`, clipboard reading, camera, USB, a nested frame, a download), its press copies a text, the net log shows **no** request and no name lookup from its session, the listeners have logged nothing, and the positive control was seen. `git grep -n "JOYBOT:" -- apps/desktop/electron/main.ts apps/desktop/src/contrib/runtime-loader.ts` shows the three new lines and no other new one; no file built into the app imports the fixture (`electron-builder.config.cjs:114` ships `dist`, `assets`, `public` only). A picture of the fixture's own list of refusals |
| Tier | 3 |
| Model | Opus 5.5, high |
| Review | a security review by a different model (Fable 5.2, high), with the threat model of the design as its list; then the orchestrator runs the fixture again himself |
| Waits on | nothing |
| Without the real app | the unit tests, yes; the check, no: the fixture must run on the real app |

## Phase 2. The shelf

`plugin_shelf.py`: reading and checking a manifest (every rule of the contract's tables, the host rules of `reach.network` included), the files allowed and their caps, refusing links and junctions, names Windows treats specially and a file at `kit/`; staging a folder (copy the allowed files to `.staging\<token>\`, check and hash them there) and installing exactly the staged copy into the installed layout, with its `files.json` and the maker from the source (stored as the source: the first set, a Workspace, or a link's host and owner; shown as "Joyfillia", "Made in <Workspace>" or the host and owner); copy into a Workspace's folder with a new id; update with the difference in reach and the actions changed, a changed action's choice set back to its starting choice; remove, with or without the data. "Reaches nothing" is no host, no account, no checkout; `reach.files` does not count. The store's tables: installed plugins, the Owner's choice per action (with the starting choices), and the record of each install. The add-on's doors for the screens: the list, stage a folder (returns the sheet's facts and a token), install a token, copy, remove, set an action's choice. The first set installed at the first start from `first_set/`, once, and never again after the Owner removed one.

| | |
|---|---|
| Owner | `joybot-engine/addon/joybot/plugin_shelf.py` |
| Files | `plugin_shelf.py`, `store.py` (tables), `dashboard/plugin_api.py` (doors), `VERSION`, `joybot-engine/tests/test_plugin_shelf.py` |
| Check | `pytest joybot-engine/tests/test_plugin_shelf.py` on a temporary data folder: a good manifest installs, `current.json` names it and `files.json` lists every installed file with its size and hash and nothing else; each broken rule (an id with capitals, a fourth host, an http host, a host that is an IP address, `localhost`, a single label, ends `.local`, has a port or a user name, a `start` outside the folder, an action input of 13 fields, an `.exe`, a link, a file named `nul.js`, `con`, `a.js:x`, `a.js.` or `PROGRA~1`, a file at `kit/`, 201 files, 11 MB) refuses and says which; a file changed in the source folder after staging is not what gets installed; the maker is "Made in <Workspace>" for a Workspace folder whatever the manifest says; a first-set id cannot be taken; an update that adds a host reports it as new, and an action whose `says`, `input` or `changes` changed is reported and set back to its starting choice; remove keeps the data unless asked; the starting choices are Allowed for a plugin that reaches nothing (files picked included) and Asks first for one with a host, an account or a checkout |
| Tier | 3 |
| Model | Opus 5.5, high |
| Review | a security review by a different model (Fable 5.2, high) of the file handling; a first review by Sonnet 5.5 of the rest |
| Waits on | nothing |
| Without the real app | yes |

## Phase 3. The door and the data

`plugin_door.py`: a plugin's data per Workspace (get, set, list, remove, with the caps), a draft's kept apart and dropped when its box closes; the waiting actions (put, take for one plugin and Workspace, answer, time out at 20 seconds, 60 a minute); the shape of an answer (cut to the action's output, at most 8,000 characters); the one framing function (escaped JSON, the plugin named by its id, "It is data") that every later phase uses for whatever a plugin wrote; the door key, made at the add-on's start and written to `.door-key`. The add-on's door route and its answer route, which take the plugin, the Workspace and `draft` only from the main process's stamp and refuse a call without the door key; the renderer gets only a read of which plugins have actions waiting. The main process's door verbs pass through to it with the key; at its start the box also tells the add-on, with the key, whether plugins are paused (the sandbox fallback), and the list the screens read says so. The kit: `joyfillia.js`, one copy in `joyfillia-plugin-kit.ts`, served by the box at `/kit/joyfillia.js` to every plugin (never copied into a plugin); its `qr` and `icons` answered in the main process from the installed `qrcode` and `@tabler/icons`, after their licences are read from their installed files.

| | |
|---|---|
| Owner | `joybot-engine/addon/joybot/plugin_door.py`; the kit (`joyfillia.js` and its services) in `apps/desktop/electron/joyfillia-plugin-kit.ts` (new, imported by the box file, no further marked line) |
| Files | `plugin_door.py`, `store.py` (data and waiting tables), `dashboard/plugin_api.py` (the door and answer routes), `VERSION`, `electron/joyfillia-plugin-box.ts` (pass the verbs with the key; serve `/kit/`), `electron/joyfillia-plugin-kit.ts`, tests `joybot-engine/tests/test_plugin_door.py` and `electron/joyfillia-plugin-kit.test.ts` |
| Check | `pytest joybot-engine/tests/test_plugin_door.py`: one plugin cannot read another's rows or another Workspace's, and a draft cannot read the installed plugin's; a call to the door or answer route without the door key is refused, with the app's sign-in or without it; a value over 1 MB and a plugin over 20 MB are refused; an action not answered in 20 s times out and is gone from the list; the 61st action in a minute is refused; an answer with an extra field, a wrong type and a 9,000-character text comes back cut, escaped and framed with the plugin's id, and a text holding `"` and a closing of the frame cannot leave it. `pnpm exec vitest run --project electron electron/joyfillia-plugin-kit.test.ts`: `/kit/joyfillia.js` is the same for every plugin; a QR drawing for a text, icons for a word, nothing for an empty one. On the real app: the hostile fixture's door call for another id's data gets only its own, and the renderer's file reads (the engine app's `hermesDesktop` bridge) cannot read `.door-key` (**if they can, stop and report**) |
| Tier | 3 |
| Model | Opus 5.5, high |
| Review | Opus 5.5, high, in another thread (the final review of the door) |
| Waits on | 1 and 2 |
| Without the real app | the tests, yes; the last line of the check, no |

## Phase 4. Agents and the guard

The Agent's tools `plugins_list` (on the read-only list, `READERS` at `guard.py:652`; what it returns of a plugin's own words passes the framing function of phase 3) and `plugin_use`, added to the add-on's tool list (`__init__.py:202`). The guard asks `plugin_door.judge` for `plugin_use` and acts on refuse, ask or go, with the card naming the plugin, the action and the whole input; an input over 4,000 characters as JSON is refused for a plugin with a host, an account or a checkout; "Asks first" is refused in a Task, a run nobody watches and with approvals off; a read-only Agent is refused an action that changes or a plugin with a host.

| | |
|---|---|
| Owner | `plugin_door.py` (the judging); `guard.py` only calls it |
| Files | `__init__.py`, `guard.py`, `plugin_door.py`, `VERSION`, `joybot-engine/tests/test_plugin_guard.py` |
| Check | `pytest joybot-engine/tests/test_plugin_guard.py`: Allowed goes, Asks first raises one card with the plugin's id and the whole input, Not allowed is refused, a wrong input is refused before any card, an internet plugin's input of 4,001 characters is refused, a Task's Asks first is refused, read only is refused a changing action and allowed `list_cards` and `plugins_list`, a description in `plugins_list` that holds an instruction comes back escaped inside the frame, a reached Budget refuses first. On the real app: an Agent's `plugin_use` on the Board, set to Asks first, waits on the Approvals screen; a picture |
| Tier | 3 |
| Model | Opus 5.5, high |
| Review | a security review by a different model (Fable 5.2, high); the guard is the wall Approval stands on |
| Waits on | 2 and 3 |
| Without the real app | the tests, yes; the last line, no |

## Phase 5. Plugins on screen

Three slices, each its own brief:

- **5a. The tab and the box.** The Plugins button and its menu in the bar; `Tool` gains `plugin`; a plugin open in the panel under its name and maker, as tabs, with Stop; `Box.tsx`, the webview with the partition and the scheme; boxes opened out of sight for a waiting action (the list looked at every 2 seconds while the window is open), closed when idle for a minute and at the latest 10 minutes after opening, shown meanwhile by a dot on the Plugins button and a line with Stop in its menu; the tab's title is the manifest's name, never the page's; while the app runs without its sandbox, the menu says plugins are paused.
- **5b. The Plugins page.** The page at `/plugins`, one row per plugin, its reach chip, Open, Copy to change it, the "…" menu, and per action the three-way choice; the line "Plugins are paused…" while the app runs without its sandbox.
- **5c. The install sheet**, as drawn, for install and update, shown from a staged token of the shelf, with what is new in reach and which actions changed.

| | |
|---|---|
| Owner | `apps/desktop/src/plugins/joybot/plugins/` |
| Files | `plugins/Box.tsx`, `plugins/PluginTabs.tsx`, `plugins/Shelf.tsx`, `plugins/InstallSheet.tsx`, `plugins/api.ts`, each with its test; `shell/ToolPanel.tsx`, `shell/Bar.tsx`, `plugin.tsx` (the route), `i18n` |
| Check | `pnpm exec vitest run --project ui src/plugins/joybot`: the menu lists the installed plugins; a plugin opens as a tab with its maker and the manifest's name; Stop removes the box; a box out of sight closes after 10 minutes even when busy, and the button shows a dot while it runs; the page shows each action's choice and saves a change; the sheet lists exactly the manifest's reach, marks a new host and a changed action, and its Install sends the token it was shown. On the real app: the Notepad (or the fixture, before the first set) open beside a Session; a picture beside JF-01 and, for 5c, beside its drawing |
| Tier | 3 for 5a (it mounts the box); 2 for 5b and 5c |
| Model | Opus 5.5, medium for 5a; Sonnet 5.5, high for 5b and 5c |
| Review | 5a: Opus 5.5, high, in another thread; 5b and 5c: Sonnet 5.5, first review |
| Waits on | 5a: 1 and 3. 5b: 2. 5c: 2 and phase D |
| Without the real app | the tests, yes; the pictures, no |

## Phase 6. An Agent builds a plugin

The tools `plugin_start` (writes one of the four starting points into the Workspace's folder at `plugins/<id>/` and returns the contract in plain words), `plugin_check` (checks the folder with the shelf's rules, copies it to `.drafts` with its `files.json`, opens it in a draft box of the family `joyfillia-draft-<id>-<workspace>` with no reach and throwaway data kept apart from the installed plugin's, runs each declared action once with the Agent's example input, and returns every refusal and every page error through the framing function of phase 3) and `plugin_install` (an Approval card that opens the install sheet). The starting points for simple, talks to one service and paid; own account is written but refused by `plugin_start` until the Vault exists. "New plugin…" as drawn, and the drawing card above the message box (the draft box pictured, "Build it", "Change something").

| | |
|---|---|
| Owner | `plugin_shelf.py` (start, check, install); `plugin_starts/` for the templates; `plugins/NewPlugin.tsx` and `plugins/DrawingCard.tsx` on screen |
| Files | `plugin_shelf.py`, `plugin_starts/simple/`, `plugin_starts/service/`, `plugin_starts/account/`, `plugin_starts/paid/`, `__init__.py`, `guard.py` (`plugin_install` asks; `plugin_check` is a read), `dashboard/plugin_api.py`, `VERSION`, `joybot-engine/tests/test_plugin_build.py`, `plugins/NewPlugin.tsx`, `plugins/DrawingCard.tsx` with tests, `i18n` |
| Check | `pytest joybot-engine/tests/test_plugin_build.py`: each starting point written by `plugin_start` passes the shelf's check as it is; a folder outside the Workspace is refused; a draft of an installed id gets the draft stamp and none of the installed plugin's data; a page error holding an instruction comes back escaped inside the frame; `plugin_install` raises a card, stages the folder and installs nothing without the yes. `vitest` tests of the dialog and the card. On the real app: from New plugin…, an Agent asks once, shows the drawing card, builds a simple plugin, passes `plugin_check`, and after the yes it opens as a tab; pictures beside the drawing |
| Tier | 3 |
| Model | Opus 5.5, medium |
| Review | Opus 5.5, high, in another thread |
| Waits on | 2, 3, 4, 5a, 5c and phase D |
| Without the real app | the tests, yes; the check's walk, no |

## Phase 7. From a link, copy and update

`plugin_link.py`: an https git address and an optional folder; the address on port 443 to a named host (no IP address, `localhost`, single-label or `.local` name, user name; a redirect to another host refused, as `history.py`'s runner has no rule of its own for an unknown repository, `history.py:86-92`); one commit, depth one, no submodules, `GIT_LFS_SKIP_SMUDGE=1`, every program-running setting and hook off, through the runner `history.py` already uses; the fetched folder handed to the shelf's staging, and the yes installs that copy without fetching again; the commit kept for the sheet and for "Look for an update". ssh, local paths, `file://` and shares refused. Copy and update on the page.

| | |
|---|---|
| Owner | `joybot-engine/addon/joybot/plugin_link.py` |
| Files | `plugin_link.py`, `plugin_shelf.py` (take a fetched folder), `dashboard/plugin_api.py`, `VERSION`, `joybot-engine/tests/test_plugin_link.py`, `plugins/Shelf.tsx` (Install from a link, Look for an update) |
| Check | `pytest joybot-engine/tests/test_plugin_link.py`. The address rules are tested on their own: https to a named host passes; ssh, the scp form, `file://`, a drive path, a share, `git://`, `https://127.0.0.1/…`, `https://[::1]/…`, `https://10.0.0.5/…`, `https://localhost/…`, `https://intranet/…`, `https://nas.local/…`, a port other than 443 and `https://user@host/…` are refused before any fetch; a redirect to another host is refused; large files are not fetched. The fetch is tested on a git repository made in a temporary folder, reached through the test's own stand-in for the network step (the address check is not skipped: the stand-in is given an https address and maps it to the folder): a commit is fetched and installed with its id shown; a repository whose config names a hook or a filter runs nothing (a marker file is never written); an update with a new host reports it. On the real app: installing from a public https address is an outward step and is run only with the Owner's yes; until then it is reported "not run" |
| Tier | 3 |
| Model | Opus 5.5, high |
| Review | a security review by a different model (Fable 5.2, high) |
| Waits on | 2, 5b and 5c |
| Without the real app | yes, except the last line |

## Phase 8. Paid, and own account

- **8a. Paid.** The door's `checkout` verb (only with `reach.checkout`), "Pay the maker" drawn by Joyfillia, the address opened in the browser only on the Owner's press. An Agent has no way to it.
- **8b. Own account.** The box adds the Vault's key to requests to the one declared host, in the main process, out of the page's sight. `plugin_start` then writes the account starting point.

| | |
|---|---|
| Owner | 8a: `plugin_door.py` and `plugins/PayTheMaker.tsx`. 8b: `electron/joyfillia-plugin-box.ts` |
| Files | 8a: `plugin_door.py`, `electron/joyfillia-plugin-box.ts` (the verb), `plugins/PayTheMaker.tsx` with test, `i18n`, tests. 8b: `electron/joyfillia-plugin-box.ts`, its test, `plugin_starts/account/`, `plugin_shelf.py` |
| Check | 8a: `pytest` and `vitest` tests: `checkout` without `reach.checkout` is refused; the dialog names the maker and the host; nothing opens without the press. On the real app: a paid starting point's "Buy" shows the dialog. 8b: `pnpm exec vitest run --project electron electron/joyfillia-plugin-box.test.ts`: the key header is added for the declared host only, never for another, and the page cannot read it |
| Tier | 3 |
| Model | 8a: Sonnet 5.5, high. 8b: Opus 5.5, high |
| Review | 8a: Opus 5.5, high. 8b: a security review by a different model |
| Waits on | 8a: 3 and 5a. 8b: 1, 3 and **stage 5's Vault** |
| Without the real app | the tests, yes |

## Phase 9. The first set

Nine briefs, one per plugin, one worker each, all at the same time once phases 1 to 3 are on `main`. Each is a folder `joybot-engine/addon/joybot/first_set/<id>/` with its `plugin.json`, `index.html`, script and style, using only `/kit/joyfillia.js`, the kit's tokens and the faces and actions of the design's table. Reach: nothing, as the design defines it (no host, no account, no checkout); Data table and Pictures declare `reach.files`. Data: per Workspace through `data`.

| Brief | Plugin | Actions |
|---|---|---|
| 9.1 | Board | `list_cards`, `add_card`, `move_card` |
| 9.2 | Colours | `make_palette` |
| 9.3 | Icons (uses `kit.icons`) | `find_icons` |
| 9.4 | Data table | `list_rows`, `add_row` |
| 9.5 | Pictures (files picked by the Owner) | none |
| 9.6 | QR codes (uses `kit.qr`) | `make_qr` |
| 9.7 | Timer | `start_timer` |
| 9.8 | Notepad | `list_notes`, `read_note`, `add_note` |
| 9.9 | Timeline | `list_events`, `add_event` |

| | |
|---|---|
| Owner | its own folder under `first_set/` |
| Files | that folder only; a line in `joybot-engine/tests/test_first_set.py` naming it |
| Check | `pytest joybot-engine/tests/test_first_set.py`: its manifest passes the shelf's check, it declares no host, no account and no checkout, its id is a first-set id. On the real app: it installs through the shelf's first-start install, it opens as a tab, what was typed is still there after the app is closed and opened again, and each action answers once from an Agent; a picture |
| Tier | 2 (it runs inside the box and reaches nothing) |
| Model | Sonnet 5.5, medium |
| Review | Sonnet 5.5, first review, in another thread; the orchestrator looks at every picture |
| Waits on | 1, 2 and 3 to be built; 4 for its actions to be tried by an Agent; 5a to be seen as a tab |
| Without the real app | the manifest test, yes; the rest, no |

## Phase 10. The preview board

"One page" and "Board" in the preview's header; every open preview page side by side, at the size chosen for all, scaled to the panel's height; a frame's title makes it the one page.

| | |
|---|---|
| Owner | `apps/desktop/src/plugins/joybot/shell/PreviewBoard.tsx` |
| Files | `shell/PreviewBoard.tsx` and its test, `shell/ToolPanel.tsx`, `ui/shell.css`, `i18n` |
| Check | `vitest` tests: with three pages the board draws three frames; the size choice changes all three; a title press goes back to one page. On the real app: three pages open in a Session's preview, the board at each size; three pictures beside the drawing |
| Tier | 2 |
| Model | Sonnet 5.5, high |
| Review | Sonnet 5.5, first review |
| Waits on | phase D |
| Without the real app | the tests, yes; the pictures, no |

## Phase 11. Comments on a page

First slice: on the real app, does the engine's comment mode work inside Joyfillia's panel once its button is shown (`ui/shell.css:88-95` hides it)? Then "Comment" in the preview's header that drives the engine's own mode, the pins and cards in Joyfillia's look (styles only), the strip "N comments", "Send to <Agent>" and "Clear". Send puts the numbered comments and their pictures into the message box and sends nothing.

| | |
|---|---|
| Owner | `shell/ToolPanel.tsx` for the button and strip; `ui/shell.css` for the look; the engine's mode itself is used, not copied. **Stop and report if** driving it needs an edit outside the plugin: its state is private to the engine's preview pane (`useState`, `preview-pane.tsx:341-346`) and the only handle is its hidden button |
| Files | `shell/ToolPanel.tsx`, `shell/Comments.tsx` and its test, `ui/shell.css`, `i18n` |
| Check | `vitest` tests: the button turns the mode on and off; Send hands the comments to the message box and never presses Send. On the real app: three comments on a page go into the message box as three numbered lines and three pictures, and nothing is sent until the Owner presses Send; a picture beside the drawing |
| Tier | 2 |
| Model | Sonnet 5.5, high |
| Review | Sonnet 5.5, first review |
| Waits on | phase D |
| Without the real app | no: the first slice is a measuring on the real app |

## Phase 12. The end of the stage

The hostile fixture run again on the real app against everything built; every line of "How it is known to be done" in the design walked once and pictured; the full checks compared with the baseline; the pictures shown to the Owner; [what is built](../engineering/what-is-built.md) brought up to date.

| | |
|---|---|
| Owner | the orchestrator |
| Files | `docs/engineering/what-is-built.md` |
| Check | `pnpm run test:ui` and `pnpm run test:desktop:platforms` fail in no file that passed in the baseline; `pnpm run build` passes; the engine's folders are unchanged; `git grep -n "JOYBOT:" -- apps/desktop/electron/main.ts apps/desktop/src/contrib/runtime-loader.ts` shows the three new lines (two in `main.ts`, one in `runtime-loader.ts`) and no other new one |
| Tier | 3 |
| Model | the orchestrator, Fable 5.2, medium; a full `code-review` and a `security-review` of the stage's diff by Opus 5.5, high |
| Review | as above |
| Waits on | every phase before it, 8b excepted when the Vault is not built (then reported as waiting on stage 5) |
| Without the real app | no |

## The order and who builds

| Phase | Starts when these are on `main` |
|---|---|
| D, 1, 2 | nothing: **day one, together** |
| 10, 11 | D |
| 3 | 1, 2 |
| 5b | 2 |
| 5c | 2, D |
| 4 | 2, 3 |
| 5a | 1, 3 (and takes 10 and 11 in) |
| 8a | 3, 5a |
| 9.1 to 9.9 | 1, 2, 3 (4 and 5a to try their actions and see their tabs) |
| 6 | 2, 3, 4, 5a, 5c, D |
| 7 | 2, 5b, 5c |
| 8b | 1, 3 and stage 5's Vault |
| 12 | all of the above; 8b only if the Vault exists |

- **Day one, together:** D (the drawings), 1 (the box) and 2 (the shelf). They share no file.
- **As soon as D is drawn:** 10 and 11, which touch only the tool panel's preview and share `shell/ToolPanel.tsx`, `ui/shell.css` and `i18n` with each other and with 5a: the second of 10 and 11 to merge takes the first in, and 5a takes both in.
- **After 1 and 2:** 3, then 4, 5a and 8a; 5b after 2 alone; 5c after 2 and D. Phase 1 merges only when its net-log measuring and its positive control have passed on the real app (second reading, F1).
- **After 1, 2 and 3:** the nine of the first set at once. That is the stage's fan-out; with 10 and 11 it is more than the ten workers that may run at once on this computer (ledger, 23 November 2026), so it is cut into two runs of at most ten counting every worker then running, or sent to the cloud.
- **Last:** 6 and 7 (7 after 5b, whose `Shelf.tsx` it extends), then 12. 8b waits on stage 5's Vault and does not hold the stage.
- Every brief names its model and effort on [the board](../process/board.md). No phase is reviewed by the thread that built it; the security reviews of 1, 2, 4, 7 and 8b are by a different model from the builder's.
