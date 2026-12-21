"""Which files a git repository tracks, read from its `.git` by hand (brief 351). The one door is `tracked`; the
instruction rule (`instructions.changed`) asks it which instruction files a git command that puts back what git tracks
(`git checkout .`, `git reset --hard`, `git stash`) may write over.

git is never run and no setting of the repository is followed: a folder can start a program through git (review 283).
`.git` is written by whoever works in the folder, an Agent too, so what is read here is hostile data: the bytes and
the entries read are bounded, no path taken from the index is opened, a pointer to a network place is not followed,
and nothing raises out. Anything odd is "cannot tell" (None), and the rule then asks.
"""

from __future__ import annotations

import hashlib
import os
import re
import struct
from collections.abc import Mapping
from typing import NamedTuple

MOST_BYTES = 32 * 1024 * 1024
"""The largest index read; a larger one cannot be told."""
MOST_ENTRIES = 500_000
"""The most entries walked; an index that says it holds more cannot be told."""
_SMALL = 64 * 1024  # a `.git` pointer, `commondir`, a setting file
_ELSEWHERE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")
"""Names that point git at another repository, work tree or index than the folder's own."""
_ODD_SETTINGS = re.compile(rb"worktree|include|objectformat|sparse|splitindex", re.IGNORECASE)
"""Settings that change which work tree, index or entry format git uses: where one is written, it cannot be told."""
_REQUIRED = frozenset({b"link", b"sdir"})  # extensions that move entries out of this file: a split or sparse index


class Tracked(NamedTuple):
    root: str               # the folder of the work tree; '' when no repository holds the folder
    paths: tuple[str, ...]  # what the index tracks, relative to `root`, with `/`


NOWHERE = Tracked("", ())


class _Odd(Exception):
    """Something in `.git` that is not as git writes it."""


def tracked(folder: str, environ: Mapping[str, str]) -> Tracked | None:
    """What the repository holding `folder` tracks; `NOWHERE` when no repository holds it; None when it cannot be
    told (`environ`: the names the command runs with, which may point git elsewhere)."""
    try:
        return _tracked(folder, environ)
    except (OSError, ValueError, _Odd):
        return None


def _tracked(folder: str, environ: Mapping[str, str]) -> Tracked | None:
    if any(environ.get(name) for name in _ELSEWHERE):
        return None
    root = os.path.abspath(folder)
    while not os.path.lexists(os.path.join(root, ".git")):
        if os.path.dirname(root) == root:
            return NOWHERE
        root = os.path.dirname(root)
    dot = os.path.join(root, ".git")
    if _linked(dot):
        return None
    gitdir = dot if os.path.isdir(dot) else _pointed(dot, "gitdir:", root)
    common = gitdir
    if os.path.lexists(os.path.join(gitdir, "commondir")):  # a work tree's own folder: its settings are shared
        common = _pointed(os.path.join(gitdir, "commondir"), "", gitdir)
    for settings in (os.path.join(common, "config"), os.path.join(gitdir, "config.worktree")):
        if os.path.lexists(settings) and _ODD_SETTINGS.search(_read(settings, _SMALL)):
            return None
    index = os.path.join(gitdir, "index")
    if _linked(index) or not os.path.isfile(index):
        return None  # no index: git's own reading falls back on what the last commit holds, which is not read here
    paths = paths_in(_read(index, MOST_BYTES))
    return None if paths is None else Tracked(root, paths)


def _linked(path: str) -> bool:
    return os.path.islink(path) or os.path.isjunction(path)


def _read(path: str, most: int) -> bytes:
    with open(path, "rb") as file:
        data = file.read(most + 1)
    if len(data) > most:
        raise _Odd(path)
    return data


def _pointed(path: str, label: str, start: str) -> str:
    """The folder a pointer file names (`gitdir: …` in a work tree's `.git`, a work tree's `commondir`), as git
    takes it, from `start` when relative; never a network place."""
    text = _read(path, _SMALL).decode("utf-8").strip()
    if not text.startswith(label) or "\n" in text:
        raise _Odd(path)
    named = text[len(label):].strip()
    whole = os.path.normpath(os.path.join(start, named))
    if not named or named.startswith(("\\\\", "//")) or whole.startswith(("\\\\", "//")) or _linked(whole):
        raise _Odd(path)
    if not os.path.isdir(whole):
        raise _Odd(path)
    return whole


def paths_in(data: bytes) -> tuple[str, ...] | None:
    """The paths a git index holds (versions 2, 3 and 4), relative and with `/`; None when the bytes are not an index
    as git writes it (its checksum included), hold more than `MOST_ENTRIES`, a folder left out (a sparse index), or
    move their entries into another file (a split index). A path that climbs, is absolute or holds `\\` or `:` is
    odd."""
    try:
        return _paths_in(data)
    except (struct.error, ValueError, IndexError, _Odd):
        return None


def _paths_in(data: bytes) -> tuple[str, ...]:
    if len(data) < 32 or data[:4] != b"DIRC":
        raise _Odd("not an index")
    if data[-20:] not in (hashlib.sha1(data[:-20]).digest(), bytes(20)):  # zeros: git's `index.skipHash`
        raise _Odd("the index's own checksum")
    version, count = struct.unpack(">II", data[4:12])
    if version not in (2, 3, 4) or count > MOST_ENTRIES:
        raise _Odd("version or count")
    at, previous, found = 12, b"", []
    for _ in range(count):
        mode = struct.unpack(">I", data[at + 24:at + 28])[0]
        (flags,) = struct.unpack(">H", data[at + 60:at + 62])
        name_at = at + 62 + (2 if flags & 0x4000 else 0)
        if flags & 0x4000 and version < 3:
            raise _Odd("extended flags")
        if version == 4:
            strip, name_at = _varint(data, name_at)
            end = data.index(b"\0", name_at)
            if strip > len(previous):
                raise _Odd("strip")
            name, at = previous[:len(previous) - strip] + data[name_at:end], end + 1
        else:
            end = data.index(b"\0", name_at)
            name = data[name_at:end]
            at += (name_at - at + len(name) + 8) & ~7
        if mode & 0o170000 == 0o040000:
            raise _Odd("a sparse folder")
        found.append(_path(name))
        previous = name
    if at > len(data) - 20:
        raise _Odd("past the end")
    while at + 8 <= len(data) - 20:
        signature, size = data[at:at + 4], struct.unpack(">I", data[at + 4:at + 8])[0]
        if signature in _REQUIRED or not signature[:1].isupper():
            raise _Odd("an extension that is not read")
        at += 8 + size
    if at != len(data) - 20:
        raise _Odd("an extension past the end")
    return tuple(found)


def _varint(data: bytes, at: int) -> tuple[int, int]:
    """git's offset number (`varint.c`)."""
    byte = data[at]
    at += 1
    value = byte & 127
    while byte & 128:
        if value > 1 << 32:
            raise _Odd("varint")
        byte = data[at]
        at += 1
        value = ((value + 1) << 7) | (byte & 127)
    return value, at


def _path(name: bytes) -> str:
    text = name.decode("utf-8")
    parts = text.split("/")
    if not text or "\\" in text or ":" in text or any(part in ("", ".", "..") for part in parts):
        raise _Odd("a path that is not plain")
    return text
