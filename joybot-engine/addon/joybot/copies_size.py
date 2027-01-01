"""How old a copy of a folder is, and how much room it takes: counted beside everything else, in nobody's way (brief 365).

A copy can hold any number of files, and the list of copies is asked for again and again. So one thread, one copy at a time,
adds up the bytes of the files in the copy's own folder; an answer is kept for `KEPT_FOR` seconds, and an older one is still
given while it is counted anew. A count stops at `MOST_FILES` files and folders or after `MOST_SECONDS`, and then says that
there is more. No link and no junction is followed. `history_copies.copies` is the one caller.
"""

from __future__ import annotations

import os
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from .system import is_link

KEPT_FOR = 600.0
MOST_FILES = 500_000
MOST_SECONDS = 60.0


@dataclass(frozen=True)
class Size:
    """The bytes of a copy's files, and whether there is more than was counted."""

    bytes: int
    more: bool


def made(admin: Path) -> float | None:
    """When a copy was made: git writes `commondir` in the copy's place in the history (`admin`) then, and never again."""
    try:
        return (admin / "commondir").stat().st_mtime
    except OSError:
        return None


def made_at(admin: Path) -> str | None:
    """`made`, as the list of copies says it."""
    at = made(admin)
    try:
        return None if at is None else datetime.fromtimestamp(at, UTC).isoformat()
    except (OSError, ValueError, OverflowError):
        return None  # shown as not known


def count(
    place: str, *, most_files: int = MOST_FILES, most_seconds: float = MOST_SECONDS, now: Callable[[], float] = time.monotonic,
) -> Size | None:
    """The files under `place`, added up within the bounds; None when there is no such folder."""
    if not os.path.isdir(place):
        return None
    ends, total, seen, more, waiting = now() + most_seconds, 0, 0, False, [place]
    while waiting:
        try:
            with os.scandir(waiting.pop()) as entries:
                for entry in entries:
                    if seen >= most_files or now() > ends:
                        return Size(total, True)
                    seen += 1
                    if is_link(entry.path):
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        waiting.append(entry.path)
                    else:
                        total += entry.stat(follow_symlinks=False).st_size
        except OSError:
            more = True  # gone or shut meanwhile: what was counted stands, and is said to be not all
    return Size(total, more)


_turn = threading.Condition()
_known: dict[str, tuple[Size | None, float]] = {}
_waiting: deque[str] = deque()
_counting = False


def _count_them() -> None:
    global _counting
    while True:
        with _turn:
            if not _waiting:
                _counting = False
                return
            place = _waiting[0]
        try:
            found = count(place)
        except Exception:  # whatever the disk raised: the size is not known, and is said so
            found = None
        with _turn:
            _waiting.popleft()
            _known[place] = (found, time.monotonic())
            _turn.notify_all()


def sizes(places: list[str], within: float) -> dict[str, dict | None]:
    """The size of each of these copies as far as it is known after at most `within` seconds: None for one that is still
    counted. One not known, or known for longer than `KEPT_FOR`, is counted from now on, in the background."""
    global _counting
    with _turn:
        fresh = time.monotonic() - KEPT_FOR
        _waiting.extend(one for one in places if one not in _waiting and _known.get(one, (None, fresh - 1))[1] < fresh)
        if _waiting and not _counting:
            _counting = True
            threading.Thread(target=_count_them, name="joyfillia-copy-sizes", daemon=True).start()
        _turn.wait_for(lambda: all(one in _known for one in places), timeout=within)
        found = {one: _known.get(one, (None, 0.0))[0] for one in places}
        return {one: size and asdict(size) for one, size in found.items()}


def forget(place: str) -> None:
    """What is known of this place no longer holds: it is counted anew when next asked for."""
    with _turn:
        _known.pop(place, None)
