"""Earlier versions of the files in a Workspace's folder, and the files the Owner starred.

Before a file is changed, by an Agent's file tool or by the Owner from the Files panel, what it
held is kept. A version is the file as it was at that moment. Versions live in the data folder,
never in the Workspace's folder, so they do not show up among the Owner's files.

Only text files of a size the screen can show are kept, and only the last few of each.

The wall (ledger, 23 November 2026): before an Agent's terminal command runs in a Workspace's folder,
`keep_unsaved` keeps every text file there that is not in the folder's last save or changed since it,
as the folder's history tells (`history.py`). Whatever the command then does, by any spelling, the
Owner can bring the text back. A folder the history prints as one line (new, ignored, a history of its
own) is walked, except folders of packages and builds (`DEPENDENCIES`); a file whose name says it holds secrets
(`SECRETS`) is never kept. The newest change goes first, within a budget of files and of CPU time.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import stat
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from . import history as _history

MOST_VERSIONS = 20
MOST_BYTES = 300_000
_STARS_KEY = "stars:"


def _shelf(root: Path, workspace_id: int, path: str) -> Path:
    """Where the versions of one file are kept. `path` is the file's path from the Workspace's folder."""
    name = hashlib.sha1(path.replace("\\", "/").lower().encode("utf-8")).hexdigest()[:20]  # a name, not a secret
    return Path(root) / "versions" / str(int(workspace_id)) / name


def _kept(shelf: Path) -> list[Path]:
    return sorted(shelf.glob("*.txt")) if shelf.is_dir() else []


def keep(root: Path, workspace_id: int, folder: str, whole_path: str, *, now: datetime | None = None) -> bool:
    """Keep what the file holds now, before it is changed. True when a version was kept.

    Nothing is kept for a file that is not there yet, is outside the folder, is not text, is too
    large, or holds exactly what the newest kept version holds."""
    base, whole = Path(folder).resolve(), Path(whole_path).resolve()
    if base not in whole.parents or not whole.is_file():
        return False
    if whole.stat().st_size > MOST_BYTES:
        return False
    held = whole.read_bytes()
    try:
        held.decode("utf-8")
    except UnicodeDecodeError:
        return False
    shelf = _shelf(root, workspace_id, whole.relative_to(base).as_posix())
    kept = _kept(shelf)
    if kept and kept[-1].read_bytes() == held:
        return False
    shelf.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now(UTC)).astimezone(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    (shelf / f"{stamp}.txt").write_bytes(held)
    for old in _kept(shelf)[:-MOST_VERSIONS]:
        old.unlink(missing_ok=True)
    return True


MOST_FILES_LOOKED = 2000
"""The most files the wall reads before one step, for every Workspace it covers together."""
MOST_CPU_SECONDS = 0.5
"""The most CPU time of this program the wall spends before one step, for every Workspace together."""
MOST_LISTED = 20_000
"""The most files the wall lists, by name and time, before one step."""
_NEVER = (".worktrees",)
"""Never kept and not counted: the workers' copies."""

DEPENDENCIES = ("node_modules", ".venv", "venv", "__pycache__", ".git", "dist", "build", "target", ".next", ".cache")
"""Folders of packages, builds and histories, left out by name at any depth and counted: what is in them
is made again by a program, not written by the Owner (send back 1 of brief 085)."""

SECRETS = (".env", ".env.*", ".envrc", ".npmrc", ".netrc", ".pypirc", "*.pem", "*.key", "*.pfx", "*.p12", "*.ppk",
           "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*", "*.kdbx", "credentials*")
"""Names of files that hold secrets. The wall never keeps such a file, at any depth, whether or not git
ignores it, nor a link whose target has such a name: a copy on the shelf would be one more place the
secret lies. Cost: such a file deleted by a command cannot be brought back."""


class BudgetEnded(Exception):
    """The wall stopped at its budget: some files were not looked at. Only its name is noted."""


class SecretsLeftOut(Exception):
    """The wall left out files that hold secrets. Only its name, and how many, are noted."""


class FoldersLeftOut(Exception):
    """The wall left out folders of packages and builds (`DEPENDENCIES`). Only its name, and how many, are noted."""


@dataclass
class Budget:
    """What the walls of one step may still spend, shared when a step reaches several Workspaces."""

    files: int = field(default_factory=lambda: MOST_FILES_LOOKED)
    deadline: float = field(default_factory=lambda: time.process_time() + MOST_CPU_SECONDS)

    def spent(self) -> bool:
        return self.files <= 0 or time.process_time() > self.deadline


@dataclass(frozen=True)
class Kept:
    """What the wall did for one Workspace before one step."""

    kept: int                  # versions kept now
    looked: int                # files read
    ended_early: bool          # the budget, or the list, ended before every file was looked at
    left_out: int = 0          # files that hold secrets, not kept (`SECRETS`)
    folders_left_out: int = 0  # folders of packages and builds, not kept (`DEPENDENCIES`)


_ALREADY: dict[tuple[str, int, str], tuple[int, int]] = {}
"""Files the wall has read while this program runs, with the time and size they had: one that has not
changed since costs no read, so the budget reaches the other files in turn."""
_MOST_REMEMBERED = 200_000


def _holds_secrets(name: str) -> bool:
    name = name.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in SECRETS)


def _status(folder: str) -> tuple[list[str], list[str]] | None:
    """By the history, the files of the folder not in its last save or changed since it, and the folders
    it prints as one line (new, ignored, or a history of their own) for the wall to walk. None when the
    folder has no history kept by itself, or one `history.py` will not use: the whole folder is walked."""
    try:
        whole = _history._folder(folder)
        if not _history._kept(whole):
            return None
        listed = _history._text(_history._run(
            whole, "status", "--porcelain=v1", "-z", "--untracked-files=normal", "--ignored=matching", "--", "."))
    except Exception:
        return None
    files, folders, parts, at = [], [], listed.split("\0"), 0
    while at < len(parts):
        entry = parts[at]
        at += 1
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        if "R" in code or "C" in code:
            at += 1  # the name it had before
        if "D" in code:
            continue
        (folders if path.endswith("/") else files).append(path.rstrip("/"))
    return files, folders


@dataclass
class _Listing:
    """The files the wall may keep, with their time and size, and what it left out."""

    found: list[tuple[int, int, str]] = field(default_factory=list)  # (time, size, name from the folder)
    left_out: int = 0
    folders_left_out: int = 0
    cut: bool = False


def _left_out_folder(name: str, listing: _Listing) -> bool:
    parts = name.split("/")
    if parts[0] in _NEVER:
        return True
    if any(part in DEPENDENCIES for part in parts):
        listing.folders_left_out += 1
        return True
    return False


def _add(folder: str, name: str, listing: _Listing, budget: Budget) -> None:
    if len(listing.found) >= MOST_LISTED or budget.spent():
        listing.cut = True
        return
    whole = os.path.join(folder, name)
    try:
        facts = os.lstat(whole)
        if stat.S_ISLNK(facts.st_mode):
            if _holds_secrets(os.path.realpath(whole)):
                listing.left_out += 1
                return
            facts = os.stat(whole)
    except OSError:
        return
    if stat.S_ISREG(facts.st_mode):
        listing.found.append((facts.st_mtime_ns, facts.st_size, name))


def _walk(folder: str, start: str, listing: _Listing, budget: Budget) -> None:
    """Every file below `start` (a name from the folder, '' for the whole of it), past `DEPENDENCIES` and
    the workers' copies, links not followed."""
    waiting = [start]
    while waiting and not listing.cut:
        here = waiting.pop()
        try:
            with os.scandir(os.path.join(folder, here) if here else folder) as entries:
                for entry in entries:
                    name = f"{here}/{entry.name}" if here else entry.name
                    if entry.is_dir(follow_symlinks=False):
                        if not _left_out_folder(name, listing):
                            waiting.append(name)
                    elif _holds_secrets(entry.name):
                        listing.left_out += 1
                    else:
                        _add(folder, name, listing, budget)
        except OSError:
            continue


def keep_unsaved(root: Path, workspace_id: int, folder: str, *, budget: Budget | None = None) -> Kept:
    """The wall: keep a version of every text file of the folder that is not in its last save or changed
    since it, before a step runs. The folders git prints as one line are walked; `DEPENDENCIES` and
    `SECRETS` are left out and counted. The newest change goes first; a file unchanged since the wall last
    read it costs nothing, so every file is reached in turn. Stops when `budget` (shared by the walls of
    one step) is spent (`ended_early`)."""
    budget = budget if budget is not None else Budget()
    listing = _Listing()
    status = _status(folder)
    if status is None:
        _walk(folder, "", listing, budget)
    else:
        files, folders = status
        for name in files:
            if _left_out_folder(name, listing):
                continue
            if _holds_secrets(name):
                listing.left_out += 1
            else:
                _add(folder, name, listing, budget)
        for name in folders:
            if not _left_out_folder(name, listing):
                _walk(folder, name, listing, budget)
    listing.found.sort(reverse=True)  # the newest change first
    kept = looked = 0
    for changed, size, name in listing.found:
        known = (str(root), int(workspace_id), name)
        if _ALREADY.get(known) == (changed, size):
            continue
        if budget.spent():
            return Kept(kept, looked, True, listing.left_out, listing.folders_left_out)
        budget.files -= 1
        looked += 1
        try:
            kept += keep(root, workspace_id, folder, os.path.join(folder, name))
        except OSError:
            continue
        if len(_ALREADY) >= _MOST_REMEMBERED:
            _ALREADY.clear()
        _ALREADY[known] = (changed, size)
    return Kept(kept, looked, listing.cut, listing.left_out, listing.folders_left_out)


def _when(name: str) -> str:
    """A version's file name as a UTC time."""
    return datetime.strptime(name, "%Y%m%dT%H%M%S%fZ").replace(tzinfo=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def listed(root: Path, workspace_id: int, path: object) -> list[dict]:
    """The earlier versions of one file, newest first: an id, when it was kept, and its size."""
    if not isinstance(path, str) or not path.strip():
        raise ValueError("Say which file.")
    return [
        {"id": kept.stem, "at": _when(kept.stem), "size": kept.stat().st_size}
        for kept in reversed(_kept(_shelf(root, workspace_id, path.strip())))
    ]


def read(root: Path, workspace_id: int, path: object, version: object) -> dict:
    """One earlier version, to read."""
    if not isinstance(path, str) or not path.strip():
        raise ValueError("Say which file.")
    # The id is one of our own file names: digits and two letters, nothing that could be a path.
    if not isinstance(version, str) or not version.replace("T", "").replace("Z", "").isdigit():
        raise ValueError("Say which version.")
    kept = _shelf(root, workspace_id, path.strip()) / f"{version}.txt"
    if not kept.is_file():
        raise LookupError("That version is not kept any more.")
    return {"id": version, "at": _when(version), "text": kept.read_bytes().decode("utf-8")}


def stars(setting: str | None) -> list[str]:
    """The starred files of a Workspace, from what the store keeps."""
    try:
        found = json.loads(setting or "[]")
    except ValueError:
        return []
    return [path for path in found if isinstance(path, str)] if isinstance(found, list) else []


def stars_key(workspace_id: int) -> str:
    return f"{_STARS_KEY}{int(workspace_id)}"


def starred(now: list[str], path: object, on: object) -> list[str]:
    """The list with `path` starred or not. Refused in words when it is not a file's path from the folder."""
    if not isinstance(path, str) or not path.strip() or path.strip().startswith(("/", "\\")) or ".." in path.replace("\\", "/").split("/"):
        raise ValueError("Say which file.")
    if not isinstance(on, bool):
        raise ValueError("A file is starred or it is not.")
    name = path.strip().replace("\\", "/")
    rest = [other for other in now if other != name]
    return sorted([*rest, name]) if on else rest
