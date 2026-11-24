"""Light mode's places: at most two Agents at work at once, the Chief of Staff and one more (stage 7,
phase 6b, brief 149). `attach.py` says whether light mode is on; this file owns who holds a place.

The engine's before-turn hook can only refuse a turn: held past its time limit, the engine lets the turn
run and skips the add-on's hook for a minute. So a turn without a place is refused with the sentence
below, and nothing pretends to queue it.

A place is one row of the store, which every Agent's program shares, taken inside one write transaction
so two programs cannot both take the last one. A place is never kept by a turn no longer at work: it is
freed when the turn's model answers without a tool call (its last call), when its program is gone, when
it was not renewed for `STALE_S`, and when the same Session starts its next turn. What cannot be known
(whether a program is alive) keeps the place: it fails to "wait", never to "run".
"""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .access import CHIEF_OF_STAFF

PLACES = 2
"""Turns at work at once with light mode on (`attach.LIGHT_AGENTS`)."""
OTHERS = PLACES - 1
"""Of those, the places an Agent other than the Chief of Staff may hold: one is kept for the Chief."""
STALE_S = 15 * 60
"""A place not renewed by a model call for this long belongs to a turn that is no longer at work."""

WAITS = (
    "Light mode is on, so only the Chief of Staff and one more Agent work at once, and that place is taken. "
    "This turn did not start: send your message again when the other Agent has finished, "
    "or switch light mode off in Settings."
)
UNCOUNTED = (
    "Light mode is on, and the Agents at work could not be counted, so this turn did not start. "
    "Try again in a moment, or switch light mode off in Settings to go on."
)

Alive = Callable[[int, float], bool]


def _alive(pid: int, born: float) -> bool:
    """Whether that program still runs: the same process id, started at the same time (a reused id is not)."""
    import psutil

    try:
        return abs(psutil.Process(pid).create_time() - born) < 1.0
    except psutil.NoSuchProcess:
        return False


def _me() -> tuple[int, float]:
    """This program's process id and start time."""
    import psutil

    pid = os.getpid()
    return pid, psutil.Process(pid).create_time()


def _still_at_work(alive: Alive, pid: int, born: float) -> bool:
    try:
        return bool(alive(pid, born))
    except Exception:
        return True  # not known: the place is kept


def take_place(store: Any, *, agent: str, session: str, task: str, pid: int, born: float, now: float,
               light_on: bool, alive: Alive) -> str | None:
    """Take a place for this turn, or say why it waits (`WAITS`). A board Task's turn always takes one:
    the board's own limit holds Tasks. With light mode off every turn takes one, so the count is right
    the moment it is switched on."""
    chief = agent == CHIEF_OF_STAFF

    def work(db) -> str | None:
        rows = db.execute("SELECT session_id, chief, pid, born, seen FROM light_places").fetchall()
        for row_session, _chief, row_pid, row_born, seen in rows:
            if row_session == session or now - seen > STALE_S or not _still_at_work(alive, row_pid, row_born):
                db.execute("DELETE FROM light_places WHERE session_id = ?", (row_session,))
        held = db.execute("SELECT chief FROM light_places").fetchall()
        others = sum(1 for (row_chief,) in held if not row_chief)
        if light_on and not task and (len(held) >= PLACES or (not chief and others >= OTHERS)):
            return WAITS
        db.execute(
            "INSERT INTO light_places (session_id, agent, chief, task, pid, born, seen) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (session, agent, int(chief), int(bool(task)), pid, born, now),
        )
        return None

    return store.write(work)


def renew_place(store: Any, *, session: str, pid: int, now: float) -> None:
    store.write(lambda db: db.execute(
        "UPDATE light_places SET seen = ? WHERE session_id = ? AND pid = ?", (now, session, pid)))


def free_place(store: Any, *, session: str, pid: int) -> None:
    store.write(lambda db: db.execute("DELETE FROM light_places WHERE session_id = ? AND pid = ?", (session, pid)))


def places(store: Any) -> list[tuple[str, str]]:
    """The places held, as (agent, session), oldest first."""
    return [(agent, session) for agent, session in store.read("SELECT agent, session_id FROM light_places ORDER BY seen")]


# ── what the before-turn hook and the after-call hook ask ─────────────────────


def light_on_for(data_root: Path) -> bool:
    """Whether light mode is on. A switch that cannot be read leaves it to the memory, as `attach.py` does."""
    from . import attach

    try:
        settings = attach.read_settings(data_root)
    except Exception:
        settings = {}
    return attach.light_mode_on(settings if isinstance(settings, dict) else {}, attach.installed_memory_gb())


def _session_of(kwargs: dict) -> str:
    return str(kwargs.get("session_id") or kwargs.get("turn_id") or "")


def before_turn(store: Any, *, data_root: Path, agent: str, task: str, kwargs: dict, now: float,
                note: Callable[[str, BaseException], None]) -> str | None:
    """The sentence a turn is refused with, or None when it may run. A helper turn inside another turn
    runs on its parent's place. A raise here refuses with light mode on, and lets the turn run with it off."""
    if kwargs.get("parent_session_id"):
        return None
    on = light_on_for(data_root)
    try:
        session = _session_of(kwargs)
        if not session:
            raise ValueError("a turn without a Session")
        pid, born = _me()
        return take_place(store, agent=agent, session=session, task=task, pid=pid, born=born, now=now,
                          light_on=on, alive=_alive)
    except Exception as error:
        note("take a light mode place", error)
        return UNCOUNTED if on else None


def after_call(store: Any, *, kwargs: dict, now: float) -> None:
    """After a model call: its last call (no tool asked for) frees the turn's place, any other renews it."""
    session = _session_of(kwargs)
    if not session:
        return
    pid, _born = _me()
    if kwargs.get("assistant_tool_call_count") == 0:
        free_place(store, session=session, pid=pid)
    else:
        renew_place(store, session=session, pid=pid, now=now)
