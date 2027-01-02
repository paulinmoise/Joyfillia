"""What is in a Workspace's folder, for the Owner's own screens: the list of its files, one file to
read, and a file the Owner writes or changes himself.

Everything here stays inside the folder it is given. A path that leads out of it, by `..` or by a
link, is refused: these functions are reached from the app's screens, and must not become a way to
read or write the rest of the computer.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

from .folder import NOTES, NOTES_BESIDE, NOTES_MARK

MOST_FILES = 2000
"""A list is cut here. A folder with more says so."""
MOST_TEXT = 300_000
"""A file larger than this many bytes is not sent to be read on screen."""

# Folders nobody looks through by hand: tools keep their own things there.
_SKIPPED = frozenset({"node_modules", "__pycache__", "venv", "dist", "build", "target"})
_PICTURES = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".ico"})


def _stamp(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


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


def _is_notes_mark(path: Path) -> bool:
    """Whether `path`, from the Workspace's folder, is Joyfillia's own "this folder holds my notes" file:
    directly in a notes folder (`folder.py`, `NOTES_MARK`). The folder's name in any case, as Windows reads it."""
    notes = {NOTES.casefold(), NOTES_BESIDE.casefold()}
    return len(path.parts) == 2 and path.parts[0].casefold() in notes and path.name == NOTES_MARK


def list_files(folder: str) -> dict:
    """Every file in the folder and below it, by its path from the folder, newest change first.
    Hidden folders, tools' own folders and
    Joyfillia's mark of a notes folder are left out. Cut at MOST_FILES."""
    base = Path(folder)
    found: list[dict] = []
    more = False
    for here, folders, files in os.walk(base):
        folders[:] = sorted(name for name in folders if not name.startswith(".") and name not in _SKIPPED)
        for name in sorted(files):
            whole = Path(here) / name
            if _is_notes_mark(whole.relative_to(base)):
                continue
            if len(found) >= MOST_FILES:
                more = True
                break
            try:
                about = whole.stat()
            except OSError:
                continue  # gone, or not ours to read: it is not listed
            found.append({
                "path": whole.relative_to(base).as_posix(),
                "size": about.st_size,
                "changed_at": _stamp(about.st_mtime),
            })
        if more:
            break
    return {"folder": str(base), "files": found, "more": more}


def read_file(folder: str, path: object) -> dict:
    """One file, to read on screen. `text` is None for a picture, for a file that is not text, and
    for one too large to show; `kind` says which."""
    whole = _inside(folder, path)
    if not whole.is_file():
        raise LookupError("That file is not there any more.")
    about = whole.stat()
    answer = {
        "path": whole.relative_to(Path(folder).resolve()).as_posix(),
        "size": about.st_size,
        "changed_at": _stamp(about.st_mtime),
        "text": None,
    }
    if whole.suffix.lower() in _PICTURES:
        return {**answer, "kind": "picture"}
    if about.st_size > MOST_TEXT:
        return {**answer, "kind": "large"}
    try:
        return {**answer, "kind": "text", "text": whole.read_bytes().decode("utf-8")}
    except UnicodeDecodeError:
        return {**answer, "kind": "other"}


def write_file(folder: str, path: object, text: object, *, new: bool = False) -> dict:
    """Write a file the Owner typed. With `new`, a file that is already there is not replaced."""
    whole = _inside(folder, path)
    if not isinstance(text, str):
        raise ValueError("A file is written as text.")
    if len(text.encode("utf-8")) > MOST_TEXT:
        raise ValueError("That is too long to save from here.")
    if whole.is_dir():
        raise ValueError("There is a folder by that name.")
    if new and whole.exists():
        raise ValueError("There is already a file by that name.")
    whole.parent.mkdir(parents=True, exist_ok=True)
    whole.write_bytes(text.encode("utf-8"))
    return read_file(folder, path)
