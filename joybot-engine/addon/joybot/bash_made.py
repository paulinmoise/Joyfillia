"""A program the line makes and then runs (brief 343, part 4; review 344, point 7), read on bash's reading of the line
(`bash_writes.writes`): the cannot-read card asks it (`actions.cannot_read`).

A file counts as run when a command names it as its program by a path (`./x`, `$PWD/x`, the whole path, `../x` after
a `cd`), as the word after `eval`, as the script a shell or `source` reads (`trap 'sh x' EXIT`), as make's Makefile,
or by its bare name where the line sets `PATH` (`env PATH=. x`). A `cd` the line can tell is followed; every folder
the line may stand in is tried for a file the line writes (a `( … )` returns to where it was); one not there yet
counts only before the line moves. After a `cd` it cannot tell, only whole paths are judged.
"""

from __future__ import annotations

import os
import re

from . import bash_names, handed, program_words, system
from .bash_writes import Filled, targets, writes

_MOVERS = frozenset({"cd", "pushd", "popd"})
_SOURCES = frozenset({"source", "."})
_MAKES = frozenset({"make", "gmake", "mingw32-make"})
_IN_FRONT = frozenset({"eval", "exec", "command", "builtin", "nohup", "time", "nice"})
_SETS_PATH = re.compile(r"(?:^|[\s;&|(])(?:export\s+|env\s+(?:-\S+\s+)*)?PATH=")
MOST_FOLDERS = 16
"""The folders a line is followed into, at most: past them, only whole paths are judged."""


def made_then_run(line: str, here: str | None) -> str:
    """Why a line runs a file it may write first, or one in the folder not there yet; '' when none. A value that
    cannot be told is left to the rules that judge such a word."""
    told = writes(line, here)
    if told.untold == bash_names.TOO_MANY:
        return told.untold  # its words cannot be followed: the line cannot be told (review 344, point 1)
    written: set[str] = set()
    heres: list[str | None] = [here]
    folder = os.path.normcase(os.path.normpath(here)) + os.sep if here else None
    by_path = bool(_SETS_PATH.search(line))
    for done in told.done:
        for word, bare in _run_words(done.command.words, done.words, by_path):
            for value in _told(word):
                for one in heres:
                    whole = _whole(value, one)
                    spelled = os.path.normcase(whole) if whole is not None else ""
                    if spelled in written:
                        return handed.CHANGED.format(name=word.word)
                    fresh = not bare and heres == [here] and folder and spelled.startswith(folder)
                    if fresh and not os.path.lexists(whole):
                        return handed.NOT_OPENED.format(name=word.word)
        written |= {os.path.normcase(whole) for one in (*done.written, *_made(done)) for value in _told(one)
                    for where in heres if (whole := _whole(value, where)) is not None}
        heres = _moved(done, heres)
    return ""


def _run_words(words: tuple[str, ...], filled: tuple[Filled, ...], by_path: bool) -> list[tuple[Filled, bool]]:
    """The words of one command that name a file it runs, each with whether it is a bare name: its program by a path
    (past `eval` and the like), a script a shell or `source` reads, a bare name where the line sets `PATH`."""
    at = 0
    while at < len(words) - 1 and handed.program(words[at]) in _IN_FRONT:
        at += 1
    if at >= len(words):
        return []
    first = filled[at]
    if any(handed.program(one) == "eval" for one in words[:at]):
        first = _first_word(first)  # eval runs a line: its first word names the program, not the whole string
    program = handed.program(first.word)
    pathed = "/" in first.word or "\\" in first.word
    found = [(first, not pathed)] if pathed or by_path else []
    if program in _MAKES:  # its Makefile: only one the line writes first counts (review 344, point 5)
        found += [(Filled(one, (one,)), True) for one in program_words.makefiles(list(words[at + 1:]))]
    if program in handed.UNIX_SHELLS or program in _SOURCES:  # cmd's `/c` and PowerShell's `-Command` hand on a line
        given = filled[at + 1:len(words)]
        if not any(one.word[:1] == "-" and one.word[1:2] != "-" and "c" in one.word for one in given):
            found += [(one, False) for one in given if not one.word.startswith("-")][:1]
    return found


def _first_word(one: Filled) -> Filled:
    word = (one.word.split() or [one.word])[0]
    return Filled(word, tuple(dict.fromkeys((value.split() or [value])[0] for value in one.values)))


def _made(done) -> list[Filled]:
    """What a command writes with no arrow (`bash_writes.targets`: `cp x Makefile`, `tee`, `dd of=`); `touch` writes
    nothing a program then runs (send-back 2, D)."""
    words = done.command.words
    program = handed.program(words[0]) if words else ""
    return [] if program == "touch" else targets(program, done.words[1:len(words)])


def _moved(done, heres: list[str | None]) -> list[str | None]:
    """Where the line may stand after a command: a `cd` to a folder it can tell is followed, from every folder."""
    words = done.command.words
    if not words or handed.program(words[0]) not in _MOVERS:
        return heres
    targets = [one for one in done.words[1:len(words)] if not one.word.startswith("-")]
    values = _told(targets[0]) if targets and handed.program(words[0]) != "popd" else []
    moved = [_whole(value, one) for value in values for one in heres] if values else [None]
    found = list(dict.fromkeys([*heres, *moved]))
    return found if len(found) <= MOST_FOLDERS else [*found[:MOST_FOLDERS - 1], None]


def _told(one: Filled) -> list[str]:  # its values that can be told, not the word as written where bash fills it in
    return [value for value in one.told() if not (value == one.word and re.search(r"[$`]", value))]


def _whole(word: str, here: str | None) -> str | None:
    word = re.sub(r"^/([A-Za-z])(?=/|$)", r"\1:", word) if system.is_windows() else word
    if os.path.isabs(word) or re.match(r"^[A-Za-z]:[\\/]", word):
        return os.path.normpath(word)
    return os.path.normpath(os.path.join(here, word)) if here else None
