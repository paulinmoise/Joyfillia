"""How bash fills in a word it reads, as far as the line tells (brief 343): the one filler of a word of a bash line.

Owned by `bash_writes`, whose `writes` judges each place a command writes or reads as every value it may take here
(`Scope.values`). A line handed to cmd or PowerShell keeps its own filler (`handed.resolved`, their reader's).

What it fills: a name the line sets (plainly; by `export`, `declare`, `typeset`, `local`, `readonly`; by `for … in`;
as an array; `$1`… from `set --` and from the arguments of a function the line defines), an environment name the
guard knows (`environment`), the plain forms of `${…}`, braces `{a,b}`, `$(echo …)` or `$(pwd)` of words it can
fill, and `~` where the line sets `HOME` (brief 367). A name takes every value the line gives it, wherever (a loop may run a later set first). What it cannot fill (a
`$(…)` that runs any other program, `read`, a name the line does not set and the guard does not know, `$1` given by
whoever runs the line) is `UNTOLD`: a letter no word bash reads can hold (`bash_reading` cannot read a line with a
null), so a rule can tell where it stands. A value that starts with it has a start that cannot be told.

A name the line does not set and the guard does not know may be empty, so it takes both "" and `UNTOLD`; so does a
name bound by reference (`declare -n`), `$0` (a child shell's first argument), and the placeholder of `xargs -I`. A
name's value is also taken split at the letters `IFS` may hold. Bounded as it goes (review 344, point 1): a word takes
at most `MOST_VALUES` values and a name `MOST_SETS`; filling nests at most `MOST_DEPTH` deep and each word is filled
once at each depth; braces open one group at a time and past `MOST_OPENED` words the line cannot be told (`TooMany`);
a cut of a value longer than `MOST_CUT` is not made. It reads no disk and runs nothing.
"""

from __future__ import annotations

import fnmatch
import itertools
import math
import os
import re
import tempfile
from collections.abc import Iterable, Mapping

from . import handed, program_words

UNTOLD = "\0"
_FILLED = re.compile(r"[$`{]")
_TILDE = re.compile(r"(?:[A-Za-z_]\w*=)?~(?:/|$)")  # bash fills a tilde after `name=` in any word (`dd of=~/x`)
MOST_VALUES = 16
MOST_SETS = 8
MOST_DEPTH = 4
MOST_OPENED = 256
MOST_CUT = 4096
SHORT_NAME = re.compile(r"~\d")
"""A part that may be a Windows short name (`ENV~1` for `.env`, `MCP-TO~1`): only Windows can say of what (brief 350)."""
TOO_MANY = f"a word of it opens into more than {MOST_OPENED} words"


class TooMany(Exception):
    """A word whose braces open into more than `MOST_OPENED` words: the line cannot be told (`TOO_MANY`)."""


_NAME = re.compile(r"[A-Za-z_]\w*")
_BRACED = re.compile(r"([A-Za-z_]\w*|\d+|[@*#?$!-])(\[[^\]]*\])?(.*)$", re.DOTALL)
_SLICE = re.compile(r":\s*(-?\d+)(?:\s*:\s*(-?\d+))?$")
_SETTERS = frozenset({"export", "declare", "typeset", "local", "readonly"})
_SPACES = " \t\n"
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
    """`{a,b}` as bash opens it into one word each (not `${…}`, nor inside `$(…)`), one group at a time, each word once:
    past `MOST_OPENED` words, `TooMany` (review 344, point 1: opened all at once, 40 groups took hours)."""
    done: list[str] = []
    todo, seen = [word], {word}
    while todo:
        one = todo.pop()
        opened = _one_group(one)
        if opened is None:
            done.append(one)
        for each in reversed(opened or ()):
            if each not in seen:
                seen.add(each)
                todo.append(each)
        if len(done) + len(todo) > MOST_OPENED:
            raise TooMany(TOO_MANY)
    return done


def _one_group(word: str) -> list[str] | None:
    """The words the first group of a word that holds a comma opens into; None when it has none."""
    at = 0
    while at < len(word):
        if word.startswith("$(", at):
            end = _closing(word, at + 1, "(", ")")
            at = len(word) if end < 0 else end + 1
            continue
        if word[at] != "{" or (at and word[at - 1] == "$"):
            at += 1
            continue
        end = _closing(word, at, "{", "}")
        if end < 0:
            return None
        inside, level, pieces, start = word[at + 1:end], 0, [], 0
        for index, letter in enumerate(inside):
            level += letter == "{"
            level -= letter == "}"
            if letter == "," and level == 0:
                pieces.append(inside[start:index])
                start = index + 1
        if pieces:
            return [word[:at] + piece + word[end + 1:] for piece in (*pieces, inside[start:])]
        at = end + 1
    return None


class Scope:
    """What one line sets its names to, read once from bash's reading of it (`handed.as_bash`)."""

    def __init__(self, bashed, here: str | None, known: Mapping[str, str]) -> None:
        self.here, self.known, self.lettered = here, dict(known), bashed.lettered
        self.sets: dict[str, list[str]] = {}
        self.given: list[str] = []  # `$1`…: what `set --` and a call of the line's own function give
        self.refs = {name.split("=", 1)[0] for command in bashed.commands if command.words[:1] and command.words[0]
                     in _SETTERS and any(one[:1] == "-" and "n" in one for one in command.words[1:])
                     for name in command.words[1:] if _NAME.match(name)}  # `declare -n r=d`: r is d's, untold
        self.holes = {hole for command in bashed.commands if (hole := program_words.xargs_hole(list(command.words)))}
        moved = False
        for command in bashed.commands:
            for one in command.assigned:
                self._assign(one)
            words = command.words
            if not words:
                continue
            first = words[0]
            if first in _SETTERS:
                for one in words[1:]:
                    if "=" in one and not one.startswith(("-", "+")):
                        self._assign(one)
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
        self.done: dict[tuple[str, int], list[str]] = {}
        self.split: str | None = _SPACES  # where bash may split a name's value; None: at letters it cannot tell
        ifs = "".join(value for one in self.sets.get("IFS", ()) for value in self._fill(one, 0))
        self.split = None if UNTOLD in ifs else _SPACES + ifs
        self.done.clear()

    def _assign(self, one: str) -> None:
        """`NAME=value`, and `NAME+=value`, which joins to each value the name had; the whole chain is the last kept. One
        joined from other names may be joined again (a loop)."""
        name, value = one.split("=", 1)
        joins, name = name.endswith("+"), name.rstrip("+").split("[", 1)[0]
        had = self.sets.get(name, [*filter(None, [self.known.get(name)])]) if joins else []
        self._set(name, value)
        if had:  # `$A` before a letter is another name: `${A}`
            joined = [re.sub(r"\$(\w+)$", r"${\1}", before) + value for before in had]
            again = [f"${{{name}}}{value}"] if "$" in value else []
            kept = list(dict.fromkeys([*self.sets[name], *again, *joined]))
            self.sets[name] = kept if len(kept) <= MOST_SETS else [UNTOLD, *kept[1 - MOST_SETS:]]

    def _set(self, name: str, value: str) -> None:
        value = UNTOLD if name in self.refs else value
        values = self.sets.setdefault(name, [])
        if len(values) < MOST_SETS:
            values.append(value)
        elif UNTOLD not in values:
            values[-1] = UNTOLD  # past what is followed: it may be anything

    def values(self, word: str) -> list[str]:
        """Every value a word may take as bash fills it in, `UNTOLD` where a part cannot be told; the word itself
        when bash fills nothing in it."""
        fills = _FILLED.search(word) or self._homed(word)
        found = self._fill(word, 0) if fills else [word]  # nothing to fill: a 64 KiB word, unread
        holed = [value.replace(hole, UNTOLD) for hole in self.holes if hole in word for value in found]
        return _bounded([*found, *holed]) if holed else found

    def _homed(self, word: str) -> bool:
        """Whether a word starts with the home (`~`, or `of=~`) on a line that sets `HOME`, which bash reads it from."""
        return "HOME" in self.sets and _TILDE.match(word) is not None

    def _fill(self, word: str, depth: int) -> list[str]:
        """Every value of a word at a depth of filling, each word filled once at each depth (`done`)."""
        if (word, depth) not in self.done:
            self.done[(word, depth)] = self._filled(word, depth)
        return self.done[(word, depth)]

    def _filled(self, word: str, depth: int) -> list[str]:
        if depth > MOST_DEPTH:
            return [UNTOLD]
        found: list[str] = []
        for opened in [word] if word in self.lettered else _braces(word):
            if self._homed(opened):
                found += self._fill(opened.replace("~", "$HOME", 1), depth + 1)
            spelled = [""]
            for filled, text in _parts(opened):
                values = self._expansion(text, depth) if filled else [text]
                spelled = _bounded(done + value for done in spelled for value in values)
            found += spelled
        return _bounded(found, MOST_OPENED)  # each word braces open is kept (a keys path may be the 21st)

    def _name(self, name: str, depth: int) -> list[str]:
        if name in self.sets:
            values = _bounded(value for one in self.sets[name] for value in self._fill(one, depth + 1))
            if name in self.known and name != "PWD":  # set for one command only, the next has the one it had
                values = _bounded([*values, self.known[name]])
            if self.split is None:
                return _bounded([*values, UNTOLD])
            if not any(letter in value for value in values for letter in self.split):
                return values
            pieces = [piece for value in values for piece in re.split(f"[{re.escape(self.split)}]+", value) if piece]
            return _bounded([*values, *pieces])
        if name in self.known:
            return [self.known[name]]
        if name in _NUMBERS:
            return ["1"]
        if name == "0":
            return ["bash", UNTOLD]  # `bash -c '…$0…' x`: a child shell's first argument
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
        if len(value) > MOST_CUT and rest[:1] in "#%/":
            return UNTOLD  # a pattern tried at every letter of a long value: not made (review 344, point 1)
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


def _bounded(values: Iterable[str], most: int = MOST_VALUES) -> list[str]:
    """At most `most` values, each once; past that the last is `UNTOLD`: what is not followed may be anything."""
    found = list(dict.fromkeys(values))
    return found if len(found) <= most else [*found[:most - 1], UNTOLD]


_LISTED = re.compile(r"\$[@*]|\$\{[^}]*[@*]|\{[^{}]*(?:,|\.\.)")
MOST_READINGS = 256
"""Two words with every value a word takes (`MOST_VALUES`) beside each other."""


def _opened(values: tuple[str, ...]) -> list[list[str]]:
    """What bash may open one word into, where that is several: a list (`$@`, `${A[@]}`, braces), a value with a blank,
    or one that `IFS` splits (its first and last piece are values too): every value, the same with those that are
    split left out, and with their pieces left out (quoted). A name set twice is one word at a time: none."""
    made = [one for one in values[1:] if one]
    split = [one for one in made if one.startswith(others := tuple(other for other in made if other != one))
             and one.endswith(others)]
    several = len(made) > 1 and (split or _LISTED.search(values[0]) or any(re.search(r"\s", one) for one in made))
    pieces = {piece for one in split for piece in one.split()}
    return [made, [one for one in made if one not in split], [one for one in made if one not in pieces]] if several else []


def readings(words: Iterable[tuple[str, ...]]) -> list[list[str]]:
    """The words of a command as bash may hand them to its program (brief 367), each reading once; `words` as
    `bash_writes.Filled.values` gives them, as written and then what bash fills them in to. Every value beside
    every other (past `MOST_READINGS`, each value once at least); the same with a word filled to nothing left out, as
    bash leaves an unquoted one; and the values of a word that opens into several (`_opened`) one after another.
    More than that is not looked at (`too_many`): a rule that judges the readings asks."""
    words = list(words)
    each = [list(one[1:] or one) for one in words]
    rows = list(itertools.islice(itertools.product(*each), MOST_READINGS))
    rows += [[one[min(at, len(one) - 1)] for one in each] for at in range(max(map(len, each), default=0))]
    rows += [[value for value, one in zip(row, words) if value or len(one) == 1] for row in rows]
    if any(opened := [_opened(one) for one in words]):
        parts = [[*several, *([value] for value in one)] for one, several in zip(each, opened)]
        rows += [list(itertools.chain(*row)) for row in itertools.islice(itertools.product(*parts), 2 * MOST_READINGS)]
    return [list(row) for row in dict.fromkeys(map(tuple, rows)) if row]


def too_many(words: Iterable[tuple[str, ...]]) -> bool:
    """Whether a command has more readings than are made (`readings`)."""
    counts = [(len(one[1:] or one), len(_opened(one))) for one in words]
    return (math.prod(values for values, _ in counts) > MOST_READINGS
            or any(more for _, more in counts) and math.prod(map(sum, counts)) > 2 * MOST_READINGS)


SETS_THERE = re.compile(rf"[${UNTOLD}][\w:]*=")
"""The first two words of a line PowerShell reads that sets a name (`$x = 1`, `$env:CI="1"`): that name is no place."""
_OTHER_SHELLS = re.compile(r"\$env:(\w+)|%(\w+)%|!(\w+)!", re.IGNORECASE)


def by_other_shells(word: str, text: str) -> str:
    """A word with each name only cmd or PowerShell fills in (`%W%`, `!W!`, `$env:W`) as one that cannot be told, where
    the line sets that name or the engine's environment does not hold it (brief 367): what they set is not followed."""
    def told(found: re.Match) -> str:
        name = found.group(1) or found.group(2) or found.group(3)
        known = os.environ.get(name) is not None or name.upper() == "USERPROFILE"  # the home: `own_places._HOME_SIGN`
        return found.group() if known and not re.search(rf"\b{name}\s*=", text, re.IGNORECASE) else UNTOLD
    return _OTHER_SHELLS.sub(told, word)


def untold_ours(value: str, names: Iterable[str], named: bool, *, followed: Iterable[str] = (),
                climbs: bool = True) -> bool:
    """Whether a value whose start cannot be told (`UNTOLD`) may be one of Joyfillia's own places (brief 343, the
    approval's narrowed rule; review 344, point 2): what follows the untold part names one (a part in `names`, one in
    `followed` with a part after it, `..` where it `climbs`; a pattern of three letters of one, `_named`), the rest
    has the data folder's shape (`_shaped`), or all of it is untold and the line names one elsewhere (`named`). A start
    that is told (`src/$f`, `./$name.txt`) is judged as the place it is."""
    if not value.startswith(UNTOLD):
        return False
    parts = [part.casefold() for part in re.split(r"[\\/]", value[value.rfind(UNTOLD) + 1:]) if part]
    if not parts:
        return named
    ours, deeper = {name.casefold() for name in names}, {name.casefold() for name in followed}
    return any((climbs and part == "..") or _named(part, ours) or (at + 1 < len(parts) and _named(part, deeper))
               for at, part in enumerate(parts)) or _shaped(parts, ours, deeper)


def _named(part: str, names: set[str]) -> bool:
    """A part that is one of the names, or a pattern of three letters of one or more that bash may open into it
    (`pro*`, `p?ofiles`, `.[e]nv`, `?onfig.yaml`). A file's ending is no letter of a name (`*.json`, `*.db`), and `*`,
    `c*` or `.*` could open into anything: no sign of Joyfillia's data (review 345, point 1). A short name may stand for
    any of them, and after a start that cannot be told there is no path to ask Windows about (brief 350)."""
    if part in names or SHORT_NAME.search(part) or re.search(r"~[?*[]", part):  # `ENV~?`, `ENV~[0-9]` (352)
        return True
    letters = re.sub(r"(?<=.)\.\w+$", "", re.sub(r"\[[^]]*\]", "", re.sub(r"\[(\w)\]", r"\1", part)))
    return sum(letter.isalnum() for letter in letters) >= 3 and _opens_into(part, names)


def _shaped(parts: list[str], names: set[str], deeper: set[str]) -> bool:
    """The data folder's shape in a globbed rest, however few its letters: a part bash may open into `profiles` and a
    key file two parts on (`p*/g*/.e*`, `*/gina/.e*`; review 344, point 3)."""
    return any(_opens_into(part, deeper) and any(_opens_into(later, names) for later in parts[at + 2:])
               for at, part in enumerate(parts))


def _opens_into(part: str, names: set[str]) -> bool:
    """One of the names, or a pattern bash may open into one (`*` opens into no dot-name)."""
    return part in names or (bool(re.search(r"[*?[]", part)) and any(
        fnmatch.fnmatchcase(name, part) and (not name.startswith(".") or part.startswith(".")) for name in names))


def renamed(line: str, lexed: list[list[str]]) -> list[list[str]]:
    """Each command of a line as bash runs it whose program bash names otherwise than the one reader (`handed`) does,
    `lexed` being that reader's commands: `$'cu\\x72l'` and `c\\url` are `curl` to bash (brief 343, review 342 point
    3). [] where bash's reading cannot be made: the guard's own card asks then (`handed.reading`)."""
    bashed = handed.as_bash(line)
    seen = {tuple(words) for words in lexed}  # each command read once, however often the line repeats it
    differ = [] if bashed.why else [list(one) for one in dict.fromkeys(one.words for one in bashed.commands)
                                    if one and one not in seen]
    named = {handed.program(read.words[0]) for words in seen if differ and (read := handed.read(list(words))).words}
    return [words for words in differ if (read := handed.read(words)).words and handed.program(read.words[0]) not in named]


_BRACKETS, _ITS_NAME = ("<(", ">("), "/dev/fd/63"


def moves(words: list[str]) -> bool:
    """Whether a command, read past what stands before it, moves the work of a bash line (`cd`, `pushd`, `popd`)."""
    return bool(words) and handed.program(words[0]) in _MOVERS


def bracketed(line: str) -> list[tuple[int, int, list[str]]]:
    """Each command of a line with a `<(…)` or `>(…)` among its words, whole: the name bash hands the program where the
    bracket stood, and its arrows behind (`gh pr > >(tee log) create` is `gh pr create > /dev/fd/63`). The one reader
    (`handed`) ends a command at a bracket and reads what is inside, and what stands behind it, as commands of their
    own; that stays, and this is judged beside it (brief 411). With each, how many moves of the line stand before it and
    behind it: so a reader that follows them judges it where it runs. [] where bash's reading cannot be made."""
    found: dict[tuple[str, ...], list[tuple[int, list[str]]]] = {}
    moved = 0
    for one in handed.as_bash(line).commands if any(sign in line for sign in _BRACKETS) else ():
        arrows = [*one.arrows, *(("<", file) for file in one.taken)]
        if one.words and any(word.startswith(_BRACKETS) for word in (*one.words, *(file for _, file in arrows))):
            words = program_words.bare([*one.assigned, *one.words])
            for arrow, file in arrows:
                words += [program_words.Word(arrow, (at for at, sign in enumerate(arrow) if sign in "<>|")), program_words.Word(file)]
            whole = [program_words.Word(_ITS_NAME) if word.startswith(_BRACKETS) else word for word in words]
            places = found.setdefault(tuple(whole), [])
            if not places or places[-1][0] != moved:  # once for each place the same command stands in
                places.append((moved, whole))
        moved += any(handed.program(word) in _MOVERS for word in one.words) and moves(handed.read(program_words.bare(one.words)).words)
    return sorted(((before, moved - before, whole) for places in found.values() for before, whole in places), key=lambda one: one[0])


def given_back(whole: list[list[str]]) -> set[str]:
    """The programs that have their verb in every command `bracketed` gives of them. Only for these may the question of
    a verb the lexer cut off at a bracket rest (`program_words.verb_cut_off`): the command is judged whole. The
    bracket's own name is no verb, but it may be a switch's value (`git -C <(a) push`)."""
    told: dict[str, bool] = {}
    for words in whole:
        loose = program_words.unarrowed(handed.read(words).words)
        if loose:
            verb = next((word for before, word in itertools.pairwise(loose) if not word.startswith("-")
                         and not (word == _ITS_NAME and before.startswith("-"))), _ITS_NAME)
            name = handed.program(loose[0])
            told[name] = told.get(name, True) and verb != _ITS_NAME
    return {name for name, all_told in told.items() if all_told}
