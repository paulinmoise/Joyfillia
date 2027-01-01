"""What a program's own words make it run (brief 343, review 342 point 4): sqlite3 given SQL (`sqlite_runs`), the
recipes make reads (`makefiles`), the command `git difftool` and `mergetool` run for each file (`git_tool_lines`), and
the commands socat runs (`socat_runs`, brief 357).

`option`, `plain`, `stuck`, `has_switch` and `setting` read any command's words, for `outside`.

Words only, after the shell's quotes are taken off: the command reader (`handed`) asks these where it meets the
program, so this module imports none of the add-on's.
"""

from __future__ import annotations

import itertools
import os
import re
from collections.abc import Collection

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
