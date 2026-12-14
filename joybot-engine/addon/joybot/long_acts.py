"""An act of the add-on that may take longer than the window waits for one call (brief 330): the one way it is
started and watched. Called by the doors (`dashboard/plugin_api.py`): "Merge what is done" now.

`start` answers at once and runs the work on its own thread. One act at a time per key: a second start while one
goes on is refused in the caller's words, and starts nothing. `state` says whether the act goes on and, once it
ended, what it gave: its answer, the words of its refusal (a ValueError or a LookupError), or that it failed.
The screen reads that state with the rest of the page it already asks for again, so a lost call or a closed
window changes nothing: the act ends as it would have, and the next ask shows the truth.

The acts are kept in the memory of the engine's program, shared by every load of the add-on in it, never on the
disk. "Going" is whether the act's thread is still alive, so no state says "going" for an act nobody runs. A
program that closes waits for its acts to end (the thread is not a daemon); one that is killed takes them, and
their state, with it.
"""

from __future__ import annotations

import contextvars
import sys
import threading
import types
import uuid
from collections.abc import Callable
from dataclasses import dataclass

# The add-on is loaded more than once in one program, under different package names: the acts are kept in one
# place for the whole program, so every load sees the same ones (as `history_copies` keeps its busy folders).
_SHARED = sys.modules.setdefault("joyfillia_long_acts", types.ModuleType("joyfillia_long_acts"))
if not hasattr(_SHARED, "acts"):
    _SHARED.acts, _SHARED.guard = {}, threading.Lock()
_acts: dict = _SHARED.acts
_guard: threading.Lock = _SHARED.guard


@dataclass
class _Act:
    run: str
    thread: threading.Thread | None = None
    answered: bool = False
    result: dict | None = None
    refused: str | None = None
    failed: bool = False


def _going(act: _Act) -> bool:
    """The one reading of "going": its thread runs and has not answered yet. A start is refused exactly while it
    holds, and `state` says it (review 331)."""
    return act.thread is not None and act.thread.is_alive() and not act.answered


def start(key: str, work: Callable[[], dict], *, busy: str, problem: Callable[[BaseException], None]) -> str:
    """Start `work` on its own thread and answer at once with the run's id. Refused with `busy` while an act of
    the same key goes on. A failure that is not a refusal is handed to `problem`, which notes it by its kind."""
    with _guard:
        before = _acts.get(key)
        if before is not None and _going(before):
            raise ValueError(busy)
        act = _Act(run=uuid.uuid4().hex)
        act.thread = threading.Thread(
            target=contextvars.copy_context().run, args=(_run, act, work, problem),
            name="joyfillia-long-act", daemon=False,
        )
        _acts[key] = act
        act.thread.start()
    return act.run


def _run(act: _Act, work: Callable[[], dict], problem: Callable[[BaseException], None]) -> None:
    try:
        act.result = work()
    except (ValueError, LookupError) as refused:
        act.refused = str(refused)
    except Exception as error:
        act.failed = True
        try:
            problem(error)
        except Exception:
            pass  # the act is read as failed all the same; the note is what could not be written
    except BaseException:
        # Stopped short of an answer (SystemExit in this thread): the thread ends here all the same, and the act is
        # read as failed, never as going.
        act.failed = True
    finally:
        act.answered = True


def state(key: str) -> dict | None:
    """The last act of that key in this program, or None: going or not, and what it gave."""
    with _guard:
        act = _acts.get(key)
    if act is None:
        return None
    going = _going(act)
    return {
        "run": act.run, "going": going, "result": None if going else act.result,
        "refused": None if going else act.refused, "failed": not going and (act.failed or not act.answered),
    }
