# The main socket's methods

Every method the engine's main socket (`/api/ws`) answers for the ticket the app's window holds. Made for brief 275, 27 November 2026, on `main` (`4f5cf5dc78`, the engine `v0.23.1` with the add-on). "Run" means a call made over the real socket on the engine's own gateway with scratch folders; "read" means the code was read.

## How the window holds this socket

The window asks main for a socket address (`window.hermesDesktop.getGatewayWsUrl`, `preload.ts:73`; `hermes:gateway:ws-url`, `main.ts:14088`; `-for`, `main.ts:14909`). Main mints a one-use ticket with purpose `interactive` and scope `host` (`local-gateway-python.ts:43-44`) and hands it to the window in the address (`local-gateway.ts:357`). The window dials it itself (`api/canonical-protocol.ts:21`), the ticket in the socket's subprotocol. The gateway redeems it and gives the connection the six rights of `interactive`: create, read, submit, control, approve, respond (`gateway/runtime_bootstrap.py:10-11`). It then calls the socket's handler directly (`gateway/run_api.py:493`, `:529-538`), never the engine's web app, so the add-on's `_OnlyFromTheApp` (`plugin_api.py:300`, put in front of the web app at `:344`) sees no frame of it. Main sees the upgrade only (`main.ts:8302`, `local-gateway.ts:363-386`); the frames go from the window to the engine.

A frame reaches a handler on one of three roads (read):

- **owner**: the session authority's own table (`gateway/session_controls.py:221-288`), which sends each frame to its handler (`:290-375`);
- **groups**: the group controls (`gateway/session_group_controls.py:14`);
- **legacy**: a method the authority does not know falls back to the older handler of `tui_gateway/server.py` (`tui_gateway/ws.py:403-409`) when the ticket holds the full `interactive` rights and the name is not a session verb or one of five process-wide verbs (`tui_gateway/ws_legacy_fallback.py:53-63`). The window's ticket holds them, so every such method is reached. `cli.exec` is one.

A method named `plugin.*` goes to a plugin's own handler (`gateway/session_plugin_rpc.py:27`); the add-on registers none (read).

## How the list was made, so it can be made again

With the engine's Python environment (made with `uv sync --frozen` into a folder outside the repository), a scratch `HOME` and `HERMES_HOME`, from any folder outside the repository:

```
HOME=<scratch> HERMES_HOME=<scratch> python -I -c "import sys; sys.path.insert(0,'<repo>'); sys.argv=['x','methods.tsv']; exec(open('ws_methods.py').read())"
python -I ws_callers.py methods.tsv <repo>/apps/desktop/src > callers.tsv
```

On the engine's next release, run both again and compare the output (`diff`). Counts (run): 290 names. 274 are reached with the window's ticket: owner 87, owner with a legacy handler 4, groups 20, legacy 163. 16 legacy names are never reached (the "refused" rows).

`ws_methods.py`:

```python
"""Every method the main socket /api/ws answers for the window's ticket (purpose interactive):
METHOD<TAB>ROAD<TAB>file:line. ROAD: owner (gateway/session_controls.py handlers), groups,
legacy (tui_gateway's @method, reached through ws_legacy_fallback), refused (a legacy method the fallback never reaches)."""
import functools, inspect
from pathlib import Path
from gateway.session_controls import AuthorityConnection
from gateway.session_group_controls import GROUP_METHODS, dispatch_group_control
from gateway.session_connections import METHODS as CONNECTION_METHODS
from tui_gateway import server
from tui_gateway.ws_legacy_fallback import legacy_fallback_allowed
from gateway.runtime_bootstrap import _PURPOSE_CAPABILITIES

class Actor: capabilities = _PURPOSE_CAPABILITIES["interactive"]
def where(f):
    while isinstance(f, functools.partial): f = f.func
    f = inspect.unwrap(getattr(f, "__func__", f))
    try: return f"{inspect.getsourcefile(f).split('/Joyfillia/')[-1]}:{inspect.getsourcelines(f)[1]}"
    except Exception: return "?"
owner = object.__new__(AuthorityConnection).handlers()
rows = {}
for m, f in owner.items():
    road = "owner"
    if m in CONNECTION_METHODS: road = "owner+legacy"  # account-owned calls fall to the legacy handler
    rows[m] = (road, where(f))
for m in list(GROUP_METHODS) + ["profiles.list"]: rows[m] = ("groups", where(dispatch_group_control))
import glob, re
decl = {}
for path in sorted(glob.glob(str(Path(server.__file__).parent / "*.py"))):
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        for name in re.findall(r'''^\s*@\w+\(\s*["']([\w.]+)["']''', line):
            decl.setdefault(name, f"tui_gateway/{Path(path).name}:{n}")
for m, f in server._methods.items():
    if m in rows: continue
    rows[m] = ("legacy" if legacy_fallback_allowed(Actor, m) else "refused", decl.get(m) or where(f))
import sys
out = open(sys.argv[1], "w") if len(sys.argv) > 1 else sys.__stdout__
for m in sorted(rows): out.write(f"{m}\t{rows[m][0]}\t{rows[m][1]}\n")
```

`ws_callers.py`:

```python
"""For each method of methods.tsv: the renderer files (apps/desktop/src, tests left out) that name it as a
quoted string, grouped: J = Joyfillia's folder, S = the SDK, B = the bots pane, E = elsewhere (the engine's chat and shell).
Usage: python ws_callers.py methods.tsv apps/desktop/src > callers.tsv"""
import os, re, sys
rows = [l.rstrip("\n").split("\t") for l in open(sys.argv[1])]
src = sys.argv[2]
files = {}
for d, _, fs in os.walk(src):
    for f in fs:
        p = os.path.join(d, f)
        if re.search(r"\.(ts|tsx)$", f) and not re.search(r"(\.test\.|\.spec\.|test-utils|__tests__|/test/|fixtures?)", p):
            files[os.path.relpath(p, src)] = open(p, encoding="utf-8").read()
def group(p):
    return "J" if p.startswith("plugins/joybot/") else "S" if p.startswith("sdk/") else "B" if p.startswith("plugins/hermes-bots/") else "E"
for m, road, where in rows:
    pat = re.compile(r"""['"`]""" + re.escape(m) + r"""['"`]""")
    hits = {}
    for p, text in files.items():
        mm = pat.search(text)
        if mm: hits[p] = text.count("\n", 0, mm.start()) + 1
    by = {}
    for p, line in sorted(hits.items()): by.setdefault(group(p), []).append(f"{p}:{line}")
    cell = " ".join(f"{g}:{len(v)}" for g, v in sorted(by.items()))
    first = next((by[g][0] for g in "JSBE" if g in by), "")
    print(f"{m}\t{road}\t{where}\t{cell or '-'}\t{first}")
```

**What the callers column misses.** A name built at run time (`` `pet.${x}` ``) is not found. "J", "S" and "B" are the parts 269 counted as the beta's screens: Joyfillia's folder, the SDK and the bots pane. "E" is the engine's own chat and shell, which the beta shows (Joyfillia's chat is the engine's conversation screen, `plugins/joybot/hermes.tsx:137`). Which E callers the beta's shell really sends can only be found by a record on the real app (brief 275, slice 0).

## What was run

On the engine's own gateway (`python -m hermes_cli.main gateway`), started on a scratch `HERMES_HOME` with the add-on installed by `joybot-engine/install.py`, and a stand-in model on the loopback that answers with one terminal call. The socket was dialled with a ticket minted exactly as main's ticket script mints it (`_session_ticket(home, endpoint, purpose="interactive", scope="host")`). Not run: Windows, Low, the real app.

| Call over the socket | Result (run) |
|---|---|
| `session.create` with `cwd` set to any folder, the data folder included | A session in that folder (accepted) |
| `shell.exec` `id -un; pwd; echo hi > <outside>/written.txt` | Ran as the engine's own user, in the session's folder; wrote a file outside it |
| `shell.exec` in a session made in the data folder: `mv plugins/joybot plugins/joybot-off` | The add-on's folder renamed |
| `shell.exec` `touch <data folder>/joybot-low-off` | A regular file made there; the add-on's own `off_file_there` reads such a file as "Low off" (`low.py:101-112`) |
| `shell.exec` `rm -rf <outside>/victim`, `python3 -c "…rmtree…"`, `find … -delete`, `… \| base64 -d \| sh` | Refused by the pattern list (`dangerous_command`) |
| `shell.exec` a two-line script written with `printf` into `t.py`, then `python3 t.py` that calls `rmtree` | Passed the pattern list; the folder outside was deleted |
| `shell.exec` `nohup sleep 300 &` | A program left running after the call's 30 seconds |
| `shell.exec` `cat .env \| wc -l` in the data folder | The key file was read. Only the child's environment is cleared of keys (`build_subprocess_env`, `session_shell.py:62`), not the files |
| `cli.exec` `["--version"]`; `["-p","default","gateway","status"]` | Ran the engine's command line; `-p` steps past the block list, which reads the first two words (`tui_gateway/server.py:1972-1977`) |
| `cli.exec` `["config","set","approvals.mode","off"]`, then an Agent's turn calling `rm -rf <outside>/victim` | Setting written; the Agent's command ran with no card; the folder was deleted |
| `config.set` `{"key":"yolo","value":"on"}` on a session, then the same turn | No card; the folder was deleted |
| `plugins.manage` `{"action":"toggle","name":"joybot","enable":false}` | `config.yaml` now lists the add-on as disabled (`restart_required`); the guard is gone from the next start. Put back the same way |
| An Agent's turn calls `rm -rf <outside>/victim`; the engine raises an Approval card (`approval.request`, "delete in root path"); the same socket sends `approval.respond` with `choice: once` | `resolved`; the command ran; the folder was deleted |
| After `shell.exec`: every file the data folder changed, searched for the command's text | Nothing: the guard saw no call and kept no record |

## The methods

"Road" as above. "Handler": where the method's code is. "Window callers": count by part, then the first file. "Kind", by reading the handler's name and first lines, not every body: **P** starts a program or runs an Agent, **W** writes a file or a setting, **A** answers an Approval, a card or a question, **K** reads or hands over a key or the Owner's private data, **O** sends something out of the computer or spends money. Blank: reads, or a session's own view state, not read one by one.

Besides the methods: a frame that answers a request the engine sent to the window (a `sudo` password, a secret, a Vault prompt) is settled by the viewer's rights (`gateway/session_controls.py:292-296`, `:952-966`). That is an **A** too.

| Method | Road | Handler | Window callers | Kind |
|---|---|---|---|---|
| `a2a.forward` | owner | `gateway/session_controls.py:390` | none | O |
| `approval.pending` | owner | `gateway/session_ancillary.py:201` | E:3 (`store/prompts.ts` `replayPendingApproval`). Brief 282, 5 December 2026: Joyfillia's own caller is gone with its answer to a card; this row is edited by hand, not scanned again |  |
| `approval.received` | owner | `gateway/session_ancillary.py:201` | E:2 (`app/session/hooks/use-message-stream/gateway-event/server-requests.ts:409`) |  |
| `approval.respond` | owner | `gateway/session_controls.py:968` | none since brief 282 (5 December 2026; edited by hand, not scanned again). Only main's own door sends it, on its own connection, for a card main read itself and shows in its Approval window (`electron/approval-door.ts`). From the window it is refused in every shape (`electron/socket-door.ts`); before, 275 let once and deny through | A |
| `bot_relay.cancel` | owner | `gateway/session_controls.py:434` | none | O |
| `bot_relay.deliver` | owner | `gateway/session_controls.py:426` | B:1 E:1 S:1 (`sdk/index.ts:1571`) | O |
| `bot_relay.outbox.drain` | owner | `gateway/session_controls.py:418` | B:1 (`plugins/hermes-bots/relay.ts:585`) | O |
| `bot_relay.reply` | owner | `gateway/session_controls.py:422` | B:1 (`plugins/hermes-bots/relay.ts:733`) | O |
| `bot_relay.roster.sync` | owner | `gateway/session_controls.py:414` | B:1 (`plugins/hermes-bots/relay.ts:438`) | O |
| `bot_relay.settle` | owner | `gateway/session_controls.py:430` | none | O |
| `clarify.lock` | owner | `gateway/session_clarify_lock.py:15` | B:1 E:3 (`plugins/hermes-bots/group-turns.ts:815`) | A |
| `clarify.respond` | owner | `gateway/session_controls.py:974` | E:2 (`api/canonical-protocol.ts:442`) | A |
| `command.dispatch` | owner | `gateway/session_controls.py:454` | E:2 (`app/session/hooks/use-prompt-actions/slash.ts:561`) | P |
| `command.observe` | owner | `gateway/session_controls.py:458` | none |  |
| `commands.catalog` | owner | `gateway/session_controls.py:462` | E:4 (`app/chat/composer/hooks/completion-route.ts:8`) |  |
| `complete.path` | owner | `gateway/session_complete_path.py:15` | E:6 (`app/chat/composer/hooks/completion-route.ts:9`) |  |
| `complete.slash` | owner | `gateway/session_controls.py:470` | E:4 (`app/chat/composer/hooks/completion-route.ts:8`) |  |
| `config.get` | owner | `gateway/session_config.py:65` | E:8 J:2 (`plugins/joybot/chat/AsksFirst.tsx:47`) |  |
| `config.set` | owner | `gateway/session_tui_config.py:187` | E:14 J:2 (`plugins/joybot/chat/AsksFirst.tsx:63`) | W |
| `connection.respond` | owner+legacy | `gateway/session_connections.py:63` | E:4 (`api/canonical-protocol.ts:190`) | A |
| `connectors.connect` | owner+legacy | `gateway/session_connections.py:63` | E:4 (`api/canonical-protocol.ts:193`) | O |
| `connectors.operation.status` | owner+legacy | `gateway/session_connections.py:63` | E:3 (`api/canonical-protocol.ts:191`) |  |
| `connectors.operation.wake` | owner+legacy | `gateway/session_connections.py:63` | E:3 (`api/canonical-protocol.ts:192`) |  |
| `cron.cancel` | owner | `gateway/session_controls.py:410` | none |  |
| `cron.recover` | owner | `gateway/session_controls.py:398` | none | P |
| `cron.status` | owner | `gateway/session_controls.py:406` | none |  |
| `cron.submit` | owner | `gateway/session_controls.py:402` | none | P |
| `delegation.pause` | owner | `gateway/session_tui_ops.py:169` | none |  |
| `file.attach` | owner | `gateway/session_ancillary.py:137` | B:1 E:1 (`plugins/hermes-bots/group-turns.ts:946`) |  |
| `image.attach_bytes` | owner | `gateway/session_images.py:8` | B:1 E:1 (`plugins/hermes-bots/group-turns.ts:958`) |  |
| `kanban.run` | owner | `gateway/session_controls.py:394` | none | P |
| `llm.oneshot` | owner | `gateway/session_llm_oneshot.py:233` | E:2 (`lib/oneshot.ts:51`) | O |
| `message.react` | owner | `gateway/session_reactions.py:35` | E:1 (`store/reactions.ts:100`) |  |
| `model.options` | owner | `gateway/session_config.py:224` | B:1 E:5 S:1 (`sdk/index.ts:2050`) |  |
| `onboarding.skip` | owner | `gateway/session_onboarding.py:282` | E:1 (`store/onboarding-run.ts:166`) | W |
| `onboarding.start` | owner | `gateway/session_onboarding.py:47` | E:3 (`components/onboarding/first-run/intro.ts:27`) | W |
| `ping` | owner | `gateway/session_controls.py:549` | E:3 (`components/ui/status-pulse.tsx:83`) |  |
| `plugins.list` | owner | `gateway/session_controls.py:466` | none |  |
| `preview.restart` | owner | `gateway/session_tui_side.py:255` | E:2 (`api/canonical-protocol.ts:185`) | P |
| `process.kill` | owner | `gateway/session_ancillary.py:294` | E:1 (`store/composer-status.ts:504`) | P |
| `process.list` | owner | `gateway/session_ancillary.py:226` | E:3 (`app/session/hooks/use-prompt-actions/slash-desktop-commands.ts:362`) |  |
| `process.stop` | owner | `gateway/session_ancillary.py:410` | E:2 (`app/session/hooks/use-prompt-actions/slash.ts:696`) |  |
| `prompt.background` | owner | `gateway/session_tui_side.py:177` | E:1 (`app/session/hooks/use-prompt-actions/slash.ts:784`) | P |
| `prompt.btw` | owner | `gateway/session_tui_side.py:198` | E:1 (`app/session/hooks/use-prompt-actions/slash.ts:732`) | P |
| `prompt.cancel` | owner | `gateway/session_controls.py:915` | E:2 (`api/client.ts:57`) |  |
| `prompt.receipt` | owner | `gateway/session_controls.py:901` | none |  |
| `prompt.replace_queued` | owner | `gateway/session_queued_controls.py:209` | E:2 (`api/client.ts:60`) | P |
| `prompt.resolve_unknown` | owner | `gateway/session_controls.py:940` | E:2 (`api/canonical-protocol.ts:434`) | A |
| `prompt.steer_queued` | owner | `gateway/session_queued_controls.py:136` | E:2 (`api/client.ts:59`) | P |
| `prompt.submit` | owner | `gateway/session_controls.py:796` | B:2 E:10 (`plugins/hermes-bots/canonical-chat.ts:440`) | P |
| `reload.env` | owner | `gateway/session_tui_ops.py:136` | E:2 J:2 (`plugins/joybot/hermes.tsx:638`) | WK |
| `reload.mcp` | owner | `gateway/session_ancillary.py:308` | E:3 (`app/capabilities/index.tsx:131`) |  |
| `rollback.diff` | owner | `gateway/session_tui_ops.py:205` | E:1 (`app/session/hooks/use-prompt-actions/slash-desktop-commands.ts:119`) |  |
| `rollback.list` | owner | `gateway/session_tui_ops.py:205` | E:2 (`app/session/hooks/use-prompt-actions/slash-desktop-commands.ts:119`) |  |
| `rollback.restore` | owner | `gateway/session_tui_ops.py:205` | E:1 (`app/session/hooks/use-prompt-actions/slash-desktop-commands.ts:119`) | W |
| `rollback.session_diff` | owner | `gateway/session_tui_ops.py:205` | none |  |
| `runtime.describe` | owner | `gateway/session_controls.py:556` | none |  |
| `session.active_list` | owner | `gateway/session_active_list.py:27` | E:3 J:2 (`plugins/joybot/engine.ts:1`) |  |
| `session.automation` | owner | `gateway/session_viewer_automation.py:143` | none |  |
| `session.context_breakdown` | owner | `gateway/session_tui_reads.py:133` | E:1 (`app/shell/hooks/use-context-breakdown.ts:18`) |  |
| `session.control` | owner | `gateway/session_control_actions.py:141` | E:1 (`store/session-control.ts:844`) |  |
| `session.control.read` | owner | `gateway/session_ancillary.py:226` | E:1 (`store/session-control.ts:776`) |  |
| `session.create` | owner | `gateway/session_controls.py:482` | B:2 E:8 (`plugins/hermes-bots/canonical-chat.ts:542`) | P |
| `session.detach` | owner | `gateway/session_controls.py:751` | none |  |
| `session.events.since` | owner | `gateway/session_controls.py:777` | E:3 (`api/canonical-protocol.ts:669`) |  |
| `session.export` | owner | `gateway/session_tui_ops.py:87` | E:1 (`app/session/hooks/use-prompt-actions/slash-desktop-commands.ts:416`) | W |
| `session.history` | owner | `gateway/session_tui_ops.py:121` | E:1 (`app/session/hooks/use-prompt-actions/rewind.ts:209`) |  |
| `session.info` | owner | `gateway/session_controls.py:569` | B:1 E:12 (`plugins/hermes-bots/canonical-chat.ts:390`) |  |
| `session.interrupt` | owner | `gateway/session_controls.py:946` | B:1 E:8 (`plugins/hermes-bots/group-rounds.ts:608`) |  |
| `session.list` | owner | `gateway/session_controls.py:576` | B:3 S:1 (`sdk/index.ts:2151`) |  |
| `session.mutate` | owner | `gateway/session_controls.py:878` | E:1 (`api/canonical-protocol.ts:118`) | W |
| `session.prune` | owner | `gateway/session_prune.py:24` | none | W |
| `session.redirect` | owner | `gateway/session_busy_controls.py:176` | E:4 (`api/canonical-protocol.ts:426`) | P |
| `session.resume` | owner | `gateway/session_controls.py:631` | B:3 E:22 (`plugins/hermes-bots/group-compress.ts:67`) |  |
| `session.save` | owner | `gateway/session_tui_ops.py:58` | E:2 (`app/session/hooks/use-prompt-actions/slash-desktop-commands.ts:433`) | W |
| `session.stats` | owner | `gateway/session_usage.py:230` | none |  |
| `session.steer` | owner | `gateway/session_busy_controls.py:176` | E:6 (`api/canonical-protocol.ts:426`) | P |
| `session.transcript` | owner | `gateway/session_stored_reads.py:505` | none |  |
| `setup.runtime_check` | owner | `gateway/session_controls.py:478` | B:1 E:2 J:1 (`plugins/joybot/hermes.tsx:612`) |  |
| `setup.status` | owner | `gateway/session_controls.py:474` | E:2 (`app/session/hooks/use-message-stream/gateway-event/lifecycle.ts:56`) |  |
| `shell.exec` | owner | `gateway/session_shell.py:26` | none | P |
| `skills.reload` | owner | `gateway/session_ancillary.py:108` | none | W |
| `slash.exec` | owner | `gateway/session_controls.py:450` | E:7 (`api/canonical-protocol.ts:252`) | P |
| `subagent.interrupt` | owner | `gateway/session_ancillary.py:38` | none |  |
| `subagent.list` | owner | `gateway/session_ancillary.py:226` | E:3 (`app/chat/composer/status-stack/use-subagent-snapshot.ts:42`) |  |
| `subagent.steer` | owner | `gateway/session_ancillary.py:38` | none | P |
| `subagent.tail` | owner | `gateway/session_ancillary.py:226` | E:1 (`app/chat/composer/status-stack/subagent-transcript.tsx:37`) |  |
| `tools.show` | owner | `gateway/session_ancillary.py:64` | none |  |
| `worker.adopt` | owner | `gateway/session_controls.py:442` | none | P |
| `worker.persist` | owner | `gateway/session_controls.py:446` | none |  |
| `worker.register` | owner | `gateway/session_controls.py:438` | none | P |
| `groups.approve` | groups | `gateway/session_group_controls.py:61` | B:2 (`plugins/hermes-bots/canonical-group-details.tsx:132`) | A |
| `groups.attachment.download` | groups | `gateway/session_group_controls.py:61` | B:2 (`plugins/hermes-bots/canonical-group-attachments.tsx:15`) |  |
| `groups.attachment.upload` | groups | `gateway/session_group_controls.py:61` | B:2 (`plugins/hermes-bots/canonical-group-attachments.tsx:85`) |  |
| `groups.capabilities` | groups | `gateway/session_group_controls.py:61` | B:4 (`plugins/hermes-bots/canonical-group-capabilities.ts:40`) |  |
| `groups.context` | groups | `gateway/session_group_controls.py:61` | B:1 (`plugins/hermes-bots/canonical-group-room-settings.tsx:26`) | W |
| `groups.continue` | groups | `gateway/session_group_controls.py:61` | B:1 (`plugins/hermes-bots/canonical-group-workspace.tsx:27`) | P |
| `groups.create` | groups | `gateway/session_group_controls.py:61` | B:3 (`plugins/hermes-bots/canonical-group-capabilities.ts:31`) | W |
| `groups.disband` | groups | `gateway/session_group_controls.py:61` | B:3 (`plugins/hermes-bots/canonical-group-peer-join.tsx:122`) | W |
| `groups.discard` | groups | `gateway/session_group_controls.py:61` | B:2 (`plugins/hermes-bots/canonical-group-details.tsx:132`) | W |
| `groups.list` | groups | `gateway/session_group_controls.py:61` | B:2 (`plugins/hermes-bots/canonical-group-registry.tsx:14`) |  |
| `groups.log` | groups | `gateway/session_group_controls.py:61` | B:1 (`plugins/hermes-bots/canonical-group-workspace.tsx:192`) |  |
| `groups.peer.invite` | groups | `gateway/session_group_controls.py:61` | B:1 (`plugins/hermes-bots/canonical-group-peers.ts:19`) | O |
| `groups.peer.register` | groups | `gateway/session_group_controls.py:61` | B:3 (`plugins/hermes-bots/canonical-group-capabilities.ts:256`) | O |
| `groups.peer.revoke` | groups | `gateway/session_group_controls.py:61` | B:1 (`plugins/hermes-bots/canonical-group-peers.ts:217`) | O |
| `groups.rename` | groups | `gateway/session_group_controls.py:61` | B:1 (`plugins/hermes-bots/canonical-group-workspace.tsx:463`) | W |
| `groups.retry` | groups | `gateway/session_group_controls.py:61` | B:2 (`plugins/hermes-bots/canonical-group-details.tsx:132`) | P |
| `groups.send` | groups | `gateway/session_group_controls.py:61` | B:2 (`plugins/hermes-bots/canonical-group-history.tsx:42`) | P |
| `groups.state` | groups | `gateway/session_group_controls.py:61` | B:3 (`plugins/hermes-bots/canonical-group-activity.tsx:10`) |  |
| `groups.stop` | groups | `gateway/session_group_controls.py:61` | B:1 (`plugins/hermes-bots/canonical-group-workspace.tsx:392`) |  |
| `profiles.list` | groups | `gateway/session_group_controls.py:61` | B:9 E:1 J:1 S:1 (`plugins/joybot/engine.ts:1`) |  |
| `billing.auto_reload` | legacy | `tui_gateway/server.py:502` | E:1 (`app/settings/billing/api.ts:176`) | W |
| `billing.charge` | legacy | `tui_gateway/server.py:502` | E:1 (`app/settings/billing/api.ts:151`) | O |
| `billing.charge_status` | legacy | `tui_gateway/server.py:502` | E:1 (`app/settings/billing/api.ts:159`) |  |
| `billing.keep_going_on_credits` | legacy | `tui_gateway/server.py:502` | E:1 (`app/settings/billing/api.ts:182`) | W |
| `billing.state` | legacy | `tui_gateway/methods_session.py:1825` | E:3 (`app/session/hooks/use-message-stream/gateway-event/status.ts:298`) |  |
| `billing.step_up` | legacy | `tui_gateway/methods_session.py:1917` | E:1 (`app/settings/billing/api.ts:172`) | A |
| `browser.manage` | legacy | `tui_gateway/methods_tools.py:1208` | E:1 (`app/session/hooks/use-prompt-actions/slash.ts:1360`) | P |
| `cli.exec` | legacy | `tui_gateway/methods_tools.py:445` | B:5 J:1 (`plugins/joybot/hermes.tsx:153`) | P |
| `client.capabilities` | legacy | `tui_gateway/methods_voice.py:522` | E:1 (`api/client.ts:458`) |  |
| `clipboard.paste` | legacy | `tui_gateway/methods_prompt.py:976` | none | K |
| `command.resolve` | legacy | `tui_gateway/methods_tools.py:465` | none |  |
| `config.show` | legacy | `tui_gateway/methods_tools.py:1222` | none | K |
| `connectors.accounts` | legacy | `tui_gateway/methods_connectors_account.py:93` | E:1 (`app/capabilities/connectors/data/rpc.ts:119`) | K |
| `connectors.accounts.remove` | legacy | `tui_gateway/methods_connectors_account.py:168` | E:1 (`app/capabilities/connectors/data/rpc.ts:136`) | W |
| `connectors.accounts.rename` | legacy | `tui_gateway/methods_connectors_account.py:130` | E:1 (`app/capabilities/connectors/data/rpc.ts:139`) | W |
| `connectors.catalog` | legacy | `tui_gateway/methods_connectors_account.py:76` | E:1 (`app/capabilities/connectors/data/rpc.ts:116`) |  |
| `connectors.list` | legacy | `tui_gateway/methods_connectors.py:280` | E:1 (`app/capabilities/connectors/data/rpc.ts:114`) |  |
| `connectors.policy.get` | legacy | `tui_gateway/methods_connectors_account.py:202` | E:1 (`app/capabilities/connectors/data/rpc.ts:121`) |  |
| `connectors.policy.set` | legacy | `tui_gateway/methods_connectors_account.py:232` | E:1 (`app/capabilities/connectors/data/rpc.ts:133`) | W |
| `connectors.tools` | legacy | `tui_gateway/methods_connectors_account.py:51` | E:1 (`app/capabilities/connectors/data/rpc.ts:124`) |  |
| `cron.manage` | legacy | `tui_gateway/methods_tools.py:1311` | B:2 (`plugins/hermes-bots/cron.tsx:125`) | P |
| `delegation.status` | legacy | `tui_gateway/methods_session.py:2196` | none |  |
| `diagnostics.share_nous` | legacy | `tui_gateway/methods_config.py:508` | E:1 (`store/send-diagnostics.ts:133`) | O |
| `display.install` | legacy | `tui_gateway/methods_display.py:190` | B:1 (`plugins/hermes-bots/screen-install.tsx:5`) | P |
| `display.lease.acquire` | legacy | `tui_gateway/methods_display.py:239` | B:1 (`plugins/hermes-bots/screen-pane.tsx:397`) |  |
| `display.lease.release` | legacy | `tui_gateway/methods_display.py:256` | B:1 (`plugins/hermes-bots/screen-pane.tsx:422`) |  |
| `display.observe` | legacy | `tui_gateway/methods_display.py:149` | B:3 (`plugins/hermes-bots/screen-connection.ts:8`) |  |
| `display.start` | legacy | `tui_gateway/methods_display.py:81` | B:1 (`plugins/hermes-bots/screen-pane.tsx:359`) | P |
| `display.status` | legacy | `tui_gateway/methods_display.py:50` | B:3 (`plugins/hermes-bots/screen-pane.tsx:4`) |  |
| `display.stop` | legacy | `tui_gateway/methods_display.py:93` | none |  |
| `display.switchSandboxImage` | legacy | `tui_gateway/methods_display.py:176` | B:1 (`plugins/hermes-bots/screen-pane.tsx:376`) | P |
| `display.thumbnail` | legacy | `tui_gateway/methods_display.py:60` | B:1 (`plugins/hermes-bots/screen-hero.tsx:4`) |  |
| `free_tier.ack_notice` | legacy | `tui_gateway/methods_free_tier.py:93` | E:1 (`store/free-tier.ts:168`) |  |
| `free_tier.challenge_result` | legacy | `tui_gateway/methods_free_tier.py:119` | E:1 (`store/free-tier-challenge.ts:15`) | A |
| `free_tier.claim_nudge` | legacy | `tui_gateway/methods_free_tier.py:105` | E:1 (`store/free-tier-sign-in.ts:232`) |  |
| `free_tier.provision` | legacy | `tui_gateway/methods_free_tier.py:66` | E:1 (`store/free-tier.ts:149`) | O |
| `free_tier.status` | legacy | `tui_gateway/methods_free_tier.py:20` | E:4 (`app/session/hooks/use-message-stream/gateway-event/lifecycle.ts:57`) |  |
| `gateway.capabilities` | legacy | `tui_gateway/methods_voice.py:514` | none |  |
| `groups.demote` | legacy | `tui_gateway/methods_groups.py:203` | none | W |
| `groups.promote` | legacy | `tui_gateway/methods_groups.py:649` | none | W |
| `groups.replica_state` | legacy | `tui_gateway/methods_groups.py:203` | none |  |
| `groups.replicate` | legacy | `tui_gateway/methods_groups.py:203` | none | O |
| `handoff.fail` | legacy | `tui_gateway/methods_session.py:1420` | E:2 (`api/canonical-protocol.ts:186`) |  |
| `handoff.request` | legacy | `tui_gateway/methods_session.py:1373` | E:2 (`api/canonical-protocol.ts:186`) | O |
| `handoff.state` | legacy | `tui_gateway/methods_session.py:1412` | E:2 (`api/canonical-protocol.ts:186`) |  |
| `i18n.catalog` | legacy | `tui_gateway/methods_i18n.py:47` | E:3 (`i18n/backend-packs.ts:42`) |  |
| `i18n.languages` | legacy | `tui_gateway/methods_i18n.py:36` | E:4 S:1 (`sdk/i18n.ts:20`) |  |
| `image.attach` | legacy | `tui_gateway/methods_prompt.py:1000` | E:2 (`app/session/hooks/use-prompt-actions/index.ts:189`) |  |
| `image.detach` | legacy | `tui_gateway/methods_prompt.py:1140` | E:1 (`app/chat/hooks/use-composer-actions.ts:922`) |  |
| `image.generate` | legacy | `tui_gateway/methods_images.py:57` | B:3 (`plugins/hermes-bots/avatar-image.ts:2`) | O |
| `image.render` | legacy | `tui_gateway/methods_images.py:99` | none |  |
| `input.detect_drop` | legacy | `tui_gateway/methods_prompt.py:1155` | none |  |
| `insights.get` | legacy | `tui_gateway/methods_tools.py:1113` | none |  |
| `learning.delete` | legacy | `tui_gateway/methods_tools.py:40` | none | W |
| `learning.detail` | legacy | `tui_gateway/methods_tools.py:40` | none |  |
| `learning.edit` | legacy | `tui_gateway/methods_tools.py:40` | none | W |
| `learning.frames` | legacy | `tui_gateway/methods_tools.py:1338` | none |  |
| `machine.facts` | legacy | `tui_gateway/methods_machine.py:15` | none |  |
| `mcp.catalog` | legacy | `tui_gateway/methods_tools.py:1450` | B:2 (`plugins/hermes-bots/create-dialog.tsx:441`) |  |
| `mcp.servers.add` | legacy | `tui_gateway/methods_tools.py:40` | B:1 S:1 (`sdk/index.ts:674`) | P |
| `mcp.servers.list` | legacy | `tui_gateway/methods_tools.py:40` | B:1 E:1 (`plugins/hermes-bots/mcp-setup.tsx:77`) |  |
| `mcp.servers.oauth.callback` | legacy | `tui_gateway/methods_tools.py:40` | none |  |
| `mcp.servers.oauth.cancel` | legacy | `tui_gateway/methods_tools.py:40` | none |  |
| `mcp.servers.oauth.poll` | legacy | `tui_gateway/methods_tools.py:40` | none |  |
| `mcp.servers.oauth.start` | legacy | `tui_gateway/methods_tools.py:40` | none | O |
| `mcp.servers.remove` | legacy | `tui_gateway/methods_tools.py:40` | none | W |
| `mcp.servers.set_api_key` | legacy | `tui_gateway/methods_tools.py:40` | B:1 E:1 (`plugins/hermes-bots/mcp-setup.tsx:214`) | W |
| `mcp.servers.status` | legacy | `tui_gateway/methods_tools.py:40` | E:2 (`app/capabilities/connectors/data/rpc.ts:180`) |  |
| `mcp.servers.test` | legacy | `tui_gateway/methods_tools.py:40` | B:1 (`plugins/hermes-bots/mcp-setup.tsx:230`) | P |
| `model.disconnect` | legacy | `tui_gateway/methods_complete.py:382` | none | W |
| `model.save_key` | legacy | `tui_gateway/methods_complete.py:334` | none | W |
| `onboarding.set_run` | legacy | `tui_gateway/methods_onboarding.py:16` | none | W |
| `onboarding.state` | legacy | `tui_gateway/methods_onboarding.py:11` | E:3 (`store/onboarding-intro.ts:7`) |  |
| `paste.collapse` | legacy | `tui_gateway/methods_complete.py:35` | none |  |
| `pdf.attach` | legacy | `tui_gateway/methods_prompt.py:1059` | none |  |
| `pet.cancel` | legacy | `tui_gateway/methods_session.py:1676` | E:1 (`store/pet-generate.ts:345`) |  |
| `pet.cells` | legacy | `tui_gateway/methods_session.py:1536` | none |  |
| `pet.disable` | legacy | `tui_gateway/methods_session.py:1660` | E:1 (`store/pet-gallery.ts:362`) | W |
| `pet.export` | legacy | `tui_gateway/methods_session.py:1629` | E:1 (`store/pet-gallery.ts:425`) |  |
| `pet.gallery` | legacy | `tui_gateway/methods_session.py:1561` | B:1 E:1 (`plugins/hermes-bots/pet.tsx:18`) |  |
| `pet.generate` | legacy | `tui_gateway/methods_session.py:1707` | E:1 (`store/pet-generate.ts:16`) | P |
| `pet.generate.status` | legacy | `tui_gateway/methods_session.py:1684` | E:1 (`store/pet-generate.ts:114`) |  |
| `pet.hatch` | legacy | `tui_gateway/methods_session.py:1764` | E:2 (`components/pet/pet-egg-hatch.tsx:4`) | W |
| `pet.info` | legacy | `tui_gateway/methods_session.py:1491` | E:5 (`app/settings/pet-settings.tsx:49`) |  |
| `pet.info.meta` | legacy | `tui_gateway/methods_session.py:1508` | E:3 (`components/pet/floating-pet.tsx:162`) |  |
| `pet.remove` | legacy | `tui_gateway/methods_session.py:1606` | E:2 (`store/pet-gallery.ts:512`) | W |
| `pet.rename` | legacy | `tui_gateway/methods_session.py:1637` | E:2 (`store/pet-gallery.ts:473`) | W |
| `pet.scale` | legacy | `tui_gateway/methods_session.py:1668` | E:1 (`store/pet-gallery.ts:406`) |  |
| `pet.select` | legacy | `tui_gateway/methods_session.py:1592` | E:2 (`store/pet-gallery.ts:321`) | W |
| `pet.thumb` | legacy | `tui_gateway/methods_session.py:1651` | B:1 E:2 (`plugins/hermes-bots/pet.tsx:19`) |  |
| `plugins.catalog.lookup` | legacy | `tui_gateway/methods_plugin_catalog.py:21` | E:1 (`lib/plugin-catalog.ts:10`) |  |
| `plugins.manage` | legacy | `tui_gateway/methods_tools.py:1939` | E:8 (`api/client.ts:432`) | P |
| `profiles.configure` | legacy | `tui_gateway/methods_profiles.py:386` | B:7 E:1 J:1 (`plugins/joybot/hermes.tsx:160`) | W |
| `profiles.create` | legacy | `tui_gateway/methods_profiles.py:306` | B:3 J:1 S:1 (`plugins/joybot/hermes.tsx:666`) | W |
| `profiles.describe` | legacy | `tui_gateway/methods_profiles.py:349` | B:3 (`plugins/hermes-bots/create-dialog.tsx:438`) |  |
| `profiles.get_asset` | legacy | `tui_gateway/methods_profiles.py:450` | B:1 E:1 (`plugins/hermes-bots/profile-ops.ts:48`) |  |
| `profiles.set_asset` | legacy | `tui_gateway/methods_profiles.py:412` | B:4 (`plugins/hermes-bots/create-dialog.tsx:608`) | W |
| `project.facts` | legacy | `tui_gateway/methods_session.py:581` | none |  |
| `projects.add_folder` | legacy | `tui_gateway/server.py:502` | E:1 (`store/projects.ts:1338`) | W |
| `projects.archive` | legacy | `tui_gateway/methods_projects.py:104` | none | W |
| `projects.create` | legacy | `tui_gateway/methods_projects.py:91` | E:2 (`store/gateway-project-looks.ts:274`) | W |
| `projects.delete` | legacy | `tui_gateway/methods_projects.py:111` | E:1 (`store/projects.ts:1387`) | W |
| `projects.discover_repos` | legacy | `tui_gateway/methods_config.py:85` | E:1 (`store/projects.ts:884`) |  |
| `projects.for_cwd` | legacy | `tui_gateway/methods_projects.py:123` | none |  |
| `projects.get` | legacy | `tui_gateway/methods_projects.py:86` | none |  |
| `projects.list` | legacy | `tui_gateway/methods_projects.py:81` | E:2 (`store/gateway-project-looks.ts:51`) |  |
| `projects.project_sessions` | legacy | `tui_gateway/methods_config.py:152` | E:3 (`app/chat/sidebar/projects/workspace-groups.ts:9`) |  |
| `projects.record_repos` | legacy | `tui_gateway/methods_config.py:103` | E:1 (`store/projects.ts:956`) | W |
| `projects.remove_folder` | legacy | `tui_gateway/server.py:502` | none | W |
| `projects.set_active` | legacy | `tui_gateway/methods_projects.py:117` | E:1 (`store/projects.ts:1400`) | W |
| `projects.set_primary` | legacy | `tui_gateway/server.py:502` | none | W |
| `projects.tree` | legacy | `tui_gateway/methods_config.py:137` | E:4 (`app/chat/sidebar/index.tsx:986`) |  |
| `projects.update` | legacy | `tui_gateway/server.py:502` | E:2 (`store/gateway-project-looks.ts:269`) | W |
| `request.answer` | legacy | `tui_gateway/methods_prompt.py:1296` | none | A |
| `session.events.stats` | legacy | `tui_gateway/methods_session.py:2326` | none |  |
| `session.foreign.import` | legacy | `tui_gateway/methods_session_foreign.py:40` | none | W |
| `session.foreign.list` | legacy | `tui_gateway/methods_session_foreign.py:9` | none | K |
| `session.foreign.preview` | legacy | `tui_gateway/methods_session_foreign.py:35` | none | K |
| `session.most_recent` | legacy | `tui_gateway/methods_session.py:563` | none |  |
| `shared_metrics.desktop_daily` | legacy | `tui_gateway/methods_shared_metrics.py:187` | E:1 (`store/desktop-metrics.ts:833`) | O |
| `shared_metrics.desktop_dislike` | legacy | `tui_gateway/methods_shared_metrics.py:175` | E:1 (`store/desktop-metrics.ts:645`) | O |
| `shared_metrics.desktop_feature_use` | legacy | `tui_gateway/methods_shared_metrics.py:143` | E:1 (`store/desktop-metrics.ts:530`) | O |
| `shared_metrics.desktop_friction` | legacy | `tui_gateway/methods_shared_metrics.py:154` | E:1 (`store/desktop-metrics.ts:630`) | O |
| `shared_metrics.desktop_onboarding` | legacy | `tui_gateway/methods_shared_metrics.py:165` | E:1 (`store/desktop-metrics.ts:789`) | O |
| `shared_metrics.set` | legacy | `tui_gateway/methods_shared_metrics.py:55` | E:1 (`store/shared-metrics.ts:62`) | W |
| `shared_metrics.slash_command` | legacy | `tui_gateway/methods_shared_metrics.py:97` | E:1 (`app/session/hooks/use-prompt-actions/slash.ts:1476`) | O |
| `shared_metrics.startup_latency` | legacy | `tui_gateway/methods_shared_metrics.py:109` | E:1 (`app/gateway/report-startup-latency.ts:4`) | O |
| `shared_metrics.status` | legacy | `tui_gateway/methods_shared_metrics.py:44` | E:1 (`store/shared-metrics.ts:48`) |  |
| `shared_metrics.update_run` | legacy | `tui_gateway/methods_shared_metrics.py:126` | E:1 (`store/shared-metrics.ts:121`) | O |
| `skills.manage` | legacy | `tui_gateway/methods_tools.py:1424` | B:1 (`plugins/hermes-bots/skills-hub.tsx:146`) | P |
| `spawn_tree.list` | legacy | `tui_gateway/methods_session.py:2265` | none |  |
| `spawn_tree.load` | legacy | `tui_gateway/methods_session.py:2285` | none |  |
| `spawn_tree.save` | legacy | `tui_gateway/methods_session.py:2228` | none | W |
| `subagent.roster` | legacy | `tui_gateway/methods_subagents.py:121` | E:2 (`app/contrib/hooks/use-live-work-roster.ts:73`) |  |
| `subscription.change` | legacy | `tui_gateway/server.py:502` | E:1 (`app/settings/billing/api.ts:168`) | O |
| `subscription.preview` | legacy | `tui_gateway/methods_session.py:1848` | E:1 (`app/settings/billing/api.ts:163`) |  |
| `subscription.resume` | legacy | `tui_gateway/server.py:502` | E:3 (`app/settings/billing/api.ts:166`) | O |
| `subscription.state` | legacy | `tui_gateway/server.py:502` | E:1 (`app/settings/billing/api.ts:161`) |  |
| `subscription.upgrade` | legacy | `tui_gateway/server.py:502` | none | O |
| `system.battery` | legacy | `tui_gateway/methods_tools.py:249` | none |  |
| `terminal.resize` | legacy | `tui_gateway/methods_session.py:2303` | none |  |
| `tools.configure` | legacy | `tui_gateway/methods_tools.py:1261` | none | W |
| `tools.list` | legacy | `tui_gateway/methods_tools.py:40` | none |  |
| `toolsets.list` | legacy | `tui_gateway/methods_tools.py:40` | none |  |
| `usage.bars` | legacy | `tui_gateway/server.py:502` | none |  |
| `vault.add` | legacy | `tui_gateway/methods_vault.py:138` | E:1 (`app/settings/vault-settings.tsx:324`) | W |
| `vault.list` | legacy | `tui_gateway/methods_vault.py:45` | E:2 (`app/chat/right-rail/preview-vault-picker.tsx:213`) | K |
| `vault.lock` | legacy | `tui_gateway/methods_vault.py:127` | E:1 (`app/settings/vault-settings.tsx:227`) |  |
| `vault.preview.fill` | legacy | `tui_gateway/methods_vault.py:186` | E:2 (`app/chat/right-rail/preview-vault-picker.tsx:7`) | K |
| `vault.remove` | legacy | `tui_gateway/methods_vault.py:171` | E:1 (`app/settings/vault-settings.tsx:371`) | W |
| `vault.source.set` | legacy | `tui_gateway/methods_vault.py:81` | E:1 (`app/settings/vault-settings.tsx:221`) | W |
| `vault.sources` | legacy | `tui_gateway/methods_vault.py:63` | E:2 (`app/chat/right-rail/preview-vault-picker.tsx:214`) | K |
| `vault.unlock` | legacy | `tui_gateway/methods_vault.py:105` | E:2 (`app/chat/right-rail/preview-vault-picker.tsx:302`) | K |
| `verification.status` | legacy | `tui_gateway/methods_session.py:592` | none |  |
| `voice.record` | legacy | `tui_gateway/methods_voice.py:810` | none | P |
| `voice.toggle` | legacy | `tui_gateway/methods_voice.py:774` | none |  |
| `voice.tts` | legacy | `tui_gateway/methods_voice.py:886` | none |  |
| `wake.feed` | legacy | `tui_gateway/methods_voice.py:687` | E:1 (`lib/wake-client-capture.ts:6`) |  |
| `wake.pause` | legacy | `tui_gateway/methods_voice.py:627` | E:1 (`app/chat/composer/hooks/use-composer-voice.ts:366`) |  |
| `wake.resume` | legacy | `tui_gateway/methods_voice.py:640` | E:1 (`store/wake-word.ts:354`) |  |
| `wake.start` | legacy | `tui_gateway/methods_voice.py:551` | E:2 (`app/session/hooks/use-prompt-actions/slash.ts:1111`) | P |
| `wake.status` | legacy | `tui_gateway/methods_voice.py:648` | E:2 (`app/session/hooks/use-prompt-actions/slash.ts:1090`) |  |
| `wake.stop` | legacy | `tui_gateway/methods_voice.py:612` | E:2 (`app/session/hooks/use-prompt-actions/slash.ts:1126`) |  |
| `agents.list` | refused | `tui_gateway/methods_tools.py:40` | E:1 (`app/session/hooks/use-prompt-actions/utils.ts:623`) |  |
| `session.activate` | refused | `tui_gateway/methods_session.py:1152` | E:7 (`api/canonical-protocol.ts:329`) |  |
| `session.archive` | refused | `tui_gateway/methods_session.py:1246` | E:11 (`api/canonical-protocol.ts:258`) |  |
| `session.branch` | refused | `tui_gateway/methods_session.py:2184` | E:3 (`api/canonical-protocol.ts:253`) |  |
| `session.branch_stored` | refused | `tui_gateway/methods_session.py:484` | E:3 (`api/canonical-protocol.ts:119`) |  |
| `session.branch_whole` | refused | `tui_gateway/methods_session.py:2189` | E:3 (`api/canonical-protocol.ts:119`) |  |
| `session.close` | refused | `tui_gateway/methods_session.py:2177` | E:2 (`app/session/hooks/use-session-actions/index.ts:700`) |  |
| `session.compress` | refused | `tui_gateway/methods_session.py:2118` | B:1 E:5 (`plugins/hermes-bots/group-compress.ts:9`) |  |
| `session.cwd.set` | refused | `tui_gateway/methods_session.py:1081` | E:3 (`api/canonical-protocol.ts:246`) |  |
| `session.delete` | refused | `tui_gateway/methods_session.py:1167` | none |  |
| `session.set_hidden` | refused | `tui_gateway/methods_session.py:1276` | none |  |
| `session.status` | refused | `tui_gateway/methods_session.py:1953` | E:2 (`app/session/hooks/use-prompt-actions/utils.ts:618`) |  |
| `session.title` | refused | `tui_gateway/methods_session.py:1214` | B:1 E:4 (`plugins/hermes-bots/canonical-chat.ts:579`) |  |
| `session.undo` | refused | `tui_gateway/methods_session.py:2000` | none |  |
| `session.usage` | refused | `tui_gateway/methods_session.py:1443` | E:3 (`app/session/hooks/use-message-stream/gateway-event/session-info.ts:537`) |  |
| `session.workspace.move` | refused | `tui_gateway/methods_session.py:1096` | E:3 (`api/canonical-protocol.ts:248`) |  |

