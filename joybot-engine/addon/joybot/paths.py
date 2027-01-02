"""Where a path leads, and whether that is inside a folder: the one answer every wall and net of Joyfillia will ask
for (the Owner's direction of 27 November 2026, item 4; the plan: brief 237, part 3).

    where(path, folder, *, base=None, address="never") -> Where
    above(path, folder, *, base=None, address="never") -> Where   is `path` the folder or a folder above it
    Where.verdict                       INSIDE, OUTSIDE or UNKNOWN
    Where.allows()                      True only for INSIDE: "may this go here?" (a hold, the Owner's doors)
    Where.reaches()                     True unless OUTSIDE: "could this touch that?" (own places, the Vault)
    Where.readings                      each whole path judged, how it was made, its parts below the folder
    Where.why                           for UNKNOWN, in words
    bool(Where)                         raises TypeError: ask allows() or reaches()
    one_call()                          what was looked up is kept while one tool call is judged, never longer

When it cannot tell, it refuses in both directions: UNKNOWN allows nothing and reaches everything. It never raises: an
error inside is UNKNOWN. No caller is moved onto it in brief 237a; `tests/test_paths_old_and_new.py` measures it
against a frozen copy of today's helpers, so that each later slice shows its answer is only ever stricter.

A path is read several ways, and each way is judged: as written (`..` taken as text, nothing dropped); as Windows reads
the letters (trailing dots and spaces dropped, a stream taken off, short names written long); and with every link and
junction followed, part by part, a `..` taken from where the part before really leads. Each is read from the text as
given and from the text with a long-path prefix taken off; elsewhere than Windows, a backslash also as a separator,
as today's helpers split it.

A text that starts with `file:` is read as the caller says, for only the caller knows what its tool does with it (the
ruling of 27 November 2026): `address="never"`, the default, for a tool that takes plain names: it is no name of a file
in the folder, and UNKNOWN; `"always"`, for a tool that decodes every address: only the path it names is read;
`"either"`, when the caller cannot tell: read as a name, as the path it names and as what follows `file:`.

INSIDE when every reading is inside the same reading of the folder; OUTSIDE when no reading is inside
any reading of the folder; else UNKNOWN. So no spelling is ever let in that one of the readings keeps out, and none
is let out that one of them takes in. On Windows letters are compared case-folded twice (`lower` and `casefold`); a
letter they fold differently cannot be told. When the folder is there, the deepest part of the followed reading that is
there is compared by identity too (the volume and file number): what letters and identity disagree on cannot be told.

It asks the disk for facts about entries only: `lstat`, `readlink`, a file's number, and on Windows a handle opened for
attributes to read its final path, the long form of a short name, and how a drive letter is mapped. It never reads a
file's contents, never writes, and never opens a share, a drive mapped to one, a link that leads to one, or a device:
a place on another computer is judged by its letters only against a folder on that same share, and otherwise cannot be
told. Each lookup is asked once while one call is judged (`one_call`), and all of them run on the guard's clock
(`folder.READING_LIMIT`); past it, UNKNOWN.

The answer is true when it is given: a link made or swapped after it is not seen. Where the add-on does the use itself,
its slice opens by handle and asks again of the handle's final path; where the engine does the use, the race stays a net.

Every call into Windows goes through `system.py`. Two things are read from `folder.py` until brief 237d moves them:
the guard's clock (`READING_LIMIT`) and how a drive letter is mapped (`_remote_drive`).
"""

from __future__ import annotations

import contextvars
import ntpath
import os
import posixpath
import re
import stat
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from typing import Any
from urllib.parse import unquote, urlsplit

from . import system

MOST_SIGNS = 32_767
"""The longest path Windows takes: a longer one cannot be read."""
MOST_HOPS = 40
"""Links followed in one reading of a path, in all, before it cannot be told (as the Linux kernel counts them; review
242, finding 2: links inside links doubled the work at each level)."""

CANNOT_READ = "cannot be read"
ANOTHER_COMPUTER = "another computer"
DEVICE = "a device"
DRIVE_RELATIVE = "a drive-relative name"
NO_FOLDER = "no folder to read it from"
TOO_MANY = "too many links"
CANNOT_OPEN = "cannot be opened"
OUT_OF_TIME = "out of time"
DISAGREE = "its readings disagree"


class Verdict(Enum):
    INSIDE = "inside"
    OUTSIDE = "outside"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Reading:
    """One whole path judged: how it was made from what was given, and its parts below the folder (None: not inside)."""

    path: str
    how: str
    below: tuple[str, ...] | None


@dataclass(frozen=True)
class Where:
    verdict: Verdict
    readings: tuple[Reading, ...] = ()
    why: str = ""

    def allows(self) -> bool:
        """May this go here: only when it is surely inside."""
        return self.verdict is Verdict.INSIDE

    def reaches(self) -> bool:
        """Could this touch that place: unless it is surely outside."""
        return self.verdict is not Verdict.OUTSIDE

    def __bool__(self) -> bool:
        raise TypeError("ask allows() or reaches(): a Where is neither true nor false")  # `if where(...)` allows all


class _Untold(Exception):
    """It cannot be told, and why (one of the words above)."""

    def __init__(self, why: str) -> None:
        super().__init__(why)
        self.why = why


NEVER, ALWAYS, EITHER = "never", "always", "either"
"""How a text that starts with `file:` is read (`where`'s `address`): never decoded, always decoded, or both."""


def where(path: Any, folder: Any, *, base: Any = None, address: str = NEVER) -> Where:
    """Whether `path` is `folder` or anything in it, read every way it may be reached. `base`: the folder a relative
    path is read from (the folder the work runs in). `address`: whether the tool the path goes to decodes a `file:`
    address (`NEVER`, `ALWAYS` or `EITHER`); the caller must know. Never raises."""
    return _answer(path, folder, base, address, up=False)


def above(path: Any, folder: Any, *, base: Any = None, address: str = NEVER) -> Where:
    """Whether `path` is `folder` or a folder above it (a search from there goes down into it), with the same readings
    as `where`: INSIDE when every reading of `path` holds the same reading of `folder`, OUTSIDE when none holds any.
    UNKNOWN reaches. Never raises."""
    return _answer(path, folder, base, address, up=True)


def _answer(path: Any, folder: Any, base: Any, address: Any, *, up: bool) -> Where:
    try:
        with one_call():
            return _where(path, folder, base, address, up)
    except _Untold as untold:
        return Where(Verdict.UNKNOWN, (), untold.why)
    except Exception:
        return Where(Verdict.UNKNOWN, (), CANNOT_READ)


# ── one call ─────────────────────────────────────────────────────────────────

_LOOKED: contextvars.ContextVar[dict[tuple[str, str], Any] | None] = contextvars.ContextVar(
    "joyfillia_paths_looked", default=None)
_UNTIL: contextvars.ContextVar[list[float] | None] = contextvars.ContextVar("joyfillia_paths_until", default=None)


@contextmanager
def one_call() -> Iterator[None]:
    """Each place looked up once, and every lookup on one clock, while one tool call is judged; never kept from one call
    to the next, so a link made between two calls is seen. Calls inside it share it."""
    looked = _LOOKED.set({}) if _LOOKED.get() is None else None
    until = _UNTIL.set([]) if _UNTIL.get() is None else None
    try:
        yield
    finally:
        if looked is not None:
            _LOOKED.reset(looked)
        if until is not None:
            _UNTIL.reset(until)


def _limit() -> float:
    from . import folder  # the guard's clock, until brief 237d moves it here

    return folder.READING_LIMIT


def _tick() -> None:
    """Past the guard's clock for this call: it cannot be told."""
    box = _UNTIL.get()
    if box is not None:
        if not box:
            box.append(time.monotonic() + _limit())
        if time.monotonic() >= box[0]:
            raise _Untold(OUT_OF_TIME)


def _look(kind: str, path: str, ask):
    """`ask(path)`, once per call and on the clock. What it raises is raised again each time it is asked."""
    looked = _LOOKED.get()
    key = (kind, path)
    if looked is not None and key in looked:
        found = looked[key]
    else:
        _tick()
        try:
            found = ("ok", ask(path))
        except OSError as error:
            found = ("error", error)
        if looked is not None:
            looked[key] = found
    if found[0] == "error":
        raise found[1]
    return found[1]


# ── the text ─────────────────────────────────────────────────────────────────

# `\\?\C:\…`, `//?/C:/…`, `\\.\C:\…` and `\??\C:\…` name `C:\…`; `\\?\UNC\host\…` names `\\host\…` (folder.py:76).
_PREFIX = re.compile(r"^(?:[\\/]{2}[?.]|[\\/]\?\?)[\\/](UNC[\\/])?", re.IGNORECASE)
_DRIVE = re.compile(r"^[A-Za-z]:(?:[\\/]|$)")
_ROOTED_DRIVE = re.compile(r"^[A-Za-z]:[\\/]")
_FILE_DRIVE = re.compile(r"^/?([A-Za-z])[:|]")  # `C|` is `C:` to Python's decoder for Windows and to the app
_BASH_DRIVE = re.compile(r"^/([A-Za-z])(?:/(.*))?$")
_SEPARATORS = re.compile(r"[\\/]+")
_DEVICES = frozenset(
    {"con", "prn", "aux", "nul", "conin$", "conout$"}
    | {f"{port}{number}" for port in ("com", "lpt") for number in [*"0123456789", "\u00b9", "\u00b2", "\u00b3"]})
_THIS_COMPUTER = re.compile(r"^(?:localhost|127(?:\.\d{1,3}){3}|\[?::1\]?|0--1\.ipv6-literal\.net|\.|\?)$",
                            re.IGNORECASE)


def _shape(text: Any) -> str:
    if not isinstance(text, str) or not text or "\x00" in text or len(text) > MOST_SIGNS:
        raise _Untold(CANNOT_READ)
    return text


def _unfiled(path: str, windows: bool) -> str:
    """A `file:` address as the path it names (today's `own_places._unfiled`, the one decoder; own_places moves onto
    this one in brief 237c). On Windows a drive is read from `/C:/x`, `C:/x` and `file://C:/x`, written `C|` too;
    elsewhere `/C:/x` is a path from the root, as `unquote` leaves it (review 242, finding 1)."""
    address = urlsplit(path)
    local = unquote(address.path)
    if windows and len(address.netloc) == 2 and _FILE_DRIVE.match(address.netloc + "/"):
        return address.netloc[0] + ":" + local  # `file://C:/x`
    if address.netloc and address.netloc.casefold() != "localhost":
        return f"//{address.netloc}{local}"  # a share
    return _drive_of(local) if windows else local


def _drive_of(text: str) -> str:
    """`/C:/x`, `/C|/x` and `C|/x` as `C:/x`; anything else as it is."""
    drive = _FILE_DRIVE.match(text)
    return drive.group(1) + ":" + text[drive.end():] if drive else text


def shell_drive(text: str) -> str:
    """`/c/x`, the way Git Bash writes a place on drive C, as `C:\\x`; anything else as it is. On Windows only."""
    drive = _BASH_DRIVE.match(text) if system.is_windows() else None
    return f"{drive.group(1).upper()}:\\{drive.group(2) or ''}" if drive else text


def _climbs(text: str) -> bool:
    """A part that is `..`, or what Windows reads as it (dots and blanks only, two dots or more)."""
    return any(part.count(".") >= 2 and not part.strip(" .") for part in _SEPARATORS.split(text))


def _texts(path: str, windows: bool, address: str = NEVER) -> list[tuple[str, str, bool]]:
    """Each text a path is read from, before any disk: (how, text, whether Windows rewrites its letters). As given; a
    `file:` address as `address` says (never: it cannot be told; always: only the path it names; either: as the path
    it names and as what follows `file:` (the engine's picture reader, `tools/image_source.py:80`, its drive read as
    the decoder reads it), and as given too when a part climbs: the file tools join it as a name, and the climb takes
    the part `file:` away (`own_places._unfiled_forms`; review 242, finding 3)); each with a long-path prefix taken off (then as
    given it is written exactly, Windows leaves a prefixed path's letters as they are); on Windows the shell's `/c/x`
    as `C:\\x` too, and elsewhere each backslash also as a separator. On Windows a prefix before anything but a drive
    or a share is another namespace: a device."""
    found = [("as given", path)]
    if path[:5].casefold() == "file:":
        if address == NEVER:
            raise _Untold(CANNOT_READ)  # a tool of plain names is handed an address: no name of a file in the folder
        named = ("as the path its file: address names", _unfiled(path, windows))
        literal = path[7:] if path[:7].casefold() == "file://" else path[5:]
        found = [named] if address == ALWAYS else [
            *(found if _climbs(path) else []), named, ("as what follows file:", _drive_of(literal) if windows else literal)]
    if windows and path[:8].casefold() == "\\device\\":
        raise _Untold(DEVICE)
    texts: list[tuple[str, str, bool]] = []
    for how, text in found:
        prefix = _PREFIX.match(text)
        if not prefix:
            texts.append((how, text, True))
            continue
        texts.append((how, text, not windows))  # elsewhere a prefix is only a name
        rest = text[prefix.end():]
        if windows and not prefix.group(1) and not _DRIVE.match(rest):
            raise _Untold(DEVICE)  # `\\?\GLOBALROOT\…`, `\\?\Volume{…}`, `\\.\pipe\…`, `\\.\PhysicalDrive0`
        texts.append((how + ", its prefix off", ("\\\\" if prefix.group(1) else "") + rest, True))
    if not windows:
        texts += [(how + ", backslashes as separators", text.replace("\\", "/"), True)
                  for how, text, _letters in list(texts) if "\\" in text]  # as today's helpers split it
    if windows:
        for how, text, letters in list(texts):
            if (whole := shell_drive(text)) != text:
                texts.append((how + ", the shell's drive", whole, letters))
    return list(dict.fromkeys(texts))


def _devices(text: str) -> None:
    """A part that names a device on Windows (`CON`, `nul.txt`, `COM1`, `LPT¹`, `CONIN$`), with any ending."""
    for part in _SEPARATORS.split(ntpath.splitdrive(text)[1]):
        stem = part.split(":", 1)[0].rstrip(". ").split(".", 1)[0].rstrip(" ").casefold()
        if stem in _DEVICES:
            raise _Untold(DEVICE)


def _whole(text: str, base: str | None, windows: bool) -> str:
    """The whole path a text names: a relative one read from `base` as the system joins it. On Windows `\\x` from
    `base`'s drive; `C:x` is never told: Windows reads it from the folder the opening process keeps for drive C, not
    from `base` (D14, run on Windows: `C:file.txt` was read as `C:\\file.txt` with a base on drive C)."""
    if not windows:
        if posixpath.isabs(text):
            return text
        if base is None:
            raise _Untold(NO_FOLDER)
        return posixpath.join(base, text)
    if text[:2] in ("\\\\", "//", "\\/", "/\\") or _ROOTED_DRIVE.match(text):
        return text
    if ntpath.splitdrive(text)[0]:
        raise _Untold(DRIVE_RELATIVE)
    if base is None:
        raise _Untold(NO_FOLDER)
    return ntpath.join(base, text)


def _split(path: str, windows: bool) -> tuple[str, list[str]]:
    """The root (`C:\\`, `\\\\host\\share\\`, `/`, `//`) and the parts after it."""
    if windows:
        drive, rest = ntpath.splitdrive(path)
        root = drive + ("\\" if rest[:1] in ("\\", "/") or drive.startswith(("\\\\", "//")) else "")
        return root.replace("/", "\\"), [part for part in _SEPARATORS.split(rest) if part]
    root = "//" if path.startswith("//") and not path.startswith("///") else "/" if path.startswith("/") else ""
    return root, [part for part in path.split("/") if part]


def _join(root: str, parts: list[str], windows: bool) -> str:
    return root + ("\\" if windows else "/").join(parts)


def _as_written(whole: str, windows: bool, letters: bool) -> str:
    """The path as written: one separator, `.` dropped, each `..` taking the part before it as text."""
    if not letters:
        return whole  # a prefixed path: Windows takes it exactly as it is
    return ntpath.normpath(whole) if windows else posixpath.normpath(whole)


def _letters(whole: str, *, climbs: bool = True) -> str:
    """The path as Windows reads its letters: one separator, `.` dropped, each `..` taking the part before it. A part
    with a stream (`:s`, `::$DATA`, `::$INDEX_ALLOCATION`), or that ends in a dot or a space, cannot be told: Windows
    drops the ending on one part and keeps it on another (`vault.\\k` is the Vault, `vault \\k` is not), and what a
    stream opens is not a name in the folder. So is a part of dots and blanks alone (`...`, `.. `). With `climbs`
    False each `..` is kept, for the links to be followed first."""
    root, parts = _split(whole, True)
    kept: list[str] = []
    for part in parts:
        if part == "..":
            if not climbs:
                kept.append(part)
            elif kept:
                kept.pop()
            continue
        if part == ".":
            continue
        if ":" in part or part[-1] in ". ":
            raise _Untold(CANNOT_READ)
        kept.append(part)
    return _join(root, kept, True)


def _share(whole: str, windows: bool) -> tuple[str, str] | None:
    """The share a whole path is on, (host, share), or (drive, "") for a letter mapped to one; None on this disk."""
    if not windows:
        return None
    if whole[:2] in ("\\\\", "//", "\\/", "/\\"):
        parts = [part for part in _SEPARATORS.split(whole) if part]
        return (parts[0].casefold() if parts else "", parts[1].casefold() if len(parts) > 1 else "")
    drive = whole[:2].upper()
    return (drive, "") if _look("remote", drive, _remote) else None


def _remote(drive: str) -> bool:
    from . import folder  # how Windows maps a letter (GetDriveTypeW, no lookup on the share), until brief 237d

    return folder._remote_drive(drive)


def _this_computer_drive(whole: str) -> str | None:
    """`\\\\localhost\\C$\\x` (or another name of this computer) as `C:\\x`; None for any other place."""
    parts = [part for part in _SEPARATORS.split(whole) if part]
    if len(parts) < 2 or not re.fullmatch(r"[A-Za-z]\$", parts[1]):
        return None
    names = {"localhost"}
    for name in (os.environ.get("COMPUTERNAME"), _hostname()):
        if name:
            names.update({name.casefold(), name.split(".", 1)[0].casefold()})
    if not (_THIS_COMPUTER.match(parts[0]) or parts[0].casefold() in names):
        return None
    return f"{parts[1][0].upper()}:\\" + "\\".join(parts[2:])


def _hostname() -> str:
    import socket  # this computer's own name: no lookup

    try:
        return socket.gethostname()
    except OSError:
        return ""


# ── the disk ─────────────────────────────────────────────────────────────────


def _lstat(path: str) -> os.stat_result | None:
    """What is at `path` itself, a link not followed; None when nothing is (or a part above it is a file)."""
    try:
        return _look("lstat", path, os.lstat)
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as error:
        if getattr(error, "winerror", None) in (2, 3, 123, 161, 267):  # not found, a name Windows cannot have
            return None
        raise _Untold(CANNOT_OPEN) from error


def _is_link(found: os.stat_result) -> bool:
    """A symbolic link or a junction, from what `lstat` gave (the same answer on every Python the project allows)."""
    if stat.S_ISLNK(found.st_mode):
        return True
    reparse = getattr(found, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    return bool(reparse) and getattr(found, "st_reparse_tag", 0) == stat.IO_REPARSE_TAG_MOUNT_POINT


def _target(link: str, here: str, windows: bool) -> str:
    """Where a link says it leads, as a whole path; a target on another computer is never followed."""
    try:
        target = _look("readlink", link, os.readlink)
    except OSError as error:
        raise _Untold(CANNOT_OPEN) from error
    if windows:
        prefix = _PREFIX.match(target)
        if prefix:
            target = ("\\\\" if prefix.group(1) else "") + target[prefix.end():]
            if not prefix.group(1) and not _ROOTED_DRIVE.match(target):
                raise _Untold(CANNOT_OPEN)  # a volume by its own name (`\\?\Volume{…}\`, a mounted folder)
        if target[:2] in ("\\\\", "//") or (_DRIVE.match(target) and _share(target, windows)):
            raise _Untold(ANOTHER_COMPUTER)
        if not _ROOTED_DRIVE.match(target):
            if ntpath.splitdrive(target)[0]:
                raise _Untold(CANNOT_READ)  # `C:x` as a link's target
            target = ntpath.join(here, target)  # relative, or `\x` from here's drive
        return target
    return target if posixpath.isabs(target) else posixpath.join(here, target)


def _child(here: str, part: str, windows: bool) -> str:
    separator = "\\" if windows else "/"
    return here + part if here.endswith(("\\", "/")) else here + separator + part


def _follow(path: str, windows: bool, links: list[int] | None = None) -> tuple[str, str | None]:
    """Where `path` leads: from the root, part by part, each link and junction followed, a `..` taken from where the
    part before really leads, a missing tail kept as written. (where it leads, the deepest part that is there). A `..`
    after a part that is not a folder that is there cannot be told: the system refuses it, or folds it away unseen."""
    module = ntpath if windows else posixpath
    links = [0] if links is None else links  # every link of this reading, however deep: `MOST_HOPS` in all
    root, parts = _split(path, windows)
    trail: list[tuple[str, bool]] = [(root, _lstat(root) is not None)]
    for part in parts:
        _tick()  # a lookup kept from before reads no clock: this does
        here, there = trail[-1]
        if part == ".":
            continue
        if part == "..":
            if not there or not _folder_there(here):
                raise _Untold(CANNOT_OPEN)
            trail = [(module.dirname(here) or here, True)]  # what is above a folder that is there is there
            continue
        following = _child(here, part, windows)
        found = _lstat(following) if there else None
        if found is None:
            trail.append((following, False))
        elif _is_link(found):
            links[0] += 1
            if links[0] > MOST_HOPS:
                raise _Untold(TOO_MANY)
            led, deepest = _follow(_target(following, here, windows), windows, links)
            trail = [(led, True)] if deepest == led else [(deepest, True), (led, False)] if deepest else [(led, False)]
        else:
            trail.append((following, True))
    led = trail[-1][0]
    deepest = next((place for place, there in reversed(trail) if there), None)
    return led, deepest


def _folder_there(place: str) -> bool:
    found = _lstat(place)
    return found is not None and stat.S_ISDIR(found.st_mode)


def _final(led: str, deepest: str | None) -> tuple[str, str | None]:
    """On Windows, the part that is there as Windows itself names it, read from a handle (short names long, the
    letters' own case, a `subst` drive as the drive it stands for), the missing tail as written."""
    if deepest is None:
        return led, None
    final = _look("final", deepest, system.final_path_by_name)
    if final is None:
        raise _Untold(CANNOT_OPEN)
    if final[:2] == "\\\\":
        raise _Untold(ANOTHER_COMPUTER)
    tail = led[len(deepest):].lstrip("\\/")  # one separator, also below a drive's root (`S:\\x`; review 242, finding 5)
    return final.rstrip("\\") + "\\" + tail if tail else final, final


def _long(letters: str) -> str:
    """On Windows, the part of the letters that is there with its short names written long; the tail as written."""
    if "~" not in letters:
        return letters
    root, parts = _split(letters, True)
    for depth in range(len(parts), 0, -1):
        head = _join(root, parts[:depth], True)
        if _lstat(head) is not None:
            if "~" not in head:
                return letters
            long = _look("long", head, system.long_name)
            if long is None:
                raise _Untold(CANNOT_OPEN)
            return _join(long.rstrip("\\") + "\\", parts[depth:], True) if parts[depth:] else long
    return letters


def _identity(place: str | None) -> tuple[int, int] | None:
    return None if place is None else _look("id", place, system.file_id)


def _chain(deepest: str | None, windows: bool) -> set[tuple[int, int]] | None:
    """The identity of the deepest part that is there and of each folder above it; None when one cannot be told."""
    if deepest is None:
        return None
    module = ntpath if windows else posixpath
    found: set[tuple[int, int]] = set()
    place = deepest
    while True:
        one = _identity(place)
        if one is None:
            return None
        found.add(one)
        above = module.dirname(place)
        if above == place or not above:
            return found
        place = above


# ── the readings and the answer ──────────────────────────────────────────────


@dataclass(frozen=True)
class _Form:
    kind: str  # "written", "letters" or "followed"
    how: str
    path: str
    chain: frozenset[tuple[int, int]] | None = None  # the followed form's identities, deepest part up
    there: str | None = None  # the followed form's deepest part that is there


def _forms(given: str, base: str | None, windows: bool, address: str = NEVER) -> tuple[list[_Form], tuple | None]:
    """Every reading of one path, and the share it is on (None: this computer's own disk)."""
    forms: list[_Form] = []
    shares: set[tuple | None] = set()
    for how, text, letters in _texts(given, windows, address):
        whole = _whole(text, base, windows)
        if windows:
            _devices(whole if letters else whole[4:])
        forms.append(_Form("written", how + ", as written", _as_written(whole, windows, letters)))
        if not letters:
            continue  # a prefixed path, exactly as given: its other readings come from it with the prefix off
        share = _share(whole, windows)
        shares.add(share)
        read = _letters(whole) if windows else posixpath.normpath(whole)
        if share is not None:
            forms.append(_Form("letters", how + ", as Windows reads the letters", read))
            local = _this_computer_drive(read) if share[1] else None
            if local is not None:
                forms.append(_Form("written", how + ", a share of this computer as its drive", local))
                forms.append(_Form("letters", how + ", a share of this computer as its drive", local))
            continue  # never looked up: judged by its letters only
        if windows:
            read = _long(read)
        forms.append(_Form("letters", how + ", as Windows reads the letters", read))
        led, deepest = _follow(_long(_letters(whole, climbs=False)) if windows else whole, windows)
        if whole.rstrip()[-1:] in ("\\", "/") and _split(whole, windows)[1] and not (
                deepest == led and _folder_there(led)):
            raise _Untold(CANNOT_OPEN)  # written as a folder (a separator at its end), and no folder is there
        if windows:
            led, deepest = _final(led, deepest)
        chain = _chain(deepest, windows)
        forms.append(_Form("followed", how + ", links followed", led, None if chain is None else frozenset(chain),
                           deepest))
    if len(shares) > 1:
        raise _Untold(ANOTHER_COMPUTER)  # some readings on a share, some not: never looked up
    return list(dict.fromkeys(forms)), next(iter(shares), None)


def _folds(windows: bool):
    return (str.lower, str.casefold) if windows else (lambda text: text,)


def _contains(outer: str, inner: str, windows: bool) -> tuple[str, ...] | None | bool:
    """`inner`'s parts below `outer` when it is inside; None when it is not; False when the two foldings disagree."""
    outer_root, outer_parts = _split(outer, windows)
    inner_root, inner_parts = _split(inner, windows)
    answers = set()
    for fold in _folds(windows):
        answers.add(fold(outer_root) == fold(inner_root) and len(inner_parts) >= len(outer_parts) and all(
            fold(one) == fold(other) for one, other in zip(outer_parts, inner_parts, strict=False)))
    if len(answers) > 1:
        return False
    return tuple(inner_parts[len(outer_parts):]) if answers.pop() else None


def _where(path: Any, folder: Any, base: Any, address: Any, up: bool) -> Where:
    if not isinstance(address, str) or address not in (NEVER, ALWAYS, EITHER):
        raise _Untold(CANNOT_READ)
    path, folder = _shape(path), _shape(folder)
    if base is not None:
        base = _shape(base)
    windows = system.is_windows()
    if base is not None:
        try:
            base = _whole(base, None, windows)
        except _Untold:
            base = None  # a base that is not whole reads nothing
    places, place_share = _forms(folder, None, windows)
    forms, share = _forms(path, base, windows, address)
    if share != place_share:
        raise _Untold(ANOTHER_COMPUTER)
    # The folder's identity, when the folder is there: every followed reading of it the same folder.
    ids = {_identity(one.path) for one in places if one.kind == "followed" and one.there == one.path}
    folder_id = next(iter(ids)) if len(ids) == 1 and all(
        one.there == one.path for one in places if one.kind == "followed") else None
    # Turned round (`above`): the identity of the path itself, when it is there, against the folder's chain.
    chains = [one.chain for one in places if one.kind == "followed"]
    folder_chain = frozenset().union(*chains) if chains and None not in chains else None

    readings: list[Reading] = []
    every_in, any_touch, disagree = True, False, False
    for form in forms:
        below: tuple[str, ...] | None = None
        for one in places:
            found = _contains(form.path, one.path, windows) if up else _contains(one.path, form.path, windows)
            if found is False:
                any_touch, disagree = True, True
            elif found is not None:
                any_touch = True
                if one.kind == form.kind and below is None:
                    below = found
        if below is None:
            every_in = False
        key, chain = ((_identity(form.path) if form.there == form.path else None), folder_chain) if up else (
            folder_id, form.chain)
        if form.kind == "followed" and key is not None and chain is not None:
            if (key in chain) != (below is not None):
                disagree = True
            any_touch = any_touch or key in chain
        readings.append(Reading(form.path, form.how, below))
    if every_in and not disagree:
        return Where(Verdict.INSIDE, tuple(readings))
    if not any_touch:
        return Where(Verdict.OUTSIDE, tuple(readings))
    return Where(Verdict.UNKNOWN, tuple(readings), DISAGREE)
