"""The Vault's doors (stage 5, phase 2): list, add, change, remove, choose, and take back a first-use yes; and
(phase 7) where the Agents' keys are, "Move them into the Vault" and "Put them back".

`plugin_api.py` loads this file through the add-on's package and includes its router with one line
(`make_router`), handing over the store for one call, the refusals turned into answers, and the check that
refuses a caller below Medium, which this router also carries itself, so it holds wherever it is included.
The rules are `vault.py`'s. No door answers with a value: they return names, kinds, hosts, the Workspaces
chosen and the first-use yeses. A request's body is read here, not by the framework, so a malformed one is
refused in plain words and nothing it held is ever repeated in an answer or an error.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from .. import vault_keys
from ..vault import Vault

_LONGEST_BODY = 64 * 1024
_FIELDS = {
    "add": ({"name", "kind", "value"}, {"host", "username"}),
    "change": ({"name", "value"}, {"host", "username"}),
    "remove": ({"name"}, set()),
    "choose": ({"workspace_id", "names"}, set()),
    "take-back": ({"name", "agent_id"}, set()),
    "move": (set(), set()),
    "put-back": (set(), set()),
    "keys/save": ({"agent", "key", "value"}, set()),
    "keys/remove": ({"agent", "key"}, set()),
}


_TOO_LONG = "That request is too long for the Vault."


async def _body(request: Request) -> dict:
    """The request's JSON object. Refused in words that repeat nothing of it. Its type and its length are
    checked before any of it is read: only JSON, as the app sends it (a page elsewhere cannot send JSON without
    asking first, as it can send plain text), and never more than `_LONGEST_BODY` bytes, said or read."""
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        raise HTTPException(status_code=415, detail="The Vault takes requests from the app only.")
    said = request.headers.get("content-length")
    if said is not None and (not said.strip().isdigit() or int(said) > _LONGEST_BODY):
        raise HTTPException(status_code=413, detail=_TOO_LONG)
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > _LONGEST_BODY:
            raise HTTPException(status_code=413, detail=_TOO_LONG)
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise HTTPException(status_code=422, detail="The Vault could not read that request.") from None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="The Vault could not read that request.")
    return payload


def _fields(door: str, payload: dict) -> dict:
    needed, may = _FIELDS[door]
    if set(payload) - needed - may:
        raise HTTPException(status_code=422, detail="That request has a field the Vault does not take.")
    if needed - set(payload):
        raise HTTPException(status_code=422, detail="That request is missing a field the Vault needs.")
    return payload


def make_router(
    *,
    store: Callable[[], AbstractContextManager[Any]],
    refusals: Callable[[], AbstractContextManager[None]],
    from_the_app: Callable[..., None],
) -> APIRouter:
    router = APIRouter(dependencies=[Depends(from_the_app)])

    @router.get("/vault")
    def listed() -> dict:
        """Every entry by name, kind and host (a key's from its protected file), with its Workspaces and first-use
        yeses: never a value."""
        with store() as opened, refusals():
            return {"entries": [entry.as_dict() for entry in Vault(opened).entries_shown()]}

    @router.post("/vault/add")
    def add(payload: dict = Depends(_body)) -> dict:
        given = _fields("add", payload)
        with store() as opened, refusals():
            entry = Vault(opened).add(given["name"], given["kind"], given["value"], host=given.get("host"),
                                      username=given.get("username"))
            return {"entry": entry.as_dict()}

    @router.post("/vault/change")
    def change(payload: dict = Depends(_body)) -> dict:
        given = _fields("change", payload)
        with store() as opened, refusals():
            entry = Vault(opened).change(given["name"], given["value"], host=given.get("host"),
                                         username=given.get("username"))
            answer = {"entry": entry.as_dict()}
            # Phase 7: an Agent's engine key, changed here, is read again by the engine (whether at once is
            # measured in brief 158's report and said by `refreshed`).
            refreshed = _keys(opened).refresh_for(entry.name)
            if refreshed is not None:
                answer["refreshed"] = refreshed
            return answer

    @router.post("/vault/remove")
    def remove(payload: dict = Depends(_body)) -> dict:
        given = _fields("remove", payload)
        with store() as opened, refusals():
            Vault(opened).remove(given["name"])
            return {"ok": True}

    @router.post("/vault/choose")
    def choose(payload: dict = Depends(_body)) -> dict:
        """The names an Agent working in the Workspace may use, all at once."""
        given = _fields("choose", payload)
        with store() as opened, refusals():
            return {"chosen": Vault(opened).choose(given["workspace_id"], given["names"])}

    @router.post("/vault/take-back")
    def take_back(payload: dict = Depends(_body)) -> dict:
        """The Agent's next use of this saved login asks the Owner again."""
        given = _fields("take-back", payload)
        with store() as opened, refusals():
            Vault(opened).take_back_yes(given["name"], given["agent_id"])
            return {"ok": True}

    # ── Stage 5, phase 7: keys moved into the Vault (the rules are `vault_keys.py`'s) ──
    # The data folder is the one the store is in. Each answer holds names and counts, never a key.

    def _keys(opened: Any) -> vault_keys.Keys:
        return vault_keys.Keys(opened, Path(opened.folder).parent)

    # The names and shapes are the "Keys from before" card's (brief 159, `settings/vault.ts`): `left` is how many
    # keys are still in an old file; `ok` is true only when every key went where it was asked to.

    @router.get("/vault/keys-from-before")
    def keys_from_before() -> dict:
        """How many Agents' keys are still in an old file, and how many are in the Vault."""
        with store() as opened, refusals():
            counts = _keys(opened).counts()
            return {"left": counts["in_old_files"], "in_vault": counts["in_vault"]}

    @router.post("/vault/move")
    def move(payload: dict = Depends(_body)) -> dict:
        """Every Agent's keys from its old file into the Vault."""
        _fields("move", payload)
        with store() as opened, refusals():
            keys = _keys(opened)
            steps = keys.move()
            return {"ok": all(step.moved for step in steps), "steps": [step.as_dict() for step in steps],
                    "refreshed": keys.refreshed}

    @router.post("/vault/put-back")
    def put_back(payload: dict = Depends(_body)) -> dict:
        """Every Agent's key in the Vault back into its old file."""
        _fields("put-back", payload)
        with store() as opened, refusals():
            keys = _keys(opened)
            steps = keys.put_back()
            return {"ok": all(step.moved for step in steps), "steps": [step.as_dict() for step in steps],
                    "refreshed": keys.refreshed}

    @router.get("/vault/keys/{agent_id}")
    def keys_of(agent_id: str) -> dict:
        """Whether that Agent's keys are read from the Vault, and which it holds: names only."""
        with store() as opened, refusals():
            return _keys(opened).where(agent_id)

    @router.post("/vault/keys/save")
    def save_key(payload: dict = Depends(_body)) -> dict:
        """A key the Owner typed for an Agent: "vault" when it was kept there; "file" when that Agent's keys are
        not moved, and the page saves it in the old file as before."""
        given = _fields("keys/save", payload)
        with store() as opened, refusals():
            keys = _keys(opened)
            kept = keys.save(given["agent"], given["key"], given["value"])
            return {"kept": kept, "refreshed": keys.refreshed}

    @router.post("/vault/keys/remove")
    def remove_key(payload: dict = Depends(_body)) -> dict:
        given = _fields("keys/remove", payload)
        with store() as opened, refusals():
            keys = _keys(opened)
            kept = keys.forget(given["agent"], given["key"])
            return {"kept": kept, "refreshed": keys.refreshed}

    return router
