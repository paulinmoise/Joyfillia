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

Tier 3, turn-based. Run and read on 27 November 2026, on `main` (`4f5cf5dc78`). "Run": a call over the real `/api/ws` of the engine's own gateway, on a scratch `HOME` and data folder with the add-on installed by `install.py`, a ticket minted as main's script mints it (purpose `interactive`, scope `host`, `local-gateway-python.ts:43-44`), and a stand-in model on the loopback. "Read": the code only. Not run: Windows, Low, the real app. Every run is a row in [the main socket's methods](../../engineering/the-main-socket-methods.md#what-was-run).

**1. Run it.** The claim holds; 269's count did not. `shell.exec` ran `id; pwd; echo > <outside>` as the engine's own user, in the session's folder, and wrote outside it (run). The caller picks the folder: `session.create` took any `cwd`, the data folder too (run). There, `shell.exec` renamed `plugins/joybot` (run) and made `joybot-low-off`, which the add-on reads as Low off (run, `low.py:101-112`). The child is plain `subprocess.run(shell=True)` (`session_shell.py:62-70`, read). It goes through none of the guard's hooks, no Low launcher, no card, and leaves no record in the data folder (run). The pattern list (`session_shell.py:51-53`) refused `rm -rf`, `python3 -c …rmtree`, `find -delete` and `base64 -d | sh` (run). A two-line script written with `printf` and run with `python3 t.py` passed it and deleted the folder (run). So did `cat .env`, and `nohup sleep 300 &` outlived the call (run). `cli.exec` is not one of the 111 handlers of the session authority. It is reached by the legacy fallback (`tui_gateway/ws.py:403-409`, read) and ran the engine's command line with credentials inherited (run; `methods_tools.py:445-462`). Its block list reads only the first two words, so `-p default gateway status` passed (run). `cli.exec config set approvals.mode off` wrote the setting; an Agent's `rm -rf` then ran with no card (run). The same with `config.set yolo on` on one session (run). `plugins.manage toggle joybot off` disabled the add-on from the next start (run).

**2. The whole list.** [The main socket's methods](../../engineering/the-main-socket-methods.md): 290 names from the engine's own tables, 274 reached with the window's ticket (run, by script). Each row has its road, handler file and line, its callers in the window (by script) and its kind (read). The two scripts are on the page. P (starts a program or an Agent) 35, W (writes a file or setting) 53, A (answers a card) 9, K (key or private data) 10, O (sends out or spends) 30. Among them: `shell.exec`, `cli.exec`, `plugins.manage` (git-clone install), `skills.manage`, `mcp.servers.add`, `cron.manage`, `browser.manage`, `display.start`, `model.save_key`, `vault.preview.fill`, `vault.unlock`, `profiles.configure`, `tools.configure`, `rollback.restore`, `diagnostics.share_nous`, `billing.charge`, and the answer frames to the engine's `sudo` and secret prompts (`session_controls.py:292-296`). Not complete: names built at run time; the E column (the engine's chat and shell) is by name only.

**3. Approval cards: yes, the most serious line.** An Agent's turn called `rm -rf <outside>`. The engine raised its card (`approval.request`). The same socket sent `approval.respond` `once`, and the folder was deleted (run). The guard's own cards are the engine's card (`guard.py:1535`, read, not run). End to end, a program at Low that runs code in the window (known issues, brief 252) does this. It calls `getGatewayWsUrl` (`preload.ts:73`). It makes a session anywhere, sends an Agent a prompt, answers every card the Agent raises `once` (or `always`, which keeps that kind of command allowed from then on), or switches cards off (`config.set yolo`; `cli.exec … approvals.mode off`). Or it skips the Agent and uses `shell.exec`. With cards off, the guard still refuses a send outside the Company (`guard.py:858-874`, read). A card answered `once` lets it through.

**4. Where a check can stand.**
- **(a) Main owns the socket.** Main dials `/api/ws` itself (Node's own `WebSocket`, Electron 44, no new dependency) and keeps the ticket. The window gets a port (a `MessagePort`) that looks like a socket. Main checks each frame from the window and passes the engine's frames back unread. The window dials in one function, `openGatewaySocket` (`api/canonical-protocol.ts:12`), used by 7 files; that function and `getGatewayWsUrl` move. Streaming adds one hop per frame (the engine batches tokens, `ws.py:219`); measure on the second app. It closes every refused method for the window and leaves the window no ticket to dial with. The engine's next release: a renamed method is refused and its screen shows its own error. A new one is refused until listed. **Recommended.**
- **(b) The add-on wraps the handler** in the engine's process. It would have to patch two engine functions in memory: `AuthorityConnection.dispatch` and, for the legacy road, `tui_gateway.ws._dispatch_request`. `_OnlyFromTheApp` cannot do it, because this road never reaches the web app it wraps (`run_api.py:493`, `:529-538`, read). The wrapper sees every client with the same rights (the engine's command line, schedules, board workers), so it cannot tell the window's frames from theirs. And it fails open when a name changes. It is the only place that would also catch a ticket a program minted itself.
- **(c) A ticket scope.** No. The purposes are fixed sets; `interactive` is the only one that opens a chat, and it carries `control` and `approve` (`runtime_bootstrap.py:9-22`, read). `scope: profile` narrows which profile, nothing else.
- **(d) A setting.** No. No switch for `shell.exec` or `cli.exec` (read). The chat switch gates the web app's sidecars, not this road (`chat_ws.py:104`). A non-local terminal backend refuses `shell.exec` (`session_shell.py:47-50`) but moves every Agent's terminal, and Low, off the computer.

**5. Allow by name.** `apps/desktop/electron/socket-door.ts`, the same shape as `api-door.ts`: lines `['config.set', {key: 'approvals.mode', value: ['manual', 'smart']}]`, and `socketDoorRefusal(frame)`. From Joyfillia's folder:
- `cli.exec` with exactly `['-p', <Agent id>, 'sessions', 'refresh-prompts', '--json']` (`hermes.tsx:153`)
- `config.set` `approvals.mode` manual or smart (`AsksFirst.tsx:63`, `:70`), `busy` `queue` (`hermes.tsx:600`); `config.get`
- `approval.respond` with `once` or `deny` only (`hermes.tsx:382`, `:397`); `approval.pending`
- `profiles.configure`, `profiles.create`, `profiles.list`, `reload.env`, `setup.runtime_check`, `session.active_list` (`hermes.tsx:160`, `:666`, `:638`, `:612`)
- the chat's own verbs that slice 0 records (`session.create`, `session.resume`, `session.info`, `prompt.submit`, `session.interrupt` and the like), with `session.create`'s `cwd` held to a Workspace folder by 262's places rule
- the bots pane's and the SDK's 50 more (`groups.*`, `bot_relay.*`, `display.*`, `cron.manage`, `skills.manage`, `mcp.servers.add`, `image.generate`), each named to the Owner if it is P, W, A, K or O.

Refused: everything else, `shell.exec` first (no caller in the window at all, by script). Also `cli.exec` with other arguments (the bots pane's `profile delete` runs only when `host.deleteProfile` is missing, and the SDK ships it: `profile-ops.ts:443-455`), `config.set` `yolo`, `plugins.manage` and `approval.respond` `always` or `session`. Answer frames to the engine's own `sudo` and secret prompts are refused unless the record finds a screen that sends them.

**6. The other sockets** (read). `/api/host-terminal` is a shell (`webapp.py:41`). It opens only with its own ticket (`web_session_sockets.py:44`), minted by the route `/api/webapp/socket-ticket` (`browser-transport.ts:300`), which 269's list refuses. `/api/pty` (a terminal running the engine's chat, `chat_ws.py:475`) and `/api/console` (the engine's console, "never spawns a … shell", `:118`) want the session token or that route's ticket. The window holds neither in native mode (269), and the native grant is refused there (`web_server_chat.py:230-234`). `/api/events` and `/api/pub` are broadcasts behind the same gate (`chat_ws.py:102-114`). **The voice streams (`/api/audio/*`) ride the main socket's own ticket** (`local-gateway.ts:332-333`, `:368`; `web_server_chat.py:236-238`), so under (a) main dials them too. `/api/display/ws` drives the Agents' sandbox desktop (`display.py:76`), opened beside `/api/ws`; how its ticket is made was not read to the end. Plugin sockets get a header grant from main, bound to their origin (`local-gateway.ts:361`, `:383`), behind each plugin's door. Not run.

**7. Slices,** each tests first.
- **0, the list and a record.** `socket-door.ts` and its tests: each line, each argument rule, refusals by name, a frame that is not an object, a batch. A record-only wrapper in `openGatewaySocket` logs each method name once (never params) as `[socket-door] not on the list`. It is a record, not a wall. Check: tests, the fast loop. Second app (its own data folder): (1) start it; (2) open Home, a chat with one Agent card answered, Asks first in each mode, hire an Agent, the bots pane with a group, the screen pane, voice once, Settings; (3) close it; (4) read `desktop.log` for `[socket-door]`. Each name found goes on the list, or to the Owner if P, W, A, K or O.
- **1, main owns the socket, nothing refused.** Main's relay; `openGatewaySocket` over a port; `getGatewayWsUrl` stops handing out a ticket. Tests: the window gets no ticket from any bridge call; frames and events pass both ways in order. Second app: steps (1) to (3); a long answer streams as before.
- **2, refuse.** Tests: `shell.exec`, `cli.exec` with other arguments, `config.set yolo`, `plugins.manage`, `approval.respond always` and an unknown name never reach a stand-in engine; each list line does. Second app: steps (1) to (3) with every screen working. Then, from the window's console, the rows of the run page's table: each refused, and the scratch folder still there.
- **3, voice through main** (slice 1's relay, for `/api/audio/*`).
- **4, the next release.** A test that each listed name is still declared in the engine's sources; the scripts in [foundations](../../engineering/foundations.md) for each engine update.

**What stays open** after slice 4, in plain words:
- A driven window still answers its own Agent's card `once`, because the Owner answers cards in the window. Closing that needs a press the window cannot make, for example a confirmation that main draws itself (read: a program at Low cannot press another program's window), or brief 252's own fix. The Owner's call.
- Every allowed method stays what it is, for example `prompt.submit` makes an Agent act (under the guard).
- A program that mints its own ticket through the engine's control pipe. On Windows a program at Low may or may not reach that pipe: not run.
- The roads 269 left open, and remote engines.

## Report

**Slice 1, 29 November 2026, Opus 5.5, commit `9a14e9bc5b` (merged with `main` at `0215010791`).** Main owns `/api/ws`: `electron/socket-relay.ts` keeps the ticket, dials the engine (no Origin, ticket in the subprotocol) and passes frames both ways unread. The window's `openGatewaySocket` talks through a port (`src/api/gateway-relay-socket.ts`). Nothing is refused. Slice 2's check stands in `fromWindow`, before `send` (`socket-relay.ts:215`).
- Checks, from `apps/desktop`: `vitest --project electron electron/socket-door electron/api-door electron/socket-relay electron/local-gateway.test`: 4 files, 104 passed. `vitest --project ui src/api`: 39 files, 223 passed. Typecheck exit 0. Lint exit 0 (0 errors; no warning in my files). The engine check prints nothing.
- The real engine (a scratch data folder, ticket minted as main does): the address held no ticket; main dialled with `hermes-gateway-v1`; `ping` answered `{"pong":true}`, `session.list` answered; main logged nothing.
- Hosted run: 46311664642 (head `0215010791`). Types pass. The app's main-process tests: 5 files of 23 failed, 34 names, all of them also failing on `main`'s run 46309798402 (the commit that added the folder guard; 56 names there), so none is new. They are the 4 app names on the list in `what-is-built.md` (`git-ipc-places` ×2, `git-worktree-ops` ×2) and 30 in `plugin-files.test.ts`, `plugin-files-ipc.test.ts` and `plugin-files-hardening.test.ts`, which joined the run with the folder guard and are not on that page's list yet. The socket door (21) and the api door (33) pass there. The workflow does not run `electron/socket-relay` or `electron/local-gateway.test`; adding them is a change to `.github/`, outside `apps/desktop`, so it is left to you. The add-on's job did not run, since the branch does not change the add-on.
- Tests: no ticket from any bridge call (19 named in `BRIDGE_CALLS`, `socket-relay.test.ts`: getGatewayWsUrl, getGatewayWsUrlFor, openGatewayRelay, getAudioWsUrl, getPluginWsUrl, getConnection, getConnectionFor, revalidateConnection, setActiveConnectionRoute, onConnectionApplied, get/save/apply/test/probeConnectionConfig, oauthLogin/LogoutConnectionConfig, connections, windowRelay); frames both ways in order, text and binary; close or error on either side closes the other; reconnect; back-pressure (3,000 frames with some of 1 MB, a burst of 2,000, 16 MiB before open closes with 1009); the logs (never a ticket, params or an address with a query).
- **Voice:** it no longer rides the main socket's address. `getAudioWsUrl` (new in main) hands a one-use ticket for that stream's own path only. **The window still gets a ticket for voice: the hole stays open until slice 3.** That ticket is interactive; used on `/api/ws` the window's dial carries an Origin, which the engine refuses (read in `run_api.py:473`, not run).
- **Remote engines:** unchanged. The relay is only for an engine with a local endpoint; a remote one's address keeps its own credential and the window dials it as before. Voice for a remote engine is that address with the path changed.
- **The twelve names**, all with a caller, all now on the list: `client.capabilities` (`shared/src/json-rpc-channel.ts:276`, rule: `desktop_local` or `server_requests` true); `pet.info` (`components/pet/floating-pet.tsx:196`); `onboarding.state` (`store/onboarding-run.ts:257`); `wake.status` (`store/wake-word.ts:272`); `mcp.servers.status` (`store/mcp-health.ts:200`); `shared_metrics.status` (`store/shared-metrics.ts:48`); `shared_metrics.startup_latency` (`app/gateway/report-startup-latency.ts:24`, O); `setup.status` (`lib/runtime-readiness.ts:109`); `free_tier.status` (`store/free-tier.ts:65`); `billing.state`, `subscription.state` (`app/settings/billing/api.ts:160-161`); `plugins.manage` (`store/agent-plugins.ts:167`, P, `action: list` only; its `presence` action from `setup-beat/plugins-card.tsx:29` stays off). Read-only ones carry no kind.
- **List lines with a kind (96 lines in all):** P 20: cli.exec session.create session.steer session.redirect prompt.submit prompt.replace_queued prompt.steer_queued slash.exec command.dispatch plugins.manage cron.manage display.install display.start display.switchSandboxImage groups.continue groups.retry groups.send mcp.servers.add mcp.servers.test skills.manage. W 11: config.set profiles.configure profiles.create session.mutate groups.context groups.create groups.disband groups.discard groups.rename mcp.servers.set_api_key profiles.set_asset. A 6: approval.respond prompt.resolve_unknown clarify.respond clarify.lock connection.respond groups.approve. WK 1: reload.env. O 9: shared_metrics.startup_latency bot_relay.deliver bot_relay.outbox.drain bot_relay.reply bot_relay.roster.sync groups.peer.invite groups.peer.register groups.peer.revoke image.generate. K: none.
- **Your walk on the second app** (built from this branch): start-up; a chat with a card answered; Asks first in each mode; hiring an Agent; the bots pane with a group; the screen pane; voice (speak and listen); a reload of the window (the relay closes and a new one opens). In the window's console: `JSON.stringify(await window.hermesDesktop.getGatewayWsUrl())` holds `relay=1` and no `ticket`; with `addEventListener('message', e => console.log(e.data, e.ports.length))`, `window.hermesDesktop.openGatewayRelay('x')` logs `joyfillia:gateway-relay` with 0 ports (main said no). Main's log: no `[socket-relay]` line on a good walk; `[socket-door] not on the list` should now be silent.
- **Debt, proposed for known issues:** (1) the list names its callers by line, and `canonical-protocol.ts`'s lines drifted twice (the same workaround a second time): name callers by file and function instead. (2) The screen pane builds its own address from the relay address, so each one reserves a relay that is never opened and expires in 25 s (counts toward the 100 pending).
- Today's problem: yes, main now holds the ticket and sees every frame. Next change: easier, since slice 2 adds one call in `fromWindow`, with the list and its tests already there. Voice in slice 3 can reuse the same relay.

## Verification

**Slice 0, 30 November 2026, the orchestrator, on the Owner's computer, head `b8ba1dfd37`.**

- `pnpm exec vitest run --project electron electron/socket-door electron/api-door`: 2 files, 51 passed.
- `pnpm exec vitest run --project ui src/api`: 38 files, 210 passed.
- The diff read: 4 files (`socket-door.ts`, its test, `canonical-protocol.ts`, its test), each changed place of the engine's app with a `JOYBOT:` comment; no dependency, no engine folder.
- The second app (its own data folder), started on the branch: start-up and 13 screens walked by route, no alert. The log holds 12 `[socket-door] not on the list` lines, by name only: `client.capabilities`, `pet.info`, `onboarding.state`, `wake.status`, `mcp.servers.status`, `shared_metrics.status`, `shared_metrics.startup_latency`, `setup.status`, `free_tier.status`, `billing.state`, `subscription.state`, `plugins.manage`.
- **Not run by me:** typecheck and lint (the worker's report says clean; the hosted run 46308550661 was still going), the engine check. **Not walked:** a chat with a card answered, Asks first in each mode, hiring an Agent, the bots pane, the screen pane, voice. They are walked on slice 1, before slice 2 refuses anything.
- Slice 0 is not merged alone: slice 1 is built on top of it on the same branch (go given 30 November), and both are verified together.

**Slice 1, 30 November 2026, the orchestrator, on the Owner's computer, head `616691a0ae9` (code `9a14e9bc5b`).**

- `pnpm exec vitest run --project electron` on the socket door, the socket relay, the local gateway and the api door: 4 files, 95 passed, 9 skipped. `--project ui src/api`: 39 files, 223 passed.
- Hosted Windows run 46311664642 (at `0215010791d`, the same code), read by me: the "Types" step passes; the tests fail only in files on `main`'s list (`git-ipc-places` 2, `git-worktree-ops` 2, `plugin-files*` 30, the short-name spelling); nothing fails in `socket-relay`, `socket-door` or `local-gateway`.
- `eslint` on the seven changed source files: exit 0. The engine check prints nothing. The diff read: 14 files, all in `apps/desktop/electron` and `apps/desktop/src/api` plus this brief; no dependency, no workflow file, no secret.
- **The second app** (its own data folder), main-process bundle rebuilt from this head, before and after a reload of the window:
  - the main address the window gets holds `relay=1` and no ticket; no bridge getter answers with a ticket;
  - the voice address still holds a ticket (slice 3); tried on `/api/ws` as a subprotocol it is closed (1006); a voice address for `/api/ws` is refused ("Not a voice stream");
  - a relay asked for with a made-up id gets no port;
  - 13 screens by route, no alert;
  - a chat answered; "Asks first" chosen and read back in a new Session; a recursive delete at "Asks first" brought the card, "Run" was pressed, the frames seen in the window were `approval.respond` answered `resolved`, then `approval.settled`, and the folder was gone from the disk.
- **Not walked:** hiring an Agent, the bots pane with a group, the screen pane, voice, "Reads only". They carry no refusal yet; they are walked on slice 2, where a missing name would show.
- **Seen on the way, not slice 1's:** at "Asks first" a `mkdir` and an `rmdir` ran with no card; the engine asks only for commands it flags. The chip's words say "every command that could change or remove something". To known issues.
- **Next:** a security review by another model (brief 285) before slice 2 refuses anything. Not merged until it is read.

**Slice 2, first look, 30 November 2026, the orchestrator, on the Owner's computer, head `0886db1ba8`. Sent back (1).**

- Tests here: electron (the socket relay and door, the local gateway, the api door, the relay's handlers): 5 files, 119 passed, 9 skipped; `--project ui src/api`: 39 files, 224 passed; the main-process bundle builds; the engine check prints nothing. Not run by me: typecheck and lint (the builder's report: clean), no hosted run (GitHub's billing, known issues).
- **The second app with refusal on** (its own data folder, the bundle rebuilt from this head), before and after a reload: the main address and the voice address hold no ticket; a voice address for `/api/ws` is refused; a made-up relay id gets no port; 13 screens by route, no alert; a chat answered; a card for a recursive delete showed only "Reject" and "Run"; "Run" answered it and the folder was gone; the three "Asks first" choices each written and shown.
- **The fault:** opening a Session shows "Session controls unavailable: Not on the list of what this app may send to its engine." Main's log: `session.control.read`, `subagent.roster`, `subagent.list` and `process.list` refused, once per opening. Slice 0's record came from a walk with no chat in it (mine), so the list misses the engine app's own traffic on a chat.
- **Sent back with:** find the whole set by a run of every path a person can take, each missing read on the list with a param rule, a fixture of the names with a test, no refusal sentence on an ordinary screen; and from the builder's own findings: group chat syncing between windows must pass, the usage counter passes or is not sent, the keys' reload after a save shown on `main` too or fixed.
- **Not walked:** hiring an Agent (the button was not on that screen), the bots pane with a group, the screen pane, voice, a crash of the window, a navigation, a slash command typed by hand (my helper mangled it).
- **After the fix:** the walk again, then a review by another model, then the merge.

