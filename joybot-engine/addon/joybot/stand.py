"""Where the engine's process stands (brief 223).

The engine starts its gateway in a folder of its own choosing: the install folder, or the data folder when a
service starts it. A tool that takes a relative path reads it from there, so a name like `joybot-low-off` landed on
Joyfillia's own files. At the add-on's start the gateway moves into a new empty folder in the user's temp folder,
closed to writing, so a relative path of any tool, known or not, lands on nothing. The data folder is still told to
the engine by its own setting (`HERMES_HOME`); nothing here changes it.

Only the gateway moves (`gateway run` on its command line): every other engine process was started in a folder the
engine chose for it on purpose (a Task's workspace, a Loop's work folder, a person's own folder).
"""

from __future__ import annotations

import atexit
import itertools
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Callable, Iterable

from . import system

PREFIX = "joyfillia-stand-"
_NAME = re.compile(r"joyfillia-stand-(\d+)-[A-Za-z0-9_]+\Z")
_MOVED: list[Path] = []  # the folder this process moved into, once


class StandRefused(Exception):
    """The temp folder lies inside the data folder or the install: standing there would put Joyfillia's files back
    within reach of a relative path. The gateway stays where it is."""


class StandOpen(Exception):
    """The gateway moved, but its new folder could not be closed to writing."""


def is_gateway(argv: Iterable[str]) -> bool:
    words = list(argv)
    return any(word == "gateway" and after == "run" for word, after in itertools.pairwise(words))


def _within(path: Path, folder: Path) -> bool:
    return path == folder or folder in path.parents


def _alive(pid: int) -> bool:
    if system.is_windows():
        return False  # Windows holds a process's folder open, so `rmdir` of a live one fails by itself
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True  # it exists, under another user
    return True


def sweep(temp: Path) -> list[Path]:
    """Remove the folders crashed gateways left in `temp`: by their name and their place only, never by a path read
    from a file; only an empty one, only one of this user's, and never a live gateway's. Never reused."""
    removed = []
    try:
        entries = list(os.scandir(temp))
    except OSError:
        return removed
    for entry in entries:
        found = _NAME.match(entry.name)
        if not found or int(found.group(1)) == os.getpid():
            continue
        try:
            if not entry.is_dir(follow_symlinks=False):
                continue
            if not system.is_windows() and entry.stat(follow_symlinks=False).st_uid != os.getuid():
                continue
            if _alive(int(found.group(1))):
                continue
            os.rmdir(entry.path)  # removes only an empty folder
            removed.append(Path(entry.path))
        except OSError:
            continue
    return removed


def _close(folder: Path) -> None:
    """Closed to writing for the user himself: on POSIX by its mode; on Windows by a deny entry for the user on
    adding a file or a folder. Removing the empty folder later needs neither."""
    if system.is_windows():
        from . import low

        sid = low._user_sid()
        if not sid or not low._icacls(str(folder), "/deny", f"*{sid}:(WD,AD)"):
            raise StandOpen("the deny entry could not be set")
    else:
        os.chmod(folder, 0o500)


def _clean_path(launch: Path, data_folder: Path, install: Path) -> None:
    """Take the folder the process stood in off the front of the module path, where `python -m` put it, when that is
    the data folder or the install. The install stays when it is the engine's only way to import itself."""
    if not sys.path or not sys.path[0]:
        return
    try:
        front = Path(sys.path[0]).resolve()
    except OSError:
        return
    if front != launch or not (front == data_folder or front == install):
        return
    if front == install:
        others = []
        for entry in sys.path[1:]:
            try:
                others.append(Path(entry or ".").resolve())
            except OSError:
                continue
        if install not in others:
            return  # the engine's own package path
    del sys.path[0]


def _leave(folder: Path) -> None:
    try:
        if system.is_windows():
            os.chdir(folder.parent)  # Windows cannot remove the folder a process stands in
        os.rmdir(folder)
    except OSError:
        pass  # the next gateway's sweep removes it


def stand_aside(*, data_folder: str | Path, install: str | Path, argv: Iterable[str] | None = None,
                temp: str | Path | None = None, note: Callable[[BaseException], None] = lambda error: None,
                at_exit: Callable[[Callable[[], None]], object] | None = None) -> Path | None:
    """Move the gateway into a new empty folder closed to writing. None when this process is not the gateway.
    Raises when it could not move (it then stands where it stood); `note` hears a partial failure."""
    if not is_gateway(sys.argv if argv is None else argv):
        return None
    if _MOVED:
        return _MOVED[0]  # once per process: `register` runs again for each Agent's memory
    data, engine = Path(data_folder).resolve(), Path(install).resolve()
    launch = Path.cwd().resolve()
    base = Path(temp if temp is not None else tempfile.gettempdir()).resolve()
    if _within(base, data) or _within(base, engine):
        raise StandRefused("the temp folder lies inside the data folder or the install")
    sweep(base)
    folder = Path(tempfile.mkdtemp(prefix=f"{PREFIX}{os.getpid()}-", dir=base)).resolve()
    try:
        _close(folder)
    except Exception as error:
        note(error)
    os.chdir(folder)
    _MOVED[:] = [folder]
    _clean_path(launch, data, engine)
    (at_exit or atexit.register)(lambda: _leave(folder))
    return folder
