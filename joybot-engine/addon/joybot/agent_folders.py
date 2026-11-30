"""An Agent's own folder (brief 275, slice 3, step 3; the orchestrator's go of 30 November 2026).

An Agent's own chat, the Chief of Staff's too, works in a folder of its own: `<home>/Joyfillia/Agents/<agent id>`,
beside the Workspaces `/folders/new` makes in `<home>/Joyfillia`. Not the home folder, where a message could hand the
model Joyfillia's own files. The add-on makes it, labels it for Low as a Workspace's folder is (`low.label_low`: an
Agent's commands start at Low and could not write a single file there otherwise), and lists it for main in `/summary`,
where main judges it like any folder.

The folder's name is the agent id: the engine's profile name (`hermes_cli/profiles.py` `_PROFILE_ID_RE`, lower case
letters, digits, `-` and `_`), so no separator, dot, drive or `..`. A name Windows keeps for a device (`con`, `nul`,
`com1`...) gets ` (Agent)` after it, which no id can hold, so it never clashes; the same rule on every system, so a
data folder moved between computers finds its folders. A folder is made only in `Agents` and only as a real folder:
a link, a junction or a file at its place, or `Agents` led elsewhere, gets no folder, never a followed one.

When a folder cannot be made the Agent is listed without one, and its chat cannot start: the window says so.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from . import attach, own_places
from .low import label_low

AGENTS = ("Joyfillia", "Agents")

_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
_DIGITS = "0123456789¹²³"
_KEPT = frozenset(
    {"con", "prn", "aux", "nul", "conin$", "conout$"}
    | {f"{port}{digit}" for port in ("com", "lpt") for digit in _DIGITS}
)

# The Agents whose folder this run has tried to make: at most once each per run (the orchestrator's rule for a read
# that writes). A folder made is found again without a write; one that could not be made is tried again next run, or
# when that Agent's own chat asks for it (`listed(again=...)`, a person's click; the orchestrator's ruling of
# 30 November 2026), never on the poll.
_tried: set[str] = set()


def home() -> Path:
    """The Owner's own folder, where `/folders/new` makes the Workspaces' folders too."""
    return Path.home()


def spelled(name: str) -> str:
    """The folder's name for `name`: itself, or `<name> (Agent)` when Windows keeps the name for a device, or would drop
    its end (a dot or a space)."""
    if name.casefold() in _KEPT or name != name.rstrip(". "):
        return f"{name} (Agent)"
    return name


def folder_name(agent_id: Any) -> str | None:
    """The folder's name for an agent id, or None when it is no id the engine gives an Agent."""
    if not isinstance(agent_id, str) or not (agent_id == "default" or _ID.fullmatch(agent_id)):
        return None
    return spelled(agent_id)


def _agents() -> Path:
    return home().joinpath(*AGENTS)


def _same(one: Path, other: Path) -> bool:
    return os.path.normcase(str(one)) == os.path.normcase(str(other))


def _make(folder: Path) -> None:
    folder.mkdir(parents=True)


def _is_link(path: Path) -> bool:
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def _way_in_is_plain() -> bool:
    """Whether `Joyfillia` and `Agents`, where they are already, are real folders at their own place: nothing is made
    through a link planted there."""
    real_home = Path(os.path.realpath(home()))
    step = home()
    for part in AGENTS:
        step = step / part
        if os.path.lexists(step) and (_is_link(step) or not step.is_dir() or not _same(Path(os.path.realpath(step)), real_home / step.relative_to(home()))):
            return False
    return True


def _real_folder_at(folder: Path, agents: Path) -> Path | None:
    """`folder` when it is a real folder at its own place in `Agents`, itself at its own place in the home folder."""
    if _is_link(folder) or not folder.is_dir():
        return None
    real = Path(os.path.realpath(folder))
    expected = Path(os.path.realpath(home())).joinpath(*AGENTS) / folder.name
    return real if _same(real, expected) and _same(real.parent, Path(os.path.realpath(agents))) else None


def ensure(agent_id: Any, *, data_folder: str | Path, make: bool = True) -> Path | None:
    """The Agent's own folder, made and labelled for Low when it is not there (and `make`). None when it cannot be: an
    id that is no Agent's, a link or a file in its place, `Agents` led elsewhere, a folder that is or holds Joyfillia's
    own files, or a make that fails. Never raises."""
    name = folder_name(agent_id)
    if name is None:
        return None
    try:
        agents = _agents()
        folder = agents / name
        made = False
        if not _way_in_is_plain():
            return None
        if not os.path.lexists(folder):
            if not make:
                return None
            _make(folder)
            made = True
        real = _real_folder_at(folder, agents)
        data = Path(os.path.realpath(data_folder))
        if real is None or _same(real, data) or data in real.parents or own_places.holds_own(real, data):
            return None
        if made:
            try:
                label_low(real, data_folder=data)
            except Exception:
                pass  # like a Workspace's folder: kept; the Agent's commands then cannot write there, and say so
        return real
    except Exception:
        return None


def listed(data_folder: str | Path, again: str | None = None) -> list[dict[str, Any]]:
    """Every Agent the engine lists (`attach.agent_homes`: a live profile, and the first Agent), with its own folder, or
    None when it has none. A folder missing is made at most once per Agent per run; `again`, the Agent whose own chat
    asks, is tried again, and only when the engine lists it."""
    answer = []
    for agent_id in attach.agent_homes(Path(data_folder)):
        folder = ensure(agent_id, data_folder=data_folder, make=agent_id not in _tried or agent_id == again)
        _tried.add(agent_id)
        answer.append({"id": agent_id, "folder": None if folder is None else str(folder)})
    return answer
