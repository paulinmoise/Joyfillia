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

**Slice 2, 30 November 2026, Opus 5.5, commits `18883af22a` to `1de48fbf13`, one per point, merged with `main` at `53f09f6381`.**
1. **The voice ticket: closed.** First shown on a scratch engine: a ticket taken from the voice address, as the window got it, opened `/api/ws` from a plain client with no Origin (`ping` answered `{"pong":true}`, `config.get` answered `{"value":"smart"}`). Now `getAudioWsUrl` hands a relay address for that stream's own path and main dials it (`socket-relay.ts` `RELAYED_PATHS`). `prepareVoice` and its test are removed along with the code they guarded. On the real engine the voice relay opened, its address held no ticket, and its id dialled at `/api/ws` from outside was refused. Stays open: `local-gateway.ts` `prepare` and its voice branch (`:368`) have no caller any more; they are older code, left as they were.
2. **Refusal by the list: closed, with one change to what you asked.** One `sendNow` serves the direct send and the flush. The check stands at the top of `fromWindow`. The engine is sent the object the door read, written again. A refused request is answered with error -32003 and a sentence (the Owner's to word; proposed: "Not on the list of what this app may send to its engine."). A frame the list cannot read (bytes, not JSON, a batch, a method spelt another way) closes the relay with 1008. The nine lines that run code have rules taken from their callers (`socket-door.ts`). Real engine: a `shell.exec` that would touch a file was refused and no file was made; `cli.exec … approvals.mode off` and `config.set yolo` were refused; `config.get` passed. **The change:** the window itself answers the engine's requests: cards, questions, sudo, secret, vault, theme, first run (`server-requests.ts:903`). The engine's own card in the chat answers that way, and its answer can carry `all` (`store/prompts.ts:371`). Refusing every answer breaks those screens; passing every answer leaves the card hole open. So an answer passes only to an engine's request id (`srq-` plus 12 hex characters), in the shapes the cards send (`ANSWER_RESULTS`): never always, for the conversation, or `all`, and never a first-run card's picks (plugins and apps to install; wrong, corrected in 3a). Yours to confirm or narrow. **What a person will now find refused:** the chat card's "for this conversation" and "always"; slash commands other than goal, retry, undo, compress and compact; the first-run picks (wrong: see 3a and 3d); an app server not from the catalog; an Agent's `description`; the plain `ping` (nothing sends it). **Stays open:** the folder (`cwd`) of `session.create` and of `session.mutate` `workspace` can still be any folder. The Approach (answer 5) holds it to a Workspace by 262's rule; it was not in this go's list. `approval.respond once` stays until brief 282.
3. **Caps: closed.** A frame over 8 MiB closes the relay with 1009. More than 16 MiB waiting on an engine that has stopped reading also closes it with 1009; the test is the review's 400 frames of 1 MiB, and main's memory rises by less than 200 MB. A window may hold 64 relays. A close reason is cut to 123 bytes at a whole character, and a socket that refuses the reason is closed without one (tested with 62 é, emoji, and 200 characters).
4. **Glue: closed.** The relay-open and voice-address handlers moved to `socket-relay-ipc.ts`, and the preload's forwarding to `relay-port-forward.ts`. I made the review's three breaks by hand, and removed the forwarding. Each now fails a test (run, then reverted). Not run: a real Electron reload, crash or navigation; the port's close is simulated.
5. **Callers that drift: named by file and function** (`file › function`). Why not drop the column: it tells you and a reviewer where to look, and a function survives edits where a line does not. The test parses the file with TypeScript and requires the named function to send the method; a comment, type, key, comparison, table or event `type` does not count. A wrong caller fails it (run). 33 callers moved, mostly from a comment, a table or the wire mapping to the real sender. `ping` left the list: no code sends it.
2b. **Slash commands (brief 282's finding), commit `dbfe47873b`.** `slash.exec` and `command.dispatch` take an allow list of what the screens send, each with its own argument rule: `goal` status, pause, resume, clear or show; `retry` with nothing; `undo` with a number; `compress`/`compact` with `here N` or a preview. From the engine's table (`hermes_cli/commands.py`), the commands that answer a card, switch asking off or change who may answer are none of these: approve, deny, yolo, approvals, memory (its gate), config, sethome or set-home, tools, toolsets, plugins, skills, restart, update. Tests cover every spelling the engine takes: capitals, spaces before the slash, `//`, arguments, aliases (`q`, `set-home`), a second line, a command inside a longer text. `/deny` stays off: no screen sends it. **Found on the way:** `/goal gate add <cmd>` passed the earlier rule; the engine answered "no active goal", but with an active goal it adds a command for the engine to run. Refused now. **Run on the scratch engine, card waiting, through main's relay:** `/approve`, ` /APPROVE always`, `approve session`, `command.dispatch approve`, `/yolo`, `/approvals off`, `command.dispatch yolo` and `/goal gate add rm -rf …` were each refused (-32003). The card stayed waiting and the folder stayed. Denying the card then settled it, and the folder was still there. **Other roads:** `prompt.submit`, `session.steer` and `session.redirect` with the text `/approve` (run): taken as text (admitted, queued, redirected), the card kept waiting, and after the deny the model was asked twice with it as words; none ran it as a command. `bot_relay.deliver` goes through the same canonical admission (`methods_bot_relay.py:67`, read, not run). `groups.send` and a routine's prompt (`cron.manage add`) become turns the same way (read, not run). Typed `/goal <a new goal>` is refused now; the goal chip's own commands pass.
- Checks, from `apps/desktop`: `vitest --project electron electron/socket-relay electron/socket-door electron/local-gateway.test electron/api-door`: 5 files, 124 passed (after 2b: with `electron/relay-port-forward`, 6 files, 128 passed; `src/api` 224; typecheck 0; engine check nothing); `electron/relay-port-forward`: 3 passed. `--project ui src/api`: 39 files, 224 passed. Typecheck exit 0. Lint exit 0 (426 warnings, as before, none in these files). The engine check prints nothing.
- **Hosted run: not run.** GitHub started no job: "recent account payments have failed or your spending limit needs to be increased" (run 46329357646). `main`'s run 46328106120 failed the same way. The Owner fixes this in GitHub, Billing & plans; then the run can go again.
- **Your walk, beyond your list:** other things a person presses that send a frame: the composer's slash menu and its @ file completions; the model picker; rename, archive, branch, undo, retry, rewind, Move to project; Settings › Plugins; in the bots pane, the skills hub (search, install), app servers (add from the catalog, keys, test), routines (add, pause, resume, remove), avatar generation, the pet; a connector's request; an Agent's question; a sudo or secret prompt; the engine's own card in the chat; the language. In main's log, `[socket-relay] refused <name> (why)` names each refusal; a `closed a relay` line should not appear on a normal walk.
**Slice 2, second go, 30 November 2026, Opus 5.5, commits `9becfdfdee` (3a), `fcf91904fc` (3b), `0a6aa06a79` (3c), `80992735a7` (3d).**
3a. **Answers, with your two conditions.** Main learns the open requests from the engine's own frames on that relay only: a request (`srq-` id and a method), a replay (`open_requests` in a result), a `request.cancel` (`socket-door.ts` `engineRequestsIn`, at most 256). An answer passes once, to an open id, in its kind's shapes (`ANSWERS_BY_KIND`). Tests refuse a made-up id, another relay's id, an id answered twice, a cancelled id, a wrong shape, and an id the window "opened" by sending a request itself. A replayed id passes. What each kind may carry: approval `{choice: once|deny}`; an Agent's question (clarify) `{}` (its answers go by `clarify.lock`); sudo, secret, display install sudo, the three vault prompts and the bridges (terminal, preview and window read, preview act, tour, theme apply) `{value: text}`; the first run (setup_beat) `{}`, `{said}`, `{wrote_instead: true}` or `{answer}` in one card's shape (name, look, layout, connected, installed, tour, build). The engine itself takes only that card's ids (`agent/onboarding_flow.py` `valid_answer`). Answering installs nothing; the cards install through their own doors first. My earlier "first-run picks refused" was wrong, and it would have blocked every first-run card. Theme pick `{picked}`, `{said}` or `{cancelled}`; any open kind `{error}`. **Sudo and secret:** a driven window can answer only when an Agent really asks. For sudo it can then send a password it caught where the person types, or answer while the card is hidden, and the command runs as root. For a secret it sets the key the engine names to a value of its choosing (a token or address of its own) and reads what the person types. **Not run live:** on this engine the card and the question came as events (`approval.request`, `clarify.request`), not `srq-` requests, and the stand-in model raised no sudo prompt. The tests use the frame shapes of `server_requests.py`.
3b. **"Always allow…" and "Allow this session": gone** from the chat card (`approval.tsx`: the menu and the confirmation removed, answers typed once or deny) and from the group chat's card (`group-chat-parts.tsx`). Native notifications and Joyfillia's Approvals already sent once or deny. Engine tests that expected the menu now expect it gone (`approval.test.tsx`, `approval.joybot.test.tsx`).
3c. **Slash commands.** Before, the menu offered about 90 commands and every skill. Now it offers 18: new, help, steer, queue, history, config (read), retry, undo, compress, title, branch, reasoning, timestamps, palette, skin, export, import, profile; plus the model and conversation pickers (`plugins/joybot/slashOffer.ts`, read by the menu's one gate). A test writes each one's frames as the window does (`canonical-protocol.ts`; retry, undo, compress, title, branch and reasoning become `session.mutate`) and the door passes them all. A test also shows a left-out command's first frame refused. Typed by hand, a left-out command still runs and shows the refusal sentence. The five on the door's slash list are the goal chip's status, pause, resume, clear and show, plus retry, undo and compress for a conversation the engine does not own. **Lost:** `/stop` (process.stop; the Stop button still stops the turn), `/goal <new goal>`, skills by slash (`/work`), btw, background, agents (offered again: sent back (1)), save, rollback, yolo, wake, handoff, browser, pet, status. `/help`, `/new` and `/model` stay. Five engine test files now check the new menu (skills are absent; the routing and ranking tests stay).
3d. **The first run walked.** Scratch engine, empty data folder, Joyfillia's add-on installed; through main's relay with the list on, in the window's own order. `onboarding.state` gave `run: false` (our add-on sets it, `attach.py:381`), so the engine's setup chat and its cards never start. Joyfillia's Welcome: `setup.runtime_check`, `profiles.configure`, `session.create` and `prompt.submit` passed, and the first answer streamed. `reload.env` passed the list but the engine gave `invalid_params` (the window ignores it; not this slice's). The only refused control was Settings › Run onboarding again (`onboarding.start`: "Could not start onboarding"). It is hidden now (`config-settings.tsx`).
- **An app server not from the catalogue:** no screen sends one on this socket (`mcp-setup.tsx` and `completeMcpOAuth` send a preset). The engine's own app-server page and its install link use `PUT /api/mcp/servers`, which the api door does not list. **An Agent's `description`:** no screen sends it to `profiles.configure`. Hiring sends it to `profiles.create`, which passes. Nothing changes on screen for either.
**Slice 2, third go, 30 November 2026, Opus 5.5, commits `38faffefd3` (found 1), `8decda9918` (found 2).**
- **Group chat sync: passes.** It writes `profiles.configure` to `default` with `ui_meta` `hermes-bots-groups` alone (plus that key's revision): a version-3 envelope of rooms and disbanded rooms (`group-chat.ts` `groupChatSyncSnapshot`). Its rule (`socket-door.ts` `isGroupChatSync`) follows that writer field by field: at most 16 messages of 1,200 characters per room, 6 members, names and ids cut as the writer cuts them, the engine either `desktop` or a gateway route, at most 48,000 characters as JSON, and a picture only as an inline PNG, JPEG, WebP or GIF. A test drives the window's own sync and the door passes what it sends: rooms, members, a picture, a disband, and a sync at the size limit (`src/api/socket-door-group-sync.test.ts`). The same method is refused with another key, a second key beside it, another Agent, a soul, an address or file picture, a folder, a 17th message, a 7th member, an unknown field, or 60,000 characters. **What a driven window gains:** only the person's other windows read the key (merged into their group rooms); the engine reads none of it. No field is run or opened: the picture cannot be an address, and the routes name connections the reader already holds. It can put words in a room as if a member said them; those reach an Agent only when the reader's window runs a turn of that room, and the window could already message the Agent itself.
- **Typed-slash counter: the window stops sending it** (`slash.ts`, a `JOYBOT:` comment; two engine tests now expect it absent). It feeds the engine maker's shared metrics, which upload daily when consented to. It carries whatever word a person typed. And it would be one refusal for every typed command. **Your call:** `shared_metrics.status` and `shared_metrics.startup_latency` are still on the list (slice 0). The same reasoning would drop them too.
- **`reload.env` `invalid_params`: on `main` too, not new.** Run on a scratch engine: the frame `main` builds (same code), sent straight to the engine with the ticket as `main`'s window does, and through this branch's relay, got the same `invalid_params` from the engine. The engine refuses a `reload.env` that names no live conversation (`gateway/session_tui_ops.py:151`). For known issues: "After a key is saved (Welcome, Account › Keys), the app asks the engine to re-read its keys without naming a conversation; the engine refuses, the app ignores it, and the person sees nothing. Whether the new key is used at once was not checked."
- **Methods the window sent in my first-run walk** (a script replaying the window's calls in its order, not the running window): `client.capabilities` ×2, `onboarding.state`, `setup.runtime_check`, `reload.env`, `profiles.configure`, `session.create`, `prompt.submit`: 8, none refused. Two extra probes, `onboarding.start` (Settings, now hidden) and `plugins.manage presence` (a card that never shows), were refused: 2 of 10. All 12 names from your slice 0 walk log are on the list now.
- Checks after the third go, from `apps/desktop`: the electron set (socket-relay, socket-door, local-gateway.test, api-door, relay-port-forward, socket-relay-ipc), 6 files, 131 passed. `--project ui src/api`, 40 files, 227 passed. The touched UI suites (joybot, hermes-bots, approval, slash, composer hooks, prompt actions, settings), 427 files, 4855 passed, 2 skipped (already there; none added). Typecheck exit 0. Lint exit 0 (426 warnings, as before). The engine check prints nothing. Hosted run: not run (billing).
- **Proposed next slice (not built):** the folder of `session.create` and of `session.mutate` `workspace` held to a Workspace by 262's rule, as a param rule in `socket-door.ts`.
- Checks, from `apps/desktop`: `vitest --project electron` socket-relay, socket-door, local-gateway.test, api-door, relay-port-forward, socket-relay-ipc: 6 files, 131 passed. `--project ui src/api`: 39 files, 224 passed. The touched UI suites (joybot, approval, group chat, slash, composer hooks, settings): 240 files, 2841 passed. Typecheck exit 0. Lint exit 0 (426 warnings, as before). The engine check prints nothing. Hosted run: not run (billing). Today's problem: yes. No control on screen ends in a refusal, and an answer reaches only a request the engine made. Next change: easier. The answers live in one table by kind, the menu in one set, and both are tested against the door's own judgment. (First go:) Today's problem: yes. No ticket of any kind reaches the window, main refuses by name, and its memory is bounded. Next change: easier. One module owns each rule (the list in `socket-door.ts`, the transport in `socket-relay.ts`, the window's doors in `socket-relay-ipc.ts`), each tested, and the folder rule for `cwd` slots into the param rules.
**Slice 2, sent back (1), 30 November 2026, Opus 5.5, commits `cdba8fad7f` (the list and its record), `35b45767ca` (/agents).**
- **Found by running.** The real app built from this branch, on a scratch engine and a stand-in model, with main's relay set to record and not refuse (a patch, never committed). Paths: start-up and Joyfillia's 14 routes; a new Workspace; Frank hired into it and his Session opened; a message, a tool, a card (rejected, then run), a background program then stopped from the status stack, a sub-agent's turn, a slow turn stopped; the Terminal panel and a terminal; the Plugins menu; Files and what changed; the three pickers changed; attach, @ and /; a new Session in the folder; branch, restore a checkpoint, title, compress, undo, retry and every offered command; /agents, /skills and /status typed by hand. 45 names in all (`electron/socket-door.window-sends.json`), 9 refused.
- **The 9, one by one.** Reads of a Session's own state, now on the list with its id and profile and nothing else (the engine itself takes only these two, `gateway/session_ancillary.py` `read`): `session.control.read` (the controls under the conversation: your fault), `subagent.list` and `process.list` (the status stack). Other reads, each in its caller's shape: `subagent.roster` (which of a profile's conversations have work running: counts), `projects.list` and `projects.tree` (a profile's folders, a few conversations each; the window already reads every conversation with `session.list`), `rollback.list` (/undo's note on files, only with `undo_since`; /rollback's own list stays off). **One that runs:** `process.kill`, the status stack's Stop on one background program, and a restore's clean-up. The engine looks the id up among that Session's own programs only (`kill_process`); `process.stop` (every program) stays off. A driven window gains: stopping an Agent's background program in a conversation whose id it knows; it can already stop the turn (`session.interrupt`). Without it a person cannot stop a server or a `sleep` an Agent left running. **Refused on purpose:** `session.status` (/status by hand: not offered; its answer is the engine's own status text) and `slash.exec` for an engine command off the slash list (/skills and the like, by hand).
- **The test of the rule** (`socket-door.test.ts`): every name in the fixture is on the list or in `REFUSED_ON_PURPOSE`, and each row of that table is refused. A new name from an engine release fails it. A second test passes each new line in its caller's shape and refuses wider ones (no id, an action, `all`, a hash, a session limit).
- **/agents is offered again:** its two reads pass now. `/tasks`, its alias, follows it. 19 commands are offered.
- **Run again with refusal on** (patch reverted, rebuilt), the same paths in Frank's Session and a new one: main logged one refusal, `session.status`, from /status typed by hand. "Session controls unavailable" did not show. **A refused command typed by hand** shows one quiet line under the conversation: "/status · error: Not on the list of what this app may send to its engine." That is the sentence that waits for your words (point 4); no offered control shows it.
- **Not on an ordinary screen, so not driven:** the bots pane and its screen pane are drawn hidden in Joyfillia (`hermes.tsx` `RosterKeeper`); the group sync is proven by test (third go). Joyfillia's composer has no voice button. Move to a project and delete have no control on Joyfillia's screens; rename is /title.
- **Found, not fixed (the engine's, not the list's):** /title in an Agent's own Bot Chat answers "error: internal error". The engine refuses to rename that chat by design (`hermes_state_titles.py:126`), and the reason is lost on the way. Proposed for known issues.
- Checks, from `apps/desktop`: the electron set, 6 files, 133 passed. `--project ui` src/api, slash, composer hooks, prompt actions and joybot: 289 files, 3324 passed; the status stack, composer status, session control, routing and `src/lib`, `src/app/chat/composer`: 341 files, 3163 passed. Typecheck exit 0. Lint 0 errors (426 warnings, as before). The engine check prints nothing. Hosted run: not run. Today's problem: yes; Frank's Session opens with nothing refused. Next change: easier; a new name from the engine fails one test that names it, not a person's screen.
**Slice 2, the Owner's yes, 30 November 2026, Opus 5.5, commit `c2c1f5b766`.**
- **Shared metrics: off the list and not sent.** `shared_metrics.status` and `shared_metrics.startup_latency` left the list. `readSharedMetricsConsent` now answers "could not say" without asking (every caller reads that as "do not ask": no offer shows, the desktop metrics gate stays shut) and `reportStartupLatency` sends nothing (`JOYBOT:` comments). Settings › Safety › Privacy no longer draws the sharing toggle: unread, it could only sit disabled, and its save (`shared_metrics.set`) was already refused. Tests: no file under `src/` sends either name (the caller parse the list uses); both are refused and in the refused-on-purpose table; three engine tests now expect nothing sent, and two new ones hold the consent read and the Privacy page. Run: the real app's start-up, a reload, five turns and a hire logged no refusal at all.
- **Still in the window's code for the engine maker's measurements, unchanged:** `shared_metrics.desktop_feature_use`, `desktop_friction`, `desktop_dislike`, `desktop_onboarding`, `desktop_daily` (`store/desktop-metrics.ts`: screens used, errors and dislikes, the first run's steps, a daily roll-up with main's renderer-crash count): sent only when the consent gate is on, which now never happens; none is on the list. `shared_metrics.update_run` (`store/shared-metrics.ts` `reportPendingUpdateRun`): after a packaged self-update, sent on attach with no consent check in the window; not on the list, so main refuses it once per update, unseen. `shared_metrics.set`: only from the offer and the toggle, both gone. Outside the window, the engine counts a saved key itself (`record_api_key_saved` in `PUT /api/env`).
- **The keys, by a run** (the real app, a stand-in model at OpenRouter's address, three made-up keys known by fingerprint). Turn 1 used key A. Key B saved as the window saves it (`window.hermesDesktop.api` `PUT /api/env` for the first Agent; the check against OpenRouter skipped, as it would send a made-up key to openrouter.ai; no `reload.env`, which the engine refuses anyway): **the next turn in the same conversation used B, with no restart.** But an Agent hired earlier keeps the key it was hired with: Frank, hired after B, has a copy in his own profile's `.env`; after key C was saved, Stella's next turn used C and Frank's used B. Account › Keys saves to the first Agent only (`keys.ts` `saveModelKey`). For known issues: "A model key changed in Account › Keys reaches the first Agent at once, and no Agent hired before; they keep the key they were hired with."
- Checks, from `apps/desktop`: electron set, 6 files, 134 passed. `--project ui` src/api, lib, store, plugins/joybot, app/settings, app/contrib, app/chat/composer, prompt actions, shared-metrics: 9,101 passed, 8 failed, the same 8 failing on `main` (`active-route-config-writes`, `connections-new-chat-route`, `connections-route-scope`); `use-gateway-request.test.ts` fails 10 on `main` too; neither is in the baseline's list. Typecheck exit 0. Lint 0 errors (426 warnings). The engine check prints nothing. Today's problem: yes; start-up sends the engine maker nothing. Next change: easier; the senders test names any new one.
**After review 289: stopped before code, 30 November 2026, Opus 5.5.** Point 6 needs a shape you would approve first, and point 2's file attach needs your call; by the stop rule, no code changed in this go.
- **The numbers.** List 101, fixture 45: 42 in both, 3 seen and refused on purpose (`session.status`, the two `shared_metrics`). 59 on the list were never seen, in five groups:
  - **Joyfillia's own, not driven (2):** `cli.exec` (an Agent's first instructions refreshed), `reload.env`. My key run showed the first Agent uses a saved key without `reload.env`; proposed: stop sending it, off the list.
  - **The conversation screen Joyfillia shows, paths not driven (12):** `session.info`, `session.events.since`, `session.history`, `session.steer`, `session.redirect`, `prompt.cancel`, `prompt.replace_queued`, `prompt.steer_queued`, `prompt.resolve_unknown`, `clarify.respond`, `connection.respond`, `command.dispatch`. Steering a running turn, the queue's edit, remove and send-now, an Agent's question, a reconnect, a restore by row and an account request: to drive and record, then each stays only if seen.
  - **`file.attach` (1):** point 2, below.
  - **The hidden bots pane (36):** `groups.*` (18: approve, attachment.download and upload, capabilities, context, continue, create, disband, discard, log, peer.invite, peer.register, peer.revoke, rename, retry, send, state, stop), `clarify.lock`, `image.attach_bytes`, `bot_relay.deliver`, `.outbox.drain`, `.reply`, `cron.manage`, `image.generate`, `mcp.catalog`, `mcp.servers.list`, `.add`, `.set_api_key`, `.test`, `pet.gallery`, `pet.thumb`, `profiles.describe`, `.get_asset`, `.set_asset`, `skills.manage`. No Joyfillia screen draws them: off.
  - **The hidden screen pane (8):** `display.install`, `.lease.acquire`, `.lease.release`, `.observe`, `.start`, `.status`, `.switchSandboxImage`, `.thumbnail`. Off.
- **Hidden panes that run.** The bots pane is mounted hidden (`hermes.tsx` `RosterKeeper`): Joyfillia keeps it because the conversation screen reads its record for an Agent's name and face, so it cannot be stopped at its root. In the run it sent `groups.list`, `bot_relay.roster.sync` and the group sync on its own; those are among the 42. Proposed: stop `bot_relay.roster.sync` (it hands the roster on to bot links Joyfillia has none of) and the group sync with `groups.list` (no group chat screen in Joyfillia; this reverses your third-go ask), each where it is sent, with a `JOYBOT:` comment. The screen pane sent nothing in the run.
- **Point 2, attaching.** On the desktop the composer names a `path` (`file.attach`, `image.attach`); the staged upload is the web build's only (`getStagedFileForAttach`). No rule can make that safe, so by your send-back attach is refused and hidden. **A person loses:** attaching a file, a folder or a picture (Files…, Folder…, Images…, Paste image, dropping a file), until main's own dialog road exists (a path its file dialog returned, kept in main for one use). **But:** the composer's `@` writes `@file:<path>` into the message, and the engine reads that file from any path (`prompt_attachments.py`, `_resolve_attachment_path`), inside `prompt.submit`'s text, where no rule looks. A message can also ask an Agent to read any file. Your call: (a) hide attach and `@` both, and say reads stay open through a message; or (b) keep both, since a path is no wider than a message can already reach, and say so.
- **Point 2, the rest.** `complete.path` takes a `cwd` and lists any folder's names: held by point 6's rule. `profiles.create` narrowed to the hire's shape (`name`, `description`, `soul`, `no_alias`). Every other kept name has an exact rule or is a read of the caller's own state. Neither of these needs your approval.
- **Point 6, what main needs.** Main does not know a Workspace's folder; only the add-on does (`plugin_api.py` `/summary`, each Workspace's `folder`; the copies, `session_copies.py`). 262's real-path check is in main (`fs-ipc.ts` `refuseDataFolder`, `ownerPlaces`) and reachable. Main needs the folders from a source a driven window cannot write: (a) main asks the add-on's web API with its own credential, cached and asked again on a miss; or (b) the add-on writes the list into the data folder, which Low cannot write, and main reads it. I propose (b): no wait on the network, and the add-on already writes there. Either way the relay's check, synchronous today, has to wait for that answer on `session.create`, `session.mutate workspace` and `complete.path`.
- **Points 3, 4 and 5: not started** (no code in a stopped go); none needs a decision. 4: the scan compares the names the window's sources pass to the socket's requests, among the engine's method names, with the list plus "refused on purpose". With the list cut to about 45, that table grows to about 170 names, grouped by pane. It cannot see a name built at run time, a third-party plugin's, or one missing from the engine's table.
- **Found, not asked:** review finding 8 (`command.dispatch` judges the trimmed `arg` and forwards the raw one) has a one-line fix: judge it as sent.

**After review 289, 30 November 2026, Opus 5.5, commits `930f281cf0` to `1408b1a9d3`, one per point.**
1. **The cut: done.** The hidden panes' names are off (36 bots pane, 8 screen pane, `image.attach_bytes`; test `hidden … off the list`, 45 rows). The bots pane's own sends are stopped where sent, each with a `JOYBOT:` comment: the relay is not started, the room mirror is neither pulled nor published, and `groups.list` is never read (`hermes-bots/plugin.tsx`, `group-chat.ts`, `canonical-group-registry.tsx`). `reload.env` is off and no longer sent. The groups rule is out of `profiles.configure`. The 12 conversation paths and `cli.exec` were driven with the record on. Seen: `cli.exec`, `session.steer`, `prompt.cancel`, `session.events.since` (on a reconnect), `file.attach` and `clarify.lock`. Never seen, so taken off: `session.info`, `session.history`, `session.redirect`, `prompt.replace_queued`, `prompt.steer_queued`, `prompt.resolve_unknown`, `clarify.respond`, `connection.respond` and `command.dispatch`.
2. **Param rules: done, with a correction.** `file.attach` passes only through the file doors' own refusal (`fs-ipc.ts` `refuseEngineRead`: `refusePlace` plus `refuseDataFolder`, whole identity, fail closed). Every part of the path before a space is judged too, since the engine falls back to it (`cli_terminal_input.py` `_detect_file_drop`). Tests cover the data folder by name, `..`, a junction, a file link, a hard link and a short name; the app's places; `~`, `$HOME`, `file://`, quotes, a relative path and a missing file. A Workspace file passes. **My stopped report was wrong:** it said every kept name had a rule. `session.create`, `session.resume`, `prompt.submit`, `profiles.create` and `config.get` had none, and the engine takes much more on them: a model address and key, `yolo`, `client_env`, hooks, another `source` (a CLI Session may then ask for an unattended, self-approving turn, `session_finite.py:59`), `unattended`, `model_override`, `clone_from`, `share_auth` and `mirror_credentials`. Each now takes only what its callers send (`bd77944074`). Not run on the engine: whether `source: cli` plus `unattended` would really have run a command with no card.
3. **Test gaps (`5b88b62818`) and 5. caps (`930f281cf0`): done** as written.
4. **The scan: done (`e6a9dff3e0`).** The engine's method table is read from its own contracts (`tui_gateway/contracts/*.py`): 290 names, the same as the written page. A name the engine gains fails as "new, undecided" (checked by removing a row from the page). The refused-on-purpose table is built from a scan of what the window's code sends, minus the list. It has 156 names: bots pane 48, the engine's chat and shell 107, the window's client 1 (`runtime.describe`), Joyfillia's screens 0. `SOCKET_DOOR_TABLE=<file>` writes it out. A listed name with no sender fails (checked with `shell.exec`). **What the scan cannot see:** a name built at run time or kept in a constant, a name the engine hands back, code loaded at run time, and whether a send is reachable (only the run shows that).
- **The numbers.** The list has 46. The fixture (`socket-door.window-sends.json`, the record run after the cut) has 47. One difference: `session.status` (/status typed by hand) is in the fixture and refused on purpose. `gateway.ping` is in both.
- **The run with refusal on**, on the real app with a scratch engine and a stand-in model, walked every path above. It covered start-up and 14 routes, a message, a tool, a card rejected and run, a background program stopped, a sub-agent, a stop, a question answered, steer by `/steer` and by button, a queued message deleted, the pickers, attach, `@` and `/`, nine offered commands, a new Session, `/title`, restore, branch, the company name saved, the Chief of Staff's chat, a reconnect, a new Workspace and a hire. Refusals: only the table's. `session.status`, then `slash.exec` and its fallback `command.dispatch` (`/plan x` typed by hand), and a data-folder file I attached on purpose. That last one shows "Drop files: Not on the list…" and the chip turns red. A second run after point 2's late rules covered the chat, card, `/config`, `/reasoning`, a new Session, a question, steer, queue, attach, restore, branch, Asks first, routes, a hire and a reconnect: 0 refusals.
- **What a person loses:** a lost turn's Discard; editing or sending now a queued message (this engine's rows offer only Delete); a redirect (Joyfillia queues); the connection-request card's answer; a second try of a failed slash command; pictures from a remote engine; the hidden panes. Not ours: attaching a picture fails on `main` too (`/api/chat/image-upload` is not on the api door's list).
- **`clarify.lock`, corrected:** the conversation's question card sends it (`store/clarify.ts`), not only the bots pane. It stays, held to a question the engine asked on that relay and has not closed (`QUESTIONS_ANSWERED`).
- **The `@file:` run.** The engine's own expansion (`agent/context_references.py`, as `prompt_turn.py:731` calls it, with `cwd` and `allowed_root` = the Session's folder) ran on a scratch home with the data folder at `~/.hermes`, as on a real install. Output: `'@file:.hermes/config.yaml what': marker reached the model: True`; `memories/MEMORY.md` and `sessions/other.json`: True; `'@file:.hermes/.env what': False; warnings: ['… sensitive credential file and cannot be attached']`; `@folder:.hermes` listed the folder. Every Session of the run, Bot Chats and the Chief of Staff's included, ran in the home folder (`state.db` `sessions.cwd`). **So this is a hole on `main` today, through `prompt.submit`:** any message can hand the model the data folder's config, memories and other conversations. With the data folder outside the Session's folder, the engine refused (`outside the allowed workspace`). Proposed: main refuses `prompt.submit` and `session.steer` text whose `@file:`/`@folder:` references (the engine's `REFERENCE_PATTERN`) resolve into a protected folder, or cannot be resolved against the Session's folder. Slice 3 closes most of it anyway: Sessions held to Workspaces, and no Session in the home folder. Also to judge: `@git:`/`@diff` (git in the Session's folder) and `@url:` (in the run, no content came back and the listener saw no request). Not built.
- **Left open:** `file.attach` checks, then the engine reads, so a program that can write in that folder can swap the file in between. `ANSWERS_BY_KIND` still answers `display.install.sudo` with a value; that card belongs to the hidden screen pane. Keep it or drop it: yours.
- **Merged with `main`** (brief 282's approval door). In `socket-relay.ts`, `reserve` takes 282's `label` fourth and my voice `path` fifth, and `engineDial` takes the path. One of 282's tests sent an unlisted `event` frame from the window, which slice 2 refuses before it is sent. It now sends a listed `prompt.submit` carrying the same look-alike card, and still checks that the observer never sees it. The pre-commit Python lint refused the merge for one line from `main` (`joybot-engine/tests/test_low_start.py:90`, `code` unpacked and never used); I renamed it `_code`, which changes no behaviour. After the merge: electron with `approval-door`, 12 files, 239 passed; `src/api` and `plugins/joybot`, 221 files, 2,495 passed; typecheck exit 0; lint 0 errors.
- Checks, from `apps/desktop`: electron (socket-relay, socket-door, local-gateway.test, api-door, relay-port-forward, socket-relay-ipc, fs-ipc*): 11 files, 195 passed. `--project ui src/api`: 40 files, 225 passed. hermes-bots, joybot, settings, prompt actions and slash: 490 files, 5,234 passed, 2 skipped (already there). Typecheck exit 0. Lint 0 errors. The engine check prints nothing. Each point's test was seen failing without its fix. Today's problem: yes. Next change: easier. The list, its record and the engine's table are tied by tests, and a new engine name fails one test.

**Slice 3, the approach (no code; the add-on changes, so it waits for your yes).**
- **The file:** `<data folder>/joybot/folders.json`, `{"version": 1, "engine_start": "<the add-on's start id>", "folders": [{"kind": "workspace", "id": 3, "path": "<absolute>"}, {"kind": "copy", "of": 3, "path": "<folder>/.worktrees/session-…"}, {"kind": "agent", "agent": "chief-of-staff", "path": "…"}]}`. The data folder is one Low cannot write (262). It is written whole: a temporary file, then `os.replace`.
- **Who writes it, and when:** only the add-on, through one function in `store.py`. At start-up (`attach.py`, before the socket serves). When a Workspace is made (`store.py:1600`), moved (`set_folder`, `:1625`) or renamed (`:1647`; only the name changes, written anyway). When a copy is made or dropped (`session_copies.py:291`, `:323`, and `history_copies` for a team's). No Workspace is ever deleted today (no `DELETE FROM workspaces`); a future delete writes it too. `addon/joybot/VERSION` goes up by one (156 on `main` today, so 157).
- **Main, missing, old or unreadable:** fail closed. Every frame that names a folder is refused, with the refusal sentence. "Old" means its `engine_start` is not the running engine's. On a first start the add-on writes the file before the engine serves, so a person never meets the gap, unless the add-on fails, and then a new conversation cannot start. Your call: that, or a plain sentence ("Joyfillia is still setting up").
- **Folders today besides Workspaces and copies:** none. Bot Chats (Frank's, the Chief of Staff's first conversation) send no `cwd` (`canonical-chat.ts` `createCanonicalChat`), so the engine uses the home folder. That is the `@file:` hole's way in. Proposed: each Agent's Bot Chat runs in a folder of its own that the add-on lists (`kind: agent`), and main refuses a create with no `cwd`. Which folder, and whether the Chief of Staff gets one without a Workspace, is yours.
- **How main compares:** whole identities, as 281. The asked folder is resolved by real path and compared, as a whole, with each listed folder resolved the same way. A subfolder of a Workspace is refused; tell me if the composer's folder picker should reach subfolders.
- **The three methods:** `session.create` `cwd`, `session.mutate` `workspace` `cwd`, and `complete.path` `cwd`. `complete.path`'s `word` must stay inside that folder too: no absolute path, `~` or `..`, otherwise it lists any folder by name. The relay already waits on a check (`file.attach`), so these three wait on the file's read the same way.

**After re-review 291, 30 November 2026, Opus 5.5, commits `a0c14cdb47` to `e827daa541`, one per point (plus the lint's blank lines).**
1. **Finding 1 (`a0c14cdb47`):** `profiles.configure` takes only `name`, `profile`, `soul`, `ui_meta`, `ui_meta_expected_revisions`; one test row per other key the engine takes.
2. **Finding 3 (`27114bf159`):** every key the engine declares (`tui_gateway/contracts/*.py`, with parent classes) on a late rule and its callers never send is tried alone, with a value of its type, and refused; `cli.exec`'s five words each changed alone.
3. **Finding 4 (`ce7e568b0d`):** the refused-on-purpose table is committed (`electron/socket-door.refused-on-purpose.json`), compared exactly, and lists **155 names** by pane (bots pane 48, the engine's chat and shell 106, the window's client 1). The commit says 156: `prompt.resolve_unknown` left it in the next commit. A send from anywhere under `src/` that is on neither list fails.
4. **Point 8 (`39e311849f`):** the Discard is back. Caller: `discardLostPrompt` (`src/app/chat/composer/discard-lost-prompt.ts:4`, from `queue-slot.tsx:118`) sends `{session_id, admission_id}`; `src/api/canonical-protocol.ts:460-466` adds `execution_generation`. Handler: `gateway/session_controls.py:940` `resolve_unknown`, which demands exactly those three keys. Rule: those three, plus `profile` if sent; nothing else (tested).
5. **Finding 5 (`d32b956ae1`):** `ANSWERS_BY_KIND['display.install.sudo']` is gone (tested). `server-requests.ts:907` still handles that card, but only the hidden screen pane, which is off, asks for it.
- **The numbers.** List 47, fixture 47. List only: `prompt.resolve_unknown`. Fixture only: `session.status` (refused on purpose).
- **Checks, 30 November, from `apps/desktop`:** electron (socket-relay, socket-door, local-gateway.test, api-door, relay-port-forward, socket-relay-ipc, fs-ipc*, approval-door): 12 files, 242 passed. `--project ui src/api src/app/session`: 196 files, 1,769 passed, 10 failed, all in the two files that fail on `main` too (`profile-rail-fresh-chat-owner` 7, `ambient-local-owner` 3). `src/plugins/joybot`: 181 files, 2,270 passed. Typecheck exit 0. Lint exit 0, no warning in my files. The engine check prints nothing. Every new test failed before its fix.
- **Debt, as you asked:** the swap between main's check of `file.attach` and the engine's read goes in known issues (approach C below closes it). Writing that file is yours.

**Approach A: references in a message's text (no code; waits for your yes).** Read, not run.
- **No hook before expansion.** The Desktop expands `@file:`/`@folder:` in `tui_gateway/prompt_turn.py:731` (`preprocess_context_references`, `cwd` = `allowed_root` = the Session's folder) before the agent starts. The messaging doors do it in `gateway/session_context_refs.py`. `pre_gateway_dispatch` skips local turns. A plugin cannot take a built-in `@` prefix. The engine's deny-list (`_ensure_reference_path_allowed` → `agent/file_safety.get_read_block_error`) has no extension point.
- **The one hook after it: `pre_llm_call`** (`agent/turn_context.py:918`). It runs in every agent turn, so every door at once, and may veto (`{"action": "block"}`). The add-on already holds it (the guard's `before_turn`). Its `user_message` is the expanded text; the tokens stay where they were typed (`context_references.py:264`). The add-on would:
  - re-parse with the engine's public `parse_context_references`;
  - resolve each path the engine's way, against the Session's folder;
  - veto any that lands in the data folder or another protected place (`own_places.py`).
- **What it costs:**
  - **The read has already happened.** The model never sees it, but the veto keeps the typed text in `display_metadata.withheld_prompt` (`turn_context.py:865-885`). Here "typed" is the expanded text, so the file's contents would be stored and shown in the transcript. That is a leak to the window, not to the model. To confirm on a scratch home before relying on it.
  - **The hook gets no `cwd`.** The add-on would look the Session up by `session_id`; when it cannot, it fails closed.
  - **`_resolve_path` is private.** Copying its rule is drift; importing it is fragile. Fail closed if the import breaks.
  - **The hook does not run** on agents with `_persist_disabled` (background review). Those take no typed `@`.
- **So the rule cannot live wholly in the engine's parser.** Proposed, in order:
  1. **Slice 3 (B), first.** No conversation runs in a folder that holds the data folder. Today a Bot Chat runs in the home folder, and a Workspace may be the home folder too (`_existing_folder` refuses the data folder and what is inside it, not a folder that holds it). With B, `allowed_root` keeps `@file:` inside a safe folder, by the engine's own resolution, for every door. That closes the hole as you met it.
  2. **The add-on's `pre_llm_call` veto as a second wall.** It catches what slips past B (a junction inside a Workspace, the shared folders below). If the withheld-text leak is confirmed, the veto's message must replace the stored text, or this wall waits.
  3. **Main's rule on `prompt.submit`/`session.steer` text, only if you want the window held without the add-on.** Main finds the engine's grammar (`@file:`, `@folder:`, quoted forms, `:line` ranges), resolves each path against the Session's folder as main knows it from B, and refuses through `refusePlace`/`refuseDataFolder`. It refuses ordinary messages that:
     - quote a reference to the data folder or a credential file while talking about it;
     - paste text containing such a reference;
     - hold an email-like `x@file:` or `@folder:` token at a protected path.
     A path that does not exist is not refused. Its weakness: a second copy of the engine's grammar, which drifts when the engine changes it.
- **The always-allowed folders** (`tools/credential_files.py:248`, `context_references.py:503-544`). They sit under each Agent's own engine home, so they are shared by all of that Agent's conversations, not split per conversation:
  - `cache/documents`: files dropped or downloaded;
  - `cache/images`: pictures;
  - `cache/web`: fetched pages;
  - `cache/spillover`: tool output too large for the conversation;
  - `cache/delegation`, `cache/screenshots`, `cache/audio`, `cache/videos`, and generated media;
  - `attachments`: the composer's file drops;
  - `composer-pastes`: long pastes. This one is in every engine home, the root's included, so it can be shared across Agents.
  
  **Yes:** one conversation of an Agent can read another's through `@file:` or `@folder:` (which lists them) on these folders. Across Agents only where both resolve to the same home (the root's `composer-pastes`). Narrowing it would mean the add-on's veto refusing these folders unless the file was staged for this Session. That is a product choice; it would take away re-using an old attachment.

**Approach B: slice 3 again, "main decides" (no code; waits for your yes).**
- **Where main gets the candidates.** From the add-on's API, which main reads itself with its own credentials (the same door the window uses, `dashboard/plugin_api.py` `/summary`: each Workspace's `folder`; the copies from `session_copies.py`). Not a file: nothing the engine can write is trusted. When main cannot read it, every frame that names a folder is refused (fail closed).
- **Every candidate passes main's own refusal**, whoever proposed it: `refusePlace` plus `refuseDataFolder` (`fs-ipc.ts:145-285`), whole identity, real path. One addition: a folder that **holds** a protected place is refused too. Today only `how === 'move'` checks that; the `cwd` check needs it, or the home folder passes.
- **A Workspace the window made without main's folder dialog** (typed path through `POST /workspaces`, or `/folders/new` in `~/Joyfillia/<name>`) is listed like any other and judged the same way when a conversation starts. A bad one cannot start a conversation and gets the refusal sentence. The add-on's own check is not trusted for this.
- **A listed folder swapped for a junction.** Main records each folder's identity when it judges it (device and inode; on Windows, volume serial and file id, read by `fs.stat` with `bigint`). Main judges again and compares it on every frame that uses it. A junction or replacement changes the identity, so the frame is refused. The engine still opens the path later; that window is the same kind of debt as `file.attach`'s, and A's second wall covers references.
- **Main asks for an absolute `cwd`, as typed.** A relative path, `~`, or a path that differs from its real path only by case or separators is compared after resolving. A raw relative or empty `cwd` is refused, never filled with the home folder.
- **Subfolders.** A conversation starts in a Workspace's own folder or in one of its copies (`<folder>/.worktrees/session-xxxxxxxx`, matched exactly against the add-on's list), never in a subfolder.
- **The three methods:** `session.create` `cwd`, `session.mutate` `workspace` `cwd`, and `complete.path` `cwd` (with `word` held inside it).
- **`session.resume` of Sessions already in the home folder.** Main checks the resumed Session's stored `cwd` (from the engine's reply, before the window gets the stream) and refuses a resume whose folder fails. The person then sees the refusal sentence instead of the conversation. Two ways to soften it, both yours: show such old conversations read-only, or let the add-on move them to the Agent's own folder once B's Bot Chat folder is chosen. Until then they are refused, not opened in the home folder.
- **Bot Chats follow.** Their folder and the sentence for "still setting up" are the Owner's. The approach works for Workspaces and copies first. Bot Chats keep failing closed (no `cwd` is refused) until their folder is chosen and listed by the add-on. That makes this the Owner's decision before B can ship whole: today it would refuse every Bot Chat.
- **Changes:** main (`socket-door.ts` late rules, a small reader of the add-on's list, the holder check in `fs-ipc.ts`); the add-on only if it must list the copies with their Workspace (VERSION 156 → 157).

**Approach C: `file.attach` by a copy main makes (no code; waits for your yes).**
- Main opens the named file once, read-only, without following a final link (Windows: no reparse point).
- Main judges that **open** file: its identity and real path (`fs.fstat`, and the handle's final path) through `refusePlace`/`refuseDataFolder`. A folder is refused (attach takes files).
- Main copies from that same handle into a staging folder the engine already allows (the Agent's `attachments`, under a new random name), with a size cap.
- Main rewrites the frame's `path` to the copy and sends it. The engine reads the copy only. Swapping the original after the check changes nothing.
- **Costs:**
  - The copy uses disk until the engine's attachment cleanup removes it.
  - A file over the cap is refused with a sentence (yours).
  - `image.attach` takes the same road.
  - Attaching a whole folder stays refused.

**The slow test (30 November 2026, `8037298093`).** It was the time limit. "No code in the window sends the engine maker's shared metrics…" parsed all 2,306 files under `src/` once per name, three times: 11.5 s alone. It now reads the one parse the refused-on-purpose table already makes (`windowSends`). Result: 2.0 s, and the whole file 27 s to 4 s. The check is as strong as before: the engine must declare each name, and a planted sender in `src/store/shared-metrics.ts` still fails it.

**Slice 3, step 1: main decides the folder, for Workspaces and copies (30 November 2026, Opus 5.5, commits `51afec8381` to `977cb74375`, tests first, one slice each).**
- **What it does.** Three frames name a folder: `session.create` `cwd`, `session.mutate` `workspace` `cwd`, and `complete.path` `cwd`. The door hands that folder to the relay (`socket-door.ts` `WORK_FOLDER_PARAMS`). The relay holds the frame, and every frame after it, until main's judge answers (`work-folders.ts`, the same hold `file.attach` uses). The judge passes a folder only when all of this is true:
  - it is absolute as typed, with no `~`, `.`, `..`, space at either end or control sign; on Windows a drive's folder only (no share, `\\?\` or `\\.\`);
  - it exists and is a directory;
  - by real path it is a Workspace's own folder, or `<that folder>/.worktrees/session-<8 hex>` (never a subfolder, never a copy of a subfolder);
  - it passes main's refusal asked as the new `work` kind (`fs-ipc.ts` `refuseWorkFolder`): not inside, and not holding, the data folder, the app's own places, the places beside them (`.ssh`, the Start-up folders, the PowerShell profiles…) or the system's, by name and by identity;
  - its identity (device and file id) is the same at the start and at the end of the check, by its name and by its real path.
- **The person's words.** A refused folder gets the existing -32003 sentence. When main cannot read the Workspaces, nothing passes and the window is told the Owner's words: "Joyfillia is still setting up. Try again in a moment."
- **`complete.path`** now has a late rule: `word`, `cwd`, `session_id`, `profile` only. The path part of the word (after one `@` and `file:`/`folder:`) may not start with `/`, `\`, `~` or a drive, and has no `..` part. Before, it listed any folder's names by an absolute word, whatever the `cwd`.
- **Which credential, and which address.** Main reads `GET /api/plugins/joybot/summary?today_from=…&profile=default`, the Workspaces Joyfillia's screens read (`brain/api.ts`), with a credential it already holds for its local engine:
  - a grant minted per request from the engine's own descriptor (`fetchJsonForBackend` → `nativeGatewayHttpHeaders`);
  - above Medium, the door key (`door-key.ts`).
  The request is main's own: a fixed path, no connection id, nothing from the window. It goes only to the local engine. **Found while building:** the window can change main's primary connection (`hermes:connections:set-primary`). So main does not use the api door's general route: it asks `ensureBackend(null, { passive: true })` and refuses to read unless that is the local engine (`gatewayEndpoint`). It never starts an engine. One read serves 2 s; a failed read is not kept.
- **One change to the approach you approved: copies.** I wrote "matched exactly against the add-on's list". The add-on's list of copies is itself read from git inside the Workspace folder (`history_copies.copies`), which an Agent's commands can write. So main recognises a copy by real path instead: the exact name, directly under that Workspace's `.worktrees`. A copy swapped for a link or junction resolves elsewhere and is refused (tested). A folder an Agent makes under that name is, at worst, a folder inside the Workspace. It also needs no add-on change, so `addon/joybot/VERSION` stays 156 for step 1 and goes to 157 with step 2. Say if you want the add-on's list as well.
- **Threat note (step 1).**
  - **Closes:** a driven window, or a command at Low that drives it, starting or moving a conversation into the home folder, the data folder, a folder that holds either, or any non-Workspace folder; and listing names anywhere by `complete.path`.
  - **Still open, until steps 2–4:** a create with no `cwd` (Bot Chats; the engine then works in its own folder, the home folder) passes. Step 3 closes it. A resumed conversation already in the home folder runs; step 4 closes it.
  - **Still open, accepted:** between main's last check and the engine's use there is a gap of microseconds. If the folder is gone by then, the engine falls back to its own folder, the home folder (`session_workdir.py:71`, `_completion_cwd`, which a create uses too, `:255`). The swap is not impossible, only very narrow. `config.get` `project` `cwd` (a read of a folder's project, not work in it) is not judged.
  - **Side effects to know:** a Workspace that is the whole Documents, AppData or home folder can no longer start a conversation (each holds a protected place). The window's own default folder, when it is not a Workspace (the engine's projects or a configured folder: `resolveNewSessionCwd`), is refused too. The walk must show whether a Joyfillia screen still sends one.
  - **Not done on purpose:** no secret or path is logged. The relay logs the method name and why only.
- **Each new test failed without its fix.** Nine mutations, each failing its test:
  - in the judge: the identity compare, the refusal, the copy's Workspace, the failed read not kept;
  - `work` holding;
  - the word rule;
  - the folder handed on;
  - the setting-up sentence;
  - no judge means refused.
- **Checks, 30 November, from `apps/desktop`:**
  - electron (socket-relay, socket-door, local-gateway.test, api-door, relay-port-forward, socket-relay-ipc, fs-ipc*, approval-door, work-folders): 14 files, 258 passed;
  - typecheck exit 0;
  - lint exit 0, no warning in my files;
  - the engine check prints nothing;
  - `src/` tests not run: no file under `src/` changed.
- **What you must run on Windows and see (step 1).** Wait on the second app until Joyfillia has finished starting, then:
  1. A new Session in a Workspace starts; an "On a copy" Session starts and answers.
  2. Typing `@` in the composer still offers the Workspace's files. `@C:/` and `@~/` offer nothing.
  3. A Workspace made of the home folder (through the add-on's door, which step 2 closes) cannot start a conversation: the refusal sentence, and one `[socket-relay] refused session.create (a folder main does not let a conversation work in)` in the log.
  4. Right after start-up, before the engine serves: a new Session reads "Joyfillia is still setting up. Try again in a moment."
  5. Frank's Bot Chat still starts (no `cwd`, as before).
  6. The log has no path.

**A: the withheld-text question, run on a scratch home (30 November 2026).**
- The run mirrors the Desktop path: `preprocess_context_references(typed, cwd, allowed_root=cwd)`, then `run_conversation(expanded, persist_user_message=expanded)`, as `tui_gateway/prompt_turn.py:731-737` and `:800-801` call them. The veto was patched in as the engine's own test does (`tests/agent/test_pre_llm_block_hook.py`).
- The scratch script was `/tmp/probe/withheld.py`, with the engine's Python, `-I`. It had a scratch `HERMES_HOME`, and a file holding `MARKER-FROM-THE-FILE-7731` was typed as `@file:notes.txt what is in it`. Output:
  ```
  1. expanded by the engine: True | blocked: False
  2. turn: blocked_by_plugin_pre_llm_call | api calls: 0 | reply: Refused: a protected place.
  3. stored row content has the file's text: False
  4. stored display_metadata.withheld_prompt has the file's text: True
  5. transcript (what session.resume shows) has the file's text: True
  6. rows in state.db holding the file's text: 1
     transcript user text: '@file:notes.txt what is in it\n\n--- Attached Context ---\n\n📄 @file:notes.txt (7 tokens)\n```\nMARKER-FROM-THE-FILE-7731\n\n```'
  ```
- **So:** a vetoed turn never reaches the model, but it stores the expanded text, file contents included, and the transcript shows it to the window. The cause is in the engine: the Desktop passes the expanded text as `persist_user_message` (`prompt_turn.py:800-801`). An ordinary, not-vetoed turn stores the same expanded text as its row.
- **For the second wall:** a veto alone does not keep the file out of the transcript. The add-on cannot change what the engine stores, because the engine is not edited. I see no way for `pre_llm_call` to fix this. So B (and step 3) is the wall that counts, and the veto only protects the model. Not run on the full socket: the prompt.submit row staged before the turn is rewritten by the same code (`_withhold_blocked_prompt`). I would confirm that on the walk.

**Steps 2 to 4 and C: proposals (no code; each waits for your check of step 1).**
- **Step 2, the add-on's door.**
  - Where: `_existing_folder` (`dashboard/plugin_api.py:132`). It is the one gate for both doors that take a Workspace's folder: `POST /workspaces` and `PATCH /workspaces/{id}` `folder`, plus `/folders/look`. `store.set_folder` and `create_workspace` are reached only through it.
  - The rule: refuse a folder that holds the data folder or a place `own_places` protects, by real path and identity. `own_places`' `HOLDING` kinds name this case. I would read its places rather than write a second list.
  - The sentence: yours.
  - **A Workspace that already is such a folder:** kept and listed. Main refuses every conversation in it (step 1 already does). The add-on's `PATCH` lets the person choose another folder. The screen's sentence for it is the same one.
  - Threat: a driven window can no longer make the home folder a Workspace.
  - Run on Windows: making a Workspace of `C:\Users\<name>` is refused with the sentence; `C:\Users\<name>\Projects` passes.
- **Step 3, an Agent's own folder.**
  - Proposed place: `<home>\Joyfillia\Agents\<agent id>`, for example `C:\Users\Ann\Joyfillia\Agents\chief-of-staff`. That is beside the Workspaces `/folders/new` makes in `<home>\Joyfillia\`, under the Agent's id (`[a-z0-9_-]`, safe on every disk). Made by the add-on when the Agent is hired, and at start-up for Agents that have none.
  - Listed for main: as `agents: [{id, folder}]` in `/summary`. Main accepts that exact folder for that Agent's own conversations, with no copies and no subfolders. A create with no `cwd` is then refused.
  - **Labelled like a Workspace's folder: yes.** The Agent's commands run at Low; without the label they cannot write a single file in their own folder, and say so. The folder holds nothing of Joyfillia's. The cost: like every Workspace folder, any Agent's command at Low can write in it.
  - The chat sends as `cwd`: the folder the add-on lists for that Agent, from `createCanonicalChat` (`plugins/hermes-bots/canonical-chat.ts`, a `JOYBOT:` change), read from `/summary`.
  - Run on Windows: Frank's Bot Chat starts in `…\Joyfillia\Agents\frank`; a file it writes lands there; `@file:` in it offers only that folder's files.
- **Step 4, read-only old conversations.**
  - How the screen knows, with the least change outside Joyfillia's screens: main already sees the engine's frames on the relay. On a `session.resume` reply it reads the Session's `cwd` and judges it.
  - When the judge says no, main remembers that session id for that window. Every frame that runs something in it is refused with your sentence: `prompt.submit`, `session.steer`, `slash.exec`, `session.mutate` except `rename`/`archive`, `file.attach` and `complete.path`. Reading (`session.resume`, `session.events.since`) passes.
  - The box: one small IPC, `joyfillia:session:read-only(id)`, answered from main's own record. Joyfillia's composer wrapper uses it to show the sentence instead of the box.
  - **Rule 1:** that box is new on screen, so it needs a drawing the Owner approves before it is built. Your sentence covers its words, not its look.
  - Also: a conversation in a since-deleted Workspace, or in a subfolder, fails the same judge. "Started in your home folder" would be wrong for it. A second sentence is the Owner's.
  - Threat: a driven window cannot continue a conversation that works in the home folder.
  - Run on Windows: an old home-folder Session opens and reads; sending shows the sentence; nothing reaches the engine (log line).
- **C, the size cap.** The engine's own figures (`tui_gateway/prompt_attachments.py:15-23`): a file named by path has no cap (copied in chunks); bytes sent inline have 256 MiB, "the native Desktop reader's own attach cap"; images by bytes 25 MiB; PDFs 50 MiB or 25 pages. Proposed: **256 MiB**, the engine's and Electron's own inline cap. Anything larger is refused with your sentence, "This file is too large to attach here."

**Slice 3, step 2: the add-on's door refuses a folder that holds Joyfillia's own files (30 November 2026, Opus 5.5, commits `4e99baacf4` and `c849dbed96`; `main` merged first at `e836f02df3`).**
- **Where:** `_existing_folder` (`dashboard/plugin_api.py`), the one gate for every door that takes a Workspace's folder: `POST /workspaces`, `PATCH /workspaces/{id}` `folder`, and `/folders/look` (which looks before a Workspace is made). Nothing else calls `store.create_workspace` with a folder or `store.set_folder`.
- **The rule is own_places', not a second one:** `own_places.holds_own(folder, data_folder)`, a new public function in the module that owns the places. It is true when `Places(data_folder).kind(folder)` names any kind. That covers `ABOVE`: the data folder, `profiles`, every home, and every folder that holds the data folder, up to the drive. It is also true when the folder holds the Low shell (`RUN`) or the store's witnesses, each by every spelling (`_forms`).
- **The order and the words:**
  1. The data folder, or a folder inside it, keeps its words: "That folder is where Joyfillia keeps its own files. Choose another."
  2. A whole drive keeps its words.
  3. Only then a holder is refused, with your sentence: "A Workspace cannot be your whole home folder. Choose a folder inside it." (`HOLDS_OWN`).
- **A Workspace that already is such a folder:** kept and listed. It can still be renamed and given another folder (tested). Main refuses every conversation in it (step 1).
  - **Not yet the same sentence:** today main answers such a conversation with the general refusal. To show your sentence there, main's judge would return a third verdict when the folder is a listed Workspace's but fails the `work` refusal, and the relay would answer with `HOLDS_OWN`. That is a small main change, not built: step 2 was the add-on only. Say if you want it, with step 3 or now.
- **`addon/joybot/VERSION` 156 → 157.**
- **Threat note (step 2).** Closes: a driven window (or a command at Low that drives it) making the home folder, or any folder above the data folder, a Workspace through the add-on's own door, and the Low label that `_let_low_work_in` would then put on it (Low could write in the home folder). Main's step 1 already refused conversations there; this closes the door where the folder is taken. Not covered by this rule: a folder that holds the person's `.ssh` or PowerShell profile but not the data folder. own_places does not list those, but main's `work` refusal does, so no conversation starts there.
- **Tests first** (`joybot-engine/tests/test_api.py`, `test_own_places.py`). Before the fix, the two door tests failed and the kept-Workspace and drive tests passed (they protect behaviour). With `holds_own`'s holder part removed, its test fails.
- **Checks, 30 November, Linux sandbox, the engine's Python (`/tmp/hvenv`, the lock's dev group):**
  - the new tests: `test_api.py -k "holds_the_data_folder or whole_drive_keeps"` 4 passed; `test_own_places.py -k holds_own` 1 passed;
  - ruff clean; the engine check prints nothing;
  - **the whole add-on suite:** 13,472 passed, 504 skipped, 11 failed, none from step 2:
    - `test_tool_lines.py::test_the_add_ons_version_is_raised_for_brief_232` pins VERSION to "155". It fails on `main` too (156 there). Updating that pin is yours.
    - The other ten fail the same way with step 2's door taken out (the file put back as it was before, same run: 11 failed; with it, 10): `test_team_api.py` ×5 (`KeyError: 'clash'`/`'merged'`), `test_team_report_doors.py` ×2, `test_plugin_shelf.py` ×1 (a swap after the walk not refused), `test_history_online.py` ×1, and one that passed on the second run. All are git, timing or Linux-sandbox cases, none about a Workspace's folder.
  - The app's checks: not run, since no file under `apps/` changed in step 2.
- **What you must run on Windows and see (step 2):**
  1. Making a Workspace of `C:\Users\<name>` (by the folder dialog, or typed): refused with the sentence, nothing made.
  2. `C:\Users\<name>\Projects` passes.
  3. Moving an existing Workspace's folder to `C:\Users\<name>` is refused, and the folder is unchanged.
  4. A Workspace made before this (if one is in the test data) is still listed, and a new Session in it is refused by main.

**Proposed for the ledger (yours to word and write):**
- Ruling: (30 November 2026, the orchestrator, brief 275 slice 3) **main reads which Workspaces exist only from its own local engine, and never starts one to ask.** Main asks the add-on itself (`/summary`), with the credential it already holds for that engine (the grant minted per request; the door key above Medium). When main's primary connection is anything but its local engine (the window can change it), the read fails and no folder passes: the person reads "Joyfillia is still setting up. Try again in a moment." Rejected: the api door's general route (it follows the primary connection, which the window can point at another engine), and a list the add-on writes into the data folder (shown wrong by review 291). If wrong: a person whose engine is not the local one cannot start a conversation in a Workspace until it is.
- Ruling: (30 November 2026, the orchestrator, brief 275 slice 3) **a Session's copy is recognised by main by real path and exact name** (`<the Workspace's folder>/.worktrees/session-<8 hex>`), not by the add-on's list of copies. Rejected: the add-on's list, which is read from git inside the Workspace's folder, where an Agent's commands write. If wrong: a folder an Agent makes under that exact name can hold a conversation; it lies inside the Workspace, which that conversation could reach anyway.

**Step 3: what a person sees, and an Agent let go (answers; not built).**
- **Seen in the app: nothing new.**
  - The folder is made by the add-on; no screen lists or names it.
  - In the Agent's own chat, `@` offers that folder's files (none at first), and a file the Agent writes lands there.
  - Outside the app, the person finds it in Explorer under `Joyfillia\Agents\<agent id>`, beside the Workspaces' folders.
  - Whether the chat's bar names the folder is the open ledger question of 20 November; nothing is built for it.
- **An Agent let go:** today no Joyfillia screen lets an Agent go. No screen sends a profile delete, and the api door's list has none. When one comes, I propose:
  - The folder and its files are kept. Joyfillia does not delete a person's files unasked.
  - It is no longer listed for main, so the Agent's old chats open read-only (step 4).
  - An Agent hired again with the same id gets the same folder back, files included. If that surprise is wrong, a new id per hire avoids it.

**The refused slash command (`/status`).**
- **Where the sentence comes from:** main's relay. A refused request is answered with error -32003 and `REFUSAL.message`, "Not on the list of what this app may send to its engine." (`electron/socket-relay.ts`). The composer prints a failed command's error as `error: <message>` (`app/session/hooks/use-prompt-actions/slash-session-commands.ts:79`).
- **Not offered:** it already is not. Since slice 2 the menu and `/help` offer only the commands whose road main passes (`plugins/joybot/slashOffer.ts`, read by `isDesktopSlashSuggestionWithOptions`); `/status` is not among them. The line appears only when a person types `/status` by hand: the composer still sends a command it does not offer.
- **Proposed (small, `JOYBOT:`, no new element):** a typed command that is not offered is not sent. The dispatcher (`slash.ts`, where it already answers an `unavailable` command with one line) answers it the same way, with one line in the Owner's words: proposed "/status is not available in Joyfillia."; the existing wording is "/status is not available in the desktop app." Nothing then reaches main or is logged. The refusal sentence stays for anything else main refuses. Say yes and the words, and it goes with the next go.


**Slice 3, step 1, send-back 1: closed (30 November 2026, Opus 5.5, commits `f6be78818d`, `8d4ffa7cc6`, `fce3f3088e`).** Paths under `apps/desktop/electron/`. Step 2 is unchanged (`4e99baacf4`, `c849dbed96`, reported above).

- **A. Your Windows run.**
  - The judge now runs as the host it is on (`work-folders.test.ts` `judgeWith`, `platform: process.platform`). Windows' own rules therefore run on Windows: case-blind compare (`:87`), junctions everywhere links are made (`junction()`, `fs.symlinkSync(…, 'junction')`; a symbolic link elsewhere).
  - The typed-path rules run as both systems on every machine: `WINDOWS_TABLE` and `POSIX_TABLE` (`:192`).
  - 9 of 9 pass on Linux. Not run on Windows here.
- **B1. The engine gets the folder main judged; judged again when something runs.**
  - The frame is rewritten to the real path judged: `socket-relay.ts:540` (`sendWith`, `socket-door.ts:593`). The typed text never reaches the engine.
  - Each conversation's folder is recorded from the engine's reply to create, move, branch or resume (`socket-relay.ts:237`, `learnt` `:555`). A branch inherits its parent's record (`:582`). A resume never replaces a record main already holds (`:587`).
  - Re-judged before `prompt.submit`, `session.steer`, `slash.exec` and every `session.mutate` but the move (`socket-door.ts:208`; `socket-relay.ts:512`). `again` refuses a folder whose volume, file id or real path differs from the record (`work-folders.ts:191-198`).
  - **The review's case, on real folders with junctions:** `socket-relay.test.ts:598`.
    - An alias is made and a session is started through it. The engine is handed the Workspace's own folder.
    - The alias is then re-pointed at another folder. The next message **passes**, because nothing the engine holds names the alias any more; the conversation goes on in the folder judged. That is stronger than refusing it.
    - The case that must be refused is refused: a session in a copy, the copy swapped for a junction to another folder, the next message refused, and a new create through the swapped copy refused too.
    - The same case at the judge: `work-folders.test.ts:114`.
- **B2. `complete.path` leaves the judge; the word rule stays.**
  - Shown in `socket-door.ts` `WORK_FOLDER_PARAMS` `:194`; the rule is `:290`.
  - The engine lists the Session's own folder whatever `cwd` the window sends: `gateway/session_complete_path.py:38` lists `policy.cwd`, and with no `session_id` it lists nothing (`:15-40`).
- **B3. `cwd_explicit`.** `socket-door.ts:233` `heldExplicit`:
  - It passes only beside a `cwd`. `false` passes only with no Agent named, `''`, or `default`; `false` with a named Agent is refused.
  - That is the case where the engine would use the Agent's own folder (`gateway/session_policy.py:450-451`, `:510`).
  - Joyfillia's screens send it only beside a `cwd` (`app/session/hooks/use-session-actions/session-create-request.ts:139`).
  - Test: `socket-door.test.ts:1306`.
  - **For your walk:** if the screens send `false` with a named Agent in a normal start, that start is now refused. I did not meet such a case in the code, but did not run the app.
- **B4. A time limit; nothing waits that need not.**
  - Every check has 3 s (`socket-relay.ts:96`, `within` `:99`). Past it, a folder gets "still setting up" and a file is refused (fail closed). Test: `:472`.
  - Stops, cancels, Approval answers and every answer to the engine's request go at once (`socket-door.ts:214` `NEVER_WAITS`; `socket-relay.ts:451`). Test: `:496`.
  - **How order is kept inside one conversation:** one lane per conversation (`socket-relay.ts:326`, `:462`). Each held frame chains on the lane's promise (`hold` `:496`), so a conversation's frames reach the engine in the order sent, and a refused one does not block those behind it.
  - A new conversation (a create with a folder) gets a lane of its own. A frame with no conversation and nothing to check goes at once.
  - **Two consequences to know:**
    - A stop can now overtake a message of the same conversation still being checked. The stop then meets no turn, and the message runs after it.
    - Slice 2's test now expects a ping to go ahead of a file still being checked (`socket-relay.test.ts:315`, assertion changed from "nothing overtakes" to "nothing of its conversation overtakes"). That follows your ruling 4; the file's own conversation keeps its order.
- **B5. A Workspace made a moment ago.** On a miss, one fresh read of the Workspaces, then "no" (`work-folders.ts:163`). Test: `work-folders.test.ts:262`.
- **B6. A file id of 0 is refused** (`work-folders.ts:157`). Test: `work-folders.test.ts:154`.
- **B7. `passive` never starts the engine.**
  - `ensureBackend` hands its caller's `passive` and whether a primary boot is up or in flight to `joinPrimaryBoot` (`main.ts:10469`). The join throws "no warm backend" when none is (`primary-boot-join.ts:42`).
  - Tests: `primary-boot-join.test.ts:140` (the join) and `:164` (main's text: `main.ts` cannot be loaded in a test).
  - **Change in behaviour:** passive callers (sidebar tagging, the install-id resolver, the window's passive reads) no longer start a primary engine that is down.
- **B8. `config.get` `project.cwd`: judged, and rewritten to the real path** (`socket-door.ts:203`).
  - Why: Joyfillia's composer sends it for every new Workspace Session (`app/session/workspace-session-target.ts:75`, `:125`; `app/session/hooks/use-cwd-actions.ts:42`, `:83`), so a Workspace's folder passes as before.
  - Not sending it would break the composer's read of that Workspace's project.
  - A folder that is no Workspace's is now refused there too. No conversation may work there anyway.
- **B9. The words.** Proposed, yours to give to the Owner: **"A conversation can only work in a Workspace's own folder. Start it from a Workspace, or choose another folder for that Workspace."** (`work-folders.ts:25`, used at `socket-relay.ts:140`). A refused file keeps the old sentence.

**Gaps, not closed by this step:**
- A conversation main never recorded passes run frames unchecked until steps 3 and 4. That covers a Bot Chat created with no `cwd`, a conversation from before main restarted that is not resumed through this relay, and a resume whose folder judges "no".
- `complete.path` is not re-judged on run frames; it lists the Session's own folder.
- The record lives in main's memory (at most 4,096 conversations; the oldest is dropped, and then passes as unrecorded).

**Checks (30 November 2026, Linux, this sandbox):**
- The four changed modules' tests (`socket-relay`, `socket-door`, `work-folders`, `primary-boot-join`): 104 passed.
- Typecheck: clean. Lint on the changed files: clean.
- Our own screens' tests: 181 files, 2,270 passed.
- The engine is untouched: `git diff --stat v0.23.1 -- …` prints nothing.
- The electron set: 4,898 passed, 15 failed in 13 files, all of the engine's app (file modes as root, preload, signing, MSIX, SSH, the computer's Python). None imports a changed module.
- Mutations, each caught by a test: the typed path sent, `again` skipped, branch not inherited, resume replacing, urgent frames waiting, no time limit, one lane for all, `cwd_explicit` without `cwd`, `false` with an Agent, a file id of 0, no fresh read, `again` without identity, `passive` ignored, `ensureBackend` not handing on `passive`.
- **Not run:**
  - Windows: yours.
  - The app.
  - The full screen run.
  - The add-on suite (step 2's code is unchanged since its report).
- Only the last commit's tree was type-checked; the first two may not type-check alone.

**After your Windows run of step 2 (30 November 2026, Opus 5.5; `main` merged at `ed2d4c3df2`).**
- **The whole-drive test** now posts the drive of `tmp_path` (`tmp_path.anchor`): "/" here, the drive on Windows. Same rule proven on both (`joybot-engine/tests/test_api.py:855`). Product code unchanged. Commit `5828b3d984`.
- **The version pin** is "157" (`joybot-engine/tests/test_tool_lines.py:1097`), with `VERSION` 157. Same commit.
- **The home-folder sentence in main.** Commit `71e7d4154a`.
  - When a listed Workspace's own folder fails main's `work` refusal, the judge says why (`work-folders.ts`, `because: 'workspace-holds-own'`). The person then reads "A Workspace cannot be your whole home folder. Choose a folder inside it." (`WORKSPACE_HOLDS_OWN`, the add-on's `HOLDS_OWN`).
  - A copy of a Workspace, or any other refused folder, reads the proposed `FOLDER_REFUSED`. This holds at create and on a turn's re-judge alike (`socket-relay.ts` `folderRefusal`).
  - Tests: `work-folders.test.ts` "a listed Workspace that main's refusal turns down…"; `socket-relay.test.ts` "a named folder passes…" (ids 3 and 9).
  - Mutations, each caught: the plain "no" always, a copy given the Workspace's words, the relay's general words always, `because` dropped by the relay, the Workspace's words always.
- **Checks (Linux):**
  - `test_api.py`, `test_own_places.py`, `test_install.py`, `test_tool_lines.py`: 962 passed, 14 skipped.
  - The four changed modules' tests (`socket-relay`, `socket-door`, `work-folders`, `primary-boot-join`): 100 passed.
  - Typecheck and lint: clean.
  - The engine is untouched.
  - Not run: Windows, the app, our screens' tests (no file under the plugin changed since the 2,270 above).

**Slice 3, step 1, send-back 2 of 2: re-review 293 closed (30 November 2026, Opus 5.5; `main` merged at `9ccb95a741`; commits `120772ab06`, `18c554f53f`, `9f7732ef5e`).** Paths under `apps/desktop/electron/`.

- **N1. The record is the engine's answer, judged.**
  - Main records a conversation's folder only from the engine's reply (`socket-relay.ts` `learnt` `:695`):
    - `info.cwd` of a create or a resume, which is the engine's own `policy.cwd` (`gateway/session_local.py:471`);
    - `cwd` of a move (`hermes_state_mutation_prepared.py` `workspace_in_transaction`);
    - for a branch, the parent's record.
  - The session ids are the ones the engine answers with. The folder is judged like any other (`judgedAnswer` `:297`).
  - A create never replaces a record. A resume or a move replaces one only with a newer engine `revision` (`keep` `:283`, `:287`).
    - Why the revision: an exact retry of an old move returns its old receipt without moving (`gateway/session_mutations.py`, "the durable receipt is the result"). The old receipt carries the old revision, so it does not win.
  - A folder that fails is kept, so the conversation is refused, when the create named a folder or main already keeps the conversation (`:732`). A resume never turns a kept record into none.
  - On each turn a kept folder is judged again by identity, or by its path when it never passed (`stillThere` `:307`).
  - Tests: `socket-relay.test.ts:584`; the review's probes on real folders at `:694`.
    - A create with the title of an existing conversation: the engine answers with that conversation in its swapped copy. The record is not replaced, and the next message is refused.
    - With no record (a conversation from before a restart), the engine's answer is judged, kept as refused, and the next message is refused.
- **N2. An id in flight is refused** (`room` `:570`, `inFlight` `:405`, `:535`). The engine's reply frees it (`answered` `:687`). The probes are in `socket-relay.test.ts:694`:
  - Two creates with one id: the second is refused, the first's reply records the copy, and after the swap the next message is refused.
  - A ping reusing a create's id is refused; the create still records.
- **N3. Nothing is forgotten into passing. I chose "refuse".**
  - No record is ever dropped (cap 65,536, `:136`).
  - At the cap, a frame that would need a new record is refused (`room` `:570`): a create, a branch, or a resume or move of a conversation main does not keep.
  - Why not "ask the engine": main would have to send its own requests on the window's socket, a new door to build and check. A person never reaches 65,536 conversations in one run of the app.
  - The refusal uses the list's sentence; words are the Owner's if wanted.
  - Test: `socket-relay.test.ts:842` (cap lowered to 2 through `mostRecorded`; the first record is still judged).
- **N5. A stop means stop.**
  - A `session.interrupt` or `prompt.cancel` marks its conversation's held turns (`prompt.submit`, `session.steer`, `slash.exec`) as dropped (`:542`, `TURNS` `:142`). When their turn comes they are not sent; the window gets an error (`:647`).
  - Proposed words for the Owner: **"Stopped before it was sent."** (`STOPPED_BEFORE_SENT` `:146`).
  - A held attach, another conversation's message, and a message sent after the stop all go.
  - Tests: `socket-relay.test.ts:540` (both stops), and `:506`, whose last assertion is now the drop.
- **N6. Each wait has a cap, and each fails closed.** Test: `socket-relay.test.ts:884`.
  - Held bytes: 16 MB per relay; past it the relay closes (`:86`, `:609`).
  - The 64 held frames: now tested.
  - Replies awaited: past 256, the request is refused, never dropped (`:138`, `room`).
  - Requests in flight: past 4,096, refused (`:88`). I used 4,096, not 1,024, because the existing burst test sends 2,000 requests to a stand-in that never answers.
  - An id: at most 128 characters or a safe whole number, else the relay closes (`socket-door.ts:218`, `:573`; `socket-relay.ts:180`). Test: `socket-door.test.ts:1315`.
- **N7. Rename and archive pass even when the folder is gone** (`socket-door.ts:210`). They run nothing: the engine's `_METADATA` in `gateway/session_mutations.py`. Every other operation is still judged. Test: `socket-door.test.ts:1274`.
- **N8. The home-folder sentence only when true.**
  - `fs-ipc.ts` marks only the refusal of a folder that holds Joyfillia's own places (`HOLDS_OWN_FILES` `:134`, `:217`). `work-folders.ts:197` reads that mark.
  - A listed Workspace refused for any other reason reads the general words.
  - Tests: `fs-ipc-work-folder.test.ts:92`, `work-folders.test.ts:159`.
- **N4. I agree with your reading, with the engine line.** The guard's Workspace hold works from the resolved folder: when the copy's path leads outside every Workspace, `found is None: return written` (`joybot-engine/addon/joybot/folder.py:2030-2031`). That turn is then held as a conversation in no Workspace is held, like a Bot Chat today. That is the reach a command at Low has from any folder; its level is not moved.
- **Mutations, each caught (23):**
  - N1: a create replaces; a create's failing answer not kept; a move recorded from the request.
  - N2: an id in flight allowed; a reply does not free its id.
  - N3: no record cap; the cap refuses a kept conversation's resume; a resume drops a kept record; a stale move replaces.
  - N5: a stop drops nothing; a stop drops every held frame.
  - N6: no byte cap; no 64-frame cap; no awaited cap; no in-flight cap; no id cap; a long id leaves the relay open.
  - N7: rename judged.
  - N8: the mark ignored; the mark always set.
  - Also: branch not inherited; a refused path passing.
  - One mutation survived first because my test's folder equalled the substitute. I added a case where the move's reply names a different folder, and it is now caught.
- **Still open until steps 3 and 4:**
  - A conversation main does not keep still passes on its turns: a Bot Chat with no folder, a conversation from before main restarted until it is resumed into a Workspace, and a resume whose folder fails.
  - A create with no `cwd` (step 3).
  - Within one turn (N4), `approval.respond` and `clarify.lock` are not judged again. `complete.path` and `rollback.list` read the engine's `policy.cwd` unjudged.
  - A branch's exact retry, for a branch main never recorded, takes the parent's current record.
- **Checks (Linux, this sandbox, 30 November 2026):**
  - The changed modules' tests plus `fs-ipc`: 175 tests, 173 passed. The 2 `hardening` file-mode failures are the sandbox's own.
  - The whole electron set: 4,906 passed. The same 15 failures in the same 13 files as before; none in a changed module.
  - Our own screens' tests: 2,270 passed.
  - Typecheck and lint: clean. The engine is untouched. No dependency, key or debug line in the diff.
  - **Not run:** Windows, the app, the add-on suite (no add-on file changed).

**Slice 3, step 1, after review 294: the small go before the merge (30 November 2026, Opus 5.5; `main` merged at `45e8ee1067`; commits `741fb4e04f`, `70b5a10c3e`).** Paths under `apps/desktop/electron/`.

1. **A request with no id, or `id: null`, now closes the relay** (`socket-door.ts:576`; `socket-relay.ts` treats `why: 'id'` as a frame it cannot read).
   - **Why close, not refuse:** a refusal is an answer addressed by id, so a request without one cannot be told anything. Letting it through would leave its reply unrecorded. And the window's own client never sends one.
   - **Shown that no screen sends one:**
     - Every frame on the main socket comes from `apps/shared/src/json-rpc-channel.ts`. Requests get `createRequestId(++this.nextId)` (`:309`, sent at `:363`; the desktop's `createRequestId` is `nextId => nextId`, `src/api/client.ts:579`). Pings get `heartbeat-<n>` (`:636`, sent at `:649`). Answers carry the engine's own id (`:407`).
     - A grep of `src/` for other `jsonrpc: '2.0'` writers finds only test fixtures. The other sockets (`browser-terminal.ts`, `voice-*.ts`) are not the main socket.
     - The fixture `socket-door.window-sends.json` records method names, not whole frames, so it cannot show ids. The grep is the proof.
   - **The review's probe:** `socket-relay.test.ts:845`. A create of a copy with no id, and with `id: null`, closes the relay; nothing reaches the engine. Door rule: `socket-door.test.ts:1318`.
2. **The two loosenings now have tests:** `socket-relay.test.ts:866`.
   - An engine request carrying an in-flight id (it has a `method`, `:717`) frees nothing and spends no awaited reply. The create's own reply still records, and the swapped copy's next message is refused.
   - `"1"` is not `1` (`idKey` `:168`). A ping with id `"1"` goes while `1` is in flight, and a reply to `"1"` settles nothing.
3. **A move under an earlier id of a reset conversation: not real, no fix.** A conversation has one working folder, under one id:
   - The policy, with its `cwd`, is stored under the id the request names (`POLICY_PREFIX + session_id`, `hermes_state_mutation_prepared.py:13`). A move writes it there (`:38`).
   - A reset keeps the policy at the conversation's id and only adds a transcript row, the new `target` (`hermes_state_mutation_reset.py:13-14`, `:29-37`). The move's update of the target's `cwd` column (`hermes_state_mutation_prepared.py:91-94`) is for the sidebar.
   - A turn runs on the id it names: `SessionRef(..., params['session_id'])` (`gateway/session_controls.py:326`), restored only from a receipt stored under that same id (`gateway/session_local_recovery.py:119-122`, `owned_receipt`, which refuses a receipt whose `session_id` is another id).
   - An earlier segment's id has no policy. A turn under it is refused or mounted read-only (`gateway/session_history_mount.py:71-80`), and a move under it fails (`runtime_coordination_required`, `hermes_state_mutation_prepared.py:15`).
   - So the id main records for a move (the reply's `session_id`, the id sent) is the id whose folder the turns use.
4. **The words:**
   - The in-flight, awaited and record-cap refusals no longer read the list's sentence (`room` `socket-relay.ts:578`). Proposed for the Owner:
     - **"Joyfillia has too much to do at once. Wait a moment, then try again."** (`TOO_MUCH_AT_ONCE` `:147`): an id already in flight, 4,096 requests in flight, 256 replies awaited.
     - **"Joyfillia has opened too many conversations since it started. Restart Joyfillia to start a new one."** (`RESTART_FOR_MORE` `:148`): the record cap.
   - A create with no folder is not refused at the cap (`:593`), and past the cap its reply is not recorded (`:742`), so a Bot Chat still starts. Tests: `socket-relay.test.ts:905`, `:954`.
- **Mutations, each caught:**
  - the `'method' in message` check removed;
  - `idKey` dropping the type;
  - a request with no id allowed;
  - `id: null` allowed;
  - a create with no folder refused at the cap;
  - a create with no folder recorded past the cap;
  - the record cap reading the busy words;
  - the busy words reading the list's sentence;
  - the awaited cap and the in-flight cap reading the restart words.
- **Checks (Linux, this sandbox):**
  - The whole electron set: 4,908 passed; the same 15 failures in the same 13 files as before.
  - Our own screens' tests: 2,270 passed.
  - Typecheck and lint: clean. The engine is untouched. No dependency, key or debug line.
  - **Not run:** Windows, the app.

**Slice 3, step 3: approach, an Agent's own folder (30 November 2026, Opus 5.5; `main` merged first). No code until you answer.**

*Files and order of slices (each slice tested, committed and reported on its own):*
1. **The add-on makes and lists the folder.**
   - A new `joybot-engine/addon/joybot/agent_folders.py`: the folder's name from an agent id, `ensure(agent_id)`, and `listed()`.
   - `dashboard/plugin_api.py` `/summary` adds `agents: [{id, folder}]`.
   - `__init__.py` `register` calls `ensure` for every Agent at start-up.
   - `VERSION` 158, and the pin in `tests/test_tool_lines.py`.
   - Tests: `tests/test_agent_folders.py`, plus `test_api.py` for `/summary`.
2. **Main accepts an Agent's folder** (`apps/desktop/electron/work-folders.ts`).
   - `foldersIn` reads `agents` beside `workspaces`.
   - An Agent's folder passes only as itself: no copies, no subfolders. It is still judged like any folder: the `work` refusal, the real path handed on, recorded from the engine's reply.
   - A listed Agent folder whose real path is not its own path (a link or a junction) is refused.
   - Tests in `work-folders.test.ts`, and one relay test on real folders.
3. **The Bot Chat sends the Agent's folder as `cwd`.**
   - `plugins/hermes-bots/canonical-chat.ts` `createCanonicalChat` (`:542`) is a `JOYBOT:` change in the engine's app. It asks Joyfillia's plugin for the folder, through a resolver that `plugins/joybot` registers from the `/summary` it already reads.
   - With no folder it sends no create and throws. The person sees it through the existing `notifyBotOpenFailure` (`:277`): nothing new on screen, one new sentence (below).
   - Tests in `canonical-chat` and `plugins/joybot`.
4. **Then a create with no folder is refused.**
   - `socket-door.ts`: `session.create` requires `cwd`.
   - `socket-relay.ts`: the cap's exemption for a create with no folder goes, as there is none left.
   - Door and relay tests. Then the Report.

*Where the folder is made, and when it cannot be:*
- **Start-up:** `register` makes one for every Agent that has none, the Chief of Staff (id `default`) included.
- **Hire and first chat:** hiring is the window's `profiles.create` to the engine (`plugins/joybot/hermes.tsx:666`), which the add-on never sees. So `/summary` makes the folder for any listed Agent that lacks one.
  - Its cost: a read with a side effect, at most one `mkdir` and one label per Agent, ever.
  - The Bot Chat reads `/summary` before it creates, so a new hire's folder exists at its first chat.
- **Labelled for Low** with the Workspaces' own `_let_low_work_in` (`plugin_api.py:158`; `low.py:322` `label_low`, which already refuses the data folder and system places).
- **When it cannot be made** (no room, no right, a file in the way, a link in the way): the Agent is listed with `folder: null`. The Bot Chat sends nothing and the person reads, in the existing failure notice, a sentence that is the Owner's. Proposed: **"Joyfillia could not make a folder for this Agent. Check that your home folder has room, then try again."**
  - A folder already there is used as it is, if it is a real folder: not a link, a junction, or a file.
- **Let go:** the folder and its files are kept (agreed).

*The id as a folder name:*
- An agent id is the engine's profile name, `^[a-z0-9][a-z0-9_-]{0,63}$` or `default` (`hermes_cli/profiles.py:349`, `validate_profile_name` `:399`). So it has no separator, no dot, no `..`, no drive, no space and no upper case. Lower case only means no two ids fold to one folder on Windows.
- **But Windows device names are valid ids:** `con`, `prn`, `aux`, `nul`, `com0`-`com9`, `lpt0`-`lpt9`. An Agent named "Con" gets id `con`, and `Agents\con` cannot be made.
  - Proposed: such an id's folder is `<id> (Agent)`, for example `Agents\con (Agent)`. No id holds a space or a bracket, so it never clashes.
- `agent_folders` re-checks every id against the same rule. The ids come from the folder names under `profiles` (`attach.agent_homes`), which an engine bug or a hand could make. It then checks that the made path's parent is exactly `Agents`, by real path. Anything else gets no folder.
- **The test of a hostile id:** `..`, `../x`, `a/b`, `a\b`, `C:x`, `\\server\x`, `x.`, ` x`, an empty id, 65 characters, upper case, Unicode, `nul` and `COM1`. Each yields no folder, or the `(Agent)` name, and nothing is made outside `Agents`. A link already at `Agents\<id>` is refused, not followed.

*Which screens start a conversation with no folder today* (by grep; the fixture `socket-door.window-sends.json` records methods, not frames). Every create goes through `session.create` on the door; `onboarding.start` is not on the list.
- **The Bot Chat**, every Agent's own chat, the Chief of Staff's too: `plugins/hermes-bots/canonical-chat.ts:542`, reached from `openBotCanonicalChat` (`plugins/joybot/hermes.tsx:9`) and the hire dialog (`plugins/hermes-bots/create-dialog.tsx:712`). No `cwd` today. Slice 3 gives it one.
- **The composer's send with no conversation open** (`use-prompt-actions/resolve-target-session.ts:127`, `slash.ts:287`, then `use-session-actions/session-create-request.ts:139`). It sends `cwd` only when one is set; a Workspace Session always sets it (`workspace-session-target.ts:73`, `:123`). With no Workspace chosen it sends none. **Your walk:** say whether any Joyfillia screen shows that composer with no Workspace. After slice 4 it is refused with the folder sentence.
- **Group rooms** (`plugins/hermes-bots/group-turns.ts:395`): no `cwd`, and already refused by the door, which does not take `room_plumbing`. Not changed.
- **Branch by messages** (`use-session-actions/index.ts:2652`, `:2668`): already refused, since the door does not take `messages`.

*A person with chats in the home folder, after this step and before step 4:* **they still open and still run, as today.** Main never recorded them, so their messages pass unjudged. Their old Bot Chat is found by `session.list` and resumed (`canonical-chat.ts` `findExistingCanonicalChat`), so it stays in the home folder. Only a Bot Chat made new after this step works in the Agent's own folder. This stays open until step 4.
- **A wrinkle for step 4:** a create titled "Bot Chat" returns the existing one (`gateway/session_controls.py:507`, `resolve_titled_session`). So a new Bot Chat for an Agent that already has one in the home folder needs that old one renamed or archived first. That is step 4's choice, not built here.

*Threat note:*
- **Gained:**
  - After slice 4, no conversation can start outside a Workspace's folder, its copy, or an Agent's own folder: not the home folder, and not a folder the window names.
  - A driven window with a hostile profile name cannot place a folder outside `Agents`.
- **Costs:**
  - An Agent's folder is labelled Low, so any Agent's command at Low can write in any Agent's folder, as in any Workspace's. It holds nothing of Joyfillia's.
  - Main does not bind a folder to its Agent: Frank's folder could hold Stella's conversation, if the window asks. Binding would need the create's `profile` on every reply. Proposed: not now; say if you want it.
  - `/summary` makes folders. A window that polls it makes at most one per Agent.
- **A junction planted at `Agents\<id>`:** `<home>\Joyfillia` is not labelled, so Low cannot make one there unless a Workspace is `<home>\Joyfillia` itself (step 2 allows that). For that case:
  - the add-on refuses to list a link;
  - main refuses an Agent folder whose real path is not itself;
  - `again` refuses a swap after a conversation started.

*What you run on Windows, and see on the real app:*
1. At start-up every Agent, the Chief of Staff too, has `…\Joyfillia\Agents\<id>`. `icacls` shows `Mandatory Label\Low`.
2. Hire "Con": the folder is `Agents\con (Agent)`.
3. A new Bot Chat for a new Agent:
   - it starts there;
   - a command writes a file there at Low;
   - `@file:` offers only that folder's files;
   - the log shows the create's `cwd` as that folder.
4. An old Bot Chat in the home folder still opens and still runs.
5. With a file named `Agents` in `…\Joyfillia`, the Bot Chat shows the sentence and nothing reaches the engine.
6. After slice 4, your probe of a create with no `cwd` is refused.
7. The step's main-process tests, the add-on's tests, our screens' tests, typecheck and lint.


**Slice 3, step 3, slices 1 to 3: built (30 November 2026, Opus 5.5). Stopped before slice 4, as you asked.**

*The two questions.*
1. Today's problem: a new Agent's chat, the Chief of Staff's too, works in `<home>\Joyfillia\Agents\<id>`, not the home folder, and main lets it start there and nowhere near it.
2. The next change: easier. Each rule has one owner: `agent_folders.py` makes and lists the folder, `work-folders.ts` judges it, `canonical-chat.ts` sends it. Step 4 only makes the door require `cwd`.

*Slice 1, the add-on makes and lists the folder* (commit `524177f919`).
- `joybot-engine/addon/joybot/agent_folders.py`:
  - `:49` `spelled`: the kept names case-blind (`con`, `prn`, `aux`, `nul`, `conin$`, `conout$`, `com`/`lpt` with 0 to 9 and ¹ ² ³), and a name ending in a dot or a space, get ` (Agent)`. The same rule on every system.
  - `:57` `folder_name`: `default` or the engine's profile rule, re-checked; anything else gets no folder.
  - `:80` `_way_in_is_plain`: `Joyfillia` and `Agents`, where they exist, must be real folders at their own place before anything is made.
  - `:101` `ensure`: makes the folder only when it is missing; refuses a link, a junction or a file in its place; refuses the data folder, a folder inside it, or one holding Joyfillia's own files (`own_places.holds_own`); labels for Low only when newly made; never raises.
  - `:133` `listed`: every Agent `attach.agent_homes` lists, with its folder or `null`.
- `dashboard/plugin_api.py:374` `_agents_listed`, and `:407` `/summary` answers `agents: [{id, folder}]`.
- `__init__.py:618` `_own_agent_folders`, called in `register` (`:635`): every Agent's folder at start-up; never stops the add-on.
- `VERSION` 158, and the pin in `tests/test_tool_lines.py`.
- **`/summary` makes folders: your four points.**
  - Only for an Agent the engine lists (`attach.agent_homes`) that has no folder. Never for any other id: the id list is the engine's, re-checked by name.
  - At most once per Agent per run (`_tried`, `:41`). After that, a missing folder is only looked for, never made.
  - When it cannot be made, the Agent is listed with `folder: null`. When the listing itself throws, `/summary` answers `agents: []` and everything else as before (test `test_api.py`). Nothing is thrown at the whole summary.
  - Its cost: 3.3 ms per poll with 11 Agents (Linux, scratch folders). Not measured on Windows.
- **A failed make is tried again on a click, never on the poll** (your ruling, after my first report).
  - `agent_folders.py` `listed(data_folder, again=...)`: `again` is the Agent whose own chat asks; it is tried again only when the engine lists it.
  - `/summary` takes `make_folder` (at most 64 characters). Only the chat's own read sends it (`brain/api.ts` `agentFolder`); the poll (`brainApi.summary`) never does, and its test pins its exact address.
  - Its cost: a window that sends `make_folder` again and again makes at most one attempt per call, for one listed Agent with no folder. A name the engine does not list makes nothing.
  - So "then try again" in the proposed sentence is true: the next click tries again.
- Tests: `tests/test_agent_folders.py` (15), `test_api.py` (3), `test_first_set.py` (1, `register` makes the folder).

*Slice 2, main accepts an Agent's folder* (commit `05240b700d`).
- `apps/desktop/electron/work-folders.ts`:
  - `:109` `foldersIn` reads `agents` beside `workspaces`. An answer without `agents` (an older add-on), or with `agents` written wrong, lists none and still judges the Workspaces.
  - `:172` an Agent's folder passes only when the folder judged is it by real path, **and** its listed path is its own real path (`:175`). `Agents` turned into a junction after the listing leads nowhere. No copies (the copy rule reads only Workspaces), no subfolders, not `Agents` itself.
  - The rest is unchanged and applies: main's `work` refusal, the real path handed on, the identity, `again` on every run frame. The Workspace sentence (`workspace-holds-own`) is never given for an Agent's folder.
- Tests: `work-folders.test.ts`, 4 new; `socket-relay.test.ts`, 1 new on real folders (a create there passes with its real path; a subfolder is refused; `Agents` swapped for a junction to the home folder refuses the next message).

*Slice 3, the Bot Chat sends the Agent's folder* (commit `0267a27e64`).
- `plugins/hermes-bots/canonical-chat.ts`, `JOYBOT:` comments:
  - `:64` `bindAgentFolder`;
  - `:69` `NoAgentFolderError` (`noAgentFolder: true`);
  - `:79` `agentFolderFields`;
  - `:581` the create sends `cwd` and `cwd_explicit: true` (the door wants it for a named profile).
  - With no folder: no create, and the open rejects.
- `plugins/joybot/brain/api.ts:374` `brainApi.agentFolder(id)`: a fresh `/summary` read naming the Agent (`make_folder`), which also makes a new hire's folder, or tries a failed one again. An add-on that cannot be read throws; it is never read as "no folder".
- `plugins/joybot/hermes.tsx:214` `bindAgentFolders` (lint lets only `hermes.tsx` reach `hermes-bots`), called in the plugin's `register` (`plugin.tsx:72`).
- **With nothing bound** (the engine's own `hermes-bots` tests): a create names no folder, as upstream. In Joyfillia the plugin binds it at `register`, before any screen. Slice 4's door refuses such a create, so the wall stays in main.
- Tests: `canonical-chat-agent-folder.joybot.test.ts` (4), `brain/api.test.ts` (2), `plugin.test.ts` (1).

*A correction to my approach: where the person reads it.* I wrote that the person sees the failure through `notifyBotOpenFailure`. That was wrong for Joyfillia. That notice belongs to the roster pane, which Joyfillia never shows. Joyfillia's screens open a chat through `openAgentChat` (`hermes.tsx:236`), and each one shows its own words on failure: "Couldn't open this conversation" (`shell/Sidebar.tsx:1083`, `screens/Home.tsx:423`, `screens/Inbox.tsx:393`, `screens/Approvals.tsx:265`).
- **So after slice 3, an Agent with no folder shows "Couldn't open this conversation"**, not the proposed sentence.
- Showing the sentence there is new wording on four screens (rule 1). Proposed: where a screen marks the open as failed, it keeps the error and shows the sentence when `noAgentFolder` is true. Not built: your and the Owner's yes first.

*What an existing Agent's Bot Chat does after this step.* `openBotCanonicalChat` finds the old "Bot Chat" first and opens it, without asking for a folder (test 4 in `canonical-chat-agent-folder.joybot.test.ts`). It resumes in the home folder. The Agent's own folder is made (at start-up and on `/summary`) but unused. Only an Agent with no Bot Chat yet gets one in its own folder. This stays until step 4.

*Debt for known issues (yours to file), two entries.*

*1. Main does not bind a folder to its own Agent.*
- What binding would gain: a driven window could not start Agent A's chat in Agent B's folder.
- What it would not gain: no other level of access (both folders carry the same Low label), and no folder outside `Agents` (main already refuses one).
- Revisit with step 4, or when Agents get identities of their own.

*2. The Low label does not keep Agents apart* (your ruling: taken as written, beside entry 1). Every Agent's commands run at the same Low level, and the label is per folder, so any Agent's command can write in every Agent's folder and every Workspace's. `Joyfillia` and `Agents` carry no label and stay closed to it. Fixing it needs an identity per Agent (an AppContainer or a user per Agent). Revisit with entry 1.

*Threat note: a correction to the Low label.* You wrote that `Agents` and the other Agents' folders are not writable by an Agent's command at Low. The first half holds; the second does not.
- `Joyfillia` and `Agents` carry no Low label. A Low command cannot write there: it cannot make, rename or plant a junction in them.
- The label is per folder, and every Agent's commands run at the same Low level. So **any Agent's Low command can write in every Agent's folder**, as it can in every Workspace's. Mandatory labels do not tell one Low process from another. Separating them would need an identity per Agent (an AppContainer or a user per Agent): not in this brief.
- What is newly writable at Low: the Agents' own folders, which hold nothing of Joyfillia's (refused when they would: `ensure`).
- Not run on Windows by me (no Windows here). On your run: `icacls` of `Agents` (no Low label) and of an Agent's folder (`Mandatory Label\Low`), and one Agent's Low command writing in another Agent's folder (expected: it can).

*Mutation checks* (each change made, its tests run, then undone):
- Slice 1, 15 tried, all caught after the fixes below. Four were for the retry on a click: the poll retrying, `again` ignored, `/summary` dropping `make_folder`, and any `make_folder` retrying every Agent. Two first missed, both redundant layers: a folder inside the data folder (now pinned on its own with `holds_own` turned off) and a link at the folder's place (the real-path compare refuses it too; the link check stays as a belt). `register` no longer making the folders was missed until the new `test_first_set.py` test.
- Slice 2, 5 tried. The listed-path rule is caught by `work-folders.test.ts`; the relay test alone misses it, because there the identity check catches the swap first. One gap found and closed: an `agents` that is a single object, not a list.
- Slice 3, 6 tried, 6 caught: a create with no folder, `cwd_explicit` dropped, the folder not sent, `register` not binding, an unreachable add-on read as "no folder", another Agent's folder.

*Checks run here (Linux sandbox, 30 November 2026, on the final code of the three commits):*
- **Typecheck:** `pnpm run typecheck` passes, 0 errors.
- **Lint:** `pnpm run lint` passes, 0 errors. The 427 warnings are in other files; the changed files have none.
- **Our screens:** `pnpm exec vitest run --project ui src/plugins/joybot`: 181 files, 2,273 tests passed. That run was before `make_folder` was added; the two files changed since (`brain/api.test.ts`, `plugin.test.ts`) pass, 32 of 32. The `hermes-bots` tests that load `canonical-chat`: 27 files, 249 passed, 2 skipped (both in `plugin-panes.test.tsx`, unchanged).
- **Main's tests:** `pnpm exec vitest run --project electron`: 15 failed in 13 files, the same 13 files as the baseline; 4,913 passed. New: `work-folders.test.ts` 14 of 14, `socket-relay.test.ts` 49 of 49.
- **The add-on, whole suite:** 13,486 passed, 504 skipped, 19 xfailed, 16 failed.
  - None of the 16 is in a file these slices touch.
  - 13 of them also fail at `e0d1cce405`, the commit before these slices (a scratch worktree, three runs on each side, the same 13 on both, varying run to run in the same way). These are the Linux failures already in known issues (brief 245): `test_team_api.py` ×7, `test_team_report_doors.py` ×2, `test_plugin_shelf.py`, `test_history_online.py`, `test_handed_ordinary_review199.py`, `test_history_copies.py` ×1.
  - The other 3 (`test_history_copies.py` ×2, `test_session_copies.py` ×1) failed only in the full run, with the main-process tests running beside it. They passed in all six reruns, with and without these slices.
  - Afterwards, the changed files alone (`test_agent_folders.py`, `test_api.py`, `test_first_set.py`, `test_tool_lines.py`): 775 passed, 9 skipped.
- **The engine is untouched:** `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- **The real home folder:** after every run, `/home/cloudroom-agent/Joyfillia` does not exist. No test wrote outside its scratch folders.
- **Not run:** the full screen run (`pnpm run test:ui`), the platform tests and the build: that is the end of the phase. Nothing on the real app: no Windows here.

*For your Windows run,* items 1 to 5 and 7 of my approach, plus:
- `test_each_kept_name_s_folder_is_made_for_real` (each kept name's folder made for real);
- the new relay test on real folders (junctions);
- the `icacls` and cross-Agent write checks in the threat note;
- `/summary`'s time with the real Agents.


**Slice 3, step 3, review 295's five points: built (30 November 2026, Opus 5.5; commits `7faae0c289` the add-on, `63444a2ba4` main). VERSION stays 158. Slice 4 not started.**

*The two questions.* 1. Today's problem: a race, a failed label, a deleted folder and a Workspace over `Agents` no longer leave an Agent's folder half-ready or open to Low, and a refusal names the Agent's folder. 2. The next change: easier. Each rule still has one owner: `own_places.by_agents_folders` keeps Workspaces and their labels away from `Agents`; `agent_folders.ensure` decides "ready"; `low.label_low_held` puts the label; main's judge picks the words.

*1. Two makes at once* (`joybot-engine/addon/joybot/agent_folders.py:143`). A make that finds the folder already made (`FileExistsError`) carries on, and `_real_folder_at` judges it like any folder found. Test: two threads on a barrier both reach the make, and both get the folder (`test_two_makes_at_once_both_take_the_one_folder`).

*2. A Workspace by `Agents`, and the junction between the make and the label.*
- The rule: `low.py:308` `by_agents_place` compares a folder's real path with `<home>/Joyfillia/Agents`: it is the place, lies in it, or holds it (`Joyfillia`, the home folder, the drive). It answers yes when the path cannot be resolved. `own_places.py:1192` `by_agents_folders` asks it of every spelling (`_forms`: a share of this computer, short names). A folder beside it (`Agents-old`, `Bakery`) is not refused.
  - The place is `low.py:302` `agents_place`, and `agent_folders` asks it there too (`:76`). It sits in `low` because `low` is the lowest of the three modules: `own_places` imports `low`. With the rule in `own_places`, `low` and `agent_folders` would each import it back, a loop `test_import_cycles` forbids. The full suite caught my first try at exactly that.
  - `dashboard/plugin_api.py:157` `_existing_folder` refuses it with `HOLDS_OWN`, as you said: a new Workspace, a moved one, and `/folders/look`.
  - `low.py:318` `_may_label` refuses it, so no Workspace's label is ever put there (`_away_from_own`, `:324`, is the old check, unchanged).
  - **The words do not fit:** `HOLDS_OWN` says "A Workspace cannot be your whole home folder. Choose a folder inside it.", which is untrue for `Agents`. Proposed for the Owner's list: "That folder holds the Agents' own folders. Choose another." Not built.
- **The junction between the make and the label: closed in code.** `low.py:355` `label_low_held` (the policy: `_away_from_own`) and `system.py:496` `label_low_on` (the call, in the seam where brief 168 keeps every system call; `test_system` holds `low.py` to its count) replace `icacls`, which follows a junction to its target, for an Agent's folder:
  - it opens the folder without following a link or junction (`FILE_FLAG_OPEN_REPARSE_POINT`), and holds it open without sharing it for deleting, so it cannot be renamed or replaced while labelled;
  - it labels only when what it opened is a folder, not a reparse point, and has the identity `ensure` judged a moment before (`system.file_id`, `agent_folders.py:149`: volume and file id as `os.stat` gives them, read from the handle the same way, `FILE_ID_INFO`, else the older values). A disk that gives no file id gets no label, and no folder;
  - it puts the same label as `icacls /setintegritylevel (OI)(CI)low` with `SetSecurityInfo` on that handle.
  - So a junction put at the place before the open is refused (a reparse point); another folder put there fails the identity; nothing can be swapped while it is held. The label never lands on a target.
  - **One difference from `icacls`:** what is already in the folder keeps its own label. Only what is made in it later inherits Low. A new folder is empty; a folder restored by hand keeps its files at Medium (Low can add files, not change those).
- **What stays open:** a Workspace at `<home>\Joyfillia` made before this version is kept, labelled Low. `Agents` made inside it inherits Low, so a command at Low can plant a link at a new Agent's place before it is made. Then `ensure` refuses the link: the Agent gets no folder (its chat cannot start), and nothing is labelled through it. Choosing that Workspace's folder again is now refused.

*3. A label that failed* (`agent_folders.py:115` `_labelled`, `:151`).
- The label's answer counts. `_ready` (`:50`) records, per Agent per run, the identity of the folder labelled. A folder there but not labelled this run is listed with `folder: null`.
- Each folder is labelled once per run, at its first listing (start-up), made or found. This also covers a folder made by hand or restored from a backup (review 295's case).
- After that, the poll never labels; the chat's own read (`make_folder`) labels again. Tests: `test_a_label_that_fails_leaves_the_folder_not_ready_until_that_agent_s_chat_asks`, `test_a_folder_already_there_is_labelled_once_per_run_too`, `test_the_folder_is_made_in_agents_and_labelled_for_low_once_per_run`.
- Its cost: one `SetSecurityInfo` per Agent at start-up, no process started (`icacls` was one process each). Not timed on Windows.

*4. A folder deleted while the app runs.*
- The add-on: the poll never makes it again; the chat's own read does, and labels it. Another folder put in its place (a new identity) is not ready until that read labels it (`test_a_folder_deleted_or_replaced_while_the_app_runs_is_made_and_labelled_again_only_on_that_agent_s_chat`).
- Main's words: `apps/desktop/electron/work-folders.ts:39` `AGENT_FOLDER_MISSING` (the step 3 sentence, still on the Owner's list). A refusal of a folder that, by its path, is an Agent's as the add-on lists it (gone, swapped, refused, or no longer the one judged in `again`) carries `because: 'agent-folder'` (`:189`, `:196`, `:271`). The relay answers it with those words (`socket-relay.ts:131`, `:184`, `:187`). A subfolder or any other folder keeps `FOLDER_REFUSED`.
- **What a person meets, honestly:**
  - A new Bot Chat for an Agent whose folder was deleted: the window's read makes it again, and the chat starts.
  - An existing Bot Chat whose folder was deleted: each message reads the folder sentence, and "try again" does not help yet. The window opens an existing chat without asking for its folder, and main's record keeps the old folder's identity (a resume replaces it only with a newer revision). Start-up makes the folder again, and after a restart the resume records it fresh. Proposed for step 4: on that refusal, the window asks `make_folder` and main records the folder again.

*5. A linked `Joyfillia`:* `test_joyfillia_itself_led_elsewhere_by_a_link_is_refused`; nothing is made in its target.

*Mutation checks* (each made, its tests run, then undone):
- The add-on, 16 tried, 16 caught: the race's loser gives no folder; the label's answer ignored; the poll labelling again; "ready" kept by id, not identity; "ready" never recorded; the label given another identity; no identity taken as one; the way in skipping `Joyfillia`; labels missing read as "not ready" where none exist; the place's compare with "lies in" only, or "holds" only; a place that cannot be resolved taken as "not by it"; one spelling only (caught by a Windows test: a share of this computer); `_existing_folder` without the rule; `_may_label` without the rule. Three were caught only after I added a test: no identity, a place that cannot be resolved, one spelling.
- Main, 6 tried, 6 caught: no Agent words; Agent words for any folder; `again`'s mismatch without them; Agent words on a yes; the relay dropping `agent-folder`; the relay giving `FOLDER_REFUSED`.
- `label_low_held` runs only on Windows: its three tests are yours (below).

*Checks here (Linux sandbox, 30 November 2026, on the final code):*
- **The add-on, whole suite:** 13,498 passed, 508 skipped, 19 xfailed, 15 failed.
  - None of the 15 is in a file these changes touch.
  - 11 are in the known Linux set (brief 245).
  - The other 4 flake the same way at `dc77c7de0b`, before these changes (three runs on each side: there 0 to 1 failed, here 1 to 2): `test_history_copies.py` ×1 and `test_team_api.py` ×2, git merges; and `test_secretscan.py` `[hex-last]`, which passed 5 of 5 alone (`secretscan.py` is untouched).
  - My first full run failed `test_import_cycles.py` ×2 and `test_system.py` ×2: my code made two module loops and put system calls outside `system.py`. Both were fixed in the code, with neither check's list changed; both pass now.
- **The changed add-on files alone** (`test_agent_folders`, `test_own_places`, `test_low`, `test_api`, `test_first_set`, `test_tool_lines`, `test_import_cycles`, `test_system`): 1,233 passed, 47 skipped.
- **Main's tests:** 15 failed in the same 13 files as the baseline; 4,914 passed. `work-folders.test.ts` and `socket-relay.test.ts`: 64 of 64.
- **Typecheck** passes, 0 errors. **Lint:** the four changed TypeScript files are clean; ruff is clean on the changed Python.
- **The engine is untouched:** the check prints nothing. **The real home folder:** no `Joyfillia` folder after any run.
- **Not run:** the three Windows tests of `label_low_held` and the share spelling (skipped here), the app, the full screen run.

*For your Windows run:*
1. `test_own_places.py -k share` (the Agents' place spelled `\\localhost\C$\…`), and `test_low.py -k "agents_folder"`: the label on the very folder, inherited by a new file, never on `Agents`; a junction at the place refused, its target never labelled; another folder put in the place refused. These take the identity judged before the swap, so they hit the window between the make and the label every time.
2. `test_agent_folders.py`, `test_own_places.py -k agents`, `test_api.py -k agents_own_folders`.
3. On the app, the junction by hand:
   1. `$a = "$env:USERPROFILE\Joyfillia\Agents"; mkdir C:\Temp\target; New-Item -ItemType Junction -Path "$a\junk" -Target C:\Temp\target`
   2. Hire an Agent named "Junk" (id `junk`), then open its chat. Expected: "Couldn't open this conversation"; `/summary` lists `junk` with `folder: null`; `icacls C:\Temp\target` shows no `Mandatory Label\Low`.
   3. `Remove-Item "$a\junk"` (the junction only), open the chat again: the folder is made, `icacls "$a\junk"` shows `Low Mandatory Level`, and the chat starts.
4. Delete `Agents\frank` while the app runs, then send a message in Frank's existing chat (if it was made in that folder): the folder sentence, not the Workspace one. Restart: the folder is back and the chat runs.
5. Choose `…\Joyfillia`, `…\Joyfillia\Agents` or `…\Agents\frank` as a Workspace's folder: refused with `HOLDS_OWN`.


**Review 295, after your Windows run: a path the rules will not judge (30 November 2026, Opus 5.5).**
- **The fault:** `by_agents_place` answered "cannot be told" only when `resolve` raised. Windows' `resolve` takes a NUL without a word, so `/no\x00where` was judged and answered False. On Python 3.14, `resolve` without `strict` raises almost never on either system: here a loop of links, a 300-letter name, a 6,000-letter path and a folder that cannot be entered were all answered. Only a NUL raised, and only on Linux. An empty path silently becomes the folder the process stands in.
- **The fix:** `low.py:308` `unjudged`: a path that is not text, empty, not absolute, or holds a control character (below 0x20, or 0x7F). It is refused before anything is resolved, on every system:
  - `by_agents_place` (`:317`) answers True for it;
  - `own_places.py:1198` `by_agents_folders` asks it of the folder itself before its spellings;
  - `_away_from_own` (`:336`) answers False for it, so `label_low` and `label_low_held` never label it.
  - Both still answer "cannot be told" when `resolve` raises (now `OSError`, `ValueError` or `RuntimeError`).
- **The tests:** yours unchanged, plus `test_a_path_the_rule_will_not_judge_is_taken_as_by_the_agents_folders_on_every_system` (empty, relative, a tab, a new line, 0x01, 0x1F, 0x7F, a NUL after a drive, not text) and `test_a_path_the_label_rules_will_not_judge_is_never_labelled_and_never_raises` (`.` and empty with the process standing in a scratch folder, so the old code would have judged that folder).
  - **A truly unresolvable path:** I can name none for an absolute path on Python 3.14, on either system. So `test_a_path_that_fails_to_resolve_is_taken_as_by_the_agents_folders` makes `resolve` raise, and holds the answer to it.
- **Who else relied on `resolve` raising:** only `_away_from_own`, fixed here.
  - Before this, an empty path given to `label_low` was judged as the folder the process stands in, and `Path("").is_dir()` is True there: `icacls .` would have labelled it. No caller passes one today: `_existing_folder` refuses an empty, relative or missing path first (and `is_dir` answers False for a NUL on both systems).
  - `agent_folders` judges only real paths of folders that exist, from ids checked by name.
  - The other `resolve` calls in `low.py` (`_stamp`, the tools store) judge no place for these rules.
  - One effect on Linux only: a real folder whose name holds a tab is now refused as a Workspace (`HOLDS_OWN`). Windows forbids such names.
- **Mutations:** 6 tried, 6 caught: the rule without the guard, `_away_from_own` without it, relative paths judged, control characters judged, 0x7F judged, a `resolve` error taken as "not by it".
- **Checks here:** the eight affected add-on files (`test_agent_folders`, `test_own_places`, `test_low`, `test_api`, `test_first_set`, `test_tool_lines`, `test_import_cycles`, `test_system`): 1,238 passed, 48 skipped. Ruff clean. No TypeScript changed. The full suite was not run again for this two-function change.


**Step 3, slice 4: a create with no folder (30 November 2026, Opus 5.5).**

*Before the code: who still sends a create with no folder.* Joyfillia's own screens never do. Every way a person starts a conversation there goes through `plugins/joybot/startSession.ts:28` `host.newChatInFolder(folder, …)`, which sets `$newChatWorkspaceTarget` to that folder. A grep of `plugins/joybot` for `newChat(`, `$newChatWorkspaceTarget`, `startFreshSession`, `NEW_CHAT_ROUTE` and `QUICK_TARGET_NEW` finds only that one call. What is left is the engine app's own paths. A person can reach them by keyboard, not from any screen:
- **The quick entry** (`Ctrl+Shift+Space`): on by default (`electron/quick-entry.ts:20`, `:369`). Its "new conversation" target (`app/contrib/hooks/use-quick-entry-bridge.ts`) sends `submitTextToNewSession` → `desktopSessionCreateParams(resolveNewSessionCwd())` (`app/session/hooks/use-session-actions/index.ts:809`). `resolveNewSessionCwd` (`store/projects.ts:168`) gives `''` in the Home scope, and otherwise the profile's stored folder (`store/session.ts` `workspaceCwdForNewSession`). In Joyfillia that is usually none, so the create usually has no folder.
- **`Ctrl+N`, `Ctrl+T`, and the palette's "New chat"** (`lib/keybinds/actions.ts:176`; `command-palette/index.tsx:830`): they open `/` with no Joyfillia draft, and the first message goes through `createBackendSessionForSend` (`index.ts:605–614`). It sends `''` when no Workspace was chosen or in Home; otherwise the last live folder, which can be a Workspace's. Read, not run.
- **The tile path** (`index.ts:1015`): `''` when a tile asks for no folder. No Joyfillia screen draws tiles.
- **Group rooms:** the relay is not started and the Bots pane is not drawn, so no person can reach them. **A correction to my step 3 Report** (line 605 above): the door does not refuse them. `api/canonical-protocol.ts` `prepareCreate` strips `room_plumbing`, so a room's create reaches the door as a plain create with no folder. After slice 4 it is refused for that reason.
- **An unbound Bot Chat:** none in Joyfillia. `bindAgentFolder` runs at hire, and the create sends the Agent's folder.
- **A branch with messages:** refused in the window already (`prepareCreate` throws on `messages`).

*What an Agent whose Bot Chat sits in the home folder does after slice 4: it still opens and still runs.* `openBotCanonicalChat` (`plugins/hermes-bots/canonical-chat.ts`, after `findExistingCanonicalChat`) opens an existing Bot Chat with `host.openSession`, which is a `session.resume`, never a create. Slice 4 judges only creates. The resume goes on as today: main does not record that conversation (its folder passes no judge), and its messages pass (`socket-relay.test.ts:689`, "a conversation main never recorded … passes as before"). Step 4 changes this. A chat that no longer exists is created afresh in the Agent's own folder. **No chat a person has today stops opening, so I built it.**

*The code:*
- `apps/desktop/electron/socket-door.ts:695–700`: after the shape rule, a `session.create` whose `cwd` is missing or `''` is refused with a reason of its own, `why: 'no-folder'`. The record says "a new conversation with no folder". It has a `JOYBOT:` comment. `cwd` that is not text stays `params`.
- `socket-relay.ts`: such a refusal answers the window with `NO_FOLDER_REFUSAL` (`:188`, `:781`), and the relay stays open. Every other refusal keeps `REFUSAL`.
  - The cap no longer exempts a create with no folder (`:603`), and nothing is left of "a create that named no folder" (`Awaited`, `expect`, `learnt`): every create that passes names one.
- **The words** (proposed, for the Owner's list): `work-folders.ts` `NO_FOLDER` = "A new conversation needs a folder to work in. Start it from a Workspace, or open an Agent's own conversation."
  - Step 3's `AGENT_FOLDER_MISSING` does not fit: no folder failed to be made. The person pressed a key that names none.
  - Like the other sentences, it is not shown on a Joyfillia screen. The quick entry and `/` show the engine app's error line.
- **Tests first** (they failed before the code):
  - door: "a create with no folder is refused, with a reason of its own; one in a folder still passes the list";
  - relay: "a create with no folder never reaches the engine, and the person reads why; the relay stays open".
  - Changed to match, nothing removed: the door's "sent" frames and the late-rule frame now carry `cwd`. The hold-order test's `create(8)` and the cap test's `create(9)` are now refused with the new words and never sent. The folder-hand-off test checks that `''` and none are refused before any judge.
- **Mutations:** 6 tried, 6 caught:
  - `''` let through;
  - "missing" let through;
  - the reason given as `params`;
  - the relay giving the list's words;
  - the door rule removed (caught by the relay tests);
  - a create's failing folder not kept.

*Checks here (Linux sandbox, 30 November 2026):*
- Door and relay tests: 100 of 100.
- Main's tests: 15 failed, in the same 13 files as the baseline.
- Typecheck: 0 errors.
- Lint: the five changed files are clean.
- No add-on file was changed, so the add-on suite was not run.
- **Not run:** the app. I have no Windows here. A walk would press `Ctrl+Shift+Space` and `Ctrl+N` in Home, send, and expect the words above with nothing sent to the engine. Joyfillia's own start, an Agent's chat, and a Workspace session should be unchanged.

*The approach for step 4's main side (no code; the read-only box waits for JF-32).*
1. **The judge on `session.resume`.** `learnt` already judges the folder a resume answers (`judgedAnswer(reply.info?.cwd, named)`). Step 4 sets `named` to true for every resume, as for a create, so a resume whose folder fails is **recorded with no folder** instead of left out. From then on, every frame that runs in that conversation (`socket-door.ts:212` `RUNS_IN_SESSION`: `prompt.submit`, `session.steer`, `slash.exec`, and a `session.mutate` other than `workspace`, `rename` or `archive`) meets `stillThere` and is refused, with the folder words (`folderRefusal`: Workspace, Agent folder, or general).
   - The cap: a resume of a conversation main does not keep already needs a record, and stays refused past the cap with `RESTART`.
   - The resume itself is never refused. The window must open the chat to show it.
   - **Open:** `file.attach` (its own path check), `clarify.lock` (an answer to the engine) and `cli.exec` (no conversation) are not in `RUNS_IN_SESSION`. A refused turn makes the first two moot. The third is judged by its own rules (slice 2), not by any conversation.
2. **What still passes** in such a conversation: reading it (`session.resume` itself, `session.events.since`, the history the resume carries), `/title` rename and archive (`session.mutate` `rename`, `archive`: no folder in them, so no judge), and delete where a screen has it. `session.mutate` `workspace` (a move) is judged as today: a move into a folder that passes gives the conversation a new record and makes it live again.
3. **An Agent whose Bot Chat sits in the home folder gets a new one in its own folder, and the old one stays readable.** The wrinkle: the engine finds a Bot Chat by its title (`gateway/session_controls.py:507` `resolve_titled_session`). A create titled "Bot Chat" while the old one holds the title gives back the old one, in the home folder. So the add-on (not main) moves the title out of the way first, then creates:
   - On the Agent's chat read (`/summary`, where `make_folder` already runs), if its Bot Chat's folder is not its own folder, the add-on renames the old one, for example "Bot Chat (before 30 November 2026)". The words are the Owner's. It is hidden as now, or shown in the Agent's history: a screen question for JF-32.
   - The window's next open finds no "Bot Chat", so `createCanonicalChat` makes one with the Agent's folder (`bindAgentFolder`), and main records it with the folder judged.
   - The old one opens by its id, read-only (point 1). It is never deleted.
   - Main does nothing new here. It refuses turns in the old one and lets the new one through.
   - **Risk:** the rename is a write to a person's chat history. It must be once per Agent and tested with a crash halfway: renamed, nothing created yet. The window then creates; the old chat is found by id.
4. **An existing chat whose folder was deleted.** Proposed:
   - On the folder refusal of a turn in an Agent's chat (`because: 'agent-folder'`), the window asks `/summary` with `make_folder` for that Agent (the add-on makes the folder again: step 3) and resumes the chat once more.
   - Main judges the folder afresh. The resume's revision is the same, so `keep` would not replace the old record. Step 4 adds one rule: a resume replaces a record whose folder failed (`folder: null`), whatever the revision, and never one that passed.
   - For a Workspace chat whose folder was deleted, nothing is made. It stays read-only with the Workspace words, and the person moves it (`workspace`) or starts a new one.
5. **Tests I would write first:**
   - a resume in the home folder is recorded and its `prompt.submit` refused, while rename and archive pass;
   - the same with the Agent words;
   - a resume after the folder is made again lets the next turn through;
   - a resume never replaces a record that passed;
   - in the add-on, the rename and create (crash between them; done twice, still one new chat).


**Step 4, part A (30 November 2026, Opus 5.5).** Nothing new on screen. VERSION 159.

*1. An existing chat whose Agent's folder was deleted goes on.*
- **What I found first: a fault in step 3's words.** The real add-on lists a folder that is gone as `folder: None` (`agent_folders.listed`). So once main's list is more than 2 seconds old, main could no longer tell a gone Agent folder was an Agent's. The person read the Workspace sentence, not the Agent one. The work-folders test listed the gone folder by path, which the add-on never does. Your hand step 4 of review 295 may have read either sentence. Fixed below.
- **The add-on** tells where each Agent's folder goes, by its real path, also while it is gone or not ready. This is `agent_folders.py:82` `place`, and every `/summary` row now carries `place` (`plugin_api.py:385`). It makes nothing.
- **Main** (`work-folders.ts`):
  - `placesOf` (`:124`) reads `place`, only for an id the engine gives an Agent (`AGENT_ID`, `:122`).
  - `agentAt` (`:214`) finds the Agent of a folder by its place or its folder, so a gone folder now reads the Agent sentence.
  - `remade` (`:295`) runs only for a folder that is an Agent's place. It asks the add-on to make it (`make_folder`: a fresh read of `/summary`, `main.ts:17117`, with an id from the add-on's own answer, never from the window). Then it **judges the folder afresh, as a new chat's folder is** (listed as ready, its real path its own, main's refusal, the same identity from start to end).
  - Never for a Workspace, a subfolder, or anything else: those are refused and nothing is asked.
- **The relay** (`socket-relay.ts:337` `stillThere`): when a frame that runs in a conversation finds its recorded folder failing with `because: 'agent-folder'`, it calls `remade`. A folder that passes is recorded in place of the old one, and the frame goes. The person's own turn is the click: the poll never makes anything, and main asks only on a frame from the window. A folder that cannot be made keeps the step 3 sentence ("…then try again"). Trying again is now true: each turn tries once more.
- **A link planted at the place** is refused twice over. The add-on makes nothing through it (`_real_folder_at`, step 3). Main refuses it even if listed, because the listed path must be its own real path. The link's target stays empty (tested).
- **What a person meets now:** delete `Agents\frank` while the app runs, then send to Frank. The folder is made again, with the Low label on Windows, and the message runs. No refusal, no restart. This closes the known issue "A chat whose Agent's folder was deleted stays refused until a restart".

*2. `file.attach`, `clarify.lock` and `cli.exec`.*
- **`file.attach`** is judged like a turn (`socket-door.ts:214` `RUNS_IN_SESSION`). The engine stages the file in the conversation's frozen folder (`gateway/session_ancillary.py:137` `attach_file`, `policy.cwd`). Its own path check stays.
- **`clarify.lock`** is judged like a turn, against the conversation that asked. Its params name no conversation, so main keeps one per open question: the engine puts `session_id` in every request's params (`gateway/session_server_requests.py:174` `_ask`, and the `open_requests` replay). `engineRequestsIn` reads it (`socket-door.ts:527`), the relay keeps it beside the kind, and `socketDoorPass` takes it from there. It still never waits behind a held frame: when judged it gets a lane of its own (`socket-relay.ts:580`).
- **`cli.exec`: not built, and I think it should not be.** Joyfillia's one command (`-p <agent> sessions refresh-prompts --json`) names an Agent, not a conversation. It writes a refresh number in that Agent's own `state.db` (`hermes_cli/sessions_cmd.py:1312`) and touches no folder. The rebuild it asks for happens on each conversation's next turn, which is judged. Judging it "like a turn" would need a rule such as "refused if any of the Agent's conversations fails". After part B that would block every instructions refresh for an Agent with an old home-folder chat. Your call.
- **Every other method on the list that names a conversation** (grep of `session_id` in `SOCKET_DOOR_PARAMS`), and whether it is judged:
  - **Judged:**
    - turns: `prompt.submit`, `session.steer`, `slash.exec`;
    - the two above;
    - `session.mutate`: a move (`workspace`) is judged as a folder; compress, rewind, model and the rest are judged like a turn.
  - **Passes, runs nothing in the folder:**
    - `session.mutate` rename and archive;
    - stops: `session.interrupt`, `prompt.cancel`, `prompt.resolve_unknown`, `process.kill`. A stop is never refused.
  - **Reads, nothing in the folder:** `session.resume`, `session.events.since`, `session.control.read`, `subagent.list`, `process.list`, `rollback.list`, and `config.get` with a `session_id`.
  - **A setting:** `config.set` `busy`.
  - **`complete.path`: not judged.** It lists names in the conversation's own folder (`gateway/session_complete_path.py`). It runs nothing, but after a swap it would list another folder's names. Proposed: judge it like a turn (one line). Not built: it was not in the go.
  - **`approval.respond` `once`, and the window's answer to an `approval` request: not judged, and the most important of these.** They let an Agent's waiting command run in the conversation's folder. The turn that raised the card was judged when it started, but the folder could have been swapped while the card waited. A `deny` must always pass. Proposed: judge a `once` like a turn. Not built: the guard and Approval are Tier 3, a decision for you.
  - **The window's answers to `sudo` or `secret` requests:** hand a value to a running turn. Not judged; nothing runs in the folder because of them alone.

*Commits:* the one that carries this Report.

*Tests, each failing before its code:*
- **Add-on:**
  - `test_agent_folders.py`: `test_the_place_of_each_agent_s_folder_is_told_also_while_the_folder_is_not_there`, `test_the_place_is_told_by_its_real_path_when_the_home_folder_is_reached_through_a_link`.
  - `test_api.py`: `test_the_summary_lists_every_agent_with_its_own_folder_and_none_when_it_cannot_be_made`, which now expects `place` on every row.
  - `test_tool_lines.py`: the version pin, 159.
- **Main:**
  - `work-folders.test.ts`: "an Agent's deleted folder is made again by the add-on and judged afresh; a Workspace's never; a link at its place is refused", and "main asks the add-on to make a folder only for an Agent's id as the engine names one".
  - `socket-relay.test.ts`: "on real folders: an Agent's chat whose folder was deleted goes on at the next turn; a Workspace's stays refused", and "a file put in a message, or an answer to an Agent's question, in a conversation whose folder fails is refused like a turn".
  - `socket-door.test.ts`: "a file put in a message runs in its conversation; an answer to a question runs in the conversation that asked it".
- **Mutations: 16 tried, 16 caught**, three only after I added a check:
  - `work-folders.ts`:
    - any id asked;
    - the make never asked;
    - a non-Agent folder remade;
    - the Agent found by its folder only.
  - `socket-relay.ts`:
    - `remade` for any refusal (caught after the test counted the asks);
    - `remade` never called;
    - the record not replaced (caught after the test sent a second turn);
    - the asking conversation not kept;
    - the answer held in its conversation's lane.
  - `socket-door.ts`:
    - `file.attach` not judged;
    - `clarify.lock` not judged;
    - no asking conversation;
    - none read from a request;
    - none read from a replay.
  - The add-on:
    - `place` given for any id;
    - `place` not resolved (caught after the test of a home folder reached through a link).

*Checks here (Linux sandbox, 30 November 2026):*
- The door, relay and work-folders tests: 119 of 119.
- Main's tests: 15 failed, in the same 13 files as the baseline.
- Typecheck: 0 errors. Eslint: the seven changed files are clean. Ruff: clean.
- `test_agent_folders.py` and `test_api.py`: 159 passed.
- **The add-on's whole suite:** 13,502 passed, 508 skipped, 19 xfailed, 16 failed.
  - 15 are the known Linux git-merge family (`test_team_api`, `test_team_report_doors`, `test_history_copies`, `test_history_online`, `test_session_copies`, `test_plugin_shelf`, `test_handed_ordinary_review199`). `test_history_copies.py` alone fails here without these changes too, a different test each run.
  - 1 was mine: `test_tool_lines.py::test_the_add_ons_version_is_raised_for_brief_232`, the version pin. It follows VERSION, as at 156, 157 and 158, and is now 159; that file passes.
  - The real home folder: no `Joyfillia` folder after the run.
- **Not run here:**
  - Windows: the junction tests (`fs.symlinkSync(..., 'junction')` is a symbolic link here), the Low label on the folder made again, `fs.realpath.native` on a long or short name;
  - the app;
  - a real engine's `clarify` request.
- **A hand check for the second app:**
  1. Open Frank's chat and send. Move `%USERPROFILE%\Joyfillia\Agents\frank` aside (or delete it) and send again: it answers. The folder is back, and `icacls` shows `Low Mandatory Level`.
  2. Move it aside again and put a junction in its place: the next message reads the Agent sentence, and the junction's target is untouched.
  3. In a Workspace chat, move the Workspace's folder aside and make a new empty one at the same path: the Workspace sentence, never a pass.
  4. An Agent asks a question (`clarify`). Swap its folder before answering: the answer is refused with the folder sentence.

*The two questions.*
1. **Today's problem:** a deleted Agent folder no longer needs a restart, and its refusal reads the right sentence. A file put in a message and an answer to a question can no longer act in a swapped folder.
2. **The next change: easier.**
   - The rule for "may this conversation run here" stays in one place (`RUNS_IN_SESSION`); adding `complete.path` or an `approval.respond` `once` is one line each.
   - "Where an Agent's folder goes" has one owner (`agent_folders.place`), which main reads instead of guessing paths.
   - Making a folder has one road: the add-on, on a person's action.
   - Part B can use `remade` as it stands.

*Part B, for the Report only (no code).*
- **Correcting my step 4 approach: no rename is needed.** The engine already retires a Bot Chat when it is archived on purpose (`hermes_state_titles.py:211` `_retire_canonical_bot_chat_in_transaction`, reached by `session.mutate` `archive`, `hermes_state_mutations.py:115`). In **one engine transaction** it takes the title "Bot Chat" off the old chat, un-hides it, and keeps it readable by its id. The next open finds no "Bot Chat" (`resolve_titled_session` skips a retired row, `gateway/session_local_title.py:23`), so `createCanonicalChat` makes a new one in the Agent's own folder (`bindAgentFolder`, step 3). The door already lets `archive` pass, and main passes it unjudged.
- **Who does it:** Joyfillia's own open of an Agent's chat (`hermes.tsx` `openConversation`, before `openBotCanonicalChat`). If the Agent's Bot Chat row has a `cwd` that is not the Agent's `place`, the window archives it, then opens as today.
- **The title I propose for the old chat**, for the Owner's words: **"Earlier conversation with Frank"** (the Agent's name), set by a second `rename` right after the archive. The engine's index keeps a title unique within an Agent's store, and this happens once per Agent, so it never collides. If the rename fails or never runs, the chat stays untitled, and Joyfillia shows its first message as its name (`sessions.ts` `toSession`). Nothing is lost.
- **Where a person finds it afterwards:** today, nowhere in Joyfillia. Joyfillia lists a conversation only under the Workspace whose folder it is in (`sessions.ts:81` `belongs`), and the home folder is no Workspace. So the drawing for JF-32 must give it a place. My proposal for that drawing: one line at the top of the Agent's new chat, "Your earlier conversation with Frank", opening the old one in the read-only box. That is the Owner's to approve with the drawing.
- **The crash test and how the next start mends it:**
  - **Dies before the archive:** nothing changed. The next open does the same again.
  - **Dies between the archive and the create (the case you asked about):** the old chat is archived, untitled or titled, and readable. No "Bot Chat" exists. The next open of that Agent finds none and creates it in the Agent's folder: the path every new Agent takes. Nothing has to be mended by hand, and no second new chat can appear. The title is unique, and `createCanonicalChat` lets one creation run at a time per Agent. A second window resolves the first's new "Bot Chat" by its title.
  - **Dies between the archive and the rename:** the old chat is untitled; the next open renames nothing (no Bot Chat is left in the home folder) and opens the new one. It shows by its first words.
  - **The tests:**
    - (a) A window test with a stand-in host: archive succeeds, then the create throws, then a second open creates exactly once, in the Agent's folder.
    - (b) The same with the rename throwing.
    - (c) On a scratch engine: archive, stop the engine, start it, open. Exactly one "Bot Chat", in `Agents\frank`, and the old one readable by its id and refused for a turn (part B's judge).
- **The judge on `session.resume`** ships with this, as you ruled: a resume whose folder fails is recorded with its folder failing, and turns are refused. Without the step above, the Chief of Staff's chat would be refused with nowhere to go.


**The Owner's sentences 5, 12 and 15 (30 November 2026, Opus 5.5), after merging `main`.**
- **5:** `socket-relay.ts` `REFUSAL` is now "Joyfillia does not allow this from its window."
- **12:** `work-folders.ts` `WORKSPACE_HOLDS_OWN` and the add-on's `HOLDS_OWN` (`plugin_api.py`) are now "A Workspace cannot be a folder that holds Joyfillia's own files. Choose another folder."
- **15:** new `HOLDS_AGENTS` in `plugin_api.py`, "That folder holds the Agents' own folders. Choose another." It is given when a Workspace would be, hold or lie in the Agents' own folders (`_existing_folder`; before, it gave `HOLDS_OWN`).
- **13, 14 and 16:** unchanged. Their comments now say they are the Owner's.
- **Tests changed with them, nothing else:** the expected words in `socket-relay.test.ts`, `work-folders.test.ts` and `test_api.py` (the Agents' test now expects `HOLDS_AGENTS`), and one comment in `fs-ipc-work-folder.test.ts`.
- **VERSION 160**, with its pin.
- **Checks here:**
  - `test_api`, `test_tool_lines`, `test_own_places`, `test_low`: 1,013 passed, 41 skipped.
  - The door, relay, work-folders and fs-ipc-work-folder tests: 126 of 126.
  - Eslint and ruff clean on the changed files.
  - No renderer file holds the old words (grep).

**Step 4, part B: the approach (no code; 30 November 2026, Opus 5.5).**

*I stop here, as the go asks, on two points that need a place on screen JF-32 does not draw.*
1. **An Agent's old home-folder chat has no place to be found after its new chat replaces it.** Joyfillia lists a conversation only under the Workspace whose folder holds it (`plugins/joybot/sessions.ts:80` `belongs`; closed ones by `closedIn`, the same rule). An Agent's chat is found only through its row under JoyBot staff, which opens the one titled "Bot Chat" (`openBotCanonicalChat`). The search box searches actions, not conversations (`shell/QuickActions.tsx`). Once the old chat is no longer titled "Bot Chat", nothing on screen leads to it. It is kept, and readable by its id, but a person cannot reach it. **Options for the Owner:**
   - (a) A line at the top of the Agent's new chat, "Your earlier conversation with Frank", that opens the old one read-only. This needs a small drawing. My recommendation.
   - (b) No new place: the Agent's row opens the old chat read-only (JF-32) until the person presses New Session. After that the old one is out of sight, kept in the data. The person loses sight of their history, which they should be told before pressing.
2. **"New Session" in a Workspace's Session started in the home folder:**
   - These are the Sessions of a Workspace whose folder is the home folder, made before VERSION 157. JF-32 draws exactly this case: "Landing page" listed under the Workspace's Sessions.
   - A new Session there is refused, because the Workspace's folder holds Joyfillia's own files (sentence 12). The person must first give the Workspace another folder, and no screen does that: `NewWorkspaceDialog` gives a folder only to a Workspace that has none (`Sidebar.tsx:591`, "giveFolder").
   - Moving that Workspace to another folder would also take its old Sessions out of its list, because their folder is no longer inside the Workspace's.
   - **Options:**
     - (a) "New Session" opens the existing folder dialog for that Workspace, also offered when its folder is refused, and the old Sessions are listed by the Workspace's id, not only its folder. That is two changes of behaviour on existing screens.
     - (b) "New Session" starts a new Workspace for the person (the existing dialog), and the old Workspace stays as it is, read-only.
   - Either is the Owner's call.

*The rest of the approach, so the answer can be one message.*

**The slices in order** (each tested first, none merged alone: the first three ship together, as ruled):
1. **Main: the judge on `session.resume`** (`socket-relay.ts` `learnt`).
   - Every resume records its conversation's folder, also when it fails (today a resume main does not keep is left out).
   - Then every frame that runs there is refused with the folder sentence: turns, `file.attach`, `clarify.lock`.
   - Reading, rename and archive pass, as today.
   - The resume itself is never refused.
   - A conversation recorded with an Agent's place still goes through part A's `remade`.
2. **Which conversation is read-only, told on screen** (`plugins/joybot`, Joyfillia's own):
   - A pure function in `sessions.ts`: a conversation whose folder is the home folder and is no Workspace's folder or copy and no Agent's own folder.
   - The home folder comes from the add-on: one new field `home` in `/summary` (VERSION up).
   - Main stays the one that refuses. The window only decides what to draw, so a mistake there shows the wrong box, never a wrong pass.
   - **A conversation in another folder that fails** (a deleted Workspace's folder, a folder on another drive started by `Ctrl+N` before slice 4): the box's words "started in your home folder" would be untrue. I propose it keeps today's message box, and a send reads main's sentence. Say if it should get the box too.
3. **JF-32 on screen:**
   - The line under the title, "Started in your home folder · read only": `shell/Bar.tsx`, the `note` it already draws (Joyfillia's own).
   - The box in place of the message box: the engine app's composer offers areas that add to the box but never replace it (`app/chat/composer/contrib.ts`). So it needs one `JOYBOT:` branch in `app/chat/composer/index.tsx` (`ChatBar`, around `:1267`): when Joyfillia's plugin says the conversation is read-only, draw its box instead of the input. Also a new area name in `contrib.ts`.
   - **These are the composer's files brief 296 may touch:** its unoffered slash command answers in the composer. This slice is built after 296 is merged, or rebased on it.
   - The box and its words are in `plugins/joybot`.
4. **"New Session":**
   - **For an Agent's own chat:** the window renames the old chat "Earlier conversation with Frank" (`session.mutate` `rename`, which main passes). That frees the title "Bot Chat", so `openBotCanonicalChat` makes the Agent's new chat in its own folder (`bindAgentFolder`, step 3) and opens it. The Agent's row opens the new one from then on.
     - No archive is needed. An archive would also free the title, but the engine then un-hides the chat and drops its title (`hermes_state_titles.py:211`), so it would show by its first words.
   - **For a Workspace's Session:** point 2 above. Not decided.
   - **The Agent row's chat, before anyone presses anything:** opens the old one read-only, with the box. Nothing is renamed or made by itself: the person's press is the only start.

**The title I propose for the old chat:** "Earlier conversation with {Agent's name}", for example "Earlier conversation with Frank". Each Agent has its own store and this happens once per Agent, so it never meets another title. **Where a person finds it afterwards:** point 1. Today, nowhere.

**The crash test between the rename and the create:**
- **The order:** rename (one engine transaction), then create, then open.
- **If the app dies after the rename and before the create:**
  - The old chat is titled "Earlier conversation with Frank", hidden, and readable by its id. No "Bot Chat" exists.
  - The next press, or the next open of the Agent's row, finds none and makes it in `Agents\frank`: the path every new Agent takes. Nothing needs mending.
  - It cannot make two:
    - the engine's titles are unique;
    - `createCanonicalChat` runs one creation per Agent at a time;
    - a second window's create returns the first by its title (`resolve_titled_session`).
- **If it dies before the rename:** nothing changed.
- **If it dies after the create:** the next open finds the new "Bot Chat".
- **The tests:**
  - (a) A window test with a stand-in host: the rename succeeds and the create throws; the next open creates exactly one, with the Agent's folder; the old id is untouched.
  - (b) The rename refused: nothing is created, and the old chat stays the Agent's.
  - (c) On a scratch engine: rename, stop the engine, start it, open. Exactly one "Bot Chat", in `Agents\frank`. The old one is readable by its id, and a turn in it is refused (slice 1).

**What "New Session" does, the two side by side:** for an Agent's chat, the Agent goes on in a new chat of its own, in its own folder; the old chat is kept. For a Workspace's Session, a new Session of that Workspace, which needs the Workspace to have a folder it may use (point 2).


**Step 4: `complete.path`, and stopped on `approval.respond` (30 November 2026, Opus 5.5; the orchestrator's ruling of that day).**
- **`complete.path` is judged like a turn** (`socket-door.ts` `RUNS_IN_SESSION`). The engine lists the conversation's own folder (`gateway/session_complete_path.py:15`, rooted in its frozen folder). With no `session_id` the engine lists nothing (`:20`), so nothing is judged.
  - Tests, failing first: door, "a file name completed in a conversation runs in it; one with no conversation does not"; relay, "a file name completed in a conversation whose folder fails is refused like a turn".
  - Mutation: `complete.path` taken out of the rule. Caught.
  - Door and relay tests: 105 of 105. Eslint clean.
- **`approval.respond` `once`, and the window's answer to an `approval` request: stopped, not built, as the go says.** The Approval window of brief 282 answers by a road that does not pass the relay.
  - `approval-door.ts` `send` (around `:729`) dials **main's own connection** to the engine (`dial(card.label)`, a ticket main mints, `engineDial`). It attaches (`session.resume`, `omit_messages`) and sends `approval.respond` itself. `main.ts:26` makes the door, and it reads the relay only through `observe`.
  - So a rule in the relay would judge only the window's two roads: Joyfillia's `hermes.tsx` `answerApproval`, still on the list, and an answer frame to an `approval` request. The Approval window's yes would pass unjudged.
  - `approval-door.ts` is not touched. Where the rule belongs: a yes there would ask main's own judge of the card's conversation before `send`, the same `again` and `remade` the relay uses (`work-folders.ts`). That is the owner of `approval-door.ts` to build, or a go for me to share the judge with it.


**Review 297's should-fix (30 November 2026, Opus 5.5), on top of `241c275b46`.**
- **F2, only a folder that is absent is made again.** `work-folders.ts:314`: `remade` goes on only when the place gives "not found" (`lstat`, `ENOENT`). A folder that is there with another identity stays refused with the Agent's words, and nothing is asked: the same rule as a Workspace's. Any other error (a folder that cannot be looked at) counts as there. The Report's "only for a deleted folder" is now true.
  - Test: "an Agent's folder swapped for another real folder at its place is refused, never made or taken as its folder".
- **F1, a limit.** In `remade`, the owner (`work-folders.ts:292`):
  - one make in flight per Agent id, shared by every turn that asks while it runs;
  - after a make that failed, the add-on is not asked again for 5 seconds (`REMAKE_WAIT_MS`, `:69`); inside the wait the turn reads the Agent's words.
  - 20 refused turns in a row now give one `/summary?make_folder` read per 5 seconds at most.
  - Test: "the add-on is asked to make an Agent's folder once at a time, and not again soon after a make that failed" (a clock of the test's own).
- **F3, the three survivors:**
  - (a) an Agent listed with a folder and no place, and (c) another spelling of a place on a system that tells case apart (run with the `linux` rules, so it holds on any machine). Test: "nothing is asked for an Agent listed with no place, nor for another spelling of a place on a system that tells case apart". Both mutations are caught now.
  - (b) the guard `recorded.get(session) === entry` in `stillThere`. Test added: "a record replaced while an Agent's folder is being made again keeps the newer one" (two windows; a newer resume lands while the make is in flight). **That mutation still survives, and cannot be caught: it is equivalent.** When a newer resume replaces the record, it puts a new entry in the map. Without the guard, the old make writes into the old entry, which no later frame reads (every frame looks the record up afresh, `socket-relay.ts`, the `recorded.get` in `fromWindow`), and its "is this still the entry" clean-up does not depend on it. The guard stays, because it says what is meant at no cost. The test shows the behaviour: the newer record is the one judged.
- **Mutations: 7 tried, 6 caught, 1 equivalent:**
  - caught: F2 removed; the shared make removed; a failed make not recorded; no wait; (a); (c);
  - equivalent: (b), explained above.
- **Checks here:** the door, relay and work-folders tests 126 of 126. Eslint clean on the three files. `tsc -p tsconfig.electron.json` 0 errors. No add-on file changed.
- **Not changed, as you ruled:** the notes on sentences 15 and 14. F4 (an answer in a conversation main does not keep passes) is part B's: slice 1 records every conversation opened again, so only a conversation never made or opened through main is left.
- **A slip of mine:** to stop my own run of the add-on suite I used `pkill` with the full path of that run, against the rule. It matched only my own run; from then on, by number only.


**Step 4, part B, slices 1 and 2 (30 November 2026, Opus 5.5). Not to be merged alone: they ship with slices 3 and 4.**

*Slice 1, main: the judge on `session.resume`.*
- `socket-relay.ts:776` (`learnt`): every resume now records its conversation's folder as the engine answered it (`info.cwd`), passing or not, as a create and a move already did.
  - A conversation opened again in the home folder is kept as "a path to judge again", so everything that runs there is refused with the folder sentence: turns, `slash.exec`, `file.attach`, `complete.path`, `clarify.lock`.
  - A reply with no folder is kept as nothing to judge, and refused: main cannot tell. The engine gives `info.cwd` whenever the conversation has its rules (`gateway/session_local.py:471`).
  - `judgedAnswer` lost its "named" flag; it is always kept now.
- **What still passes:**
  - the resume itself;
  - reading (`session.events.since`, `process.list` and the other reads);
  - rename and archive;
  - stops (`session.interrupt`, `prompt.cancel`).
  - **One exception, already there since review 294:** at the cap of conversations recorded, a resume of one main does not keep is refused with the restart sentence.
- An Agent's own folder that fails on a resumed chat still goes through part A: it is made again and judged afresh.
- **What a person meets with slice 1 alone, which is why it does not ship alone:** an Agent whose Bot Chat sits in the home folder opens it, and a message there reads "A conversation can only work in a Workspace's own folder…". Slice 3 replaces the message box there, and slice 4 gives the way on.
- **Test, failing first:** "a conversation opened again in a folder that fails is recorded: what runs there is refused; reading, rename, archive and a stop pass". It covers the home folder, a reply with no folder, an Agent's place made again, and a Workspace's folder.
  - One comment changed in the old test of a conversation never recorded. Its assertion is unchanged, because a submit for a conversation never made or opened through main still passes.
- **Mutations: 2 tried, 2 caught:** a resume of a conversation not yet kept left unrecorded; a reply with no folder taken as "not recorded".

*Slice 2: which conversation is started in the home folder* (data and a pure function only; nothing drawn yet).
- **The add-on:** `/summary` carries `home` (`plugin_api.py:427`, `_home` at `:381`), the home folder `agent_folders.home` knows, or None when it cannot be told. VERSION 161, with the pin.
- **The window:**
  - `brain/api.ts:124`: `Summary.home`, absent from an older add-on or when not text.
  - `sessions.ts:49` `startedInHome(cwd, home)`: true only for the home folder itself, however it is spelled (case, slashes, a last separator). Never a folder inside it, beside it, or a conversation or home not known.
  - Main stays the one that refuses. This only says what slice 3 draws.
  - A conversation in another failing folder keeps its message box (your point 3).
- **Tests, failing first:**
  - `sessions.test.ts`: "startedInHome": "is the home folder itself, however it is spelled", and "is never a folder in it, beside it, or a conversation or home not known".
  - `brain/api.test.ts`: "reads the home folder from the summary; none from an older add-on or one that is not text".
  - `test_api.py`: `test_the_summary_tells_the_home_folder_and_still_answers_when_it_cannot`.
- **Mutations: 4 tried, 4 caught:**
  - an empty folder taken as home;
  - a folder inside home taken as home;
  - any `home` passed on;
  - only one kind of error caught when the home cannot be told.

*Checks here (Linux sandbox, 30 November 2026):*
- Main's tests: 15 failed, in the same 13 files as the baseline.
- `src/plugins/joybot`: 2,276 of 2,276.
- Typecheck: 0 errors. Eslint clean on the eight changed files. Ruff clean.
- `test_api`, `test_tool_lines`, `test_agent_folders`: 674 passed.
- **The add-on's whole suite** (on these slices with review 297's fixes beneath): 13,503 passed, 508 skipped, 19 xfailed, 16 failed.
  - 15 are the known Linux git-merge family.
  - 1, `test_health.py::test_the_key_check_holds_when_the_engine_removal_lets_a_key_through`, passed alone 5 times of 5 (3 with these changes, 2 without), and its whole file passes (114). It counts log lines around a key it makes at random, and touches nothing changed here.
  - The real home folder: no `Joyfillia` folder after the run.
- The engine is untouched.
- **Not run:** Windows, the app.

*The two questions.*
1. **Today's problem:** slice 1 closes the last road by which a conversation runs in a folder main never judged, one opened again. Slice 2 gives slice 3 the one fact it needs, without a new door.
2. **The next change: easier.**
   - Every conversation main sees now has a record, so "may it run here" has one answer in one place (`stillThere`).
   - What to draw is a pure function beside the other folder rules in `sessions.ts`.
   - Slice 3 needs only to call it.

*Next:* slice 3 waits for your word that brief 296 is on `main`.

### Step 4, part A, send-back 1 (the worker, 4 December 2026)

**The cause of points 1 and 2: main never passed the remake to the relay.**
- `main.ts:47` gave the relay its folders through a hand-written adapter. It passed `judge` and `again`, but not `remade`.
- So in `stillThere`, an Agent's folder that was gone got the relay's fallback: a plain "no". That replaced the Agent-folder judgement.
- The result was the Workspace's sentence, and nothing was made. That is exactly what Con and Junk showed.
- My tests did not see it. They gave `createWorkFolders(...)` to the relay directly, and that object has `remade`. None went through main's adapter.
- The other suspects are not the cause. `typedWorkFolder` only refuses a path that is not whole, not absolute, has a control character, or is `.`, `..` or `~`, so a space and brackets pass. `lstat` and `realpath.native` were never reached on the remake path: `remade` was not called.

**Point 2: where Junk's refusal came from.**
- From the same relay, by the same road as Con's.
- The relay logs each distinct refusal line once per relay (`logRefusal`, `socket-relay.ts`, the `logged` set). Con's line was already logged, so Junk's identical line was not written again.
- The window's trace through `settleResponse` is the window receiving that refusal.

**Point 3: Frank.**
- **Main did not make Frank's folder.** On this tree, Frank's old chat works in the home folder. That folder fails the judge, so main keeps no record of the conversation (part B slice 1 changes that, and is not in this tree). The turn passes without being judged, and `remade` is never asked.
- **What made it, in my reading of the code (not proven on Linux):** the add-on's start. `register` → `_own_agent_folders` (`joybot-engine/addon/joybot/__init__.py:618`) → `agent_folders.listed` makes and labels every Agent's missing folder.
  - That runs in every engine process that loads the add-on, the first time it loads, because each process starts with an empty `_tried`.
  - A message to Frank most likely started such a load (for example, a profile's runtime discovers its plugins as it starts, `gateway/run_adapters.py:1091`).
  - It makes every missing Agent folder, not only the one of the conversation that runs. Con's and Junk's chats had been open since the start of this run, so their processes had already loaded.
- **Why `/summary` lists it as not there:** what `/summary` knows is kept in memory, per copy of the module (`agent_folders.py:46`, `:50`).
  - The dashboard's copy labelled Frank's first folder at its first poll, and remembers that folder's file identity.
  - The new folder has a new identity. Frank is already in that copy's `_tried`, so the poll does not act on it again (`listed`, `ensure`).
  - So it says "not ready" until the app restarts, or until a person's press asks for that Agent with `make_folder`. Opening Frank's own new conversation does that (`brainApi.agentFolder`), and that labels the new folder and makes it ready. Nothing a person sees stays wrong past their own press. Only the poll's view is stale.
- **What I need captured on Windows to confirm who made it:** one line, just before `_make(folder)` in `agent_folders.ensure`:
  `logging.getLogger("joybot.agent_folders").warning("making %s pid=%s module=%s from=%s", name, os.getpid(), __name__, "".join(traceback.format_stack(limit=8)))`
  Then send to Frank with `Agents\frank` moved away, and send me the line and which process's log it is in. `module=joybot_owner_api.agent_folders` means the dashboard; any other name means the engine plugin's copy.
- **A proposed fix, not built (it needs your yes):** let the poll count a folder ready when it already carries the Low label, so the view does not depend on one copy's memory. That needs a read-only label check in `low.py` (today there is only a write). My view: leave it as debt. The person's press heals it, and the cost is one stale row in `/summary`.

**One more thing to watch on Windows: the 3-second limit.**
- A remake runs inside the relay's check limit (`CHECK_LIMIT_MS`, 3 s, `socket-relay.ts:100`). That covers a fresh `/summary` read with the make, the label (`icacls`), and the judge.
- If that takes longer than 3 seconds on Windows, the person reads "Joyfillia is still setting up. Try again in a moment.", and the next message goes through.
- I cannot measure it here. If you see that sentence after a folder is made again, tell me and I will propose a longer limit for the remake alone.

**The fix (`socket-relay.ts`, `main.ts`):**
- The relay's folder interface now has a name, `RelayWorkFolders`.
- `relayWorkFolders(get)` hands main's folders to the relay. They are made after the relay, so each one is asked for when it is used. Its type requires every member (`Required<RelayWorkFolders>`), so a member left out stops the typecheck.
- `main.ts` now uses it, with a `JOYBOT:` comment.
- **Test, failing first:** "through main's hand-over (relayWorkFolders): an Agent's chat opened again whose folder was deleted goes on, its folder made again".
  - It runs on real folders, with a folder named `con (Agent)`, opened again from the row as on the real app.
  - With the helper first written like main's old adapter, it failed for the same reason as on Windows: the Workspace's sentence, nothing made.
- **Mutation: 1 tried, 1 caught.** `remade` passed on as `judge`.
- **The type guard, tried:** with `remade` taken out of the helper, `tsc -p tsconfig.electron.json` fails (`TS2741: Property 'remade' is missing`). Put back.

**Checks here (Linux sandbox, 4 December 2026):**
- `socket-relay`, `work-folders`, `socket-door`: 128 of 128.
- Typecheck: 0 errors.
- Eslint: clean on the three changed files.
- Main's tests: 4,929 passed, 15 failed, 57 skipped. The 15 failures are in the same 13 files as the baseline.
- **Not run:** Windows and the app. The add-on is not changed, so its suite was not run.

**The two questions.**
1. **Today's problem:** yes for points 1 and 2. The remake now reaches the relay on the real road, and that road is under test. Point 3 is explained, but not changed.
2. **The next change: easier.** The relay's folder interface has one name and one hand-over. A member added to it later cannot be forgotten in main, because the typecheck stops it.

### Step 4, part A, send-back 2 (the worker, 4 December 2026)

**What failed: the test, not Windows.**
- I put `586e192b22` on `5ffed436ee`, as you merge it. The new test fails on Linux too, with the same `ENOENT`.
- It passed for me only on the branch, which has part B's slice 1 underneath. So the branch hid it, not Linux.

**Why the test failed: a race in the test.**
- The relay hands the engine's reply to the window before main has finished judging its folder.
- The test moved Con's folder away as soon as the window had the reply. So the resume's judgement found no folder. Logged: `{"verdict":"no","because":"agent-folder"}`.
- On part A alone, a resume whose folder fails is not recorded. So the message passed with no judge at all, and nothing was made. The add-on's list was read once, for that judge, and never asked to make anything.
- On the branch, slice 1 records that resume anyway, so the message is judged and the folder made. The test passed there by that road, not the one it was written for.

**Yes, a frame can pass with no folder, on part A alone.** It is the road part B's slice 1 closes, and the code still has it after these two commits.
- I showed it with a throwaway probe on `5ffed436ee` plus both commits. Con's folder is gone before the chat is opened from the row. The resume is judged "no", so nothing is recorded. A message then goes to the engine unjudged: `sent=[1,2] told=[] folder-there=false asked=[null]`.
- The same probe on the branch: the folder is made again and the turn goes on: `sent=[1,2] told=[] folder-there=true asked=[null,"con"]`.
- **What a person meets on part A alone:** an Agent's folder gone before its chat is opened again (moved while the app was closed, or before opening the chat). The turn runs in a folder that does not exist, and main has not judged it. Your hand-walk moved the folder after opening, so it took the recorded road.
- Merging part A without slice 1 leaves this open. Whether that is acceptable for the merge is your call. Slice 1 is ready, and has its own test ("a conversation opened again in a folder that fails is recorded…").

**The fix (the test only):**
- The test waits for the resume's judgement before moving the folder, as a person's next message comes after it. It asserts that judgement was "yes", so the test can only pass by the recorded road: `again`, then the remake.
- It still goes through `relayWorkFolders`. The getter wraps `judge` only to watch it; `again` and `remade` are main's own.

**Checks (Linux sandbox, 4 December 2026):**
- On `5ffed436ee` plus both commits: `socket-relay.test.ts` 55 of 55. The new test passed 5 times out of 5.
- On that tree, mutation: `remade` passed on as `judge`. Caught.
- On the branch: `socket-relay.test.ts` 56 of 56.
- Typecheck: 0 errors. Eslint: clean on the test file.
- **Not run:** Windows, the app, main's whole test set (only one test file changed), the add-on (not changed).

**The two questions.**
1. **Today's problem:** yes. The test now proves the remake on the road it names, on the tree you merge, and fails without it. The road it hid is shown above, with the slice that closes it.
2. **The next change: easier.** A test that waits for main's judgement no longer depends on which slice is underneath it.

### Step 4, part B, slices 3 to 5: the approach (the worker, 5 December 2026). No code until you answer.

`main` merged at `96e58850e8` (part A and brief 296), no conflicts. On the merged tree: typecheck 0; the door, relay and work-folders tests 128 of 128; `src/plugins/joybot` 2,294 of 2,294.

**Slice 3: JF-32 on screen** (tests first; nothing new is started by it).
- **Who gets the box:** a conversation whose folder `startedInHome` (slice 2) says is the home folder. A conversation in another failing folder keeps today's message box (your answer 3). The folder is the row's `cwd`, the one the list already uses (`sessions.ts` `belongs`). Main stays the one that refuses: a wrong answer here shows the wrong box, never a wrong pass.
- **The box in place of the message box.** The composer is the engine's, and its seams add to the box but never replace it (`app/chat/composer/contrib.ts`). So:
  - A small module in `plugins/joybot` that imports nothing but the store library, on the pattern 296 set (`newConversation.ts`): the plugin publishes which open conversation is read-only, and binds the box.
  - One `JOYBOT:` branch in `ChatBar` (`app/chat/composer/index.tsx`, around the input grid, `:1499` to `:1535`): when its conversation is the read-only one, draw the bound box instead of the input. Nothing else in the file changes. The engine's own tests run as they do, because nothing is bound there.
  - The box: `plugins/joybot/chat/ReadOnlyBox.tsx`. The eye, "You can read this here.", "It was started in your home folder. Start a new Session to go on.", and the "New Session" button, as JF-32 draws them.
- **The line under the title:** "Started in your home folder · read only", the bar's `note` (`shell/Sidebar.tsx:538`). For a Workspace's Session that is the line JF-32 draws.
  - **To confirm while building:** the bar names no session for an Agent's own chat today (it leaves out staff chats, `Sidebar.tsx:546`). I will put the same note on the Agent's chat bar wherever it is named, and send a picture. If there is no such line, I will say so rather than draw a new one.
- **Not built:** the preview's footer in JF-32 ("Frank is not working in this conversation."). I read it as the preview's own state, not part of this screen. Say if it should be.
- **The other ways to send in that conversation** stay on screen and are refused by main with the folder sentence (slice 1): a message's retry or edit, a branch (it takes its parent's record), voice, a dropped file. The box hides the input, so most of them go with it.

**Slice 4: what "New Session" does.**
- **In an Agent's own chat:**
  - The window renames the old chat "Earlier conversation with {name}" (`session.mutate` `rename`, which main passes).
  - Then it opens the Agent's chat as the row does (`openBotCanonicalChat`). The title "Bot Chat" is free, so the chat is made in the Agent's own folder (step 3), and the row opens it from then on.
  - Where: `plugins/joybot/hermes.tsx`, beside the code that opens an Agent's chat.
  - **If the rename is refused** (for example a title already taken, which the engine keeps unique): nothing is made, the box stays, and the person reads a sentence. I propose "Joyfillia could not start a new Session. Try again in a moment." Your words decide.
  - The crash tests (a), (b), (c) as agreed.
- **In a Workspace's Session:** the existing New Workspace dialog opens (your answer 2). The sidebar binds the dialog's opening for the box, the same way, so the box never imports the sidebar. The old Workspace stays as it is.
- **Which of the two:** an Agent's own chat is the one an Agent row names (`chatSessionId`); every other conversation is a Workspace's.
- **Nothing happens by itself:** only the press starts it.

**Slice 5: an Approval's yes, judged like a turn** (the part stopped on 30 November).
- **The judge has one owner: the relay's record** of each conversation's folder (`socket-relay.ts` `recorded`, `stillThere`), shared by every window. After slice 1, every create, resume, move and branch the window makes is recorded there.
- **I add one call on the relay:** `mayRun(sessionId, engineCwd): Promise<Judgement>`.
  - If the relay has a record of that conversation, it is judged as a turn is: `again`, the remake for an Agent's folder, and the record updated.
  - If it has none, `engineCwd` is judged and recorded the way slice 1 records a resume, then judged as above. So a conversation the window never opened in this run is judged too.
  - Bounded by the same 3-second limit, which gives "still setting up".
- **What brief 282's builder should call,** in `approval-door.ts` `send`, for `once` only, after the card is read again and before `approval.respond`:
  - `mayRun(card.sessionId, result.info?.cwd)`. The `result` is the door's own `session.resume` reply on main's connection. For a conversation on this computer the engine fills `info` from the frozen folder, also with `omit_messages` (`gateway/session_controls.py:710` to `:718`).
  - "yes": send. "setting-up": return 'setting-up'. "no": return 'folder', with `because`.
  - "Deny" is never judged.
  - Wired in `main.ts` as `mayRun: (id, cwd) => socketRelay.mayRun(id, cwd)`. The door is made before the relay, so this is asked at the answer, not at start.
  - The words: I export one `folderWords(judgement)` beside the sentences, so the door's card and the relay say the same thing.
- **The window's own two roads, in the relay:** `approval.respond` with `once` (Joyfillia's `answerApproval`), and the window's answer frame to an engine `approval` request. Each is judged like a turn. A "deny" always passes.
- **Order:** slice 5 is mine and comes first, so 282's builder calls a door that exists. Or the reverse, if 282 is further along: the call is one line, and a stand-in until then.
- **One question for you:** a conversation not on this computer (a messaging lane) has no `info.cwd`. After slice 1 its turns from the window are refused. With slice 5, a yes to its Approval would be refused too. Is that right for the beta?

**The order, and how each is checked.**
1. Slice 5's relay part: `mayRun` and the window's two roads. Relay and door tests, failing first; mutations; no screen.
2. Slice 3: the box and the note. ui tests, failing first: the box only for a home-folder conversation, the input back for any other; the engine composer unchanged when nothing is bound. Pictures on the real app.
3. Slice 4: the two "New Session" roads, with crash tests (a) and (b) in the window, and (c) on a scratch engine.
4. Then the fast loop, the electron set against the baseline, the add-on's tests (if it changes; I expect it does not), and your Windows walk:
   - Frank's old chat: the box; press New Session; a new chat in `Agents\frank`; the old one titled "Earlier conversation with Frank".
   - A Workspace in the home folder: the dialog.
   - A yes in a conversation whose folder fails: refused with the words, and nothing sent.
- Slices 1 to 4 ship together, as ruled. Slice 5 may ship alone: it only refuses more.

**Risks.**
- The composer is the engine's file. Kept to one `JOYBOT:` branch, and brief 296 is already merged in it.
- The record is keyed by conversation id across engines. The engine's ids are unique, so two Agents' conversations do not share one. I note it, and do not build around it.
- Between the judge and the frame, the folder can change: the same gap a turn has, judged again at the next one.

**The two questions.**
1. **Today's problem:** an old home-folder conversation can be read, and a person has one press to go on. A yes to an Approval cannot run where a turn cannot.
2. **The next change: easier.** The folder rule keeps one owner (the relay's record), which the door asks instead of copying. The engine's composer gets one seam, on the pattern 296 set, rather than a second way of reaching into it.

### Step 4, part B, slice 5: an Approval's yes, judged (the worker, 5 December 2026). Ships alone.

**To merge it alone on `main`:** pick `a472960573` and change one call. In `mayRun`, write `judgedAnswer(engineCwd, true)` instead of `judgedAnswer(engineCwd)`.
- On the branch, `judgedAnswer` has slice 1's form: one argument, and a failing folder is always kept. On `main` it still takes `named`, and `true` gives that same result.
- Tried on `origin/main` with that one change: the door, relay and work-folders tests 132 of 132, and `tsc -p tsconfig.electron.json` 0 errors. Without it: the typecheck fails (`TS2554`), and the two `mayRun` tests fail.
- The brief's Report conflicts, as before.

**What it does.**
- **The window's two roads** (`socket-door.ts`): `approval.respond` with `once`, and the window's answer `{choice: 'once'}` to the engine's own `approval` request. Each runs in its conversation now, so the relay judges it against its record, like a turn. For the answer, that conversation is the one that asked (the request's `session_id`, kept by the relay). "Deny" never runs anything: it always passes.
- **`relay.mayRun(sessionId, engineCwd)`** (`socket-relay.ts`), for main's own Approval door:
  - A conversation main keeps is judged by its record (`stillThere`: judged again, an Agent's deleted folder made again), whatever `engineCwd` says.
  - One it does not keep is judged by `engineCwd`, and recorded the way a resume is (slice 1). The record's revision is -1, so the window's own resume, the engine's newer answer, replaces it.
  - At the cap of conversations kept, it is judged without being kept.
  - No folder, or one that fails: no. Each check is bounded by the 3-second limit ("still setting up"). It never rejects.
- **`folderWords(judgement)`**: the sentence for a judgement, or null for a yes. One place, so the door's card and the relay say the same words.

**What brief 282's builder calls**, in `approval-door.ts` `send`, for `once` only:
- After the card is read again and its fingerprint holds, before `approval.respond`: `const judged = await deps.mayRun(card.sessionId, isRecord(result.info) ? result.info.cwd : undefined)`.
- "yes": send. "setting-up": return 'setting-up'. "no": return 'folder'. The card's words come from `folderWords(judged)`.
- In `main.ts`: `mayRun: (id, cwd) => socketRelay.mayRun(id, cwd)`. The door is made before the relay, but the arrow is called only at an answer.
- `engineCwd` must be the door's own reply, never anything the window sent. The door already reads nothing else from the window.

**When the door's own `session.resume` fails or times out:** the yes does not go.
- `call` resolves with its own error on no answer in time (`CALL_MS`), on a closed or unsent socket, or with the engine's error. Then `result` is null and `send` returns that reason before anything else (`approval-door.ts:739` to `:742`). `mayRun` is never reached, and neither is `approval.respond`.
- A reply with no `info` (a conversation not on this computer) reaches `mayRun` with `undefined`. With no record, that is no.
- A late reply after the timeout is dropped (the call is gone from `link.calls`).

**Threat note.**
- **Who can call `mayRun`:** only main's own code. It is a method on the relay object in the main process. The window reaches the relay only through `socket-relay-ipc.ts`, which calls `open` and `closeFor`, nothing else. No new door, endpoint or IPC handler.
- **What the door can make it record:** only a folder the engine answered on main's own connection. The window cannot name it. A record it makes is replaced by the window's own resume, and never replaces one main already keeps.
- **What a wrong record costs:**
  - Too strict (a good folder recorded as failing): the person's yes, and that conversation's turns, are refused with the folder sentence until the window opens the conversation again. Fails closed.
  - Too loose: one Approval's command runs in a folder main would refuse. That needs a wrong engine answer, which is the same trust a turn already places in the engine's `info.cwd`.
  - The record is keyed by conversation id across engines. The engine's ids are unique, so a record does not cross from one Agent to another.
- **Time:** a check that hangs is cut at 3 seconds and reads "still setting up". The yes is not sent.
- **Injection, path traversal, request forgery:** no path is built from the id. The folder goes to the same judge as every turn (`work-folders.ts`).

**Two things for you to decide, found while building.**
1. **A yes from the window for a conversation main does not keep passes, as a turn does.** Joyfillia's Inbox answers cards "from any screen" (`books/useAnswers.ts` → `hermes.tsx` `answerApproval`), also for conversations this window never opened in this run. The window sends no folder for them, and main never trusts one from it. To fail closed there, the relay would refuse such a yes, and the Inbox could then answer only cards of conversations opened in this run, or through the Approval window. Say which.
2. **A refused yes by the answer road reaches the person as nothing.** The transcript's live card answers the engine's request directly (`store/prompts.ts` `respondToServerRequest`, fire and forget). The relay refuses it and sends nothing on. Its error goes back with the engine's request id, which the window's client drops as unknown (`json-rpc-channel.ts:482`).
   - Nothing runs, so it fails closed. The engine's card waits until its own timeout, then counts as no. The card comes back on the next open of the conversation.
   - The person reads no words, though. To show them, the card's store (an engine-app file) would have to wait for the relay's answer. Say if you want that as its own slice.

**Tests, failing first.**
- Door: "an Approval's yes runs in its conversation, by either road; a no runs nothing".
- Relay:
  - "an Approval's yes in a conversation whose folder fails is refused like a turn, by either road; a no always passes";
  - "mayRun: a yes is judged by the relay's record; with none, by the engine's own folder, then recorded; with no folder, no";
  - "mayRun: an Agent's deleted folder is made again; a slow check is 'setting up', a broken one no; at the cap nothing is kept";
  - "folderWords: the sentence a person reads for each judgement, the relay's own".
- **Mutations: 9 tried, 9 caught:**
  - `approval.respond` `once` not judged;
  - the answer's yes not judged;
  - a no judged too, on each road (2);
  - the record ignored for the folder given;
  - the door's answer not kept;
  - no cap;
  - the door's record never replaced by the window's;
  - the words for "setting up".

**Checks (Linux sandbox, 5 December 2026):**
- Door, relay and work-folders tests: 133 of 133.
- Main's tests: 4,935 passed, 15 failed, 57 skipped. The 15 are in the same 13 files as the baseline.
- Typecheck: 0 errors. Eslint: clean on the four changed files.
- The engine is untouched.
- **Not run:** Windows and the app. `src/plugins/joybot` and the add-on: nothing changed there.

**The two questions.**
1. **Today's problem:** yes, on the window's two roads and for the door. A yes cannot run where a turn cannot, and the door has one call to make. Two gaps are named above, for you to rule on.
2. **The next change: easier.** One owner of "may something run in this conversation" for every caller, and one owner of the words. The door adds one call, and copies no rule.

*Next:* slices 3 and 4, as approved, while you run this one.

**Slice 5, after your ruling of 5 December 2026: a yes for a conversation main keeps no record of no longer passes.**
- **What happens now** (`socket-relay.ts`): a yes from the window, by either road, for a conversation main keeps no record of is held. Meanwhile main asks the engine itself, then judges.
  - On a connection of main's own, the Approval door's connector (`approval-door.ts` `approvalConnector` `connect`, passed in `main.ts` as `connectOwn`): `session.resume` with `omit_messages`, and the profile `approval.respond` names. That is the door's own call. The window's socket is never used.
  - The answer's `info.cwd` goes to `mayRun`, which judges it and keeps the record. Only then does the yes go.
  - The connection is closed after the answer, after a failure, or after the limit. A connection that opens after the limit is closed at once.
  - **It does not go when:** there is no connection of main's own; no reply within 10 seconds (`ASK_LIMIT_MS`); the engine answers an error; the reply has no `info.cwd`; the folder fails; or the request names no conversation.
  - **The words:** "Joyfillia is still setting up. Try again in a moment." when the engine could not be asked (nothing is recorded, so the next press asks again). The folder sentence for the rest.
  - A no always passes, and nothing is asked for it.
- **No new door:** `connectOwn` is a dependency main passes in. No IPC handler, endpoint or window message is added, and the window cannot reach it.
- **The door** (`socket-door.ts`) marks a yes on either road (`yes`, with `approval.respond`'s `profile`), so the relay knows which frames to ask for. A no is never marked.
- **Tests, failing first:**
  - Door: added to "an Approval's yes runs in its conversation…": which frames are marked.
  - Relay: "a yes for a conversation main keeps no record of: main asks the engine on its own connection, judges, keeps, and only then lets it go". The Inbox's case is a card of a conversation never opened in this run, by `approval.respond`, then by the answer to the engine's request. The test also covers a failing folder, no `info.cwd`, an error, a no, a request with no conversation, and a decoy reply with another id.
  - Relay: "a yes main cannot ask about (no connection of its own, no reply in time) does not go, reads 'still setting up', and is asked again next time", with a connection that comes after the limit.
- **Three older tests changed, and why:**
  - "a stop, an Approval answer and another conversation's frames never wait…": its relay now has main's own connection, so its two yeses are asked about and still go before the held frame. The order of those two among themselves is no longer fixed.
  - "what is on the list is sent as the list read it…" and "an answer passes once, to a request the engine sent…": the card's answer there is now a no. Both are about the list (how a frame is rewritten, and an answer passing once), not about a yes. A yes in them would wait for main's ask, which their relays do not have. Each says so in a comment. Nothing they assert was dropped.
- **Mutations: 12 tried, 12 caught:**
  - a yes with no record not asked;
  - `omit_messages` dropped;
  - the profile dropped;
  - "could not ask" judged as no folder;
  - an error read as "setting up";
  - the connection left open after the answer;
  - no time limit;
  - a late connection left open;
  - a yes with no conversation sent;
  - another id's reply taken as the answer;
  - the answer road's yes not marked.
  - Two of these survived at first; I added tests for them (the request with no conversation, the decoy).
- **Checks (Linux sandbox, 5 December 2026):**
  - Door, relay and work-folders tests: 135 of 135.
  - Main's tests: 4,937 passed, 15 failed, 57 skipped. The 15 are in the same 13 files as the baseline.
  - Typecheck: 0 errors. Eslint: clean on the five changed files.
- **Not run:** Windows; the real Inbox on the app.
- **Your point 2** (no words when the transcript card's yes is refused): not built, as you said.

### Step 4, part B, slices 3 and 4: JF-32 on screen, and "New Session" (the worker, 5 December 2026). All of part B is on the branch.

**Slice 3: the box and the note** (drawing JF-32).
- **Who decides:** the sidebar, from the open conversation's row (its stored `cwd`, the one the list uses) and the home folder the add-on tells (`/summary` `home`, slice 2).
  - New `useHomeFolder()` (`brain/useBrain.ts`) reads the same query as `useWorkspaces`, so nothing new is asked of the add-on.
  - `startedInHome` (slice 2) decides. A conversation in any other folder keeps its message box (your answer 3).
  - The sidebar publishes the stored id of the read-only conversation on screen, or null.
- **Not the composer's `cwd`:** it mixes the engine's `info.cwd` with the folder the window picked for a new chat. The row is the engine's own record.
- **The seam** (`plugins/joybot/readOnly.ts`, the pattern of 296's `newConversation.ts`): an atom with that stored id, `bindReadOnlyBox` from `register`, and `readOnlyBoxFor`. It imports only the store library and React's types.
- **The composer** (`app/chat/composer/index.tsx`, one `JOYBOT:` change in `ChatBar`):
  - When its own conversation's stored id (the session view's `$storedId`) is the one published and a box is bound, it draws the box instead of the input row (menu, input, controls).
  - It also leaves out what is contributed above and below, so the box stands alone as JF-32 draws it. That hides the "How much this Agent asks" chip and the copy, team and job cards, which act on a conversation that can run.
  - With nothing bound (the engine's own tests), the composer is as it was. The block inside the new condition is re-indented, nothing else changed. Prettier is not run on the file: the engine's committed file does not pass it either.
- **The box** (`chat/ReadOnlyBox.tsx`): the eye (a new `IconEye` in the plugin's icons), "You can read this here.", "It was started in your home folder. Start a new Session to go on.", and "New Session", as JF-32 draws them. The words are in `i18n/en/shell.ts` `readOnly`.
- **The note in the bar:** "Started in your home folder · read only".
  - For a Workspace's Session it replaces "With {Agent}" in the line JF-32 draws.
  - For an Agent's own chat, the bar already has that place: the same `note` beside the name that other pages use, empty there until now. `Bar` takes a `note` for a conversation named by its Agent. No new line is drawn.
- **Not built:** the preview's bottom line, as you said.

**Slice 4: what "New Session" does** (`afresh.ts`, `chat/ReadOnlyBoxHere.tsx`).
- **In an Agent's own chat** (the one an Agent's row opens, `chatSessionId`):
  - The chat is renamed "Earlier conversation with {name}" (`renameSessionTo`, the engine's own rename; HTTP, not the relay, and it runs nothing).
  - Then the Agent's chat is opened (`openAgentChat`). The title "Bot Chat" is free now, so it is made anew in the Agent's own folder (step 3), and the row opens it from then on.
- **In a Workspace's Session** (a Workspace's folder holds it): the New Workspace dialog opens. The box asks through `shell/place.ts` `askNewWorkspace`; the sidebar, which draws that dialog, listens. The old Workspace stays as it is.
- **Otherwise** (another old chat of the Agent's, or its own chat once renamed): the Agent's chat is opened. So a press again after a failed open only opens.
- The Agent's own chat is checked first: a Workspace whose folder is the home folder would also hold the Agent's chat.
- **Only the press starts it.** The button is disabled while it runs. On failure the box says "Joyfillia could not start a new Session. Try again in a moment." (in `shell.ts` `readOnly.failed`, proposed to the Owner) and can be pressed again.
- **Two equal titles, what the engine does** (read before choosing):
  - Titles are unique across every conversation, archived and hidden ones included (`hermes_state_schema.py:137`, `idx_sessions_title_unique`).
  - A rename to a title another conversation holds is refused: `ValueError("Title '…' is already in use by session …")`, `hermes_state_titles.py:179`.
  - It frees a title by itself only for a compressed ancestor of the same conversation, an empty abandoned chat, or a retired "Bot Chat".
  - Renaming a conversation to the title it already has is no conflict.
  - The engine numbers its own repeats "my session #2", "#3" (`next_title_in_lineage`).
- **So:** a refused rename takes the next number, as the engine would: "Earlier conversation with Frank", then "… #2", up to "#9". Then the press says it could not start, and nothing is made.
  - The window gets no reason it can rely on for a refused rename, so any refusal moves on to the next number. If the engine cannot be reached, that is nine quick failures, then the sentence.

**The crash tests.**
- (a) and (b), in the window (`afresh.test.ts`):
  - the new chat does not open after the rename: the press says so, and a press again only opens;
  - every rename refused: nothing is opened, and the old chat stays the Agent's.
- (c) on the engine's own store, a scratch file in `/tmp` (`hermes_state.SessionDB`, a script of mine, not committed):
  - "Bot Chat" renamed "Earlier conversation with Frank", the store closed and opened again (the restart), "Bot Chat" looked up: none, so one is made;
  - then exactly one "Bot Chat" exists, and the old one is readable by its id under its new title;
  - a second "Bot Chat" is refused, and so is the same earlier title for another conversation; "#2" is taken.
  - **Not run:** the whole engine and the app, so not the window's create in `Agents\frank`. A turn refused in the old chat is slice 1's tested road.

**Tests, failing first:**
- `readOnly.test.ts` (2);
- `app/chat/composer/read-only.joybot.test.tsx` (3): the box in place of the input for that conversation only; nothing contributed above or below it; unchanged when nothing is bound;
- `chat/ReadOnlyBox.test.tsx` (3), `chat/ReadOnlyBoxHere.test.tsx` (2), `afresh.test.ts` (7);
- `shell/Sidebar.test.tsx` (4 new): marks a Session started in the home folder; an Agent's own chat; keeps the message box for any other folder, a home not known, and a page; opens the New Workspace dialog when asked;
- `shell/Bar.test.tsx` (1 new).

**Mutations: 15 tried, 14 caught, 1 equivalent and removed.**
- Caught: the box for any conversation; the composer ignoring it; the slots kept beside it; any folder read-only; nothing published; the Agent's note dropped; the dialog not asked; no rename; the Agent's chat not checked first; no numbering; a failed rename going on to open; a failure not said; the Workspace not asked for; the button not disabled while it runs.
- Equivalent: a second "once at a time" guard beside the disabled button. Removed; the disabled button is the one guard, and its mutation is caught.

**Checks (Linux sandbox, 5 December 2026):**
- `src/plugins/joybot` and `src/app/chat/composer`: 3,045 of 3,045.
- Typecheck: 0 errors. Eslint: clean on the 19 changed files.
- The engine is untouched.
- Main's tests and the add-on are not changed by slices 3 and 4. Main's tests were last run with slice 5: 15 failures, in the baseline's 13 files.
- **Not run:**
  - the app, so no picture: the box, the note and both "New Session" roads are for your Windows walk;
  - the full screen tests (`test:ui`, 40 minutes);
  - the add-on's suite since slice 2.

**The two questions, for part B as a whole.**
1. **Today's problem:** yes.
   - Every conversation main sees has a record (slice 1).
   - What runs in a failing folder is refused, an Approval's yes included, by every road (slice 5).
   - A home-folder conversation says why it is read-only and gives one press to go on (slices 3 and 4).
2. **The next change: easier.**
   - "May something run here" has one owner, the relay's record, and every caller asks it.
   - The read-only rule is one pure function (`startedInHome`), one published id, and one seam into the engine's composer.
   - "New Session" is one pure function with its dependencies passed in.

**Commits:** slice 5 `a472960573` and `afeea84b90`; slices 3 and 4, with this Report, in the one commit on top of them.

### Step 4, part B, send-back 1: review 298 (the worker, 5 December 2026)

Main was merged first (`ef6d18e0d5`, clean). Each fix has a test that failed before it.

**F1. A yes goes only for a card that waits in the conversation it names.**
- **Every field the engine reads to find a card** (read only):
  - The older road (`tui_gateway/methods_prompt.py:1332-1346`, `1519-1546`; `tools/approval.py:144-178`):
    - `session_id`: a live conversation. If it is not live, the engine looks for `request_id` in **every** live conversation (the hole), then reads `session_id` as a stored id.
    - `request_id`: that card, in the conversation found.
    - `all`: every card.
    - None of these: the oldest card in the conversation.
  - The canonical road (`gateway/session_controls.py:968-972`, `gateway/session_pending_controls.py:66-100`):
    - exactly `session_id`, `execution_generation`, `prompt_id` and `choice`;
    - `prompt_id` is looked up in that conversation's own list only;
    - `execution_generation` only checks the card is not stale. It never picks a card.
  - On both roads, `profile` sends the frame to that profile's engine (`session_controls.py:312-326`).
  - The window's client turns Joyfillia's `{session_id, request_id}` into the canonical shape before sending (`api/canonical-protocol.ts` `preparePromptResponse`). So on the canonical road the engine already keeps a card to its own conversation. The hole is on the older road. It is closed in main for both.
- **How each field is covered:**
  - `session_id`: judged as before, by the record, or by asking the engine when there is none.
  - `request_id` and `prompt_id`: the door hands both to main (`yes.cards`). Main asks the engine on its own connection: `session.resume`, then `approval.pending` for the conversation the engine answered, in the yes's profile. The yes goes only when every card it names is in that list.
  - Neither named: refused. So the engine's "oldest card" pick is never reached by a yes.
  - `all`: refused by the door's list, as before.
  - `profile`: the ask uses the same profile, so the list comes from the engine the yes goes to.
  - `execution_generation`: it picks no card.
- **Words:** a yes for a card that is not there reads "Joyfillia does not allow this from its window." (the existing `REFUSAL`). No new words.
- **A no always passes,** whatever card it names.
- **No list kept:** main asks at each yes instead of learning cards from what passes on the window's socket. That means no cache to go stale and nothing new to parse. It costs one round trip on a connection of main's own per yes, which only a person's press starts. If the engine lists no cards (an error, or no list), no card waits there.
- **The answer to the engine's own `approval` request** is not changed. Its id is the card, kept per relay and per conversation (`openRequests`). It still asks only for the folder when there is no record.

**F2. Nothing runs unjudged.**
- **No record:** anything that runs in a conversation main has no record of (a turn, steer, slash command, file, `complete.path`, `clarify.lock`, a run-type `session.mutate`) is now asked like a yes. Main asks on its own connection, judges, records, then lets it through or refuses it. If main cannot ask (no connection, no label, no reply in 10 s), the person reads "still setting up".
- **Behind a resume:** a frame sent right behind the window's own `session.resume` of that conversation waits for that resume's answer (by the engine, or a refusal by main). It is then judged by the record that answer makes; with none, it is asked.
  - Only a resume. A move does not hold back the conversation's answers (review 292, point 4, kept; that test is unchanged).
- **The known issue "An Agent's folder gone before its chat is opened":** this closes its two remaining roads. A turn with no record, and a turn sent behind its own resume, are now judged, and an Agent's deleted folder is made again (`mayRun` → `stillThere` → `remade`). Slice 1 had closed the reopened chat. It can be closed when part B merges.

**F3. Many held frames at once.**
- **One ask per question.** Asks with the same relay label, conversation, profile and kind share one promise; the others wait on it.
- **At most 4 conversations asked at once,** across all of main (`MOST_ASKS`). Past that, the frame is refused with "Joyfillia has too much to do at once. Wait a moment, then try again." It is never queued, and the relay is not closed.
- **The cap on held frames is now counted in two parts:**
  - Frames waiting on a judgement of their conversation have their own count. At 64 frames, or 16 MB, they are refused in words, and the relay stays open. A frame refused at that cap asks the engine nothing: its judgement starts only once it is held.
  - Frames waiting on a file or folder check still close the relay at their cap, as before.
- **The review's probe** (70 yeses for 70 unknown conversations) is now a test: 4 connections, 67 refused in words, the relay open, the rest sent once the engine answers.

**F4.** `mayRun('', …)` at the cap of records: no. The guard matters only there. Without it, the folder given would be judged with no record. The test is in the existing cap test.

**F6, for known issues** (left, as you said): `afresh.ts` tries ten titles, "…" and "#2" to "#9". If a driven window renames ten chats to those titles first, New Session in an Agent's home-folder chat says it could not start, and the chat stays read-only. Only a driven window can do this, and nothing runs.

**Tests changed, and why** (none weakened; each now meets the new rule):
- `socket-relay.test.ts`: 12 older tests failed, most because they sent turns in conversations main never recorded, which F2 now asks the engine about. 11 were changed. The 12th ("a file put in a message…") passed again unchanged once the wait was limited to a resume.
  - Tests about something else now record their conversations first with `mayRun`, as the Approval door does. Their own judge is used. These are the file to attach, the named folder, the check that takes too long, the stop/cancel drop, and the observer.
  - "A conversation main never recorded passes as before" now says the opposite: with no connection of main's own, it is refused as "still setting up".
  - "Stop, Approval answer…": conversation b's turn now waits for its ask, so the stops go first. The respond names its card `r`.
  - The two yes tests: the stand-in engine also answers `approval.pending`. The record test now checks that a recorded conversation's yes is judged by the record, even when the engine names another folder.
  - The cap-of-records test answers its resume before the turn behind it (F2).
  - The caps test holds folder checks (`config.get project`) instead of files to attach. Files to attach run in their conversation and now come under F3's cap, which refuses in words.
- `socket-door.test.ts`: the yes now carries its `cards`, and any frame carries its `profile`.

**Mutations: 19 tried, 19 caught.**
- F1: the card check removed; "every" turned into "some"; a yes with no card let through; a recorded conversation's yes not asked about its cards; `approval.pending` asked by the requested id instead of the engine's; the door dropping `request_id`, and dropping `prompt_id`.
- F2: a turn with no record passed; an urgent `runs` frame with no record passed; no wait behind a resume; the resume's wait never set; the wait not released when the engine answers.
- F3: no sharing; no cap on asks; the byte cap closing the relay; the judgement started before the cap check, so a refused frame would still use one of the 4 asks; the judgement never started.
- F4: the empty-id guard.
- The first try left one alive (the id asked for cards). A test for an engine that answers with its own id now catches it.

**Checks (Linux sandbox, 5 December 2026):**
- Door, relay and work-folders tests: 139 of 139.
- All of main's tests: 15 failures in 13 files, the baseline's own. Run before the last change (the judgement started only once held). That change touches only the relay, whose tests were run again after it.
- Typecheck: 0 errors. Eslint on the four changed files: clean.
- The engine is untouched.
- The window's code is not changed, so its tests were not rerun.
- **Not run:**
  - the app and the real engine, so not F1 on the older road, F2's pipelined frame on a real engine, or how long the extra round trip per yes feels;
  - Windows;
  - the add-on's suite.

**For brief 282 (the Approval door):** `mayRun` is unchanged and still judges only the folder. Main's door should send a yes with a card it got from its own `approval.pending` for the same conversation, on the same connection, as the relay now checks.

**The two questions.**
1. **Today's problem:** yes. A yes cannot name another conversation's card. Nothing runs in a conversation main has not judged, including right behind a resume. A burst of asks is refused in words and never drops the person's connection.
2. **The next change: easier.**
   - "May this run" is one function per relay (`judgeRun`), with one shared, capped way to ask the engine (`askShared`).
   - The older tests' unspoken rule that a conversation main never saw passes unjudged is gone. A test now records its conversation first, and says so.

**Commit:** this send-back's commit, on top of the merge of main.

### Step 4, part B, send-back 2: review 299 (the worker, 5 December 2026)

Main was merged first (clean). Each fix has a test that failed before it.

**S1. The fifth conversation waits for a free ask.**
- Past 4 asks at once, a frame now waits for a free one instead of being refused.
- Freed asks go to waiting frames in the order they came.
- **The wait is bounded:**
  - by the caps on held frames that already exist (64 frames or 16 MB per relay, refused in words);
  - by `ASK_LIMIT_MS` (10 s) from when the frame starts to wait. Then it reads "Joyfillia has too much to do at once. Wait a moment, then try again." It is never queued beyond that, and the relay is never closed.
- **The review's probe** is now a test: six Inbox yeses in six conversations with a slow engine. All six go, none is refused, and no more than 4 are asked at once.
- **With an engine that never answers** (twelve yeses):
  - 4 asks give up at the limit ("still setting up");
  - 4 frames that waited take their places and give up too;
  - the last 4 are refused at their own limit, unasked.
- **Most frames now wait:** the 70-yes test now holds all 64 frames under the cap (11 past it refused in words). They all go once the engine answers, never more than 4 asked at once, as main counts them.
- **The longest a frame can wait** is two limits (20 s): its wait for a free ask, then its own ask.

**S2. A card that came after the list.**
- On a card miss, main asks once more, once only, then judges.
- No order needs keeping for this. An ask leaves the table of asks in flight as soon as it is answered, before anyone waiting on it reads the answer. So the second ask always starts after the yes arrived, and lists every card that waited then. A bookkeeping version showed this: its guard was an equivalent mutation, so it was removed.
- **Still missing:** the yes reads words of its own, proposed to you: "This request is no longer waiting. Open its conversation to see where it stands." (`CARD_GONE`, `socket-relay.ts`). Another conversation's card reads the same: from that conversation, it does not wait.
- **A yes naming no card** keeps the general refusal "Joyfillia does not allow this from its window." The window's own client never sends one.
- **Test:** the first list is taken with `card-1` and held back. `card-2` then appears, and its yes joins the ask in flight. Both go, after two lists. A card that never waits is asked twice, then read the new words.

**N1.** The F2 test's turn now names profile `writer`, and the test checks the ask carries it. The mutation that drops the profile is caught.

**N2.** The wait behind an unanswered resume ends at `ASK_LIMIT_MS`. What runs in that conversation is then refused as "Joyfillia is still setting up. Try again in a moment." (the existing words, proposed for this). Nothing is asked, because the engine owes that answer. A no still passes.

**N3 to N5:** no change, as you said.

**Tests changed:**
- **F1 test:**
  - a wrong card now reads `CARD_GONE`;
  - a yes with no card keeps the general refusal;
  - the burst's misses add one shared second ask.
- **F3 70-yes test:**
  - frames under the cap now wait and go, not refused;
  - "at most four at once" is counted on main's side (opened and not yet closed by main). The engine's side lags behind closes.
- **The stand-in engine** now takes the content of a reply when the frame arrives, and the gate then in place holds it. This is how the S2 test takes a list before a card exists. Older tests use fixed answers, so they are unchanged by it.

**Mutations: 15 tried. 13 caught; 2 survived and were equivalent, so their code was removed (S2's order guard, and "join an ask of any age").** Caught:
- N1: the profile dropped from a turn's ask.
- S1:
  - busy at the cap;
  - no wake when an ask frees;
  - no deadline on the wait;
  - asks not counted down.
- S2:
  - no second ask;
  - a third ask;
  - the general words for a missing card;
  - the card words for a yes naming no card.
- Joining an ask in flight removed (tried once before and once after the simplification).
- N2: no limit on the wait behind a resume.

**Checks (Linux sandbox, 5 December 2026):**
- Door, relay and work-folders tests: 142 of 142. The relay file 3 more times, and the timing tests 5 more times: all passed.
- All of main's tests: 15 failures in 13 files, the baseline's own. Run after the last change.
- Typecheck: 0 errors. Eslint: clean. The engine is untouched.
- **Not run:**
  - the app and the real engine;
  - Windows, where the timing tests should be watched once;
  - the add-on's suite.

**The two questions.**
1. **Today's problem:** yes.
   - A quick run through the Inbox no longer refuses the fifth card.
   - A real card that came late goes, and a card that is gone says so in its own words.
   - Nothing waits forever behind a resume.
2. **The next change: easier.** All waiting for the engine has one limit (`ASK_LIMIT_MS`) in one place, `askShared` and `judgeRun`. The retry is one line, with no order to keep.

**Commit:** this send-back's commit, on top of the merge of main.

### Step 4, part B, by hand: an Agent's own chat got no box (the worker, 5 December 2026)

**The cause, as you read it.** An Agent's own chat ("Bot Chat") is hidden, so the app never puts it in `host.state.sessions` (`sdk/index.ts` says so beside `openSession`). The sidebar looked for the open conversation only there, found nothing, and published nothing. My tests put the Agent's chat in that list, which the app never does.

**Where the fact now lives: one owner, `plugins/joybot/onScreen.ts` `useConversationOnScreen(openId)`.** It returns the conversation on screen, with the folder it was started in, from one of two places:
- **A listed conversation** (a Workspace's Session): its row, as before.
- **One not in the list** (an Agent's own chat): the engine's stored record of it, read by its stored id in the Agent's profile (`hermes.tsx` `useStoredConversation`).
  - That record is the same table the list rows come from: `sessions.cwd`, which follows the conversation's folder.
  - It is read only for a conversation not in the list, and again after 30 s at most.
- The read goes through a new read-only host call, `host.sessionRecord(storedId, profile)` in `sdk/index.ts`, with a `JOYBOT:` comment. It is the app's own `getSession` (`GET /api/sessions/{id}`). It adds no new route in main or the engine.

**Who uses it:**
- **The sidebar** decides read-only from it. The bar's note and the composer's box both follow from that one decision.
- **"New Session"** (`ReadOnlyBoxHere`) starts from the same fact. `startAfresh` now takes the conversation on screen instead of looking it up in the list, which an Agent's chat would have failed. If the fact is not known yet, the press says it could not start, and nothing is made.

**Tests, failing first, with the list shaped as on the app:**
- `Sidebar.test.tsx`:
  - Frank's chat, absent from `rows`, with its record in the home folder: marked read-only, the note shown, the composer told. The record is read in Frank's profile.
  - Frank's chat in his own folder, or with its record not read yet: the ordinary message box.
  - A listed Session: the record is not read.
- `hermes.test.tsx`: the record's folder and profile are read by id.
- `sdk/session-record.joybot.test.ts`: `host.sessionRecord` reads by id, in the profile named.
- `afresh.test.ts` and `ReadOnlyBoxHere.test.tsx`: the conversation on screen is passed in, and the Agent's chat is not in the list.
- 6 mutations, all 6 caught: no record fallback; no profile; the record read for a listed Session; the list ignored; the record's folder dropped; the press going on with nothing known.

**Checks (Linux sandbox, 5 December 2026):**
- `src/plugins/joybot`, `src/app/chat/composer` and the new sdk test: 3,052 of 3,052.
- Typecheck: 0 errors. Eslint: clean on the changed files.
- The engine is untouched.
- Main's code is not changed, so main's tests were not rerun.
- **Not run:**
  - the app. Two links are not shown on it:
    - the composer's own stored id (`$storedId`) for Frank's chat being the same id the sidebar publishes;
    - the engine's record for `local-5a922a…` naming the home folder. It should, since main refused a message there with the folder words.

**What you should see for Frank** (his row under JOYBOT STAFF; his chat started in the home folder):
1. Open it. Within a moment, the bar shows "Frank" with "Started in your home folder · read only" beside the name.
2. In place of the message box: the eye, "You can read this here.", "It was started in your home folder. Start a new Session to go on.", and a "New Session" button. Nothing is drawn above or below it. The transcript reads as before.
3. Press "New Session". The button is greyed while it works. The old chat is renamed "Earlier conversation with Frank" (a number is added if that title is taken), then Frank's chat opens anew in `…\Joyfillia\Agents\frank`, with the ordinary message box and no note. A message sent there goes.
4. Frank's row opens the new chat from then on. The old one is kept, out of sight, as ruled.
- If "Joyfillia could not start a new Session. Try again in a moment." appears instead, the rename or the open failed. The old chat is then either unchanged, or renamed with the new chat not yet open; a press again only opens the new chat.
- A Workspace's Session started in the home folder: the same box, with "Started in your home folder · read only" in place of "With {Agent}". "New Session" opens the New Workspace dialog.

**The two questions.**
1. **Today's problem:** yes, by the tests. On the app, it is yours to walk.
2. **The next change: easier.** "Which conversation is on screen, and where was it started" has one owner, which knows about hidden chats. The sidebar and "New Session" both ask it, and neither depends on the list's shape any more.

**Commit:** this one, on top of `c132b4f49c` and main.

### Step 4, part B, by hand: "New Session" in an Agent's own chat, what the engine allows (the worker, 5 December 2026). No code until you answer.

You found it: the engine refuses to rename an Agent's standing chat. My crash test (c) used the session store's own rename on a row that was not hidden, which is not what the app does. I read the engine only; nothing is changed.

**1. What makes a standing chat, and every engine way to end or replace one.**
- **What it is:** a conversation that is **hidden** and titled exactly **"Bot Chat"** (`hermes_state.py:1629` `CANONICAL_BOT_CHAT_TITLE`).
  - The title is its identity: Bot Mode and every delivery find it by exact title on each open (`hermes_state_titles.py:266-279` `resolve_session_by_title`). The window's Agent row finds it the same way, through the roster's `canonical_session`.
  - There is no flag or column of its own. Hidden is what tells it apart from a visible chat that merely has the title (`hermes_state_titles.py:119-122`).
- **Rename:** refused for a user write while it is hidden and titled "Bot Chat": `ValueError("This is the bot's canonical Bot Chat — its name is its identity… To start fresh, create a new bot instead.")` (`hermes_state_titles.py:119-128`). Over HTTP that becomes the 400 you saw (`hermes_cli/web_server_sessions.py:315-316`).
- **Archive retires it.** This is the engine's own "done with this chat" (`hermes_state_titles.py:211-241` `_retire_canonical_bot_chat_in_transaction`, #139779). In the same write it:
  - clears the title "Bot Chat";
  - un-hides the chat and archives it;
  - leaves an ordinary archived conversation, listed under Archived. So the next open of the Agent's chat, or the next delivery, makes a fresh "Bot Chat".
  - Every archive road runs it:
    - the app's PATCH `/api/sessions/{id}` `{archived: true}`: `hermes_cli/web_routers/sessions.py:933-940` → `hermes_state_mutations.py:113-116` ("Desktop's Archive lands here… same retire");
    - the socket's `session.mutate` `archive`: same file;
    - the store's `set_session_archived`: `hermes_state_sessions.py:955-969`.
- **Un-hide** (PATCH `{hidden: false}`, `hermes_state_sessions.py:1067-1069`): the chat stays "Bot Chat", still the standing chat, now visible. Only then does a rename pass. The engine says un-hiding "would also disable the rename guard that protects its identity" (`hermes_state_sessions.py:1053-1056`). That is a side door, not an offered way.
- **Delete** (`DELETE /api/sessions/{id}`; `session.mutate` `delete`): the history is gone.
- **Reset** (`session.mutate` `reset`, `hermes_state_mutation_reset.py:12-43`): a new chat in the same lineage and the **same folder** (`cwd=policy['cwd']`). It is not on the door's list either.
- **The messaging roads**, `_displace_bot_chat` / `release_superseded_bot_chat` (`gateway/session_bot.py:248-335`): renamed "Bot Chat (telegram …)" when a chat platform lane moves on. They are for chat platforms only, and none is offered to the desktop.
- **New standing chats** come from one of two places:
  - The window's create with the title "Bot Chat", in the Agent's own folder since step 3 (`hermes-bots/canonical-chat.ts` `bindAgentFolder`).
  - **The engine itself, when a delivery finds none**: cron, another Agent's message, a peer DM (`gateway/session_bot.py:338-367` `_create_bot_chat`). That one is made with **`cwd: str(Path.home())`**, the home folder.

**2. What the app or the add-on may use without editing the engine, and what each leaves.**
- **Archive (recommended).** The app already uses it: `api/sessions.ts:426` `setSessionArchived(id, true, profile)`, a PATCH. The relay passes a `session.mutate` archive for a home-folder chat too (`PASSES_UNJUDGED`). It leaves:
  - **The old chat:** archived, untitled, visible to the engine, still in the home folder, readable by its id. The engine lists it under Archived. Joyfillia lists conversations by Workspace folder and the home folder is never a Workspace, so it is out of sight in Joyfillia, as ruled. Opened by its id, it shows the read-only box, and "New Session" there only opens the Agent's chat.
  - **A rename afterwards is allowed** ("Earlier conversation with Frank"): it is no longer the hidden "Bot Chat". It would be a second write and optional; without it the chat is untitled and the engine may give it a title of its own later.
  - **`Agents\frank`:** nothing until the new chat is made. The same press opens Frank's chat; the roster then names no standing chat, so the window makes one in `Agents\frank` (step 3).
  - **A crash between the archive and the open:** Frank has no standing chat. The next open of his row makes one in `Agents\frank`. **But** if a delivery to Frank comes first (a Loop, another Agent's message, cron), the engine makes it in the home folder (`session_bot.py:367`), and Frank's chat is read-only again.
    - The same press opens the new chat straight after the archive, so the gap is a moment, unless the app is closed or crashes in it.
    - This is not new: it is how any Agent with no standing chat gets a home-folder one, and likely how Frank's came to be. The engine fixes that folder, so neither Joyfillia nor the add-on can change it without editing the engine. I propose it as a known issue.
- **Un-hide, then rename:** possible, but a crash between leaves a visible "Bot Chat" in the home folder that is still Frank's standing chat, and it goes through a door the engine itself calls a guard's hole. Not recommended.
- **Delete:** loses the history the Owner ruled kept. No.
- **The add-on in the engine's process** could call `SessionDB.set_session_archived`. It is the same retire as the PATCH, so nothing is gained, and it would be a second road. Writing the title with SQL bypasses the engine's own rules. No.

**3. Recommendation.**
- **"New Session" in an Agent's own chat** becomes:
  1. archive it, the engine's retire, in the Agent's profile;
  2. rename it "Earlier conversation with {name}", best effort. A failure here does not stop the press;
  3. open the Agent's chat, which is made anew in `Agents\{agent}`.
- **Owner:** `plugins/joybot/afresh.ts` stays the one module that owns "an Agent's standing chat is replaced". It takes the archive as a dependency, like the rename, and so can be tested without the engine.
- **The window's call:** a `profile` on the archive, either on `host.archiveSession`, or a new `host.archiveSessionIn(id, profile)` next to `renameSession`, each with a `JOYBOT:` comment. `setSessionArchived` already takes a profile; the app's own `archiveSession` takes none.
- **A press again after a failure:**
  - archive failed: nothing changed, so the press is the same again;
  - archive done, open failed: the chat is no longer Frank's standing chat, so a press again only opens Frank's chat (the "otherwise" road already in `afresh.ts`).
- **`renameAway`:** it retries only on the engine's "title taken" answer: the 400 whose detail holds `is already in use by session` (`hermes_state_titles.py:179`). Any other refusal stops at once and the press says it could not start. The engine gives no code for this, only the English sentence. That is fragile against a later engine, so a test pins the sentence.
- **Proof on the real store:** this time through the app's own road (PATCH via `setSessionArchived`), on a scratch store: archive the hidden "Bot Chat", check the title is released and the old chat is readable by id, then make a new one through the create. If the engine's door refuses an archive of a hidden chat, I stop and say so.
- **For the Owner:**
  - The delivery gap is not ours to close without editing the engine. It reaches any Agent left without a standing chat.
  - If even a moment's gap is unacceptable, his alternative is yours to put to him: Frank's row opens a new Session in `Agents\frank` that is not the standing chat. But then other Agents' messages and Loop deliveries keep landing in the old read-only chat, where nobody can answer. I do not recommend it.
- **Words:** no new ones. The press's failure sentence stays.

**F6, unchanged:** ten colliding titles. With the rename now best effort, they would no longer block "New Session"; the old chat would just keep no title.

**Not run:** anything. This is a reading of the engine. Part B stays unmerged.

### Step 4, part B, by hand: "New Session" archives, then renames if it can, then opens (the worker, 5 December 2026)

Built as you approved. Tests first; each failed before the code.

**What the press does now** (`afresh.ts`, still the one module that owns "an Agent's standing chat is replaced"):
1. **Archive** the Agent's own chat, in the Agent's profile: the engine's own retire. Its name "Bot Chat" is freed, and it is un-hidden and archived, with its history and folder kept.
2. **Rename** it "Earlier conversation with {name}" if it can be.
   - The next number ("#2" to "#9") is tried only on the engine's "title taken" answer (`is already in use by session`, `hermes_state_titles.py:179`).
   - Any other refusal stops the renaming at once.
   - A failed rename never stops the press: the old chat is then left untitled, kept the same way.
3. **Open** the Agent's chat. The roster no longer names a standing chat, so it is made anew in `Agents\{agent}` (step 3).
- **Failures:**
  - The archive fails: nothing is renamed or opened, the chat stays the Agent's, and the box says "Joyfillia could not start a new Session. Try again in a moment."
  - The open fails after the archive: the box says the same; a press again only opens the Agent's chat.
- A Workspace's Session is unchanged: the New Workspace dialog opens.

**The `JOYBOT:` change in the app's host code** (`sdk/index.ts`): `host.archiveSessionIn(storedId, profile)`.
- It is the app's own `setSessionArchived(id, true, profile)`, the same PATCH `/api/sessions/{id}` the app's Archive sends.
- It names the profile and rejects when the engine refuses. The app's own `archiveSession` names no profile, and shows a failure itself without telling its caller, so the press could not have known it failed.
- A hidden chat has no list row or tile to clean up.
- The plugin calls it through `hermes.tsx` `archiveConversationIn`.

**The press can archive no conversation but the one on screen that the read-only rule covers.** `startAfresh` checks three things before any write, and does nothing on any other:
- the conversation is the one on screen (`onScreen.ts`, the same fact the sidebar decided from);
- its id is the one the sidebar published as read-only (`$readOnlyConversation`, read at the moment of the press);
- it was started in the home folder (`startedInHome`), by the folder the engine recorded for it.

Only then, and only if it is an Agent's own chat (the roster names it as that Agent's), is it archived, in that Agent's profile. Two more facts limit it:
- The box itself is drawn only for that conversation (the composer's `readOnlyBoxFor`).
- The id archived is never typed or passed in by anyone else: it is the conversation on screen.

Said plainly: the archive goes over HTTP, not the main socket, so main does not judge it. The window could already archive any conversation through the app's own Archive. This press adds no new power; it narrows its own use to one conversation.

**Tests, failing first, with the store row shaped as on the app:**
- **`joybot-engine/tests/test_standing_chat_replaced.py`** (new, 2 tests), on the engine's own store, through the same write the PATCH makes (`session.mutate` `sidebar`). The row is hidden, titled "Bot Chat", in the home folder, with history.
  - A rename before the archive is refused ("canonical Bot Chat").
  - The archive frees the name, un-hides and archives the chat, and keeps its folder and history.
  - Then the rename passes.
  - A new hidden "Bot Chat" made afterwards is the one its title finds.
  - A title another chat holds is refused in the exact words the window retries on, and "#2" then passes.
  - **They test the engine, not Joyfillia's code,** so they passed from the start. They are there to fail first if the engine changes. No add-on code changed, so `VERSION` is not raised.
- **`afresh.test.ts`** (11):
  - the order archive → rename → open, and never a rename before the archive;
  - a numbered retry only on the engine's "title taken" words;
  - no retry on the engine's standing-chat refusal, a network error or a 503, and the press goes on;
  - nine titles taken: the press goes on, unrenamed;
  - a failed archive makes nothing;
  - a failed open, then a press again, only opens;
  - nothing at all is done for a conversation not known, nothing marked read-only, another conversation marked, one not started in the home folder, or the home folder not known;
  - the Workspace road; the Chief of Staff's chat.
- **`ReadOnlyBoxHere.test.tsx`:** Frank's chat is archived in profile `frank`, renamed, then his chat opened, on the press only. When the conversation is not the one marked read-only, nothing is archived and the box says it could not start.
- **`hermes.test.tsx`, `sdk/session-record.joybot.test.ts`:** the archive is sent in the profile named, and rejects when refused.
- **9 mutations, all 9 caught:**
  - the guard removed, and each of its id and home-folder halves;
  - no archive;
  - the archive after the rename;
  - a retry on any refusal;
  - a failed rename stopping the press;
  - the box not reading the published id;
  - the archive without its profile.

**Checks (Linux sandbox, 5 December 2026):**
- `src/plugins/joybot`, `src/app/chat/composer` and the sdk test: 3,057 of 3,058. The one failure, `account/SignIn.test.tsx` "lets a code be sent again only after 60 seconds", is a timer test under load, in a file this change does not touch. It passed alone, twice.
- The new add-on tests: 2 of 2.
- Typecheck: 0 errors. Eslint: clean.
- The engine is untouched.
- **Not run:**
  - the add-on's whole suite: one test file is added, no add-on code changed;
  - main's tests: main is not changed;
  - the app.

**What you should see for Frank** (his chat started in the home folder):
1. Open his row: the bar shows "Frank" with "Started in your home folder · read only", and the box sits in place of the message box, as you saw.
2. Press "New Session". The button greys out for a moment. Then Frank's chat opens fresh: the ordinary message box, "Tell Frank…" in it, and no note beside his name.
3. Send a message: it goes. Its folder is `…\Joyfillia\Agents\frank`.
4. Open his row again: the new chat, not the old one.
5. **In the log:** a `PATCH /api/sessions/local-5a922a…` with `archived`, then one with `title`, and no 400. If the title is taken, a second `title` PATCH with "#2".
6. **The old chat:** gone from Joyfillia's screens. In the engine's Archived list (the app's own Settings → Archived Chats, if you look) as "Earlier conversation with Frank", readable, its messages kept.
- **If it went wrong:**
  - "Joyfillia could not start a new Session. Try again in a moment." with nothing changed: the archive was refused. The log shows its error.
  - The same sentence after the archive: the new chat did not open. Press again; it only opens Frank's chat.

**The two questions.**
1. **Today's problem:** yes, by the tests and the engine's own store. On the app, it is yours to walk.
2. **The next change: easier.**
   - The press uses the engine's own retire instead of fighting its name guard.
   - It retries only on the one answer a retry can help.
   - It can act on only one conversation, decided in one place.
   - The engine's behaviour it rests on is pinned by a test that fails first if the engine changes.

**Commit:** this one, on top of `e5c95e16fc`.

### Step 4, part B, by hand: the window stayed on the old chat (the worker, 5 December 2026)

**Which it was: the open, not the route.** Nothing takes the window back to the old chat. The open after the archive opened nothing, and the press failed. You saw no error because the box had already gone.

**1. Why the open failed.**
- `openAgentChat('frank')` hands Hermes Frank's roster row, read before the archive. That row still names the old chat as his (`canonical_session.id = local-5a922a…`).
- Hermes (`canonical-chat.ts` `findExistingCanonicalChat`) first looks for a "Bot Chat" by name. The archive freed the name, so it finds none.
- Because the row still names a chat, Hermes then asks the engine about that id by `session.info` before it makes a new one.
- Main refuses `session.info`: it has not been on the socket's list since the Owner's ruling of 30 November ("each stays only if seen"). That is the `refused session.info (not on the list)` line in your log.
- On any refusal Hermes fails closed ("Could not confirm frank's Bot Chat registry"): it makes nothing and opens nothing. That is its guard against making a second chat while the engine restarts (#98383).
- The rejection reached the box, but the box was gone (point 2), so its sentence never showed.
- Your later press on Frank's row worked because by then the roster had been read again and named no chat. Hermes never asked.

**2. Why the box went, and why the engine's box stood there.**
- Once archived, the old chat is no longer Frank's in the roster. `onScreen.ts` then asked for its record with no profile, under a new key.
- With no profile, the record was read in the active profile. The chat is in Frank's, so it was not found.
- So the chat was "not known", `$readOnlyConversation` went to null, and the engine's own box came back. Main still refused what came from it (`refused complete.path … no longer the one main judged`).

**The fix, three small changes, tests first (each failed before the code):**
1. **The open is told which chat the press just archived** (`afresh.ts` passes it; `hermes.tsx` `openAgentChat(agentId, retired)`).
   - When the roster row still points at that chat (its `id` or its lineage tip `resolved_id`), the row goes to Hermes without that pointer. Hermes then finds no "Bot Chat" and makes Frank's new one in `Agents\frank`.
   - Why this is safe: the archive is the engine's own answer about that chat, the same answer Hermes' question would have got ("archived" means it is free to make a new one, #139779).
   - A pointer to any other chat is kept, so Hermes' guard still works there.
2. **The record is kept per stored id** (`hermes.tsx` `useStoredConversation`: the key no longer holds the profile).
   - When the roster stops naming the chat as Frank's, the record already read stays. The box stays through the press, and if the open fails, its sentence shows.
3. **With no profile named, the record is read where the app knows the chat is** (`sdk/index.ts` `host.sessionRecord`, `JOYBOT:` comment).
   - The source is the app's own `knownSessionOwner`: the chat's list row, else the owner the app noted when it opened the hidden chat in Frank's profile (`openSession` keeps that note; it survives a restart).
   - This is the same owner lookup the app uses before its own record reads.

**The old chat, opened by its id: the box, never a message box.**
- It is no longer hidden and no longer Frank's. It is found by its record, read in Frank's profile (change 3). Its folder is the home folder, so the sidebar marks it read only and the box stands in place of the message box.
- Its "New Session" then only opens Frank's chat: it is no longer his own chat, so nothing is archived again.
- **Limit, said plainly:** the app keeps its owner notes for the last 256 chats it opened. If the old chat has dropped out of them and is in no list, its record cannot be read and the box cannot show. Main still refuses what would run there; only the box is missing. Not tested on the app.

**What the old chat is titled now.**
- **By the code and the engine's store:** "Earlier conversation with Frank". The rename runs after the archive, and the engine accepts that (pinned by `test_standing_chat_replaced.py`). Your log had no 400.
- The bar's "Session" with the house icon is the sidebar's word for a conversation that is no Agent's own. It is not the title.
- **Not seen by me:** I cannot read your store. To check it, look at the `PATCH /api/sessions/local-5a922a…` with `title` in the log (200), or find the chat in the app's Archived list.
- On your next walk with a new old chat the title will be "Earlier conversation with Frank #2", since the first one holds the name.

**Tests:**
- `hermes.test.tsx`, shaped as on the app: the roster still names `local-5a922a` as Frank's when the press runs.
  - The open goes to Hermes without that pointer.
  - It is kept when it names another chat. The tip is matched as well as the id.
  - The record is kept, and read once, when the profile it is asked in goes from `frank` to none. This one uses the real query library.
- `afresh.test.ts`: the open is told the archived id.
- `ReadOnlyBoxHere.test.tsx`: its expectation now includes the archived id. That is the new call, not a weaker check.
- `sdk/session-record.joybot.test.ts`: with no profile, the record is read in the owner the app noted (`frank`), and in the active profile when none is known. This replaces my earlier "the active profile when none is", which was the bug.
- **Mutations, 6 of 6 caught:** the tip match dropped; the `retired` condition dropped; the pointer never stripped; the profile back in the record's key; the archived id not passed; the owner lookup dropped.

**Checks (Linux sandbox, 5 December 2026):**
- `src/plugins/joybot`, `src/sdk` and `canonical-chat-registry.test.ts`: 2,442 of 2,442 (198 files). This includes the box's test after its update.
- Typecheck: 0 errors. Eslint: clean on the 7 files changed.
- The engine is untouched.
- **Not run:** main's tests (main is not changed), the add-on's suite (no add-on code changed), and the app.

**Found on the way: yours and the Owner's, not changed.** Hermes' `session.info` question can never succeed now, so it fails closed every time a roster row names a chat that the name lookup does not find.
- Our press no longer meets it.
- Another road could: an Agent's row pressed in the moment between any archive of its chat and the roster's next read. The open fails with an error, and the next press works.
- Two ways to close it, for the Owner:
  - (a) put `session.info` back on the socket's list: it is now "seen", read only, by id;
  - (b) leave it, since the window passes on the next press.
- I recommend (a) only if it is seen again on the app.

**What you should see for Frank** (a chat of his started in the home folder, which is now his own chat again):
1. Open his row: "Started in your home folder · read only", and the box.
2. Press "New Session": the button greys for a moment. **The window moves** to Frank's new chat (a new `#/local-…` hash): the ordinary message box, "Tell Frank what you need…", and no note.
3. In the log: the `archived` PATCH, then the `title` PATCH, both without 400. Then a `session.create`, and **no** `refused session.info`.
4. A message there runs in `Agents\frank`.
5. Open the old chat by its id (`#/local-5a922a…`, or from the Archived list): the box, not a message box. "New Session" there only opens Frank's chat.
- **If the open still fails**, the box now stays and says "Joyfillia could not start a new Session. Try again in a moment." The log then shows why.

**The two questions.**
1. **Today's problem:** yes, by tests shaped as on the app. The walk is yours.
2. **The next change: easier.**
   - "Which chat was just retired" is passed once, from the one module that retires it.
   - The record of a chat has one key, its id.
   - "Which profile holds a chat" is answered by the app's own owner lookup, not guessed by Joyfillia.

**Commit:** this one, on top of the merge of `main` into `1f1fa91a86`.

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

### Slice 2 after reviews 289 and 291: checked and merged (30 November 2026, the orchestrator)

On `dec7a37e0f0` merged with `main` (tested tree `72924001494`; what went to `main` differs only by my own ledger and day's-page commit).

- **Tests, run here on Windows:** the main process, 12 files: 231 passed, 10 skipped, 1 failed in a shared run (`socket-door.test.ts`, the shared-metrics scan, 46 s under load); run alone, 44 of 44 passed. The window (`src/api`, `src/plugins/joybot`, `src/plugins/hermes-bots`): 379 files and 4,059 tests passed, 2 files did not load in the shared run (`bot-delete.test.ts`, `hidden-bots.test.ts`, "Hook timed out in 60000ms"), and again when first run alone; run alone a second time they passed 17 of 17 in 62 s, and on `main` 17 of 17 in 61 s. So the time-out is the files' own cold start against a 60 s limit, on `main` too (known issues). Typecheck 0. Lint on the five changed main-process files 0. The engine check prints nothing. No dependency or workflow file in the diff; the diff read for keys: none.
- **The real app (the second app, refusal on):** the window's address holds no ticket and says `relay=1`; no bridge getter answers with a ticket; the voice address holds none and is refused for `/api/ws` ("Not a voice stream"); a made-up relay id gets no port and one `refused` line. Thirteen routes open with no alert. In Frank's own chat a message is answered; `rm -rf door-check-1` brings a card (`a card waits (1 waiting)`), Reject ends it (`a card ended (0 waiting)`), the folder is still there. A new Session in "Bakery site" starts in its folder and `mkdir relay-check-s2` makes the folder. The three modes switch. `/goal status` answers "No active goal."; `/status` is refused: the box reads "error: Not on the list of what this app may send to its engine." and the log has `refused session.status (not on the list)`. After a reload the Session opens again. **Refused lines in the whole walk: 2, both caused by me on purpose.**
- **Not walked:** attaching a file (the screen has no file field a script can fill; the tests and review 291 cover `file.attach`), Discard of a lost turn (the state did not come up), hiring an Agent, a group in the bots pane, voice, a first run on an empty data folder.
- **For the Owner:** the sentence a person reads for a refused slash command is the builder's, not his.
- **My wrong turns:** I started the second app through the Bash tool. Since this computer restarted at 2:36 PM, what that tool starts can write into a folder closed with a deny rule, so the app refused, rightly, to start its engine ("no folder the engine could be started in safely"). Started from PowerShell it came up. My first two slash commands were turned into paths by the shell and reached Frank as ordinary messages.
- **Merged to `main`** as slice 2 only (`dec7a37e0f0`). The builder's speed-up of the scan (`8037298093`) and slice 3's step 1 come with slice 3's check.

### Slice 3, steps 1 and 2: checked here, not merged (30 November 2026, the orchestrator)

- **Step 1, first report (`e8018d09a7a`):** `work-folders.test.ts` failed 5 of 7 on Windows (the tests built the judge as Linux); review 292 blocked (the engine got the typed path). Sent back, 1 of 2.
- **Step 1 after send-back 1 (`f8bcb167e8` merged with `main`, tree `746ed062510`):** the step's main-process tests on Windows, 13 files, 254 passed, 10 skipped; typecheck 0; lint on the 11 changed files 0; the engine check prints nothing. On the second app: 13 routes, no alert; a new Session in "Bakery site" shows its branch and runs `mkdir relay-check-s3`; after a reload the resumed Session takes a message and runs it; one refusal in the log, my own probe. Re-review 293 blocks: the record behind the second judge is taken from the window's request (N1, N2). Sent back, 2 of 2.
- **Step 2 (the add-on, VERSION 157), same tree, on Windows:** `test_api.py`, `test_own_places.py`, `test_install.py`, `test_tool_lines.py`: 974 passed, 2 skipped. First run (`883584e7fe`): 1 failed, the builder's own test posting `/`; fixed by the builder. On the second app, through the add-on's own door (`/folders/look`): the home folder, the Users folder and AppData each answer 422 "A Workspace cannot be your whole home folder. Choose a folder inside it."; a whole drive keeps its own sentence; "Evening cakes" is accepted with its 40 files.
- **For the Owner:** that sentence is not true for the Users folder or AppData.
- **Not walked:** making or moving a Workspace through the screen's own folder dialog (a native dialog); a Workspace that already is the home folder.
- **My wrong turn:** one run script was built through a shell heredoc and lost a backslash again, so the add-on tests did not run the first time; run again alone.
- **Merge:** steps 1 and 2 go in together after send-back 2 passes my run and a third read of N1, N2, N3 and N5.
- **Step 1 after send-back 2 (`10959a90fe` merged with `main`, tree `64a1623583c`), 30 November, on Windows:** the step's main-process tests, 13 files, 260 passed, 10 skipped; `src/api` and our own screens, 221 files, 2,495 passed; typecheck 0; lint on the 11 changed files 0; the engine check prints nothing; nothing changed outside the main process, the add-on and the documents. On the second app: the window's address holds no ticket; 13 routes, no alert; a Session closed from its menu (the Workspace was at the Free limit of five, and said so); a new Session runs `mkdir relay-check-s3c`; after a reload the resumed Session runs `mkdir relay-check-s3d`; a long answer stopped with Stop reads "Response stopped"; `rm -rf door-check-1` brings a card, Reject ends it (`a card ended (0 waiting)`), the folder is still there. One refusal in the log, my own probe. **Not walked this time:** Frank's own chat (my press missed it), rename, a move, a branch.
- **The third read (294): pass with should-fix.** N1, N2, N3 and N5 closed. One new way round the record: a listed request with no `id` is never recorded and the engine runs it. One small go sent to the builder (that, two untested loosenings, a question on ids after a reset, the words). Steps 1 and 2 merge after it, my run and my read of that one diff.
- **The small go after 294 (`f582feb1ed` merged with `main`, tree `de13466f6af`), 30 November, on Windows:** the step's main-process tests, 13 files, 262 passed, 10 skipped; `src/api` and our own screens, 221 files, 2,495 passed; typecheck 0; lint on the 11 changed files 0; the engine check prints nothing. The diff read by me: a listed request with no id, or `id: null`, closes the relay; the two loosenings have tests; the wait and cap refusals carry their own two sentences (proposed to the Owner). On the second app: the window's address holds no ticket; 13 routes; a Session closed, a new Session runs `mkdir relay-check-s3e`; after a reload the resumed Session runs `mkdir relay-check-s3f`; in Frank's own chat `rm -rf door-check-1` brings a card, Reject ends it, the folder is still there; no relay closed; one refusal in the log, my own probe.
- **Steps 1 and 2 merged to `main`, 30 November** (the merged tree is the tested tree; the diff read for keys, dependencies and debug code: none; VERSION 157). Three reviews by another model: 292 (block), 293 (block), 294 (pass with should-fix, closed by the small go and read by me, not reviewed a fourth time).
- **Open after the merge, by design, until steps 3 and 4:** a create with no folder passes (an Agent's own chat still works in the home folder); a conversation main does not keep passes unjudged; old conversations in the home folder still run. Known issues holds the `@file:` entry until then.

### Slice 3, step 3 (an Agent's own folder), slices 1 to 3: checked here, not merged (30 November 2026, the orchestrator)

On `dc77c7de0b` merged with `main` (tree `1a60da62a75`, VERSION 158).

- **Tests on Windows:** the step's main-process files, 12 passed, 243 tests, 1 skipped; `src/api` and our own screens, 221 files, 2,498 passed; `src/plugins/hermes-bots`, 161 files, 1,585 passed, 2 skipped; typecheck 0; lint on the 10 changed files 0; the engine check prints nothing. The add-on: `test_agent_folders.py`, `test_api.py`, `test_first_set.py`, `test_tool_lines.py`, `test_own_places.py`, `test_install.py`: 1,104 passed, 2 skipped.
- **The real app (the second app):** before the start there was no `Agents` folder; after it `<home>\Joyfillia\Agents\default` and `\frank` exist. Labels read with `icacls`: each Agent's folder Low (`(OI)(CI)(NW)`), `Agents` and `Joyfillia` themselves not, none a link. `/summary` through the app answers version 158 and lists both under `agents`. An Agent hired on screen as "Con" got `Agents\con (Agent)`; its first chat opened, answered, and `mkdir own-folder-check` landed in that folder, not in the home folder. Frank's existing chat still opens (it stays in the home folder until step 4, as the builder wrote).
- **Not walked:** a folder that cannot be made; the retry on a click; the composer with no Workspace chosen (I met no screen that shows one); the Chief of Staff's own chat.
- **Left on this computer:** the Agent "Con" in the second app's Company and its folder.
- **Merge:** after review 295.
- **The small go after review 295 (`03310aa1c3` merged with `main`, tree `39accc60787`), 30 November, on Windows:** main's step files, 12 passed, 244 tests, 1 skipped; typecheck 0; lint on the 11 changed files 0; the engine check prints nothing. The add-on: eight files (`test_agent_folders`, `test_low`, `test_api`, `test_first_set`, `test_tool_lines`, `test_import_cycles`, `test_system`, `test_install`) 958 passed, 14 skipped; `test_low.py -k agents` 11 passed, none skipped, so the label on a held folder ran for real here. **`test_own_places.py`: 316 passed, 1 skipped (a POSIX case), 1 failed:** `test_a_folder_whose_place_cannot_be_told_is_taken_as_by_the_agents_folders` (`by_agents_place('/no\x00where')` answers False; on Windows `resolve` does not raise for it). Sent back as one line.
- **The builder's hand steps, on the second app, the same build:** a junction put at `Agents\junk` to a folder on another drive; an Agent hired as "Junk": `/summary` lists `junk` with `folder: null`, its row reads "Couldn't open this conversation", the junction's target has no label and nothing was written in it. The junction removed and the row pressed again: `Agents\junk` is made as a real folder, labelled Low, `Agents` still unlabelled, the chat opens and `mkdir after-the-link` lands in it; the old target still has no label and no file. Through the add-on's door (`/folders/look`): `Joyfillia`, `Agents` and `Agents\frank` are refused as a Workspace's folder; "Evening cakes" beside them passes.
- **Not walked:** deleting an Agent's folder while the app runs; two makes at once; a label that fails.
- **Left on this computer:** the Agents "Con" and "Junk" in the second app's Company with their folders; `D:\jf-r5\junk-target`.
- **The one-line send-back (`5ee7070249` merged with `main`, tree `5674a97e982`), 30 November, on Windows:** the diff read by me (`low.unjudged`: a path that is not text, empty, not absolute or holds a control character is not judged; `by_agents_place` answers True for it, `_away_from_own` False). `test_own_places.py` 319 passed, 1 skipped (a POSIX case); `test_low.py -k agents` 11 passed; `test_agent_folders.py` and `test_low.py` 98 passed; `test_api`, `test_first_set`, `test_tool_lines`, `test_import_cycles`, `test_system`, `test_install` 861 passed, 14 skipped. Main's files did not change after `03310aa1c3` (244 passed there). The app was not walked again for this commit: the add-on's two functions only.
- **Step 3, slices 1 to 3, merged to `main`, 30 November** (the merged tree is the tested tree; the diff read for keys, dependencies, skipped tests and debug code: none; VERSION 158). One review by another model (295, pass with should-fix), its five points closed, run here and read by me, not reviewed again.
- **Open after the merge, by design:** a create with no folder still passes (slice 4); an Agent that already has a chat in the home folder keeps it there, and old conversations there still run (step 4, which waits for the Owner's yes to JF-32); a folder is not bound to its own Agent and the Low label does not keep Agents apart (known issues); an existing chat whose folder was deleted while the app runs is refused until a restart.

### Verification of step 3, slice 4 (the orchestrator, 30 November 2026)

- **On Windows (`c40fcb65fd` merged with `main`, tree `5898700f119`):** electron, 13 files, 270 passed, 10 skipped; ui (`src/api src/plugins/joybot`) 2,497 passed, with `socket-door-group-sync.test.ts` failing in the shared run and passing alone (load, a known issue); typecheck 0; eslint 0 on the 5 changed files; the engine untouched.
- **The diff read by me:** 5 files of main and their tests; no dependency, key, skipped or removed test, debug code. A create with no parameters at all is refused by the rule that was there (`request_id` and `source` are required), so only an object with no `cwd`, or an empty one, reaches the new reason. A `cwd` that is not text is refused as before.
- **On the second app, build of `c40fcb65fd`, by hand:** Home's box for the Chief of Staff opened the existing chat and the message was answered (a resume, not a create). Ctrl+N on Home opened a screen with no Workspace ("Session", the big word JOYBOT); a message sent there was refused, and the person read "Session unavailable. A new conversation needs a folder to work in. Start it from a Workspace, or open an Agent's own conversation."; the log has one `[socket-relay] refused session.create (a new conversation with no folder)`. Ctrl+Shift+Space and Ctrl+T did nothing on Home. Frank's chat ran a command. A new Session in "Bakery site" ran `mkdir relay-check-s4`. No other refusal in the log. Pictures: `s4-ctrln2.png`, `s4-frank.png`, `s4-ws.png` in the second app's shots.
- **Merged to `main`, 30 November** (fast-forward; the merged tree is the tested tree; VERSION stays 158: main's files only). Not reviewed by another model on its own: it goes with step 4's review.
- **Open:** the screen Ctrl+N opens is the engine's, with the engine's words, and ends in a refusal (known issues; question 16 for the Owner).

### Verification of step 4, part A (the orchestrator, 5 December 2026): fails by hand, sent back

- **On Windows, `dfa8e91260` and then `5ffed436ee` merged with `main` (tree `9e4c0c1be50`, VERSION 160):** electron step files 281 passed, 10 skipped; ui (`src/api src/plugins/joybot`) 2,498 passed; typecheck 0; eslint 0 on 8 files; the add-on's nine files 1,280 passed, 15 skipped; the engine untouched. Review 297 (another model): pass with should-fix; its fix read by me.
- **On the second app, the build of that tree: it does not work.** Con's and Junk's chats (each made in its own folder): the folder moved away, a message sent: "A conversation can only work in a Workspace's own folder…", the folder not made again. Frank's old home-folder chat: the folder was made again. Pictures `a-5.png`, `a-7.png` in the second app's shots. The folders put back by me.
- **Send-back 1 to the builder, 5 December**, with the steps, the sentences and the log line. Not merged. Steps 2 to 4 of the hand check not walked.
- **Send-back 1 answered (`586e192b22`), checked 5 December:** main had not handed the relay its `remade`; now it hands the folder checks over whole. Picked on `5ffed436ee` with no part B, on Windows: ui 2,498; typecheck 0; eslint 0; add-on 1,280; electron 281 passed, 1 failed (the new test). **By hand on the second app, it works:** Con's folder moved away, a message sent: the folder made again and the command ran in it; a junction planted at the place: the Agent's sentence, the target empty; a Workspace's folder swapped for an empty one: the Workspace's sentence, nothing made. Not walked: the `clarify` swap. The folders put back.
- **Send-back 2 answered (`489320d1cc`, the test only):** a race in the test. Found with it and true on part A alone: when an Agent's folder is gone before its chat is opened again, the resume is not recorded and a message passes unjudged, with nothing made. Open before part A too; closed by part B's slice 1. Not run by me yet.
- **Part A merged alone, 5 December 2026.** `5ffed436ee` merged with `main` (`b01c7b9f9dd`) plus the code of `586e192b22` and `489320d1cc` (three files in `apps/desktop/electron`), VERSION 160, no part B. My run on Windows: electron step files 282 passed, 10 skipped; ui (`src/api`, the plugin) 2,516 passed in 223 files; typecheck 0 (a first try died out of memory, the second alone gave 0); eslint 0 on 8 files; add-on files 1,280 passed, 15 skipped; the engine untouched; the diff read for keys, packages and skipped tests. By hand: the earlier entries above (Con, the junction, the swapped Workspace folder). Not walked: the `clarify` swap. Open on `main` until part B: known issues, "An Agent's folder gone before its chat is opened".
- **Part B (slices 1 to 5), 5 December 2026, the orchestrator.** Reviews by another model: 298 blocked on a yes named by its card (F1), with F2 and F3; fixed in `707ac4648c`; 299 passed the fix with S1 and S2, fixed in `c132b4f49c`. By hand on the second app, four walks: (1) no box for an Agent's own chat (the sidebar read a list that never holds it), fixed in `af534e6772`; (2) the box right, "New Session" refused: the engine will not rename a standing chat, rebuilt on the engine's archive (`1f1fa91a86`, ledger); (3) archived, but the window stayed on the old chat, fixed in `7ff97815b9`; (4) passes.
- **The last run, `7ff97815b9` merged with `main` (`0eafa3948fc`), VERSION 161, on Windows:** relay, door and work-folders 142 of 142, three runs; the other electron step files 211 passed, 10 skipped; ui (`src/api`, the plugin, the composer, `src/sdk`) 3,383 passed, 2 failed in `use-composer-submit.send-then-close.test.tsx`, which passes 7 of 7 alone (it times out under load on `main` too); typecheck 0; eslint 0 on 33 files; add-on (`test_standing_chat_replaced`, `test_api`, `test_agent_folders`) 162 passed, the whole add-on 1,281 on `707ac4648c`; the engine untouched; the diff read for keys, packages, skipped tests.
- **By hand on that build:** the Chief of Staff's old chat (started in the home folder): "Started in your home folder · read only" beside the name and the box of JF-32 (picture `275b-box.png` for Frank). "New Session": the window moves to a fresh chat, the ordinary message box, no note, no refusal in the log; `mkdir fresh-chat-stella` ran in `Agents\default`, as `mkdir fresh-chat-1` did in `Agents\frank` for Frank. The retired chat opened by its id shows the box and no message box; its "New Session" opens the Agent's new chat. A yes on the card in a conversation ("Run" on a recursive delete in a Session of "Bakery site", on `c132b4f49c`): granted, exit 0.
- **Not run by hand:** a yes naming another conversation's card (the relay's tests and both reviews' probes cover it); a Workspace Session started in the home folder (none in the test data); six Inbox yeses at once; the `clarify` swap. **Merged, 5 December 2026.**
