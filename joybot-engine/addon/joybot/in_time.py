"""The one limit for the guard's hooks, and the store opened for short waits (brief 183).

The engine skips a hook that runs past its time limit (30 s), runs the turn anyway, and skips every hook of the
add-on for a minute after. So a hook answers within `LIMIT_S`: `within` runs it on a thread of its own and says
when it is late, and the caller answers "hold", never "go". The thread is started in the caller's context: the
engine keeps the calling Agent's folder in a context variable for each turn.

Every store open inside a hook waits `BUSY_MS` at most, `ATTEMPTS` times: a store busy for a moment is waited for,
one held for longer is not, and a store that is missing is never made here (`create=False`).
"""

from __future__ import annotations

import contextvars
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .store import BrainStore

LIMIT_S = 2.0
"""All one hook of the guard may spend. Light mode spends half of it before the rules and half after."""
BUSY_MS = 200
"""How long one store call inside a hook waits for another writer."""
ATTEMPTS = 2


def within(work: Callable[[], Any], seconds: float = LIMIT_S) -> tuple[bool, Any]:
    """(True, what `work` gave) when it finished in time; (False, None) when it did not. What it raised is raised.
    A late thread is left to end by itself: every store call in it has a short wait of its own."""
    box: dict[str, Any] = {}
    finished = threading.Event()
    context = contextvars.copy_context()

    def run() -> None:
        try:
            box["value"] = context.run(work)
        except BaseException as error:  # handed to the caller
            box["error"] = error
        finally:
            finished.set()

    threading.Thread(target=run, name="joyfillia-hook", daemon=True).start()
    if not finished.wait(max(0.0, seconds)):
        return False, None
    if "error" in box:
        raise box["error"]
    return True, box.get("value")


SHORT: dict = {"attempts": ATTEMPTS, "wait_s": 0.05, "busy_ms": BUSY_MS, "write_attempts": ATTEMPTS}
"""How a hook opens the store: short waits for its opening and for each write."""


def short_store(folder: Path, *, create: bool = False) -> BrainStore:
    """The store in `folder` for one hook: short waits, and `StoreMissing` when it is not there (unless `create`)."""
    return BrainStore(Path(folder), create=create, **SHORT)
