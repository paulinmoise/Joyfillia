"""Writing which folders each Agent may load skills from, for `library.py`, which decides whose skills are as it wrote
them: one check and write at a time, what something else put on a list taken off again, and the copies of a Workspace's
folder (brief 400).

The engine looks for a folder's skills beside the nearest `.git`, and a copy, a Session's or a team worker's, has one of
its own: the trust of the folder does not reach it. So a copy is an entry of its own, for the Members of the folder's
Workspace, while its skills read as the folder's must and git says that it is the folder's copy. Anything that can write
in the folder can make a folder that only looks like one.

A failure never widens: where git fails, is slow or is not there, no copy is trusted, and the folder's own trust, which
asks git nothing, stays.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path

from . import attach, history_copies, system
from . import folder as folder_rule
from .copies_found import COPIES
from .store import BrainStore

log = logging.getLogger(__name__)

TAKEN = (
    'Skills in the folder of the Workspace "{workspace}" will no longer be used by {agent}: the folder had been '
    "trusted outside the Library, so Joyfillia took it off."
)
TAKEN_UNREAD = (
    "A folder trusted for {agent}'s skills outside the Library could not be read, so Joyfillia took it off."
)
"""What the Owner reads in the Inbox for each trust entry taken off (review 202; the ledger)."""

LOCK = "library-trust.lock"
LOCK_WAIT_S = 30.0
COPIES_WITHIN = 5.0
"""The seconds git may take to say which copies are real, in all, while the lock is held: one git that hangs may take as
long as the next Agent waits for the lock (`LOCK_WAIT_S`), which would then lose the folder's own trust."""


# ── one trust update at a time ───────────────────────────────────────────────


@contextmanager
def trust_lock(root: Path) -> Iterator[None]:
    """Hold `<data folder>/joybot/library-trust.lock` for one check and write of the trust lists, across
    every process of the engine. Not taken within LOCK_WAIT_S: TimeoutError (the session's start
    then takes the Library off its Agent)."""
    folder = Path(root) / attach.ADDON_NAME
    folder.mkdir(parents=True, exist_ok=True)
    handle = os.open(folder / LOCK, os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)
    try:
        deadline = time.monotonic() + LOCK_WAIT_S
        while True:
            if system.try_lock(handle):
                break
            if time.monotonic() > deadline:
                raise TimeoutError("the Library's trust lock is held")
            time.sleep(0.05)
        try:
            yield
        finally:
            system.unlock(handle)
    finally:
        os.close(handle)


# ── the copies of a Workspace's folder ───────────────────────────────────────


def sound_copies(folders: Mapping[int, tuple[str, Callable[[Path], bool]]]) -> dict[int, list[str]]:
    """For each Workspace, the copies of its folder that are trusted with it. `folders`: each Workspace's folder, and
    whether the skills in a place are what the Library recorded for it. The skills are read first, so git is asked only
    about a copy that could be trusted; then every Workspace at once, `COPIES_WITHIN` seconds in all."""
    found: dict[int, list[str]] = {}

    def ask(workspace: int, folder: str, names: list[str]) -> None:
        try:
            found[workspace] = history_copies.standing(folder, names)
        except Exception as error:  # whatever it is, its copies are not trusted
            log.warning("Library: the copies of Workspace %d could not be checked (%s): none is trusted",
                        workspace, type(error).__name__)

    asking = []
    for workspace, (folder, sound) in folders.items():
        if names := _names(workspace, folder, sound):
            asking.append(threading.Thread(target=ask, args=(workspace, folder, names), daemon=True, name="joyfillia-copies"))
    for one in asking:
        one.start()
    deadline = time.monotonic() + COPIES_WITHIN
    for one in asking:
        one.join(max(deadline - time.monotonic(), 0))
    if any(one.is_alive() for one in asking):
        log.warning("Library: git did not say in time which copies are real: those it did not are not trusted")
    return dict(found)


def _names(workspace: int, folder: str, sound: Callable[[Path], bool]) -> list[str]:
    """The names of the folders where copies stand whose skills are as recorded."""
    place = Path(folder) / COPIES
    try:
        if system.is_link(place) or not place.is_dir():
            return []
        return [one.name for one in place.iterdir() if not system.is_link(one) and sound(one)]
    except Exception as error:
        log.warning("Library: the copies of Workspace %d could not be read (%s): none is trusted", workspace, type(error).__name__)
        return []


# ── writing the lists ────────────────────────────────────────────────────────


def write(root: Path, wanted: dict[str, list[str]], places: list[tuple[str, str]]) -> attach.TrustReport:
    """Make each Agent's list what is `wanted`. `places`: the name and the folder of every Workspace: one put on a list
    by anything but the Library comes off (brief 196). The caller holds `trust_lock`."""
    report = attach.write_library_trust(root, wanted)
    taken = attach.take_off_held(root, wanted, lambda entry: held_by(entry, places) is not None)
    report.failed += [one for one in taken.failed if one not in report.failed]
    report.changed += [agent for agent in taken.changed if agent not in report.changed]
    report.taken = taken.taken
    return report


def held_by(entry: object, places: list[tuple[str, str]]) -> str | None:
    """The name of the Workspace whose folder a trust entry is, or is in, read as the engine reads it (`~` and
    variables filled, links followed); "" for an entry that cannot be read that way (not a whole path, a NUL),
    which the engine resolves from wherever it runs. None for an entry outside every Workspace."""
    if not isinstance(entry, str) or not entry.strip() or "\x00" in entry:
        return ""
    filled = os.path.expanduser(os.path.expandvars(entry.strip()))
    if not os.path.isabs(filled):
        return ""
    try:
        real = os.path.realpath(filled)
    except (OSError, ValueError):
        return ""
    for name, folder in places:
        if folder_rule.inside(real, folder):
            return name
    return None


def tell_owner(store: BrainStore, taken: dict[str, list[str]], places: list[tuple[str, str]]) -> None:
    """Once for each entry taken off, in the Inbox (the ledger, review 202): an entry comes off once, so it is
    told once. A note that cannot be written is logged; the entry stays off."""
    from .inbox import Inbox

    for agent, entries in taken.items():
        for entry in entries:  # named by the Workspace, never by its path (review 191, note 11)
            name = held_by(entry, places)
            log.warning("Library: %s was on %s's trusted skills folders, put there by something other than the "
                        "Library; taken off", f'a folder of the Workspace "{name}"' if name else "an entry that "
                        "is not a whole path", agent)
            line = TAKEN.format(workspace=name, agent=agent) if name else TAKEN_UNREAD.format(agent=agent)
            try:
                Inbox(store).add_note("skills", line, agent=agent)
            except Exception as error:
                log.warning("Library: the Owner could not be told in the Inbox: %s", type(error).__name__)
