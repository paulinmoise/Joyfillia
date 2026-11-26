"""Where the engine's process stands (brief 223).

The engine starts its gateway in a folder of its own choosing: the install folder, or the data folder when a
service starts it. A tool that takes a relative path reads it from there, so a name like `joybot-low-off` landed on
Joyfillia's own files. At the gateway's start the gateway moves into a new empty folder in the user's temp folder,
closed to writing, so a relative path of any tool, known or not, lands on nothing. The data folder is still told to
the engine by its own setting (`HERMES_HOME`); nothing here changes it.

Two roads call `start`: the small piece `stand_start/` (installed as `plugins/joybot_stand`), which the engine loads
with its general plugins as the gateway starts; and the add-on's own `register`, at the first message, Loop or
Memory call, as a second chance. The move happens once per process, whichever comes first.

Only the gateway moves (`gateway run` on its command line): every other engine process was started in a folder the
engine chose for it on purpose (a Task's workspace, a Loop's work folder, a person's own folder).
"""

from __future__ import annotations

import atexit
import itertools
import json
import os
import re
import site
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable, Iterable

from . import system

PREFIX = "joyfillia-stand-"
_NAME = re.compile(r"joyfillia-stand-(\d+)-[A-Za-z0-9_]+\Z")
_MOVED: list[Path] = []  # the folder this process moved into, once
RECORD = "stand-problem.json"
"""In the add-on's folder of the data folder: the last failed move, kept until a move succeeds. The problems file
shows only its last line, so a later problem of another kind would hide this one there."""
_EVERYONE = "*S-1-1-0"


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


def _resolved(path: str | Path) -> Path | None:
    try:
        return Path(path).resolve()
    except (OSError, ValueError, RuntimeError):
        return None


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


def _remove_empty(path: str) -> None:
    os.rmdir(path)  # removes only an empty folder


def sweep(temp: Path) -> list[Path]:
    """Remove the folders crashed gateways left in `temp`: by their name and their place only, never by a path read
    from a file; only an empty one, only one of this user's, never a live gateway's, and never a link or a junction
    (nor anything it leads to). Never reused."""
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
            if system.is_link(entry.path) or not entry.is_dir(follow_symlinks=False):
                continue
            if not system.is_windows() and entry.stat(follow_symlinks=False).st_uid != os.getuid():
                continue
            if _alive(int(found.group(1))):
                continue
            _remove_empty(entry.path)
            removed.append(Path(entry.path))
        except OSError:
            continue
    return removed


def close(folder: Path) -> None:
    """Closed to writing: on POSIX by its mode (the user himself included); on Windows by a deny entry for everyone
    on adding a file or a folder. Removing the empty folder later needs neither."""
    if system.is_windows():
        if not system.icacls(str(folder), "/deny", f"{_EVERYONE}:(WD,AD)"):
            raise StandOpen("the deny entry could not be set")
    else:
        os.chmod(folder, 0o500)


def _roads(install: Path) -> list[Path]:
    """The engine's own package road: its install, the Python it runs on, that Python's site folders and its venv."""
    places: list[str | Path] = [install, sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix]
    try:
        places += site.getsitepackages()
    except Exception:
        pass
    if os.environ.get("VIRTUAL_ENV"):
        places.append(os.environ["VIRTUAL_ENV"])
    return [road for road in (_resolved(place) for place in places if place) if road is not None]


def clean_path(launch: Path, data_folder: Path, install: Path) -> None:
    """Take off the module path, wherever they stand: the empty entry (the current folder, whatever it is), the
    folder the process stood in, and any entry in the data folder. Never the engine's own package road (`_roads`),
    which lies inside the data folder on an installed app (`<data folder>/hermes-agent`)."""
    roads = _roads(install)
    kept = []
    for entry in sys.path:
        if not entry:
            continue
        where = _resolved(entry)
        if where is not None and not any(_within(where, road) for road in roads) and (
                where == launch or _within(where, data_folder)):
            continue
        kept.append(entry)
    sys.path[:] = kept


def _leave(folder: Path) -> None:
    try:
        if system.is_windows():
            os.chdir(folder.parent)  # Windows cannot remove the folder a process stands in
        os.rmdir(folder)
    except OSError:
        pass  # the next gateway's sweep removes it


def _standing(base: Path) -> Path | None:
    """The stand folder this process already stands in: made by another copy of this file, loaded by the other
    road (the piece at the start, the add-on later)."""
    try:
        here = _resolved(os.getcwd())
    except OSError:
        return None
    if here is not None and here.parent == base and here.name.startswith(f"{PREFIX}{os.getpid()}-"):
        return here
    return None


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
    base = Path(temp if temp is not None else tempfile.gettempdir()).resolve()
    if (already := _standing(base)) is not None:
        _MOVED[:] = [already]
        return already
    launch = Path.cwd().resolve()
    if _within(base, data) or _within(base, engine):
        raise StandRefused("the temp folder lies inside the data folder or the install")
    sweep(base)
    folder = Path(tempfile.mkdtemp(prefix=f"{PREFIX}{os.getpid()}-", dir=base)).resolve()
    try:
        close(folder)
    except Exception as error:
        note(error)
    os.chdir(folder)
    _MOVED[:] = [folder]
    clean_path(launch, data, engine)
    (at_exit or atexit.register)(lambda: _leave(folder))
    return folder


def _write_record(addon_folder: Path, error: BaseException | str | None, moved_by: str = "none") -> None:
    """`error` None removes the record; else it holds the kind of failure and which road moved the gateway in the end
    ("start piece", "add-on" or "none")."""
    record = addon_folder / RECORD
    try:
        if error is None:
            record.unlink(missing_ok=True)
        else:
            addon_folder.mkdir(parents=True, exist_ok=True)
            kind = error if isinstance(error, str) else type(error).__name__
            record.write_text(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "error": kind,
                                          "moved_by": moved_by}), encoding="utf-8")
    except OSError:
        pass  # nowhere left to note it; the gateway still starts


PIECE_DID_NOT_MOVE = "StartPieceDidNotMove"
"""The record's kind when the add-on's own load finds the gateway unmoved: the start piece did not load, or failed."""


def _unmoved(argv: Iterable[str] | None, temp: str | Path | None) -> bool:
    if not is_gateway(sys.argv if argv is None else argv) or _MOVED:
        return False
    try:
        base = Path(temp if temp is not None else tempfile.gettempdir()).resolve()
    except OSError:
        return True
    return _standing(base) is None


def start(argv: Iterable[str] | None = None, temp: str | Path | None = None, road: str = "start") -> Path | None:
    """What both roads call: `road` "start" (the piece, as the gateway starts) or "second" (the add-on's own load).
    Never raises. A failure is a line in the add-on's problems file (`store.note_problem`, operation `stand`) and
    `stand-problem.json` beside it, which no other problem overwrites. Only a good move by the start piece removes it.
    The add-on's own load notes once, there, that it found the gateway unmoved, and which road moved it in the end."""
    addon_folder: Path | None = None
    failed: list[BaseException] = []
    second_finds_it_unmoved = road == "second" and _unmoved(argv, temp)

    def noted(error: BaseException) -> None:
        failed.append(error)
        if addon_folder is None:
            return
        _write_record(addon_folder, error)
        try:
            from .store import note_problem

            note_problem(addon_folder, agent="", operation="stand", error=error)
        except Exception:
            pass

    moved = None
    try:
        from hermes_cli._startup_fast import project_root_str
        from hermes_constants import get_hermes_home

        from .attach import ADDON_NAME, brain_root

        data_folder = brain_root(get_hermes_home())
        addon_folder = data_folder / ADDON_NAME
        moved = stand_aside(data_folder=data_folder, install=project_root_str(), argv=argv, temp=temp, note=noted)
    except Exception as error:
        noted(error)
    if addon_folder is None:
        return moved
    if second_finds_it_unmoved:
        _write_record(addon_folder, failed[-1] if failed and moved is None else PIECE_DID_NOT_MOVE,
                      moved_by="add-on" if moved is not None else "none")
    elif road == "start" and moved is not None and not failed:
        _write_record(addon_folder, None)  # a good move as the gateway starts: the last failure is over
    return moved
