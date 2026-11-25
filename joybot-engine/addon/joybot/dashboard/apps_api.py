"""The doors of Connected apps (stage 5, phase 4): list, add (by its address too), save, remove, pause in a
conversation, and what was done.

`plugin_api.py` loads this file through the add-on's package and includes its router with one line
(`make_router`), handing over the store for one call and the refusals turned into answers. The router is
included in the plugin's own, so every door refuses a caller below Medium (`_from_the_app`). The rules are
`apps.py`'s: the address is checked there, the entry name is chosen there, and nothing here decides what an
Agent may do. Only the Owner's app reaches these doors: no tool of an Agent does.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query, Request

from ..apps import App, Apps
from ..apps_found import SwitchedOff, look

_ADDED = {"kind", "name", "address", "agents"}
_SAVED = {"name", "level", "ask_changes", "agents", "actions"}


def _shown(app: App, paused: list[str] | None = None) -> dict:
    return {
        "entry": app.entry, "kind": app.kind, "name": app.name, "address": app.address, "level": app.level,
        "ask_changes": app.ask_changes, "agents": list(app.agents),
        "actions": [
            {"tool": one.tool, "read_only": one.read_only, "reads": one.reads, "on": one.on, "asks": one.asks}
            for one in app.actions.values()
        ],
        "added_at": app.added_at, "saved_at": app.saved_at, **({} if paused is None else {"paused_in": paused}),
    }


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
            return {"apps": [_shown(app, found.paused_conversations(app.entry)) for app in found.all()]}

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

    @router.get("/apps/{entry}/calls")
    def calls(entry: str, most: int = Query(50, ge=1, le=500)) -> dict:
        """What was done in an app, newest first: the tool, the Agent, the conversation, the time and the outcome."""
        with store() as opened, refusals():
            found = book(opened)
            if found.get(entry) is None:
                raise LookupError("There is no such app.")
            return {"calls": found.calls(entry, most=most)}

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
