"""One night's tidy-up for the Company whose data folder this file sits in (stage 4, choice 11).

The engine's scheduler runs it every night at 03:00 by the computer's clock, as a job with no Agent and no model;
`install.py` (`place_night`) copies it to `<data folder>/scripts/joyfillia_tidy_night.py` and places the job. What
the night merges and proposes is `tidy.py`'s; this file only decides whether tonight runs, and runs `tidy.run`.

- It takes no arguments and reads no file an Agent can write: the data folder is the one it lies in, and the add-on
  it runs is the installed copy in `plugins/joybot`. An Agent may write neither `scripts/` nor `plugins/`
  (`own_places`).
- Once a night: a night counts from 03:00 to 03:00 (`night_of`), and a night that already has its line is left
  alone. Only that same night: a line left by a clock set wrong, ahead, never stops the nights after it. Nights missed while the computer was off are caught up once, at the engine's next start (the job's
  `catch_up`), as the night it runs in.
- One run at a time, across every process of the data folder: a lock file in the add-on's folder. A second engine,
  or a run by hand, finds it held and does nothing, and notes nothing: the other run has the night.
- A night that cannot run (no store, a store that is not the one made here) and a failure are noted by kind only
  (`note_problem`), so the Owner's list of problems shows it, and never raised, so the job is never paused and the next
  night runs. What it prints is one line of counts.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

HOUR = 3
"""The hour a night starts, by the computer's clock: the job's schedule says the same (`install.py`)."""
LOCK = "tidy-night.lock"
FAILED = "The tidy-up failed; it is noted in the Brain's problems."
NOT_LOADED = "The tidy-up could not load the add-on ({kind})."


def night_of(now: datetime) -> str:
    """The night a run at `now` counts for: the date of the latest 03:00 at or before it."""
    return (now - timedelta(hours=HOUR)).date().isoformat()


def run_night(folder: Path, now: datetime, *, run: Callable | None = None) -> str:
    """Tonight's tidy-up of the Brain in `folder`, unless it ran already or is running. The line it leaves
    ("Merged 1 copy"), FAILED, or "" when nothing ran. `run` stands in for `tidy.run`. Never raises."""
    from . import system, tidy
    from .store import BrainStore, note_problem

    folder = Path(folder)
    if not folder.is_dir():
        return ""  # no Brain yet in this Company: nothing to tidy, and nothing is made
    night = night_of(now)
    try:
        handle = os.open(folder / LOCK, os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)
    except OSError as error:
        note_problem(folder, agent="", operation="tidy", error=error)
        return FAILED
    try:
        if not system.try_lock(handle):
            return ""  # another run has tonight in hand
        try:
            store = BrainStore(folder, create=False)
            try:
                last = tidy.last_night(store)
                if last is not None and last.night == night:
                    return ""
                return (run or tidy.run)(store, night=night).line
            finally:
                store.close()
        except Exception as error:  # the night did not run, and the job must end well so the next one does: noted
            note_problem(folder, agent="", operation="tidy", error=error)
            return FAILED
        finally:
            system.unlock(handle)
    finally:
        os.close(handle)


def _installed_addon(root: Path) -> str:
    """Load the add-on installed in `root/plugins/joybot` as a package; its name."""
    name = "joyfillia_tidy_night"
    if name not in sys.modules:
        addon = root / "plugins" / "joybot"
        spec = importlib.util.spec_from_file_location(name, addon / "__init__.py", submodule_search_locations=[str(addon)])
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return name


def main() -> int:
    """Run as the placed script: the data folder is the parent of `scripts/`, where this copy lies."""
    root = Path(__file__).resolve().parents[1]
    try:
        night = importlib.import_module(_installed_addon(root) + ".tidy_night")
    except Exception as error:  # no add-on to note it with: the job's output says the kind, and the job ends well
        print(NOT_LOADED.format(kind=type(error).__name__))
        return 0
    said = night.run_night(root / "joybot", datetime.now().astimezone())
    if said:
        print(said)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
