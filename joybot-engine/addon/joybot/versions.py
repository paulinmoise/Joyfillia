"""Earlier versions of the files in a Workspace's folder, and the files the Owner starred.

Before a file is changed, by an Agent's file tool or by the Owner from the Files panel, what it
held is kept. A version is the file as it was at that moment. Versions live in the data folder,
never in the Workspace's folder, so they do not show up among the Owner's files.

Only text files of a size the screen can show are kept, and only the last few of each.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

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
