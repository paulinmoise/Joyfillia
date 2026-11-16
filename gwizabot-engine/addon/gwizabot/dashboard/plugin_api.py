"""The Owner's web API for the Brain and the books. Hermes mounts `router` at /api/plugins/gwizabot/.

This is the Owner's view: it sees every Memory and every Workspace, what every Agent spent,
and what every Agent asked to send outside. Hermes's gateway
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
    }


@router.put("/budgets")
def set_budgets(change: dict = Body(...)) -> dict:
    """Change one Budget or both. A key left out is not changed; null means no limit."""
    budget = _part("budget")
    keys = {"company_per_day": budget.COMPANY_KEY, "agent_per_day": budget.AGENT_KEY}
    with _refusals():
        # Every amount is checked before any is kept: one refused amount changes neither Budget.
        kept = {key: budget.store_value(budget.checked_amount(change[name])) for name, key in keys.items() if name in change}
    with _store() as store:
        books = _part("books").Books(store)
        for key, value in kept.items():
            books.set_setting(key, value)
        return {"budgets": _budgets(budget.read_budgets(books.setting))}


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
    return {"waiting": [asdict(request) for request in waiting], "decided": [asdict(request) for request in decided]}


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
    """Whether the Owner has been through GwizaBot's first run."""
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
    return {"attached": report.attached, "unchanged": report.unchanged, "failed": report.failed}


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
    """Give one Agent its email tools, or take them away. The key itself is not GwizaBot's to see:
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
