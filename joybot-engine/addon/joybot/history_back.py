"""Whether saved files may go back into a folder: what would change, and every reason to refuse before a byte is
written. `history` is its one caller: it starts git, hands in what git printed, and writes only after each check here
passed (`history._go_to`). Nothing here starts git or writes a file; the disk is only looked at.

Why these are asked here and not left to git: git's own write replaces, without a word, a file the history leaves out,
and a folder that holds one (brief 385, tried on git 2.56)."""

from __future__ import annotations

import ntpath
import os
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import PureWindowsPath

from . import shown, system
from .folder import is_junction

_NO_FILE, _LINK, _OWN_HISTORY = "000000", "120000", "160000"
_BLOCK = 4096
"""What a file takes on the disk at the least."""
_ROOM_LEFT = 16 * 1024 * 1024
"""The room a disk still has after the files came back."""
NAMED = 5
"""The most names a question or a sentence says of many files; the rest are counted."""

NOT_PLAIN = "It holds a name Joyfillia will not write, so nothing was changed: {}."
NOT_ON_WINDOWS = "It holds a name Windows cannot write, so nothing was changed: {}."
LINK_OUT = "It holds a link that leads outside the folder, so nothing was changed: {}."
IN_THE_WAY = "Something in the folder is in the way, so nothing was changed: {}. Move or rename it, then try again."
LOST = "The folder's history no longer holds all of it, so nothing was changed. Missing: {}."
NO_ROOM = "There is not enough room on this disk: it needs {} MB. Nothing was changed."

SAVE_FIRST = "Save or undo what changed first, then bring this back."
NOT_SAVED = "This file holds a change that is not saved, so nothing was changed: {}. Save or undo it, then bring this back."
NEWER_SAVE = "A newer save was made since you were asked, so nothing was changed. Look again, then bring this back."
OPEN = "A file is open in another program, so nothing was changed: {}. Close it, then try again."
OWN_RULES = ("This folder's history has rules in .git/info/attributes that change files as they are written. "
             "Joyfillia brings nothing back until they are removed.")
SAVED_AGAIN = "{} of them {} saved again since, so nothing was changed. Look again, then bring this back."
PART_WAY = ("It stopped part-way. Nothing is lost: what came back is under Not saved yet. "
            "Use Undo all, then bring this back again.")
NOT_IN_LIST = ("Every file came back. Another program was changing the folder's history, so your next Save will miss what the "
               "folder leaves out today: {}.")
NOT_NOW = "This was not brought back: something in the folder changed just now. Look under Not saved yet, then try again."


@dataclass(frozen=True)
class Change:
    """One file (or link) that differs: its path, what the folder holds now and what it is to hold, each as git's mode
    and id. No file is the mode `000000`."""

    path: str
    mode: str
    held: str
    to_mode: str
    to: str

    @property
    def is_there(self) -> bool:
        return self.mode != _NO_FILE

    @property
    def stays(self) -> bool:
        return self.to_mode != _NO_FILE


def differences(printed: bytes) -> dict[str, list[Change]]:
    """What `diff-tree --stdin -r -z --no-renames --raw` printed: the changes, by the id each part begins with."""
    found: dict[str, list[Change]] = {}
    parts = iter(printed.decode("utf-8", "surrogateescape").split("\0"))
    changes: list[Change] = []
    for part in parts:
        if part.startswith(":"):
            mode, to_mode, held, to, _ = part[1:].split(" ")
            changes.append(Change(next(parts), mode, held, to_mode, to))
        elif part:
            changes = found.setdefault(part, [])
    return found


def on_top(took: Iterable[Change], since: Iterable[Change]) -> tuple[list[Change], int]:
    """What bringing back the files of one Undo all changes in the folder as it is saved now, and how many of them were
    saved again since. `took`: from the save it went back to, to what it took away. `since`: from the last save, to
    that same save. A file saved since just as it was undone changes nothing and is not counted."""
    now = {one.path: one for one in since}
    changing, again = [], 0
    for one in took:
        saved = now.get(one.path)
        mode, held = (saved.mode, saved.held) if saved else (one.mode, one.held)
        if (mode, held) != (one.to_mode, one.to):
            changing.append(Change(one.path, mode, held, one.to_mode, one.to))
            again += saved is not None
    return changing, again


def without_own(changing: Iterable[Change], standing: Iterable[str] = ()) -> tuple[list[Change], list[str]]:
    """The changes outside every folder that has a history of its own, and the names of those folders: one a save names,
    and one of those `standing` in the folder now where a change would go. Such a folder is left as it is: its files were
    never in the save, or the save's files lay there before it did."""
    given = list(changing)
    own = {one.path for one in given if _OWN_HISTORY in (one.mode, one.to_mode)}
    own.update(name for name in standing if any(
        os.path.normcase(f"{one.path}/").startswith(os.path.normcase(f"{name}/")) for one in given))
    places = {os.path.normcase(name) for name in own}

    def under(path: str) -> bool:
        parts = path.split("/")
        return any(os.path.normcase("/".join(parts[:depth])) in places for depth in range(1, len(parts) + 1))

    return [one for one in given if not under(one.path)], sorted(own)


# ── reasons to refuse, each in a sentence that names the file ────────────────


def _not_plain(path: str) -> bool:
    return any(part in ("", ".", "..") or part.lower() == ".git" for part in path.split("/"))


def _not_on_windows(path: str) -> bool:
    """Whether Windows cannot write this name: a letter it keeps for itself, a dot or a blank at the end, a device."""
    reserved = getattr(ntpath, "isreserved", None) or (lambda part: PureWindowsPath(part).is_reserved())  # 3.13 or later
    return any(re.search(r'[\\:*?"<>|\x00-\x1f]', part) or part[-1:] in (".", " ") or reserved(part)
               for part in path.split("/"))


def refuse_names(changing: Iterable[Change], *, windows: bool) -> None:
    for one in changing:
        if _not_plain(one.path):
            raise ValueError(NOT_PLAIN.format(named(one.path)))
        if windows and one.stays and _not_on_windows(one.path):
            raise ValueError(NOT_ON_WINDOWS.format(named(one.path)))


def links(changing: Iterable[Change]) -> list[str]:
    """The ids of the links that would be written; what each holds is where it leads."""
    return list(dict.fromkeys(one.to for one in changing if one.to_mode == _LINK))


def refuse_links(changing: Iterable[Change], leads: dict[str, bytes]) -> None:
    """A link that leads out of the folder, or that cannot be told. It may climb only at its start, where each step up
    is a real folder of the save; after a name, a step up could start from where another link leads."""
    for one in changing:
        if one.to_mode != _LINK:
            continue
        text = leads[one.to].decode("utf-8", "surrogateescape")
        steps = text.split("/")
        climbs = next((number for number, step in enumerate(steps) if step != ".."), len(steps))
        rest = [step.lower() for step in steps[climbs:]]
        if (not text or text.startswith("/") or "\\" in text or ":" in text or "\0" in text
                or climbs > one.path.count("/") or ".." in rest or ".git" in rest):
            raise ValueError(LINK_OUT.format(named(one.path)))


def refuse_in_the_way(folder: str, changing: Iterable[Change]) -> None:
    """Something not among the changes stands where a file or a folder must go: a file the history leaves out, one made
    a moment ago, or one of a newer save. A folder that must become a file may hold only what is taken away."""
    given = list(changing)
    going = {os.path.normcase(one.path) for one in given if one.is_there and not one.stays}

    def refuse(path: str) -> None:
        if os.path.normcase(path) not in going:
            raise ValueError(IN_THE_WAY.format(named(path)))

    looked: set[str] = set()
    for one in given:
        if not one.stays:
            continue
        parts = one.path.split("/")
        for depth in range(1, len(parts)):
            above = "/".join(parts[:depth])
            whole = os.path.join(folder, *parts[:depth])
            if above not in looked and os.path.lexists(whole) and not _a_folder(whole):
                refuse(above)
            looked.add(above)
        whole = os.path.join(folder, *parts)
        if one.is_there or not os.path.lexists(whole):
            continue  # what is there is compared with the last save by its bytes (`history._go_to`)
        if not _a_folder(whole):
            refuse(one.path)
            continue
        for here, folders, files in os.walk(whole):
            inside = os.path.relpath(here, folder).replace(os.sep, "/")
            for name in [*files, *(name for name in folders if not _a_folder(os.path.join(here, name)))]:
                refuse(f"{inside}/{name}")


def _a_folder(path: str) -> bool:
    """A folder itself, not a link or a junction to one."""
    return os.path.isdir(path) and not os.path.islink(path) and not is_junction(path)


def refuse_contents(changing: Iterable[Change], sizes: dict[str, int], *, free: int) -> None:
    """Content the history no longer holds (`sizes`: the bytes of each that it does), or more than fits on the disk."""
    given = [one for one in changing if one.stays]
    for one in given:
        if one.to not in sizes:
            raise ValueError(LOST.format(named(one.path)))
    needed = sum(sizes[one.to] + _BLOCK for one in given)
    if needed + _ROOM_LEFT > free:
        raise ValueError(NO_ROOM.format(needed // 1024**2 + 1))


def held_open(folder: str, changing: Iterable[Change]) -> str | None:
    """The first file to be written over or taken away that another program holds open (`system.held_by_another`): git
    could not replace it and would stop part-way. Only on Windows is there any, so nowhere else is a file looked at."""
    if not system.is_windows():
        return None
    for one in changing:
        path = os.path.join(folder, *one.path.split("/"))
        if not one.is_there or os.path.islink(path) or not os.path.isfile(path):
            continue
        if system.held_by_another(path):
            return one.path
    return None


def named(path: str) -> str:
    """A file's name in a sentence, with every letter a person could not see written out."""
    return shown.visible(path.encode("utf-8", "replace").decode("utf-8"))


def let_in(names: Iterable[str], holds_secrets: Callable[[str], bool]) -> dict:
    """What the question says of the files an older save's rules would let in: at most `NAMED` of them, those whose
    names say they hold keys first and then those nearest the top, and how many there are. Nothing for none."""
    given = sorted(names, key=lambda name: (not holds_secrets(name), name.count("/"), name))
    return {"let_in": [named(name) for name in given[:NAMED]], "let_in_count": len(given)} if given else {}


def listed(names: list[str]) -> str:
    """The names in a sentence, at most `NAMED`, and how many more."""
    more = len(names) - NAMED
    return ", ".join(named(name) for name in names[:NAMED]) + (f" and {more} more" if more > 0 else "")


# ── after the write ──────────────────────────────────────────────────────────


def _still_there(folder: str, given: list[Change]) -> set[str]:
    """The files that were to be taken away and are there all the same: git only warns when it cannot remove one."""
    written = [one.path.split("/") for one in given if one.stays]
    # Each file written and every folder above it, which may stand where a file was. `normcase` last: on Windows it turns `/`.
    filled = {os.path.normcase("/".join(parts[:depth])) for parts in written for depth in range(1, len(parts) + 1)}
    return {one.path for one in given if not one.stays and os.path.normcase(one.path) not in filled
            and os.path.lexists(os.path.join(folder, *one.path.split("/")))}


def left_behind(folder: str, changing: Iterable[Change]) -> bool:
    return bool(_still_there(folder, list(changing)))


def came_back(folder: str, changing: Iterable[Change], same: Callable[[str, str, str], bool]) -> tuple[bool, bool]:
    """Whether any file, and whether every file, is as the changes were to make it. `same`: whether a file holds what a
    save holds (`history.same_as_saved`). One that cannot be read now counts as not."""
    given = list(changing)
    there = _still_there(folder, given)

    def is_so(one: Change) -> bool:
        path = os.path.join(folder, *one.path.split("/"))
        try:
            return same(path, one.to_mode, one.to) if one.stays else not os.path.lexists(path)
        except OSError:
            return False

    so = {one.path: is_so(one) for one in given}
    return any(so.values()), all(so[one.path] if one.stays else one.path not in there for one in given)


# ── what Undo all keeps ──────────────────────────────────────────────────────

EXACT = ", byte for byte"
"""How the line of a hidden save ends whose files are held as they were on the disk (brief 393). One made before then holds
what a save would: its files are written by the folder's settings on line ends, as they were read."""
UNDONE_FIELDS = "%H %cI %P%x1f%s"
"""What `all_undone` reads of each hidden save, as git's `log` is asked for it."""


@dataclass(frozen=True)
class Undone:
    """What one Undo all took away: its hidden save, the save it went back to (its one parent), when, and its refs."""

    kept: str
    base: str
    at: str
    refs: tuple[str, ...]
    exact: bool = False  # its files are held byte for byte (`EXACT`)


def all_undone(listed: Iterable[tuple[str, str]], read: str) -> dict[str, Undone]:
    """The hidden saves of Undo all by id, in the order of `listed` (id and ref, newest first). `read`: what git could
    read of them. One that is not there, or has no parent or more than one, was not made by Undo all or is broken, and is
    passed over."""
    told = {}
    for line in read.splitlines():
        about, _, said = line.partition("\x1f")
        kept, at, *parents = about.split(" ")
        told[kept] = at, parents, said.endswith(EXACT)
    found: dict[str, Undone] = {}
    for kept, ref in listed:
        at, parents, exact = told.get(kept, ("", [], False))
        if len(parents) == 1 and parents[0]:
            before = found.get(kept)
            found[kept] = Undone(kept, parents[0], at, (*(before.refs if before else ()), ref), exact)
    return found
