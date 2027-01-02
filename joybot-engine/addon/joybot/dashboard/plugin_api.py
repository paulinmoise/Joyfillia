"""The Owner's web API for the Brain and the books. Hermes mounts `router` at /api/plugins/joybot/.

This is the Owner's view: it sees every Memory and every Workspace, what every Agent spent,
and what every Agent asked to send outside. Hermes's gateway
already refuses any call that does not carry the desktop app's own credentials.

Hermes imports this file by itself, under a name of its own, so the rest of the add-on
is loaded here from the folder above as a package of its own. Each call opens the
store, does its work and closes it: the store is one small local file.
"""

from __future__ import annotations

import atexit
import hmac
import importlib
import importlib.util
import ipaddress
import json
import os
import re
import secrets
import sys
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager, suppress
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from fastapi import Path as InPath
from starlette.requests import HTTPConnection, Request
from starlette.responses import JSONResponse

_ADDON_DIR = Path(__file__).resolve().parent.parent
_PACKAGE = "joybot_owner_api"
_UNREACHABLE = "The Brain could not be reached."
_MAX_LIST = 200


def _part(name: str):
    """One file of the add-on, e.g. _part('store')."""
    if _PACKAGE not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            _PACKAGE, _ADDON_DIR / "__init__.py", submodule_search_locations=[str(_ADDON_DIR)]
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[_PACKAGE] = module
        spec.loader.exec_module(module)
    return importlib.import_module(f"{_PACKAGE}.{name}")


def _version() -> int:
    return int((_ADDON_DIR / "VERSION").read_text(encoding="utf-8").strip())


def _root() -> Path:
    """The data folder all Agents share, whichever Agent the request was made for."""
    from hermes_constants import get_hermes_home

    return _part("attach").brain_root(get_hermes_home())


def _folder() -> Path:
    return _root() / _part("attach").ADDON_NAME


@contextmanager
def _store() -> Iterator[Any]:
    """The store, for one call. A store that will not open is a 503, never an empty Brain."""
    try:
        store = _part("store").BrainStore(_folder(), attempts=3, wait_s=0.1)
    except Exception:
        # Not noted as a problem: the screen that asked shows "cannot be reached" itself.
        raise HTTPException(status_code=503, detail=_UNREACHABLE) from None
    try:
        yield store
    finally:
        store.close()


@contextmanager
def _store_then_trust() -> Iterator[Any]:
    """The store, for a call that may merge a copy of a folder, take it away or bring it back: however it ended, the trust
    lists are written again, so none names a copy that has gone, or one that is not as it was (`library_trust`)."""
    with _store() as store:
        try:
            yield store
        finally:
            _library_trust(store)


@contextmanager
def _refusals() -> Iterator[None]:
    """Turn the store's refusals into answers the screen can show as they are."""
    try:
        yield
    except ValueError as refused:
        raise HTTPException(status_code=422, detail=str(refused)) from None
    except LookupError as missing:
        raise HTTPException(status_code=404, detail=str(missing)) from None


def _memory(memory: Any) -> dict:
    return asdict(memory)


_ORDER_KEY = "session_order:"
_MOST_ORDERED = 500


def _session_orders(store: Any) -> dict[int, list[str]]:
    """The order the Owner gave each Workspace's Sessions, by Workspace. A Workspace he never
    ordered is not in it. The ids are the engine's own for its conversations."""
    orders: dict[int, list[str]] = {}
    for key, value in store.read("SELECT key, value FROM settings WHERE key LIKE ?", (_ORDER_KEY + "%",)):
        try:
            kept = json.loads(value)
            orders[int(key[len(_ORDER_KEY):])] = [item for item in kept if isinstance(item, str)]
        except (ValueError, TypeError):
            continue  # an order that cannot be read is no order
    return orders


def _workspace(workspace: Any, orders: dict[int, list[str]] | None = None) -> dict:
    return {
        "id": workspace.id,
        "name": workspace.name,
        "member_ids": list(workspace.member_ids),
        "reader_ids": list(workspace.reader_ids),
        "memory_count": workspace.memory_count,
        "folder": workspace.folder,
        "tint": workspace.tint,
        "session_order": (orders or {}).get(workspace.id, []),
    }


_MOST_FILES = 1000
_NEW_FOLDERS = "Joyfillia"
"""Where "start with an empty folder" makes one: in a folder of this name, in the Owner's own."""


HOLDS_OWN = "A Workspace cannot be a folder that holds Joyfillia's own files. Choose another folder."
"""The Owner's words (ledger, 30 November 2026, sixteen answers, 12)."""

HOLDS_AGENTS = "That folder holds the Agents' own folders. Choose another."
"""The Owner's words for a Workspace that would be, hold or lie in the Agents' own folders (sixteen answers, 15)."""

HOLDS_MISSIONS = "Missions keep their work in that folder. Choose another."
"""For a Workspace that would be, or lie in, the Missions' own folder (brief 406)."""


def _existing_folder(folder: Any) -> str:
    """The folder the Owner chose, if a Workspace may live there. Refused in words otherwise."""
    if not isinstance(folder, str) or not folder.strip():
        raise ValueError("A Workspace needs a folder.")
    path = Path(folder.strip())
    if not path.is_absolute():
        raise ValueError("Give the whole path of the folder, from the drive down.")
    if not path.is_dir():
        raise ValueError("That folder does not exist.")
    resolved, data = path.resolve(), _root().resolve()
    # The data folder holds every Agent's keys: no Agent is given it to work in.
    if resolved == data or data in resolved.parents:
        raise ValueError("That folder is where Joyfillia keeps its own files. Choose another.")
    if resolved.parent == resolved:
        raise ValueError("A whole drive cannot be a Workspace. Choose a folder on it.")
    # Nor a folder that holds Joyfillia's own files (brief 275, slice 3, step 2; the Owner's answer 4, 30 November 2026):
    # an Agent working there reaches them by a relative path. own_places' rule, every spelling of each.
    if _part("own_places").holds_own(resolved, data):
        raise ValueError(HOLDS_OWN)
    # Nor the Agents' own folders, a folder in them or one that holds them (review 295, finding 2): a Workspace's label
    # for Low would reach every Agent's folder. own_places' rule.
    if _part("own_places").by_agents_folders(resolved):
        raise ValueError(HOLDS_AGENTS)
    # Nor the Missions' folder, for the same reason (brief 406).
    if _part("own_places").by_missions_folders(resolved):
        raise ValueError(HOLDS_MISSIONS)
    return str(resolved)


def _let_low_work_in(folder: str) -> None:
    """Label a Workspace's folder so that an Agent's commands, started at Windows' Low level, may write in it
    (brief 031). Choosing a Workspace's folder again labels a Workspace made before. Never raises: the
    Workspace is kept even where no label can be set (a drive without permissions); Agents' commands then
    cannot write there, and say so."""
    try:
        _part("low").label_low(Path(folder), data_folder=_root())
    except Exception:
        pass


def _put_back_to_normal(folder: str) -> None:
    """Undo `_let_low_work_in` for a folder no Workspace uses any more."""
    try:
        _part("low").label_medium(Path(folder))
    except Exception:
        pass


def _count_files(folder: Path) -> tuple[int, bool]:
    """How many files are in the folder and below it, counted up to _MOST_FILES. (count, there are more)."""
    count = 0
    for _, _, files in os.walk(folder):
        count += len(files)
        if count > _MOST_FILES:
            return _MOST_FILES, True
    return count, False


def _agent_list(value: Any, what: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(agent, str) for agent in value):
        raise HTTPException(status_code=422, detail=f"{what} must be a list of Agents.")
    return value


ONLY_FROM_THE_APP = "Joyfillia's own settings can be changed only from the app."


_DOOR_VERDICT = "joyfillia.door.verdict"
"""Where `_OnlyFromTheApp` leaves its verdict in the scope, for the routes' own check: the key's header is gone by then."""
_DOOR_HEADERS = frozenset({b"x-joyfillia-door", b"x-joyfillia-door-id", b"x-joyfillia-door-reason"})
_DOOR_AGAIN = 60.0
"""Seconds before an engine that could keep no key tries again (its folder may be shut by then)."""
_DOOR: dict[str, Any] = {"key": None, "id": None, "port": None, "root": None, "tried": None}
"""This engine's door key (brief 254): made at the first refusal of a caller whose level cannot be read, held in this
process's memory only (never its environment, a command line or a log) and kept by the Vault (`vault.keep_door_key`)."""
_DOOR_LOCK = threading.Lock()


def _door_shown(scope: Mapping[str, Any]) -> list[bytes]:
    return [value for name, value in scope.get("headers") or [] if bytes(name).lower() == b"x-joyfillia-door"]


def _opens_the_door(scope: Mapping[str, Any]) -> bool:
    """Whether the request shows, once, the key this engine made, on the port it was made for."""
    key, port = _DOOR["key"], _DOOR["port"]
    if key is None or int(scope["server"][1]) != port:
        return False
    shown = _door_shown(scope)
    return len(shown) == 1 and hmac.compare_digest(bytes(shown[0]), key.encode("ascii"))


def _judge(scope: Mapping[str, Any]) -> tuple[bool, bool]:
    """(the caller counts as below Medium, its level could not be read). See `_below_medium`. Which system this is
    comes from the seam (`system.is_windows`), where a test sets it, never from this process's own `os.name`."""
    if not _part("system").is_windows():
        return False, False
    client, server = scope.get("client"), scope.get("server")
    if not client or not server:
        return True, False
    try:
        caller = ipaddress.ip_address(client[0])
    except ValueError:
        return False, False
    caller = getattr(caller, "ipv4_mapped", None) or caller
    if not caller.is_loopback and str(caller) != server[0]:
        return False, False
    level = _part("low").caller_level((str(caller), int(client[1])), (str(server[0]), int(server[1])))
    if level is not None:
        return level < _part("low").MEDIUM, False  # a key shown by a caller that can be read changes nothing
    return not _opens_the_door(scope), True


def _below_medium(scope: Mapping[str, Any]) -> bool:
    """Whether a connection comes from a program on this computer below Windows' Medium level (review 032).
    An Agent's command runs at Low; the app is Medium. The caller is found from the connection itself, never
    from anything it sent. One on this computer that cannot be found counts as below, unless it shows the key this
    engine made (brief 254): above Medium the engine cannot read the app's level, and the app holds the key. One that
    can be found is judged by its level alone, key or not: a program at Low is refused with the right key. Another
    computer is left to the engine's own sign-in. A caller with no network address (the tests' own client) cannot be
    a program at Low. Once `_OnlyFromTheApp` has judged a request, its verdict is the one read here."""
    verdict = scope.get(_DOOR_VERDICT)
    if isinstance(verdict, bool):
        return verdict
    return _judge(scope)[0]


def _make_door_key(scope: Mapping[str, Any]) -> bool:
    """Make and keep this engine's key, for the loopback port the request came in on: only when this process alone
    listens there, on 127.0.0.1 alone. False, keeping none, otherwise or when the Vault cannot keep it."""
    door = _part("door")
    host, port = str(scope["server"][0]), int(scope["server"][1])
    if host != "127.0.0.1":
        return False
    listening = door.listeners(port)
    if not listening or any(pid != os.getpid() or address != "127.0.0.1" for address, pid in listening):
        return False
    key, door_id, root = secrets.token_hex(32), secrets.token_hex(8), _root()
    if not _part("vault").keep_door_key(root, key, port=port, pid=os.getpid(), door_id=door_id):
        return False
    _DOOR.update(key=key, id=door_id, port=port, root=root)
    atexit.register(_part("vault").forget_door_key, root, door_id)
    return True


def _door_refusal(scope: Mapping[str, Any]) -> dict[str, str]:
    """What the door's refusal of a caller it cannot read says beside its sentence: the id of this engine's key
    (made at the first such refusal, written again if its file is gone), or why there is none."""
    door = _part("door")
    unkept = {door.REASON_HEADER: door.UNKEPT}
    try:
        with _DOOR_LOCK:
            if _DOOR["key"] is None:
                tried = _DOOR["tried"]
                if tried is not None and time.monotonic() - tried < _DOOR_AGAIN:
                    return unkept
                _DOOR["tried"] = time.monotonic()
                if not _make_door_key(scope):
                    return unkept
            elif int(scope["server"][1]) != _DOOR["port"]:
                return unkept
            elif not os.path.lexists(door.file_of(_DOOR["root"], _DOOR["id"])):
                if not _part("vault").keep_door_key(_DOOR["root"], _DOOR["key"], port=_DOOR["port"], pid=os.getpid(),
                                                    door_id=_DOOR["id"]):
                    return unkept
            return {door.ID_HEADER: _DOOR["id"]}
    except Exception:
        return unkept


def _without_door_headers(headers: Any) -> list:
    return [(name, value) for name, value in headers or [] if bytes(name).lower() not in _DOOR_HEADERS]


def _from_the_app(conn: HTTPConnection) -> None:
    """Every Joyfillia route refuses a caller below Medium (`_below_medium`)."""
    if _below_medium(conn.scope):
        raise HTTPException(status_code=403, detail=ONLY_FROM_THE_APP)


class _OnlyFromTheApp:
    """The same check in front of the engine's whole app: every route and socket, `/` and the engine's own
    settings included (send back 2 of brief 031). It owns the door's headers both ways (review 253, change 5): the
    key and any id or reason a caller sent are taken out before the engine's app runs (a hosted plugin's forward
    copies headers), and an id or reason in any answer from behind the door is taken out before it leaves."""

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        below, hidden = _judge(scope)
        judged = {**scope, "headers": _without_door_headers(scope.get("headers")), _DOOR_VERDICT: below}
        if below:
            if scope["type"] == "websocket":
                await send({"type": "websocket.close", "code": 1008})
            else:
                told = _door_refusal(judged) if hidden else {}
                await JSONResponse({"detail": ONLY_FROM_THE_APP}, status_code=403, headers=told)(judged, receive, send)
            return

        async def send_without_door_headers(message: Any) -> None:
            if "headers" in message:
                message = {**message, "headers": _without_door_headers(message["headers"])}
            await send(message)

        await self.app(judged, receive, send_without_door_headers)


def guard_the_engine(server: Any) -> bool:
    """Brief 031, send back 2: the engine's page at `/` stops handing its session token to anyone (the engine's
    own `withhold_session_token`; the app is given the token when it starts the engine), and the engine's whole
    app refuses a caller below Medium. Not an edit of the engine: its app object is changed in memory while it
    is being built, which is when the engine loads this file. False when the check could not be added (an app
    already started); the token is withheld either way."""
    app = getattr(server, "app", None)
    if app is None:
        return False
    app.state.withhold_session_token = True
    if any(getattr(entry, "cls", None) is _OnlyFromTheApp for entry in getattr(app, "user_middleware", [])):
        return True
    try:
        app.add_middleware(_OnlyFromTheApp)
    except RuntimeError:  # "Cannot add middleware after an application has started"
        return False
    return True


def _guard_the_engine_on_load() -> bool:
    """Guard the engine that is loading this file, if it is the engine's web server (not a test, not the
    plugin host, which serves only this router)."""
    server = sys.modules.get("hermes_cli.web_server")
    return server is not None and guard_the_engine(server)


router = APIRouter(dependencies=[Depends(_from_the_app)])
_guard_the_engine_on_load()


@router.get("/health")
def health() -> dict:
    return {"ok": True, "version": _version()}


def _home() -> str | None:
    try:
        return str(_part("agent_folders").home())
    except Exception:
        return None


def _agents_listed(again: str | None) -> list[dict]:
    """Every Agent with its own folder; `again`, the Agent whose own chat asks, has a missing one tried again. A failure
    lists none and never stops the summary."""
    try:
        folders = _part("agent_folders")
        # Each row tells where the folder goes too, also when it is not there (brief 275, step 4, part A): main finds the
        # Agent of a conversation whose folder was deleted by it, and asks for that folder on the person's next turn.
        return [{**row, "place": str(folders.place(row["id"]))} for row in folders.listed(_root(), again=again)]
    except Exception:
        return []


@router.get("/summary")
def summary(
    today_from: str = Query(..., description="Local midnight, as a UTC time."),
    make_folder: str | None = Query(None, max_length=64, description="The Agent whose own chat asks for its folder."),
) -> dict:
    store_part = _part("store")
    try:
        store = store_part.BrainStore(_folder(), attempts=3, wait_s=0.1)
    except Exception:
        # Not noted as a problem: this is asked every few seconds, and the screen says so itself.
        return {"reachable": False}
    try:
        problem = store_part.last_problem(_folder())
        version = _version()
        current = {agent for agent, loaded in store.seen_versions().items() if loaded == version}
        orders = _session_orders(store)
        return {
            "reachable": True,
            "version": version,
            **store.counts(today_from=today_from),
            "workspaces": [_workspace(workspace, orders) for workspace in store.workspaces()],
            # Brief 275, slice 3, step 3: every Agent's own folder, where its own chat works; None when it could not be
            # made. Made here at most once per Agent per run, for a profile the engine lists (`agent_folders.listed`);
            # tried again only for `make_folder`, the Agent whose own chat asks (a click), never on the poll.
            "agents": _agents_listed(make_folder),
            # Brief 275, step 4, part B: the Owner's home folder, so the window can tell a conversation started there
            # (it can only be read, JF-32). None when it cannot be told.
            "home": _home(),
            # Only Agents running this version of the add-on: one that loaded the Brain last week
            # and has since been left on an old or broken copy is not connected.
            "connected": {agent: at for agent, at in store.seen().items() if agent in current},
            # Only when and who: never the error's own words.
            "problem": problem and {key: problem.get(key, "") for key in ("at", "agent", "operation")},
        }
    finally:
        store.close()


@router.get("/memories")
def memories(
    query: str = "",
    layer: str | None = None,
    workspace_id: int | None = None,
    limit: int = Query(50, ge=1, le=_MAX_LIST),
) -> dict:
    store_part = _part("store")
    if layer is not None and layer not in store_part.LAYERS:
        raise HTTPException(status_code=422, detail="A layer is Company memory or Workspace memory.")
    with _store() as store:
        if workspace_id is not None:
            scope = store_part.Scope(company=False, workspace_ids=frozenset({workspace_id}))
        elif layer == "company":
            scope = store_part.Scope(company=True, workspace_ids=frozenset())
        elif layer == "workspace":
            scope = store_part.Scope(company=False, workspace_ids=frozenset(w.id for w in store.workspaces()))
        else:
            scope = store_part.EVERYTHING
        if store_part.fts_query(query, prefix=True):
            found = store.search(query, scope, limit=limit, prefix=True)
        elif query.strip():
            found = []  # the Owner typed something, and none of it is a searchable word
        else:
            found = store.recent(scope, limit=limit)
        return {"memories": [_memory(memory) for memory in found]}


@router.post("/memories")
def add_memory(payload: dict = Body(...)) -> dict:
    """The Owner types a Memory: stated by the Owner, by definition."""
    text = payload.get("text")
    if not isinstance(text, str):
        raise HTTPException(status_code=422, detail="A Memory cannot be empty.")
    with _store() as store, _refusals():
        workspace_id = payload.get("workspace_id")
        page = payload.get("page")
        memory = store.record(
            text=text,
            layer=payload.get("layer") or "company",
            workspace_id=workspace_id,
            recorded_by=_part("store").OWNER,
            stated_by_owner=True,
            source_kind="owner",
            page=_part("notes").page_for(store, workspace_id, page) if isinstance(workspace_id, int) and page else "",
        )
        _part("notes").after_change(store, memory.workspace_id)
        return {"memory": _memory(memory)}


@router.patch("/memories/{memory_id}")
def change_memory(memory_id: int, payload: dict = Body(...)) -> dict:
    """Correct a Memory's words, move it to another layer or to another page of its notes, or several."""
    rewording = "text" in payload
    moving = "layer" in payload
    paging = "page" in payload
    if not rewording and not moving and not paging:
        raise HTTPException(status_code=422, detail="Nothing to change.")
    if rewording and not isinstance(payload["text"], str):
        raise HTTPException(status_code=422, detail="A Memory cannot be empty.")
    if paging and not isinstance(payload["page"], str):
        raise HTTPException(status_code=422, detail="That is not the name of a page.")
    with _store() as store, _refusals():
        before = store.get(memory_id)
        if moving:
            store.move(memory_id, layer=payload["layer"], workspace_id=payload.get("workspace_id"))
        memory = store.correct(memory_id, payload["text"]) if rewording else store.get(memory_id)
        if memory is None:
            raise LookupError(f"There is no Memory {memory_id}.")
        if paging and memory.workspace_id is not None:
            memory = store.set_page(memory_id, _part("notes").page_for(store, memory.workspace_id, payload["page"]))
        _part("notes").after_change(store, before.workspace_id if before else None, memory.workspace_id)
        return {"memory": _memory(memory)}


@router.delete("/memories/{memory_id}")
def delete_memory(memory_id: int) -> dict:
    with _store() as store:
        before = store.get(memory_id)
        if not store.delete(memory_id):
            raise HTTPException(status_code=404, detail=f"There is no Memory {memory_id}.")
        _part("notes").after_change(store, before.workspace_id if before else None)
        return {"deleted": True}


# ── Stage 7, phase 5: memory in use, and the report to copy (brief 110) ───────
# `health.py` owns both: which processes are whose, every field of the report, and which log lines may
# join it. The report is never uploaded: the screen shows it and the Owner copies it. Log lines only
# when the Owner pressed for them, after the engine's own removal (forced on) and the key check.
# `GET /health` itself stays the add-on's version check, as it was.


@router.get("/health/memory")
def health_memory() -> dict:
    """Memory in use: the app, the engine and each Agent at work, by its id; None for "not read"."""
    return _part("health").memory_in_use(_root()).as_dict()


@router.get("/health/report")
def health_report(logs: bool = Query(False, description="The Owner pressed to add the last log lines.")) -> dict:
    """The report to copy, its count of log lines, and why any were left out."""
    return _part("health").make_report(_root(), with_logs=logs).as_dict()


# ── Stage 7, phase 6b: light mode on screen (brief 149) ──────────────────────
# `attach.py` owns light mode (6a): whether it is on, the limit of Tasks, the count of Agents at work.
# These doors only read it and pass the Owner's switch on. A body that is not exactly `{"on": yes, no
# or null}` is refused before anything is written.

_MOST_AT_WORK = 1000
"""Names of Agents at work a screen may hand in: far more than a Company has."""


@router.get("/light")
def light_mode(
    working: list[str] = Query([], max_length=_MOST_AT_WORK, description="The ids of the Agents the screen sees at work."),
) -> dict:
    """Light mode as the screens need it, with the count at work and how many wait when `working` is given."""
    if any(not isinstance(name, str) or len(name) > 200 for name in working):
        raise HTTPException(status_code=422, detail="An Agent's id is too long.")
    return _part("attach").read_light_mode(_root(), working=working)


@router.put("/light")
def switch_light_mode(body: Any = Body(...)) -> dict:
    """Switch light mode on or off, or give it back to the computer's memory (`null`)."""
    if not isinstance(body, dict) or set(body) != {"on"} or not (body["on"] is None or isinstance(body["on"], bool)):
        raise HTTPException(status_code=422, detail='Light mode is switched with {"on": true, false or null}.')
    attach = _part("attach")
    attach.write_light_mode(_root(), body["on"])
    return attach.read_light_mode(_root())


# ── Free's limits (stage 7, phase 3a) ─────────────────────────────────────────
# `licence.py` owns every number and every sentence. A door that makes more asks it first and refuses
# with 402 and the sentence as `detail`, which is how a screen tells "get Pro" from a mistake (422).
# Sessions and Agents are started by the plugin through the engine, so for them the plugin asks
# `GET /licence` before the step: a check, not a wall (design, choice 5).

_WORKSPACE_LOCK = threading.Lock()
"""Held from the count to the Workspace made, so two at once cannot both take the last place."""


def _within_limit(store: Any, kind: str, used: int, *, adding: int = 1) -> None:
    answer = _part("licence").Licence(_part("books").Books(store)).may(kind, used, adding=adding)
    if not answer.may:
        raise HTTPException(status_code=402, detail=answer.sentence)


@router.get("/licence")
def licence_now(
    open_sessions: int | None = Query(None, ge=0, le=100_000, description="The open Sessions of the Workspace asked about."),
    workers: int | None = Query(None, ge=1, le=6, description="The workers a team is about to start (6 is teams.MOST_WORKERS)."),
) -> dict:
    """Free or Pro, each limit with how many there are and whether one more may be made, and the sentence
    when not. Sessions and workers are counted by the screen that starts them and handed in here."""
    with _store() as store:
        return _part("licence").Licence(_part("books").Books(store)).report(
            workspaces=len(store.workspaces()), agents=len(_part("attach").agent_homes(_root())),
            open_sessions=open_sessions, workers=workers,
        )


@router.post("/workspaces")
def create_workspace(payload: dict = Body(...)) -> dict:
    """Make a Workspace. With a folder, it is checked first; without one, the Workspace asks for it later."""
    name = payload.get("name")
    with _WORKSPACE_LOCK, _store() as store, _refusals():
        folder = _existing_folder(payload["folder"]) if payload.get("folder") is not None else None
        tint = payload.get("tint")
        if tint is not None and not isinstance(tint, str):
            raise ValueError("Pick one of the colours.")
        _within_limit(store, "workspaces", len(store.workspaces()))
        created = store.create_workspace(name if isinstance(name, str) else "", folder=folder, tint=tint)
        if folder:
            _let_low_work_in(folder)
        return {"workspace": _workspace(created)}


@router.post("/folders/look")
def look_at_folder(payload: dict = Body(...)) -> dict:
    """What the Owner should know about a folder before a Workspace is made of it. Nothing is changed."""
    with _refusals():
        folder = _existing_folder(payload.get("path"))
        files, more = _count_files(Path(folder))
        return {"path": folder, "files": files, "more": more}


@router.post("/folders/new")
def new_folder(payload: dict = Body(...)) -> dict:
    """Make an empty folder for a new Workspace, named after it, in the Owner's own folder."""
    name = payload.get("name")
    with _refusals():
        name = " ".join(name.split()) if isinstance(name, str) else ""
        # Only what every computer takes as a folder's name.
        safe = "".join(char for char in name if char.isalnum() or char in " -_").strip()
        if not safe:
            raise ValueError("Give the Workspace a name first.")
        folder = Path.home() / _NEW_FOLDERS / safe[:60]
        if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
            raise ValueError(f"There is already something at {folder}. Choose a folder yourself.")
        folder.mkdir(parents=True, exist_ok=True)
        return {"path": str(folder.resolve()), "files": 0, "more": False}


@router.patch("/workspaces/{workspace_id}")
def change_workspace(workspace_id: int, payload: dict = Body(...)) -> dict:
    """Rename a Workspace, give it its folder or its colour, and choose its Members and Readers."""
    members = _agent_list(payload["member_ids"], "Members") if "member_ids" in payload else None
    readers = _agent_list(payload["reader_ids"], "Readers") if "reader_ids" in payload else None
    if not {"name", "folder", "tint", "session_order"} & set(payload) and members is None and readers is None:
        raise HTTPException(status_code=422, detail="Nothing to change.")
    order = payload.get("session_order")
    if "session_order" in payload and not (
        isinstance(order, list) and len(order) <= _MOST_ORDERED and all(isinstance(item, str) and 0 < len(item) <= 200 for item in order)
    ):
        raise HTTPException(status_code=422, detail="The order of Sessions is a list of Sessions.")
    with _store() as store, _refusals():
        if "session_order" in payload:
            if not any(workspace.id == workspace_id for workspace in store.workspaces()):
                raise LookupError(f"There is no Workspace {workspace_id}.")
            _part("books").Books(store).set_setting(f"{_ORDER_KEY}{workspace_id}", json.dumps(order) if order else None)
        if "folder" in payload:
            chosen = _existing_folder(payload["folder"])
            before = next((workspace.folder for workspace in store.workspaces() if workspace.id == workspace_id), None)
            store.set_folder(workspace_id, chosen)
            _let_low_work_in(chosen)
            others = {workspace.folder for workspace in store.workspaces() if workspace.id != workspace_id}
            if before and before != chosen and before not in others:
                _put_back_to_normal(before)
        if "tint" in payload:
            store.set_tint(workspace_id, payload["tint"] if isinstance(payload["tint"], str) else "")
        if "name" in payload:
            store.rename_workspace(workspace_id, payload["name"] if isinstance(payload["name"], str) else "")
        # Members first: an Agent ticked as both ends up a Member.
        if members is not None:
            store.set_members(workspace_id, members)
        if readers is not None:
            store.set_readers(workspace_id, readers)
        if "folder" in payload or "name" in payload:
            _part("notes").after_change(store, workspace_id)  # its notes go to its folder, under its name


        trust = None
        if members is not None or "folder" in payload:
            # Stage 4, phase 6: the Library's skills are trusted by the Members of the moment. An Agent
            # whose list could not be written is in `trust.failed`, for the screen to say.
            trust = _library_trust(store)
        for workspace in store.workspaces():
            if workspace.id == workspace_id:
                answer = {"workspace": _workspace(workspace, _session_orders(store))}
                if trust is not None:
                    answer["trust"] = trust
                return answer
        raise LookupError(f"There is no Workspace {workspace_id}.")


def _folder_of(store: Any, workspace_id: Any) -> str:
    """The folder of that Workspace. Refused in words when there is none to look in."""
    for workspace in store.workspaces():
        if workspace.id == workspace_id:
            if not workspace.folder or not Path(workspace.folder).is_dir():
                raise ValueError("This Workspace has no folder to look in.")
            return workspace.folder
    raise LookupError("There is no such Workspace.")


@router.post("/folders/files")
def files_of_a_workspace(payload: dict = Body(...)) -> dict:
    """Every file in a Workspace's folder, for the Owner's own screens. Nothing is changed."""
    with _store() as store, _refusals():
        listed = _part("files").list_files(_folder_of(store, payload.get("workspace_id")))
        versions = _part("versions")
        kept = _part("books").Books(store).setting(versions.stars_key(payload.get("workspace_id")))
        return {**listed, "starred": versions.stars(kept)}


@router.post("/folders/file/read")
def read_a_file(payload: dict = Body(...)) -> dict:
    """One file of a Workspace's folder, to read on screen."""
    with _store() as store, _refusals():
        answer = _part("files").read_file(_folder_of(store, payload.get("workspace_id")), payload.get("path"))
        # Stage 4, phase 3: the version opened, sent back with a save (`notes.owner_writes`).
        return {**answer, "opened": _part("notes").fingerprint(answer.get("text"))}


@router.post("/folders/file/write")
def write_a_file(payload: dict = Body(...)) -> dict:
    """A file of a Workspace's folder, written by the Owner himself: a new one, or a change he typed."""
    with _store() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        path = payload.get("path")
        # Stage 4, phase 3: a note Joyfillia wrote, changed here, counts at once as the Owner's own hand,
        # when the version he opened is the one Joyfillia wrote. It is asked first, before the file is kept below:
        # keeping it can push out the oldest version, and that one, put back, must still be known (brief 320).
        notes = _part("notes")
        with notes.owner_writes(store, payload.get("workspace_id"), path, payload.get("text"), payload.get("opened")):
            if isinstance(path, str) and path.strip():
                try:
                    # What the file held is kept before it is written, so the Owner can go back to it.
                    _part("versions").keep(_folder(), payload.get("workspace_id"), folder, str(Path(folder) / path.strip()))
                except Exception:
                    pass  # a version that cannot be kept must not stop the Owner's own change
            _part("files").write_file(folder, path, payload.get("text"), new=payload.get("new") is True)
        answer = _part("files").read_file(folder, path)
        return {**answer, "opened": notes.fingerprint(answer.get("text"))}


@router.post("/folders/file/versions")
def versions_of_a_file(payload: dict = Body(...)) -> dict:
    """The earlier versions of one file of a Workspace's folder, newest first."""
    with _store() as store, _refusals():
        _folder_of(store, payload.get("workspace_id"))
        return {"versions": _part("versions").listed(_folder(), payload.get("workspace_id"), payload.get("path"))}


@router.post("/folders/file/version")
def one_version_of_a_file(payload: dict = Body(...)) -> dict:
    """One earlier version of a file, to read."""
    with _store() as store, _refusals():
        _folder_of(store, payload.get("workspace_id"))
        return _part("versions").read(_folder(), payload.get("workspace_id"), payload.get("path"), payload.get("version"))


@router.post("/folders/file/star")
def star_a_file(payload: dict = Body(...)) -> dict:
    """Star a file of a Workspace's folder, or take its star away."""
    with _store() as store, _refusals():
        _folder_of(store, payload.get("workspace_id"))
        versions, books = _part("versions"), _part("books").Books(store)
        key = versions.stars_key(payload.get("workspace_id"))
        now = versions.starred(versions.stars(books.setting(key)), payload.get("path"), payload.get("starred"))
        books.set_setting(key, json.dumps(now) if now else None)
        return {"starred": now}


def _give_history(store: Any, workspace_id: Any) -> bool:
    """Give a Workspace's folder a history if it has none, with a first save of what is there, while nothing else
    changes the folder. Whether the save was made now."""
    folder = _folder_of(store, workspace_id)
    with _part("history_copies").one_at_a_time(folder):
        fresh = not os.path.lexists(os.path.join(folder, ".git"))
        made = _part("history").ensure_history(folder)
        if fresh:
            # Joyfillia made this history itself: the watch takes in what is in it, and holds none of it.
            _part("history_watch").taken_in(_part("books").Books(store), workspace_id)
    return made


@router.post("/folders/history/start")
def start_a_folders_history(payload: dict = Body(...)) -> dict:
    """Give a Workspace's folder a history if it has none, with a first save of what is there."""
    with _store() as store, _refusals():
        return {"made": _give_history(store, payload.get("workspace_id"))}


@router.post("/folders/history/changes")
def what_changed_in_a_folder(payload: dict = Body(...)) -> dict:
    """Each file changed, new or removed since the last save, with what the Agent that changed it said of it, where
    that is known (`own_words.py`). Nothing is changed, and no history is started."""
    with _store() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        changed = _part("history").changes(folder)
        return _part("history").as_shown(
            _part("own_words").beside(store, payload["workspace_id"], folder, changed, lambda: _names(store)))


@router.post("/folders/history/save")
def save_a_folder(payload: dict = Body(...)) -> dict:
    """Keep every change in a Workspace's folder as one save, with its line."""
    with _store() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        with _part("history_copies").one_at_a_time(folder):
            return {"save": _part("history").save(folder, payload.get("line"))}


@router.post("/folders/history/undo-all")
def undo_all_in_a_folder(payload: dict = Body(...)) -> dict:
    """Bring a Workspace's folder back to its last save. What is taken away is kept, to be brought back."""
    with _store() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        with _part("history_copies").one_at_a_time(folder):
            return _part("history").undo_all(folder)


@router.post("/folders/history/bring-back")
def bring_back_what_was_undone(payload: dict = Body(...)) -> dict:
    """Bring back the files one Undo all took away. `seen`: the last save when the person was asked."""
    with _store() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        with _part("history_copies").one_at_a_time(folder):
            return _part("history").bring_back(folder, payload.get("kept"), payload.get("seen"))


@router.post("/folders/history/undone")
def what_was_undone_in_a_folder(payload: dict = Body(...)) -> dict:
    """What each Undo all took away in a Workspace's folder and nobody brought back or let go, newest first."""
    with _store() as store, _refusals():
        return _part("history").undone(_folder_of(store, payload.get("workspace_id")))


@router.post("/folders/history/let-go")
def let_go_of_what_was_undone(payload: dict = Body(...)) -> dict:
    """Stop keeping what one Undo all took away. Refused unless `yes` is true itself, the Owner's own answer."""
    with _store() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        with _part("history_copies").one_at_a_time(folder):
            return _part("history").let_go(folder, payload.get("kept"), payload.get("yes"))


@router.post("/folders/history/look-back")
def what_an_older_save_would_change(payload: dict = Body(...)) -> dict:
    """What bringing back an older save would do to a Workspace's folder, for the question. Nothing is changed."""
    with _store() as store, _refusals():
        return _part("history").look_back(_folder_of(store, payload.get("workspace_id")), payload.get("save"))


@router.post("/folders/history/back-to")
def bring_an_older_save_back(payload: dict = Body(...)) -> dict:
    """Make a Workspace's folder as it was at an older save, as changes not saved yet. Every save stays."""
    with _store() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        with _part("history_copies").one_at_a_time(folder):
            return _part("history").back_to(folder, payload.get("save"), payload.get("seen"))


@router.post("/folders/history/saves")
def saves_of_a_folder(payload: dict = Body(...)) -> dict:
    """The saves of a Workspace's folder, newest first, each saying whether it is only on this computer."""
    with _store() as store, _refusals():
        return _part("history").saves(_folder_of(store, payload.get("workspace_id")), payload.get("most", 50))


@router.post("/folders/history/online/status")
def online_copy_of_a_folder(payload: dict = Body(...)) -> dict:
    """Whether a Workspace's folder has an online copy: a remote its current branch follows. Nothing
    is reached over the network."""
    with _store() as store, _refusals():
        return _part("history_online").status(_folder_of(store, payload.get("workspace_id")))


@router.post("/folders/history/online/get-latest")
def get_the_latest(payload: dict = Body(...)) -> dict:
    """Bring in what others shared to the folder's online copy. A clash changes nothing and comes back
    with both versions of each clashing file. Only the app's own calls reach this door: the engine
    turns away any call without its credentials, an Agent's included."""
    with _store() as store, _refusals():
        return _part("history_online").get_latest(_folder_of(store, payload.get("workspace_id")))


@router.post("/folders/history/online/share")
def share_the_saves(payload: dict = Body(...)) -> dict:
    """Send the saves only on this computer to the folder's online copy: the current branch only.
    Only the Owner's own press reaches this door; an Agent that shares from its terminal asks first
    on the Approvals screen. What may hold a key is asked about first (`ask`) and nothing is sent; `yes`
    is the id of that question."""
    with _store() as store, _refusals():
        return _part("history_online").share(_folder_of(store, payload.get("workspace_id")), payload.get("yes"))


# ── Ask for a review (stage 5, phase 14) ──


@router.post("/folders/history/online/review-address")
def review_address_of_a_folder(payload: dict = Body(...)) -> dict:
    """The address of the code-hosting site's page for a new review request, for the folder's current
    branch, or none. Nothing is reached over the network; the app opens the address itself."""
    with _store() as store, _refusals():
        return _part("history_online").review_address(_folder_of(store, payload.get("workspace_id")))


@router.post("/folders/history/copies/make")
def make_a_copy_of_a_folder(payload: dict = Body(...)) -> dict:
    """A copy of a Workspace's folder for one worker, inside the folder. With a `line`, unsaved
    changes are saved first; without one they refuse the copy."""
    with _store() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        return {"copy": _part("history_copies").make_copy(folder, payload.get("name"), payload.get("line"))}


@router.post("/folders/history/copies/list")
def copies_of_a_folder(payload: dict = Body(...)) -> dict:
    """The copies of a Workspace's folder, each with whose it is (None: nobody's), its work not yet merged, its age and
    its size, and those the engine put away. A size not counted within a second is told at a later asking."""
    with _store() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        found = _part("history_copies").copies(folder, sizes_within=1.0)
        every = [*found["copies"], *found.get("archived", [])]
        whose = _part("session_copies").whose(_part("books").Books(store), payload["workspace_id"], folder, [one["name"] for one in every])
        for one in every:
            one["whose"] = whose.get(one["name"])
        return found


@router.post("/folders/history/copies/bring-back")
def bring_an_archived_copy_back(payload: dict = Body(...)) -> dict:
    """Make again a copy the engine put away, by its id in the list. The history check looks first, and then takes in
    only what the copy made."""
    with _store_then_trust() as store, _refusals():
        folder, books, watch = _folder_of(store, payload.get("workspace_id")), _part("books").Books(store), _part("history_watch")
        watch.before(books, agent="", tool="a copy brought back", unwatched=False, redact=lambda text: text, note=lambda *_: None)
        copy = _part("history_copies").bring_back_copy(folder, payload.get("id"))
        watch.taken_in(books, payload["workspace_id"], only=[os.path.join(folder, ".git", "worktrees", copy["name"]), copy["path"]])
        return {"copy": copy}


@router.post("/folders/history/copies/merge")
def merge_a_copy_back(payload: dict = Body(...)) -> dict:
    """Merge one copy into its Workspace's folder, then remove it. A clash changes nothing and comes
    back with both versions of each clashing file."""
    with _store_then_trust() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        return _part("history_copies").merge_copy(folder, payload.get("name"), payload.get("line"))


@router.post("/folders/history/copies/throw-away")
def throw_a_copy_away(payload: dict = Body(...)) -> dict:
    """Remove a copy that is nobody's, with its work. Refused unless `yes` is true itself, the Owner's own answer,
    and for a Session's or a worker's copy, which goes through its own door."""
    with _store_then_trust() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        return _part("session_copies").throw_away_nobodys(
            folder, payload.get("name"), payload.get("yes"), workspace_id=payload["workspace_id"], books=_part("books").Books(store))


# ── a Session on its own copy (brief 040) ────────────────────────────────────


@router.post("/sessions/copies/make")
def make_a_copy_for_a_session(payload: dict = Body(...)) -> dict:
    """The Owner chose "On a copy" under a new Session's message box: a copy of the Workspace's folder,
    named by the add-on, for that Session to work in. A folder with no history is given one first, and
    unsaved changes are saved first, so the copy starts from them. The Workspace is named by its id, or
    by the new Session's folder, which must be that Workspace's folder itself."""
    with _store() as store, _refusals():
        workspace_id = payload.get("workspace_id")
        if workspace_id is None and isinstance(payload.get("folder"), str):
            asked = payload["folder"]
            workspace_id = next((found.id for found in store.workspaces()
                                 if found.folder and _part("history_copies")._same(found.folder, asked)), None)
        folder = _folder_of(store, workspace_id)
        books = _part("books").Books(store)
        watch = _part("history_watch")
        fresh = not os.path.lexists(os.path.join(folder, ".git"))

        def look() -> None:
            if fresh:  # Joyfillia made this history itself a moment ago: nothing in it is held
                watch.taken_in(books, workspace_id)
            watch.before(books, agent="", tool="session copy", unwatched=False, redact=lambda text: text, note=lambda *_: None)

        made = _part("session_copies").make(
            folder, books=books, look=look, taken_in=lambda places: watch.taken_in(books, workspace_id, only=places),
        )
        return {"copy": made}


@router.post("/sessions/copies/drop-unused")
def drop_an_unused_sessions_copy(payload: dict = Body(...)) -> dict:
    """The Owner went back to "In the folder" before the new Session's first message. Its copy, named by
    its own folder, is removed only when nothing in it can be lost; otherwise it is kept."""
    with _store_then_trust() as store, _refusals():
        asked = payload.get("copy")
        spaces = [(found.name, found.folder) for found in store.workspaces() if found.folder]
        copy = _part("folder").session_copy(asked, spaces) if isinstance(asked, str) else None
        if copy is None:
            raise LookupError("There is no Session's copy there.")
        folder = next((found for _, found in spaces if _part("history_copies")._same(found, os.path.dirname(os.path.dirname(copy)))), None)
        if folder is None:
            raise LookupError("There is no Session's copy there.")
        return _part("session_copies").drop_unused(folder, os.path.basename(copy), books=_part("books").Books(store))


@router.post("/sessions/copies/bound")
def the_copy_a_session_is_held_to(payload: dict = Body(...)) -> dict:
    """The copy one of these Sessions is held to, with its Workspace, or None: what the strip above a
    Session's box shows, wherever its Agent works now (review 077, finding 4). Reads only."""
    asked = payload.get("session_ids")
    if not isinstance(asked, list) or not asked or len(asked) > 8 or not all(isinstance(one, str) and one for one in asked):
        return {"copy": None}
    with _store() as store:
        spaces = [(found.id, found.folder) for found in store.workspaces() if found.folder]
        return {"copy": _part("session_copies").bound_copy(_part("books").Books(store), asked, spaces)}


def _session_merge_key(workspace_id: object, name: object) -> str:
    """The long act (`long_acts`) of one Session copy's Merge into the folder, in this data folder."""
    return f"session merge:{_folder()}:{workspace_id}:{name}"


def _session_merge_now(workspace_id: object, name: object, line: object) -> dict:
    """Merge into the folder, on its own thread, with a store of its own."""
    with _store_then_trust() as store:
        return _part("session_copies").merge(_folder_of(store, workspace_id), name, line, books=_part("books").Books(store))


@router.post("/sessions/copies/merge")
def merge_a_sessions_copy(payload: dict = Body(...)) -> dict:
    """"Merge into the folder": the Session's copy is merged as a team's copy is. It may take longer than the window
    waits for a call (brief 386), so it is started here and this answers at once; its end is read from
    `/sessions/copies/merge/state`. A second press while it goes on is refused in words and starts nothing."""
    with _store() as store, _refusals():
        sessions, workspace_id = _part("session_copies"), payload.get("workspace_id")
        name = sessions.may_merge(_folder_of(store, workspace_id), payload.get("name"), books=_part("books").Books(store))
        run = _part("long_acts").start(
            _session_merge_key(workspace_id, name), lambda: _session_merge_now(workspace_id, name, payload.get("line")),
            busy=sessions.MERGING, problem=lambda error: _merge_problem(error, "merge into the folder"),
        )
    return {"run": run, "going": True}


@router.post("/sessions/copies/merge/state")
def the_merge_of_a_sessions_copy(payload: dict = Body(...)) -> dict:
    """How far the last Merge into the folder of a copy is (`long_acts.state`), None when this program knows of none:
    only to the Session the copy is bound to, named as `/sessions/copies/bound` takes it. A clash comes back in it
    with both versions of each clashing file."""
    bound = the_copy_a_session_is_held_to(payload)["copy"]
    with _refusals():
        if bound is None or (bound["name"], bound["workspace_id"]) != (payload.get("name"), payload.get("workspace_id")):
            raise LookupError(_part("session_copies").NOT_THIS_SESSIONS)
    return {"merge": _part("long_acts").state(_session_merge_key(bound["workspace_id"], bound["name"]))}


@router.post("/sessions/copies/keep-folders")
def keep_the_folders_version_for_a_session(payload: dict = Body(...)) -> dict:
    """After a clash, "Keep the folder's version": written into the Session's copy only."""
    with _store() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        return _part("session_copies").keep_folders(folder, payload.get("name"), payload.get("paths"), books=_part("books").Books(store))


@router.post("/sessions/copies/throw-away")
def throw_a_sessions_copy_away(payload: dict = Body(...)) -> dict:
    """"Throw it away": refused unless `yes` is true itself, the Owner's own answer."""
    with _store_then_trust() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        return _part("session_copies").throw_away(folder, payload.get("name"), payload.get("yes"), books=_part("books").Books(store))


# ── spending, Budgets and Approval requests ──────────────────────────────────


def _now() -> str:
    return _part("store").utc_now()


def _before(moment: str, seconds: int) -> str:
    """The UTC time `seconds` before `moment`."""
    from datetime import datetime, timedelta

    at = datetime.strptime(moment, "%Y-%m-%dT%H:%M:%SZ") - timedelta(seconds=seconds)
    return at.strftime("%Y-%m-%dT%H:%M:%SZ")


# A request cannot wait longer than the day an Agent is given, plus a little for clocks.
_LONGEST_WAIT_S = 86400 + 300


def _budgets(budgets: Any) -> dict:
    return {"company_per_day": budgets.company_per_day, "agent_per_day": budgets.agent_per_day}


@router.get("/spend")
def spend(today_from: str = Query(...)) -> dict:
    """What was spent since `today_from` (the Owner's local midnight, as UTC), against the Budgets."""
    budget = _part("budget")
    with _store() as store:
        books = _part("books").Books(store)
        spent, budgets = books.spent(since=today_from), budget.read_budgets(books.setting)
        plan = _part("plan")
        plan_runs = {"limit": plan.read_runs(books.setting), "used": books.plan_runs(since=today_from, provider=plan.PROVIDER)}
    agents = sorted(set(_part("attach").agent_homes(_root())) | set(spent.by_agent))
    paused = {agent: budget.reached(agent, spent, budgets) for agent in agents}
    company = next((found for found in paused.values() if found and found.which == "company"), None)
    if company is None and budgets.company_per_day is not None and spent.company >= budgets.company_per_day:
        company = budget.Reached("company", budgets.company_per_day, spent.company)
    return {
        "company": spent.company,
        "by_agent": spent.by_agent,
        "unpriced_calls": spent.unpriced_calls,
        "unpriced_models": list(spent.unpriced_models),
        "unpriced_by_agent": spent.unpriced_by_agent,
        "on_plan_calls": spent.on_plan_calls,
        "on_plan_by_agent": spent.on_plan_by_agent,
        "budgets": _budgets(budgets),
        "reached": None if company is None else asdict(company),
        "paused_agents": [agent for agent, found in paused.items() if found],
        "plan_runs": plan_runs,
    }


@router.put("/budgets")
def set_budgets(change: dict = Body(...)) -> dict:
    """Change one Budget or both. A key left out is not changed; null means no limit."""
    budget = _part("budget")
    keys = {"company_per_day": budget.COMPANY_KEY, "agent_per_day": budget.AGENT_KEY}
    plan = _part("plan")
    with _refusals():
        # Every amount is checked before any is kept: one refused amount changes neither Budget.
        kept = {key: budget.store_value(budget.checked_amount(change[name])) for name, key in keys.items() if name in change}
        if "plan_runs_per_day" in change:
            runs = plan.checked_runs(change["plan_runs_per_day"])
            kept[plan.RUNS_KEY] = "" if runs is None else str(runs)
    with _store() as store:
        books = _part("books").Books(store)
        for key, value in kept.items():
            books.set_setting(key, value)
        return {"budgets": _budgets(budget.read_budgets(books.setting)), "plan_runs_per_day": plan.read_runs(books.setting)}


@router.get("/approvals")
def approvals(today_from: str = Query(...)) -> dict:
    """Everything that waits for the Owner, oldest first, and what was decided or lost since `today_from`."""
    guard = _part("guard")
    with _store() as store:
        books = _part("books").Books(store)
        try:
            # Whatever was asked before this engine started can no longer be answered.
            guard.lose_stale_requests(books, None, guard.STARTED_AT)
            # And nothing waits longer than the longest wait: whatever did was never answerable.
            books.lose_waiting(asked_before=_before(_now(), _LONGEST_WAIT_S), outcome="timed_out")
        except Exception:
            pass  # the list is still worth showing; the next call tries again
        waiting = books.requests(waiting=True, limit=_MAX_LIST)
        decided = books.requests(waiting=False, since=today_from, limit=_MAX_LIST)
        holds = books.holds()
        walls = _part("worker_wall").cards(books)
    # `hold`, on a hold only: a card for what appeared in a folder's hidden history, answered
    # through /history-holds and not by the engine. `wall` too, on a card of the wall around a team's
    # worker (`worker_wall`): answered the same way, and shown as its own kind of card.
    def listed(request: Any) -> dict:
        if request.id not in holds:
            return asdict(request)
        return {**asdict(request), "hold": True, "wall": True} if request.id in walls else {**asdict(request), "hold": True}

    return {"waiting": [listed(request) for request in waiting], "decided": [listed(request) for request in decided]}


@router.post("/history-holds/{request_id}")
def answer_a_history_hold(request_id: int, payload: dict = Body(...)) -> dict:
    """The Owner's answer to a card for what an Agent added to a folder's hidden history, already out
    of action: "keep" puts it back, "remove" deletes it. Only what Joyfillia itself recorded is touched."""
    with _store() as store, _refusals():
        return _part("history_watch").answer(_part("books").Books(store), request_id, payload.get("choice"))


# ── the Company and its Agents ───────────────────────────────────────────────


def _staff(store: Any) -> Any:
    return _part("staff").Staff(_part("attach").agent_homes(_root()), _part("books").Books(store))


@router.get("/company")
def company() -> dict:
    with _store() as store:
        return {"company": asdict(_staff(store).company())}


@router.put("/company")
def set_company(change: dict = Body(...)) -> dict:
    """Change the Company's name, the Owner's name, or the address Agents email the Owner at.
    A key left out is not changed; an empty one is cleared."""
    names = {key: "" if change[key] is None else change[key] for key in ("name", "owner", "owner_email") if key in change}
    if not names:
        raise HTTPException(status_code=422, detail="Nothing to change.")
    with _store() as store, _refusals():
        return {"company": asdict(_staff(store).set_company(**names))}


@router.get("/setup")
def setup() -> dict:
    """Whether the Owner has been through JoyBot's first run."""
    with _store() as store:
        return {"done": _staff(store).setup_done()}


@router.put("/setup")
def set_setup(change: dict = Body(...)) -> dict:
    done = change.get("done")
    if not isinstance(done, bool):
        raise HTTPException(status_code=422, detail="Setup is done or it is not.")
    with _store() as store:
        return {"done": _staff(store).set_setup_done(done)}


@router.get("/staff")
def staff() -> dict:
    """Every Agent with the name, role and character the Owner gave it."""
    with _store() as store:
        return {"staff": [asdict(member) for member in _staff(store).all()]}


@router.post("/staff/soul")
def soul_for_a_hire(asked: dict = Body(...)) -> dict:
    """What an Agent about to be hired is to be told about itself, so it has it before its first message."""
    with _store() as store, _refusals():
        return {"text": _staff(store).soul_for(asked.get("name"), asked.get("role"))}


@router.get("/staff/{agent_id}/soul")
def soul(agent_id: str) -> dict:
    """What that Agent is to be told about itself, for the desktop to hand to Hermes. `replace` is
    false when the text the Agent has now is the Owner's own writing, which is never written over."""
    identity = _part("identity")
    with _store() as store:
        text = _staff(store).soul(agent_id)
    if text is None:
        raise HTTPException(status_code=404, detail=f"There is no Agent {agent_id}.")
    try:
        path = _part("attach").agent_homes(_root())[agent_id] / "SOUL.md"
        current = path.read_text(encoding="utf-8") if path.is_file() else ""
    except Exception:
        # A text that cannot be read cannot be judged, so it is left alone.
        return {"text": text, "replace": False, "current": False}
    return {"text": text, "replace": identity.may_replace(current), "current": identity.same(current, text)}


@router.post("/agents/attach")
def attach_agents() -> dict:
    """Give every Agent the add-on and the setting that selects it. Safe to call at any time."""
    attach = _part("attach")
    installed = _root() / "plugins" / attach.ADDON_NAME
    if not (installed / "__init__.py").is_file():
        raise HTTPException(status_code=503, detail="The Brain add-on is not installed in the data folder.")
    report = attach.attach_all(_root(), installed, write_setting=lambda home: attach.write_agent_settings(home))
    try:
        # Read by the engine when it next starts: how many Tasks may run at once, and no Hermes first run.
        attach.write_company_settings(_root(), memory_gb=attach.installed_memory_gb())
    except Exception:
        pass  # the Agents are attached all the same; the installer writes these too
    _give_plan_starter(attach)
    return {"attached": report.attached, "unchanged": report.unchanged, "failed": report.failed}


def _give_plan_starter(attach) -> None:
    """The plan's starter is written again (the program may have moved), and Agents on the plan that
    name no program get it: an Agent put on the plan by an earlier version names none. An Agent that
    names another program (the reads-only starter) keeps it. What cannot be written leaves the Agent
    as it is: its Sessions go on, and its board Tasks do not start (see the guard)."""
    plan = _part("plan")
    try:
        homes = [home for home in attach.agent_homes(_root()).values() if plan.on_plan(attach.read_settings(home))]
    except Exception:
        return
    if homes:
        try:
            # Written again with the lock they have, so that the settings of an earlier version get today's,
            # Joyfillia's small server for a Session among them (brief 026). What cannot be written stays.
            plan.write_settings(_folder(), lock=plan.lock_of(_folder()) or plan.WORKS_IN_FOLDER)
        except Exception:
            pass
    try:
        starter = plan.plan_starter_or_none(_folder()) if homes else None
    except Exception:
        return
    if not starter:
        return

    def edit(settings: dict) -> bool:
        model = settings.get("model") if isinstance(settings.get("model"), dict) else None
        if not plan.on_plan(settings) or model.get("codex_bin"):
            return False
        settings["model"] = {**model, "codex_bin": starter}
        return True

    for home in homes:
        try:
            attach.edit_settings(home, edit)
        except Exception:
            pass  # this Agent's Tasks wait for the next start; the others still get theirs


@router.get("/agents/email")
def agents_email() -> dict:
    """The Agents whose own settings give them their email (AgentMail as a connected app)."""
    attach = _part("attach")
    connected = []
    for agent, home in sorted(attach.agent_homes(_root()).items()):
        try:
            if attach.read_email(home):
                connected.append(agent)
        except Exception:
            continue  # settings that cannot be read give no email
    return {"connected": connected}


@router.put("/agents/{agent_id}/email")
def set_agent_email(agent_id: str, change: dict = Body(...)) -> dict:
    """Give one Agent its email tools, or take them away. The key itself is not JoyBot's to see:
    the settings name it, and Hermes reads it from that Agent's own key file."""
    connected = change.get("connected")
    if not isinstance(connected, bool):
        raise HTTPException(status_code=422, detail="Email is connected or it is not.")
    attach = _part("attach")
    home = attach.agent_homes(_root()).get(agent_id)
    if home is None:
        raise HTTPException(status_code=404, detail="There is no such Agent.")
    try:
        changed = attach.write_email(home, connected=connected)
    except Exception:
        raise HTTPException(status_code=503, detail="That Agent's settings could not be written.") from None
    return {"agent": agent_id, "connected": connected, "changed": changed}


@router.post("/keys/check")
def check_a_key(payload: dict = Body(...)) -> dict:
    """Ask the provider whether it knows a model key, before the key is kept. The key goes to that
    provider and nowhere else: it is not written down, and not put in any answer or note."""
    with _refusals():
        try:
            return {"result": _part("keycheck").check(payload.get("provider"), payload.get("key"))}
        except LookupError as unknown:
            raise ValueError(str(unknown)) from None


def _kept_key(names: tuple[str, ...]) -> str | None:
    """The Company's key under the first of those names that is set, as the engine itself reads it: from the
    Vault through the same source the engine reads (stage 5, phase 7), then from the old file.
    It leaves this file only towards its own provider."""
    in_vault = _part("vault_keys").kept_key(_root(), names)
    if in_vault is not None:
        return in_vault or None  # "": a line the Vault's key must beat could not be taken out, so no key
    from hermes_cli.config import get_env_value_prefer_dotenv
    from hermes_constants import reset_hermes_home_override, set_hermes_home_override

    token = set_hermes_home_override(str(_root()))
    try:
        for name in names:
            value = get_env_value_prefer_dotenv(name)
            if value and value.strip():
                return value.strip()
        return None
    finally:
        reset_hermes_home_override(token)


@router.get("/keys")
def model_keys(today_from: str = Query(..., description="Local midnight, as a UTC time."), fresh: bool = False) -> dict:
    """The model providers the Company has a key for: whether each key still answers, which Agents
    think on it, and what it cost today. No key is in the answer."""
    keycheck = _part("keycheck")
    thinking = _thinking(_part("attach").agent_homes(_root()))
    with _store() as store:
        spent = _part("books").Books(store).spent_by_provider(since=today_from)
    found = []
    for provider_id, provider in keycheck.PROVIDERS.items():
        try:
            state = keycheck.state(provider_id, _kept_key(provider.key_names), fresh=fresh)
        except Exception:
            state = keycheck.UNCHECKED
        if state == "none":
            continue
        names = {provider_id, *provider.spend_names}
        found.append({
            "id": provider_id, "name": provider.name, "state": state,
            "agents": sorted(agent for agent, how in thinking.items() if how["on"] == "key" and how["provider"] in names),
            "spent_today": sum(amount for name, amount in spent.items() if name in names),
        })
    return {"providers": found, "known": [{"id": key, "name": value.name, "key_name": value.key_names[0]} for key, value in keycheck.PROVIDERS.items()]}


@router.get("/agents/{agent_id}/reads-only")
def reads_only(agent_id: str) -> dict:
    """Whether the Owner set this Agent to read only: it then changes nothing (see the guard)."""
    key = _part("guard").reads_only_key(agent_id)
    with _store() as store:
        return {"agent": agent_id, "reads_only": _part("books").Books(store).setting(key) == "1"}


@router.put("/agents/{agent_id}/reads-only")
def set_reads_only(agent_id: str, change: dict = Body(...)) -> dict:
    wanted = change.get("reads_only")
    if not isinstance(wanted, bool):
        raise HTTPException(status_code=422, detail="An Agent reads only or it does not.")
    if agent_id not in _part("attach").agent_homes(_root()):
        raise HTTPException(status_code=404, detail="There is no such Agent.")
    attach, plan = _part("attach"), _part("plan")
    home = attach.agent_homes(_root())[agent_id]
    key = _part("guard").reads_only_key(agent_id)
    # An Agent on the plan is held by its program's own lock: the guard sees none of its steps.
    try:
        if plan.on_plan(attach.read_settings(home)):
            starter = plan.reads_only_starter(_folder()) if wanted else plan.plan_starter_or_none(_folder())
            attach.edit_settings(home, lambda settings: plan.set_reads_only(settings, starter))
    except Exception:
        raise HTTPException(status_code=503, detail="That Agent's lock could not be changed.") from None
    with _store() as store:
        _part("books").Books(store).set_setting(key, "1" if wanted else None)
    return {"agent": agent_id, "reads_only": wanted}


_MOST_MODELS = 300


def _list_price(model: str, provider: str) -> dict | None:
    """The engine's own list price of a model, in dollars for a million tokens in and out. None
    when it knows none: never shown as $0."""
    from agent.usage_pricing import get_pricing_entry

    entry = get_pricing_entry(model, provider=provider)
    if entry is None or entry.input_cost_per_million is None or entry.output_cost_per_million is None:
        return None
    if getattr(entry, "source", "") in ("none", "subscription_included"):
        return None
    return {"in": float(entry.input_cost_per_million), "out": float(entry.output_cost_per_million)}


@router.post("/models/prices")
def model_prices(asked: dict = Body(...)) -> dict:
    """What each of those models costs at its provider's list price, for the model picker."""
    provider, models = asked.get("provider"), asked.get("models")
    if not isinstance(provider, str) or not isinstance(models, list) or not all(isinstance(model, str) for model in models):
        raise HTTPException(status_code=422, detail="Prices are asked for a provider and a list of models.")
    prices: dict[str, dict | None] = {}
    for model in models[:_MOST_MODELS]:
        try:
            prices[model] = _list_price(model, provider)
        except Exception:
            prices[model] = None
    return {"prices": prices}


# ── AI accounts: the Owner's own plans ───────────────────────────────────────

_PLAN_OFF = "The ChatGPT plan is switched off for this Company."
_NO_PROGRAM = "Codex is not on this computer."
_NOT_SIGNED_IN = "Sign in to ChatGPT first."
_NO_KEY_MODEL = "{agent} has no model on a key to go back to. Add a key first."


def _thinking(homes: dict[str, Path]) -> dict[str, dict]:
    """How each Agent thinks, read from its own settings."""
    attach, plan = _part("attach"), _part("plan")
    found: dict[str, dict] = {}
    for agent, home in homes.items():
        try:
            settings = attach.read_settings(home)
        except Exception:
            continue  # an Agent whose settings cannot be read is left out, not guessed at
        model = settings.get("model") if isinstance(settings.get("model"), dict) else {}
        found[agent] = {
            "on": "plan" if plan.on_plan(settings) else "key",
            "model": plan.model_of(settings),
            "provider": str(model.get("provider") or ""),
        }
    return found


@router.get("/plans")
def plans(today_from: str = Query(..., description="Local midnight, as a UTC time."), fresh: bool = False) -> dict:
    """The vendors' programs on this computer, and who thinks on what. Nothing here starts a turn."""
    plan = _part("plan")
    homes = _part("attach").agent_homes(_root())
    thinking = _thinking(homes)
    with _store() as store:
        books = _part("books").Books(store)
        spent, handed = books.spent(since=today_from), books.handoffs_since(today_from)
        off = {name: plan.off(books, name) is not None for name in plan.PROGRAMS}
        # No new Agent starts on a program that is switched off, by the Owner or by the service's notice.
        new_agents = "plan" if books.setting(plan.NEW_AGENTS_KEY) == "1" and not off[plan.CODEX] else "key"
        held = {name: plan.off_by_notice(books, name) for name in plan.PROGRAMS}
        notice = {name: {} if found is None else {"notice": found.sentence} for name, found in held.items()}
    programs = {name: asdict(plan.looked(name, _folder(), fresh=fresh)) for name in plan.PROGRAMS}
    on_plan = sorted(agent for agent, how in thinking.items() if how["on"] == "plan")
    return {
        "codex": {
            **programs[plan.CODEX], "off": off[plan.CODEX], **notice[plan.CODEX], "signing_in": plan.sign_in_state(),
            "lock": plan.lock_of(_folder()), "agents": on_plan,
            "runs_today": sum(spent.on_plan_by_agent.get(agent, 0) for agent in on_plan),
            "runs_by_agent": {agent: spent.on_plan_by_agent.get(agent, 0) for agent in on_plan},
            "handoffs_today": handed.get(plan.CODEX, 0),
        },
        "claude": {**programs[plan.CLAUDE], "off": off[plan.CLAUDE], **notice[plan.CLAUDE],
                   "handoffs_today": handed.get(plan.CLAUDE, 0)},
        "agents": thinking,
        "new_agents": new_agents,
    }


@router.get("/plans/runs")
def runs_of_a_conversation(session_id: str = Query(..., min_length=1, max_length=200)) -> dict:
    """When each run on the plan started in one conversation, so its replies can say "on your plan"."""
    plan = _part("plan")
    with _store() as store:
        return {"runs": _part("books").Books(store).plan_run_times(session_id=session_id, provider=plan.PROVIDER)}


@router.post("/plans/codex/sign-in")
def sign_in_to_the_plan() -> dict:
    """Start the program's own sign-in in Joyfillia's own folder: its page opens in the Owner's
    browser. The sign-in never passes through here."""
    plan = _part("plan")
    try:
        started = plan.start_sign_in(_folder())
    except Exception:
        raise HTTPException(status_code=503, detail="The sign-in could not be started.") from None
    if not started:
        raise HTTPException(status_code=409, detail=_NO_PROGRAM)
    return {"signing_in": plan.sign_in_state()}


@router.post("/plans/codex/sign-in/cancel")
def cancel_the_sign_in() -> dict:
    plan = _part("plan")
    plan.cancel_sign_in()
    return {"signing_in": plan.sign_in_state()}


def _to_key(agent: str, home: Path, books: Any, fallback: dict | None) -> bool:
    """Put one Agent back on its model on a key. False when it was not on the plan."""
    attach, plan = _part("attach"), _part("plan")
    if not plan.on_plan(attach.read_settings(home)):
        return False
    kept = books.setting(plan.before_key(agent))
    try:
        back = json.loads(kept) if kept else None
    except ValueError:
        back = None
    if not isinstance(back, dict):
        back = fallback
    if not attach.edit_settings(home, lambda settings: plan.to_key(settings, back)):
        raise HTTPException(status_code=409, detail=_NO_KEY_MODEL.format(agent=agent))
    books.set_setting(plan.before_key(agent), None)
    return True


def _key_model(homes: dict[str, Path], books: Any) -> dict | None:
    """The first Agent's model on a key: what an Agent goes back to that never had one of its own.
    While the first Agent thinks on the plan itself, it is the model that was kept aside for it."""
    attach, plan = _part("attach"), _part("plan")
    try:
        settings = attach.read_settings(homes["default"])
    except Exception:
        return None
    model = settings.get("model")
    if isinstance(model, dict) and not plan.on_plan(settings) and model.get("default"):
        return dict(model)
    try:
        kept = json.loads(books.setting(plan.before_key("default")) or "null")
    except ValueError:
        kept = None
    return kept if isinstance(kept, dict) and kept.get("default") else None


def _everyone_to_key(books: Any) -> list[str]:
    homes = _part("attach").agent_homes(_root())
    fallback = _key_model(homes, books)
    return [agent for agent, home in homes.items() if _to_key(agent, home, books, fallback)]


@router.post("/plans/codex/take-out")
def take_joyfillia_out() -> dict:
    """Sign out of the plan's program and remove Joyfillia's own folder for it. Every Agent that
    thought on the plan goes back to its model on a key first."""
    plan = _part("plan")
    with _store() as store:
        books = _part("books").Books(store)
        moved = _everyone_to_key(books)
        books.set_setting(plan.NEW_AGENTS_KEY, None)
    plan.take_out(_folder())
    return {"moved": moved}


@router.put("/plans/{program}/off")
def switch_a_program(program: str, change: dict = Body(...)) -> dict:
    """Switch one vendor's program off, or on again, for the whole Company. Off: no hand-off to it
    starts, and no Agent thinks on its plan."""
    plan = _part("plan")
    off = change.get("off")
    if program not in plan.PROGRAMS:
        raise HTTPException(status_code=404, detail="There is no such program.")
    if not isinstance(off, bool):
        raise HTTPException(status_code=422, detail="A program is switched off or it is not.")
    with _store() as store:
        books = _part("books").Books(store)
        held = plan.off_by_notice(books, program)
        if not off and held is not None:  # the service's notice is for everyone: it is not the Owner's to lift
            raise HTTPException(status_code=409, detail=held.sentence)
        moved = _everyone_to_key(books) if off and program == plan.CODEX else []
        if off and program == plan.CODEX:
            books.set_setting(plan.NEW_AGENTS_KEY, None)
        books.set_setting(plan.off_key(program), "1" if off else None)
    return {"program": program, "off": off, "moved": moved}


def _plan_usable(books: Any) -> None:
    """Refuses, in words for the screen, when no Agent can think on the plan right now."""
    plan = _part("plan")
    switched = plan.off(books, plan.CODEX)
    if switched is not None:
        raise HTTPException(status_code=409, detail=_PLAN_OFF if switched.by == plan.OWNER else switched.sentence)
    found = plan.looked(plan.CODEX, _folder(), fresh=True)
    if not found.installed:
        raise HTTPException(status_code=409, detail=_NO_PROGRAM)
    if not found.signed_in:
        raise HTTPException(status_code=409, detail=_NOT_SIGNED_IN)


@router.put("/agents/{agent_id}/thinks")
def set_how_an_agent_thinks(agent_id: str, change: dict = Body(...)) -> dict:
    """Make one Agent think on the ChatGPT plan, or on its model on a key again. It takes effect
    with the Agent's next Session."""
    attach, plan = _part("attach"), _part("plan")
    on = change.get("on")
    if on not in ("plan", "key"):
        raise HTTPException(status_code=422, detail="An Agent thinks on a plan or on a key.")
    homes = attach.agent_homes(_root())
    if agent_id not in homes:
        raise HTTPException(status_code=404, detail="There is no such Agent.")
    home = homes[agent_id]
    with _store() as store:
        books = _part("books").Books(store)
        if on == "key":
            _to_key(agent_id, home, books, _key_model(homes, books))
        else:
            _plan_usable(books)
            # Asked of the program: a name the plan does not offer would only fail in the Agent's first turn.
            model = plan.default_model(_folder())
            try:
                # Written again, so that a folder from an earlier version has today's settings.
                plan.write_settings(_folder())
                # An Agent the Owner set to read only keeps that on the plan, by its program's lock.
                reads = books.setting(_part("guard").reads_only_key(agent_id)) == "1"
                # Every Agent on the plan names a starter: only through it can a board Task report (brief 023).
                starter = plan.reads_only_starter(_folder()) if reads else plan.plan_starter_or_none(_folder())
            except Exception:
                raise HTTPException(status_code=503, detail="The settings of the plan's program could not be written.") from None
            kept: list[dict | None] = []

            def edit(settings: dict) -> bool:
                if plan.on_plan(settings):
                    return False
                kept.append(plan.to_plan(settings, model=model, starter=starter))
                return True

            if attach.edit_settings(home, edit) and kept and kept[0]:
                books.set_setting(plan.before_key(agent_id), json.dumps(kept[0]))
    return {"agent": agent_id, **_thinking({agent_id: home}).get(agent_id, {})}


@router.put("/plans/new-agents")
def set_how_a_new_agent_starts(change: dict = Body(...)) -> dict:
    plan = _part("plan")
    on = change.get("on")
    if on not in ("plan", "key"):
        raise HTTPException(status_code=422, detail="A new Agent starts on a plan or on a key.")
    with _store() as store:
        books = _part("books").Books(store)
        if on == "plan":
            _plan_usable(books)
        books.set_setting(plan.NEW_AGENTS_KEY, "1" if on == "plan" else None)
    return {"new_agents": on}


# ── Missions ─────────────────────────────────────────────────────────────────

_TEXT_PLAN_MAX = 20_000

# Why the Owner cannot decide a Mission that is in that state.
_NOT_YOURS = {
    "planning": "Mission {n} is not yours to decide yet: its Boss has not planned it.",
    "working": "Mission {n} is not yours to decide yet: its Tasks are not all done.",
    "in_review": "Mission {n} is not yours to decide yet: its Review has not ended.",
    "failed": "Mission {n} is not yours to decide: one of its Tasks failed. You can stop it.",
    "stopped": "Mission {n} was stopped. There is nothing to decide.",
    "accepted": "Mission {n} was already accepted.",
    "sent_back": "Mission {n} was already sent back to its Boss.",
}


def _board() -> Any:
    """The one file of the add-on that touches Hermes's task board, or None when it cannot be loaded."""
    try:
        return _part("board")
    except Exception:
        return None


def _mission_books(store: Any) -> Any:
    return _part("mission_books").MissionBooks(store)


def _may_run(store: Any) -> Any:
    """Whether an Agent's Budget for today is no longer reached: what sets a Task going again that
    was held back for one. Today is the PC's own day, as it is for the hook that held the Task back.
    The books are read once for the request, and only when a Task was held back."""
    from datetime import datetime

    budget, books, read = _part("budget"), _part("books").Books(store), {}

    def may_run(agent: str) -> bool:
        if not read:
            read["spent"] = books.spent(since=budget.start_of_day(datetime.now().astimezone()))
            read["budgets"] = budget.read_budgets(books.setting)
        return budget.reached(agent, read["spent"], read["budgets"]) is None

    return may_run


def _mission_fields(mission: Any) -> dict:
    kept = asdict(mission)
    kept.pop("lead_session", None)  # which conversation the Boss planned in is the add-on's own business
    return kept


def _task_fields(kept: Any, state: Any) -> dict:
    return {
        "position": kept.position, "title": kept.title, "agent": kept.agent, "kind": kept.kind, "what": kept.what,
        "finish_line": kept.finish_line, "after": list(kept.after), "copy": kept.copy, "copy_ended": kept.copy_ended,
        # None: the task board could not be read. Never a guess.
        "state": None if state is None else {
            "status": state.status, "started_at": state.started_at, "ended_at": state.ended_at, "result": state.result,
            "summary": state.summary, "files": list(state.files), "failed_reason": state.failed_reason,
            "paused_for": state.paused_for,
        },
    }


def _spent_fields(spent: Any) -> dict:
    return {
        "company": spent.company, "by_agent": spent.by_agent, "unpriced_calls": spent.unpriced_calls,
        "unpriced_models": list(spent.unpriced_models), "unpriced_by_agent": spent.unpriced_by_agent,
        "on_plan_calls": spent.on_plan_calls, "on_plan_by_agent": spent.on_plan_by_agent,
    }


def _folders(store: Any) -> dict:
    return {workspace.id: workspace.folder for workspace in store.workspaces() if workspace.folder}


def _kept_after_merge(folder: str | None, kept: Any) -> dict:
    """What a merged worker's copy was kept for, while it is still there: the names, and why in the history's own words
    ('' when the light look finds nothing: most often its files were in use). None for both otherwise. The screen asks
    every few seconds, so the copy is never walked here."""
    held = None
    if kept.copy_ended == "merged" and folder:
        with suppress(ValueError, OSError):  # a copy that cannot be read: nothing is said of it
            held = _part("history_copies").still_holds(folder, kept.copy)
    return {"kept_files": None if held is None else held.names()[:20], "kept_why": None if held is None else held.why()}


def _team_budget(books: Any, mission_id: int) -> dict | None:
    """A team's own Budget and what counts against it (brief 027). None for a team made before. One
    that cannot be read is shown reached, with no amount, as the guard holds its workers then."""
    budget = _part("budget")
    try:
        limit = books.budget(mission_id)
        if limit is None:
            return None
        dollars, runs = books.budget_spent(mission_id)
    except Exception:
        return {"limit": None, "spent": None, "runs": None, "reached": True}
    return {
        "limit": limit, "spent": round(dollars + runs * budget.RUN_COUNTS_AS, 6), "runs": runs,
        "reached": budget.mission_reached(limit, dollars, runs) is not None,
    }


def _merge_shown(seen: Any, *, clash_files: bool) -> dict | None:
    """The team's last Merge what is done (`long_acts.state`). A clash is left out once its worker's copy has
    ended (merged or thrown away): it is settled. Its files, both versions of each, go only where asked: the
    page, read once for the clash card, never the list asked for every five seconds (review 331)."""
    merge = _part("long_acts").state(_merge_key(seen.mission.id))
    clash = (merge or {}).get("result") and merge["result"].get("clash")
    if not clash:
        return merge
    ended = {kept.position for kept, _ in seen.tasks if kept.copy_ended is not None}
    if clash.get("position") in ended:
        clash = None
    elif not clash_files:
        clash = {key: value for key, value in clash.items() if key != "files"}
    return {**merge, "result": {**merge["result"], "clash": clash}}


def _team(seen: Any, folders: dict | None = None, books: Any = None, *, clash_files: bool = True) -> dict | None:
    """A team's Boss Session and its workers, each with its copy and how far it is. None for a Mission
    a Boss planned. Only how far each is: the words a worker handed back are on the Mission's page. A
    merged copy that was kept says for what (`kept_files`, `kept_why`). With the
    Mission's books: its own Budget, and the workers that stopped for good, for the Chief of Staff. Its
    last Merge what is done in this program (`_merge_shown`): going, or what it gave; None before one."""
    if not any(kept.copy for kept, _ in seen.tasks):
        return None
    folder = (folders or {}).get(seen.mission.workspace_id)
    return {
        "boss_session": seen.mission.lead_session,
        "budget": None if books is None else _team_budget(books, seen.mission.id),
        "merge": _merge_shown(seen, clash_files=clash_files),
        "problems": _part("teams").problems(seen),
        "workers": [
            {
                "position": kept.position, "agent": kept.agent, "title": kept.title, "copy": kept.copy,
                "copy_ended": kept.copy_ended, "status": None if state is None else state.status,
                "failed_reason": None if state is None else state.failed_reason,
                **_kept_after_merge(folder, kept),
            }
            for kept, state in seen.tasks
        ],
    }


def _page(seen: Any, books: Any, folders: dict | None = None) -> dict:
    """One Mission as its page shows it: its Plan, each Task with its state, the Review's verdict,
    what it waits for, and what it cost."""
    return {
        "mission": _mission_fields(seen.mission),
        "board": seen.board,
        "waiting_reason": seen.waiting_reason,
        "tasks": [_task_fields(kept, state) for kept, state in seen.tasks],
        "review": None if seen.review is None else _task_fields(*seen.review),
        "verdict": None if seen.verdict is None else asdict(seen.verdict),
        "team": _team(seen, folders, books),
        "cost": _spent_fields(books.cost(seen.mission.id)),
        # The rounds before this one, when the Owner sent the Mission back: kept as history.
        "earlier": [
            {
                "round": number,
                "tasks": [_task_fields(kept, state) for kept, state in before.tasks],
                "review": None if before.review is None else _task_fields(*before.review),
                "verdict": None if before.verdict is None else asdict(before.verdict),
            }
            for number, before in books.look_back(seen.mission.id, _board())
        ],
    }


def _line(seen: Any, folders: dict | None = None, books: Any = None) -> dict:
    """One Mission as one line of the list: no Task's own words, only how far it is."""
    states = [state for _, state in [*seen.tasks, *([seen.review] if seen.review else [])] if state is not None]
    return {
        "mission": _mission_fields(seen.mission),
        "board": seen.board,
        "waiting_reason": seen.waiting_reason,
        "tasks_total": len(seen.tasks),
        "tasks_done": sum(1 for _, state in seen.tasks if state is not None and state.status == "done"),
        "working": sorted({state.agent for state in states if state.status == "running"}),
        "reviewer": seen.mission.reviewer,
        "team": _team(seen, folders, books, clash_files=False),
    }


def _looked(books: Any, mission_id: int, store: Any) -> Any:
    seen = books.look(mission_id, _board(), may_run=_may_run(store))
    if seen is None:
        raise HTTPException(status_code=404, detail=f"There is no Mission {mission_id}.")
    return seen


@router.post("/missions")
def state_mission(asked: dict = Body(...)) -> dict:
    """The Owner states a Mission in one sentence. It is opened, and the answer carries the brief
    the desktop sends to its Boss. Nothing is spent here: the brief is the first paid call."""
    attach, access = _part("attach"), _part("access")
    as_text = asked.get("plan_as_text", False)
    if not isinstance(as_text, bool):
        raise HTTPException(status_code=422, detail="The Plan is asked for as text or it is not.")
    workspace_id = asked.get("workspace_id")
    if not isinstance(workspace_id, int) or isinstance(workspace_id, bool):
        raise HTTPException(status_code=422, detail="A Mission belongs to a Workspace.")
    lead = asked.get("lead") or access.CHIEF_OF_STAFF
    if not isinstance(lead, str) or lead not in attach.agent_homes(_root()):
        raise HTTPException(status_code=422, detail=f"There is no Agent {lead} to be its Boss.")
    with _store() as store, _refusals():
        workspace = next((w for w in store.workspaces() if w.id == workspace_id), None)
        if workspace is None:
            raise LookupError(f"There is no Workspace {workspace_id}.")
        # Only Agents that exist count: a Member whose Agent is gone can do no Task.
        if not (set(workspace.member_ids) & set(attach.agent_homes(_root()))) - {lead}:
            # A Plan needs a reviewer that has no Task: with nobody but the Boss, none could ever be accepted.
            raise ValueError(
                "A Mission needs its Boss and at least one other Agent. "
                f"Add a Member to {workspace.name} on the Brain screen first."
            )
        # Before the Boss is paid to plan it: can its Tasks be given their folders on this computer?
        _part("task_folders").ready([(one.name, one.folder) for one in store.workspaces()], data_folder=_root())
        mission = _mission_books(store).open(asked.get("sentence"), workspace_id, lead, asked.get("model") or "")
        if lead not in workspace.member_ids and lead not in workspace.reader_ids:
            # A Boss from outside the Workspace plans its work, may review it, and tells the Owner
            # the result, so it becomes a Reader of it: without that it could not look any of it
            # up in the Brain, and called a right result wrong (17 November 2026). A Reader records
            # nothing there, and the Owner can take it off again on the Brain screen.
            store.set_readers(workspace_id, [*workspace.reader_ids, lead])
        named = {member.agent_id: member for member in _staff(store).all()}
        members = [
            (agent, named[agent].name if agent in named else agent, named[agent].role if agent in named else "")
            for agent in workspace.member_ids
        ]
        brief = _part("missions").plan_brief(
            mission=mission.id, sentence=mission.sentence, workspace=workspace.name, lead=lead, members=members,
            as_text=as_text,
        )
        return {"mission": _mission_fields(mission), "brief": brief}


@router.get("/missions")
def list_missions(today_from: str = Query(..., description="Local midnight, as a UTC time.")) -> dict:
    """Every Mission that is not finished, whatever day it started on, then the ones that finished
    since `today_from`. A Task held back for a Budget is set going again here too, once it may run."""
    with _store() as store:
        books, board, may_run, folders = _mission_books(store), _board(), _may_run(store), _folders(store)
        lines = [
            _line(books.look(mission.id, board, may_run=may_run), folders, books)
            for mission in books.list(limit=_MAX_LIST, finished_since=today_from)
        ]
    try:
        reachable = board is not None and board.states([]) is not None
    except Exception:
        reachable = False
    return {"missions": lines, "board": reachable and all(line["board"] for line in lines)}


@router.get("/missions/{mission_id}")
def mission(mission_id: int) -> dict:
    """One Mission as it is now, read from the store and the task board. A Task that was held back
    for a Budget is set going again when that Budget is no longer reached."""
    with _store() as store:
        books = _mission_books(store)
        return _page(_looked(books, mission_id, store), books, _folders(store))


@router.post("/missions/{mission_id}/stop")
def stop_mission(mission_id: int) -> dict:
    """The Owner stops a Mission: no Task of it starts afterwards, and what runs is ended. Stopping
    twice is stopping once. A Mission that was accepted is left as it is."""
    with _store() as store:
        books = _mission_books(store)
        if books.stop(mission_id, _board()) is None:
            raise HTTPException(status_code=404, detail=f"There is no Mission {mission_id}.")
        return _page(_looked(books, mission_id, store), books, _folders(store))


@router.put("/missions/{mission_id}/budget")
def change_mission_budget(mission_id: int, change: dict = Body(...)) -> dict:
    """The Owner changes a team's own Budget (brief 027), when it is reached or at any time. An amount,
    never "no limit". Its workers held back by it are set going again as the Mission is looked at."""
    with _store() as store:
        books = _mission_books(store)
        if books.get(mission_id) is None:
            raise HTTPException(status_code=404, detail=f"There is no Mission {mission_id}.")
        if not books.is_team(mission_id):
            raise HTTPException(status_code=409, detail=f"Mission {mission_id} is not a team: it has no Budget of its own.")
        with _refusals():
            books.set_budget(mission_id, change.get("budget"))
        return _page(_looked(books, mission_id, store), books, _folders(store))


def _freshly_seen(books: Any, mission_id: int, store: Any) -> Any:
    """The Mission as the task board has it now, for the Owner's call. Whether it is the Owner's to
    decide is the store's to say (`_called`); a Mission the board cannot vouch for is not decided."""
    seen = _looked(books, mission_id, store)
    if not seen.board and seen.mission.state not in ("accepted", "sent_back", "stopped"):
        raise HTTPException(
            status_code=409, detail=f"The task board cannot be reached, so Mission {mission_id} cannot be decided now."
        )
    return seen


_A_TEAM = "Mission {n} is a team: its work is brought back with Merge what is done, in its Boss's Session."


def _called(books: Any, mission_id: int, call: str) -> Any:
    """Keep the Owner's call, or answer 409 with why the Mission is not theirs to decide: its
    Review has not ended, it failed or was stopped, or it was decided already. A team is never
    accepted or sent back: its work is merged."""
    if books.is_team(mission_id):
        raise HTTPException(status_code=409, detail=_A_TEAM.format(n=mission_id))
    try:
        return books.owners_call(mission_id, call)
    except _part("mission_books").NotYours as elsewhere:
        raise HTTPException(status_code=409, detail=_NOT_YOURS[elsewhere.state].format(n=mission_id)) from None


@router.post("/missions/{mission_id}/accept")
def accept_mission(mission_id: int) -> dict:
    """The Owner accepts a Mission whose Review has ended. The answer carries the brief for its
    Boss: email the result to the Owner. That email waits for Approval like any other. The Boss is
    asked once: a second accept answers 409 and gives no brief."""
    with _store() as store:
        books = _mission_books(store)
        seen = _freshly_seen(books, mission_id, store)
        handed = [state for _, state in seen.tasks if state is not None]
        files = list(dict.fromkeys(name for state in handed for name in state.files))
        result = next((state.summary or state.result for state in reversed(handed) if state.summary or state.result), "")
        owner_email = _staff(store).company().owner_email
        accepted = _called(books, mission_id, "accepted")
        brief = _part("missions").accept_brief(
            mission=mission_id, sentence=accepted.sentence, owner_email=owner_email, files=files, result=result
        )
        return {"mission": _mission_fields(accepted), "brief": brief}


@router.post("/missions/{mission_id}/send-back")
def send_mission_back(mission_id: int, plan_as_text: bool = False) -> dict:
    """The Owner sends a Mission back to its Boss. The answer carries the brief for the Boss: the
    reviewer's verdict and reasons, and the request for a new Plan that puts them right. The Tasks
    of the Plan before it are kept as history. A new Plan means new Tasks, which are paid for."""
    with _store() as store:
        books = _mission_books(store)
        seen = _freshly_seen(books, mission_id, store)
        sent_back = _called(books, mission_id, "sent_back")
        brief = _part("missions").send_back_brief(
            mission=mission_id, sentence=sent_back.sentence, reviewer=sent_back.reviewer, verdict=seen.verdict,
            as_text=plan_as_text,
        )
        return {"mission": _mission_fields(sent_back), "brief": brief}


# ── a team: a Session becomes a Boss (brief 016) ────────────────────────────


@router.post("/teams")
def start_a_team(asked: dict = Body(...)) -> dict:
    """The Owner pressed "Start N workers" in a Session: its Agent becomes the Boss, and each worker
    starts on its job in its own copy of the Workspace's folder. Nothing else starts a team. With a
    `line`, the folder's unsaved changes are saved first; without one, they refuse the team. With `first_save`, a
    folder with no history is given one first; without it, that refuses the team."""
    teams = _part("teams")
    workspace_id = asked.get("workspace_id")
    if not isinstance(workspace_id, int) or isinstance(workspace_id, bool):
        raise HTTPException(status_code=422, detail="A team belongs to a Workspace.")
    # The Boss's switch, from the dialog (brief 039). Left out: the dialog's own default, on, as drawn on
    # JF-12 (the Budget is sent the same way). A team made before 039 stays off: the store's default.
    acts = asked.get("acts_by_itself", True)
    if not isinstance(acts, bool):
        raise HTTPException(status_code=422, detail="Say whether the Boss acts on reports by itself: on or off.")
    with _store_then_trust() as store, _refusals():
        workers = asked.get("workers")
        # More than the engine's own most is refused in its own words, on Free and on Pro alike.
        if isinstance(workers, list) and 0 < len(workers) <= teams.MOST_WORKERS:
            _within_limit(store, "workers", 0, adding=len(workers))
        folder = _folder_of(store, workspace_id)
        workspace = next(found for found in store.workspaces() if found.id == workspace_id)
        names = _names(store)  # the workers are told the Boss by its id when no name can be read
        books = _mission_books(store)
        fresh = not os.path.lexists(os.path.join(folder, ".git"))

        def look() -> None:
            # What appeared in the history before the start is held; one Joyfillia made a moment ago is its own.
            watch, kept = _part("history_watch"), _part("books").Books(store)
            if fresh:
                watch.taken_in(kept, workspace_id)
            watch.before(kept, agent=asked.get("lead") or "", tool="team", unwatched=False, redact=lambda text: text,
                         note=lambda *_: None)

        try:
            mission, _ = teams.start(
                asked, folder=folder, workspace=workspace, agents=set(_part("attach").agent_homes(_root())),
                names=names, books=books, board=_board(), copies=_part("history_copies"), history=_part("history"),
                # Looks first, then takes in only what Joyfillia's own copies made.
                look=look,
                taken_in=lambda made: _part("history_watch").taken_in(_part("books").Books(store), workspace_id, only=made),
            )
        except teams.NoBoard as refused:
            raise HTTPException(status_code=503, detail=str(refused)) from None
        if acts:
            # Written after the start: should it fail, the team is off, the side that spends nothing.
            _part("reports").set_acts(store, mission.id, True)
        seen = _looked(books, mission.id, store)
        return {"mission": _mission_fields(seen.mission), "team": _team(seen, _folders(store), books)}


def _names(store: Any) -> dict:
    """Each Agent's name, by its id. Empty when the staff cannot be read: then ids stand in."""
    try:
        return {member.agent_id: member.name for member in _staff(store).all()}
    except Exception:
        return {}


def _a_team(books: Any, mission_id: int, store: Any) -> tuple[Any, str]:
    """A team as it is now, and its Workspace's folder. 404 for no Mission, 409 for one a Boss planned."""
    seen = _looked(books, mission_id, store)
    if not books.is_team(mission_id):
        raise HTTPException(status_code=409, detail=f"Mission {mission_id} is not a team.")
    return seen, _folder_of(store, seen.mission.workspace_id)


def _merge_key(mission_id: int) -> str:
    """The long act (`long_acts`) of one team's Merge what is done, in this data folder."""
    return f"merge:{_folder()}:{mission_id}"


def _merge_now(mission_id: int) -> dict:
    """Merge what is done, on its own thread: the team is read again, with a store of its own."""
    with _store_then_trust() as store:
        books = _mission_books(store)
        seen, folder = _a_team(books, mission_id, store)
        return _part("teams").merge_done(seen, folder=folder, books=books, copies=_part("history_copies"), names=_names(store))


def _merge_problem(error: BaseException, operation: str = "merge what is done") -> None:
    _part("store").note_problem(_folder(), agent=_part("store").OWNER, operation=operation, error=error)


def _close_problem(error: BaseException) -> None:
    _merge_problem(error, "save, merge and close all")


@router.post("/teams/{mission_id}/merge")
def merge_what_is_done(mission_id: int) -> dict:
    """The Owner pressed "Merge what is done": every worker the board says is done is merged into the
    folder, one copy at a time. The first clash stops it and comes back with its worker; nothing that
    is not done is merged. It may take longer than the window waits for a call (brief 330), so it is
    started here and this answers at once; its end is read from the team's state (`_team`, "merge").
    A second press while it goes on is refused in words and starts nothing."""
    with _store() as store, _refusals():
        _a_team(_mission_books(store), mission_id, store)
        run = _part("long_acts").start(
            _merge_key(mission_id), lambda: _merge_now(mission_id), busy=_part("teams").MERGING, problem=_merge_problem,
        )
    return {"run": run, "going": True}


def _close_now(mission_id: int, line: object) -> dict:
    """Save, merge and close all, on its own thread, with a store of its own (`teams.close_all`)."""
    with _store_then_trust() as store:
        books = _mission_books(store)
        _, folder = _a_team(books, mission_id, store)
        return _part("teams").close_all(
            line, look=lambda: _a_team(books, mission_id, store)[0], folder=folder, books=books,
            copies=_part("history_copies"), history=_part("history"), names=_names(store),
            problem=_close_problem,
        )


@router.post("/teams/{mission_id}/close")
def save_merge_and_close_all(mission_id: int, asked: dict = Body(...)) -> dict:
    """The Owner pressed "Save, merge and close all" (brief 364): `line` is what the save is about, as he saw it.
    Refused here, before anything is done, for what `may_close` names. Then it goes on as Merge what is done does,
    under the same key, so the two never run at once; the window closes the Boss's Session once it is `ready`."""
    teams, line = _part("teams"), asked.get("line")
    with _store() as store, _refusals():
        seen, folder = _a_team(_mission_books(store), mission_id, store)
        teams.may_close(seen, line, folder=folder, history=_part("history"), names=_names(store))
        run = _part("long_acts").start(
            _merge_key(mission_id), lambda: _close_now(mission_id, line), busy=teams.MERGING, problem=_close_problem,
        )
    return {"run": run, "going": True}


@router.post("/teams/{mission_id}/keep-folders")
def keep_the_folders_version(mission_id: int, asked: dict = Body(...)) -> dict:
    """After a clash, the Owner pressed "Keep the folder's ...": the folder's version of each file the
    clash named is written into that worker's own copy, and saved there. The folder is not touched;
    the Owner then presses Merge what is done again."""
    with _store() as store, _refusals():
        books = _mission_books(store)
        seen, folder = _a_team(books, mission_id, store)
        return _part("teams").keep_folders(
            seen, asked.get("position"), asked.get("paths"), folder=folder, copies=_part("history_copies"), names=_names(store),
        )


@router.post("/teams/{mission_id}/throw-away")
def throw_a_workers_work_away(mission_id: int, asked: dict = Body(...)) -> dict:
    """The Owner pressed "Throw this away" and then "Yes, throw it away": that worker's copy is removed
    with its work. Refused unless `yes` is true itself, and while the worker's Task has not ended."""
    with _store_then_trust() as store, _refusals():
        books = _mission_books(store)
        seen, folder = _a_team(books, mission_id, store)
        return _part("teams").throw_away(
            seen, asked.get("position"), asked.get("yes"), folder=folder, books=books, copies=_part("history_copies"),
            names=_names(store),
        )


@router.get("/teams/{mission_id}/workers/{position}/commands")
def a_workers_commands(mission_id: int = InPath(ge=1, le=2**31 - 1), position: int = InPath(ge=1, le=2**31 - 1)) -> dict:
    """What a worker's pane shows (brief 363): the commands it ran and what they printed, while it works and after.
    The worker is found in the team's own record; the window names no Agent, folder or conversation. The team is not
    looked at as elsewhere (`_a_team`): that may set a held Task going, and this only reads. `readable` false when the
    board or the Agent's store cannot be read now: said in the pane, never an error."""
    teams, attach = _part("teams"), _part("attach")
    with _store() as store, _refusals():
        books = _mission_books(store)
        if books.get(mission_id) is None:
            raise LookupError(f"There is no Mission {mission_id}.")
        if not books.is_team(mission_id):
            raise HTTPException(status_code=409, detail=f"Mission {mission_id} is not a team.")
        kept = next((task for task in books.tasks(mission_id) if task.position == position and task.copy), None)
        if kept is None:
            raise LookupError(f"There is no worker {position} in this team.")
        try:
            place = teams.worker_copy(store, kept.board_id)
        except teams.NoCopy:
            place = None  # its Workspace has no folder now
    home, board = attach.agent_homes(_root()).get(kept.agent), _board()
    tries = board.conversations(kept.board_id) if board and home and place else None
    calls = None if tries is None else _part("task_work").calls(tries, home=home, place=place)
    on_plan = home is not None and _thinking({kept.agent: home}).get(kept.agent, {}).get("on") == "plan"
    return {"readable": calls is not None, "on_plan": on_plan, "calls": calls or []}


# ── reports, and the Boss acting on them (brief 039) ────────────────────────


def _report_parts(store: Any, seen: Any) -> dict:
    """What `reports` needs besides the store: the names, the files changed in a worker's copy (None
    when the copy cannot be read), and whether the team's own Budget is reached."""
    folder = _folders(store).get(seen.mission.workspace_id)

    def files_of(kept: Any) -> list[str] | None:
        if not folder or not kept.copy:
            return None
        try:
            return _part("history_copies").changed_files(folder, kept.copy)
        except (ValueError, OSError):
            return None

    budget = _team_budget(_mission_books(store), seen.mission.id)
    return {"names": _names(store), "files_of": files_of, "budget_reached": bool(budget and budget["reached"])}


def _now() -> str:
    return _part("store").utc_now()


@router.get("/teams/reports")
def reports_of_the_teams_at_work() -> dict:
    """Every team at work, with its workers' reports: how far each is, never a worker's words. What the
    plugin's watcher asks every few seconds. A report is kept here the first time its worker is seen done."""
    reports = _part("reports")
    with _store() as store:
        books, board = _mission_books(store), _board()
        found = []
        for mission in books.list(limit=_MAX_LIST):
            if not books.is_team(mission.id):
                continue
            seen = books.look(mission.id, board)
            if seen is None or not seen.board:
                continue
            found.append(reports.listing(store, seen, now=_now, **_report_parts(store, seen)))
        return {"teams": found}


@router.post("/teams/{mission_id}/reports/{board_id}/claim")
def claim_a_report(mission_id: int, board_id: str, asked: dict = Body(...)) -> dict:
    """The one way a report is sent into the Boss's conversation: claimed here first, once. By itself
    (`by: "boss"`) only with the Boss's switch on, the Mission's Budget not reached, and under the cap of
    6 an hour; by the Owner's click (`by: "owner"`) with no cap. Refused with 409 and the reason."""
    reports = _part("reports")
    with _store() as store, _refusals():
        books = _mission_books(store)
        seen, _ = _a_team(books, mission_id, store)
        if not seen.board:
            raise HTTPException(status_code=503, detail="The task board cannot be read, so no report is sent now.")
        try:
            text = reports.claim(store, seen, board_id, asked.get("by"), now=_now, **_report_parts(store, seen))
        except reports.Refused as refused:
            raise HTTPException(status_code=409, detail=str(refused)) from None
        return {"text": text}


@router.post("/teams/{mission_id}/reports/{board_id}/sent")
def a_report_went_out(mission_id: int, board_id: str) -> dict:
    """The report was seen going out in the Boss's conversation. 409 when it was not on its way."""
    with _store() as store:
        if not _part("reports").confirm(store, mission_id, board_id):
            raise HTTPException(status_code=409, detail="That report was not on its way.")
        return {"sent": board_id}


@router.post("/teams/{mission_id}/reports/{board_id}/back")
def a_report_never_reached_the_box(mission_id: int, board_id: str) -> dict:
    """The report never reached the Boss's message box: nothing went, so it waits again."""
    with _store() as store:
        if not _part("reports").give_back(store, mission_id, board_id):
            raise HTTPException(status_code=409, detail="That report was not on its way.")
        return {"waiting": board_id}


@router.put("/teams/{mission_id}/acts")
def the_bosss_switch(mission_id: int, asked: dict = Body(...)) -> dict:
    """The Owner's switch on the Boss: whether it acts on its workers' reports by itself."""
    with _store() as store, _refusals():
        if not _mission_books(store).is_team(mission_id):
            raise LookupError(f"There is no team {mission_id}.")
        _part("reports").set_acts(store, mission_id, asked.get("on"))
        return {"acts_by_itself": asked["on"]}


@router.put("/teams/{mission_id}/workers/{position}/reports")
def a_workers_switch(mission_id: int, position: int, asked: dict = Body(...)) -> dict:
    """The Owner's switch on one worker: whether it reports to the Boss at all."""
    with _store() as store, _refusals():
        _part("reports").set_reports(store, mission_id, position, asked.get("on"))
        return {"reports": asked["on"]}


@router.post("/missions/{mission_id}/plan")
def plan_from_the_leads_reply(mission_id: int, reply: dict = Body(...)) -> dict:
    """The Plan as the Boss wrote it in a reply, in the fixed layout: the way in for a model that
    cannot fill in the tool. It is checked and started exactly as a Plan handed over through the
    tool is. `words` is what the Boss is to be told."""
    text, session = reply.get("text"), reply.get("session_id", "")
    if not isinstance(text, str) or len(text) > _TEXT_PLAN_MAX or not isinstance(session, str):
        raise HTTPException(status_code=422, detail="The Boss's reply is text of at most 20,000 characters.")
    with _store() as store:
        books = _mission_books(store)
        kept = books.get(mission_id)
        if kept is None:
            raise HTTPException(status_code=404, detail=f"There is no Mission {mission_id}.")
        try:
            names = {member.agent_id: member.name for member in _staff(store).all()}
        except Exception:
            names = None  # the Plan is then checked by ids alone
        answer = books.hand_over(
            mission_id, _part("missions").plan_from_text(text), agent=kept.lead, session=session, board=_board(),
            names=names,
        )
        return {"accepted": answer.ok, "words": answer.words, "mission": _mission_fields(books.get(mission_id))}


# ── the Roadmap ──────────────────────────────────────────────────────────────

_CARD_FIELDS = ("title", "text", "column", "priority", "area", "agent")


def _roadmap(store: Any) -> Any:
    return _part("roadmap").Roadmap(store)


def _card(card: Any) -> dict:
    return asdict(card)


def _card_payload(payload: dict, allowed: tuple[str, ...]) -> dict:
    unknown = set(payload) - set(allowed)
    if unknown:
        raise HTTPException(status_code=422, detail="A card has no " + ", ".join(sorted(unknown)) + ".")
    return dict(payload)


def _on_it_may_be(store: Any, workspace_id: int, agent: Any) -> None:
    """Only a Member of the card's Workspace, or nobody, is put on a card."""
    if agent is None or agent == "":
        return
    if not isinstance(agent, str):
        raise ValueError("That is not an Agent.")
    for workspace in store.workspaces():
        if workspace.id == workspace_id:
            if agent not in workspace.member_ids:
                raise ValueError("Only a Member of this Workspace can be put on its card.")
            return
    raise LookupError(f"There is no Workspace {workspace_id}.")


@router.get("/roadmap/{workspace_id}")
def roadmap_cards(workspace_id: int) -> dict:
    """That Workspace's cards, and only that Workspace's."""
    with _store() as store, _refusals():
        if not any(workspace.id == workspace_id for workspace in store.workspaces()):
            raise LookupError(f"There is no Workspace {workspace_id}.")
        return {"cards": [_card(card) for card in _roadmap(store).cards(workspace_id)]}


@router.post("/roadmap/{workspace_id}/cards")
def roadmap_new_card(workspace_id: int, payload: dict = Body(...)) -> dict:
    fields = _card_payload(payload, _CARD_FIELDS)
    title = fields.pop("title", "")
    with _store() as store, _refusals():
        _on_it_may_be(store, workspace_id, fields.get("agent"))
        return {"card": _card(_roadmap(store).add(workspace_id, title, **fields))}


@router.patch("/roadmap/cards/{card_id}")
def roadmap_change_card(card_id: int, payload: dict = Body(...)) -> dict:
    fields = _card_payload(payload, _CARD_FIELDS)
    if not fields:
        raise HTTPException(status_code=422, detail="Nothing to change.")
    with _store() as store, _refusals():
        board = _roadmap(store)
        _on_it_may_be(store, board.get(card_id).workspace_id, fields.get("agent"))
        return {"card": _card(board.change(card_id, **fields))}


@router.delete("/roadmap/cards/{card_id}")
def roadmap_delete_card(card_id: int) -> dict:
    with _store() as store, _refusals():
        _roadmap(store).delete(card_id)
        return {"ok": True}


@router.post("/roadmap/cards/{card_id}/handed")
def roadmap_card_handed(card_id: int, payload: dict = Body(...)) -> dict:
    """The Owner handed the card to a Session with that Agent: it is In progress, with the Agent on it."""
    fields = _card_payload(payload, ("agent", "session_id"))
    agent, session = fields.get("agent", ""), fields.get("session_id", "")
    with _store() as store, _refusals():
        board = _roadmap(store)
        if not agent:
            raise ValueError("Say which Agent the card is handed to.")
        _on_it_may_be(store, board.get(card_id).workspace_id, agent)
        return {"card": _card(board.handed(card_id, agent=agent, session_id=session))}


# ── Stage 4, phase 1: notes from the store ───────────────────────────────────


def _page_fields(page: Any) -> dict:
    return {"name": page.name, "file": page.file, "count": page.count}


@router.get("/notes")
def notes_of_a_workspace(workspace_id: int) -> dict:
    """The pages of a Workspace's notes, written from its Memories, each with its count and its first line.
    `folder` is the notes folder's name in the Workspace's folder; None when there is none."""
    with _store() as store, _refusals():
        written = _part("notes").notes_of(store, workspace_id)
        return {
            "folder": written.folder.name if written.folder is not None else None,
            "pages": [
                {**_page_fields(page), "first": _part("shown").visible(" ".join(page.memories[0].text.split()), lines=True) if page.memories else ""}
                for page in written.pages
            ],
        }


@router.get("/notes/page")
def one_page_of_the_notes(workspace_id: int, page: str = Query(..., max_length=200)) -> dict:
    """One page of a Workspace's notes: its words as they are written, and its Memories in order."""
    with _store() as store, _refusals():
        written = _part("notes").notes_of(store, workspace_id)
        for found in written.pages:
            if found.name.casefold() == page.strip().casefold():
                return {
                    **_page_fields(found),
                    "text": written.files[found.file],
                    "memories": [_memory(memory) for memory in found.memories],
                }
        raise LookupError("There is no such page.")


# ── Stage 4, phase 3: reading back what changes in a note ─────────────────────


@router.get("/notes/changes")
def changes_of_the_notes(workspace_id: int) -> dict:
    """The notes of a Workspace changed outside Joyfillia, each waiting for "Keep the change" or "Put it back"."""
    with _store() as store, _refusals():
        return {"changes": [change.as_dict() for change in _part("notes").waiting(store, workspace_id)]}


@router.post("/notes/changes/keep")
def keep_the_change(payload: dict = Body(...)) -> dict:
    """"Keep the change": the note's change, as shown (its `digest`) and only when every line was shown
    (`seen`, how many the card drew), is taken in as recorded from the folder."""
    notes = _part("notes")
    with _store() as store, _refusals():
        try:
            notes.keep(store, payload.get("workspace_id"), payload.get("file"), payload.get("digest"), payload.get("seen"))
        except notes.NoteChanged as again:
            raise HTTPException(status_code=409, detail=str(again)) from None
        return {"changes": [change.as_dict() for change in notes.waiting(store, payload.get("workspace_id"))]}


@router.post("/notes/changes/put-back")
def put_the_note_back(payload: dict = Body(...)) -> dict:
    """"Put it back": the note is written again from the Brain; nothing of the change is taken in."""
    notes = _part("notes")
    with _store() as store, _refusals():
        notes.put_back(store, payload.get("workspace_id"), payload.get("file"))
        return {"changes": [change.as_dict() for change in notes.waiting(store, payload.get("workspace_id"))]}

# ── stage 4, phase 5: the nightly tidy-up (brief 044) ───────────────────────


def _tidy_now(store: Any) -> dict:
    tidy = _part("tidy")
    night = tidy.last_night(store)
    return {
        "night": None if night is None else asdict(night),
        "proposals": [
            {"id": p.id, "kind": p.kind, "memories": [_memory(m) for m in p.memories], "made_at": p.made_at, "shown": p.shown}
            for p in tidy.waiting(store)
        ],
    }


@router.get("/tidy")
def tidy_last_night() -> dict:
    """The last night's line, and what waits for the Owner's answer."""
    with _store() as store:
        return _tidy_now(store)


@router.post("/tidy/proposals/{proposal_id}")
def tidy_answer(proposal_id: int, payload: dict = Body(...)) -> dict:
    """The Owner's answer: "merge" or "keep-both"; "move" (to Company memory) or "leave". With `shown`, the
    proposal's digest as the card got it: 409 when its Memories changed since, and nothing is done."""
    given = payload.get("answer")
    if not isinstance(given, str):
        raise HTTPException(status_code=422, detail="Say which answer.")
    with _store() as store, _refusals():
        try:
            _part("tidy").answer(store, proposal_id, given, payload.get("shown"))
        except _part("shown").NotAsShown as changed:
            raise HTTPException(status_code=409, detail=str(changed)) from None
        return _tidy_now(store)


# ── Phase 5, the Inbox's record (dashboard/inbox_api.py) ─────────────────────

router.include_router(_part("dashboard.inbox_api").make_router(
    store=_store, refusals=_refusals, now=lambda: _now(), board=lambda: _board(),
    names=lambda opened: {member.agent_id: member.name for member in _staff(opened).all()},
))

# ── Stage 5, phase 6: the rules for Loops (dashboard/loops_api.py) ───────────

router.include_router(_part("dashboard.loops_api").make_router(store=_store, refusals=_refusals))


# ── Stage 5, phase 2, the Vault (dashboard/vault_api.py) ─────────────────────

router.include_router(_part("dashboard.vault_api").make_router(store=_store, refusals=_refusals, from_the_app=_from_the_app))

# ── Stage 5, phase 4, the rules for apps (dashboard/apps_api.py) ─────────────

router.include_router(_part("dashboard.apps_api").make_router(store=_store, refusals=_refusals))


# ── Stage 8, phase 2: answer from the phone, the pairing doors (phone.py) ────
# The rules are `phone.py`'s. No door answers with a token; only `POST /phone/pair` answers with the code, once,
# for the screen to show. A body is JSON only (a page elsewhere cannot send JSON without asking first) and small.

_PHONE_BODY_MOST = 1024


async def _phone_body(request: Request) -> dict:
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        raise HTTPException(status_code=415, detail="Pairing is done from the app only.")
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > _PHONE_BODY_MOST:
            raise HTTPException(status_code=413, detail="That request is too long.")
    try:
        payload = json.loads(raw.decode("utf-8")) if raw else {}
    except (UnicodeDecodeError, ValueError):
        raise HTTPException(status_code=422, detail="That request could not be read.") from None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="That request could not be read.")
    return payload


@router.get("/phone")
def phone_state() -> dict:
    """The paired chat's name, a code waiting and its tries left, and whether the robot's token is in the Vault."""
    with _store() as store:
        return _part("phone").Phone(store, now=lambda: _now()).state()


@router.post("/phone/pair")
def phone_pair(payload: dict = Depends(_phone_body)) -> dict:
    """A new six-digit code for the Owner to send from the phone, with when it runs out."""
    phone = _part("phone")
    with _store() as store, _refusals():
        paired = phone.Phone(store, now=lambda: _now())
        code = paired.start_pairing(payload.get("platform"))
        return {"code": code, **paired.state()}


@router.post("/phone/unpair")
def phone_unpair(payload: dict = Depends(_phone_body)) -> dict:
    """Forget the paired chat at once; the robot's list is emptied at its next look."""
    with _store() as store:
        paired = _part("phone").Phone(store, now=lambda: _now())
        paired.unpair()
        return paired.state()


# ── Stage 5, phase 7, keys moved into the Vault (vault_keys.py; doors in dashboard/vault_api.py) ──
# The engine reads the dashboard in the gateway's own process at its start, before any Agent is built (and so
# before the add-on loads as an Agent's memory): the Vault's source is put in place here too, once.

try:
    _part("vault_keys").register_source()
except Exception:
    pass  # keys still in the old files keep working; moved ones are named on the Vault page


# ── Stage 4, phase 9: saved prompts ──────────────────────────────────────────
# The Owner's alone: a Workspace's prompts, a name and the words. No tool of an Agent reaches them.


def _prompts(store: Any) -> Any:
    return _part("prompts").Prompts(store)


def _prompt_payload(payload: dict, allowed: tuple[str, ...], needed: tuple[str, ...]) -> dict:
    unknown = set(payload) - set(allowed)
    if unknown:
        raise HTTPException(status_code=422, detail="A prompt has no " + ", ".join(sorted(unknown)) + ".")
    missing = [field for field in needed if field not in payload]
    if missing:
        raise HTTPException(status_code=422, detail="A prompt needs its " + " and its ".join(missing) + ".")
    return dict(payload)


@router.get("/prompts/{workspace_id}")
def prompts_list(workspace_id: int) -> dict:
    """That Workspace's prompts, the newest first, and only that Workspace's."""
    with _store() as store, _refusals():
        if not any(workspace.id == workspace_id for workspace in store.workspaces()):
            raise LookupError(f"There is no Workspace {workspace_id}.")
        return {"prompts": [asdict(prompt) for prompt in _prompts(store).prompts(workspace_id)]}


@router.post("/prompts/{workspace_id}")
def prompts_save(workspace_id: int, payload: dict = Body(...)) -> dict:
    fields = _prompt_payload(payload, ("name", "words"), ("name", "words"))
    with _store() as store, _refusals():
        return {"prompt": asdict(_prompts(store).save(workspace_id, fields["name"], fields["words"]))}


@router.patch("/prompts/item/{prompt_id}")
def prompts_rename(prompt_id: int, payload: dict = Body(...)) -> dict:
    fields = _prompt_payload(payload, ("name",), ("name",))
    with _store() as store, _refusals():
        return {"prompt": asdict(_prompts(store).rename(prompt_id, fields["name"]))}


@router.delete("/prompts/item/{prompt_id}")
def prompts_delete(prompt_id: int) -> dict:
    with _store() as store, _refusals():
        _prompts(store).delete(prompt_id)
        return {"ok": True}


# ── Stage 7, phase 2: the online service (brief 078) ─────────────────────────
# `online.py` owns every call to the online service and the values the app hands for it. The screens
# never call the service: they call doors under `/online`, which call `online.py`. Phases 9 to 14 add
# their doors here, each in this block.


@router.get("/online")
def online_state() -> dict:
    """Whether the online service can be called, whether it is the test service on this computer, and
    if it is off, the sentence why. Never the address's secrets: there are none; never a token."""
    return _part("online").state()


# ── Stage 7, phase 3c: Get Pro and the Pro code (brief 097) ──────────────────
# `licence.py` owns what a Pro token means, `signing.py` its signature, `online.py` the calls. These doors
# answer with the add-on's own sentences; never the token, the code or this computer's id.

_PRO_ACTIVATE_FIELDS = frozenset({"code", "move"})


def _licence(store: Any) -> Any:
    return _part("licence").Licence(_part("books").Books(store))


def _pro_screen(store: Any) -> dict:
    online = _part("online")
    return {**_licence(store).pro_state(), "buy_url": online.page("pro"), "test_service": online.state()["test_service"]}


@router.get("/licence/pro")
def licence_pro(why: str | None = Query(None, max_length=300, description="The sentence of the limit that was met.")) -> dict:
    """Pro on this computer for Get Pro: Pro or not, the plan, until when, the sentence why not, the
    address where Pro is bought (the service's own page, opened in the browser; None when it is off),
    and the title when a limit was met (`why`, one of the add-on's own sentences)."""
    with _store() as store:
        return {**_pro_screen(store), "title": _part("licence").title_for(why)}


@router.post("/licence/pro/activate")
def licence_pro_activate(payload: dict = Body(...)) -> dict:
    """A Pro code typed by the Owner, and `move` once they said yes to moving Pro here."""
    if (not isinstance(payload, dict) or not set(payload) <= _PRO_ACTIVATE_FIELDS
            or not isinstance(payload.get("code"), str) or not isinstance(payload.get("move", False), bool)):
        raise HTTPException(status_code=422, detail="A Pro code, and whether to move Pro here, are all this takes.")
    with _store() as store:
        answer = _licence(store).activate(payload["code"], move=payload.get("move", False))
        return {**answer, "pro": _pro_screen(store)} if answer["ok"] else answer


@router.post("/licence/pro/renew")
def licence_pro_renew() -> dict:
    """Renews this computer's Pro token when it is due (the plugin asks at start and every few hours)."""
    with _store() as store:
        _licence(store).renew()
        return _pro_screen(store)


@router.post("/licence/pro/remove")
def licence_pro_remove(payload: dict | None = Body(None)) -> dict:
    """Takes Pro off this computer, and only this one: another computer is removed from Your account."""
    if payload:
        raise HTTPException(status_code=422, detail="Only this computer can be removed here.")
    with _store() as store:
        answer = _licence(store).remove()
        return {**answer, "pro": _pro_screen(store)} if answer["ok"] else answer


# ── Stage 7, phase 9: sign in, and Your account (brief 098) ──────────────────
# `online.Account` owns the rules; the token stays in the Vault (`online.account_vault()`). No door
# here returns the token. A refusal is a 422 with the add-on's own sentence.


def _only(payload: Any, required: tuple[str, ...], optional: tuple[str, ...] = ()) -> dict:
    """The payload, when it is an object with exactly these fields; else refused."""
    if not isinstance(payload, dict) or not set(required) <= set(payload) <= set(required) | set(optional):
        raise HTTPException(status_code=422, detail=_part("online").NOT_IN_CONTRACT)
    return payload


@contextmanager
def _account() -> Iterator[Any]:
    """The account, for one call; a `Problem` becomes a 422 with its sentence, never the service's words."""
    online = _part("online")
    with _store() as store:
        try:
            yield online.Account(online.Client(), online.account_vault(), store)
        except online.Problem as refused:
            raise HTTPException(status_code=422, detail=str(refused)) from None


@router.get("/online/account")
def online_account() -> dict:
    """Signed in or not, the email, and `/online`'s state (the banner for the test service)."""
    with _account() as account:
        return account.status()


@router.post("/online/account/code")
def online_account_code(payload: Any = Body(None)) -> dict:
    """Step 1 of Sign in: a code is emailed. Answers `{request_id, expires_in, email}`."""
    fields = _only(payload, ("email",))
    with _account() as account:
        return account.ask_code(fields["email"])


@router.post("/online/account/sign-in")
def online_account_sign_in(payload: Any = Body(None)) -> dict:
    """Step 2 of Sign in: the code from the email. Answers `{signed_in, email}`."""
    fields = _only(payload, ("request_id", "code"))
    with _account() as account:
        return account.sign_in(fields["request_id"], fields["code"])


@router.post("/online/account/sign-out")
def online_account_sign_out(payload: Any = Body(None)) -> dict:
    """Sign out, or sign out everywhere (`{"everywhere": true}`)."""
    fields = _only(payload, (), ("everywhere",))
    with _account() as account:
        return account.sign_out(fields.get("everywhere", False))


@router.post("/online/account/delete-code")
def online_account_delete_code() -> dict:
    """Delete my account, step 1: a fresh code to the account's email."""
    with _account() as account:
        return account.ask_delete_code()


@router.post("/online/account/delete")
def online_account_delete(payload: Any = Body(None)) -> dict:
    """Delete my account, step 2: the fresh code. Answers `{deleted}`."""
    fields = _only(payload, ("request_id", "code"))
    with _account() as account:
        return account.delete(fields["request_id"], fields["code"])


# ── stage 7, phase 13: a vendor program switched off for everyone (brief 099) ─
# `online.py` reads the signed notice, `signing.py` checks it, `plan.py` decides what is off. The app asks
# the second door at start (`start=true`) and once a day; it asks the service at most as often as
# `online.refresh_notices` allows. The first door only shows what the last trusted notice holds.


def _held_by_notice(books: Any) -> dict:
    plan = _part("plan")
    held = {name: plan.off_by_notice(books, name) for name in plan.PROGRAMS}
    return {"off": {name: None if found is None else found.sentence for name, found in held.items()}}


@router.get("/online/notices")
def online_notices() -> dict:
    """The programs the online service has switched off for everyone, each with its sentence, else None."""
    with _store() as store:
        return _held_by_notice(_part("books").Books(store))


@router.post("/online/notices/read")
def online_notices_read(start: bool = False, again: bool = False) -> dict:
    """Ask the service for its notice if it is time, and say what is held now. An answer that is not
    trusted changes nothing, whatever it says. `again` is the Owner's button "Read the notice again"
    (the app's only: no Agent has a button): it asks at most a minute apart, and a trusted answer
    replaces a kept value that cannot be read, so not every program stays off."""
    with _store() as store:
        read = _part("online").refresh_notices(store, start=start, again=again)
        return {"outcome": read.outcome, **_held_by_notice(_part("books").Books(store))}


# ── Stage 7, phase 10: published links (brief 111) ───────────────────────────
# `publish.py` owns the rule: what is checked is what is sent. The check door packs and checks a
# Workspace's chosen files and holds the pack; publish and update send exactly that pack. Letting a
# finding through is one id per call of `check/again` (`publish.check_again`); never a Vault value. The
# account is phase 9's `online.Account` (`publish.account_for`). A refusal is a 422 with the add-on's own sentence.


def _links_payload(payload: Any, required: tuple[str, ...], optional: tuple[str, ...] = ()) -> dict:
    if not isinstance(payload, dict) or not set(required) <= set(payload) <= set(required) | set(optional):
        raise HTTPException(status_code=422, detail=_part("online").NOT_IN_CONTRACT)
    return payload


def _id_list(value: Any) -> list[str] | None:
    if value is None:
        return None
    if not isinstance(value, list) or len(value) > 2000 or not all(isinstance(one, str) for one in value):
        raise HTTPException(status_code=422, detail="Name the files as a list of paths inside the folder.")
    return value


@contextmanager
def _publishing() -> Iterator[tuple[Any, Any]]:
    """The store and `publish.py`, for one call; a `Problem` becomes a 422 with its sentence."""
    online = _part("online")
    with _store() as store, _refusals():
        try:
            yield store, _part("publish")
        except online.Problem as refused:
            raise HTTPException(status_code=422, detail=str(refused)) from None


@router.post("/online/links/check")
def links_check(payload: dict = Body(...)) -> dict:
    """Pack and check a Workspace's chosen files (all of it when none are chosen), and hold the pack."""
    fields = _links_payload(payload, ("workspace_id",), ("chosen",))
    workspace_id = fields["workspace_id"]
    if type(workspace_id) is not int:
        raise HTTPException(status_code=422, detail="Say which Workspace.")
    chosen = _id_list(fields.get("chosen"))
    with _publishing() as (store, publish):
        folder = _folder_of(store, workspace_id)
        return publish.shown(publish.check(folder, chosen, workspace_id=workspace_id))


@router.post("/online/links/check/again")
def links_check_again(payload: dict = Body(...)) -> dict:
    """The same files checked again, keeping what that check let through, and letting through at most one
    more finding (`waive`): one that check showed and that only looks like a secret."""
    fields = _links_payload(payload, ("check",), ("waive",))
    with _publishing() as (_store_open, publish):
        return publish.shown(publish.check_again(fields["check"], waive=fields.get("waive")))


@router.post("/online/links/publish")
def links_publish(payload: dict = Body(...)) -> dict:
    """Send the held pack as a new published copy."""
    fields = _links_payload(payload, ("check", "title"))
    with _publishing() as (store, publish):
        return {"link": publish.publish(publish.account_for(store), fields["check"], fields["title"], store=store)}


@router.put("/online/links/{link_id}")
def links_update(link_id: str, payload: dict = Body(...)) -> dict:
    """Replace a published copy with the held pack."""
    fields = _links_payload(payload, ("check",), ("title",))
    with _publishing() as (store, publish):
        return {"link": publish.update(publish.account_for(store), link_id, fields["check"], title=fields.get("title"))}


@router.delete("/online/links/{link_id}")
def links_take_down(link_id: str) -> dict:
    """The copy is no longer served."""
    with _publishing() as (store, publish):
        publish.take_down(publish.account_for(store), link_id, store=store)
        return {"done": True}


@router.get("/online/links")
def links_list() -> dict:
    """The published links, each with the Workspace it came from as kept here, the live links, and the limit."""
    with _publishing() as (store, publish):
        return publish.links(publish.account_for(store), store=store)


# ── Stage 7, phase 11: live links (brief 135) ────────────────────────────────
# `live.py` owns the rule: a visitor reaches only the one program on the one loopback port the Owner was
# shown. The target door names that program and its full path (and suggests a password); start opens the
# link only when the program on the port is still the one named; stop sets the link's stop flag in the store
# (read by whichever process opened it), then closes it at the service. The ticket is never answered. A refusal is a 422 with the add-on's own sentence.


@contextmanager
def _live_links() -> Iterator[tuple[Any, Any]]:
    """The store and `live.py`, for one call; a `Problem` becomes a 422 with its sentence."""
    online = _part("online")
    with _store() as store, _refusals():
        try:
            yield store, _part("live")
        except online.Problem as refused:
            raise HTTPException(status_code=422, detail=str(refused)) from None


@router.get("/online/live/target")
def live_target(port: int) -> dict:
    """The program a live link on this port would show (`address`, `port`, `program`), and a password made up for the Owner."""
    with _live_links() as (_store_open, live):
        return {**live.target(port).as_dict(), "password": live.suggest_password()}


@router.post("/online/live/start")
def live_start(payload: Any = Body(...)) -> dict:
    """Open a live link to the program named (by name and full path), on its port, for 1, 2, 4 or 8 hours."""
    fields = _links_payload(payload, ("port", "program", "path", "hours", "password"), ("title",))
    with _live_links() as (store, live):
        return {"live": live.start(live.account_for(store), _part("online").Client(), store, port=fields["port"],
                                   program=fields["program"], path=fields["path"], hours=fields["hours"],
                                   password=fields["password"], title=fields.get("title"))}


@router.post("/online/live/{link_id}/stop")
def live_stop(link_id: str) -> dict:
    """Stop now: nothing more is passed on, then the link is closed at the service."""
    with _live_links() as (store, live):
        live.stop(live.account_for(store), link_id, store)
        return {"done": True}


@router.get("/online/live")
def live_list() -> dict:
    """The live links running on this computer, an Agent's too (each keeps its record in the store): link,
    port, program, its path, end, who opened it; the password only for links opened from here."""
    with _live_links() as (store, live):
        return {"live": live.running(store)}


# ── Stage 7, phase 12: credits, on the app's side (brief 123) ────────────────
# `online.credits_state` owns what is shown; the price of a call on credits is `books.py`'s. This door
# takes nothing and never answers with a token: the prices, and signed in, the balance; "Not available
# yet" until the service lists models on credits.


@router.get("/online/credits")
def online_credits(conn: HTTPConnection) -> dict:
    """Your account's credits row and the model picker's credits per usual turn: `available`, `sentence`,
    `prices` (`{model, credits_per_usual_turn, quick}`), `signed_in`, `balance`, `buy_url`."""
    if conn.query_params:
        raise HTTPException(status_code=422, detail=_part("online").NOT_IN_CONTRACT)
    with _account() as account:
        return _part("online").credits_state(account, account._client)


# ── stage 7, phase 14a: the store (brief 131) ────────────────────────────────
# `shelf.py` owns reading what the store says and fetching a package; `online.py` makes the calls. Every
# word comes back as plain text for the screen to show as text. A refusal is a 422 with the add-on's
# own sentence, never the service's words. Installing: `/online/store/look` fetches, opens (only by
# `secretscan.unpack`), checks for keys and hands the item to its owner module; a plugin then goes through
# the install sheet and `/plugins/install` like any other, a Library item through `/online/store/add`.


@contextmanager
def _store_refusals() -> Iterator[None]:
    try:
        yield
    except (_part("online").Problem, _part("shelf").Refused) as refused:
        raise HTTPException(status_code=422, detail=str(refused)) from None


@router.get("/online/store/items")
def store_items(q: str | None = Query(None, max_length=100), kind: str | None = Query(None, max_length=40)) -> dict:
    """The store's items as cards, searched and of one kind; `left_out` counts cards that could not be read."""
    with _store_refusals():
        return _part("shelf").items(_part("online").Client(), q=q, kind=kind)


@router.get("/online/store/items/{item_id}")
def store_item(item_id: str) -> dict:
    """One item's page: what it does, what it can reach, its versions, its maker."""
    with _store_refusals():
        return _part("shelf").item(_part("online").Client(), item_id)


@router.get("/online/store/makers/{maker_id}")
def store_maker(maker_id: str) -> dict:
    """A maker's page: the name, a few lines about them, and their items."""
    with _store_refusals():
        return _part("shelf").maker(_part("online").Client(), maker_id)


@router.post("/online/store/report")
def store_report(payload: dict = Body(...)) -> dict:
    """Report it: the item's id and the Owner's reason. Nothing else is taken or sent."""
    payload = _only(payload, ("item_id", "reason"))
    with _store_refusals():
        return _part("shelf").report(_part("online").Client(), payload["item_id"], payload["reason"])


@router.post("/online/store/look")
def store_look(payload: dict = Body(...)) -> dict:
    """Fetch an item, check its signature, fingerprint and keys, and give what the Owner looks at before
    saying yes: the install sheet's facts for a plugin, what it adds for a Library item. Nothing installed."""
    payload = _only(payload, ("item_id",))
    with _store() as store, _store_refusals(), _refusals():
        try:
            return _part("shelf").look(store, _part("online").Client(), _folder(), payload["item_id"],
                                       own_items=_library(store).shelf.items.keys())
        except _part("shelf").Refused as refused:
            if refused.findings:
                raise HTTPException(status_code=422, detail={"message": str(refused),
                                                             "findings": list(refused.findings)}) from None
            raise


@router.post("/online/store/add")
def store_add(payload: dict = Body(...)) -> dict:
    """The Owner's press "Add to" a Workspace for a Library item from the store he looked at. 409 with the
    question when it would replace a design pack; asked again with `replace`, it does. 409 too before the folder's
    history is started (`library_add`)."""
    payload = _only(payload, ("staged", "workspace_id"), ("replace", "seen", "first_save"))
    workspace_id = payload["workspace_id"]
    if type(workspace_id) is not int or not isinstance(payload.get("replace", False), bool):
        raise HTTPException(status_code=422, detail="Say which Workspace to add it to.")
    with _store() as store, _store_refusals(), _refusals():
        try:
            added = _part("shelf").add(store, _folder(), payload["staged"], workspace_id,
                                       replace=_library_yes(payload), first_save=_library_first_save(store, payload))
        except _part("library").AskFirst as question:
            return _library_question(question)
        finally:
            trust = _library_trust(store)
        return {"added": added.as_dict(), "trust": trust}


# ── stage 7, phase 14b: sync, and sharing a plugin (brief 150) ──────────────
# `sync.py` owns the rule: only the Owner's own plugins leave, as `secretscan.py` packed and checked them,
# and on the other computer each waits as a card until his yes. `online.py` makes the calls with the
# account token from the Vault. A refusal is a 422 with the add-on's own sentence, and findings of the key
# check as file, line and sentence, never the value. `/online/sync` itself asks nothing of the service.


@contextmanager
def _sync_refusals() -> Iterator[None]:
    try:
        yield
    except (_part("online").Problem, _part("plugin_shelf").Refused) as refused:
        raise HTTPException(status_code=422, detail=str(refused)) from None
    except _part("sync").Refused as refused:
        if refused.findings:
            raise HTTPException(status_code=422, detail={"message": str(refused),
                                                         "findings": list(refused.findings)}) from None
        raise HTTPException(status_code=422, detail=str(refused)) from None


@router.get("/online/sync")
def sync_state() -> dict:
    """The switch, and the plugins from the other computer or shared with the Owner that wait for his yes."""
    with _store() as store:
        return _part("sync").state(store, _folder())


@router.post("/online/sync/switch")
def sync_switch(payload: Any = Body(None)) -> dict:
    """The switch on Your account: `{"on": true}` or `{"on": false}`."""
    fields = _only(payload, ("on",))
    with _store() as store, _sync_refusals():
        return _part("sync").switch(store, fields["on"], folder=_folder())


@router.post("/online/sync/run")
def sync_run() -> dict:
    """Send the Owner's own plugins that changed, then read what waits for him here."""
    online = _part("online")
    with _store() as store, _sync_refusals():
        account = online.Account(online.Client(), online.account_vault(), store)
        return _part("sync").run(store, account, _folder())


SHARING_CLOSED = "Sharing a plugin with people has no screen yet, so Joyfillia does not share from here."


@router.post("/online/sync/share")
def sync_share(payload: Any = Body(None)) -> dict:
    """Closed to every caller (review 157): sharing sends the Owner's plugin to an address of the caller's choosing,
    so it waits for a screen with the Owner's own press. `sync.share` is ready for that screen."""
    raise HTTPException(status_code=403, detail=SHARING_CLOSED)


@router.post("/online/sync/not-here")
def sync_not_here(payload: Any = Body(None)) -> dict:
    """"Not here" on a card: this version is not offered again on this computer."""
    fields = _only(payload, ("offer",))
    online = _part("online")
    with _store() as store, _sync_refusals():
        account = online.Account(online.Client(), online.account_vault(), store)
        return _part("sync").not_here(store, account, _folder(), fields["offer"])


@router.post("/online/sync/look")
def sync_look(payload: Any = Body(None)) -> dict:
    """"Install" on a card: the install sheet's facts for the copy read, with `staged`. Nothing installed;
    the Owner's yes is `/plugins/install`."""
    fields = _only(payload, ("offer",))
    with _store() as store, _sync_refusals():
        return _part("sync").look(store, _folder(), fields["offer"])


# ── stage 6, phase 2: the shelf of plugins (brief 048) ──────────────────────

_FIRST_SET = _ADDON_DIR / "first_set"
"""Joyfillia's own plugins, installed at the first start (plugin_shelf.Shelf.install_first_set)."""


def _shelf(store: Any) -> Any:
    return _part("plugin_shelf").Shelf(store, _folder())


def _plugin(shelf: Any, installed: Any) -> dict:
    return installed.as_dict(shelf.choices(installed.manifest.id))


@router.get("/plugins")
def plugins() -> dict:
    """The installed plugins, with each action's choice. The first set is installed at the add-on's start
    (`register`, brief 172) and asked for again here, for an engine whose Agents have not started yet: once per
    plugin, never again for one the Owner removed."""
    with _store() as store, _refusals():
        shelf = _shelf(store)
        shelf.install_first_set(_FIRST_SET)
        return {
            "plugins": [_plugin(shelf, installed) for installed in shelf.listed()],
            "paused": _part("plugin_door").Door(store, _folder()).paused(),
        }


@router.post("/plugins/look")
def look_at_a_plugin(payload: dict = Body(...)) -> dict:
    """What the install sheet shows for a plugin in a Workspace's folder, from a copy on the shelf
    the Agent can no longer change. `staged` is that copy; the yes installs exactly it."""
    with _store() as store, _refusals():
        folder = _part("plugin_shelf").folder_in(_folder_of(store, payload.get("workspace_id")), payload.get("path"))
        return _shelf(store).stage(folder, came_from="workspace")


@router.post("/plugins/install")
def install_a_plugin(payload: dict = Body(...)) -> dict:
    """The Owner's yes on the install sheet: install the copy he looked at."""
    seen = payload.get("seen")
    if seen is not None and not isinstance(seen, str):
        raise HTTPException(status_code=422, detail="seen must be the fingerprint the sheet showed.")
    with _store() as store, _refusals():
        shelf = _shelf(store)
        installed = shelf.install_staged(payload.get("staged"), seen=seen)
        return {"plugin": _plugin(shelf, installed), "new": installed.new, "removed": installed.removed}


@router.post("/plugins/{plugin_id}/copy")
def copy_a_plugin(plugin_id: str, payload: dict = Body(...)) -> dict:
    """Copy to change it: the plugin's files into the Workspace's folder, with a new id."""
    with _store() as store, _refusals():
        folder = _folder_of(store, payload.get("workspace_id"))
        copied = _shelf(store).copy(plugin_id, folder)
        return {"id": copied.name, "path": copied.relative_to(Path(folder).resolve()).as_posix()}


@router.post("/plugins/{plugin_id}/remove")
def remove_a_plugin(plugin_id: str, payload: dict = Body(...)) -> dict:
    """Remove a plugin. Its data is kept unless `keep_data` is false."""
    keep_data = payload.get("keep_data", True)
    if not isinstance(keep_data, bool):
        raise HTTPException(status_code=422, detail="keep_data must be true or false.")
    with _store() as store, _refusals():
        _shelf(store).remove(plugin_id, keep_data=keep_data)
        return {"ok": True}


@router.put("/plugins/{plugin_id}/actions/{action}")
def set_a_plugin_action_s_choice(plugin_id: str, action: str, payload: dict = Body(...)) -> dict:
    """The Owner's choice for one action, for all Agents: allowed, asks_first or not_allowed."""
    with _store() as store, _refusals():
        return {"choices": _shelf(store).set_choice(plugin_id, action, payload.get("choice"))}


# ── stage 6, phase 7: a plugin from a link (brief 137) ──────────────────────
# `plugin_link.py` owns the address and the fetch; each door checks the address before anything reaches
# out, fetches one commit into the shelf's own place and stages it. The yes is `/plugins/install`, which
# installs that staged copy and fetches nothing. A refusal is a 422 with the add-on's own sentence.


@router.post("/plugins/link/look")
def look_at_a_plugin_from_a_link(payload: Any = Body(...)) -> dict:
    """Install from a link, up to the sheet: `address` (https, a public git repository) and an optional
    `folder` inside it. What the install sheet shows, with `staged` and the fetched `commit`."""
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="Paste the https address of the plugin's repository.")
    with _store() as store, _refusals():
        return _part("plugin_link").look(_shelf(store), payload.get("address"), payload.get("folder"))


@router.post("/plugins/{plugin_id}/update/look")
def look_for_a_plugin_s_update(plugin_id: str) -> dict:
    """Look for an update of a plugin installed from a link: `{"up_to_date": true, "commit"}`, or what
    the install sheet shows for the newest commit, staged."""
    with _store() as store, _refusals():
        return _part("plugin_link").look_for_update(_shelf(store), plugin_id)


# ── stage 6, phase 3: the door and the data of a plugin (brief 112) ─────────
# `plugin_door.py` owns every rule. The door routes take who is asking only from the main process's stamp
# and refuse any call without the door key, which only the main process's box holds: the app's sign-in is
# not enough, as the renderer and the engine app's own plugins hold it too. A plugin's mistakes come back as
# 200 with {"ok": false, "error": <sentence>}, because the box's caller of this address throws away the words
# of a 4xx; only a missing or wrong key is a 403. The renderer may read only which plugins have calls waiting.

NOT_THE_BOX = "Only Joyfillia's plugin box may call the door."


def _from_the_box(payload: Any) -> None:
    if not isinstance(payload, dict) or not _part("plugin_door").key_matches(_folder(), payload.get("key")):
        raise HTTPException(status_code=403, detail=NOT_THE_BOX)


def _door_call(payload: Any, *, answering: bool) -> dict:
    _from_the_box(payload)
    door_part = _part("plugin_door")
    with _store() as store:
        try:
            stamp, verb, body = door_part.read_door_call(payload)
            if (verb == door_part.ANSWER_VERB) != answering:
                raise door_part.Refused(
                    "An answer to an action goes to the answer route." if not answering else "The answer route takes only answers."
                )
            value = door_part.Door(store, _folder()).call(stamp, verb, body)
        except (ValueError, LookupError) as refused:
            return {"ok": False, "error": str(refused)}
        except ArithmeticError:  # OverflowError and the like: a number the door could not hold (review 116)
            return {"ok": False, "error": "A number in the call is too large."}
        return {"ok": True, "value": value}


@router.post("/plugins/door")
def a_plugin_s_door(payload: Any = Body(...)) -> dict:
    """A plugin's call, handed on by the box with its stamp and the door key: its data, or the actions to take."""
    return _door_call(payload, answering=False)


@router.post("/plugins/door/answer")
def a_plugin_s_answer(payload: Any = Body(...)) -> dict:
    """A plugin's answer to an action it took, handed on by the box with its stamp and the door key."""
    return _door_call(payload, answering=True)


@router.post("/plugins/door/account")
def a_plugin_s_account(payload: Any = Body(...)) -> dict:
    """The box, for one request of an account plugin's page that its own rule would give the key to: the key, from the
    Vault, for the main process alone (stage 6, phase 8b). Who asks is the box's stamp; the key's name is the installed
    manifest's, never the caller's. No verb of a page's door reaches this, and without the door key it says nothing."""
    _from_the_box(payload)
    if set(payload) != {"key", "plugin", "workspace", "address"}:
        raise HTTPException(status_code=422, detail="The box's ask names the plugin, the Workspace and the address only.")
    door_part = _part("plugin_door")
    with _store() as store:
        try:
            stamp = door_part.Stamp(door_part.checked_id(payload["plugin"]), door_part._workspace_id(payload["workspace"]))
            return {"ok": True, "value": door_part.Door(store, _folder()).account_key(stamp, payload["address"])}
        except (ValueError, LookupError) as refused:
            return {"ok": False, "error": str(refused)}


@router.post("/plugins/door/paused")
def plugins_paused(payload: Any = Body(...)) -> dict:
    """The box, at its start: whether plugins are paused because the app runs without its sandbox."""
    _from_the_box(payload)
    if set(payload) != {"key", "paused"} or not isinstance(payload["paused"], bool):
        raise HTTPException(status_code=422, detail="Say whether plugins are paused, true or false.")
    with _store() as store:
        _part("plugin_door").Door(store, _folder()).set_paused(payload["paused"])
    return {"ok": True}


@router.post("/plugins/door/closed")
def a_draft_box_closed(payload: Any = Body(...)) -> dict:
    """The box: a draft's box closed, so its throwaway data goes, and its folder with it (stage 6, phase 6). Not while
    a check still waits for one of its calls: then the next box takes them (brief 166, fault 1)."""
    _from_the_box(payload)
    door_part = _part("plugin_door")
    if set(payload) != {"key", "plugin", "workspace", "draft"} or payload["draft"] is not True:
        raise HTTPException(status_code=422, detail="Only a draft box's data is dropped when it closes.")
    with _store() as store, _refusals():
        if door_part.Door(store, _folder()).draft_box_closed(payload["plugin"], payload["workspace"]):
            _shelf(store).remove_draft(payload["plugin"], payload["workspace"])
    return {"ok": True}


@router.post("/plugins/stopped")
def plugins_the_owner_stopped(payload: Any = Body(...)) -> dict:
    """For the renderer, which owns the Stop: the plugins the Owner stopped, each in one Workspace or in every one
    (`workspace` null), so their calls end at once with Joyfillia's sentence (brief 166, fault 4). It can only end
    calls, never start one; anything not exactly this shape is refused."""
    door_part = _part("plugin_door")
    rows = payload.get("stopped") if isinstance(payload, dict) and set(payload) == {"stopped"} else None
    if (
        not isinstance(rows, list)
        or len(rows) > 50
        or not all(isinstance(row, dict) and set(row) == {"plugin", "workspace", "draft"} for row in rows)
    ):
        raise HTTPException(status_code=422, detail="Say which plugins were stopped: plugin, workspace and draft each.")
    with _store() as store, _refusals():
        door = door_part.Door(store, _folder())
        for row in rows:
            if row["workspace"] is not None and (isinstance(row["workspace"], bool) or not isinstance(row["workspace"], int)):
                raise HTTPException(status_code=422, detail="A Workspace is its number.")
            door.owner_stopped(row["plugin"], row["workspace"], row["draft"])
    return {"ok": True}


@router.get("/plugins/waiting")
def plugins_with_calls_waiting() -> dict:
    """For the renderer: which plugins have an Agent's action waiting, in which Workspace. Never what is asked."""
    # No door key is made here: only the engine the box calls makes and writes one, so another (a profile's own)
    # never writes a key of its own over it.
    door_part = _part("plugin_door")
    with _store() as store:
        return {"waiting": door_part.Door(store, _folder()).waiting()}


# ── stage 6, phase 6: an Agent builds a plugin (brief 136) ──────────────────
# `plugin_shelf.py` owns building. An Agent's `plugin_install` stages the folder and raises a card; the screen reads
# here what each staged copy shows on the install sheet, and the Owner's Install is `/plugins/install` as for any
# folder. Nothing here installs.


@router.get("/plugins/asked")
def plugins_agents_asked_to_install() -> dict:
    """The staged copies Agents asked to install, newest first: what the sheet shows, the token, the request."""
    with _store() as store, _refusals():
        return {"asked": _shelf(store).asked()}


# ── stage 6, phase 8a: a paid plugin asks to be paid (brief 162) ─────────────
# `plugin_door.py` owns the rule. Only the box's door, with the door key, makes an ask (`checkout`); the screen reads
# the open asks (never an address) and answers one. Only its yes gets the address, which the screen opens in the
# browser on the Owner's press. There is no route that makes an ask, and none an Agent's tool calls.


@router.get("/plugins/checkouts")
def plugins_asking_to_be_paid() -> dict:
    """For "Pay the maker": the open asks, each with its plugin, Workspace, name, maker and checkout host."""
    with _store() as store:
        return {"checkouts": _part("plugin_door").Door(store, _folder()).checkouts()}


@router.post("/plugins/checkouts/{ask}")
def answer_an_ask_to_be_paid(ask: int, payload: Any = Body(...)) -> dict:
    """The Owner's answer, once: {"open": true} gives the address to open; {"open": false} is "Not now"."""
    if not isinstance(payload, dict) or set(payload) != {"open"} or not isinstance(payload["open"], bool):
        raise HTTPException(status_code=422, detail="Say whether to open the checkout, true or false.")
    with _store() as store, _refusals():
        address = _part("plugin_door").Door(store, _folder()).answer_checkout(ask, open_it=payload["open"])
    return {"address": address} if address is not None else {}


# ── Stage 4, phase 6: the Library's shelf and adding (brief 081) ─────────────
# `library.py` owns what an item is, adding it and which folders may be trusted; `attach.py` writes the
# trust lists. Every add, remove and change of Members writes them again.


def _library(store: Any) -> Any:
    library = _part("library")
    return library.Library(store, library.read_shelf(library.installed_shelf(_root())))


def _library_trust(store: Any) -> dict:
    """Write every Agent's trust list again. Never raises: what failed is in the answer, and each
    session's start checks again (`library.trust_at_start`)."""
    try:
        report = _part("library").Library(store, _part("library").Shelf({}, [])).trust(_root())
    except Exception as error:
        return {"changed": [], "failed": [{"agent": "", "reason": type(error).__name__}]}
    return {"changed": report.changed, "failed": report.failed}


def _library_payload(payload: dict) -> tuple[int, str]:
    workspace_id, item_id = payload.get("workspace_id"), payload.get("item_id")
    if not isinstance(workspace_id, int) or isinstance(workspace_id, bool) or not isinstance(item_id, str):
        raise HTTPException(status_code=422, detail="Say which Workspace and which item.")
    return workspace_id, item_id


def _library_yes(payload: dict) -> bool | str:
    """The person's yes to a question of the Library: the hash it showed of a skill changed since it was added
    (`seen`), else whether `replace` was said."""
    seen = payload.get("seen")
    if seen is not None and (not isinstance(seen, str) or not re.fullmatch(r"[0-9a-f]{64}", seen)):
        raise HTTPException(status_code=422, detail="Look at the item again.")
    return payload.get("replace") is True and (seen or True)


def _library_first_save(store: Any, payload: dict) -> Callable[[], bool] | None:
    """What starts the folder's history, with a first save of the person's files. Only `true` itself is the yes: the
    screen that sends it has said what is saved."""
    return (lambda: _give_history(store, payload["workspace_id"])) if payload.get("first_save") is True else None


def _library_question(question: Any) -> JSONResponse:
    """409 with the question, and the hash a yes to it must bring back. `asks`: "history" when the yes it needs is
    `first_save`; left out for a design pack's."""
    asks = {"asks": question.asks} if question.asks else {}
    return JSONResponse(status_code=409, content={"detail": str(question), "seen": question.seen, **asks})


@router.get("/library")
def library_shelf(workspace_id: int | None = None) -> dict:
    """Every item on the shelf, and, given a Workspace, the ids of what is added to it and the state of each: who
    uses its skill, why nobody does, or that its saved prompt is gone (`library_state`). `history`: why its folder
    keeps none, where that is so."""
    with _store() as store, _refusals():
        library = _library(store)
        states = library.states(workspace_id) if workspace_id is not None else {}
        added = library.added(workspace_id) if workspace_id is not None else []
        return {"items": [item.as_dict() for item in library.shelf.items.values()], "added": added, "states": states,
                "history": library.why_no_history(workspace_id) if workspace_id is not None else None}


@router.get("/library/{item_id}")
def library_item(item_id: str) -> dict:
    with _store() as store, _refusals():
        return {"item": _library(store).item(item_id).as_dict()}


@router.post("/library/add")
def library_add(payload: dict = Body(...)) -> dict:
    """Add an item to a Workspace. 409 with the question when it would replace a design pack, or when it brings a skill
    and the folder keeps no history: asked again with `first_save`, one is started and the item added."""
    workspace_id, item_id = _library_payload(payload)
    with _store() as store, _refusals():
        library = _library(store)
        try:
            added = library.add(workspace_id, item_id, replace=_library_yes(payload),
                                first_save=_library_first_save(store, payload))
        except _part("library").AskFirst as question:
            return _library_question(question)
        finally:
            trust = _library_trust(store)
        return {"added": added.as_dict(), "trust": trust, "state": library.states(workspace_id).get(item_id)}


@router.post("/library/remove")
def library_remove(payload: dict = Body(...)) -> dict:
    """Take an item off a Workspace. 409 with the question when its skill was changed since it was added; asked
    again with the `seen` of that answer, it goes. `left`: where what could not be deleted is."""
    workspace_id, item_id = _library_payload(payload)
    seen = _library_yes({**payload, "replace": True})
    with _store() as store, _refusals():
        try:
            left = _library(store).remove(workspace_id, item_id, seen=seen if isinstance(seen, str) else None)
        except _part("library").AskFirst as question:
            return _library_question(question)
        finally:
            trust = _library_trust(store)
        return {"ok": True, "trust": trust, "left": left}


@router.post("/library/trust")
def library_trust() -> dict:
    """Write every Agent's trust list again: a folder whose skills changed since the Library added them
    is taken off. For the guard and the notes' reader after a change in a folder's skills."""
    with _store() as store, _refusals():
        return {"trust": _library_trust(store)}
