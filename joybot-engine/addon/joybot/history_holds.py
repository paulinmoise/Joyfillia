"""What a folder holds that no save keeps, read from git's own lists, and the one sentence that says it (brief 384).

`history.look` and `history.at_stake` ask git and the disk, and hand their answers in here: nothing in this file starts a
program or opens a file. The answer (`Held`) is what Save leaves out by name, and why a copy is not removed
(`history_copies`, `session_copies`, `teams`, which pass it on and decide nothing).
"""

from __future__ import annotations

import fnmatch
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field

from .shown import visible

MOST_NAMED = 20
"""The most names said in one part of the sentence; the rest are counted."""


@dataclass(frozen=True)
class Held:
    """What a folder holds that no save keeps: false when there is nothing."""

    changes: bool = False  # changes that are not saved yet
    own: tuple[str, ...] = ()  # folders with a history of their own, and those where a save holds only a pointer to one
    instead: tuple[str, ...] = ()  # a file or a link where a save holds only a pointer to such a folder
    ignored: tuple[str, ...] = ()  # files its history leaves out
    marked: tuple[str, ...] = ()  # changed files git was told not to look at (`update-index --assume-unchanged`)
    saves: int = 0  # a copy's saves that are not in the folder it came from
    unread: tuple[str, ...] = ()  # folders that could not be looked into
    untold: bool = False  # the look itself failed: it may hold anything
    in_use: bool = False  # nothing of these, but a program uses its files

    def __bool__(self) -> bool:
        return self != Held()

    def names(self) -> list[str]:
        """Every name of it, as a person is shown it, a folder with a `/` at its end."""
        return [visible(name) for name in (*(f"{name}/" for name in self.own), *self.instead, *self.ignored, *self.marked,
                                           *(f"{name}/" for name in self.unread))]

    def why(self) -> str:
        """Why what holds this is not removed, to stand after "because"."""
        one, lone = len(self.own) == 1, len(self.instead) == 1
        said = [
            (self.changes, "it holds changes that are not saved yet"),
            # True of a new one, whose files no save holds, and of a history begun in a saved folder, whose files came in.
            (self.own, f"{_and(self.own)} {'has' if one else 'have'} a history of {'its' if one else 'their'} own, and "
                       f"not all that is in {'it' if one else 'them'} is in the folder"),
            (self.instead, f"{_and(self.instead)} {'stands' if lone else 'stand'} where the saves have "
                           f"{'a folder with a history of its own' if lone else 'folders with a history of their own'}, so no "
                           f"save holds {'it' if lone else 'them'}"),
            (self.ignored, f"it holds files its history leaves out, which would be lost: {_listed(self.ignored)}"),
            (self.marked, "it holds changed files its history was told not to look at: " + _listed(self.marked)),
            (self.saves, f"{self.saves} of its saves {'is' if self.saves == 1 else 'are'} not in the folder"),
            (self.unread, f"these folders could not be looked into: {_listed(self.unread)}"),
            (self.untold, "Joyfillia could not tell all that it holds"),
            (self.in_use, "something on this computer is using its files"),
        ]
        return "; ".join(words for there, words in said if there)

    def not_in_saves(self) -> str:
        """What a save does not hold, in sentences of its own; '' for none."""
        said = []
        if self.own:
            said.append(f"{_and(self.own)} has a history of its own, so its files are not in your saves." if len(self.own) == 1
                        else f"{_and(self.own)} have a history of their own, so their files are not in your saves.")
        if self.instead:
            said.append(f"{_and(self.instead)} is not in your saves: they have a folder with a history of its own there."
                        if len(self.instead) == 1 else
                        f"{_and(self.instead)} are not in your saves: they have folders with a history of their own there.")
        return " ".join(said)


def _shown(names: tuple[str, ...]) -> tuple[list[str], str]:
    left = len(names) - MOST_NAMED
    return [visible(name) for name in names[:MOST_NAMED]], f"{left} more" if left > 0 else ""


def _listed(names: tuple[str, ...]) -> str:
    said, more = _shown(names)
    return ", ".join(said) + (f" and {more}" if more else "")


def _and(names: tuple[str, ...]) -> str:
    said, more = _shown(names)
    said += [more] if more else []
    return said[0] if len(said) == 1 else f"{', '.join(said[:-1])} and {said[-1]}" if said else ""


# ── git's answers, read ───────────────────────────────────────────────────────


@dataclass
class Status:
    """What one `git status` says."""

    changes: list[dict] = field(default_factory=list)
    own: list[str] = field(default_factory=list)  # new folders with a history of their own: git lists only their name
    ignored: list[str] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)


_SHUT = re.compile(r"^warning: could not open directory '(.*?)/?': ", re.MULTILINE)


def read_status(listed: str, warned: str = "") -> Status:
    """`git status --porcelain=v1 -z`, with what it wrote beside it: a folder git may not read is only warned of."""
    found = Status(unread=_SHUT.findall(warned))
    parts = listed.split("\0")
    at = 0
    while at < len(parts):
        entry = parts[at]
        at += 1
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        if code == "!!":
            found.ignored.append(path)
        elif code == "??" and path.endswith("/"):  # with `--untracked-files=all`, only a folder git does not go into
            found.own.append(path.rstrip("/"))
        elif "R" in code or "C" in code:
            found.changes.append({"path": path, "kind": "renamed", "was": parts[at] if at < len(parts) else ""})
            at += 1
        elif code == "??" or "A" in code:
            found.changes.append({"path": path, "kind": "new"})
        elif "D" in code:
            found.changes.append({"path": path, "kind": "removed"})
        else:
            found.changes.append({"path": path, "kind": "changed"})
    found.ignored.sort()
    return found


@dataclass
class Index:
    """What git's own list of files says (`git ls-files -v -s -z`)."""

    pointers: list[str] = field(default_factory=list)  # folders it holds only as a pointer to another history's save
    marked: list[tuple[str, str, str]] = field(default_factory=list)  # (path, mode, id) of files not to be looked at
    paths: dict[str, tuple[str, str]] = field(default_factory=dict)  # each name it holds, with its mode and id


_POINTER = "160000"


def read_index(listed: str) -> Index:
    found = Index()
    for entry in listed.split("\0"):
        about, tab, path = entry.partition("\t")
        fields = about.split(" ")
        if not tab or len(fields) != 4:
            continue
        found.paths[path] = fields[1], fields[2]
        if fields[1] == _POINTER:
            found.pointers.append(path)
        elif fields[0].islower() or fields[0] == "S":  # small: `--assume-unchanged`; S: `--skip-worktree`
            found.marked.append((path, fields[1], fields[2]))
    return found


def folders_of(paths: Iterable[str]) -> set[str]:
    """Every folder these paths lie in, at any depth; the top itself is not one."""
    found: set[str] = set()
    for path in paths:
        above = path.rpartition("/")[0]
        while above and above not in found:
            found.add(above)
            above = above.rpartition("/")[0]
    return found


def in_the_way(saved: Iterable[str], standing: Iterable[str], fold: Callable[[str], str] = str) -> str | None:
    """The first of the names `standing` in a folder that is where a save has something else: below one of its files, or
    in the place of one of its folders. A name is a file, or a folder with a history of its own (`x/`), which is judged as
    one thing. Bringing that save back could delete it. None when there is none.
    `fold`: how the disk takes two names for the same, `str.casefold` on Windows."""
    files = {fold(name) for name in saved}
    folders = folders_of(files)
    for name in standing:
        here = fold(name.rstrip("/"))
        if here in folders or here in files or not files.isdisjoint(folders_of([here])):
            return name
    return None


def hides_itself(rules: Iterable[str]) -> bool:
    """Whether a file of rules leaves itself out by its own lines (`history._anchored`, from its own folder), as the one in
    a folder that leaves itself out does (`*`). The last line that names it decides."""
    hidden = False
    for line in rules:
        name = line.removeprefix("!").removeprefix("/")
        while name.startswith("**/"):
            name = name[3:]
        if fnmatch.fnmatchcase(".gitignore", name.replace("[^", "[!")):
            hidden = not line.startswith("!")
    return hidden


def quoted(name: str) -> bytes:
    """A name as git reads one from a line: as it is, or between quotes with each sign by its number when it would be cut
    or taken for a quoted one."""
    raw = name.encode("utf-8", "surrogateescape")
    if not raw.startswith(b'"') and not any(sign in raw for sign in (b"\n", b"\r")):
        return raw
    return b'"' + b"".join(b"\\%03o" % sign for sign in raw) + b'"'


def heaviest(sizes: Mapping[str, int]) -> str:
    """Of these files and their sizes, what makes them too much: the deepest folder that still holds nearly all of the
    weight of the folder above it, or one file."""
    at, inside = "", dict(sizes)
    while inside:
        parts: dict[str, int] = {}
        for name, size in inside.items():
            part = name[len(at):].split("/", 1)[0]
            parts[part] = parts.get(part, 0) + size
        most = max(parts, key=lambda part: parts[part])
        if at and parts[most] < 0.8 * sum(parts.values()):
            break
        at = f"{at}{most}/"
        inside = {name: size for name, size in inside.items() if name.startswith(at)}
    return at.rstrip("/")


def is_a_history(name: str) -> bool:
    """Whether an entry's name is one Windows or git could take for `.git`: in any capitals, with a dot or a space at
    its end, or by the short name Windows gives it."""
    return name.rstrip(" .").casefold() in (".git", "git~1")
