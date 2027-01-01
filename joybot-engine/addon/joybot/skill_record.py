"""What the Library recorded of a skill it wrote, and whether a folder on the disk still is that (`skill_digest`,
`as_recorded`). `library.py` writes the record and compares it at a Session's start; `skill_use.py` when a skill is used."""

from __future__ import annotations

import hashlib
import logging
import os
import stat
from dataclasses import dataclass
from pathlib import Path

from .system import is_link

log = logging.getLogger(__name__)

MAX_FILE = 1024 * 1024
MAX_FILES = 50
"""The shelf's own limits for a skill: the bytes of one file, and how many files."""
_PIECE = 64 * 1024


@dataclass(frozen=True)
class HeldSkill:
    """A skill in a Workspace's folder, or in a copy of it, that is not used (`skill_use.py`)."""

    workspace_id: int
    workspace: str
    skill: str  # by the name of its folder
    digest: str | None  # as the Library recorded it; None when it never did
    copy: str = ""  # the name of the copy it is in, "" for the folder itself


def skill_digest(skill: Path) -> str | None:
    """SHA-256 over every file's path and bytes in a skill folder. None when it is not a plain folder
    of plain files (a link or junction anywhere, a special file, or it cannot be read), and when it is
    past the shelf's own limits (`MAX_FILES` files, `MAX_FILE` bytes each): then it is changed, never an
    error. Read in pieces, so a file can cost no more than its limit."""
    skill = Path(skill)
    try:
        if is_link(skill) or not skill.is_dir():
            return None
        found: list[tuple[str, Path, int]] = []
        for here, folders, names in os.walk(skill, followlinks=False, onerror=_raise):
            for name in folders + names:
                if is_link(Path(here) / name):
                    return None
            for name in names:
                whole = Path(here) / name
                about = os.lstat(whole)
                if not stat.S_ISREG(about.st_mode):
                    return None
                if about.st_size > MAX_FILE or len(found) >= MAX_FILES:
                    log.warning("Library: a skill is past the shelf's limits: it counts as changed")
                    return None
                found.append((whole.relative_to(skill).as_posix(), whole, about.st_size))
        digest = hashlib.sha256()
        for relative, whole, size in sorted(found):
            name = relative.encode("utf-8")
            digest.update(len(name).to_bytes(8, "big") + name + size.to_bytes(8, "big"))
            read = 0
            with open(whole, "rb") as file:
                while read <= size:
                    piece = file.read(min(_PIECE, size + 1 - read))
                    if not piece:
                        break
                    read += len(piece)
                    if read > size:
                        return None  # it grew while being read
                    digest.update(piece)
            if read != size:
                return None  # it shrank while being read
        return digest.hexdigest()
    except (OSError, ValueError):
        return None


def _raise(error: OSError) -> None:
    raise error


def digest_of(files: dict[str, bytes]) -> str:
    digest = hashlib.sha256()
    for relative in sorted(files):
        name, data = relative.encode("utf-8"), files[relative]
        digest.update(len(name).to_bytes(8, "big") + name + len(data).to_bytes(8, "big") + data)
    return digest.hexdigest()


def as_recorded(skill: Path, digest: str, found: str | None) -> bool:
    """Whether a skill folder holds what the Library recorded; `found`: its `skill_digest` now. Line endings are no
    change: git's own checkout writes `\\r\\n` for `\\n` on Windows, or the other way."""
    if found is None or found == digest:
        return found == digest
    try:
        files = {one.relative_to(skill).as_posix(): one.read_bytes() for one in skill.rglob("*") if one.is_file()}
    except OSError:
        return False
    plain = {path: data.replace(b"\r\n", b"\n") for path, data in files.items()}
    return digest in (digest_of(plain), digest_of({path: data.replace(b"\n", b"\r\n") for path, data in plain.items()}))
