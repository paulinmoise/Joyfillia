"""The folder each Task of a Mission works in: where it is, its name, its making, and whether a folder is one of them
(brief 406).

`<home>/Joyfillia/Missions/Mission-5/1-Market-and-competitor-report`, one folder for each Task of the Plan and the
Review last: where a person finds the files their Agents made. It is outside the data folder, where no Agent may write
and no folder gets the Low label. Every hand-over of a Plan makes a Mission folder of its own, never one that is there
already: what stands there may be a link, or another Plan's files. So a Mission sent back gets `Mission-5-2`.

No name made here holds a space or any sign a shell splits or reads: the engine tells an Agent to start with
`cd $HERMES_KANBAN_WORKSPACE`, without quotes, and a model writes `> $HERMES_KANBAN_WORKSPACE/report.md` the same way.

A folder is made, judged and labelled the one way Joyfillia does it (`agent_folders.hold`). Only a Task's folder gets
the label; `Missions` and the Mission's folder stay at the normal level, so a command at Low can make nothing beside a
Task's folder.

board.py makes the folders and takes them back, guard.py asks whether a folder is one (`is_one`), stops a Task whose
folder became a link (`led_away`) and puts back one that is gone (`put_back`), and the dashboard asks before a Mission is
opened whether they can be made (`ready`). Who writes in one is own_places.py's rule (`task_verdict`).
"""

from __future__ import annotations

import os
import threading
import unicodedata
from collections.abc import Iterable, Sequence
from pathlib import Path

from . import low
from .agent_folders import hold, remove_empty
from .missions import NoTaskFolder

EARLIER_FOLDER = "joyfillia-tasks"
"""Where, beside the engine's boards, the Missions made before brief 406 have their Tasks' folders."""
REVIEW = "Review"
TITLE_MOST = 40
"""The most of a Task's title in its folder's name, in characters: a whole path on Windows has little room."""
MOST_ROUNDS = 99
"""The most folders one Mission gets: its first Plan, and one for each time it was sent back or its hand-over failed."""
CHECKING = "Checking"
"""The one folder `ready` makes and takes away again, by a fixed name: asking many times never leaves more than one."""

LED_AWAY = (
    "JoyBot: this Task's folder, {path}, has become a link to another folder, so the Task was not started and nothing "
    "was written. Remove the link, then start the work again from the Mission."
)

_ONE_CHECK = threading.Lock()


def _not_made() -> NoTaskFolder:
    return NoTaskFolder(
        f"Joyfillia could not make the folder for this Mission's work in {low.missions_place()}, "
        "so the Mission was not started."
    )


def _kept(char: str) -> bool:
    """Letters with the marks that belong to them, digits and `_`: no separator, no dot, no drive, nothing a shell
    splits or reads."""
    return char.isalnum() or char == "_" or unicodedata.category(char).startswith("M")


def folder_name(number: int, title: str) -> str:
    """`1-Market-and-competitor-report`. It starts with the number, so it is never empty, never a name Windows keeps
    for a device, and never another Task's."""
    words = "".join(char if _kept(char) else " " for char in unicodedata.normalize("NFC", title)).split()
    return f"{number}-{'-'.join(words)[:TITLE_MOST]}".rstrip("-")


def is_one(folder: Path, kanban_home: Path) -> bool:
    """Whether `folder`, by its real path, stands where Joyfillia makes a Task's folder: right inside a Mission's folder
    in `Missions`, or, for a Mission made before, right inside the earlier place. Which Task it was made for is the
    record's to say (`MissionBooks.task_folder`)."""
    real = folder.resolve()
    place, earlier = low.missions_place().resolve(), (kanban_home / "kanban" / EARLIER_FOLDER).resolve()
    return _same(real.parent.parent, place) or _same(real.parent, earlier)


def still_own(folder: str) -> bool:
    """Whether a recorded folder is still the folder that was made, or is gone: no link stands at it or on the way to it.
    It was recorded by its real path. A program at Low can empty its own Task's folder and turn it into a junction to
    another's (review 408, N7)."""
    return (_same(Path(os.path.realpath(folder)), Path(folder))
            and not os.path.islink(folder) and not os.path.isjunction(folder))  # one that leads to itself, too


def led_away(folder: str | None) -> str | None:
    """The words that stop a Task whose recorded folder in `Missions` is a link now, or is reached through one (brief
    407); None for any other, one made before brief 406 included."""
    place = low.missions_place()
    ours = folder and any(Path(folder).is_relative_to(one) for one in (place, os.path.realpath(place)))
    return LED_AWAY.format(path=folder) if ours and not still_own(folder) else None


def _same(one: Path, other: Path) -> bool:
    return os.path.normcase(str(one)) == os.path.normcase(str(other))


def make(mission_id: int, titles: Sequence[str], *, data_folder: str | Path) -> list[str]:
    """A new folder for each of those Tasks and one for the Review, in that order, by their real paths: all of them, or
    none and `NoTaskFolder`."""
    mission = _new_mission_folder(mission_id, data_folder)
    made: list[str] = []
    for number, title in enumerate([*titles, REVIEW], start=1):
        held = hold(mission / folder_name(number, title), data_folder=data_folder, new=True)
        if held is None:
            take_back(made)
            remove_empty(mission)
            raise _not_made()
        made.append(str(held[0]))
    return made


def _new_mission_folder(mission_id: int, data_folder: str | Path) -> Path:
    """The Mission's folder, made by this call, as written. A name that is taken, by whatever stands there, is passed
    over for the next one."""
    for number in range(1, MOST_ROUNDS + 1):
        folder = low.missions_place() / (f"Mission-{mission_id}" if number == 1 else f"Mission-{mission_id}-{number}")
        if os.path.lexists(folder):
            continue
        if hold(folder, data_folder=data_folder, new=True, label=False) is not None:
            return folder
        if not os.path.lexists(folder):
            break  # not taken meanwhile: it cannot be made here, and no other name would be
    raise _not_made()


def take_back(folders: Iterable[str]) -> None:
    """Remove the folders of a Plan that was not kept, and their Mission's, each only while it is empty."""
    gone = [Path(folder) for folder in folders]
    for folder in [*gone, *dict.fromkeys(folder.parent for folder in gone)]:
        remove_empty(folder)


def put_back(folder: str | None, *, data_folder: str | Path) -> None:
    """Make a Task's recorded folder again when it is gone, before the engine starts the Task and would make it without
    its label. Whatever stands there now is left as it is, and a folder of the earlier place is not touched."""
    if not folder:
        return
    place = low.missions_place()
    try:
        inside = Path(folder).relative_to(os.path.realpath(place))
    except ValueError:
        return  # not in `Missions`: made before brief 406
    if len(inside.parts) == 2 and ".." not in inside.parts:
        hold(place / inside, data_folder=data_folder, new=True)


def ready(workspaces: Iterable[tuple[str, str | None]], *, data_folder: str | Path) -> None:
    """Whether a Task's folder can be made and labelled here, asked before a Mission is opened and its Boss is paid to
    plan it: one is made and taken away again. `NoTaskFolder` when it cannot, or when one of the `workspaces`, each its
    name and its folder, has `Missions` or a folder in it as its own: its Agents would work among the Missions' files."""
    place = low.missions_place().resolve()
    for name, folder in workspaces:
        if folder and (_same(Path(folder).resolve(), place) or place in Path(folder).resolve().parents):
            raise NoTaskFolder(
                f"{name} keeps its files where Missions do their work, so no Mission can start. "
                "Move that Workspace to another folder."
            )
    with _ONE_CHECK:
        check = low.missions_place() / CHECKING
        # One left by a run that broke off is used again; a new one that fails is taken away by `hold` itself.
        held = hold(check, data_folder=data_folder, new=not os.path.lexists(check))
        if held is None:
            raise _not_made()
        remove_empty(held[0])
