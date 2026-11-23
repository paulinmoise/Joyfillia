"""Earlier versions of the files in a Workspace's folder, and the files the Owner starred.

Before a file is changed, by an Agent's file tool or by the Owner from the Files panel, what it
held is kept. A version is the file as it was at that moment. Versions live in the data folder,
never in the Workspace's folder, so they do not show up among the Owner's files.

Only text files of a size the screen can show are kept, and only the last few of each.

The wall (ledger, 23 November 2026): before an Agent's terminal command runs in a Workspace's folder,
`keep_unsaved` keeps every text file there that is not in the folder's last save or changed since it,
as the folder's history tells (`history.py`). Whatever the command then does, by any spelling, the
Owner can bring the text back. A folder the history ignores whole (`node_modules`, `build/`) is not
kept; a file it ignores is, except one whose name says it holds secrets (`SECRETS`), which is left
out and counted. It stops at a budget of files and of CPU time, and says so.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import time
from dataclasses import dataclass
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
"""The most files the wall looks at before one command."""
MOST_CPU_SECONDS = 0.5
"""The most CPU time of this program the wall spends before one command."""
_NEVER = (".git", ".worktrees")
"""Never kept: the history itself, and the workers' copies."""


SECRETS = (".env", ".env.*", "*.pem", "*.key", "*.pfx", "*.p12", "id_rsa*", "id_ed25519*", "*.kdbx")
"""Names of files that hold secrets. The wall leaves such a file out when git ignores it, or when the
folder has no history to say (ledger, the orchestrator's answer on brief 085): a copy on the shelf would
be one more place the secret lies. Cost: such a file deleted by a command cannot be brought back."""


class BudgetEnded(Exception):
    """The wall stopped at its budget: some files were not looked at. Only its name is noted."""


class SecretsLeftOut(Exception):
    """The wall left out files that hold secrets. Only its name, and how many, are noted."""


def _holds_secrets(path: str) -> bool:
    name = path.rsplit("/", 1)[-1].lower()
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in SECRETS)


@dataclass(frozen=True)
class Kept:
    """What the wall did before one command."""

    kept: int          # versions kept now
    looked: int        # files looked at
    ended_early: bool  # the budget ended before every file was looked at
    left_out: int = 0  # files that hold secrets, not kept (`SECRETS`)


def _status(folder: str) -> list[tuple[str, bool]] | None:
    """The files of the folder not in its last save or changed since it, by the history: changed and new
    ones first, then those it ignores (each with True); never a folder it ignores whole. None when the folder has no
    history kept by itself, or one `history.py` will not use: every file then counts."""
    try:
        whole = _history._folder(folder)
        if not _history._kept(whole):
            return None
        listed = _history._text(_history._run(
            whole, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignored=matching", "--", "."))
    except Exception:
        return None
    changed, ignored, parts, at = [], [], listed.split("\0"), 0
    while at < len(parts):
        entry = parts[at]
        at += 1
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        if "R" in code or "C" in code:
            at += 1  # the name it had before
        if path.endswith("/") or "D" in code:
            continue
        (ignored if code == "!!" else changed).append(path)
    # The Owner's own files sit near the top; a tree of packages never saved sits deep.
    return [(path, False) for path in sorted(changed, key=lambda path: path.count("/"))] + [
        (path, True) for path in sorted(ignored, key=lambda path: path.count("/"))]


def _every_file(folder: str):
    for where, folders, names in os.walk(folder, followlinks=False):
        if os.path.samefile(where, folder):
            folders[:] = [name for name in folders if name not in _NEVER]
        for name in sorted(names):
            yield os.path.relpath(os.path.join(where, name), folder).replace("\\", "/"), True  # nothing says it is saved


def keep_unsaved(root: Path, workspace_id: int, folder: str) -> Kept:
    """The wall: keep a version of every text file of the folder that is not in its last save or changed
    since it, before a command runs. A file whose newest version holds the same bytes is not kept again.
    Stops after `MOST_FILES_LOOKED` files or `MOST_CPU_SECONDS` of CPU time (`ended_early`). A file git
    ignores, or any file of a folder without a history, whose name is in `SECRETS` is left out and
    counted (`left_out`)."""
    started = time.process_time()
    listed = _status(folder)
    names = iter(listed) if listed is not None else _every_file(folder)
    kept = looked = left_out = 0
    for name, ignored in names:
        if name.split("/", 1)[0] in _NEVER:
            continue
        if ignored and _holds_secrets(name):
            left_out += 1
            continue
        if looked >= MOST_FILES_LOOKED or time.process_time() - started > MOST_CPU_SECONDS:
            return Kept(kept=kept, looked=looked, ended_early=True, left_out=left_out)
        looked += 1
        try:
            kept += keep(root, workspace_id, folder, os.path.join(folder, name))
        except OSError:
            continue
    return Kept(kept=kept, looked=looked, ended_early=False, left_out=left_out)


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
