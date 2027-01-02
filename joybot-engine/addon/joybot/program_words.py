"""What a program's own words make it run (brief 343, review 342 point 4): sqlite3 given SQL (`sqlite_runs`), the
recipes make reads (`makefiles`), the command `git difftool` and `mergetool` run for each file (`git_tool_lines`), and
the commands socat runs (`socat_runs`, brief 357).

`option`, `plain`, `stuck`, `has_switch` and `setting` read any command's words, for `outside`;
`fed` says which commands of a line a pipe or an arrow feeds, its own or that of the group it stands in.
`Word` is a word with the arrows the lexer saw in it, and `arrows` the one function that reads them.

Words only, after the shell's quotes are taken off: the command reader (`handed`) asks these where it meets the
program, so this module imports none of the add-on's.
"""

from __future__ import annotations

import collections
import itertools
import os
import re
from collections.abc import Collection, Iterable, Sequence
from typing import NamedTuple

_SQLITE_VALUES = frozenset({"separator", "newline", "nullvalue", "vfs", "lookaside", "pagecache", "heap", "maxsize",
                            "mmap", "escape", "zip"})
"""sqlite3's switches that take the next word as their value."""
_SQLITE_SCRIPTS = frozenset({"-cmd", "-init"})
"""sqlite3's switches that hand it a line or a file of its commands."""


def option(words: list[str], *names: str) -> str:
    """The value of `--name value` or `--name=value`; '' when it is not given."""
    for index, word in enumerate(words):
        for name in names:
            if word == name:
                return words[index + 1] if index + 1 < len(words) else ""
            if word.startswith(name + "="):
                return word[len(name) + 1:]
    return ""


def plain(words: list[str]) -> list[str]:
    """The words that are no switch."""
    return [word for word in words if not word.startswith("-")]


def stuck(word: str, taking: Collection[str]) -> tuple[str, str | None]:
    """A word as a switch: its name, and the value stuck to it, None where there is none: `--name=value`, or what
    follows a short switch of `taking`, alone or last in a bundle (`-qO-`, `-U"$K"`)."""
    short = word[:1] == "-" and word[:2] != "--"
    at = next((at for at, letter in enumerate(word[1:], 1) if f"-{letter}" in taking), 0) if short else 0
    if at:
        return f"-{word[at]}", word[at + 1:] or None
    name, equals, value = word.partition("=")
    return name, value if equals else None


def has_switch(words: list[str], names: Collection[str], takes: Collection[str], wanted: str = "") -> bool:
    """Whether one of `names` (small letters) stands among the words, in any case, alone or with its value stuck to
    it, also by PowerShell's `:`. `takes`: the program's other switches with a value, which may hold any letter
    (`-oindex.iso` is no `-i`). `wanted`: a pattern its value, stuck or the next word, must match."""
    for word, after in itertools.pairwise([*words, ""]):
        name, value = stuck(re.sub(r"^(-\w+):", r"\1=", word), {*names, *takes})
        if name.lower() in names and re.match(wanted, after if value is None else value):
            return True
    return False


def switches(words: list[str], taking: Collection[str]) -> list[tuple[str, str]]:
    """Each switch among the words and its value, stuck to it or the next word."""
    return [(name, (after if value is None else value).removeprefix("=")) for word, after in itertools.pairwise([*words, ""])
            if word.startswith("-") for name, value in [stuck(word, taking)]]


def setting(given: str, taking: Collection[str]) -> tuple[str, str]:
    """`name=value` handed to a switch of settings, as the switch of `taking` of that name and its value: wget takes
    `http_proxy`, `HTTP-Proxy` and `httpproxy` for one."""
    name, _, value = given.partition("=")
    bare = re.sub(r"[-_\s]", "", name).lower()
    return next((one for one in taking if one.replace("-", "") == bare), f"--{bare}"), value.strip()


def sqlite_runs(given: list[str]) -> bool:
    """Whether sqlite3 is given SQL or its own commands to run: a word after the database, `-cmd` or `-init`. Its
    `.output`, `.shell` and `writefile()` write and run anything, so every such use asks, as a one-liner does."""
    plain, at = 0, 0
    while at < len(given):
        word = given[at]
        at += 1
        if word.startswith("-"):
            name = word.lstrip("-")
            if "-" + name in _SQLITE_SCRIPTS:
                return True
            at += name in _SQLITE_VALUES
            continue
        plain += 1
    return plain > 1


def sqlite_fed(given: list[str]) -> bool:
    """Whether sqlite3 given no SQL reads what it is fed (`echo "…" | sqlite3 x.db`, `sqlite3 x.db < q.sql`; review 344,
    point 6): every use but asking it for its version or its help."""
    return not sqlite_runs(given) and not any(word.lstrip("-") in ("version", "help") for word in given)


_MAKEFILES = ("GNUmakefile", "makefile", "Makefile")


def makefiles(given: list[str]) -> list[str]:
    """The files make reads its recipes from, as written: each `-f`, `--file`, `--makefile`, else the three names
    it looks for; in the folder `-C` names. Each recipe is a line run, so a Makefile the line writes first is a
    script it writes and then runs (`handed.reading`)."""
    named: list[str] = []
    folder = ""
    for before, word in zip(["", *given], given):
        if before in ("-f", "--file", "--makefile"):
            named.append(word)
        elif word.startswith(("--file=", "--makefile=")):
            named.append(word.split("=", 1)[1])
        elif word.startswith("-f") and len(word) > 2:
            named.append(word[2:])
        if before == "-C":
            folder = word
        elif word.startswith("-C") and len(word) > 2:
            folder = word[2:]
    return [os.path.join(folder, one) if folder else one for one in named or _MAKEFILES]


_SOCAT_RUNS = re.compile(r"\s*(?:exec|system|shell):(.*)", re.IGNORECASE | re.DOTALL)
_SOCAT_OPTION = re.compile(r"[A-Za-z][\w-]*(?:=\S*)?")


def socat_runs(given: list[str]) -> list[str]:
    """The commands socat runs (`EXEC:`, `SYSTEM:`, `SHELL:`, in any case, also after `!!`), each once: without the
    options that end an address (`,pty,stderr`), and whole, as a comma or a `!!` may be the command's own."""
    words: list[str] = []
    for word in given:
        if words and words[-1].endswith("\\") and _SOCAT_RUNS.match(words[-1].split("!!")[-1]):
            words[-1] = f"{words[-1][:-1]} {word}"  # `EXEC:nc\ host\ 80`: one word to the shell, which the reader splits
        else:
            words.append(word)
    found: list[str] = []
    for word in words:
        parts = word.split("!!")
        whole = False
        for at, part in enumerate(parts):
            if runs := _SOCAT_RUNS.match(part):
                cut = runs.group(1).split(",")
                while len(cut) > 1 and _SOCAT_OPTION.fullmatch(cut[-1]):
                    cut.pop()
                # To the word's end once, for its first command: each one's own would read a long word many times over.
                found += [",".join(cut), runs.group(1)] + ([] if whole else ["!!".join([runs.group(1), *parts[at + 1:]])])
                whole = True
    return list(dict.fromkeys(one for one in found if one.strip()))


def git_tool_lines(given: list[str]) -> list[str]:
    """The command `git difftool` or `mergetool` runs for each file (`-x`, `--extcmd`): a line of its own. `given`:
    git's words after its program."""
    plain = [word for word in given if not word.startswith("-")]
    if not plain or plain[0] not in ("difftool", "mergetool"):
        return []
    found = [after for before, after in itertools.pairwise(given) if before in ("-x", "--extcmd")]
    found += [word.split("=", 1)[1] for word in given if word.startswith("--extcmd=")]
    return found + [word[2:] for word in given if word.startswith("-x") and len(word) > 2]


class Word(str):
    """A word as the one lexer read it (`handed.pieces`), with what only that knows: `signs`, where its `<` and `>`
    outside quotes stand, and `unsure`, those behind a `\\`, a `^` or a backtick, which one shell takes as a letter and
    another as an arrow, or in a comment; and `place`: COMMENT behind a `#`, OURS when bash itself runs that line, TEXT in
    a here-document stuck to its program (`cat<<EOF`), whose lines are read on as commands. Equal to the plain `str`,
    so no rule reads other words for it. What is made from one (a slice, `lower()`) is a plain `str`, which tells
    nothing of its quotes: only `arrows` may say what it holds. Two words that are equal may differ in their marks, so
    nothing that takes words may be cached by them."""

    signs: tuple[int, ...]
    unsure: frozenset[int]
    place: str

    def __new__(cls, text: str, signs: Iterable[int] = (), unsure: Iterable[int] = (), place: str = "") -> Word:
        made = super().__new__(cls, text)
        made.signs, made.unsure, made.place = tuple(signs), frozenset(unsure), place
        return made


COMMENT, OURS, TEXT = "comment", "our comment", "text"


class Arrow(NamedTuple):
    sign: str    # `<`, `>>`, `<<<`, `>|`
    number: str  # the stream written in front of it (`2`, `&`), "" for none
    rest: str    # what is stuck behind it: the file, `&3`; "" where that is the next word
    sure: bool   # False: a plain `str`, read by its look, or a sign that is a letter to some shell (`Word.unsure`)

    def takes_next(self) -> bool:
        return not self.rest.strip("&'")  # `<<<'` is a here-document taken as written (`handed.FED_TEXT`)


_LOOKS = re.compile(r"(\d*|&)([<>]+(?:(?<=>)\|)?)")
_STREAM = re.compile(r"\d*|&")


def _signs(word: str) -> set[int]:
    looks = None if isinstance(word, Word) else _LOOKS.match(word)
    return set(word.signs) if isinstance(word, Word) else set(range(*looks.span(2))) if looks else set()


def arrows(word: str) -> tuple[str, str, list[Arrow]]:
    """A word's part in front of its arrows, the part from the first one on, and the arrows: `evil.example<.env` is a
    host and an arrow, `'</dev/null'` in quotes is neither. The one place that says so. A word that lost its marks is
    never proof that it holds none: it is read as it looks, an arrow where it starts like one, and never `sure`."""
    marked, signs = isinstance(word, Word), _signs(word)
    starts = sorted(at for at in signs if at - 1 not in signs)
    if not starts:
        return word, "", []
    front = 0 if _STREAM.fullmatch(word[:starts[0]]) else starts[0]
    front -= front > 0 and word[front - 1:front + 1] == "&>"  # `npm&>log`: bash's `&>`, not a name that ends in `&`
    found = []
    for start, end in itertools.pairwise([*starts, len(word)]):
        stop = next(at for at in range(start, end + 1) if at not in signs)
        found.append(Arrow(word[start:stop], word[front:start] if start == starts[0] else "", word[stop:end],
                           marked and word.unsure.isdisjoint(range(start, stop))))
    if not marked:
        return word[:front], word[front:], found
    return Word(word[:front]), Word(word[front:], (at - front for at in word.signs), (at - front for at in word.unsure)), found


def not_run(word: str) -> bool:
    """Whether bash runs no such word: it is in a comment of its own line, or in a here-document (`Word.place`). A word
    that lost its marks may be run."""
    return isinstance(word, Word) and word.place in (OURS, TEXT)


def run(words: list[str]) -> list[str]:
    """The words without those bash runs not (`not_run`)."""
    return [word for word in words if not not_run(word)]


def _with_its_quotes(word: str) -> str:
    """A word that holds a `"`, as it stands: its spaces and its `>` show, as they always did. A `<` that stood in
    quotes and would now stand outside them gets its own (`'</dev/null""'`, review 399, finding 12)."""
    if "<" not in word or "'" in word or "\\" in word or not isinstance(word, Word):
        return word
    signs, outside, made = set(word.signs), True, []
    for at, letter in enumerate(word):
        outside ^= letter == '"'
        made.append('"<"' if letter == "<" and outside and at not in signs else letter)
    return "".join(made)


def spelled(word: str) -> str:
    """A word as part of a command line again (`handed.joined`): in `"` where it is empty or holds a space, unless it
    holds a `"`. A `<` comes out as the lexer read it, in quotes or not: read again, `'</dev/null'` is no arrow and
    `<'my file'` is one. A quoted `>` loses its quotes as it always did: rules ask for the write they then see."""
    def quoted(text: str) -> str:
        return f'"{text}"' if re.search(r"\s", text) else text

    if '"' in word or not word:
        return _with_its_quotes(word) or '""'
    if "<" not in word or not isinstance(word, Word):
        return quoted(word)
    parts, start = [], 0
    for at in (*(at for at in word.signs if word[at] == "<"), len(word)):
        text = word[start:at]
        body = text.rstrip("\\^")  # these stay outside the quotes, beside the sign they make unsure
        if re.search(r"\s", body):
            parts.append(quoted(body) + text[len(body):])
        else:
            parts.append(text if "'" in text else re.sub(r"\\?<", lambda sign: f'"{sign.group()}"', text))
        parts.append(word[at:at + 1])
        start = at + 1
    return "".join(parts)


_BARE = re.compile(r"(?:[^\s;|&()`<>'\"\\^#]|\\(?=[A-Za-z0-9]))*")


def _quoted_whole(text: str) -> str:
    """A part of a word that holds no arrow, in quotes where it holds what a lexer splits at or takes away."""
    if _BARE.fullmatch(text):
        return text
    if not re.search(r"['$`]", text):
        return f"'{text}'"
    return "".join(f"'{part}'" if part[0] in '"\\' else f'"{part}"' for part in re.findall(r'["\\]+|[^"\\]+', text))


def _as_read(word: str) -> str:
    signs, unsure = _signs(word), word.unsure if isinstance(word, Word) else ()
    made, start = [], 0
    for at in (*sorted(signs), len(word)):
        text, sign = word[start:at], word[at:at + 1]
        ahead = "&" if start and text[:1] == "&" else ""  # `>&1`, `&>f`: one arrow
        text = text[len(ahead):]
        beside = text[-1:] if (at in unsure and text[-1:] in ("\\", "^")) or (sign == ">" and text[-1:] == "&") else ""
        made += [ahead, _quoted_whole(text[:len(text) - len(beside)]), beside, sign]
        start = at + 1
    return "".join(made) or "''"


def rewritten(words: list[str]) -> str:
    """Words as a line that the lexer reads back as the same words with the same marks: nothing more split off, nothing
    joined (`handed.read` hands it on; `handed.joined` quotes a space only, and rules count on what it shows). What a
    `$` or a backtick stood in is not known, so it is never put in `'`: a reader takes it as filled in when it runs,
    which errs to asking. A comment stays one."""
    noted = len(words)
    while noted > 1 and isinstance(words[noted - 1], Word) and words[noted - 1].place in (COMMENT, OURS):
        noted -= 1
    if not "".join(words[noted:noted + 1]).startswith("#"):
        noted = len(words)  # the whole piece stands in a comment: written as a command
    return " ".join([*map(_as_read, words[:noted]), *words[noted:]])


_NOTHING = frozenset({"/dev/null", "nul", "&-"})
_SETS = re.compile(r"[A-Za-z_]\w*\+?=")
_RUNS_NEXT = frozenset({"exec", "time", "command", "builtin", "sudo", "env", "nohup", "!"})
_OPENS = frozenset({"while", "until", "for", "if", "select", "case", "do", "then", "function", "coproc"})
_ENDS = frozenset({"}", "done", "fi", "esac"})


def unarrowed(words: list[str]) -> list[str]:
    """The words without the arrows among them or stuck to them, and the files those name."""
    found, target = [], False
    for word in words:
        front, _, after = arrows(word)
        if not target and (front or not after):
            found.append(front)
        target = bool(after) and after[-1].takes_next()
    return found


def verb_cut_off(words: list[str]) -> bool:
    """Whether a command ends in an arrow that names no file, with only switches behind its program: `git > >(tee log)
    push`, where the lexer cuts at the bracket, so that the verb stands apart from its program. It asks,
    but where the cut is a bracket's and bash's reading gives the program its verb back (`bash_names.given_back`, brief 411)."""
    found = arrows(words[-1])[2] if words[1:] else []
    return bool(found) and found[-1].takes_next() and all(word.startswith("-") for word in unarrowed(words)[1:])


def last_of_two(words: list[str]) -> list[str]:
    """Where a copy writes, its last word: as the words stand, and without the arrows at their end (`cp a b <f`). A plain
    word that starts with `<` may have stood in quotes, so both count."""
    return list(dict.fromkeys(loose[-1] for loose in (words, unarrowed(words)) if len(loose) > 1))


def bare(words: Iterable[str]) -> list[str]:
    """Words of bash's own reading, which holds its arrows apart: a `<` in one is a letter (`http -a '<me>'`)."""
    return [Word(word) for word in words]


def arrows_behind(words: list[str]) -> list[str]:
    """The words with every arrow behind them, each with its file, in the order written (`git 2>&1 push a` is `git push a
    2>&1`, `xh<f HOST` is `xh HOST <f`), but before a comment: so a rule that reads a word by its place meets no arrow. An
    arrow left open at the end, whose file the lexer cut off (`ls > >(cat)`), stays last. A program that lost its marks is cut at
    its `<`, which no name holds; not beside a `>`: the lexers that give plain words split there, so it stood in quotes.
    The same list where no program is named (`exec < f`, `) < f`), and where plain words start with a bare arrow: those
    lexers read the text of a here-document as commands too, and there it is a tag or a quotation (`<p>We move /a /b</p>`,
    `> Please copy`)."""
    if words and not isinstance(words[0], Word) and words[0][:1] in ("<", ">"):
        return words
    kept, moved, target, named = [], [], False, False
    for at, word in enumerate(words):
        if named and word.startswith("#"):
            return [*kept, *moved, *words[at:]]
        if not (named or target or isinstance(word, Word) or "<" not in word or ">" in word or _SETS.match(word)):
            lost = [place for place, letter in enumerate(word) if letter == "<"]
            word = Word(word, lost, lost)
        front, tail, after = arrows(word)
        if target or (after and not front):
            moved.append(word)
        else:
            kept.append(front)
            moved += [tail] if after else []
            named = named or not (_SETS.match(word) or front in _RUNS_NEXT)
        target = bool(after) and after[-1].takes_next()
    return [*kept, *moved] if named else words


def _own_input(words: list[str]) -> bool | None:
    """Whether a command's own arrows feed it something; None where none says. `</dev/null` and `<&-` feed nothing,
    which undoes a pipe, so only a sure one counts, and none beside a `<` in quotes, which cmd may take for an arrow;
    any other, sure or not, feeds. Where bash runs nothing (`not_run`) none does either."""
    found = []
    seen = sum(arrow.sign.count("<") for word in words for arrow in arrows(word)[2])
    hidden = sum(word.count("<") for word in words) > seen
    for word, after in itertools.pairwise([*words, ""]):
        for arrow in [] if not_run(word) else arrows(word)[2]:
            file = (arrow.rest or arrows(after)[0]).lower()
            nothing = arrow.sign == "<" and not arrow.number.strip("0") and file in _NOTHING
            if arrow.sign[0] == "<" and ((arrow.sure and not hidden) or not nothing):
                found.append(not nothing)
    return any(found) if found else None


def fed(pieces: Sequence[tuple[str, list[str]]], given: bool = False) -> list[bool]:
    """Whether each command of a line (`handed.pieces`) is fed something; and, last, whether any may be, for a command
    the pieces do not show. `given`: the line itself is fed (`cat f | bash -c '…'`). Where a group ends is not looked
    for: what a pipe feeds into a group feeds every command after it, and what feeds a group's end, a shell
    (`exec < f`) or a line with a function feeds every command of the line. So it errs to yes (brief 357)."""
    lines = [arrows_behind(words) for _, words in pieces]
    own = [_own_input(words) for words in lines]
    # A new line right after a pipe does not end it; any other separator does.
    piped = ["|" in re.split(r"&&|\|\||[;\n]|(?<!\|)&", re.sub(r"(\|&?)\n+", r"\1", before))[-1] for before, _ in pieces]
    somewhere = given or any(piped) or any(own)
    every = given or (somewhere and any("()" in before for before, _ in pieces)) or any(
        feeds and (line[0] in _ENDS or line is words) for feeds, line, (_, words) in zip(own, lines, pieces))
    found: list[bool] = []
    inside = False
    for at, (before, _) in enumerate(pieces):
        # `>(…)` is fed by what writes to it; `$(…)` in a command's words reads that command's own input.
        within = at > 0 and before[:1] in ("(", "`") and (pieces[at - 1][1][-1].endswith(">") or found[-1])
        mine, first = own[at], lines[at][0]
        found.append(every or inside or piped[at] or within if mine is None else mine)
        inside = inside or within or (piped[at] and ("(" in before or first in _OPENS or first[:1] in ("{", "#")))
    return [*found, somewhere]


_SHOWN = frozenset({"do", "then", "else", "elif", "if", "while", "until", "{", "!", "time", "bash", "sh", "eval"})
"""What hands a command on and lets bash's reading show that command too, as `cmd /c` and `socat EXEC:` do not."""


def within(bashed: Iterable, lexed: Iterable[list[str]], inner: Iterable[list[list[str]]]) -> set[tuple[str, ...]]:
    """The commands bash runs on a line (`handed.as_bash`) that the reader found in what its commands (`lexed`) hand on
    (`inner`: `do http HOST </dev/null`), each as often: what feeds those is told there. Once more, and it is hidden."""
    told = collections.Counter(one for words, lines in zip(lexed, inner) if words[:1] and words[0] in _SHOWN
                               for one in {tuple(unarrowed(line)) for line in lines})
    return {words for words, times in collections.Counter(one.words for one in bashed).items() if times <= told[words]}


def bash_reads(words: list[str], line: str) -> bool:
    """Whether bash reads `line`, which its command `words` hands on, so a `#` there begins a comment: the text `bash -c`
    is given, or a group's words written back (`do …`, `{ …`), whose own comment ends it. Not where another `#` is left:
    it may have lost its quotes."""
    if words[0] in ("bash", "sh"):
        return line in words
    comment = " ".join(spelled(word) for word in words if not_run(word))
    return words[0] in _SHOWN and "#" not in line.removesuffix(comment)


def xargs_hole(words: list[str]) -> str | None:
    """The placeholder `xargs` fills with what it reads, in the command it runs: `-I R`, `-IR`, `-i[R]`,
    `--replace[=R]` (`{}` when not named; review 344, point 3). None for any other command, or when it has none."""
    if not words or re.split(r"[\\/]", words[0])[-1].lower().removesuffix(".exe") != "xargs":
        return None
    at = 1
    while at < len(words) and words[at].startswith("-") and words[at] != "--":
        word = words[at]
        if word == "-I":
            return words[at + 1] if at + 1 < len(words) else None
        if word.startswith("-I"):
            return word[2:]
        if word.startswith("-i"):
            return word[2:] or "{}"
        if word.startswith("--replace"):
            return word.partition("=")[2] or "{}"
        at += 2 if word in _XARGS_VALUES else 1
    return None


_XARGS_VALUES = frozenset({"-n", "-L", "-P", "-d", "-E", "-s", "-a", "-e", "-l"})
"""`xargs` options whose value is the next word."""
