"""The Owner's web API for the Brain. Hermes mounts `router` at /api/plugins/gwizabot/.

This is the Owner's view: it sees every Memory and every Workspace. Hermes's gateway
already refuses any call that does not carry the desktop app's own credentials.

Hermes imports this file by itself, under a name of its own, so the rest of the add-on
is loaded here from the folder above as a package of its own. Each call opens the
store, does its work and closes it: the store is one small local file.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query

_ADDON_DIR = Path(__file__).resolve().parent.parent
_PACKAGE = "gwizabot_owner_api"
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


def _workspace(workspace: Any) -> dict:
    return {
        "id": workspace.id,
        "name": workspace.name,
        "member_ids": list(workspace.member_ids),
        "reader_ids": list(workspace.reader_ids),
        "memory_count": workspace.memory_count,
    }


def _agent_list(value: Any, what: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(agent, str) for agent in value):
        raise HTTPException(status_code=422, detail=f"{what} must be a list of Agents.")
    return value


router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"ok": True, "version": _version()}


@router.get("/summary")
def summary(today_from: str = Query(..., description="Local midnight, as a UTC time.")) -> dict:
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
        return {
            "reachable": True,
            "version": version,
            **store.counts(today_from=today_from),
            "workspaces": [_workspace(workspace) for workspace in store.workspaces()],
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
        memory = store.record(
            text=text,
            layer=payload.get("layer") or "company",
            workspace_id=payload.get("workspace_id"),
            recorded_by=_part("store").OWNER,
            stated_by_owner=True,
            source_kind="owner",
        )
        return {"memory": _memory(memory)}


@router.patch("/memories/{memory_id}")
def change_memory(memory_id: int, payload: dict = Body(...)) -> dict:
    """Correct a Memory's words, move it to another layer, or both."""
    rewording = "text" in payload
    moving = "layer" in payload
    if not rewording and not moving:
        raise HTTPException(status_code=422, detail="Nothing to change.")
    if rewording and not isinstance(payload["text"], str):
        raise HTTPException(status_code=422, detail="A Memory cannot be empty.")
    with _store() as store, _refusals():
        if moving:
            store.move(memory_id, layer=payload["layer"], workspace_id=payload.get("workspace_id"))
        memory = store.correct(memory_id, payload["text"]) if rewording else store.get(memory_id)
        if memory is None:
            raise LookupError(f"There is no Memory {memory_id}.")
        return {"memory": _memory(memory)}


@router.delete("/memories/{memory_id}")
def delete_memory(memory_id: int) -> dict:
    with _store() as store:
        if not store.delete(memory_id):
            raise HTTPException(status_code=404, detail=f"There is no Memory {memory_id}.")
        return {"deleted": True}


@router.post("/workspaces")
def create_workspace(payload: dict = Body(...)) -> dict:
    name = payload.get("name")
    with _store() as store, _refusals():
        return {"workspace": _workspace(store.create_workspace(name if isinstance(name, str) else ""))}


@router.patch("/workspaces/{workspace_id}")
def change_workspace(workspace_id: int, payload: dict = Body(...)) -> dict:
    """Rename a Workspace, and choose its Members and Readers."""
    members = _agent_list(payload["member_ids"], "Members") if "member_ids" in payload else None
    readers = _agent_list(payload["reader_ids"], "Readers") if "reader_ids" in payload else None
    if "name" not in payload and members is None and readers is None:
        raise HTTPException(status_code=422, detail="Nothing to change.")
    with _store() as store, _refusals():
        if "name" in payload:
            store.rename_workspace(workspace_id, payload["name"] if isinstance(payload["name"], str) else "")
        # Members first: an Agent ticked as both ends up a Member.
        if members is not None:
            store.set_members(workspace_id, members)
        if readers is not None:
            store.set_readers(workspace_id, readers)
        for workspace in store.workspaces():
            if workspace.id == workspace_id:
                return {"workspace": _workspace(workspace)}
        raise LookupError(f"There is no Workspace {workspace_id}.")


@router.post("/agents/attach")
def attach_agents() -> dict:
    """Give every Agent the add-on and the setting that selects it. Safe to call at any time."""
    attach = _part("attach")
    installed = _root() / "plugins" / attach.ADDON_NAME
    if not (installed / "__init__.py").is_file():
        raise HTTPException(status_code=503, detail="The Brain add-on is not installed in the data folder.")
    report = attach.attach_all(_root(), installed, write_setting=lambda home: attach.write_brain_setting(home))
    return {"attached": report.attached, "unchanged": report.unchanged, "failed": report.failed}
