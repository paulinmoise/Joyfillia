"""What is so about the skills the Library wrote into a Workspace's folder: the one reading of them, why an item's
skill is not used, and the taking away of what the Library wrote, which acts only on what was read (brief 370).

`library.py` alone calls it: `Library.trusted_folder` trusts the folder only while the reading is whole (`trusted`),
and `Library.states` gives the screen, for each added item, who uses it or why nobody does. Both come from the one
`read`, so the shelf never says of a skill what the trust does not say, and the screen decides nothing. It also says
when an added item's saved prompt was deleted since (`prompts_gone`). Only
`take_away` and `unlink_inside` change the folder: for `Library.remove`, and a design pack that is replaced.
"""

from __future__ import annotations

import os
import stat
import uuid
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from . import system
from .shown import visible
from .skill_record import as_recorded

SAME, CHANGED, GONE, UNREADABLE = "same", "changed", "gone", "unreadable"
"""What a recorded skill's folder is now."""

WHYS = ("no-folder", "gone", "changed", "unreadable", "others", "neighbour", "not-added", "no-members", "no-history",
        "inside-history", "prompt-gone")
"""Every reason `ItemState.why` gives; each has its sentence in the app's `i18n/en/library.ts`."""

MOST_NAMES = 3


@dataclass(frozen=True)
class Reading:
    """The skills' folders of one Workspace, as they are now."""

    skills: dict[str, str]
    """Each recorded skill: SAME, CHANGED, GONE or UNREADABLE."""
    others: tuple[str, ...] = ()
    """What else is there, as paths from the Workspace's folder."""
    unreadable: bool = False
    """Something on the way is a link, is not a folder, or cannot be read."""
    now: dict[str, str] = field(default_factory=dict)
    """The hash of each skill that is CHANGED."""

    @property
    def trusted(self) -> bool:
        """The rule: the recorded skills and nothing else, each as it was recorded."""
        return bool(self.skills) and not self.others and not self.unreadable and set(self.skills.values()) == {SAME}


@dataclass(frozen=True)
class ItemState:
    used_by: tuple[str, ...] = ()
    """The Agents that use its skill from their next conversation. Empty for an item with no skill."""
    why: str | None = None
    """Why no Agent uses its skill, or that its saved prompt is not there (`WHYS`), or None."""
    names: tuple[str, ...] = ()
    """What is in the way, at most MOST_NAMES, as it can be shown."""
    more: int = 0
    """How many more there are than `names`."""
    skill: str | None = None
    """The item's own skill folder, from the Workspace's folder. None for an item that has none of its own."""
    seen: str | None = None
    """The hash of its skill when it was changed: what a question to remove it was drawn from."""

    def as_dict(self) -> dict:
        return {**asdict(self), "used_by": list(self.used_by), "names": list(self.names)}


def read(base: Path, recorded: dict[str, str], digest: Callable[[Path], str | None], *,
         places: tuple[tuple[str, str], tuple[str, str]]) -> Reading:
    """Read the skills' folders under `base`. `recorded`: each skill the Library wrote, to its hash. `digest`: the
    hash of a skill's folder now, None when it cannot be taken. `places`: where the Library writes skills, and the
    engine's second skills folder. Never raises: what cannot be read is said to be so."""
    main, second = places
    broken = Reading(dict.fromkeys(recorded, UNREADABLE), unreadable=True)
    try:
        if any(system.is_link(base / top) for top in (main[0], second[0])):
            return broken
        others: list[str] = []
        beside = base.joinpath(*second)
        if os.path.lexists(beside):
            if system.is_link(beside) or not beside.is_dir():
                return broken
            others += ["/".join([*second, entry.name]) for entry in beside.iterdir()]
        folder = base.joinpath(*main)
        if not os.path.lexists(folder):
            return Reading(dict.fromkeys(recorded, GONE), tuple(sorted(others)))
        if system.is_link(folder) or not folder.is_dir() or not folder.resolve().is_relative_to(base.resolve()):
            return broken
        present = {entry.name for entry in folder.iterdir()}
        others += ["/".join([*main, name]) for name in present - set(recorded)]
        skills: dict[str, str] = {}
        now: dict[str, str] = {}
        for name, wrote in recorded.items():
            if name not in present:
                skills[name] = GONE
                continue
            found = digest(folder / name)
            skills[name] = UNREADABLE if found is None else SAME if as_recorded(folder / name, wrote, found) else CHANGED
            if skills[name] == CHANGED:
                now[name] = found
        return Reading(skills, tuple(sorted(others)), now=now)
    except OSError:
        return broken


def why_no_history(base: Path) -> str | None:
    """Why `base` keeps no history of its own, None when it does. "no-history": one can be started. "inside-history": a
    folder around it keeps one, and then none is started (`history.py`)."""
    if (base / ".git").exists():
        return None
    return "inside-history" if any(os.path.exists(above / ".git") for above in base.parents) else "no-history"


def prompts_gone(added: list[str], shelf: Mapping[str, Any], saved_words: set[str]) -> set[str]:
    """The added prompt items of which a prompt is no longer saved. A prompt is known by its words, which nobody can
    edit: one that was renamed is still there."""
    return {ident for ident in added if ident in shelf and shelf[ident].kind == "prompt"
            and any(words.strip() not in saved_words for _, words in shelf[ident].prompts)}


def _named(why: str, names: list[str]) -> dict:
    return {"why": why, "names": tuple(visible(name) for name in names[:MOST_NAMES]), "more": max(0, len(names) - MOST_NAMES)}


def why_not(reading: Reading, skill: str, *, members: bool, history: str | None,
            called: Callable[[str], str]) -> dict:
    """Why no Agent uses the recorded `skill`: the fields of `ItemState` that say it, `why` None when they do. What
    is wrong with the skill itself comes first, for it is what taking it off mends. `history`: why the folder
    keeps none (`why_no_history`), for the engine looks for a folder's skills only there. `called`: a skill's name as
    the shelf has it."""
    itself = reading.skills.get(skill, GONE)
    if itself != SAME:
        return {"why": itself}
    if reading.others:
        return _named("others", list(reading.others))
    if reading.unreadable or UNREADABLE in reading.skills.values():
        return {"why": "unreadable"}
    apart = sorted(name for name, state in reading.skills.items() if state != SAME)
    if apart:
        return _named("neighbour", [called(name) for name in apart])
    if not members:
        return {"why": "no-members"}
    return {"why": history}


def states(added: list[str], owners: dict[str, str], reading: Reading | None, shelf: Mapping[str, Any],
           members: tuple[str, ...], *, history: str | None, gone_prompts: set[str],
           skills_at: tuple[str, ...]) -> dict[str, dict]:
    """For each added item its `ItemState`, as a dict. `owners`: each recorded skill to the item it came with.
    `reading` is None when the Workspace's folder is not there. An item that brings another item's skill (a kit) is
    told that skill's state, and has no skill of its own."""

    def called(skill: str) -> str:
        owner = shelf.get(owners.get(skill, skill))
        return owner.name if owner is not None else skill

    def of_skill(skill: str) -> dict:
        if skill not in owners:
            return _named("not-added", [called(skill)])
        if reading is None:
            return {"why": "no-folder"}
        told = why_not(reading, skill, members=bool(members), history=history, called=called)
        return {**told, "used_by": () if told["why"] else members}

    own = {owner: skill for skill, owner in owners.items()}
    found: dict[str, dict] = {}
    for ident in added:
        told: dict = {}
        if ident in gone_prompts:
            told = {"why": "prompt-gone"}
        elif ident in own:
            skill = own[ident]
            told = {**of_skill(skill), "skill": "/".join([*skills_at, skill]),
                    "seen": reading.now.get(skill) if reading is not None else None}
        elif ident in shelf and shelf[ident].skills:
            each = [of_skill(skill) for skill in shelf[ident].skills]
            told = next((one for one in each if one["why"]), each[0])
        found[ident] = ItemState(**told).as_dict()
    return found


# ── taking a skill away ─────────────────────────────────────────────────────

CANNOT_CHECK = ("Nothing was removed. {path} holds a link, a very large file, or something that cannot be read. "
                "Look at that folder yourself first.")
CANNOT_MOVE = "Nothing was removed. {path} could not be moved. Close any program that has it open, and try again."
MOVED = ("Nothing was deleted, but {path} was changed while it was being removed and could not be put back. "
         "It is in {place}.")


class Changed(Exception):
    """The skill is not what may be taken away. `now`: the hash of what is there."""

    def __init__(self, now: str) -> None:
        super().__init__("the skill was changed")
        self.now = now


def _plain_way(base: Path, at: tuple[str, ...]) -> bool:
    """Whether every folder of the way to the skills is a folder and no link."""
    here = base
    for part in at:
        here = here / part
        if os.path.lexists(here) and (system.is_link(here) or not here.is_dir()):
            return False
    return True


def take_away(base: Path, at: tuple[str, ...], skill: str, digest: Callable[[Path], str | None], *,
              wrote: str, seen: str | None) -> str | None:
    """Take the skill's folder `base/at/skill` away, only while it is what the Library `wrote` (`as_recorded`), or
    its hash is the one the question showed (`seen`). `Changed` when it is another; ValueError, in words, when it cannot be read or moved,
    or a link is on the way or inside. Then nothing was deleted.

    It is first moved to a new name beside the skills' folder, where no Agent looks for a skill, and read again
    there: what was written or put in its place since the first look goes back, and what cannot go back is said with
    its place. The delete (`system.remove_tree`) follows no link. The answer is the place of what could not be
    deleted, or None. A folder that is not there is nothing to take away."""
    def may_go(folder: Path, now: str) -> bool:
        return now == seen or as_recorded(folder, wrote, now)

    path, whole = "/".join([*at, skill]), base.joinpath(*at, skill)
    if not _plain_way(base, at):
        raise ValueError(CANNOT_CHECK.format(path="/".join(at)))
    if not os.path.lexists(whole):
        return None
    now = digest(whole)
    if now is None:
        raise ValueError(CANNOT_CHECK.format(path=path))
    if not may_go(whole, now):
        raise Changed(now)
    aside = base.joinpath(*at[:-1], f".{skill}.removed-{uuid.uuid4().hex[:8]}")
    place = "/".join([*at[:-1], aside.name])
    try:
        os.rename(whole, aside)
    except OSError:
        raise ValueError(CANNOT_MOVE.format(path=path)) from None
    now = digest(aside) if _plain_way(base, at) else None
    if now is None or not may_go(aside, now):
        try:
            if os.path.lexists(whole):
                raise FileExistsError(path)  # made again since: neither is written over
            os.rename(aside, whole)
        except OSError:
            raise ValueError(MOVED.format(path=path, place=place)) from None
        raise ValueError(CANNOT_CHECK.format(path=path)) if now is None else Changed(now)
    try:
        system.remove_tree(aside)
    except OSError:
        return place  # said to the person: no Agent finds it there
    return None


# ── inside the folder, never through a link ─────────────────────────────────


def plain_folder(base: Path, parts: list[str], *, make: bool) -> Path | None:
    """`base/parts...` as a plain folder inside `base`, made when `make`. None when any part of the way
    is a link, a file, or not inside: nothing is written through a link."""
    here = base
    for part in parts:
        here = here / part
        if os.path.lexists(here):
            if system.is_link(here) or not here.is_dir():
                return None
        elif make:
            here.mkdir()
        else:
            return None
    try:
        if not here.resolve().is_relative_to(base.resolve()):
            return None
    except OSError:
        return None
    return here


def unlink_inside(base: Path, parents: list[str], name: str) -> bool:
    """Delete `base/parents.../name`, only while every parent is a real folder and the file a plain file at
    the moment of the delete. Where the system allows it, each folder is opened refusing a link and the
    file is deleted through that handle, so a folder swapped for a link in between is not followed.
    False, and nothing deleted, otherwise."""
    can_hold = os.unlink in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")
    if not can_hold:
        where = plain_folder(base, parents, make=False)
        if where is None or system.is_link(where / name) or not (where / name).is_file():
            return False
        try:
            if not (where / name).resolve().is_relative_to(base.resolve()):
                return False
            (where / name).unlink()
            return True
        except OSError:
            return False
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    try:
        handle = os.open(base, os.O_RDONLY | os.O_DIRECTORY)
    except OSError:
        return False
    try:
        for part in parents:
            inner = os.open(part, flags, dir_fd=handle)
            os.close(handle)
            handle = inner
        if not stat.S_ISREG(os.stat(name, dir_fd=handle, follow_symlinks=False).st_mode):
            return False
        os.unlink(name, dir_fd=handle)
        return True
    except OSError:
        return False
    finally:
        os.close(handle)
