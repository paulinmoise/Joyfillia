"""Light mode's places: at most two Agents at work at once, the Chief of Staff and one more (stage 7,
phase 6b, brief 149). `attach.py` says whether light mode is on; this file owns who holds a place.

The engine's before-turn hook can only refuse a turn: held past its time limit (30 s), the engine runs
the turn and skips every hook of the add-on for a minute, the Budget pause and the folder hold with
them. So everything here has a hard limit of its own, `LIMIT_S` in all, with a store wait of its own
(never the store's default), and a turn without a place is refused with the sentence below at once.
Nothing pretends to queue it.

With light mode off nothing here touches the store: the first question is whether it is on (one
cached read of the switch), and the answer "off" returns.

Two places. One is the Chief of Staff's alone; the other is for any one other Agent. A board Task
takes no place: the board's own limit (2 with light mode on, `attach.py`) already holds Tasks in a
queue that truly waits, and counting Tasks here would shut the Owner out of every Agent but the Chief
for a whole Mission. A helper turn inside another turn runs on its parent's place.

A place is never kept by a turn no longer at work: it is freed when the turn's model answers without a
tool call (its last call), when its program is gone, when it was not renewed for `STALE_S`, when it
is older than `LONGEST_S`, and when the same Session starts its next turn. What cannot be known
(whether a program is alive) keeps the place: it fails to "wait", never to "run".
"""

from __future__ import annotations

import os
import sqlite3
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import in_time
from .access import CHIEF_OF_STAFF
from .store import BrainStore

STALE_S = 15 * 60
"""A place not renewed by a model call for this long belongs to a turn that is no longer at work."""
LONGEST_S = 60 * 60
"""The longest a turn holds a place. An Agent's turn on a laptop takes minutes; one that runs past an
hour keeps running but is no longer counted, so a turn that never ends cannot shut the others out."""
RENEW_S = 60
"""A held place is renewed at most once a minute, so a model call seldom writes."""
LIMIT_S = in_time.LIMIT_S
"""All light mode may spend in one before-turn hook: half to look before the other rules, half to take."""
_STEP_S = LIMIT_S / 2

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
Note = Callable[[str, BaseException], None]

_MEMORY: list[float] = []
_SWITCH: list[tuple[object, bool]] = []
_HELD: dict[str, float] = {}
"""The Sessions this program holds a place for, and when each was last renewed."""


# ── what this computer and this program are ───────────────────────────────────


def memory_gb() -> float:
    """The computer's memory, read once for the program. Every reading light mode makes goes through here."""
    if not _MEMORY:
        from .attach import installed_memory_gb

        _MEMORY.append(installed_memory_gb())
    return _MEMORY[0]


def _now() -> float:
    return time.time()


def _me() -> tuple[int, float]:
    """This program's process id and start time."""
    import psutil

    pid = os.getpid()
    return pid, psutil.Process(pid).create_time()


def _alive(pid: int, born: float) -> bool:
    """Whether that program still runs: the same process id, started at the same time (a reused id is not)."""
    import psutil

    try:
        return abs(psutil.Process(pid).create_time() - born) < 1.0
    except psutil.NoSuchProcess:
        return False


def light_on(data_root: Path) -> bool:
    """Whether light mode is on. The switch is read once and kept until its file changes (the switch's own
    change clears it). A switch that cannot be read leaves it to the memory, as `attach.py` does."""
    from . import attach

    try:
        seen = (data_root / "config.yaml").stat()
        key: object = (seen.st_mtime_ns, seen.st_size, memory_gb())
    except OSError:
        key = (None, memory_gb())
    if _SWITCH and _SWITCH[0][0] == key:
        return _SWITCH[0][1]
    try:
        settings = attach.read_settings(data_root)
    except Exception:
        settings = {}
    on = attach.light_mode_on(settings if isinstance(settings, dict) else {}, memory_gb())
    _SWITCH[:] = [(key, on)]
    return on


# ── the places ────────────────────────────────────────────────────────────────


def _connect(folder: Path, seconds: float) -> sqlite3.Connection:
    """The store, opened by light mode itself with its own short wait. The store's own table must be there.

    It goes through the same door as every other opener first (send back 2 of review 194): `BrainStore` with
    `create=False` never makes a store, refuses a folder that is a link, and asks the witness, so a store removed,
    emptied or put back from an older copy raises here as it does for the guard. Then a connection of light mode's
    own, which never makes a file (`mode=rw`)."""
    BrainStore(Path(folder), create=False, attempts=1, wait_s=0.0, busy_ms=int(seconds * 1000), write_attempts=1).close()
    db = sqlite3.connect(f"{(Path(folder) / 'brain.db').absolute().as_uri()}?mode=rw", uri=True, timeout=seconds,
                         isolation_level=None)
    db.execute(f"PRAGMA busy_timeout = {int(seconds * 1000)}")
    return db


def _kept(alive: Alive, pid: int, born: float) -> bool:
    try:
        return bool(alive(pid, born))
    except Exception:
        return True  # not known: the place is kept


def _counted(rows: list[tuple], *, session: str, now: float, alive: Alive) -> tuple[list[tuple], list[str]]:
    """The places still counted, and the Sessions of those to free."""
    held, gone = [], []
    for row in rows:
        row_session, _chief, row_pid, row_born, seen, taken = row
        if row_session == session or now - seen > STALE_S or now - taken > LONGEST_S or not _kept(alive, row_pid, row_born):
            gone.append(row_session)
        else:
            held.append(row)
    return held, gone


def _taken(held: list[tuple], chief: bool) -> bool:
    """Whether the place this Agent may have is taken: the Chief's for the Chief, the other for anyone else."""
    return any(bool(row[1]) == chief for row in held)


_ROWS = "SELECT session_id, chief, pid, born, seen, taken FROM light_places"


def look(folder: Path, *, agent: str, session: str, now: float, alive: Alive, seconds: float = _STEP_S) -> str | None:
    """`WAITS` when this turn's place is taken, without writing anything."""
    db = _connect(folder, seconds)
    try:
        held, _gone = _counted(db.execute(_ROWS).fetchall(), session=session, now=now, alive=alive)
    finally:
        db.close()
    return WAITS if _taken(held, agent == CHIEF_OF_STAFF) else None


def take(folder: Path, *, agent: str, session: str, pid: int, born: float, now: float, alive: Alive,
         seconds: float = _STEP_S) -> str | None:
    """Take this turn's place in one write, or say why it waits (`WAITS`)."""
    chief = agent == CHIEF_OF_STAFF
    db = _connect(folder, seconds)
    try:
        db.execute("BEGIN IMMEDIATE")
        try:
            held, gone = _counted(db.execute(_ROWS).fetchall(), session=session, now=now, alive=alive)
            db.executemany("DELETE FROM light_places WHERE session_id = ?", [(found,) for found in gone])
            if _taken(held, chief):
                db.execute("COMMIT")
                return WAITS
            db.execute(
                "INSERT INTO light_places (session_id, agent, chief, pid, born, seen, taken) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (session, agent, int(chief), pid, born, now, now),
            )
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise
    finally:
        db.close()
    _HELD[session] = now
    return None


def places(folder: Path) -> list[tuple[str, str]]:
    """The places held, as (agent, session), oldest first."""
    db = _connect(folder, _STEP_S)
    try:
        return [(agent, session) for agent, session in db.execute("SELECT agent, session_id FROM light_places ORDER BY taken")]
    finally:
        db.close()


# ── what the before-turn hook and the after-call hook ask ─────────────────────


def _session_of(kwargs: dict) -> str:
    return str(kwargs.get("session_id") or kwargs.get("turn_id") or "")


def _counts(kwargs: dict, task: str) -> bool:
    """Whether this turn needs a place at all. A board Task does not (the board holds Tasks); a helper turn
    inside another turn does not either: it counts with its parent's place."""
    return not task and not kwargs.get("parent_session_id")


def _ask(work: Callable[[], str | None], note: Note, what: str) -> str | None:
    try:
        return work()
    except Exception as error:
        note(what, error)
        return UNCOUNTED


def before_rules(folder: Path, data_root: Path, *, agent: str, task: str, kwargs: dict, note: Note) -> str | None:
    """Asked before the other rules of the turn: `WAITS` when the place is taken, so a refused turn never
    uses up another rule's one-time note. Light mode off: nothing is opened."""
    if not _counts(kwargs, task) or not light_on(data_root):
        return None
    session = _session_of(kwargs)
    return _ask(lambda: look(folder, agent=agent, session=session, now=_now(), alive=_alive), note,
                "look at the light mode places")


def after_rules(folder: Path, data_root: Path, *, agent: str, task: str, kwargs: dict, note: Note) -> str | None:
    """Asked once the other rules let the turn through: take its place, or refuse it. A raise refuses."""
    if not _counts(kwargs, task) or not light_on(data_root):
        return None

    def work() -> str | None:
        session = _session_of(kwargs)
        if not session:
            raise ValueError("a turn without a Session")
        pid, born = _me()
        return take(folder, agent=agent, session=session, pid=pid, born=born, now=_now(), alive=_alive)

    return _ask(work, note, "take a light mode place")


def after_call(folder: Path, data_root: Path, *, kwargs: dict) -> None:
    """After a model call. Only a Session this program holds a place for is looked at: its last call (no tool
    asked for) frees the place, any other renews it at most once a minute. Nothing else touches the store."""
    session = _session_of(kwargs)
    if session not in _HELD or not light_on(data_root):
        return
    pid, _born = _me()
    now = _now()
    if kwargs.get("assistant_tool_call_count") == 0:
        sql, values = "DELETE FROM light_places WHERE session_id = ? AND pid = ?", (session, pid)
        _HELD.pop(session, None)
    elif now - _HELD[session] >= RENEW_S:
        sql, values = "UPDATE light_places SET seen = ? WHERE session_id = ? AND pid = ?", (now, session, pid)
        _HELD[session] = now
    else:
        return
    db = _connect(folder, _STEP_S)
    try:
        db.execute(sql, values)
    finally:
        db.close()
