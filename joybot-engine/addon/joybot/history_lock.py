"""The lock a stopped git leaves in a folder's history (`index.lock`): whether anybody still holds it, and its removal
when nobody does (brief 384). Left there, it refuses every later save for ever.

A program that changes a history holds this file for as long as it works, sometimes with the file closed: a commit that
waits for its editor. So its age alone says nothing, nor whether it is open. Only a git that started before the lock was
last written, and is at work in this very history, can hold it. Nobody does when all of these are so, and what cannot be
told counts as held:

1. it is a plain file, and nothing touched it for `UNTOUCHED` seconds (a program that locks without a git of its own does
   so for a blink);
2. no such git is running;
3. no program has it open: Windows refuses to move a file in use (on other systems only 1 covers this);
4. the folder is on this computer's own disk: on a share the holder may be on another computer. Only Windows' shares are
   known here.

`history._run` is the one caller: a change it was asked for met the lock, and git refused before it changed anything. A
look never comes here. Nothing in this file starts a program. Each removal leaves a line in the log: which Workspace, and
how old the lock was. Of another program only one named git is asked anything; of its settings, only the three that name a
history, and nothing of them is kept, logged or shown.

Not seen: a git inside Windows' own Linux. The locks beside the branches (`HEAD.lock`) are not looked at.
"""

from __future__ import annotations

import logging
import os
import re
import secrets
import stat
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from . import paths, system
from .folder import _network as elsewhere  # whether a path is on another computer, as Windows spells and maps it

logger = logging.getLogger("joyfillia.history_lock")

FREED, GONE, RECENT, HELD = "freed", "gone", "recent", "held"
UNTOUCHED = 30
"""Seconds a lock lies untouched before it is looked at any further."""
_TOGETHER = 2
"""Seconds between what the disk and the list of programs may say of the same moment."""
_GIT = re.compile(r"git(-(?!bash|cmd|gui|credential).*)?(\.exe)?", re.IGNORECASE)
_ONLY_READ = {"cat-file", "fsmonitor--daemon", "credential-cache--daemon"}
"""The commands of git that other programs keep running in a folder for hours, and that never take this lock."""
_NAMES_A_PLACE = {"-C", "--git-dir", "--work-tree"}
_WITH_A_VALUE = {*_NAMES_A_PLACE, "-c", "--namespace", "--super-prefix", "--config-env", "--attr-source"}
_NAMES_A_HISTORY = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")


def _now() -> float:
    return time.time()


def running_programs() -> Iterable[Any]:
    """The programs running on this computer, as psutil gives them."""
    import psutil

    return psutil.process_iter(["name"])


def free(lock: Path, programs: Callable[[], Iterable[Any]] = running_programs) -> str:
    """Remove the lock when nobody holds it (`FREED`). `GONE`: it was not there any more. `RECENT`: touched a moment ago.
    `HELD`: somebody holds it, or it cannot be told; it stays as it is."""
    try:
        seen = os.lstat(lock)
        if not stat.S_ISREG(seen.st_mode):
            return HELD
        if _now() - seen.st_mtime < UNTOUCHED:
            return RECENT
        if elsewhere(str(lock)) or _somebody(lock, seen.st_mtime, programs) or not _same(os.lstat(lock), seen):
            return HELD
        taken = _take(lock, seen)
    except FileNotFoundError:
        return GONE
    except Exception:  # whatever it was, whose the lock is cannot be told: it stays, and the person reads so
        return HELD
    if taken == FREED:
        logger.warning("a lock nobody held was removed: Workspace %s, %d seconds old", _workspace(_home(lock)),
                       _now() - seen.st_mtime)
    return taken


def _home(lock: Path) -> Path:
    """The folder whose history the lock is in, for a copy's lock too. Raised when it is in none."""
    return next(place.parent for place in lock.parents if place.name == ".git")


def _workspace(home: Path) -> str:
    """The number of the Workspace whose folder this is, for the log alone: never its name or its path."""
    try:
        from hermes_constants import get_hermes_home

        from .attach import ADDON_NAME, brain_root
        from .in_time import short_store

        store = short_store(brain_root(get_hermes_home()) / ADDON_NAME)
        try:
            found = [one.id for one in store.workspaces() if one.folder and os.path.isdir(one.folder)
                     and os.path.samefile(one.folder, home)]
        finally:
            store.close()
    except Exception:  # no store, or one that is busy: the lock is gone all the same, and the line says as much as it can
        return "not known"
    return str(found[0]) if found else "not known"


def _take(lock: Path, seen: os.stat_result) -> str:
    """Move the lock aside, look once more that it is the one that was looked at, and delete it: else put it back."""
    aside = lock.with_name(f"{lock.name}.left-{secrets.token_hex(4)}")
    os.rename(lock, aside)
    if _same(os.lstat(aside), seen):
        os.unlink(aside)
        return FREED
    if system.is_windows():
        os.rename(aside, lock)  # Windows refuses when a new one stands there already
    else:
        os.link(aside, lock)
        os.unlink(aside)
    return HELD


def _same(one: os.stat_result, other: os.stat_result) -> bool:
    return (one.st_dev, one.st_ino, one.st_size, one.st_mtime_ns) == (other.st_dev, other.st_ino, other.st_size, other.st_mtime_ns)


def _somebody(lock: Path, written: float, programs: Callable[[], Iterable[Any]]) -> bool:
    """Whether a git that started before the lock was written is at work in the folder the lock belongs to, or in any of
    its copies. Raised when the programs cannot be read at all."""
    import psutil

    home = _home(lock)  # none: raised, so it counts as held
    for program in programs():
        if not _GIT.fullmatch(program.info.get("name") or ""):
            continue
        try:
            if program.create_time() <= written + _TOGETHER and _at_work_in(str(home), program):
                return True
        except psutil.NoSuchProcess:
            continue  # it ended while it was looked at
        except (psutil.Error, OSError):
            return True
    return False


def _at_work_in(home: str, program: Any) -> bool:
    """Whether a running git stands in the folder, or names it in its words or its settings."""
    places, command = _words(program.cmdline())
    if command in _ONLY_READ:
        return False
    standing, settings = program.cwd(), program.environ()
    places += [settings[name] for name in _NAMES_A_HISTORY if settings.get(name)]
    return any(paths.where(place, home, base=standing).reaches() for place in [standing, *places])  # untold: it reaches


def _words(words: list[str]) -> tuple[list[str], str]:
    """The places git was given before the name of its command, and that name."""
    found, at = [], 1
    while at < len(words) and words[at].startswith("-"):
        option, given, value = words[at].partition("=")
        if not given and option in _WITH_A_VALUE and at + 1 < len(words):
            at += 1
            value = words[at]
        if option in _NAMES_A_PLACE and value:
            found.append(value)
        at += 1
    return found, words[at] if at < len(words) else ""
