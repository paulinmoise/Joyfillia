"""The doors of Connected apps (stage 5, phase 4): list, add (by its address too), save, remove, pause in a
conversation, and what was done. Phase 10b adds three for the page: the engine's catalogue as the page may draw
it, what an app offers now in one Agent's settings, and whether each Agent allowed is signed in.

`plugin_api.py` loads this file through the add-on's package and includes its router with one line
(`make_router`), handing over the store for one call and the refusals turned into answers. The router is
included in the plugin's own, so every door refuses a caller below Medium (`_from_the_app`). The rules are
`apps.py`'s: the address is checked there, the entry name is chosen there, and nothing here decides what an
Agent may do. Only the Owner's app reaches these doors: no tool of an Agent does. Text that comes from outside
(an app's name, description and actions) leaves through `plugin_door.visible`, the add-on's one function that
writes a hidden character by its code; nothing here hands on a token, a header or an error's own words.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query, Request

from ..apps import MAIL, entry_kind as apps_entry, App, Apps, EngineTool, Refused, address_problem, held_off, reads, spends
from ..apps_found import SwitchedOff, look
from ..plugin_door import visible

_ADDED = {"kind", "name", "address", "agents"}
_SAVED = {"name", "level", "ask_changes", "agents", "actions"}


NOT_REACHED = "Joyfillia could not reach this app just now. Check that this Agent is signed in, then try again."
NOT_ALLOWED = "This Agent may not use this app. Tick it under Who may use it first."
ANOTHER_ADDRESS = ("This Agent's settings hold another address for this app than the one Joyfillia added, so nothing "
                   "was connected. Remove the app and add it again.")
NO_ADDRESS = "This app runs inside Joyfillia and has nothing to connect to."
NOT_WRITTEN = "Joyfillia could not write this app into the Agent's settings. Nothing of it was left there."
ALREADY_THERE = "This Agent's settings already hold another connection under this app's name, so nothing was changed."


class NotTheAddress(Exception):
    """The Agent's settings hold another address for the app than the one the add-on stored."""


class AlreadyThere(Exception):
    """The Agent's settings hold another connection under the app's entry name."""
_MOST_OFFERED = 1000
_MOST_DESCRIBED = 300


def _spends(tool: str, read_only: bool) -> bool:
    return spends(EngineTool("", None, tool, read_only))


def _shown(app: App, paused: list[str] | None = None, signed_in: dict | None = None) -> dict:
    return {
        "entry": app.entry, "kind": app.kind, "name": app.name, "address": app.address, "level": app.level,
        "ask_changes": app.ask_changes, "agents": list(app.agents),
        "actions": [
            {"tool": one.tool, "read_only": one.read_only, "reads": one.reads, "on": one.on, "asks": one.asks}
            for one in app.actions.values()
        ],
        "added_at": app.added_at, "saved_at": app.saved_at, **({} if paused is None else {"paused_in": paused}),
        # Phase 10b: the saved actions that spend (never quiet: "asks" stays on them), and each as it may be drawn.
        "spends": [one.tool for one in app.actions.values() if _spends(one.tool, one.read_only)],
        "shown": {one.tool: visible(one.tool) for one in app.actions.values()},
        **({} if signed_in is None else {"signed_in": signed_in}),
    }


# ── what the page reads from the engine (phase 10b) ──────────────────────────


def _catalog() -> list[dict]:
    """The engine's catalogue (what its `/api/mcp/catalog` lists), as raw fields: name, description, the transport's
    address and the kind of sign-in."""
    from hermes_cli import mcp_catalog

    return [{"name": one.name, "description": one.description, "address": one.transport.url,
             "transport": one.transport.type, "auth": getattr(one.auth, "type", "none")}
            for one in mcp_catalog.list_catalog()]


def _agent_home(agent: str) -> Any:
    from hermes_constants import get_hermes_home

    from ..attach import agent_homes, brain_root

    return agent_homes(brain_root(get_hermes_home())).get(agent)


def _signed_in(entry: str, agent: str) -> bool | None:
    """Whether the engine keeps a sign-in for this entry in this Agent's own folder (sign-ins are kept per Agent:
    `tools/mcp_oauth.py`, `HermesTokenStorage`). None when the connector signs in no way the browser does, or when
    it cannot tell. Only whether the file is there is asked: nothing of the sign-in is read."""
    try:
        from hermes_cli.mcp_config import _get_mcp_servers
        from hermes_cli.web_server_profiles import _config_profile_scope
        from tools.mcp_oauth import HermesTokenStorage

        home = _agent_home(agent)
        if home is None:
            return None
        with _config_profile_scope(agent):
            config = _get_mcp_servers().get(entry)
        if not isinstance(config, dict) or config.get("auth") != "oauth":
            return None
        return HermesTokenStorage(entry, hermes_home=home).has_cached_tokens()
    except Exception:
        return None


def _offered(entry: str, agent: str, address: str) -> list[tuple[str, str, bool | None]]:
    """The tools the app offers now, read by connecting once with this Agent's settings and sign-in, the way the
    engine's own test of a server does (`hermes_cli/mcp_config.py`, `_probe_single_server`), keeping each tool's
    read-only mark, which that test drops. It connects only to `address`, the one the add-on stored and checked:
    when the Agent's settings hold another, `NotTheAddress` and nothing connects. Raises when it cannot connect."""
    import asyncio

    from hermes_cli.mcp_config import _get_mcp_servers, _resolve_mcp_server_config
    from hermes_cli.mcp_security import validate_mcp_server_entry
    from hermes_cli.web_server_profiles import _config_profile_scope
    from tools.mcp_tool_discovery import _connect_server
    from tools.mcp_tool_lifecycle import _stop_mcp_loop_if_idle
    from tools.mcp_tool_loop import _ensure_mcp_loop, _run_on_mcp_loop

    with _config_profile_scope(agent):
        config = dict(_get_mcp_servers().get(entry) or {})
        if not config or validate_mcp_server_entry(entry, config):
            raise LookupError("no such connector in this Agent's settings")
        if config.get("url") != address:
            raise NotTheAddress()
        config = _resolve_mcp_server_config(config)
        found: list[tuple[str, str, bool | None]] = []

        async def probe() -> None:
            server = await asyncio.wait_for(_connect_server(entry, config), timeout=30)
            try:
                for tool in server._tools:
                    hint = getattr(getattr(tool, "annotations", None), "readOnlyHint", None)
                    found.append((tool.name, getattr(tool, "description", "") or "", hint if isinstance(hint, bool) else None))
            finally:
                await server.shutdown()

        _ensure_mcp_loop()
        try:
            _run_on_mcp_loop(probe(), timeout=40)
        finally:
            _stop_mcp_loop_if_idle()
        return found


def _connector(address: str, signs_in: bool) -> dict:
    """The whole entry of an app in an Agent's settings: its checked address, how it signs in, and `trust:
    untrusted`, so the engine's own gate asks too. Written in one save, never in two."""
    return {"url": address, "auth": "oauth" if signs_in else "none", "trust": "untrusted"}


def _write_connector(entry: str, agent: str, address: str, signs_in: bool) -> None:
    """Writes the app's entry into one Agent's settings with the engine's own save, under the engine's own lock.
    The same entry already there is left as it is; another entry under that name is never overwritten
    (`AlreadyThere`). When the save fails, whatever it wrote is taken back before the failure goes on."""
    from hermes_cli.mcp_config import _get_mcp_servers, _remove_mcp_server, _save_mcp_server
    from hermes_cli.web_routers._common import config_write_scope
    from tui_gateway.mcp_rpc_helpers import server_configs_with_sources

    wanted = _connector(address, signs_in)
    with config_write_scope(agent):
        servers, plugins = server_configs_with_sources(_get_mcp_servers())
        if plugins.get(entry) or (entry in servers and dict(servers[entry]) != wanted):
            raise AlreadyThere()
        if entry in servers:
            return
        try:
            if not _save_mcp_server(entry, wanted):
                raise RuntimeError("the engine refused the entry")
        except BaseException:
            _remove_mcp_server(entry)
            raise


def _remove_connector(entry: str, agent: str) -> None:
    """Takes the app's entry out of one Agent's settings. One already gone is fine."""
    from hermes_cli.mcp_config import _remove_mcp_server
    from hermes_cli.web_routers._common import config_write_scope

    with config_write_scope(agent):
        _remove_mcp_server(entry)


def _signs_in(entry: str, agents: list[str]) -> bool | None:
    """How the app's entry signs in where it is already written for one of these Agents: True in the browser,
    False not at all; None when it is written nowhere yet (or cannot be read)."""
    try:
        from hermes_cli.mcp_config import _get_mcp_servers
        from hermes_cli.web_server_profiles import _config_profile_scope

        for agent in agents:
            with _config_profile_scope(agent):
                config = _get_mcp_servers().get(entry)
            if isinstance(config, dict):
                return config.get("auth") == "oauth"
    except Exception:
        return None
    return None


def _drawn(text: object, most: int) -> str:
    """Outside text as the page may draw it: on one line, cut, every hidden character written by its code."""
    plain = " ".join(str(text or "").split())
    return visible(plain if len(plain) <= most else plain[: most - 1] + "…")


def _reachable(app: App) -> str:
    """The app's stored address, when it may be reached now: resolved again, as the guard does before every call
    (`apps.address_problem`). Refused in `apps.py`'s words; Mail has no address."""
    if app.address is None:
        raise Refused(NO_ADDRESS)
    problem = address_problem(app.address)
    if problem is not None:
        raise Refused(f"Joyfillia cannot reach this app now: {problem}.")
    return app.address


def _only(payload: object, allowed: set[str]) -> dict:
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="Send the app's fields.")
    unknown = set(payload) - allowed
    if unknown:
        raise HTTPException(status_code=422, detail="An app has no " + ", ".join(sorted(unknown)) + ".")
    return payload


def make_router(
    *, store: Callable[[], AbstractContextManager[Any]], refusals: Callable[[], AbstractContextManager[None]],
) -> APIRouter:
    router = APIRouter()

    def book(opened: Any) -> Apps:
        return Apps(opened)

    @router.get("/apps")
    def listed() -> dict:
        """The apps Joyfillia added, with their rules."""
        with store() as opened, refusals():
            found = book(opened)
            return {"apps": [
                _shown(app, found.paused_conversations(app.entry),
                       {agent: None if app.kind == MAIL else _signed_in(app.entry, agent) for agent in app.agents})
                for app in found.all()
            ]}

    @router.get("/apps/catalog")
    def catalog() -> dict:
        """The engine's catalogue, as the page may draw it: only an app reached at an https address can be added
        here (the address is checked again by `apps.py` when it is added). Its words come from outside."""
        try:
            listed = _catalog()
        except Exception:
            raise HTTPException(status_code=503, detail="The list of ready apps cannot be read right now.") from None
        entries = []
        for one in listed:
            address = one.get("address")
            if one.get("transport") != "http" or not isinstance(address, str) or not address.startswith("https://"):
                continue
            if one.get("auth") not in ("oauth", "none"):
                continue
            entries.append({"name": _drawn(one.get("name"), 80), "description": _drawn(one.get("description"), 200),
                            "address": visible(address), "signs_in": one.get("auth") == "oauth"})
        return {"entries": entries}

    @router.post("/apps")
    def add(payload: dict = Body(...)) -> dict:
        """A new app: Mail (no address), or any other at its https address, checked here. It starts at Read only
        with "Ask before it changes anything" on and no action switched on until the Owner saves its list."""
        given = _only(payload, _ADDED)
        if "kind" not in given or "name" not in given:
            raise HTTPException(status_code=422, detail="An app needs its kind and its name.")
        agents = given.get("agents", [])
        if not isinstance(agents, list):
            raise HTTPException(status_code=422, detail="Who may use an app is a list of Agents.")
        with store() as opened, refusals():
            app = book(opened).add(given["kind"], given["name"], address=given.get("address"), agents=agents)
            return {"app": _shown(app, [])}

    @router.put("/apps/{entry}")
    def save(entry: str, payload: dict = Body(...)) -> dict:
        """The Owner's save of an app's dialog: its name, level, switch, Agents and list of actions."""
        given = _only(payload, _SAVED)
        with store() as opened, refusals():
            found = book(opened)
            app = found.save(entry, **given)
            return {"app": _shown(app, found.paused_conversations(entry))}

    @router.delete("/apps/{entry}")
    def remove(entry: str) -> dict:
        """The app and everything kept of it here. Its connector in each Agent's settings is the screen's to remove."""
        with store() as opened, refusals():
            if not book(opened).remove(entry):
                raise LookupError("There is no such app.")
            return {"removed": entry}

    @router.put("/apps/{entry}/paused")
    def pause(entry: str, payload: dict = Body(...)) -> dict:
        """Pause an app in one conversation, or let it go on there."""
        given = _only(payload, {"session_id", "paused"})
        with store() as opened, refusals():
            found = book(opened)
            found.set_paused(entry, given.get("session_id"), given.get("paused"))
            return {"paused_in": found.paused_conversations(entry)}

    @router.post("/apps/{entry}/offered")
    def offered(entry: str, payload: dict = Body(...)) -> dict:
        """What the app offers now, read in one allowed Agent's settings: each tool's own name as drawn, its
        description, the app's read-only mark, and whether `apps.py` says it reads and spends. A POST, so that a
        page elsewhere cannot make Joyfillia connect out."""
        given = _only(payload, {"agent"})
        agent = given.get("agent")
        with store() as opened, refusals():
            app = book(opened).get(entry)
            if app is None:
                raise LookupError("There is no such app.")
            if not isinstance(agent, str) or agent not in app.agents:
                raise Refused(NOT_ALLOWED)
            address = _reachable(app)
        try:
            found = _offered(entry, agent, address)
        except NotTheAddress:
            raise HTTPException(status_code=409, detail=ANOTHER_ADDRESS) from None
        except Exception:
            raise HTTPException(status_code=502, detail=NOT_REACHED) from None
        tools = []
        for name, description, mark in found[:_MOST_OFFERED]:
            if not isinstance(name, str) or not name:
                continue
            read_only = mark is True
            tools.append({"on": not held_off(app.actions.get(name), read_only),"tool": name, "shown": _drawn(name, 200), "description": _drawn(description, _MOST_DESCRIBED),
                          "read_only": read_only, "reads": reads(EngineTool("", None, name, read_only)),
                          "spends": _spends(name, read_only)})
        return {"tools": tools}

    @router.post("/apps/{entry}/connectors")
    def connect(entry: str, payload: dict = Body(...)) -> dict:
        """Writes the app into one allowed Agent's settings, whole, in one save (`_write_connector`): its stored
        address, checked again now, never an address the request names. `signs_in` is how a new app signs in; left
        out, the app signs in as it does where it is already written (in the browser when written nowhere)."""
        given = _only(payload, {"agent", "signs_in"})
        agent, signs_in = given.get("agent"), given.get("signs_in")
        if signs_in is not None and not isinstance(signs_in, bool):
            raise HTTPException(status_code=422, detail="Whether an app signs in is yes or no.")
        with store() as opened, refusals():
            app = book(opened).get(entry)
            if app is None:
                raise LookupError("There is no such app.")
            if not isinstance(agent, str) or agent not in app.agents:
                raise Refused(NOT_ALLOWED)
            address = _reachable(app)
        if signs_in is None:
            found = _signs_in(entry, [one for one in app.agents if one != agent])
            signs_in = True if found is None else found
        try:
            _write_connector(entry, agent, address, signs_in)
        except AlreadyThere:
            raise HTTPException(status_code=409, detail=ALREADY_THERE) from None
        except Exception:
            raise HTTPException(status_code=502, detail=NOT_WRITTEN) from None
        return {"written": agent}

    @router.post("/apps/{entry}/connectors/remove")
    def disconnect(entry: str, payload: dict = Body(...)) -> dict:
        """Takes the app out of one Agent's settings. It only narrows: any Agent, the app there or not. An Agent
        that no longer exists has nothing to remove: that is done, so removing an app can always finish."""
        agent = _only(payload, {"agent"}).get("agent")
        if not isinstance(agent, str) or not agent or len(agent) > 64 or not agent.isprintable():
            raise HTTPException(status_code=422, detail="Name the Agent.")
        if apps_entry(entry) is None:
            raise HTTPException(status_code=404, detail="There is no such app.")
        if _agent_home(agent) is None:
            return {"removed": agent}
        try:
            _remove_connector(entry, agent)
        except Exception:
            raise HTTPException(status_code=502, detail=NOT_WRITTEN) from None
        return {"removed": agent}

    @router.get("/apps/{entry}/calls")
    def calls(entry: str, most: int = Query(50, ge=1, le=500)) -> dict:
        """What was done in an app, newest first: the tool, the Agent, the conversation, the time and the outcome."""
        with store() as opened, refusals():
            found = book(opened)
            if found.get(entry) is None:
                raise LookupError("There is no such app.")
            return {"calls": [{**one, "shown": visible(one["tool"])} for one in found.calls(entry, most=most)]}

    @router.post("/found-apps")
    def found(request: Request, payload: dict = Body(...)) -> dict:
        """Look on this computer, on the Owner's press only (stage 5, phase 11b), for the apps already set up in two
        coding tools. Built switched off: while it is, this refuses in `apps_found.py`'s words and opens no file.
        Nothing is sent to it and nothing is written or kept. A plain `def` like its neighbours: the read waits in a worker
        of its own, no longer than its limit. JSON only, so a page elsewhere cannot press it."""
        if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json" or payload:
            raise HTTPException(status_code=422, detail="Press the button in Joyfillia to look.")
        try:
            return look()
        except SwitchedOff as off:
            raise HTTPException(status_code=403, detail=str(off)) from None

    return router
