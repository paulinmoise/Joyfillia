"""The frozen copy of today's path helpers (brief 237a, plan: brief 237, part 4). NEVER EDITED.

Copied word for word from `main` at wave 24 (add-on `VERSION` 150, commit 1ae6f18a9e), each block with the file and
lines it came from. Later slices move each helper onto `paths.where`; this copy stays as it is, so that
`test_paths_old_and_new.py` always compares the new answer with the answer of the day the work began. A fix to a
helper is made in the add-on, never here: here it would change what "before" means.

Each helper's code runs in a module of its own name (`folder`, `handed`, `vault`, ...), so its body reads exactly as in
the add-on; the few names a block reads from elsewhere are given to it below and say where they come from. The
add-on's `system.py` is the live one: it is the seam, not a helper, and it answers only "is this Windows".

`HELPERS` lists each helper as its caller asks it: which folder, what it is given, and whether it is an allow-list
(True: "this may go here") or a deny-list (True: "this is ours: keep out"), read from the caller. What the caller keeps
for itself (an input rule of a door, a name rule) is named in `keeps`; the comparison applies it to the new answer
too, as the caller will (plan, part 3, last paragraph). Its `address` says how the caller's tool reads a `file:` text
(the ruling of 27 November 2026); the new answer is asked the same way. Those marks describe the callers; the copied
blocks are what is never edited.
"""

from __future__ import annotations

import contextvars
import fnmatch
import os
import re
import stat
import sys
import time
import types
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from conftest import part

ALLOW = "allow-list"
DENY = "deny-list"

_PACKAGE = "path_oracle_copies"
_COMMON = {
    "annotations": __import__("__future__").annotations, "contextvars": contextvars, "fnmatch": fnmatch, "os": os,
    "re": re, "stat": stat, "time": time, "Callable": Callable, "Iterator": Iterator, "contextmanager": contextmanager,
    "Path": Path, "Any": Any,
}
if _PACKAGE not in sys.modules:
    _package = types.ModuleType(_PACKAGE)
    _package.__path__ = []
    sys.modules[_PACKAGE] = _package


def _module(name: str, source: str, **given: Any) -> types.ModuleType:
    """One add-on file's copied blocks, run in a module of that name inside the copies' package."""
    module = types.ModuleType(f"{_PACKAGE}.{name}")
    module.__package__ = _PACKAGE
    module.__dict__.update(_COMMON, **given)
    exec(compile("from __future__ import annotations\n" + source, f"path_oracle:{name}", "exec"), module.__dict__)
    sys.modules[module.__name__] = module
    setattr(sys.modules[_PACKAGE], name, module)
    return module


# folder.py:74-92, folder.py:178-213, folder.py:1548-1949
FOLDER = r'''
# ── folder.py:74-92 ────────────────────
# `\\?\C:\…`, `//?/C:/…`, `\\.\C:\…` and `\??\C:\…` reach the same file as `C:\…`; `\\?\UNC\host\…` is
# `\\host\…` (brief 228, send-back 2: `\??\`, the system's own prefix, passed on as written).
_LONG_PATH = re.compile(r"^(?:[\\/]{2}[?.]|[\\/]\?\?)[\\/](UNC[\\/])?", re.IGNORECASE)


def _spelled(path: str) -> str:
    """One spelling to compare with, the way the computer compares paths."""
    long_path = _LONG_PATH.match(path)
    if long_path:
        path = ("\\\\" if long_path.group(1) else "") + path[long_path.end():]
    return os.path.normcase(os.path.normpath(path))


def inside(path: str, folder: str) -> bool:
    """Whether `path` is the folder or anywhere in it. Both are whole paths."""
    inner, outer = _spelled(path), _spelled(folder)
    if inner == outer:
        return True
    return inner.startswith(outer.rstrip("\\/") + os.sep)

# ── folder.py:178-213 ────────────────────
_MOST_PATH = 32768


def long_form(path: str) -> str:
    """`path` with Windows's 8.3 short names written long (`KIGALI~1\\AGENTS~1` is `Kigali Cakes\\.agents`):
    the long form of the longest part of it that exists, then the rest as written. Links are not
    followed. Elsewhere, or when no part of it can be read, the path itself."""
    if os.name != "nt" or "~" not in path or "\x00" in path:
        return path
    import ctypes

    head, rest = os.path.normpath(path), []
    while True:
        try:
            there = os.path.lexists(head)
        except (OSError, ValueError):
            return path
        if there:
            buffer = ctypes.create_unicode_buffer(_MOST_PATH)
            got = ctypes.windll.kernel32.GetLongPathNameW(head, buffer, _MOST_PATH)
            if not got or got >= _MOST_PATH:
                return path
            return os.path.join(buffer.value, *reversed(rest))
        parent, name = os.path.split(head)
        if not name or parent == head:
            return path
        rest.append(name)
        head = parent


def _below(path: str, folder: str) -> list[str]:
    """The parts of `path` below `folder`, either slash a separator. [] for the folder itself or a path outside it."""
    if not inside(path, folder):
        return []
    return [part for part in re.split(r"[\\/]", _spelled(path)[len(_spelled(folder).rstrip("\\/")):]) if part]


# ── folder.py:1548-1949 ────────────────────
_LOOKED: contextvars.ContextVar[dict[str, str] | None] = contextvars.ContextVar("joyfillia_looked", default=None)
"""Where paths led, while one rule reads one call (`_one_look`); None outside it."""
_UNTIL: contextvars.ContextVar[list[float] | None] = contextvars.ContextVar("joyfillia_walk_until", default=None)
"""When the walks of the call being read must stop (`WALK_LIMIT`), set at the first walk; None outside a call."""


def _real(path: str) -> str:
    """Where a path leads once links are followed. The path itself when that cannot be told, and, with no
    lookup, for a place on another computer or behind a link to one (brief 173). While one rule reads one
    call, a path is asked once (`_one_look`)."""
    looked = _LOOKED.get()
    if looked is not None and path in looked:
        return looked[path]
    try:
        real = path if _network(path) or _network_link_on_the_way(path) else os.path.realpath(path)
    except (OSError, ValueError):
        real = path
    if looked is not None:
        looked[path] = real
    return real


@contextmanager
def _one_look() -> Iterator[None]:
    """Each path asked once while one call is read: on Windows asking where a path leads opens it, about 0.2 ms
    each, and a long command names the same places and the data folder thousands of times (brief 129). Never kept
    from one call to the next: a link made between two steps is seen."""
    token = _LOOKED.set({}) if _LOOKED.get() is None else None
    until = _UNTIL.set([]) if _UNTIL.get() is None else None
    try:
        yield
    finally:
        if token is not None:
            _LOOKED.reset(token)
        if until is not None:
            _UNTIL.reset(until)


# ── where a place a call changes really leads (brief 173) ─────────────────────
# A path is judged by where it leads, not as it is written: a junction, a link, a `subst` drive or a short
# name inside the folder can lead out of it. What cannot be told asks; nothing here lets a call through on
# an error. Only what the call names is read: what a program does once started is not (the module's limit).

WALK_LIMIT = 1.0
"""Seconds the walks of one call may take to look for a link below a folder, or the entries a pattern takes; past
it the folder is too large to check, and it asks with its own words (review 180, round 2: a count asked for
every project with a package folder). Folder entries only, never a file's contents; a link is never walked into.
Measured idle on Windows 11: 200 000 entries in about 0.4 s (brief 173's Report)."""
READING_LIMIT = 2.0
"""Seconds all the reading of one call may take, lookups included; past it, it asks. Well under the engine's 30
seconds, past which a hook is blocked and the guard with it for a minute."""
_clock = time.monotonic
_CLOCK_EVERY = 1024  # entries a walk lists between two looks at the clock
# Names that cannot be on a disk (`<`, `|` on Windows): no link can be there, so the part above is asked instead.
_NO_SUCH_NAME = frozenset({87, 123, 161, 267})
_PATTERN = frozenset("*?[")
_DOTDOT = re.compile(r"(?:^|[\\/])\.\.(?=[\\/]|$)")
# A part the shell rewrites before the program sees it: a variable, braces, a sub-command, cmd's `^` and `!X!`,
# PowerShell's backtick, bash's backslash and `~-`, `~name`, a class `fnmatch` does not read (`[^x]`, `[[:alpha:]]`).
_REWRITTEN = re.compile(r"[$%`{}()\\^!]|\[:|^~")
_MOST_HOPS = 40  # links followed one after another before it is taken as a loop
_DRIVE_REMOTE = 4  # GetDriveTypeW: a letter mapped to a share


class _TooLarge(Exception):
    """A walk ran past `WALK_LIMIT`: the folder it was in is too large to check for links."""

    def __init__(self, path: str) -> None:
        super().__init__(path)
        self.path = path


def _final(path: str) -> str:
    """Where `path` leads, every link on the way followed; raises when any part of it is missing or cannot be
    opened. On Windows the open handle's own path (GetFinalPathNameByHandleW), short names written long."""
    return os.path.realpath(path, strict=True)


def _listing(path: str):
    return os.scandir(path)


def _missing(error: BaseException) -> bool:
    return isinstance(error, (FileNotFoundError, NotADirectoryError)) or getattr(error, "winerror", None) in _NO_SUCH_NAME


def _junction_stat(found: os.stat_result) -> bool:
    """Whether what `lstat` or a listing gave is a junction, from its own attributes: the same answer on every
    Python (`os.path.isjunction` is 3.12 on). No call to the disk."""
    reparse = getattr(found, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    return bool(reparse) and getattr(found, "st_reparse_tag", 0) == stat.IO_REPARSE_TAG_MOUNT_POINT


def is_junction(path: str) -> bool:
    try:
        return _junction_stat(os.lstat(path))
    except (OSError, ValueError):
        return False


def _remote_drive(drive: str) -> bool:
    """Whether a drive letter (`Q:`) is mapped to a share on another computer. Asks Windows how the letter is
    mapped, which does not reach the share."""
    if os.name != "nt":
        return False
    import ctypes

    return ctypes.windll.kernel32.GetDriveTypeW(drive[:2] + "\\") == _DRIVE_REMOTE


def _network(path: str) -> bool:
    """Whether `path` is written as a place on another computer: `\\\\host\\share`, `//host/share`,
    `\\\\?\\UNC\\host\\share`, or on a drive letter mapped to a share. Windows's spellings only; read, never looked up."""
    if os.name != "nt" or not path:
        return False
    spelled = path.replace("/", "\\")
    if spelled.startswith("\\\\"):
        if spelled[2:4] in ("?\\", ".\\"):
            rest = spelled[4:]
            return rest[:4].upper() == "UNC\\" or (rest[1:2] == ":" and _remote_drive(rest[:2]))
        return True
    return spelled[1:2] == ":" and spelled[:1].isalpha() and _remote_drive(spelled[:2])


def _network_link_on_the_way(path: str) -> str | None:
    """The first part of `path` that is a link or junction whose target is written as a place on another
    computer, read with `readlink`, which stays on this disk; None when there is none. Each part looked at once
    per call: one `lstat`, and `readlink` for a link only."""
    if os.name != "nt":
        return None
    looked = _LOOKED.get()
    drive, rest = os.path.splitdrive(path)
    here = drive + os.sep if drive else ""
    for part in (part for part in re.split(r"[\\/]+", rest) if part):
        here = os.path.join(here, part) if here else part
        key = "\x00net\x00" + here
        if looked is not None and key in looked:
            target = looked[key]
        else:
            try:
                found = os.lstat(here)
            except (OSError, ValueError):
                return None  # missing from here on: nothing below can be a link
            target = ""
            if stat.S_ISLNK(found.st_mode) or _junction_stat(found):
                try:
                    target = os.readlink(here)
                except (OSError, ValueError):
                    target = ""
            if looked is not None:
                looked[key] = target
        if target and _network(target):
            return here
    return None


def _resolved(path: str, hops: int = 0) -> str:
    """Where `path` leads, as the system takes it: each link followed, a `..` taken from where the part before
    it really leads (never folded as text first), a missing tail kept as written. The same answer on every
    Python: `os.path.ALLOW_MISSING` (3.13 on) is not used. Raises when it cannot be told, and, with no lookup,
    for a link whose target is on another computer (review 180, round 2)."""
    dotdot = _DOTDOT.search(path)
    if dotdot:
        head = path[:dotdot.start()] or os.sep
        if re.fullmatch(r"[A-Za-z]:", head):
            head += os.sep
        above = os.path.dirname(_resolved(head, hops))
        rest = path[dotdot.end():].lstrip("\\/")
        return _resolved(os.path.join(above, rest) if rest else above, hops)
    far = _network_link_on_the_way(path)
    if far is not None:
        raise OSError(f"leads to another computer: {far}")
    try:
        return _final(path)
    except (OSError, ValueError) as error:
        if not _missing(error) or "\x00" in path:
            raise
    if os.path.lexists(path):
        # There, but not to be followed to its end: a link whose target is missing. Followed by hand.
        if hops >= _MOST_HOPS:
            raise OSError(f"too many links: {path}")
        target = os.readlink(path)
        long_path = _LONG_PATH.match(target)
        if long_path:
            target = ("\\\\" if long_path.group(1) else "") + target[long_path.end():]
        return _resolved(os.path.join(os.path.dirname(path), target), hops + 1)
    head, tail = os.path.split(path)
    if not tail or not head or head == path:
        raise FileNotFoundError(path)
    name, colon, stream = tail.partition(":")
    if colon and name:
        # A stream (`elsewhere:s`) is written on the entry its name reaches: through a junction, the folder it
        # leads to (measured, brief 173).
        return _resolved(os.path.join(head, name), hops) + ":" + stream
    return os.path.join(_resolved(head, hops), tail)


def _leads_to(path: str) -> str | None:
    """Where a place a call names really leads (`_resolved`); None when that cannot be told: a link that cannot
    be read, a folder nobody may open, a loop, a NUL, another computer, any error. Asked once while one call is
    read (`_one_look`)."""
    looked = _LOOKED.get()
    key = "\x00" + path  # apart from `_real`'s answers: no path holds a NUL
    if looked is not None and key in looked:
        return looked[key] or None
    try:
        led: str | None = _resolved(path)
    except Exception:
        led = None
    if looked is not None:
        looked[key] = led or ""
    return led


def _is_link(entry: os.DirEntry) -> bool:
    """Whether a listed entry is a link or a junction, from the listing itself (no call to the disk on Windows)."""
    try:
        return entry.is_symlink() or _junction_stat(entry.stat(follow_symlinks=False))
    except OSError:
        return True  # cannot be told: judged where it leads


def _walk_until() -> float:
    """When the walks of this call must stop: `WALK_LIMIT` after the first one began."""
    box = _UNTIL.get()
    if box is None:
        return _clock() + WALK_LIMIT
    if not box:
        box.append(_clock() + WALK_LIMIT)
    return box[0]


def _out_link_in(here: str, folder: str, until: float) -> str | None:
    """The first link or junction directly in `here` that leads outside `folder`; `here` itself when it cannot
    be listed. `_TooLarge` past `until`."""
    try:
        with _listing(here) as entries:
            for entry in entries:
                if _clock() > until:
                    raise _TooLarge(here)
                if _is_link(entry):
                    led = _leads_to(entry.path)
                    if led is None or not inside(led, folder):
                        return led or entry.path
    except _TooLarge:
        raise
    except FileNotFoundError:
        return None
    except Exception:
        return here
    return None


def _rewritten_out(led: str, folder: str, until: float) -> str | None:
    """When the first part of `led` that is missing is one the shell rewrites (`$X`, `{a,b}`, `[^x]`), the hold
    cannot tell which name it becomes: if a link leading out is in the folder where it stops, it cannot be told
    (review 180, finding 4). The link, as the Owner is shown it; None else."""
    here = folder
    for part in _below(led, folder):
        following = os.path.join(here, part)
        if os.path.lexists(following):
            here = following
            continue
        return _out_link_in(here, folder, until) if _REWRITTEN.search(part) else None
    return None


def _more_names(path: str) -> bool:
    """Whether `path` is a file with another name too (a hard link), which a write in place changes as well.
    One lookup. A file that is there but cannot be looked at is taken as one."""
    try:
        found = os.stat(path)
    except FileNotFoundError:
        return False
    except Exception:
        return os.path.lexists(path)
    return stat.S_ISREG(found.st_mode) and found.st_nlink > 1


def _beyond(path: str, folder: str, *, tree: bool = False, pattern: bool = False, in_place: bool = False,
            git: bool = False) -> tuple[str, str] | None:
    """Where a place a call changes leads outside `folder`, as the Owner is shown it, with why it is held ('',
    "shared" or "too large", `Outside.why`); None when it stays in. `pattern`: written with a pattern, so each
    entry it takes is judged. `tree`: written or deleted whole, so a link anywhere below it is judged too (`git`:
    its own `.git` is not walked). `in_place`: written in place, so a file with a second name asks. A place on
    another computer asks with no lookup, unless the folder is there too. What cannot be told is outside."""
    if _network(path) and not (inside(path, folder) and _network(folder)):
        return path, ""
    led = _leads_to(path)
    if led is None:
        return path, ""
    if not inside(led, folder):
        return (path if not inside(path, folder) else led), ""  # as written when that is outside already, as before
    try:
        return _beyond_inside(path, led, folder, tree=tree, pattern=pattern, in_place=in_place, git=git)
    except _TooLarge as large:
        return large.path, "too large"


def _beyond_inside(path: str, led: str, folder: str, *, tree: bool, pattern: bool, in_place: bool,
                   git: bool) -> tuple[str, str] | None:
    """`_beyond` for a place that itself leads inside the folder: what a pattern takes, a second name, a tree."""
    until = _walk_until()
    rewritten = _rewritten_out(led, folder, until)
    if rewritten is not None:
        return rewritten, ""
    reached = [(led, False)]
    if pattern and any(mark in part for part in _below(led, folder) for mark in _PATTERN):
        found = _taken(folder, _below(led, folder), until)
        if found is None:
            return path, ""
        reached = found or [(led, False)]
    for place, linked in reached:
        if linked:
            place = _leads_to(place) or ""
            if not place or not inside(place, folder):
                return (place or path), ""
        if in_place and _more_names(place):
            return place, "shared"
        if tree:
            below = _link_below(place, folder, until, skip=(".git",) if git else ())
            if below is not None:
                return below, ""
    return None


def _taken(folder: str, parts: list[str], until: float) -> list[tuple[str, bool]] | None:
    """Every entry a path written with a pattern takes, part by part from `folder`, each marked True when the
    way to it passes a link. Bash leaves hidden names out of `*`; this takes them too. None when a folder cannot
    be listed; `_TooLarge` past `until`."""
    current = [(folder, False)]
    patterned = False
    for part in parts:
        following: list[tuple[str, bool]] = []
        if any(mark in part for mark in _PATTERN):
            patterned = True
            for here, linked in current:
                try:
                    with _listing(here) as entries:
                        for entry in entries:
                            if _clock() > until:
                                raise _TooLarge(os.path.join(folder, *parts))
                            if fnmatch.fnmatch(entry.name, part):
                                following.append((entry.path, linked or _is_link(entry)))
                except _TooLarge:
                    raise
                except (FileNotFoundError, NotADirectoryError):
                    continue  # nothing there to take
                except Exception:
                    return None
        else:
            for here, linked in current:
                place = os.path.join(here, part)
                try:
                    link = patterned and (os.path.islink(place) or is_junction(place))
                except Exception:
                    link = True
                following.append((place, linked or link))
        current = following
    return current


def _link_below(path: str, folder: str, until: float, *, skip: tuple[str, ...] = ()) -> str | None:
    """The first link or junction anywhere below `path` that leads outside `folder`, as the Owner is shown it;
    `path` itself when the tree cannot be told (a folder that cannot be listed). None when nothing below leads
    out, or `path` is no folder. Folder entries only; links are judged, never walked into; folders named in `skip`
    (git's own `.git`) are not walked. `_TooLarge` past `until`."""
    try:
        if not os.path.isdir(path) or os.path.islink(path) or is_junction(path):
            return None
    except Exception:
        return path
    waiting = [path]
    counted = 0
    while waiting:
        here = waiting.pop()
        try:
            with _listing(here) as entries:
                for entry in entries:
                    counted += 1
                    if not counted % _CLOCK_EVERY and _clock() > until:  # every so many entries, folders counted too
                        raise _TooLarge(path)
                    # Only a folder can be a junction: the listing's own attributes are read for folders alone.
                    try:
                        folder_here = not entry.is_symlink() and entry.is_dir(follow_symlinks=False)
                        link = not folder_here and entry.is_symlink() or folder_here and _junction_stat(
                            entry.stat(follow_symlinks=False))
                    except OSError:
                        folder_here, link = False, True  # cannot be told: judged where it leads
                    if link:
                        led = _leads_to(entry.path)
                        if led is None or not inside(led, folder):
                            return led or entry.path
                    elif folder_here and entry.name not in skip:
                        waiting.append(entry.path)
        except _TooLarge:
            raise
        except FileNotFoundError:
            continue  # gone since it was listed
        except Exception:
            return here
    return None

'''

# handed.py:947-964, handed.py:1065-1071
HANDED = r'''
# ── handed.py:947-964 ────────────────────
def _bash_drive(word: str) -> str:
    found = re.match(r"^/([A-Za-z])(/.*)?$", word)
    return f"{found.group(1).upper()}:{found.group(2) or '/'}" if found and os.name == "nt" else word


def _whole(word: str, here: str | None) -> str | None:
    word = os.path.expanduser(_bash_drive(word.strip().strip("'\"")))
    if os.path.isabs(word) or re.match(r"^[A-Za-z]:[\\/]", word):
        return os.path.normpath(word)
    return os.path.normpath(os.path.join(here, word)) if here else None


def _on_network(path: str) -> bool:
    """Whether a path is a place on another computer, or reaches one through a link: it is never opened, so the
    guard's own process does not reach out before any card (brief 173's rule, `folder._network`)."""
    from . import folder  # folder reads commands with this module: asked when used, not when loaded

    return folder._network(path) or folder._network_link_on_the_way(path) is not None

# ── handed.py:1065-1071 ────────────────────
def _inside(path: str, here: str) -> bool:
    """Whether a file is inside the folder the work runs in, by where both really are (no link leads it out)."""
    try:
        real, bound = os.path.realpath(path), os.path.realpath(here)
    except (OSError, ValueError):
        return False
    return os.path.normcase(real).startswith(os.path.normcase(bound.rstrip("\\/")) + os.sep)

'''

# history.py:333-346, history.py:1302-1304
HISTORY = r'''
# ── history.py:333-346 ────────────────────
def leads_outside(folder: str, path: str) -> str | None:
    """The part of `path`, inside `folder`, that is a link or junction leading outside the folder, if
    any. Judged by where each part really leads, not by what kind of entry it is: on Windows a
    junction is a folder to most checks."""
    root = os.path.normcase(os.path.realpath(folder))
    parts = [part for part in path.split("/") if part]
    for depth in range(1, len(parts) + 1):
        here = os.path.join(folder, *parts[:depth])
        if not os.path.lexists(here):
            break
        real = os.path.normcase(os.path.realpath(here))
        if real != os.path.normcase(os.path.abspath(here)) and not real.startswith(root + os.sep):
            return "/".join(parts[:depth])
    return None

# ── history.py:1302-1304 ────────────────────
def _within(path: str, folder: str) -> bool:
    path, folder = os.path.normcase(path), os.path.normcase(folder.rstrip("\\/"))
    return path == folder or path.startswith(folder + os.sep)

'''

# history_watch.py:117-129
HISTORY_WATCH = r'''
# ── history_watch.py:117-129 ────────────────────
def _real(path: str) -> str:
    return os.path.normcase(os.path.realpath(path))


def _within(path: str, folder_real: str) -> bool:
    """Whether `path`, links and junctions followed, is the folder or anywhere in it."""
    real = _real(path)
    return real == folder_real or real.startswith(folder_real.rstrip("\\/") + os.sep)


def _plain(path: str) -> bool:
    """Whether `path` is where it says it is: no link or junction on the way."""
    return _real(path) == os.path.normcase(os.path.abspath(path))

'''

# files.py:29-40
FILES = r'''
# ── files.py:29-40 ────────────────────
def _inside(folder: str, path: object) -> Path:
    """The whole path of `path` in `folder`. Refused in words when it is not a path inside it."""
    if not isinstance(path, str) or not path.strip():
        raise ValueError("Say which file.")
    base = Path(folder).resolve()
    named = Path(path.strip())
    if named.is_absolute():
        raise ValueError("Name the file from the Workspace's folder, not from the drive.")
    whole = (base / named).resolve()
    if whole == base or base not in whole.parents:
        raise ValueError("That file is outside the Workspace's folder.")
    return whole

'''

# stand.py:56-64
STAND = r'''
# ── stand.py:56-64 ────────────────────
def _within(path: Path, folder: Path) -> bool:
    return path == folder or folder in path.parents


def _resolved(path: str | Path) -> Path | None:
    try:
        return Path(path).resolve()
    except (OSError, ValueError, RuntimeError):
        return None

'''

# plugin_shelf.py:38-39, plugin_shelf.py:44-44, plugin_shelf.py:63-63, plugin_shelf.py:101-101, plugin_shelf.py:625-639, plugin_shelf.py:1969-2025
PLUGIN_SHELF = r'''
# ── plugin_shelf.py:38-39 ────────────────────
class Refused(ValueError):
    """A plugin, or a step asked of the shelf, that cannot be. The words say why, for the Owner."""

# ── plugin_shelf.py:44-44 ────────────────────
MANIFEST = "plugin.json"

# ── plugin_shelf.py:63-63 ────────────────────
COPIES = "plugins"

# ── plugin_shelf.py:101-101 ────────────────────
_ID = re.compile(r"[a-z0-9][a-z0-9-]{2,39}")

# ── plugin_shelf.py:625-639 ────────────────────
def folder_in(workspace_folder: str | Path, path: Any) -> Path:
    """A plugin's folder named from a Workspace's folder (`plugins/jam-jar`), as a whole path. Refused
    in words when it is not a folder inside it: a door never takes a folder from anywhere else."""
    if not isinstance(path, str) or not path.strip():
        raise Refused("Say which folder holds the plugin.")
    base = Path(workspace_folder).resolve()
    named = Path(path.strip())
    if named.is_absolute() or named.drive:
        raise Refused("Name the plugin's folder from the Workspace's folder, not from the drive.")
    whole = (base / named).resolve()
    if whole == base or base not in whole.parents:
        raise Refused("That folder is outside the Workspace's folder.")
    if not whole.is_dir():
        raise Refused("That folder does not exist.")
    return whole

# ── plugin_shelf.py:1969-2025 ────────────────────
PREVIEW_REFUSED = (
    "That is a plugin's page, and a plugin's page runs only in its box, never in the preview. To see your plugin "
    "work, use plugin_check; the Owner opens an installed plugin from the Plugins button. Nothing was opened."
)


def _preview_targets(store: BrainStore, agent: Any, url: str) -> list[Path]:
    """The files a preview of `url` could show: a `file:` address or a path; a relative one in each Workspace's folder
    the Agent works in. Empty for a web address."""
    from urllib.parse import unquote, urlsplit
    from urllib.request import url2pathname

    target = url.strip().strip("`").strip()
    if "://" in target or target.lower().startswith("file:"):
        parts = urlsplit(target)
        if parts.scheme.lower() != "file":
            return []
        if "%2f" in parts.path.lower() or "%5c" in parts.path.lower():
            raise ValueError("an encoded slash")
        local = url2pathname(parts.path) if system.is_windows() else unquote(parts.path)
        if parts.netloc and parts.netloc.lower() != "localhost":
            local = f"//{parts.netloc}{local}"
        return [Path(local)]
    given = Path(target).expanduser()
    if given.is_absolute():
        return [given]
    workspaces = [w for w in store.workspaces() if agent in (*w.member_ids, *w.reader_ids) and w.folder]
    return [Path(w.folder) / given for w in workspaces]


def _in_a_plugin_folder(real: Path) -> bool:
    for folder in real.parents:
        if folder.parent.name.lower() == COPIES and _ID.fullmatch(folder.name.lower()):
            try:
                if (folder / MANIFEST).is_file():
                    return True
            except OSError:
                return True
    return False


def preview_refusal(store: BrainStore, home: Path, args: Any, *, agent: Any) -> str | None:
    """For the guard: PREVIEW_REFUSED when the Agent's `desktop_preview` would open a page whose real path is in the
    add-on's folder (installed plugins, drafts, staging, the store's packages) or in a `plugins/<id>/` folder holding
    `plugin.json`; a `file:` address it cannot read is refused too. None otherwise."""
    if not isinstance(args, dict) or args.get("action") != "open" or not isinstance(args.get("url"), str):
        return None
    try:
        targets = _preview_targets(store, agent, args["url"])
        add_on = Path(os.path.realpath(home))
        for target in targets:
            real = Path(os.path.realpath(target))
            if real == add_on or add_on in real.parents or _in_a_plugin_folder(real):
                return PREVIEW_REFUSED
    except (OSError, ValueError):
        return PREVIEW_REFUSED
    return None

'''

# own_places.py:346-360, own_places.py:471-491
OWN_PLACES = r'''
# ── own_places.py:346-360 ────────────────────
_LOCAL_SHARE = re.compile(r"^[\\/]{2}(localhost|127\.0\.0\.1|\.|\?)[\\/]([A-Za-z])\$([\\/].*)?$", re.IGNORECASE)


def _clean(part: str) -> str:
    """A part as Windows reaches it: no stream (`x::$DATA`), no trailing dot or space, any case."""
    return part.split(":", 1)[0].rstrip(". ").casefold()


def _parts_below(path: str, top: str) -> list[str] | None:
    inner, outer = folder_rules._spelled(path), folder_rules._spelled(top).rstrip("\\/")
    if inner.rstrip("\\/") == outer:
        return []
    if not inner.startswith(outer + os.sep):
        return None
    return [_clean(part) for part in inner[len(outer) + 1:].split(os.sep) if part]

# ── own_places.py:471-491 ────────────────────
def _bare(path: str) -> str:
    """A folder as `_spelled` writes it, with no slash at its end (a drive keeps its own)."""
    spelled = folder_rules._spelled(path)
    trimmed = spelled.rstrip("\\/")
    return spelled if not trimmed or trimmed.endswith(":") else trimmed


def _forms(path: str) -> set[str]:
    """The ways a whole path may be reached: as written, where its links lead, with short names written long,
    and a share of this computer (`\\\\localhost\\C$\\…`) as the drive."""
    forms = {os.path.normpath(path)}
    share = _LOCAL_SHARE.match(path)
    if share:
        forms.add(os.path.normpath(f"{share.group(2)}:{share.group(3) or os.sep}"))
    for turn in (folder_rules._real, folder_rules.long_form):
        for one in forms.copy():
            try:
                forms.add(os.path.normpath(turn(one)))
            except Exception:
                continue
    return forms

'''

# own_places.py:669-671
PLACES_INSIDE = r'''
# ── own_places.py:669-671 ────────────────────
    def inside(self, path: str) -> bool:
        """Whether `path` is D or in it, as any of its spellings."""
        return any(_parts_below(form, top) is not None for form in _forms(path) for top in self.tops)

'''

# vault.py:63-63, vault.py:380-416
VAULT = r'''
# ── vault.py:63-63 ────────────────────
FOLDER = "vault"

# ── vault.py:380-416 ────────────────────
def folder_of(data_folder: str | Path) -> Path:
    """The Vault's folder in a data folder (the one all Agents share)."""
    return Path(data_folder) / ADDON_NAME / FOLDER


def _forms(path: str, resolve: Callable[[str], str] | None) -> set[str]:
    """The ways one path may be read: as written, with links and junctions followed (Windows' own spellings with
    them: a trailing dot, `::$INDEX_ALLOCATION`), with short names written long, and as the engine's file tools
    read it for this work (`resolve`). Case, either slash, `..` and the long-path prefix are made one by
    `folder.inside`."""
    forms = {path}
    for turn in (os.path.realpath, folder_rules.long_form, resolve):
        if turn is None:
            continue
        turned = set()
        for one in forms:
            try:
                turned.add(str(turn(one)))
            except Exception:
                continue  # a reading that fails adds nothing; the others still count
        forms |= turned
    return forms


def _held(path: str, vaults: set[str], resolve: Callable[[str], str] | None, walks: bool) -> bool:
    if not path.strip() or "\x00" in path:
        return False
    return any(folder_rules.inside(form, one) or (walks and folder_rules.inside(one, form))
               for form in _forms(path.strip(), resolve) for one in vaults)


def holds(path: str, *, data_folder: str | Path, resolve: Callable[[str], str] | None = None, walks: bool = False) -> bool:
    """Whether `path` is the Vault's folder or anything in it, however it is spelled; with `walks`, a folder
    above it as well (a tool that goes down into what is below reaches the Vault from there)."""
    if not isinstance(path, str):
        return False
    return _held(path, _forms(str(folder_of(data_folder)), None), resolve, walks)

'''

system = part("system")  # the live seam: "is this Windows", nothing of a helper

folder = _module("folder", FOLDER)
handed = _module("handed", HANDED)  # `_on_network` imports `folder` from its package: the copy above
history = _module("history", HISTORY, is_junction=folder.is_junction)  # history.py:47 takes it from folder
history_watch = _module("history_watch", HISTORY_WATCH)
files = _module("files", FILES)
stand = _module("stand", STAND)
plugin_shelf = _module("plugin_shelf", PLUGIN_SHELF, system=system, BrainStore=Any)
own_places = _module("own_places", OWN_PLACES, folder_rules=folder)


class _Places:
    """`own_places.Places`, holding only what its `inside` reads: the spellings of the data folder (`self.tops`, made
    as `Places.__init__` makes them, own_places.py:560)."""

    def __init__(self, data_folder: str) -> None:
        self.tops = own_places._forms(str(data_folder))


exec(compile("class Places(_Places):\n" + PLACES_INSIDE, "path_oracle:own_places", "exec"), own_places.__dict__,
     ns := {"_Places": _Places})
own_places.Places = ns["Places"]
vault = _module("vault", VAULT, folder_rules=folder, ADDON_NAME="joybot")  # attach.py:18


# ── each helper, as its caller asks it ────────────────────────────────────────


def _whole(path: str, base: str | None) -> str | None:
    """A path made whole the way the callers of a whole-path helper make it: joined to the folder the work runs in
    (`os.path.join`, as `handed._whole` and `actions._inside_a_folder` do); None for a relative one with no folder.
    Whole: on Windows from a drive's root or a share, elsewhere from `/`."""
    if os.name == "nt":
        whole = bool(re.match(r"^[A-Za-z]:[\\/]", path)) or path[:2] in ("\\\\", "//", "\\/", "/\\")
    else:
        whole = path.startswith("/")
    if whole:
        return path
    return os.path.join(base, path) if base else None


def _on_whole(ask: Callable[[str, str], bool]) -> Callable[[str, str, str | None], bool | None]:
    def asked(path: str, place: str, base: str | None) -> bool | None:
        whole = _whole(path, base)
        return None if whole is None else bool(ask(whole, place))
    return asked


def _hold(path: str, place: str) -> bool:
    """The hold's own question (`folder._beyond`, folder.py's `outside`): a place a call changes, judged by where it
    leads, while one call is read."""
    with folder._one_look():
        return folder._beyond(path, place) is None


def _stand(path: str, place: str) -> bool:
    where, root = stand._resolved(path), stand._resolved(place)  # stand.py:142, :185: both resolved first
    return where is not None and root is not None and stand._within(where, root)


def _files(path: str, place: str, base: str | None) -> bool:
    try:
        files._inside(place, path)
    except ValueError:
        return False
    return True


def _folder_in(path: str, place: str, base: str | None) -> bool:
    try:
        plugin_shelf.folder_in(place, path)
    except plugin_shelf.Refused:
        return False
    return True


def _git_name(path: str) -> bool:
    """A name as git lists it: relative, `/` between its parts, none of them blank, `.` or `..`."""
    return bool(path) and "\\" not in path and ":" not in path and not path.startswith("/") and all(
        part not in ("", ".", "..") for part in path.split("/"))


def _leads_outside(path: str, place: str, base: str | None) -> bool | None:
    return history.leads_outside(place, path) is None if _git_name(path) else None


def _vault(path: str, place: str, base: str | None) -> bool:
    data = Path(place).parent.parent  # the Vault is `<data folder>/joybot/vault`
    whole = _whole(path, base)
    return vault.holds(path, data_folder=data) or (whole is not None and vault.holds(whole, data_folder=data))


def _places(path: str, place: str, base: str | None) -> bool:
    places = own_places.Places(place)
    whole = _whole(path, base)
    return places.inside(path) or (whole is not None and places.inside(whole))


class _Store:
    """The store `preview_refusal` reads, with one Workspace the Agent works in."""

    def __init__(self, folder_of_workspace: str) -> None:
        self.folder = folder_of_workspace

    def workspaces(self) -> list[Any]:
        return [types.SimpleNamespace(folder=self.folder, member_ids=("agent",), reader_ids=())]


def _preview(workspace: str) -> Callable[[str, str, str | None], bool | None]:
    def asked(path: str, place: str, base: str | None) -> bool | None:
        if "%2f" in path.lower() or "%5c" in path.lower():
            return None  # refused for an encoded slash, whatever it names: a text rule its caller keeps
        refused = plugin_shelf.preview_refusal(_Store(workspace), Path(place), {"action": "open", "url": path},
                                               agent="agent")
        return refused is not None
    return asked


@dataclass(frozen=True)
class Helper:
    name: str
    row: int  # the plan's inventory (brief 237, part 1)
    direction: str  # ALLOW or DENY
    folder: str  # which folder of the tree it is asked about: "workspace", "vault", "data", "add-on"
    ask: Callable[[str, str, str | None], bool | None]  # (path, folder, base); None: its caller never asks this
    base: str = "case"  # the base its caller gives: the case's ("case") or the helper's own folder ("folder")
    trims: bool = False  # its caller trims the value first
    keeps: tuple[str, ...] = ()  # what the caller keeps for itself, applied to the new answer too
    address: str = "never"  # how its caller's tool reads a `file:` text: "never", "always" or "either" (the ruling of
    # 27 November 2026, after three Windows runs of brief 237a): the helper's own contract, read from the caller


SELF = "not the folder itself"
NAMED = "a name from the folder, not from a drive or a root"
NO_DRIVE = "no drive"
A_FOLDER = "a folder"
REWRITTEN = "no part the shell rewrites"  # the hold's own name rule (`folder._rewritten_out`): it stays in folder.py

# Each caller's `address`, read on main 1ae6f18a9e. "never": the value goes to the engine's file tools, a shell's
# program, git, Python's imports or one of the add-on's own doors, none of which decodes `file:` (the file tools "know no
# `file:` and join it as a name", own_places.py:848-849). "either": the caller reads every field of every tool, and
# cannot tell whether that tool decodes. "always": the tool decodes every `file:` text.
HELPERS: tuple[Helper, ...] = (
    # never: the file tools' named paths (guard.py:1011-1013) and a line's words (actions.py:862-867)
    Helper("folder.inside", 2, ALLOW, "workspace", _on_whole(folder.inside)),
    # never: a shell line's places, handed to its programs (folder.py:1479 reads a `file:` word as a place, as written)
    Helper("folder._beyond (the hold)", 7, ALLOW, "workspace", _on_whole(_hold), keeps=(REWRITTEN,)),
    # never: a script a line runs, opened by its shell (handed.py:1052, :1098, :1298)
    Helper("handed._inside", 15, ALLOW, "workspace", _on_whole(handed._inside), keeps=(SELF,)),
    # never: a git pointer file's target (history_watch.py:250)
    Helper("history_watch._within", 22, ALLOW, "workspace",
           _on_whole(lambda path, place: history_watch._within(path, history_watch._real(place)))),
    # never: a `gitdir:` target (history.py:1291-1299)
    Helper("history._within", 20, ALLOW, "workspace",  # history.py:1291-1299: both resolved by the caller
           _on_whole(lambda path, place: history._within(os.path.realpath(path), os.path.realpath(place)))),
    # never: a name git lists (history.py:333-345)
    Helper("history.leads_outside", 18, ALLOW, "workspace", _leads_outside, base="folder"),
    # never: `sys.path` entries and the temp folder (stand.py:142, :185)
    Helper("stand._within", 31, ALLOW, "workspace", _on_whole(_stand)),
    # never: the Owner's doors, a name from the Workspace's folder (files.py:73, :95)
    Helper("files._inside", 24, ALLOW, "workspace", _files, base="folder", trims=True, keeps=(NAMED, SELF)),
    # never: the shelf's door, a plugin's folder named from the Workspace (plugin_shelf.py:1835)
    Helper("plugin_shelf.folder_in", 25, ALLOW, "workspace", _folder_in, base="folder", trims=True,
           keeps=(NAMED, NO_DRIVE, SELF, A_FOLDER)),
    # either: `tool_refusal` reads every field of every tool (vault.py:439-471)
    Helper("vault.holds", 38, DENY, "vault", _vault, trims=True,  # `_held` judges the value trimmed only (D13)
           address="either"),
    # either: an address as itself, as the path it names and as what follows `file:` (own_places.py:846-856, :1592)
    Helper("own_places.Places.inside", 34, DENY, "data", _places, address="either"),
)


def preview_helper(workspace: str) -> Helper:
    """`plugin_shelf.preview_refusal` (row 29), for the tree's Workspace: a relative page is read from it."""
    # always: `_preview_targets` decodes every `file:` text and reads no other as an address (plugin_shelf.py:1982-1990)
    return Helper("plugin_shelf.preview_refusal", 29, DENY, "add-on", _preview(workspace), base="workspace",
                  trims=True, address="always")  # `_preview_targets` trims the address first
