"""How bash fills in a word it reads, as far as the line tells (brief 343): the one filler of a word of a bash line.

Owned by `bash_writes`, whose `writes` judges each place a command writes or reads as every value it may take here
(`Scope.values`). A line handed to cmd or PowerShell keeps its own filler (`handed.resolved`, their reader's).

What it fills: a name the line sets (plainly; by `export`, `declare`, `typeset`, `local`, `readonly`; by `for … in`;
as an array; `$1`… from `set --` and from the arguments of a function the line defines), an environment name the
guard knows (`environment`), the plain forms of `${…}`, braces `{a,b}`, and `$(echo …)` or `$(pwd)` of words it can
fill. A name takes every value the line gives it, wherever (a loop may run a later set first). What it cannot fill (a
`$(…)` that runs any other program, `read`, a name the line does not set and the guard does not know, `$1` given by
whoever runs the line) is `UNTOLD`: a letter no word bash reads can hold (`bash_reading` cannot read a line with a
null), so a rule can tell where it stands. A value that starts with it has a start that cannot be told.

A name the line does not set and the guard does not know may be empty, so it takes both "" and `UNTOLD`. Bounded: a
word takes at most `MOST_VALUES` values and a name `MOST_SETS`; filling nests at most `MOST_DEPTH` deep. It reads no
disk and runs nothing.
"""

from __future__ import annotations

import fnmatch
import os
import re
import tempfile
from collections.abc import Iterable, Mapping

from . import handed

UNTOLD = "\0"
_FILLED = re.compile(r"[$`{]")
MOST_VALUES = 16
MOST_SETS = 8
MOST_DEPTH = 4

_NAME = re.compile(r"[A-Za-z_]\w*")
_BRACED = re.compile(r"([A-Za-z_]\w*|\d+|[@*#?$!-])(\[[^\]]*\])?(.*)$", re.DOTALL)
_SLICE = re.compile(r":\s*(-?\d+)(?:\s*:\s*(-?\d+))?$")
_SETTERS = frozenset({"export", "declare", "typeset", "local", "readonly"})
_READERS = frozenset({"read", "mapfile", "readarray", "getopts"})
_MOVERS = frozenset({"cd", "pushd", "popd"})
_NUMBERS = frozenset({"RANDOM", "LINENO", "SECONDS", "BASHPID", "PPID", "UID", "EUID", "OPTIND", "SRANDOM", "#", "?",
                      "$", "!"})


def environment(here: str | None, home: str | None) -> dict[str, str]:
    """The environment names the guard knows the value of where a terminal command runs: the person's home, the
    folder it runs in, the temporary folder, and the Agent's own home (`HERMES_HOME`, set by the engine)."""
    person = os.path.expanduser("~")
    known = {"HOME": person, "USERPROFILE": person, "TEMP": tempfile.gettempdir(), "TMP": tempfile.gettempdir()}
    for name in ("APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PUBLIC", "SYSTEMROOT", "WINDIR", "PROGRAMFILES"):
        if os.environ.get(name):
            known[name] = os.environ[name]
    if here:
        known["PWD"] = here
    if home:
        known["HERMES_HOME"] = home
    return known


def _closing(text: str, at: int, opening: str, closing: str) -> int:
    """Where the bracket opened at `at` closes (its index), quotes stepped over; -1 when it does not."""
    level = 0
    while at < len(text):
        letter = text[at]
        if letter in "'\"":
            end = text.find(letter, at + 1)
            if end < 0:
                return -1
            at = end + 1
            continue
        if letter == "\\":
            at += 2
            continue
        if letter == opening:
            level += 1
        elif letter == closing:
            level -= 1
            if level == 0:
                return at
        at += 1
    return -1


def _parts(word: str) -> list[tuple[bool, str]]:
    """A word as (filled, text) parts: what bash fills in (`$x`, `${…}`, `$(…)`, a backtick) and what it keeps."""
    parts: list[tuple[bool, str]] = []
    at = 0
    while at < len(word):
        letter, following = word[at], word[at + 1:at + 2]
        end = -1
        if letter == "`":
            end = word.find("`", at + 1)
            end = len(word) - 1 if end < 0 else end
        elif letter == "$" and following == "{":
            end = _closing(word, at + 1, "{", "}")
        elif letter == "$" and following == "(":
            end = _closing(word, at + 1, "(", ")")
        elif letter == "$" and (following.isalpha() or following == "_"):
            found = _NAME.match(word, at + 1)
            end = found.end() - 1 if found else at
        elif letter == "$" and following and (following.isdigit() or following in "@*#?$!-"):
            end = at + 1
        if letter in "`$" and end > at:
            parts.append((True, word[at:end + 1]))
            at = end + 1
        elif letter == "$" and end < 0 and following and following in "{(":
            parts.append((True, word[at:]))  # not closed: cannot be told
            at = len(word)
        else:
            if parts and not parts[-1][0]:
                parts[-1] = (False, parts[-1][1] + letter)
            else:
                parts.append((False, letter))
            at += 1
    return parts


def _braces(word: str) -> list[str]:
    """`{a,b}` as bash opens it into one word each (not `${…}`); at most `MOST_VALUES` (`_bounded`)."""
    at = 0
    while True:
        at = word.find("{", at)
        if at < 0:
            return [word]
        if at and word[at - 1] == "$":
            at += 1
            continue
        end = _closing(word, at, "{", "}")
        if end < 0:
            return [word]
        inside, level, pieces, start = word[at + 1:end], 0, [], 0
        for index, letter in enumerate(inside):
            level += letter == "{"
            level -= letter == "}"
            if letter == "," and level == 0:
                pieces.append(inside[start:index])
                start = index + 1
        if not pieces:
            at = end + 1
            continue
        pieces.append(inside[start:])
        found: list[str] = []
        for piece in pieces:
            found += _braces(word[:at] + piece + word[end + 1:])
            if len(found) > MOST_VALUES:
                break
        return _bounded(found)


class Scope:
    """What one line sets its names to, read once from bash's reading of it (`handed.as_bash`)."""

    def __init__(self, bashed, here: str | None, known: Mapping[str, str]) -> None:
        self.here, self.known = here, dict(known)
        self.sets: dict[str, list[str]] = {}
        self.given: list[str] = []  # `$1`…: what `set --` and a call of the line's own function give
        moved = False
        for command in bashed.commands:
            for one in command.assigned:
                name, value = one.split("=", 1)
                self._set(name.rstrip("+").split("[", 1)[0], value)
            words = command.words
            if not words:
                continue
            first = words[0]
            if first in _SETTERS:
                for one in words[1:]:
                    if "=" in one and not one.startswith(("-", "+")):
                        name, value = one.split("=", 1)
                        self._set(name.rstrip("+").split("[", 1)[0], value)
            elif first in _READERS or (first == "printf" and "-v" in words):
                for one in words[1:]:
                    if _NAME.fullmatch(one):
                        self._set(one, UNTOLD)
                self._set("REPLY" if first == "read" else "MAPFILE", UNTOLD)
            elif first == "set" and len(words) > 1 and (words[1] == "--" or not words[1].startswith(("-", "+"))):
                self.given += words[2:] if words[1] == "--" else words[1:]
            elif first in bashed.functions:
                self.given += words[1:]
            moved = moved or first in _MOVERS
        for name, values in bashed.names:
            for value in values:
                self._set(name, value)
        if moved:
            self._set("PWD", UNTOLD)
        self.done: dict[str, list[str]] = {}

    def _set(self, name: str, value: str) -> None:
        values = self.sets.setdefault(name, [])
        if len(values) < MOST_SETS:
            values.append(value)
        elif UNTOLD not in values:
            values[-1] = UNTOLD  # past what is followed: it may be anything

    def values(self, word: str) -> list[str]:
        """Every value a word may take as bash fills it in, `UNTOLD` where a part cannot be told; the word itself
        when bash fills nothing in it."""
        if word not in self.done:  # a word with nothing bash fills in is itself, unread (a 64 KiB word: brief 335)
            self.done[word] = self._fill(word, 0) if _FILLED.search(word) else [word]
        return self.done[word]

    def _fill(self, word: str, depth: int) -> list[str]:
        if depth > MOST_DEPTH:
            return [UNTOLD]
        found: list[str] = []
        for opened in _braces(word):
            spelled = [""]
            for filled, text in _parts(opened):
                values = self._expansion(text, depth) if filled else [text]
                spelled = _bounded(done + value for done in spelled for value in values)
            found += spelled
        return _bounded(found)

    def _name(self, name: str, depth: int) -> list[str]:
        if name in self.sets:
            return _bounded(value for one in self.sets[name] for value in self._fill(one, depth + 1))
        if name in self.known:
            return [self.known[name]]
        if name in _NUMBERS:
            return ["1"]
        if name == "0":
            return ["bash"]
        if name.isdigit() or name in "@*":
            given = [value for one in self.given for value in self._fill(one, depth + 1)]
            return _bounded(["", UNTOLD, *given])
        return ["", UNTOLD]

    def _expansion(self, text: str, depth: int) -> list[str]:
        if text.startswith("$(("):
            return ["1"]
        if text.startswith(("$(", "`")):
            return self._printed(text[2:-1] if text.startswith("$(") else text[1:-1].replace("\\`", "`"), depth)
        if text.startswith("${"):
            return self._braced(text[2:-1], depth)
        return self._name(text[1:], depth)

    def _printed(self, inner: str, depth: int) -> list[str]:
        """What a command substitution prints, where it only says words that can be filled (`echo`) or the folder."""
        bashed = handed.as_bash(inner)
        if bashed.why or len(bashed.commands) != 1 or bashed.commands[0].arrows or bashed.commands[0].assigned:
            return [UNTOLD]
        words = bashed.commands[0].words
        if words == ("pwd",):
            return [self.here] if self.here else [UNTOLD]
        if not words or words[0] != "echo" or any(one.startswith("-") for one in words[1:]):
            return [UNTOLD]
        spelled = [""]
        for index, one in enumerate(words[1:]):
            values = self._fill(one, depth + 1)
            spelled = _bounded(done + (" " if index else "") + value
                               for done in spelled for value in values)
        return spelled

    def _braced(self, body: str, depth: int) -> list[str]:
        """`${…}`: the name's values, with the plain forms bash applies to them."""
        if body.startswith("#"):
            return ["1"]
        found = _BRACED.match(body)
        if not found or body.startswith("!"):
            return [UNTOLD]
        name, rest = found.group(1), found.group(3)
        values = self._name(name, depth)
        if not rest:
            return values
        if rest[:2] in (":-", ":=") or rest[:1] in ("-", "="):
            other = self._fill(rest[2:] if rest[0] == ":" else rest[1:], depth + 1)
            return _bounded([*values, *other])
        if rest[:2] == ":+" or rest[:1] == "+":
            return list(dict.fromkeys(["", *self._fill(rest[2:] if rest[0] == ":" else rest[1:], depth + 1)]))
        if rest[:2] == ":?" or rest[:1] == "?":
            return values
        return [self._turned(value, rest, depth) for value in values]

    def _turned(self, value: str, rest: str, depth: int) -> str:
        """One value with a plain form of `${…}` applied: `#`, `##`, `%`, `%%`, `/`, `//`, `:off:len`, `^`, `,`."""
        if UNTOLD in value:
            return UNTOLD
        sliced = _SLICE.match(rest)
        if sliced:
            start, length = int(sliced.group(1)), sliced.group(2)
            cut = value[start:] if start >= 0 else value[max(0, len(value) + start):]
            if length is not None:
                count = int(length)
                cut = cut[:count] if count >= 0 else cut[:max(0, len(cut) + count)]
            return cut
        if rest in ("^^", "^"):
            return value.upper() if rest == "^^" else value[:1].upper() + value[1:]
        if rest in (",,", ","):
            return value.lower() if rest == ",," else value[:1].lower() + value[1:]
        for mark in ("##", "#", "%%", "%"):
            if rest.startswith(mark):
                pattern = self._one(rest[len(mark):], depth)
                if pattern is None:
                    return UNTOLD
                return _cut(value, pattern, mark)
        if rest.startswith("/"):
            every = rest.startswith("//")
            body = rest[2:] if every else rest[1:]
            old, _, new = body.partition("/")
            old_value, new_value = self._one(old, depth), self._one(new, depth)
            if old_value is None or new_value is None or not old_value or any(mark in old_value for mark in "*?[#%"):
                return UNTOLD
            return value.replace(old_value, new_value) if every else value.replace(old_value, new_value, 1)
        return UNTOLD

    def _one(self, word: str, depth: int) -> str | None:
        """A word bash fills in to one value only; None otherwise."""
        values = self._fill(word, depth + 1)
        return values[0] if len(values) == 1 and UNTOLD not in values[0] else None


def _cut(value: str, pattern: str, mark: str) -> str:
    """`${x#p}`, `${x##p}`, `${x%p}`, `${x%%p}`: the shortest or longest start or end that matches taken off."""
    ends = range(len(value) + 1)
    if mark.startswith("#"):
        matched = [end for end in ends if fnmatch.fnmatchcase(value[:end], pattern)]
        return value[(matched[-1] if mark == "##" else matched[0]):] if matched else value
    matched = [start for start in ends if fnmatch.fnmatchcase(value[start:], pattern)]
    return value[:(matched[0] if mark == "%%" else matched[-1])] if matched else value


def _bounded(values: Iterable[str]) -> list[str]:
    """At most `MOST_VALUES` values, each once; past that the last is `UNTOLD`: what is not followed may be anything."""
    found = list(dict.fromkeys(values))
    return found if len(found) <= MOST_VALUES else [*found[:MOST_VALUES - 1], UNTOLD]


def untold_ours(value: str, names: Iterable[str], named: bool) -> bool:
    """Whether a value whose start cannot be told (`UNTOLD`) may be one of Joyfillia's own places (brief 343, the
    approval's narrowed rule): what follows the untold part names one (a part in `names`, or `..`; the untold part may
    be the data folder, `profiles` or an Agent's home, so every cut is met), or all of it is untold and the line names
    one elsewhere (`named`). A start that is told (`src/$f`, `./$name.txt`) is judged as the place it is."""
    if not value.startswith(UNTOLD):
        return False
    rest = value[value.rfind(UNTOLD) + 1:]
    ours = {name.casefold() for name in names} | {".."}
    return any(part.casefold() in ours for part in re.split(r"[\\/]", rest)) or (not rest.strip("/\\") and named)


def renamed(line: str, lexed: list[list[str]]) -> list[list[str]]:
    """Each command of a line as bash runs it whose program bash names otherwise than the one reader (`handed`) does,
    `lexed` being that reader's commands: `$'cu\\x72l'` and `c\\url` are `curl` to bash (brief 343, review 342 point
    3). [] where bash's reading cannot be made: the guard's own card asks then (`handed.reading`)."""
    bashed = handed.as_bash(line)
    differ = [] if bashed.why else [list(one.words) for one in bashed.commands if one.words and list(one.words) not in lexed]
    named = {handed.program(read.words[0]) for words in lexed if differ and (read := handed.read(words)).words}
    return [words for words in differ if (read := handed.read(words)).words and handed.program(read.words[0]) not in named]
