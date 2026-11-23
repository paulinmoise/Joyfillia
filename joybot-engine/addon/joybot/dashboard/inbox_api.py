"""The Inbox's doors: the three sections with their counts, and marking a note read.

`plugin_api.py` loads this file through the add-on's package and includes its router with one line
(`make_router`), handing over the helpers it already has: the store for one call, the refusals turned
into answers, the clock, the task board and the Agents' names. The rules are `inbox.py`'s; nothing
here decides what belongs where. There is no door that makes a note: only the add-on's own code
does, so nothing that can reach the door can put a line in front of the Owner.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import asdict
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Query

from .. import guard
from ..books import Books
from ..inbox import Inbox, Listed

# A request cannot wait longer than the day an Agent is given, plus a little for clocks (as `/approvals`).
_LONGEST_WAIT_S = 86400 + 300
_MOST_WAITING = 50


def _section(listed: Listed) -> dict:
    return {"count": listed.count, "items": [asdict(item) for item in listed.items]}


def _settle(books: Books, now: str) -> None:
    """What `/approvals` does before it lists: a request asked before this engine started, or longer ago
    than anything can wait, can no longer be answered, so it is not shown as waiting."""
    try:
        guard.lose_stale_requests(books, None, guard.STARTED_AT)
        before = (datetime.strptime(now, "%Y-%m-%dT%H:%M:%SZ") - timedelta(seconds=_LONGEST_WAIT_S)).strftime("%Y-%m-%dT%H:%M:%SZ")
        books.lose_waiting(asked_before=before, outcome="timed_out")
    except (sqlite3.Error, ValueError):
        pass  # the list is still worth showing; the next call tries again


def make_router(
    *,
    store: Callable[[], AbstractContextManager[Any]],
    refusals: Callable[[], AbstractContextManager[None]],
    now: Callable[[], str],
    board: Callable[[], Any],
    names: Callable[[Any], dict[str, str]],
) -> APIRouter:
    router = APIRouter()

    def inbox_of(opened: Any) -> Inbox:
        try:
            named = names(opened)
        except (OSError, ValueError):
            named = {}
        return Inbox(opened, board=board(), names=named, now=now)

    @router.get("/inbox")
    def look(
        today_from: str = Query(..., description="Local midnight, as a UTC time."),
        waiting_agent: list[str] = Query(default=[], description="An Agent the engine says waits for the Owner."),
    ) -> dict:
        """Needs you, For your info and Done, newest first, each with its count. A part that could not be
        read is named in `unreadable`: what it would have added is missing, not none."""
        with store() as opened, refusals():
            if len(waiting_agent) > _MOST_WAITING:
                raise ValueError("Too many Agents.")
            inbox = inbox_of(opened)
            _settle(Books(opened, now=now), now())
            inbox.forget()
            seen = inbox.look(today_from=today_from, waiting_agents=waiting_agent)
        return {
            "needs_you": _section(seen.needs_you),
            "for_your_info": _section(seen.for_your_info),
            "done": _section(seen.done),
            "unreadable": list(seen.unreadable),
        }

    @router.post("/inbox/notes/{note_id}/read")
    def read_note(note_id: int) -> dict:
        """The Owner has read a note: it is in Done from now."""
        with store() as opened, refusals():
            return {"note": asdict(inbox_of(opened).mark_read(note_id))}

    return router
