"""What the wall between Workspaces reads of a line as bash runs it (brief 367): where each command stands (`stands`),
every reading of its words (`rows`), and whether the line says a link's name (`says`).

Pure: each answers from `bash_writes`' reading of the line. What a reading does to which place, and what is said of
it, is `own_places`' (`_by_bash`). Keep the stricter, as everywhere: where two readings differ, both are given.
"""

from __future__ import annotations

import fnmatch
import itertools
import re
from collections.abc import Callable, Iterable

from . import bash_names, bash_writes, folder, handed

MOVES = folder._MOVERS | {"popd", "pop-location", "push-location"}
"""Commands that move the work."""
FILL_THEMSELVES = handed.SHELLS - handed.UNIX_SHELLS
"""Shells that fill in names bash leaves alone (`%W%`, `$env:W`)."""
MOST_FOLDERS = 16
_UNTOLD = bash_names.UNTOLD


def stands(line: tuple[bash_writes.Done, ...], start: str | None) -> list[tuple[str | None, ...]]:
    """For each command, the folders it may stand in; None where that cannot be told. First where the moves lead read
    as written, with the home the engine knows; then where they lead with every value bash may fill in (review 376: a
    `HOME` set for one command only leaves the next its own). Past `MOST_FOLDERS`, None."""
    as_written, filled = start, [start]
    found = []
    for done in line:
        found.append(tuple(dict.fromkeys([as_written, *filled])))
        words = done.command.words
        if not words or folder._program(words[0]) not in MOVES:
            continue
        as_written = folder._moved_to(words, as_written) if as_written is not None else None
        led = [None if _UNTOLD in "".join(row) else folder._moved_to(row, here)
               for row in bash_names.readings(_from_the_move(done)) for here in filled]
        filled = list(dict.fromkeys(led))
        if len(filled) > MOST_FOLDERS:
            filled = [*filled[:MOST_FOLDERS - 1], None]
    return found


def _from_the_move(done: bash_writes.Done) -> list[tuple[str, ...]]:
    """The values of a move's words from `cd` on: what is put before it (`command`, `X=1`) is no folder. A name that
    may be anything is not read as nothing (`cd "$dir"` is not `cd`)."""
    words = done.whole or done.words[:len(done.command.words)]
    at = next((at for at, one in enumerate(words) if not handed._ASSIGNMENT.match(one.word)
               and folder._program(one.word) in MOVES), 0)
    return [tuple(value for value in one.values if value or not any(_UNTOLD in other for other in one.values))
            for one in words[at:]]


_SCRIPTED = frozenset({"sed", "gsed", "awk", "gawk", "mawk", "nawk"})


def _file_as_script(row: list[str], words: tuple[bash_writes.Filled, ...]) -> bool:
    """Whether a reading takes a file for the script of `sed` or `awk`, the script's own sign read as a name that is
    nothing (`sed -n '$p' x`)."""
    script = next((word for word in row[1:] if word and word[:1] != "-"), "")
    files = [one for one in words if one.word[:1] != "-"][1:]
    return not re.search(r"\s", script) and any(script in one.values for one in files)


def rows(done: bash_writes.Done, touches: Callable[[list[str]], bool]) -> list[list[str]]:
    """Every reading of a command as bash may hand it to its program (`bash_names.readings`), its arrows to a place that
    cannot be told among them (`tee`). Where there are more than are made, and the program does something to a place with
    its words (`touches`), `rm` of what cannot be told: it asks."""
    words = done.command.words
    arrows = [["tee", value] for one in done.written for value in one.made() if _UNTOLD in value]
    if not words:
        return arrows
    each = [one.values for one in done.words[:len(words)]]
    found = [*bash_names.readings(each), *bash_names.readings(one.values for one in done.whole)]
    if folder._program(words[0]) in _SCRIPTED:
        found = [row for row in found if not _file_as_script(row, done.words[1:len(words)])]
    if bash_names.too_many(each) and touches(list(words)):
        found.append(["rm", _UNTOLD])
    if folder._program(words[0]) in FILL_THEMSELVES:
        found.append(list(words))  # its line as written: bash may fill none of it
    return found + arrows


_HAND_ON = handed.SHELLS | {"eval", "invoke-expression", "iex", "start-process", "saps", "start", "sudo", "env", "xargs"}
"""Commands a word of which may be the line they hand on; any other's word only looks like one (review 378)."""


class Rest:
    """The words the rest of a line names: what `xargs` or `$(…)` may hand a command (`_done_to`), `cd` left out.
    Each word is given once for a way it is used from a folder, so a long line costs its length, not its square
    (review 221, finding 5)."""

    def __init__(self, commands: list, text: str) -> None:
        self.text, self.commands = text, commands
        self.owners: dict[str, set[int]] = {}
        for number, one in enumerate(commands):
            if one.words and folder._program(one.words[0]) not in folder._MOVERS:
                for word in one.words[1:]:
                    self.owners.setdefault(word, set()).add(number)
        self.numbers = {number for owners in self.owners.values() for number in owners}
        self.left: dict[tuple[str, object], set[str]] = {}
        self.number, self.where = -1, None

    def at(self, number: int, where: object) -> Rest:
        """For command `number`, standing `where` (its folder and whether that is lost: what a word's verdict reads)."""
        self.number, self.where = number, where
        return self

    def __bool__(self) -> bool:
        return len(self.numbers) > 1 or bool(self.numbers - {self.number})

    def others(self) -> list[list[str]]:
        """The words of every other command of the line, moves included, and where its arrows write; not of one that
        hands this one on (`powershell -c '…'`), whose word holds it."""
        own = self.commands[self.number].words if self.commands else ()
        return [[*one.words, *getattr(one, "written", ())] for number, one in enumerate(self.commands)
                if number != self.number and not (one.words and folder._program(one.words[0]) in _HAND_ON and any(
                    all(word in line for word in own) for line in one.words if " " in line))]

    def take(self, how: str) -> list[str]:
        """The words of the rest of the line not yet given for `how` from where it stands."""
        left = self.left.setdefault((how, self.where), set(self.owners))
        taken = [word for word in left if len(self.owners[word]) > 1 or self.number not in self.owners[word]]
        left.difference_update(taken)
        return taken


_APART = re.compile(r"[\\/\s=:;,&|<>(){}'\"`]+")


def says(name: str, commands: Iterable[list[str]], text: str) -> bool:
    """Whether other commands of a line, a move included, may use a link by its `name`: a part of a path in one of
    their words is it, or a pattern that can match it (`b?/x`). Not where they all only read or move."""
    commands = [words for words in commands if words]
    if all(folder._program(words[0]) in MOVES or bash_writes.only_reads(words, line=text) for words in commands):
        return False
    name = name.casefold()
    if not name.strip(_UNTOLD) or "$" in name:
        return True  # the link's own name cannot be told
    return any(_part_is(name, word.casefold()) for words in commands for word in words)


def _part_is(name: str, word: str) -> bool:
    if not re.fullmatch(r"[\w.-]+", name):
        return name in word  # a blank or a sign in the name itself: it is no part between signs
    if re.search(rf"(?:^|[\s;,/=])(?:-[a-z0-9]+{re.escape(name)}(?:[\\/]|$)|[^\s/]*w{re.escape(name)}[\\/])", word):
        return True  # glued to a bundle of options (`cp -ftb/x`, `tar -xCb`) or to sed's `w` (`wb/x`)
    if any(part == name or (part[:1] == "-" and part[2:] == name) for part in _APART.split(word)):
        return True
    return any(part.strip(_UNTOLD) and re.search(rf"[*?\[{_UNTOLD}]", part)
               and fnmatch.fnmatchcase(name, part.replace(_UNTOLD, "*")) for part in re.split(r"[\\/=]", word)
               if not re.search(r"\s", part))


_LINK_TYPES = ("junction", "symboliclink", "hardlink")


def new_link(given: list[str]) -> tuple[list[str], str, bool] | None:
    """PowerShell's `New-Item` where it makes a link: what it leads to, its name, and whether it is a hard link; None
    where it makes something else. A parameter is taken cut short, its value after it or after a colon."""
    told: dict[str, str] = {}
    loose, words = [], iter(given[1:])
    for word in words:
        found = re.match(r"-([a-z]+)(?::(.*))?$", word, re.IGNORECASE | re.DOTALL)
        if not found:
            loose.append(word)
            continue
        said = found.group(1).lower()
        which = next((one for one, short in (("type", ("itemtype", "type")), ("to", ("target", "value")),
                                             ("name", ("name",)), ("path", ("path",)))
                      if any(whole.startswith(said) for whole in short)), None)
        if which:
            told[which] = found.group(2) or next(words, "")
    kind = told.get("type", "").strip("'\"").lower()
    if "to" not in told or not (kind in _LINK_TYPES or "$" in kind or _UNTOLD in kind):
        return None
    path = told.get("path") or next(iter(loose), ".")
    name = f"{path.rstrip('/')}/{told['name']}" if "name" in told else path
    return told["to"].split(","), name.removeprefix("./"), kind == "hardlink"
