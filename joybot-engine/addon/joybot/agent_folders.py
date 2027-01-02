"""An Agent's own folder (brief 275, slice 3, step 3; the orchestrator's go of 30 November 2026).

An Agent's own chat, the Chief of Staff's too, works in a folder of its own: `<home>/Joyfillia/Agents/<agent id>`,
beside the Workspaces `/folders/new` makes in `<home>/Joyfillia`. Not the home folder, where a message could hand the
model Joyfillia's own files. The add-on makes it, labels it for Low (an Agent's commands start at Low and could not
write a single file there otherwise), and lists it for main in `/summary`, where main judges it like any folder. No
Workspace may be, hold or lie in `Agents` (own_places.by_agents_folders): its label would reach every Agent's folder.

The label goes on the very folder judged, held open (`low.label_low_held`, review 295): never through a link or a
junction put at its place in the meantime. It is put once per folder per run, and its answer counts: a folder there
but not labelled is listed without one, as is a folder that cannot be made, and both are tried again only when that
Agent's own chat asks (`listed(again=...)`), never on the poll.

The folder's name is the agent id: the engine's profile name (`hermes_cli/profiles.py` `_PROFILE_ID_RE`, lower case
letters, digits, `-` and `_`), so no separator, dot, drive or `..`. A name Windows keeps for a device (`con`, `nul`,
`com1`...) gets ` (Agent)` after it, which no id can hold, so it never clashes; the same rule on every system, so a
data folder moved between computers finds its folders. A folder is made only in `Agents` and only as a real folder:
a link, a junction or a file at its place, or `Agents` led elsewhere, gets no folder, never a followed one.

When a folder cannot be made the Agent is listed without one, and its chat cannot start: the window says so.

`hold` is the one way Joyfillia makes a folder of its own in `<home>/Joyfillia`, judges it and labels it. The Agents'
folders go through it here (`ensure`), a Mission's in task_folders.py (brief 406).
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from . import attach, low, own_places, system
from .low import label_low_held

AGENTS = low.AGENTS_PLACE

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

# The folder each Agent's label was put on this run, by identity (volume, file id): a folder deleted, or another put in
# its place, is not the one labelled, and is not ready until it is (review 295, findings 3 and 4).
_ready: dict[str, tuple[int, int]] = {}

# Whether this system has the labels at all (Windows). Elsewhere there is nothing to put, and a folder made is ready.
_LABELS = system.is_windows()


def home() -> Path:
    """The Owner's own folder, where `/folders/new` makes the Workspaces' folders too: the one `low.agents_place` is in."""
    return low.agents_place().parent.parent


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


def agents_folder() -> Path:
    """`<home>/Joyfillia/Agents`, the place of every Agent's own folder, as written (`low.agents_place`). own_places'
    rule keeps Workspaces away from it."""
    return low.agents_place()


def place(agent_id: Any) -> Path | None:
    """Where the Agent's own folder goes, by its real path (the home folder resolved, then `Joyfillia/Agents/<name>`),
    whether or not the folder is there or ready; None when it is no id the engine gives an Agent. It makes nothing.
    Main finds the Agent of a conversation whose folder was deleted by it (brief 275, step 4, part A)."""
    name = folder_name(agent_id)
    if name is None:
        return None
    return Path(os.path.realpath(home())).joinpath(*AGENTS, name)


def _same(one: Path, other: Path) -> bool:
    return os.path.normcase(str(one)) == os.path.normcase(str(other))


def _make(folder: Path) -> None:
    folder.mkdir(parents=True)


def _is_link(path: Path) -> bool:
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def _way_in_is_plain(folder: Path) -> bool:
    """Whether every folder between the home folder and `folder`, where it is there already, is a real folder at its own
    place: nothing is made through a link planted there."""
    real_home = Path(os.path.realpath(home()))
    step = home()
    for part in folder.relative_to(home()).parts[:-1]:
        step = step / part
        if os.path.lexists(step) and (_is_link(step) or not step.is_dir() or not _same(Path(os.path.realpath(step)), real_home / step.relative_to(home()))):
            return False
    return True


def _real_folder_at(folder: Path) -> Path | None:
    """`folder` by its real path, when it is a real folder at its own place in the home folder."""
    if _is_link(folder) or not folder.is_dir():
        return None
    real = Path(os.path.realpath(folder))
    return real if _same(real, Path(os.path.realpath(home())) / folder.relative_to(home())) else None


def _labelled(folder: Path, data: Path, identity: tuple[int, int]) -> bool:
    """The Low label put on `folder`, only while it is still the folder of that identity; nothing to put without labels."""
    if not _LABELS:
        return True
    try:
        return label_low_held(folder, data_folder=data, identity=identity) is True
    except Exception:
        return False


def _judged(
    folder: Path, data_folder: str | Path, *, act: bool, label: bool, known: tuple[int, int] | None
) -> tuple[Path, tuple[int, int]] | None:
    """What `hold` says of the folder that is there now."""
    real = _real_folder_at(folder)
    data = Path(os.path.realpath(data_folder))
    if real is None or _same(real, data) or data in real.parents or own_places.holds_own(real, data):
        return None
    identity = system.file_id(real)
    if identity is None:
        return None
    if label and known != identity and not (act and _labelled(real, data, identity)):
        return None
    return real, identity


def remove_empty(folder: Path) -> None:
    """Take away a folder Joyfillia made, only while it is empty. Never a link or a junction, never what one leads to,
    and never a folder with something in it."""
    try:
        if not system.is_link(folder):
            os.rmdir(folder)
    except OSError:
        pass  # not empty, in use or already gone: it stays as it is, and harms nothing


def hold(
    folder: Path, *, data_folder: str | Path, act: bool = True, new: bool = False, label: bool = True,
    known: tuple[int, int] | None = None,
) -> tuple[Path, tuple[int, int]] | None:
    """`folder`, a place in the home folder as written, made when it is not there, judged, and labelled for Low on the
    very folder judged: its real path and its identity. None when it may not be used: a link or a file at its place or
    on the way to it, a folder that is, holds or lies in Joyfillia's own files, a make or a label that fails.

    `act` off: nothing is made or labelled, so a folder passes only as the one `known`. `new`: only a folder made by
    this very call passes; one that is there already is left alone, and one made here and then refused is taken away
    again. `label` off: no label is put. `known`: the identity already labelled, not labelled again. Never raises."""
    made = False
    try:
        if not _way_in_is_plain(folder):
            return None
        if os.path.lexists(folder):
            if new:
                return None
        elif not act:
            return None
        else:
            try:
                _make(folder)
                made = True
            except FileExistsError:
                if new:
                    return None
                # Another make won (the poll and the chat at once): judged below like any folder found.
        held = _judged(folder, data_folder, act=act, label=label, known=known)
    except Exception:
        held = None  # a folder that cannot be judged is not used
    if held is None and made and new:
        remove_empty(folder)
    return held


def ensure(agent_id: Any, *, data_folder: str | Path, act: bool = True) -> Path | None:
    """The Agent's own folder, ready for its chat: made when it is not there, and labelled for Low once per run on the
    very folder judged, when `act` (`hold`). None when it is not ready: an id that is no Agent's, a link or a file in
    its place, `Joyfillia` or `Agents` led elsewhere, a folder that is or holds Joyfillia's own files, a make or a label
    that fails, or a folder not labelled this run while not `act`. Never raises."""
    name = folder_name(agent_id)
    if name is None:
        return None
    try:
        folder = agents_folder() / name
    except Exception:
        return None  # no home folder can be told: the Agent is listed without a folder
    held = hold(folder, data_folder=data_folder, act=act, known=_ready.get(agent_id))
    if held is None:
        return None
    real, _ready[agent_id] = held
    return real


def listed(data_folder: str | Path, again: str | None = None) -> list[dict[str, Any]]:
    """Every Agent the engine lists (`attach.agent_homes`: a live profile, and the first Agent), with its own folder, or
    None when it is not ready. A folder missing or not labelled is made and labelled at most once per Agent per run;
    `again`, the Agent whose own chat asks, is tried again, and only when the engine lists it."""
    answer = []
    for agent_id in attach.agent_homes(Path(data_folder)):
        folder = ensure(agent_id, data_folder=data_folder, act=agent_id not in _tried or agent_id == again)
        _tried.add(agent_id)
        answer.append({"id": agent_id, "folder": None if folder is None else str(folder)})
    return answer
