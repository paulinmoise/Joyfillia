"""A command line as bash reads it (brief 335): each command's words and arrows, or why that cannot be told.

Owned by `handed`: its `as_bash` is the one door, and no other module calls this one. The engine runs a `terminal`
command under `bash -c` (Git's bash on Windows: `tools/environments/local.py`), so this is the reading that counts;
the add-on's other readers (`handed._lex`, `folder._both_readings`) read cmd and PowerShell as well, and where they
read a line otherwise than bash, the rules judge both (`bash_writes`: keep the stricter).

What it reads as bash does: single and double quotes, `$'…'` (its escapes decoded) and `$"…"`, a backslash outside
quotes, comments, every operator, every arrow (`[n]>`, `>>`, `>|`, `<>`, `&>`, `&>>`, `>&`, stuck to a word, to a
name set in front of a command, or to a here-document), here-documents and here-strings, `$(…)`, backticks, `${…}`,
`$((…))`, `<(…)` and `>(…)`, `( … )`, `{ …; }`, the shell's own words (`if`, `do`, `done`…), and the literal line
of `bash -c`, `sh -c` and `eval`. A word bash fills in when it runs keeps its `$`, backtick, pattern or brace as
written, so a rule takes it as made. What it does not read (`case`, a stream named by a variable, an escape of
`$'…'` it does not decode, a carriage return, a quote left open...) is said (`Bashed.why`), never guessed: a rule
that meets it asks.

It reads text an attacker may have written: one pass, a ceiling on the line's length (`MOST_LENGTH`), on nesting
(`MOST_DEPTH`) and on what nested parts read again (`MOST_READ`); past any, it cannot read. It runs nothing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MOST_LENGTH = 64 * 1024
MOST_DEPTH = 16
MOST_READ = 4 * MOST_LENGTH  # characters read in all, a backtick's or a `bash -c` line read again included

TOO_LONG = "it is too long for Joyfillia to read as the shell reads it"
TOO_DEEP = "it nests commands more deeply than Joyfillia reads"
UNENDED = "a quote or a bracket in it is not closed"
CARRIAGE = "it holds a carriage return or a null character, which the shell reads otherwise than Joyfillia"
NAMED_STREAM = "it writes to a stream named by a variable ({name}>)"
CASE = "it uses the shell's case statement, which Joyfillia does not read"
BRACKET = "a bracket in it is used in a way Joyfillia does not read"
ESCAPE = "it spells a letter with an escape Joyfillia does not read"
NO_TARGET = "an arrow in it points at nothing"
SPANNING = "a quote spans lines while a here-document waits"
STARTUP = "it names a file the shell runs before the command (BASH_ENV, ENV)"
SETS_A_PROGRAM = "it sets the program a name runs (hash -p, enable -f)"

_META = frozenset(" \t\n|&;()<>")
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\[[^\]]*\])?\+?=")
_NAMED_STREAM = re.compile(r"^\{[A-Za-z_][A-Za-z0-9_]*\}$")
_FIRST_WORDS = frozenset({"!", "time", "{", "if", "then", "else", "elif", "do", "while", "until", "coproc"})
_ALONE = frozenset({"fi", "done", "}"})
_HEADERS = frozenset({"for", "select"})
_ARROWS = ("&>>", "&>", ">>", ">|", ">&", "<<<", "<<-", "<<", "<>", "<&", ">", "<")
_READS = frozenset({"<", "<<<"})
_SIMPLE = {"a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v",
           "\\": "\\", "'": "'", '"': '"', "?": "?"}
_HEX = frozenset("0123456789abcdefABCDEF")
_SPECIAL = frozenset("@*#?$!-0123456789")
_SHELLS = frozenset({"bash", "sh", "dash"})
_IN_FRONT = frozenset({"env", "sudo", "nohup", "command", "builtin", "exec", "nice", "time"})


_FILLED = frozenset({"PS0", "PS1", "PS2", "PS4", "BASH_ENV", "ENV"})
"""Names whose value bash fills in as it fills a double-quoted string (a prompt, the file a shell runs first): a
`$(…)` in it runs."""
_TAKES_LINES = {
    "mapfile": ("d:n:O:s:u:C:c:t", {"C": True}),
    "readarray": ("d:n:O:s:u:C:c:t", {"C": True}),
    "compgen": ("abcdefgjksuvo:A:G:W:F:C:X:P:S:", {"C": True, "W": False}),
    "complete": ("abcdefgjksuvprDEIo:A:G:W:F:C:X:P:S:", {"C": True, "W": False}),
    "bind": ("lpsvPSVXf:q:u:m:r:x:", {"x": True}),
}
"""bash's own commands that take a line to run later, by option (bash's manual, "Bash Builtin Commands"): the
option letters as `getopts` reads them, and for each that hands a line whether it is run as a line (True) or filled
in as a double-quoted string (False)."""
_SETS_PROGRAM = {"hash": ("lrp:dt", "p"), "enable": ("adnpsf:", "f")}
"""`hash -p file name` and `enable -f file name`: the program a name runs, set to a file."""


def _options(words: list[_Word], spec: str) -> list[tuple[str, str]]:
    """A builtin's options as `getopts` reads them (`spec`: letters, `:` after one that takes a value): (letter,
    value) for each, to the first word that is not one or `--`."""
    found: list[tuple[str, str]] = []
    at = 0
    while at < len(words):
        text = words[at].text
        if text == "--" or not text.startswith("-") or text == "-":
            break
        at += 1
        place = 1
        while place < len(text):
            letter = text[place]
            takes = spec.find(letter + ":") >= 0
            if takes:
                value = text[place + 1:]
                if not value and at < len(words):
                    value = words[at].text
                    at += 1
                found.append((letter, value))
                break
            found.append((letter, ""))
            place += 1
    return found


def _bound(value: str) -> str:
    """The command of `bind -x 'keyseq: command'`: what follows the key sequence and its colon, a pair of double
    quotes round it taken off, as bash takes them off."""
    rest = value.lstrip()
    if rest.startswith('"'):
        end = 1
        while end < len(rest) and rest[end] != '"':
            end += 2 if rest[end] == "\\" else 1
        rest = rest[end + 1:]
    else:
        rest = rest[rest.find(":"):] if ":" in rest else ""
    rest = rest.lstrip(" \t")
    rest = rest[1:].strip() if rest.startswith(":") else rest.strip()
    return rest[1:-1] if len(rest) > 1 and rest[0] == rest[-1] == '"' else rest


@dataclass(frozen=True)
class Command:
    """One simple command as bash runs it: the names set in front of it, its words, and its arrows (the arrow as
    written, fd included, and the word it points at). A copy of a stream (`>&2`, `2>&1`, `1>&-`) is no arrow."""

    words: tuple[str, ...] = ()
    assigned: tuple[str, ...] = ()
    arrows: tuple[tuple[str, str], ...] = ()
    taken: tuple[str, ...] = ()  # the files its `<` reads (review 339: another Agent's keys, `cat <$'…'`)


@dataclass(frozen=True)
class Bashed:
    """A line as bash reads it: `why` is '' when it is read whole, or why it cannot be; `commands`, every command it
    runs, nested ones (`$(…)`, a here-document's, `bash -c`'s) included, in the order they are written."""

    why: str = ""
    commands: tuple[Command, ...] = ()
    names: tuple[tuple[str, tuple[str, ...]], ...] = ()  # what `for NAME in …` and `NAME=(…)` set a name to (brief 343)
    functions: frozenset[str] = frozenset()  # the names of the functions the line defines (`f() { …; }`)
    lettered: frozenset[str] = frozenset()  # words whose braces are only quoted or escaped: bash opens none (345)


class _Unsure(Exception):
    pass


@dataclass
class _Word:
    text: str
    made: bool  # bash fills part of it in when it runs: `$`, a backtick, a pattern, a brace, `~`
    quoted: bool
    plain_until: int  # how many of its first letters were written with no quote or backslash


class _Budget:
    def __init__(self) -> None:
        self.read = 0
        self.names: list[tuple[str, tuple[str, ...]]] = []
        self.functions: set[str] = set()
        self.braces: tuple[set[str], set[str]] = (set(), set())  # words with a brace as a letter; with one bash opens


def reading(text: str) -> Bashed:
    """The one door (`handed.as_bash`)."""
    if len(text) > MOST_LENGTH:
        return Bashed(why=TOO_LONG)
    found: list[tuple[int, int, Command]] = []
    budget = _Budget()
    try:
        _Reader(text, 0, budget, found, 0).whole()
    except _Unsure as unsure:
        return Bashed(why=str(unsure))
    except RecursionError:
        return Bashed(why=TOO_DEEP)
    return Bashed(commands=tuple(command for _at, _n, command in sorted(found, key=lambda one: one[:2])),
                  names=tuple(budget.names), functions=frozenset(budget.functions),
                  lettered=frozenset(budget.braces[0] - budget.braces[1]))


def _ansi_at(text: str, at: int) -> tuple[str, int]:
    """`$'…'` opened at `at` (its `$`), its escapes decoded as bash does, and where it ends. An escape not decoded
    here, or a null letter, cannot be told (`_Unsure`)."""
    at += 2
    out: list[str] = []
    while at < len(text):
        ch = text[at]
        if ch == "'":
            at += 1
            return "".join(out), at
        if ch != "\\":
            out.append(ch)
            at += 1
            continue
        escape = text[at + 1:at + 2]
        at += 2
        if escape in _SIMPLE:
            out.append(_SIMPLE[escape])
            continue
        if escape in "01234567" and escape:
            digits = escape
            while len(digits) < 3 and at < len(text) and text[at] in "01234567":
                digits += text[at]
                at += 1
            value = int(digits, 8)
        elif escape in ("x", "u", "U"):
            most = {"x": 2, "u": 4, "U": 8}[escape]
            digits = ""
            while len(digits) < most and at < len(text) and text[at] in _HEX:
                digits += text[at]
                at += 1
            if not digits:
                raise _Unsure(ESCAPE)
            value = int(digits, 16)
        else:
            raise _Unsure(ESCAPE)
        if value == 0 or value > 0x10FFFF or 0xD800 <= value <= 0xDFFF or (escape in "01234567x" and value > 0x7F):
            raise _Unsure(ESCAPE)  # a null letter ends the word; a byte past ASCII is not one letter
        out.append(chr(value))
    raise _Unsure(UNENDED)


def ansi_c(body: str) -> str | None:
    """The text of `$'body'` as bash decodes it, for a reader that meets one (`handed.pieces`, review 344 point 4);
    None where it cannot be told."""
    try:
        value, at = _ansi_at(f"$'{body}'", 0)
    except _Unsure:
        return None
    return value if at == len(body) + 3 else None


class _Reader:
    def __init__(self, text: str, depth: int, budget: _Budget, found: list, offset: int) -> None:
        if depth > MOST_DEPTH:
            raise _Unsure(TOO_DEEP)
        budget.read += len(text)
        if budget.read > MOST_READ:
            raise _Unsure(TOO_LONG)
        self.text, self.at, self.depth, self.budget, self.found, self.offset = text, 0, depth, budget, found, offset
        self.waiting: list[tuple[str, bool, bool]] = []  # here-documents: end word, tabs taken off, taken as written
        self.nested = 0

    # ── a list of commands ──

    def whole(self) -> None:
        self._list(None)

    def _list(self, closer: str | None) -> None:
        text = self.text
        words: list[_Word] = []
        arrows: list[tuple[str, str]] = []
        start = self.at
        testing = False  # inside `[[ … ]]`: `<`, `>`, brackets and `&&` are its own words
        last_end = -1  # where the last word ended, for `a=(1 2)`

        def finish() -> None:
            nonlocal words, arrows, testing
            self._command(words, arrows, start)
            words, arrows, testing = [], [], False

        while True:
            self._blanks()
            if self.at >= len(text):
                finish()
                if closer is not None:
                    raise _Unsure(UNENDED)
                return
            if not words and not arrows:
                start = self.at
            ch = text[self.at]
            if text.startswith("\\\n", self.at):
                self.at += 2
                continue
            if ch == "#":
                end = text.find("\n", self.at)
                self.at = len(text) if end < 0 else end
                continue
            if ch == "\n":
                finish()
                self.at += 1
                self._bodies()
                continue
            if testing and (ch in "<>()" or text.startswith(("&&", "||"), self.at)):
                size = 2 if text.startswith(("&&", "||"), self.at) else 1
                words.append(_Word(text[self.at:self.at + size], False, False, size))
                self.at += size
                continue
            if ch == ")":
                if closer != ")":
                    raise _Unsure(BRACKET)
                finish()
                self.at += 1
                return
            if ch == "(":
                if not arrows and all(not one.quoted and one.text in _FIRST_WORDS for one in words):
                    if text.startswith("((", self.at):
                        self.at += 2
                        self._arithmetic()
                        continue
                    self.at += 1
                    self._enter()
                    self._list(")")
                    self.nested -= 1
                    continue
                if last_end == self.at and _ASSIGNMENT.match(words[-1].text) and words[-1].text.endswith("="):
                    self.at += 1
                    name = words[-1].text.rstrip("=").rstrip("+").split("[", 1)[0]
                    self.budget.names.append((name, self._array()))
                    words[-1].made = True
                    last_end = -1
                    continue
                after = self.at + 1
                while after < len(text) and text[after] in " \t":
                    after += 1
                named = len(words) == 1 or (len(words) == 2 and not words[0].quoted and words[0].text == "function")
                if named and not words[-1].quoted and text[after:after + 1] == ")":
                    self.budget.functions.add(words[-1].text)
                    self.at = after + 1  # `f() …`: a function's name; its body is read as commands
                    words = []
                    continue
                raise _Unsure(BRACKET)
            if text.startswith(("<(", ">("), self.at):
                word = self._word()
                words.append(word)
                last_end = self.at
                continue
            if text.startswith("&>", self.at) or ch in "<>":
                self._arrow("", arrows)
                continue
            if ch in ";&|":
                pair = text[self.at:self.at + 2]
                if pair in (";;", ";&"):
                    raise _Unsure(CASE)
                finish()
                self.at += 2 if pair in ("&&", "||", "|&") else 1
                continue
            word = self._word()
            last_end = self.at
            if self.at < len(text) and text[self.at] in "<>" and not testing:
                if not word.quoted and word.text.isdigit():
                    self._arrow(word.text, arrows)
                    continue
                if not word.quoted and _NAMED_STREAM.match(word.text):
                    raise _Unsure(NAMED_STREAM)
                if text[self.at + 1:self.at + 2] == "(":
                    raise _Unsure(BRACKET)
            if word.text or word.quoted:
                if not words and not word.quoted and not word.made and word.text == "case":
                    raise _Unsure(CASE)
                if not words and not word.quoted and word.text == "[[":
                    testing = True
                if testing and not word.quoted and word.text == "]]":
                    testing = False
                words.append(word)

    def _command(self, words: list[_Word], arrows: list[tuple[str, str]], start: int) -> None:
        """One command, as bash runs it: the shell's own words in front taken off, the names set in front of it
        apart, and every string it hands bash to run, now or later, read as a line of its own (`_kept`). Walked by
        index: a long run of `!` or of names set costs its length (review 339)."""
        at = 0
        while at < len(words) and not words[at].quoted and not words[at].made:
            first = words[at].text
            if first in _FIRST_WORDS:
                at += 1
            elif first == "function":
                at += 2
            elif first in _HEADERS or (first in _ALONE and len(words) - at == 1):
                if first in _HEADERS and at + 1 < len(words):  # `for x in …`: what the name is set to, each time
                    given = words[at + 3:] if at + 2 < len(words) and words[at + 2].text == "in" else None
                    self.budget.names.append((words[at + 1].text, ("$@",) if given is None else tuple(
                        one.text for one in given)))
                at = len(words)  # its words are filled in (read above) but not run
            else:
                break
        begins = at
        while at < len(words) and (found := _ASSIGNMENT.match(words[at].text)) and found.end() <= words[at].plain_until:
            at += 1
        assigned = [one.text for one in words[begins:at]]
        words = words[at:]
        if any(one.startswith("HISTFILE=") for one in assigned):  # the shell writes its history there as it ends
            arrows = [*arrows, *((">", one.split("=", 1)[1]) for one in assigned if one.startswith("HISTFILE="))]
        taken = tuple(target for arrow, target in arrows if arrow.lstrip("0123456789") == "<")
        arrows = [(arrow, target) for arrow, target in arrows if arrow.lstrip("0123456789") != "<"]
        if words or assigned or arrows or taken:
            self.found.append((self.offset + start, len(self.found),
                               Command(tuple(one.text for one in words), tuple(assigned), tuple(arrows), taken)))
        for inner, as_line in self._kept(words, assigned):
            reader = _Reader(inner, self.depth + 1, self.budget, self.found, self.offset + start)
            if as_line:
                reader.whole()
            else:
                reader._double(None)  # a string bash fills in as it would in double quotes: what it runs is read

    def _kept(self, words: list[_Word], assigned: list[str]) -> list[tuple[str, bool]]:
        """Every string a command hands bash to run, now or later, as (text, read as a whole line): the line of
        `bash -c`, `sh -c` and `eval` (`_handed_line`); the operand of `trap`; the value of `alias name=value`; the
        callback of `mapfile`/`readarray -C`; `compgen`/`complete -C` and the words of their `-W` (filled in when
        a completion is made); the command of `bind -x`; `PROMPT_COMMAND`; and `PS0`…`PS4`, `BASH_ENV` and `ENV`,
        which bash fills in as it fills a double-quoted string. A file bash would run first (`BASH_ENV`, `ENV` in
        front of a shell) or a program set for a name (`hash -p`, `enable -f`) cannot be told (review 339)."""
        found: list[tuple[str, bool]] = []
        for one in assigned:
            name, value = one.split("=", 1)
            name = name.rstrip("+")
            if name == "PROMPT_COMMAND":
                found.append((value, True))
            elif name in _FILLED:
                found.append((value, False))
        inner = self._handed_line(words)
        if inner is not None:
            found.append((inner, True))
        if not words or words[0].made or words[0].quoted:
            return found
        name = words[0].text
        rest = words[1:]
        if name in _SHELLS and any(one.split("=", 1)[0].rstrip("+") in ("BASH_ENV", "ENV") for one in assigned):
            raise _Unsure(STARTUP)
        if name in ("export", "declare", "typeset", "local", "readonly"):
            for one in rest:
                if not one.text.startswith(("-", "+")) and "=" in one.text:
                    key, value = one.text.split("=", 1)
                    key = key.rstrip("+")
                    if key == "BASH_ENV":
                        raise _Unsure(STARTUP)
                    if key == "PROMPT_COMMAND":
                        found.append((value, True))
                    elif key in _FILLED:
                        found.append((value, False))
        elif name == "trap":
            at = 0
            while at < len(rest) and rest[at].text.startswith("-") and rest[at].text != "-":
                if rest[at].text == "--":
                    at += 1
                    break
                if set(rest[at].text[1:]) & set("lp"):
                    return found  # `trap -l`, `trap -p`: they print
                at += 1
            operands = rest[at:]
            if len(operands) > 1 and operands[0].text != "-":
                found.append((operands[0].text, True))
        elif name == "alias":
            found += [(one.text.split("=", 1)[1], True) for one in rest if "=" in one.text and not one.text.startswith("-")]
        elif name in _TAKES_LINES:
            spec, lines = _TAKES_LINES[name]
            for letter, value in _options(rest, spec):
                if letter in lines:
                    found.append((_bound(value) if name == "bind" else value, lines[letter]))
        elif name in _SETS_PROGRAM and any(letter == _SETS_PROGRAM[name][1]
                                           for letter, _value in _options(rest, _SETS_PROGRAM[name][0])):
            raise _Unsure(SETS_A_PROGRAM)
        return found

    @staticmethod
    def _handed_line(words: list[_Word]) -> str | None:
        """The line `bash -c`, `sh -c` or `eval` is handed, when every word of it is written out (not made)."""
        at = 0
        while at < len(words) and not words[at].made and (
                words[at].text.lower().removesuffix(".exe").rsplit("/", 1)[-1] in _IN_FRONT
                or (at and (words[at].text.startswith("-") or _ASSIGNMENT.match(words[at].text)))):
            at += 1
        if at >= len(words) or words[at].made:
            return None
        name = words[at].text.lower().removesuffix(".exe").replace("\\", "/").rsplit("/", 1)[-1]
        rest = words[at + 1:]
        if name == "eval":
            return " ".join(one.text for one in rest) if rest and not any(one.made for one in rest) else None
        if name not in _SHELLS:
            return None
        skip = False
        for index, word in enumerate(rest):
            if word.made:
                return None
            if skip:
                skip = False
                continue
            if word.text in ("-o", "+o", "-O", "+O"):
                skip = True  # `-o pipefail`: a switch and its value
                continue
            if word.text.startswith("-") and not word.text.startswith("--") and "c" in word.text:
                line = rest[index + 1] if index + 1 < len(rest) else None
                return None if line is None or line.made else line.text
            if not word.text.startswith(("-", "+")):
                return None
        return None

    def _blanks(self) -> None:
        text = self.text
        while self.at < len(text):
            ch = text[self.at]
            if ch in " \t":
                self.at += 1
            elif ch in "\r\0":
                raise _Unsure(CARRIAGE)
            else:
                return

    def _enter(self) -> None:
        self.nested += 1
        if self.depth + self.nested > MOST_DEPTH:
            raise _Unsure(TOO_DEEP)

    def _arithmetic(self) -> None:
        """`((…))` or `$((…))`, past its opening: read to its `))`. A command run inside it is not read here."""
        text, level = self.text, 0
        while self.at < len(text):
            ch = text[self.at]
            if ch in "`'\"\r\0" or text.startswith("$(", self.at) and not text.startswith("$((", self.at):
                raise _Unsure(BRACKET)
            if ch == "(":
                level += 1
            elif ch == ")":
                if level == 0:
                    if text.startswith("))", self.at):
                        self.at += 2
                        return
                    raise _Unsure(BRACKET)
                level -= 1
            self.at += 1
        raise _Unsure(UNENDED)

    def _array(self) -> tuple[str, ...]:
        """`a=(1 2)`, past its `(`: its words to the `)`."""
        found: list[str] = []
        while True:
            while self.at < len(self.text) and self.text[self.at] in " \t\n":
                self.at += 1
            if self.at >= len(self.text):
                raise _Unsure(UNENDED)
            if self.text[self.at] == ")":
                self.at += 1
                return tuple(found)
            if self.text[self.at] in _META:
                raise _Unsure(BRACKET)
            found.append(self._word().text)

    # ── arrows and here-documents ──

    def _arrow(self, number: str, arrows: list[tuple[str, str]]) -> None:
        text = self.text
        arrow = next(one for one in _ARROWS if text.startswith(one, self.at))
        self.at += len(arrow)
        self._blanks()
        if self.at >= len(text) or (text[self.at] in _META and not text.startswith(("<(", ">("), self.at)):
            raise _Unsure(NO_TARGET)
        target = self._word()
        if not target.text and not target.quoted:
            raise _Unsure(NO_TARGET)
        if text.startswith(("<(", ">("), self.at):
            raise _Unsure(BRACKET)  # stuck behind the target it is part of that word, as behind any other (`<<<a<(b)`)
        if arrow in ("<<", "<<-"):
            self.waiting.append((target.text, arrow == "<<-", target.quoted))
            return
        if arrow in _READS:
            if arrow == "<":
                arrows.append((number + arrow, target.text))  # what it reads: `Command.taken`
            return
        if arrow in (">&", "<&") and not target.quoted and not target.made and re.fullmatch(r"\d*-?", target.text):
            return  # a copy of a stream, or one closed
        if arrow == "<&" or (number and arrow == ">&"):
            raise _Unsure(NO_TARGET)
        arrows.append((number + arrow, target.text))

    def _bodies(self) -> None:
        """Each here-document waiting, read from the line after its arrow to its end word. Where the end word is
        not quoted, what the body runs (`$(…)`, a backtick) is read as commands."""
        text = self.text
        for end_word, tabs, as_written in self.waiting:
            start = self.at
            body_end = len(text)
            while self.at < len(text):
                stop = text.find("\n", self.at)
                line = text[self.at:] if stop < 0 else text[self.at:stop]
                if (line.lstrip("\t") if tabs else line) == end_word:
                    body_end = self.at
                    self.at = len(text) if stop < 0 else stop + 1
                    break
                self.at = len(text) if stop < 0 else stop + 1
            if not as_written:
                body = _Reader(text[start:body_end], self.depth + 1, self.budget, self.found, self.offset + start)
                body._double(None)
        self.waiting = []

    # ── words ──

    def _word(self) -> _Word:
        text = self.text
        parts: list[str] = []
        made = quoted = braced = False
        plain_until: int | None = None

        def unplain() -> None:
            nonlocal plain_until, quoted
            quoted = True
            if plain_until is None:
                plain_until = sum(len(part) for part in parts)

        if text.startswith(("<(", ">("), self.at):
            begun = self.at
            self.at += 2
            self._enter()
            self._list(")")
            self.nested -= 1
            parts.append(text[begun:self.at])
            made = True
        while self.at < len(text):
            ch = text[self.at]
            if ch in _META:
                break
            if ch in "\r\0":
                raise _Unsure(CARRIAGE)
            if ch == "\\":
                following = text[self.at + 1:self.at + 2]
                if following == "\n":
                    self.at += 2
                    continue
                if following in ("\r", "\0"):
                    raise _Unsure(CARRIAGE)
                unplain()
                parts.append(following or "\\")
                self.at += 2 if following else 1
                continue
            if ch == "'":
                end = text.find("'", self.at + 1)
                if end < 0:
                    raise _Unsure(UNENDED)
                unplain()
                if self.waiting and "\n" in text[self.at:end]:
                    raise _Unsure(SPANNING)
                parts.append(text[self.at + 1:end])
                self.at = end + 1
                continue
            if ch == '"':
                unplain()
                self.at += 1
                said, filled = self._double('"')
                parts.append(said)
                made = made or filled
                continue
            if ch == "`":
                parts.append(self._backtick())
                made = True
                continue
            if ch == "$":
                following = text[self.at + 1:self.at + 2]
                if following == "'":
                    unplain()
                    parts.append(self._ansi())
                    continue
                if following == '"':
                    unplain()
                    self.at += 2
                    said, filled = self._double('"')
                    parts.append(said)
                    made = made or filled
                    continue
                said = self._dollar()
                parts.append(said)
                made = made or said != "$"
                continue
            if ch in "*?[{" or (ch == "~" and not parts):
                made, braced = True, braced or ch == "{"
            parts.append(ch)
            self.at += 1
        spelled = "".join(parts)
        if "{" in spelled:
            self.budget.braces[braced].add(spelled)
        if spelled in ("{", "}") and not quoted:
            made = False  # a group's bracket, not a brace bash fills in (`{a,b}`)
        return _Word(spelled, made, quoted, len(spelled) if plain_until is None else plain_until)

    def _double(self, closer: str | None) -> tuple[str, bool]:
        """Inside double quotes, past the opening one (`closer` '"'), or a here-document's body (`closer` None):
        what it says, and whether bash fills part of it in."""
        text = self.text
        parts: list[str] = []
        made = False
        kept = '$`"\\' if closer else "$`\\"
        while self.at < len(text):
            ch = text[self.at]
            if closer and ch == closer:
                self.at += 1
                return "".join(parts), made
            if ch == "\\":
                following = text[self.at + 1:self.at + 2]
                if following == "\n":
                    self.at += 2
                elif following and following in kept:
                    parts.append(following)
                    self.at += 2
                else:
                    parts.append(ch)
                    self.at += 1
                continue
            if ch == "`":
                parts.append(self._backtick())
                made = True
                continue
            if ch == "$":
                said = self._dollar()
                parts.append(said)
                made = made or said != "$"
                continue
            if closer and ch == "\n" and self.waiting:
                raise _Unsure(SPANNING)
            if ch == "\0":
                raise _Unsure(CARRIAGE)
            parts.append(ch)
            self.at += 1
        if closer:
            raise _Unsure(UNENDED)
        return "".join(parts), made

    def _dollar(self) -> str:
        """`$` and what follows it, as written: `$(…)` read as commands, `${…}`, `$((…))`, `$name`; a lone `$`."""
        text, begun = self.text, self.at
        following = text[self.at + 1:self.at + 2]
        if text.startswith("$((", self.at):
            self.at += 3
            self._arithmetic()
        elif following == "(":
            self.at += 2
            self._enter()
            self._list(")")
            self.nested -= 1
        elif following == "{":
            self.at += 2
            self._braced()
        elif following and (following.isalpha() or following == "_"):
            self.at += 2
            while self.at < len(text) and (text[self.at].isalnum() or text[self.at] == "_"):
                self.at += 1
        elif following and following in _SPECIAL:
            self.at += 2
        else:
            self.at += 1
        return text[begun:self.at]

    def _braced(self) -> None:
        """`${…}`, past its opening: to its `}`, what it runs read as commands, its quotes read as bash reads them
        (`${x:-"a b"}`, `${x:-'a'}`, `${x:-$'a'}`: review 339)."""
        text, level = self.text, 0
        while self.at < len(text):
            ch = text[self.at]
            if ch in "\r\0":
                raise _Unsure(CARRIAGE)
            if ch == "'":
                end = text.find("'", self.at + 1)
                if end < 0:
                    raise _Unsure(UNENDED)
                self.at = end + 1
                continue
            if ch == '"':
                self.at += 1
                self._double('"')
                continue
            if ch == "$" and text[self.at + 1:self.at + 2] == "'":
                self._ansi()
                continue
            if ch == "\\":
                self.at += 2
                continue
            if ch == "`":
                self._backtick()
                continue
            if ch == "$" and text[self.at + 1:self.at + 2] in ("(", "{"):
                self._dollar()
                continue
            if ch == "{":
                level += 1
            elif ch == "}":
                if level == 0:
                    self.at += 1
                    return
                level -= 1
            self.at += 1
        raise _Unsure(UNENDED)

    def _backtick(self) -> str:
        """A backtick's command, past the opening one: read again as a line of its own, as bash does, with `\\``,
        `\\$` and `\\\\` taken for the letter."""
        text, begun = self.text, self.at
        self.at += 1
        inner: list[str] = []
        while self.at < len(text):
            ch = text[self.at]
            if ch == "\\" and text[self.at + 1:self.at + 2] in ("`", "$", "\\"):
                inner.append(text[self.at + 1])
                self.at += 2
                continue
            if ch == "`":
                self.at += 1
                _Reader("".join(inner), self.depth + self.nested + 1, self.budget, self.found, self.offset + begun).whole()
                return text[begun:self.at]
            inner.append(ch)
            self.at += 1
        raise _Unsure(UNENDED)

    def _ansi(self) -> str:
        """`$'…'`, its escapes decoded as bash does (`_ansi_at`)."""
        value, self.at = _ansi_at(self.text, self.at)
        return value
