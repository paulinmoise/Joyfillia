"""What a command hands to another shell or program (brief 184). The one reader of it.

A program that only runs the program after it (`sudo`, `env`, `nohup`, `xargs`, `find -exec`, `wsl`,
`Start-Process`) is looked through (`read`). A program handed a command line of its own (`cmd /c`,
`powershell -Command`, `bash -c`, `Invoke-Expression`, git's aliases, a shell script, an `npm run` script)
gives that line back, and every rule reads it as it reads any command, to `MAX_DEPTH`. What cannot be read
(an encoded command, a line in a variable, a shell fed its commands, a one-liner, a script that cannot be
opened, a nesting past the cap) is said once, with the reason (`untold`), and asks: a rule never passes it
unread. Each spelling here was run on Windows from Git's bash and from PowerShell (brief 184's approach).

One principle (send back 1 of brief 184, review 199): the reader puts a value in place only when it is certain;
whatever it is not certain of is "cannot read", and "cannot read" asks. It never guesses towards "go". The
reading of one command has a bound of its own (`MOST_SECONDS`, `MOST_READS`): past it, `TOO_SLOW`.

Standard library only, and `folder`'s test of a place on another computer. It reads; it runs nothing. A program
the Agent writes and runs (`python build.py`), and a file changed between this reading and the run, are not
covered.
"""

from __future__ import annotations

import ast
import builtins
import contextlib
import contextvars
import functools
import json
import os
import re
import stat
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

MAX_DEPTH = 3
"""How many command lines deep a line handed on is read. Deeper asks (`TOO_DEEP`)."""
MOST_READ = 8 * 1024
"""The longest shell script read, as the longest command (`actions.MOST_READ`). Longer asks."""
MOST_PACKAGE = 1024 * 1024
"""The largest `package.json` read for its scripts. Larger asks."""

MOST_SECONDS = 1.5
"""The longest the reading of one command may take, files and scripts included. Longer: `TOO_SLOW`."""
MOST_READS = 2000
"""The most commands read for one command line, scripts that call each other counted each time. More: `TOO_SLOW`."""

ENCODED = "it hands PowerShell a command written in code (an encoded command)"
IN_A_VARIABLE = "the command it hands on is in a variable"
MADE = "the command it hands on is made when it runs"
TOO_SLOW = "it would take Joyfillia too long to read"
HIDDEN = "a # comment in it holds a quote, which can hide what runs after it"
CHANGED = "the same command changes {name} before it runs it"
FED = "a shell or a program reads its commands from what it is fed"
TOO_DEEP = f"it hands a command on more than {MAX_DEPTH} levels deep"
NO_FOLDER = "the folder a script it runs is in cannot be told"
MOVED = "a cd before it changes the folder the script it runs is read from"
ONE_LINER = "it runs a one-liner of {program} that Joyfillia does not read"
NOT_OPENED = "it runs a script Joyfillia cannot open whole: {name}"
NO_PACKAGE = "it runs a script from a package.json Joyfillia cannot read: {name}"
CMD_LOOP = "it runs cmd's for loop, whose command is built from what it reads"
ELSEWHERE = "it runs the command on another computer"
TASK = "it runs a scheduled task whose command Joyfillia cannot see"
GIT_ELSEWHERE = "git is told to run what a setting or a hook folder elsewhere names"
GIT_EXT = "git is told to run a command through its ext:: transport"


# ── the words of a command line ──────────────────────────────────────────────

SEPARATORS = ";\n|&()`"


FED_TEXT = "<<<"
"""The word a here-string or a here-document becomes, the text it feeds as the next word. `<<<'` when the text is
taken as written (a here-document whose end word is quoted); `<<<` when the shell puts its variables in place."""
_HEREDOC = re.compile(r"^\d*<<(-?)(.*)$")
_COMMENT_AFTER = " \t\r\n;|&()"


def _lex(text: str) -> tuple[list[tuple[str, list[str]]], frozenset[str]]:
    """The command line as its commands, and what was noted on the way: `comment-quote` when a `#` comment holds a
    quote, which another reader takes for the start of a quoted word that hides the next line. A here-document is
    read as the words `<<<` (or `<<<'`) and its text, as a here-string is (`FED_TEXT`)."""
    found: list[tuple[str, list[str]]] = []
    words: list[str] = []
    word: list[str] = []
    quote, started, pending, before = "", False, "", ""
    first_quote: int | None = None  # where in the word its first quote opened
    comment = False
    notes: set[str] = set()
    heredocs: list[tuple[list[str], int, str, bool, bool, bool]] = []  # words, at, end word, as written, tabs, apart
    waiting: tuple[list[str], int, bool] | None = None  # `<<` stood alone: its end word comes next

    def end_word() -> None:
        nonlocal started, pending, before, first_quote, waiting
        if started:
            if not words:
                before, pending = pending, ""
            spelled = "".join(word)
            if waiting is not None:
                heredocs.append((waiting[0], waiting[1], spelled, first_quote is not None, waiting[2], True))
                waiting = None
            elif (first_quote is None or first_quote >= 2) and not spelled.startswith("<<<"):
                found_doc = _HEREDOC.match(spelled)
                if found_doc and found_doc.group(2):
                    heredocs.append((words, len(words), found_doc.group(2), first_quote is not None,
                                     bool(found_doc.group(1)), False))
                elif found_doc:
                    waiting = (words, len(words), bool(found_doc.group(1)))
            words.append(spelled)
        word.clear()
        started, first_quote = False, None

    def end_command() -> None:
        nonlocal words
        end_word()
        if words:
            found.append((before, words))
        words = []

    def bodies(at: int) -> int:
        """Each here-document waiting, read from `at` to its end word: its words become `<<<` and the text."""
        for owner, index, end, as_written, tabs, apart in heredocs:
            lines: list[str] = []
            while at < len(text):
                stop = text.find("\n", at)
                line = text[at:] if stop < 0 else text[at:stop]
                at = len(text) if stop < 0 else stop + 1
                plain = line.rstrip("\r")
                if (plain.lstrip("\t") if tabs else plain) == end:
                    break
                lines.append(line)
            spelled = [FED_TEXT + ("'" if as_written else ""), "\n".join(lines)]
            if index < len(owner):
                owner[index: index + (2 if apart else 1)] = spelled
        heredocs.clear()
        return at

    i = 0
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "\\" and quote == '"' and i + 1 < len(text) and text[i + 1] in '"\\':
                word.append(text[i + 1])
                i += 1
            elif ch == quote:
                quote = ""
            else:
                word.append(ch)
        elif comment and ch in "'\"":
            notes.add("comment-quote")  # taken as written here; another reader may open a quote
            word.append(ch)
            started = True
        elif ch in "'\"":
            quote, started = ch, True
            if first_quote is None:
                first_quote = len(word)
        elif ch in "\\`" and text[i + 1: i + 3] == "\r\n":
            i += 2  # a line continued, the shell's way or PowerShell's
        elif ch in "\\`" and text[i + 1: i + 2] == "\n":
            i += 1
        elif ch in " \t\r":
            end_word()
        elif ch in SEPARATORS:
            end_command()
            pending += ch
            if ch == "\n":
                comment = False
                if heredocs:
                    i = bodies(i + 1)
                    continue
        else:
            if ch == "#" and not started and (i == 0 or text[i - 1] in _COMMENT_AFTER):
                comment = True  # read on as words: cmd takes `#` as a letter and runs what follows a `&`
            word.append(ch)
            started = True
        i += 1
    end_command()
    return found, frozenset(notes)


def pieces(text: str) -> list[tuple[str, list[str]]]:
    """The command line as its commands, each with the separators before it (`|`, `&&`, `;`...) and its words.
    Quotes are honoured; nothing is run."""
    return _lex(text)[0]


def commands(text: str) -> list[list[str]]:
    """The command line as a list of commands, each a list of words."""
    return [words for _, words in pieces(text)]


def joined(words: list[str]) -> str:
    """Words as one command line again, each with spaces or nothing in it quoted."""
    return " ".join(f'"{word}"' if (not word or re.search(r"\s", word)) and '"' not in word else word for word in words)


# ── the program a word names ─────────────────────────────────────────────────

_ENDINGS = (".exe", ".com", ".cmd", ".bat", ".ps1")
_COMSPEC = re.compile(r"^(?:%comspec%|\$env:comspec|\$\{?comspec\}?)$", re.IGNORECASE)
_CMD_OWN = frozenset({"del", "erase", "rd", "rmdir", "md", "mkdir", "copy", "move", "ren", "rename", "type", "echo",
                      "dir", "cd", "chdir", "pushd", "start", "call", "set", "mklink", "xcopy", "robocopy", "attrib"})
"""cmd's own commands, which it runs with a switch stuck to their name: `del/q x` (measured)."""


@functools.lru_cache(maxsize=4096)
def program(word: str) -> str:
    """The program a word names: without its folder or ending, in small letters. `@echo` is `echo` (cmd hides the
    line and runs it), `%COMSPEC%` is `cmd`, `del/q` is `del`. Remembered: a long command asks it of the same few
    words thousands of times (brief 129)."""
    word = word.strip()
    if word.startswith("@") and len(word) > 1:
        word = word[1:]
    if _COMSPEC.match(word):
        return "cmd"
    stuck = re.match(r"^([A-Za-z]+)/", word)
    if stuck and stuck.group(1).lower() in _CMD_OWN:
        return stuck.group(1).lower()
    name = re.split(r"[\\/]", word)[-1].lower()
    for ending in _ENDINGS:
        if name.endswith(ending):
            return name[: -len(ending)]
    return name


# ── programs that only run the program after them ────────────────────────────

RUNNERS: dict[str, tuple[frozenset[str], int]] = {
    "sudo": (frozenset({"-u", "-g", "-h", "-p", "-C", "-D", "-R", "-T", "-U", "--user", "--group", "--chdir"}), 0),
    "env": (frozenset({"-u", "-C", "--unset", "--chdir"}), 0),
    "time": (frozenset({"-f", "-o", "--format", "--output"}), 0),
    "timeout": (frozenset({"-k", "-s", "--kill-after", "--signal"}), 1),
    "nice": (frozenset({"-n", "--adjustment"}), 0),
    "ionice": (frozenset({"-c", "-n", "-p"}), 0),
    "stdbuf": (frozenset({"-i", "-o", "-e"}), 0),
    "xargs": (frozenset({"-I", "-n", "-P", "-L", "-d", "-E", "-s", "-a", "--max-args", "--max-procs", "--replace",
                         "--delimiter", "--arg-file", "--max-lines", "--max-chars", "--eof"}), 0),
    "exec": (frozenset({"-a"}), 0),
    "conhost": (frozenset({"--width", "--height", "--signal", "--server", "--feature"}), 0),
    "wsl": (frozenset({"-d", "--distribution", "-u", "--user", "--cd", "--shell-type"}), 0),
    "nohup": (frozenset(), 0), "call": (frozenset(), 0), "command": (frozenset(), 0), "winpty": (frozenset(), 0),
    "setsid": (frozenset(), 0), "builtin": (frozenset(), 0), "busybox": (frozenset(), 0),
}
"""Programs that only run another program: their flags that take a value, and how many words of their own stand
before the program they run."""
_FIND_RUNS = frozenset({"-exec", "-execdir", "-ok", "-okdir"})
_PROXY_NAMES = frozenset({"HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"})
_PACKAGE_RUNNERS = frozenset({"npx", "pnpx", "bunx", "uvx"})
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_START_SWITCHES = frozenset({"-wait", "-nonewwindow", "-passthru", "-usenewenvironment", "-loaduserprofile"})
_LINE_NAMES = frozenset({"GIT_SSH_COMMAND", "GIT_SSH", "GIT_PAGER", "PAGER", "GIT_EDITOR", "EDITOR", "VISUAL",
                         "GIT_SEQUENCE_EDITOR", "GIT_EXTERNAL_DIFF", "GIT_ASKPASS", "SSH_ASKPASS", "GIT_PROXY_COMMAND"})
"""Settings whose value a program (git, ssh, an editor's caller) runs as a command line."""


def _started(given: list[str]) -> list[str]:
    """What `Start-Process prog -ArgumentList '…'` runs, as words; its redirected output as arrows."""
    target, arguments, arrows, loose = "", [], [], []
    index = 0
    while index < len(given):
        word = given[index]
        if word.startswith("-") and len(word) > 1:
            name, colon, value = word.partition(":")
            name = name.lower()
            if name in _START_SWITCHES:
                index += 1
                continue
            if not colon:
                index += 1
                value = given[index] if index < len(given) else ""
            if len(name) >= 2 and "-filepath".startswith(name):
                target = value
            elif name == "-args" or (len(name) >= 2 and "-argumentlist".startswith(name)):
                arguments.append(value)
            elif name.startswith("-redirectstandard"):
                arrows.append(">" + value)
        else:
            loose.append(word)
        index += 1
    if not target and loose:
        target = loose.pop(0)
    arguments += loose
    words = [word for argument in arguments for line in commands(argument.replace(",", " ")) for word in line]
    return ([target] if target else []) + words + arrows


def _started_by_powershell(words: list[str]) -> bool:
    name = program(words[0])
    if name in ("start-process", "saps"):
        return True
    lowered = [word.lower().split(":", 1)[0] for word in words[1:]]
    return name == "start" and any(word in ("-argumentlist", "-args", "-filepath") for word in lowered)


@dataclass(frozen=True)
class _Through:
    words: list[str]
    proxied: bool
    fed: bool
    assigned: tuple[str, ...]
    exhausted: bool = False  # more programs stand in front than are looked through: the command is not read


_MOST_RUNNERS = MAX_DEPTH * 8
"""The most programs looked through in front of one command (`sudo env nohup …`). More: it cannot be read."""
TOO_MANY = "more programs stand in front of what it runs than Joyfillia reads"


def _through(words: list[str]) -> _Through:
    """The words from the program on, past `NAME=value`, `sudo`, `timeout 30`, `wsl`, `Start-Process`, an `npx`."""
    rest, proxied, fed, assigned = list(words), False, False, []
    for _ in range(_MOST_RUNNERS):
        at = 0
        while at < len(rest) and _ASSIGNMENT.match(rest[at]):
            proxied = proxied or rest[at].split("=", 1)[0].upper() in _PROXY_NAMES
            at += 1
        if at:
            assigned += rest[:at]
            rest = rest[at:]
        if not rest:
            break
        if _started_by_powershell(rest):
            rest = _started(rest[1:])  # PowerShell's `start` is Start-Process, not cmd's
            continue
        name = program(rest[0])
        if name == "find":
            runs = next((index for index, word in enumerate(rest) if word in _FIND_RUNS), None)
            if runs is None:
                break
            rest = rest[runs + 1:]
            continue
        if name == "env" and any(word in ("-S", "--split-string") or word.startswith("--split-string=") for word in rest):
            break  # `env -S "bash -c" …` hands a line on (`_env_line`)
        if name not in RUNNERS:
            break
        fed = fed or name == "xargs"
        value_flags, own_words = RUNNERS[name]
        rest = rest[1:]
        while rest and rest[0].startswith("-") and rest[0] != "-":
            if rest[0] == "--" and name in ("env", "wsl", "sudo", "nohup", "time", "exec"):
                rest = rest[1:]
                break
            if name == "wsl" and rest[0].lower() in ("-e", "--exec"):
                rest = rest[1:]
                break
            takes_value = rest[0] in value_flags or rest[0].lower() in value_flags
            rest = rest[2:] if takes_value else rest[1:]
        rest = rest[own_words:]
    else:
        return _Through([], proxied, fed, tuple(assigned), exhausted=True)
    if rest and program(rest[0]) in _PACKAGE_RUNNERS:
        rest = rest[1:]
        while rest and rest[0].startswith("-"):
            flag, eq, value = rest[0].partition("=")
            if flag in ("-c", "--call"):  # `npx -c 'line'` runs the line in a shell
                line = value if eq else (rest[1] if len(rest) > 1 else "")
                return _Through(["sh", "-c", line], proxied, fed, tuple(assigned))
            rest = rest[2:] if flag in ("-p", "--package") and not eq else rest[1:]
    return _Through(rest, proxied, fed, tuple(assigned))


# ── what a program is handed to run ──────────────────────────────────────────


@dataclass(frozen=True)
class Read:
    """One command as this module reads it."""

    words: list[str]               # from the program on, past what only runs it
    proxied: bool = False          # a proxy was named on the way: a "local" request goes elsewhere
    fed: bool = False              # `xargs` hands it more words, which cannot be read here
    lines: tuple[str, ...] = ()    # the command lines it hands on: each is read as a command line of its own
    untold: str = ""               # why what it hands on cannot be read; '' when it can
    from_file: bool = False        # `untold` is about a file (a script, a package.json), not the line itself
    reader: bool = False           # a shell or an interpreter given nothing to run: it runs what it is fed
    absent: str = ""               # a file whose absence makes it run nothing (`package.json`): a line that makes it asks
    opened: tuple[str, ...] = ()   # the files it runs or reads its scripts from (whole paths), present or not


SHELLS = frozenset({"cmd", "powershell", "pwsh", "bash", "sh", "zsh", "dash", "ksh", "fish", "ash", "mksh", "csh",
                    "tcsh", "yash"})
_POWERSHELLS = frozenset({"powershell", "pwsh"})
_PYTHONS = re.compile(r"^(?:python(?:\d+(?:\.\d+)*)?w?|py)$")
_NODES = frozenset({"node", "nodejs"})
_CODE_RUNNERS = {"perl": ("-e", "-E"), "ruby": ("-e",), "php": ("-r",), "osascript": ("-e",), "bun": ("-e", "--eval",
                 "-p", "--print"), "deno": ("eval", "-e", "--eval"), "lua": ("-e",), "rscript": ("-e",),
                 "julia": ("-e", "--eval", "-E", "--print"), "tclsh": (), "irb": ()}
"""Interpreters whose one-liners, and whatever text they are fed, are never read: each asks."""
_SCRIPT_ENDINGS = (".sh", ".bash", ".bat", ".cmd", ".ps1")
_MOVERS = frozenset({"cd", "chdir", "pushd", "popd", "set-location", "sl", "push-location", "pop-location"})
_PS_VALUES = ("executionpolicy", "windowstyle", "workingdirectory", "configurationname", "configurationfile",
              "inputformat", "outputformat", "version", "psconsolefile", "settingsfile", "custompipename")
_PS_SHORT_VALUES = frozenset({"ep", "ex", "w", "wd", "if", "of", "o", "v", "sf"})


def _takes_value(flag: str) -> bool:
    """Whether a PowerShell switch, by any prefix PowerShell takes (`-exec`, `-ExecutionPolicy`), is given a value."""
    return flag in _PS_SHORT_VALUES or (len(flag) >= 2 and any(name.startswith(flag) for name in _PS_VALUES))


_WHOLE_VARIABLE = re.compile(r"^(?:\$\{?[A-Za-z_]\w*\}?|\$env:[A-Za-z_]\w*|\$\{env:[^}]+\}|%[A-Za-z_]\w*%"
                             r"|![A-Za-z_]\w*!|\$[@*#?!$0-9-])$", re.IGNORECASE)


def _held(line: str) -> str:
    """Why a line handed on cannot be read as written: it is a variable, or its program is one (`IN_A_VARIABLE`,
    which the Vault refuses); it is made when it runs, `$(…)` or a backtick (`MADE`). '' when it can be read.
    `(cd site && ls)`, `$x = Get-Date; $x` and `$HOME/bin/tool -v` are read (review 199)."""
    stripped = line.strip()
    if not stripped:
        return IN_A_VARIABLE
    if _WHOLE_VARIABLE.match(stripped) or stripped.lower().startswith("[scriptblock]"):
        return IN_A_VARIABLE
    if stripped.startswith(("$(", "`")):
        return MADE
    first = next(iter(commands(stripped)), [])
    if not first:
        return ""
    if _WHOLE_VARIABLE.match(first[0]) and not (len(first) > 1 and first[1] in ("=", "+=")):
        return IN_A_VARIABLE
    return MADE if first[0] == "$" else ""


def _a_variable(line: str) -> bool:
    """Whether a line handed on cannot be read as written (`_held`)."""
    return bool(_held(line))


def _line(text: str) -> Read:
    held = _held(text)
    return Read(words=[], untold=held) if held else Read(words=[], lines=(text,))


def _fed(given: list[str]) -> tuple[str, bool] | str | None:
    """What a program is fed on its standard input by the command itself: the text of a here-string or a
    here-document, and whether it is taken as written (`FED_TEXT`); `"file"` for `< file`; None when nothing."""
    for index, word in enumerate(given):
        if word.startswith(FED_TEXT):
            marker = FED_TEXT + "'" if word.startswith(FED_TEXT + "'") else FED_TEXT
            text = word[len(marker):] if word not in (FED_TEXT, FED_TEXT + "'") else (
                given[index + 1] if index + 1 < len(given) else "")
            return text, marker.endswith("'")
        if word.startswith("<") and not word.startswith("<("):
            return "file"
    return None


def _fed_file(given: list[str]) -> str:
    """The file named by `< file` (`<file`, or `<` then the file)."""
    for index, word in enumerate(given):
        if word.startswith("<") and not word.startswith(FED_TEXT):
            return word[1:] or (given[index + 1] if index + 1 < len(given) else "")
    return ""


def _shell_fed(given: list[str], here: str | None, files: bool, kind: str) -> Read | None:
    """A shell given its commands by the command itself: a here-string or a here-document is a line read like any
    other; `< file` is a script read like any other. None when it is fed nothing here."""
    fed = _fed(given)
    if fed is None:
        return None
    if fed == "file":
        return _script(_fed_file(given), here, files, by_shell=True, kind=kind)
    return Read(words=[], lines=(fed[0],))


def _cmd(given: list[str]) -> Read:
    """cmd runs the rest of its line after the first `/c`, `/k` or `/r`, in any case, with any number of slashes, stuck
    to other switches (`/s/c`) or to the line (`/cdel x`), inside one quoted word, after other words (measured). Each
    place such a switch stands is read: the one cmd takes is among them."""
    lines: list[str] = []
    for at, word in enumerate(given):
        for found in re.finditer(r"/+([ckr])", word, re.IGNORECASE):
            stuck = word[found.end():].strip()
            after = given[at + 1:]
            rest = after[0] if len(after) == 1 and not stuck else joined(after)  # cmd takes `/c "del x"` without its quotes
            lines.append(f"{stuck} {rest}".strip())
    if not lines:
        fed = _fed(given)
        return Read(words=[], lines=(fed[0],)) if isinstance(fed, tuple) else Read(words=[], reader=True)
    held = _held(lines[0])
    if held:
        return Read(words=[], untold=held)
    return Read(words=[], lines=tuple(dict.fromkeys(line for line in lines if line)))


def _switch(word: str) -> str:
    """A PowerShell switch's name, given with `-`, `/` or `//` (all run, measured), in small letters."""
    return word.lstrip("-/").split(":", 1)[0].lower()


def _powershell(name: str, given: list[str], here: str | None, files: bool) -> Read:
    index = 0
    while index < len(given):
        word = given[index]
        if word == "-" or word.startswith("<"):
            return _shell_fed(given[index:], here, files, "ps") or Read(words=[], reader=True)
        if word.startswith(("-", "/")) and len(word) > 1:
            flag = _switch(word)
            if flag in ("e", "ec", "ea") or (len(flag) >= 2 and ("encodedcommand".startswith(flag)
                                                                 or "encodedarguments".startswith(flag))):
                return Read(words=[], untold=ENCODED)
            if flag and ("command".startswith(flag) or flag == "cwa" or "commandwithargs".startswith(flag)):
                rest = given[index + 1:]
                if not rest or rest[0] == "-" or rest[0].startswith("<"):
                    return _shell_fed(rest, here, files, "ps") or Read(words=[], reader=True)
                return _line(" ".join(rest))
            if flag and "file".startswith(flag):
                return _script(given[index + 1] if index + 1 < len(given) else "", here, files, by_shell=True, kind="ps")
            index += 2 if _takes_value(flag) else 1
            continue
        if word.lower().endswith(".ps1"):
            return _script(word, here, files, by_shell=True, kind="ps")
        # powershell runs loose words as a command; pwsh takes the first as a script file, then fails: read as a command.
        return _line(" ".join(given[index:]))
    return Read(words=[], reader=True)


def _unix_shell(given: list[str], here: str | None, files: bool) -> Read:
    index = 0
    while index < len(given):
        word = given[index]
        if word.startswith("<") or word in ("-", "-s") or (re.match(r"^-[A-Za-z]*s[A-Za-z]*$", word) and "c" not in word):
            return _shell_fed(given[index:], here, files, "sh") or Read(words=[], reader=True)
        if re.match(r"^-[A-Za-z]*c[A-Za-z]*$", word):
            rest = [one for one in given[index + 1:] if one != "--"]
            while rest and re.match(r"^[-+][A-Za-z]+$", rest[0]):
                rest = rest[1:]
            return _line(rest[0]) if rest else Read(words=[], untold=IN_A_VARIABLE)
        if word in ("--rcfile", "--init-file"):
            # It runs that file first: a script like any other (review 199).
            first = _script(given[index + 1] if index + 1 < len(given) else "", here, files, by_shell=True, kind="sh")
            if first.untold or not files:
                return first
            then = _unix_shell(given[index + 2:], here, files)
            return Read(words=[], lines=first.lines + then.lines, untold=then.untold, from_file=then.from_file,
                        reader=then.reader, opened=first.opened + then.opened)
        if re.match(r"^[-+][A-Za-z]*[oO]$", word):
            index += 2
            continue
        if word.startswith(("-", "+")):
            index += 1
            continue
        if word.startswith(("/dev/", "/proc/")):
            return Read(words=[], reader=True)  # `bash /dev/stdin`: what it is fed
        return _script(word, here, files, by_shell=True, kind="sh")
    return _shell_fed(given, here, files, "sh") or Read(words=[], reader=True)


def _value_after(given: list[str], names: tuple[str, ...]) -> str | None:
    """The word after a switch named one of `names`, given with `/`, `//` or `-`, in any case."""
    for index, word in enumerate(given):
        if word.startswith(("-", "/")) and word.lstrip("-/").lower() in names and index + 1 < len(given):
            return given[index + 1]
    return None


def _forfiles(given: list[str]) -> Read:
    """`forfiles /p place /m mask /c "cmd /c del @path"`: its command, with each file it names as a pattern of the place,
    and `0x22` read as the letter it stands for (forfiles' own way to write a quote)."""
    line = _value_after(given, ("c",))
    if line is None:
        return Read(words=[])
    place = (_value_after(given, ("p",)) or ".").rstrip("\\/") or "."
    line = re.sub(r"0x([0-9a-fA-F]{2})", lambda found: chr(int(found.group(1), 16)), line)
    line = re.sub(r"@(?:path|file|fname|relpath)\b", lambda _: f'"{place}\\*"', line, flags=re.IGNORECASE)
    return _line(line)


def _start(given: list[str]) -> Read:
    """cmd's `start`: its switches with one or two slashes (`/d place`, `/b`, `/wait`), then a title or the program.
    A quoted title cannot be told from the program once read, so both are read."""
    rest = list(given)
    while rest and re.match(r"^/+[A-Za-z]+$", rest[0]):
        takes_value = rest[0].lstrip("/").lower() in ("d", "node", "affinity")
        rest = rest[2:] if takes_value else rest[1:]
    if rest and rest[0] == "":
        rest = rest[1:]
        return _line(joined(rest)) if rest else Read(words=[])
    if not rest:
        return Read(words=[])
    lines = [joined(rest)] + ([joined(rest[1:])] if len(rest) > 1 else [])
    return Read(words=[], lines=tuple(lines))


def _if(given: list[str]) -> Read:
    """cmd's `if`: past its condition, the command it runs. bash's `if` runs its condition as a command."""
    rest = list(given)
    while rest and rest[0].lower() in ("not", "/i", "//i"):
        rest = rest[1:]
    if not rest:
        return Read(words=[])
    first = rest[0].lower()
    if first in ("exist", "defined", "errorlevel", "cmdextversion"):
        rest = rest[2:]
    elif "==" in rest[0]:
        rest = rest[1:] if not rest[0].endswith("==") else rest[2:]
    elif len(rest) > 3 and rest[1].lower() in ("equ", "neq", "lss", "leq", "gtr", "geq", "=="):
        rest = rest[3:]
    return _line(joined(rest)) if rest else Read(words=[])


def _schtasks(given: list[str]) -> Read:
    switches = {word.lstrip("-/").lower() for word in given if word.startswith(("-", "/"))}
    if "xml" in switches or "run" in switches:
        return Read(words=[], untold=TASK)
    if switches & {"create", "change"}:
        line = _value_after(given, ("tr",))
        return _line(line) if line is not None else Read(words=[])
    return Read(words=[])


def _wmic(given: list[str]) -> Read:
    lowered = [word.lower() for word in given]
    if any(word.startswith(("/node", "-node")) for word in lowered):
        return Read(words=[], untold=ELSEWHERE)
    for index in range(len(lowered) - 3):
        if lowered[index: index + 3] == ["process", "call", "create"]:
            return _line(given[index + 3])
    return Read(words=[])


def _runas(given: list[str]) -> Read:
    line = next((word for word in given if not word.startswith(("/", "-"))), None)
    return _line(line) if line is not None else Read(words=[])


def _block(text: str) -> str:
    text = text.strip()
    if text.startswith("{") and text.endswith("}"):
        return text[1:-1].strip()
    return text.lstrip("{").strip()


def _run_block(text: str) -> Read | None:
    """A block that is run: its commands, read like a line. A `{` alone (a function's start, the rest on the next
    lines) runs nothing here; the lines after it are read in their turn."""
    block = _block(text)
    return _line(block) if block.strip() else None


_ICM_ELSEWHERE = ("computername", "cn", "session", "hostname", "vmname", "vmid", "containerid", "connectionuri", "uri")


def _invoke_command(given: list[str], here: str | None, files: bool) -> Read:
    index, block = 0, None
    while index < len(given):
        word = given[index]
        if word.startswith("-") and len(word) > 1:
            flag = _switch(word)
            if flag in _ICM_ELSEWHERE or any(len(flag) >= 3 and name.startswith(flag) for name in _ICM_ELSEWHERE):
                return Read(words=[], untold=ELSEWHERE)
            if flag in ("scriptblock", "sb") or (len(flag) >= 2 and "scriptblock".startswith(flag)):
                block = " ".join(given[index + 1:])
                break
            if flag in ("filepath", "f") or (len(flag) >= 2 and "filepath".startswith(flag)):
                return _script(given[index + 1] if index + 1 < len(given) else "", here, files, by_shell=True, kind="ps")
            index += 1
            continue
        block = " ".join(given[index:])
        break
    if block is None:
        return Read(words=[], untold=IN_A_VARIABLE)
    return _line(_block(block))


def _invoke_expression(given: list[str]) -> Read:
    rest = list(given)
    if rest and rest[0].startswith("-") and "command".startswith(_switch(rest[0]) or "-"):
        rest = rest[1:]
    if not rest:
        return Read(words=[], untold=IN_A_VARIABLE)  # fed through a pipe, or a substitution the reader split off
    return _line(" ".join(rest))


def _env_line(given: list[str]) -> Read:
    for index, word in enumerate(given):
        if word in ("-S", "--split-string") and index + 1 < len(given):
            return _line(" ".join([given[index + 1], joined(given[index + 2:])]).strip())
        if word.startswith("--split-string="):
            return _line(" ".join([word.split("=", 1)[1], joined(given[index + 1:])]).strip())
    return Read(words=[])


# ── git's settings that run a command line ───────────────────────────────────

_GIT_RUNS = re.compile(
    r"^(?:alias\..+|core\.(?:sshcommand|pager|editor|fsmonitor|askpass)|diff\.external|diff\..+\.(?:textconv|command)"
    r"|merge\..+\.driver|filter\..+\.(?:clean|smudge|process)|credential(?:\..+)?\.helper|sequence\.editor"
    r"|gpg(?:\..+)?\.program|pager\..+|interactive\.difffilter|uploadpack\.packobjectshook"
    r"|remote\..+\.(?:uploadpack|receivepack))$",
    re.IGNORECASE,
)
_GIT_ELSEWHERE = re.compile(r"^core\.hookspath$", re.IGNORECASE)


def _git_value_line(key: str, value: str) -> str | None:
    """The command line a git setting's value runs; None when the value runs none."""
    lowered = key.lower()
    if lowered.startswith("alias."):
        return value[1:] if value.startswith("!") else "git " + value
    if "credential" in lowered and not value.startswith("!"):
        return None
    return value.removeprefix("!")


def _git(given: list[str]) -> Read:
    lines: list[str] = []
    index = 0
    while index < len(given):
        word = given[index]
        setting = None
        if word == "-c" and index + 1 < len(given):
            setting, index = given[index + 1], index + 1
        elif word.startswith("-c") and "=" in word and len(word) > 2:
            setting = word[2:]
        elif word == "--config-env" or word.startswith("--config-env="):
            named = word.split("=", 1)[1] if "=" in word else (given[index + 1] if index + 1 < len(given) else "")
            if _GIT_RUNS.match(named.split("=", 1)[0]) or _GIT_ELSEWHERE.match(named.split("=", 1)[0]):
                return Read(words=[], untold=IN_A_VARIABLE)
        elif word.lower().startswith("ext::"):
            return Read(words=[], untold=GIT_EXT)
        if setting is not None:
            key, _, value = setting.partition("=")
            if _GIT_ELSEWHERE.match(key):
                return Read(words=[], untold=GIT_ELSEWHERE)
            if _GIT_RUNS.match(key):
                line = _git_value_line(key, value)
                if line is not None:
                    lines.append(line)
        index += 1
    plain = [word for word in given if not word.startswith("-")]
    if plain[:1] == ["config"] or (plain[:2] and plain[0] == "config" and plain[1] in ("set", "--add")):
        rest = [word for word in given[given.index("config") + 1:] if word not in ("set",)]
        for at, word in enumerate(rest):
            if not word.startswith("-") and (_GIT_RUNS.match(word) or _GIT_ELSEWHERE.match(word)):
                if _GIT_ELSEWHERE.match(word):
                    return Read(words=[], untold=GIT_ELSEWHERE)
                value = next((one for one in rest[at + 1:] if not one.startswith("-")), None)
                line = _git_value_line(word, value) if value is not None else None
                if line is not None:
                    lines.append(line)
                break
    if any(_a_variable(line) for line in lines):
        return Read(words=[], untold=IN_A_VARIABLE)
    return Read(words=[], lines=tuple(lines))


def _assigned_lines(assigned: tuple[str, ...]) -> list[str]:
    return [value for name, _, value in (one.partition("=") for one in assigned) if name.upper() in _LINE_NAMES]


_PS_ENV = re.compile(r"^\$env:([A-Za-z_]\w*)=?(.*)$", re.IGNORECASE)


def _set_line(words: list[str]) -> str | None:
    """A setting whose value is run, set as a statement of its own: `export X=…`, `set X=…`, `$env:X = …`."""
    if len(words) >= 2 and program(words[0]) in ("export", "set") and "=" in words[1]:
        name, _, value = words[1].partition("=")
        return value if name.upper() in _LINE_NAMES else None
    found = _PS_ENV.match(words[0]) if words else None
    if found and found.group(1).upper() in _LINE_NAMES:
        value = found.group(2) or (words[2] if len(words) > 2 and words[1] == "=" else "")
        return value or None
    return None


# ── scripts in files ─────────────────────────────────────────────────────────


def _bash_drive(word: str) -> str:
    found = re.match(r"^/([A-Za-z])(/.*)?$", word)
    return f"{found.group(1).upper()}:{found.group(2) or '/'}" if found and os.name == "nt" else word


def _whole(word: str, here: str | None) -> str | None:
    word = os.path.expanduser(_bash_drive(word.strip().strip("'\"")))
    if os.path.isabs(word) or re.match(r"^[A-Za-z]:[\\/]", word):
        return os.path.normpath(word)
    return os.path.normpath(os.path.join(here, word)) if here else None


def _on_network(path: str) -> bool:
    """Whether a path is a place on another computer, or reaches one through a link: it is never opened, so the
    guard's own process does not reach out before any card (brief 173's rule, `folder._network`)."""
    from . import folder  # folder reads commands with this module: asked when used, not when loaded

    return folder._network(path) or folder._network_link_on_the_way(path) is not None


def _text_of(path: str, most: int) -> str | None:
    """A file's text, when it is a plain file on this computer that can be read whole within `most` bytes; else
    None. A pipe, a device, a folder, a place on another computer: None. Nothing is remembered between readings:
    what was read is the file as it is now, not as it was at the same size and time (review 199)."""
    _spend(0)
    if _on_network(path):
        return None
    try:
        seen = os.stat(path)
    except (OSError, ValueError):
        return None
    if not stat.S_ISREG(seen.st_mode) or seen.st_size > most:
        return None
    try:
        handle = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0))
    except (OSError, ValueError):
        return None
    try:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            return None  # made a pipe between the look and the opening
        chunks, size = [], 0
        while size <= most:
            chunk = os.read(handle, most + 1 - size)
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
    except OSError:
        return None
    finally:
        os.close(handle)
    if size > most:
        return None
    try:
        return b"".join(chunks).decode("utf-8-sig")
    except UnicodeDecodeError:
        return None


_SHELL_LINE = re.compile(r"^#!\s*(?:\S*/)?(?:env\s+(?:-\S+\s+)*)?(sh|bash|dash|zsh|ksh|ash|mksh|busybox\s+sh)\b")
NOT_A_SHELL = "it runs a script whose first line names another program than a shell: {name}"


def _kind(path: str) -> str:
    lowered = path.lower()
    return "bat" if lowered.endswith((".bat", ".cmd")) else "ps" if lowered.endswith(".ps1") else "sh"


def _script_lines(text: str, path: str, kind: str) -> str:
    """A script's commands, without the lines its own shell takes as comments (`#` for bash and PowerShell; `::`
    and `rem` for cmd, which runs a line that starts with `#`), its own folder written out (`%~dp0`)."""
    folder = os.path.dirname(path)
    kept = []
    for line in text.splitlines():
        plain = line.strip()
        lowered = plain.lower()
        if not plain:
            continue
        if kind == "bat" and (plain.startswith("::") or lowered.startswith(("rem ", "@rem ")) or lowered in ("rem", "@rem")):
            continue
        if kind != "bat" and plain.startswith("#"):
            continue
        if kind == "bat" and lowered in ("@echo off", "echo off", "setlocal", "@setlocal"):
            continue
        line = re.sub(r"%~dp0", lambda _: folder + os.sep, line, flags=re.IGNORECASE)
        line = re.sub(r"\$PSScriptRoot", lambda _: folder, line, flags=re.IGNORECASE)
        kept.append(line)
    return "\n".join(kept)


def _script(word: str, here: str | None, files: bool, *, by_shell: bool, kind: str | None = None) -> Read:
    """A shell script, read as its lines. One that cannot be opened whole asks; so does one named by a variable,
    and one run by its name whose first line names another program (`#!/usr/bin/env python3`)."""
    if not files:
        return Read(words=[])
    if not word or re.search(r"[$%`]", word) or _held(word):
        return Read(words=[], untold=NOT_OPENED.format(name=word or "(none)"), from_file=True)
    if not by_shell and "/" not in word and "\\" not in word and here is None:
        return Read(words=[])  # cmd's `x.bat` with no folder known: a program of the computer
    path = _whole(word, here)
    if path is None:
        return Read(words=[], untold=NO_FOLDER, from_file=True)
    text = _text_of(path, MOST_READ)
    if text is None:
        if not by_shell and "/" not in word and "\\" not in word and not _on_network(path) and not os.path.lexists(path):
            return Read(words=[])  # cmd looks in the folder first, then on the PATH: a program of the computer
        return Read(words=[], untold=NOT_OPENED.format(name=word), from_file=True, opened=(path,))
    kind = kind or _kind(path)
    if not by_shell and kind == "sh" and text.startswith("#!") and not _SHELL_LINE.match(text):
        return Read(words=[], untold=NOT_A_SHELL.format(name=word), from_file=True, opened=(path,))
    return Read(words=[], lines=(_script_lines(text, path, kind),), opened=(path,))


def _named_script(word: str) -> bool:
    """A word that runs a script by its own name: with its folder (`./x.sh`, `.\\x.ps1`), or cmd's `x.bat`."""
    lowered = word.lower()
    return lowered.endswith(_SCRIPT_ENDINGS) and ("/" in word or "\\" in word or lowered.endswith((".bat", ".cmd")))


# ── a project's scripts (`npm run`, `yarn build`, `pnpm install`) ─────────────

_INSTALL = ("preinstall", "install", "postinstall", "prepublish", "preprepare", "prepare", "postprepare")
_PACKING = ("prepack", "prepare", "postpack")
_LIFE = {
    "install": _INSTALL, "i": _INSTALL, "in": _INSTALL, "ins": _INSTALL, "inst": _INSTALL, "insta": _INSTALL,
    "instal": _INSTALL, "isnt": _INSTALL, "isnta": _INSTALL, "isntal": _INSTALL, "isntall": _INSTALL, "add": _INSTALL,
    "a": _INSTALL, "ci": _INSTALL, "clean-install": _INSTALL, "ic": _INSTALL, "install-clean": _INSTALL,
    "isntall-clean": _INSTALL, "install-test": _INSTALL, "it": _INSTALL, "install-ci-test": _INSTALL, "cit": _INSTALL,
    "rebuild": _INSTALL, "rb": _INSTALL, "update": _INSTALL, "up": _INSTALL, "upgrade": _INSTALL, "udpate": _INSTALL,
    "link": _INSTALL, "ln": _INSTALL, "import": _INSTALL, "remove": _INSTALL, "rm": _INSTALL, "uninstall": _INSTALL,
    "pack": _PACKING, "publish": ("prepublishOnly", *_PACKING, "publish", "postpublish"),
    "version": ("preversion", "version", "postversion"), "restart": ("restart", "stop", "start"),
    "test": ("test",), "t": ("test",), "tst": ("test",), "start": ("start",), "stop": ("stop",),
}
"""What runs a project's own scripts besides `run`: an install runs its install scripts, `pack` its packing ones."""
_PM_FOLDER = frozenset({"--prefix", "-C", "--dir", "--cwd"})
_PM_VALUES = frozenset({"--loglevel", "--userconfig", "--globalconfig", "--registry", "--cache", "--tag", "--otp",
                        "--scope", "--include", "--omit", "--reporter", "--config", "--network-concurrency",
                        "--store-dir", "--virtual-store-dir", "--modules-folder", "--mutex", "--cache-folder",
                        "--global-folder", "--link-folder", "--use-yarnrc", "--preferred-cache-folder", "--access",
                        "--auth-type", "--save-prefix", "--lockfile-dir", "--depth", "--fetch-retries",
                        "--fetch-timeout", "--os", "--cpu", "--libc", "--package"})
_PM_PLAIN = frozenset({"-s", "--silent", "-q", "--quiet", "-d", "-dd", "-ddd", "--verbose", "-y", "--yes", "--no",
                       "-g", "--global", "--if-present", "--ignore-scripts", "-D", "--save-dev", "-E", "--save-exact",
                       "-P", "--save-prod", "-O", "--save-optional", "--no-save", "--save", "-S", "--frozen-lockfile",
                       "--immutable", "--prefer-offline", "--offline", "--production", "--prod", "--dev", "--force",
                       "-f", "--legacy-peer-deps", "--no-audit", "--no-fund", "--json", "--parseable", "--color",
                       "--no-color", "--foreground-scripts", "--version", "-v", "-h", "--help", "--non-interactive",
                       "--pure-lockfile", "--no-progress", "--prefer-frozen-lockfile", "--no-frozen-lockfile",
                       "--strict-peer-dependencies", "--shamefully-hoist", "--stream", "--no-bail", "--bail",
                       "--sequential", "--aggregate-output"})
_PM_MANY = frozenset({"--ws", "--workspaces", "--workspace", "-w", "-W", "--include-workspace-root", "-r",
                      "--recursive", "--filter", "-F", "--filter-prod", "--workspace-root", "--script-shell",
                      "--ignore-workspace"})
_PM_MANY_COMMANDS = frozenset({"workspace", "workspaces", "recursive", "multi", "m", "explore"})
_PM_LINES = frozenset({"exec", "x", "dlx"})
MANY = "it runs the scripts of several projects (a workspace), which Joyfillia does not read"
PM_FLAG = "it gives {program} a setting Joyfillia does not know before its command"


@dataclass(frozen=True)
class _Scripts:
    """What a package manager's command runs of a project's scripts."""

    names: tuple[str, ...] = ()       # these scripts, with their pre and post scripts, when the project has them
    by_name: bool = False             # `yarn build`: a script only when the project has one by that name
    extra: tuple[str, ...] = ()       # words handed to the script
    folder: str | None = None         # the folder flag given (`--prefix`, `--cwd`)
    line: str | None = None           # `npm exec cp …`, `npm exec -c '…'`: a command line it runs
    untold: str = ""                  # why it cannot be read


def _project(words: list[str], assigned: tuple[str, ...]) -> _Scripts | None:
    """The one place that knows how npm, pnpm, yarn and bun run a project's scripts (review 199): a flag's value
    is skipped, a workspace asks, an install runs its install scripts, `exec` runs a command line, and a first word
    that names one of the project's scripts runs it. None when the command runs none."""
    name = program(words[0])
    if any(one.split("=", 1)[0].lower().startswith(("npm_config_", "yarn_", "pnpm_", "bun_")) for one in assigned):
        return _Scripts(untold=PM_FLAG.format(program=name))
    plain: list[str] = []
    extra: tuple[str, ...] = ()
    folder: str | None = None
    call: str | None = None
    asked_about = False
    index = 1
    while index < len(words):
        word = words[index]
        if word == "--":
            extra = tuple(words[index + 1:])
            break
        if word.startswith("-") and word != "-":
            flag, eq, value = word.partition("=")
            following = words[index + 1] if index + 1 < len(words) else ""
            if flag in _PM_MANY:
                return _Scripts(untold=MANY)
            if flag in ("-c", "--call") and plain[:1] and plain[0] in _PM_LINES:
                call = value if eq else following
                index += 1 if eq else 2
                continue
            if flag in _PM_FOLDER:
                folder = value if eq else following
                index += 1 if eq else 2
                continue
            if flag in _PM_VALUES:
                index += 1 if eq else 2
                continue
            asked_about = asked_about or flag in ("-v", "--version", "-h", "--help")
            if not plain and not eq and flag not in _PM_PLAIN:
                return _Scripts(untold=PM_FLAG.format(program=name))  # it may take the next word: the command
            index += 1
            continue
        plain.append(word)
        index += 1
    if call is not None:
        return _Scripts(line=call, folder=folder)
    if not plain:
        if name == "yarn" and not asked_about:
            return _Scripts(names=_INSTALL, folder=folder)  # `yarn` alone installs
        return None
    first, rest = plain[0], (*plain[1:], *extra)
    if first in _PM_MANY_COMMANDS:
        return _Scripts(untold=MANY)
    if first in ("run", "run-script", "rum", "urn"):
        return _Scripts(names=(plain[1],), extra=(*plain[2:], *extra), folder=folder) if len(plain) > 1 else None
    if first in _PM_LINES:
        return _Scripts(line=joined(list(rest)), folder=folder) if rest else None
    life = _LIFE.get(first)
    if life is not None:
        return _Scripts(names=life if first in life else (first, *life), extra=extra, folder=folder)
    # Any other first word runs the project's script of that name when it has one, whatever the lists say.
    return _Scripts(names=(first,), by_name=True, extra=rest, folder=folder)


def _npm_pkg_set(words: list[str]) -> list[str]:
    """`npm pkg set scripts.x="line"`: the line, run by a later `npm run x`, judged now."""
    plain = [word for word in words[1:] if not word.startswith("-")]
    if program(words[0]) != "npm" or plain[:2] != ["pkg", "set"]:
        return []
    return [word.split("=", 1)[1] for word in plain[2:] if word.lower().startswith("scripts.") and "=" in word]


def _folders_above(folder: str) -> list[str]:
    found, place = [], os.path.dirname(os.path.normpath(folder))
    while place and place not in found:
        found.append(place)
        parent = os.path.dirname(place)
        if parent == place:
            break
        place = parent
    return found


@functools.lru_cache(maxsize=16)
def _scripts_table(text: str) -> dict | None:
    """A `package.json`'s scripts, by its text: the same text is parsed once."""
    try:
        found = json.loads(text)
    except (ValueError, RecursionError):
        return None
    table = found.get("scripts", {}) if isinstance(found, dict) else None
    return table if isinstance(table, dict) else None


def _package(words: list[str], here: str | None, files: bool, assigned: tuple[str, ...] = ()) -> Read | None:
    wanted = _project(words, assigned)
    if wanted is None or not files:
        return None
    if wanted.untold:
        return Read(words=[], untold=wanted.untold, from_file=True)
    folder = _whole(wanted.folder, here) if wanted.folder else here
    prefix = f'cd "{folder}" && ' if wanted.folder and folder else ""
    if wanted.line is not None:
        return _line(prefix + wanted.line) if wanted.line.strip() else Read(words=[], untold=IN_A_VARIABLE)
    if folder is None:
        return Read(words=[], untold=NO_FOLDER, from_file=True)
    path = os.path.join(folder, "package.json")
    shown = os.path.join(wanted.folder, "package.json") if wanted.folder else "package.json"
    if _on_network(path):
        return Read(words=[], untold=NO_PACKAGE.format(name=shown), from_file=True, opened=(path,))
    if not os.path.lexists(path):
        # npm, pnpm and yarn take the nearest package.json above: that one is outside the folder and asks. With none
        # anywhere they run nothing (`yarn lint` is then yarn's own command), unless the line makes one (`untold`).
        above = next((place for place in _folders_above(folder) if os.path.lexists(os.path.join(place, "package.json"))),
                     None)
        if above is None:
            named_run = not wanted.by_name and wanted.names and wanted.names[0] not in _INSTALL + _PACKING
            return Read(words=[], absent="package.json", opened=(path,)) if named_run else Read(words=[], opened=(path,))
        return Read(words=[], untold=NO_PACKAGE.format(name=os.path.join(above, "package.json")), from_file=True,
                    opened=(path,))
    text = _text_of(path, MOST_PACKAGE)
    try:
        # It is read only from inside the folder the work runs in, by where it really is (no link leads it out).
        real, bound = os.path.realpath(path), os.path.realpath(here or folder)
        inside = os.path.normcase(real).startswith(os.path.normcase(bound.rstrip("\\/")) + os.sep)
    except (OSError, ValueError):
        inside = False
    table = _scripts_table(text) if text is not None and inside else None
    if table is None:
        return Read(words=[], untold=NO_PACKAGE.format(name=shown), from_file=True, opened=(path,))
    if wanted.by_name and wanted.names[0] not in table:
        return Read(words=[], opened=(path,))
    lines: list[str] = []
    taken: set[str] = set()
    for script in wanted.names:
        for name in (f"pre{script}", script, f"post{script}"):
            if name not in table or name in taken:
                continue
            taken.add(name)
            line = table[name]
            if not isinstance(line, str):
                return Read(words=[], untold=NO_PACKAGE.format(name=shown), from_file=True, opened=(path,))
            if name == script and wanted.extra and script == wanted.names[0]:
                line = f"{line} {joined(list(wanted.extra))}"
            lines.append(line)
    return Read(words=[], lines=tuple(dict.fromkeys(prefix + line for line in lines)), opened=(path,))


# ── one-liners ───────────────────────────────────────────────────────────────

PY_MODULES: dict[str, frozenset[str] | None] = {
    "sys": frozenset({"version", "version_info", "platform", "executable", "argv", "stdin", "stdout", "stderr",
                      "maxsize", "byteorder", "implementation"}),
    "json": frozenset({"load", "loads", "dumps"}),
    "platform": frozenset({"system", "release", "version", "machine", "python_version", "platform", "architecture",
                           "node", "processor", "python_implementation"}),
    "math": None,  # every name of math is a number or a calculation
    # Not `re.match`: the word names the Vault's call, which only `cloud_pack` may name (test_vault_match, 187).
    "re": frozenset({"compile", "search", "fullmatch", "findall", "finditer", "sub", "subn", "split",
                     "escape", "IGNORECASE", "I", "MULTILINE", "M", "DOTALL", "S"}),
    "datetime": frozenset({"datetime", "date", "time", "timedelta", "timezone"}),
    "time": frozenset({"time", "time_ns", "strftime", "localtime", "gmtime", "perf_counter", "monotonic", "ctime"}),
    "hashlib": frozenset({"sha256", "sha1", "md5", "sha512", "sha384", "sha224", "blake2b", "blake2s"}),
    "base64": frozenset({"b64encode", "b64decode", "urlsafe_b64encode", "urlsafe_b64decode", "b16encode", "b32encode"}),
    "uuid": frozenset({"uuid4", "uuid1"}),
    "string": None,
}
"""The modules a Python one-liner may use and run unasked, with the names of each it may use (None: any public one)."""
PY_NAMES = frozenset({"print", "len", "str", "int", "float", "bool", "list", "dict", "tuple", "set", "sorted",
                      "reversed", "sum", "min", "max", "abs", "round", "range", "enumerate", "zip", "any", "all",
                      "repr", "chr", "ord", "hex", "bin", "oct", "divmod", "bytes", "format", "frozenset", "map",
                      "filter", "isinstance", "pow"})
"""Python's own names a one-liner may use: none reaches a file, a program, the network or other code."""
PY_METHODS = frozenset({"keys", "values", "items", "get", "split", "rsplit", "strip", "lstrip", "rstrip", "join", "upper",
                        "lower", "title", "replace", "startswith", "endswith", "count", "index", "find", "splitlines",
                        "append", "extend", "sort", "isdigit", "isalpha", "zfill", "ljust", "rjust", "center", "read",
                        "readline", "readlines", "write", "major", "minor", "micro", "name", "real", "imag", "encode",
                        "decode", "format", "isoformat", "strftime", "hexdigest", "digest", "now", "today", "utcnow",
                        "fromtimestamp", "timestamp", "year", "month", "day", "hour", "minute", "second", "weekday",
                        "days", "seconds", "total_seconds", "group", "groups", "span", "partition", "rpartition",
                        "casefold", "isspace", "isupper", "islower", "isalnum", "capitalize", "swapcase", "hex",
                        "sub", "search", "findall", "fullmatch"})
"""The names a one-liner may use on a value (`x.split()`, `sys.stdin.read()`, `sys.stdout.write()`). Not `match`
(see `re` above): a one-liner that uses it asks."""
_PY_OWN = frozenset(dir(builtins))
_PY_NODES = (ast.Module, ast.Expr, ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Import, ast.ImportFrom, ast.alias,
             ast.Call, ast.keyword, ast.Attribute, ast.Name, ast.Load, ast.Store, ast.Constant, ast.JoinedStr,
             ast.FormattedValue, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Subscript, ast.Slice,
             ast.List, ast.Tuple, ast.Dict, ast.Set, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp,
             ast.comprehension, ast.Starred, ast.For, ast.If, ast.While, ast.Pass, ast.Break, ast.Continue,
             ast.NamedExpr, ast.operator, ast.unaryop, ast.boolop, ast.cmpop, ast.expr_context)
"""The forms of Python a one-liner may be written in. No function, class, lambda, `with`, `try`, `del` or `global`."""

_NODE_VALUE = (r"(?:process\.(?:version|platform|arch|pid|execPath|versions\.\w+)|process\.cwd\(\)"
               r"|require\(['\"](?:os|path)['\"]\)\.(?:platform|arch|release|type|hostname|homedir|tmpdir|cpus|EOL|sep)"
               r"(?:\(\))?(?:\.length)?|-?\d+(?:\.\d+)?|'[^'\\`$]*'|\"[^\"\\`$]*\")")
_NODE_EXPRESSION = rf"{_NODE_VALUE}(?:\s*[-+*/%]\s*{_NODE_VALUE})*"
NODE_FORMS = (
    re.compile(rf"^\s*console\.log\(\s*{_NODE_EXPRESSION}(?:\s*,\s*{_NODE_EXPRESSION})*\s*\)\s*;?\s*$"),
)
"""The whole node one-liners that run unasked: `console.log` of the version, the platform, the folder, a few names of
`os` and `path`, numbers and plain strings, added up. For `-p`, the same value alone as well."""
NODE_PRINTED = re.compile(rf"^\s*{_NODE_EXPRESSION}\s*;?\s*$")


def plain_python(code: str) -> bool:
    """Whether a Python one-liner touches nothing: read by Python's own parser, every form, name, attribute and call in
    it is on the lists above. Anything else, and anything that does not parse, is not plain. A module is used only as
    `module.name`: never bound to another name, where its other names would pass as a value's."""
    _spend(0)
    try:
        tree = ast.parse(code, mode="exec")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        return False
    modules: dict[str, str] = {}
    bound: set[str] = set()
    try:
        nodes = list(ast.walk(tree))
    except RecursionError:
        return False
    owners = {id(node.value) for node in nodes if isinstance(node, ast.Attribute)}
    for node in nodes:
        if not isinstance(node, _PY_NODES):
            return False
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name not in PY_MODULES:
                    return False
                modules[alias.asname or alias.name] = alias.name
        elif isinstance(node, ast.ImportFrom):
            allowed = PY_MODULES.get(node.module or "", frozenset()) if node.module in PY_MODULES and not node.level else frozenset()
            for alias in node.names:
                if alias.name.startswith("_") or alias.name == "*" or (allowed is not None and alias.name not in allowed):
                    return False
                bound.add(alias.asname or alias.name)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            bound.add(node.id)
    if bound & set(modules):
        return False  # `import re; re = …`: the name no longer means the module
    for node in nodes:
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Store):
            # A name bound in the line counts only when it is no name of Python's own: `print(open(…)); open = 1`
            # reads the real `open` before the line binds its own.
            ours = node.id in bound and node.id not in _PY_OWN
            if node.id.startswith("_") or not (node.id in PY_NAMES or node.id in modules or ours):
                return False
            if node.id in modules and id(node) not in owners:
                return False  # `m = os`, `print(sys)`: a module handed on as a value
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_"):
                return False
            owner = node.value.id if isinstance(node.value, ast.Name) and node.value.id in modules else None
            if owner is not None:
                allowed = PY_MODULES[modules[owner]]
                if allowed is not None and node.attr not in allowed:
                    return False
            elif node.attr not in PY_METHODS:
                return False
        elif isinstance(node, ast.Call) and not isinstance(node.func, (ast.Name, ast.Attribute)):
            return False  # `x[0]()`, `f()()`: what is called cannot be named
    return True


def _imported(code: str) -> set[str]:
    try:
        tree = ast.parse(code, mode="exec")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        return set()
    names = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    return names | {(node.module or "").split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}


def _shadowed(code: str, here: str | None) -> bool:
    """Whether a module the one-liner imports may be loaded from the folder it runs in instead of Python's own
    (`./json.py`): Python looks there first for `-c` and for text it is fed. With no folder known: it may."""
    names = _imported(code) - set(sys.builtin_module_names)
    if not names:
        return False
    if here is None:
        return True
    try:
        present = {entry.lower() for entry in os.listdir(here)}
    except OSError:
        return True
    for name in names:
        lowered = name.lower()
        if lowered in present or any(entry.startswith(lowered + ".") for entry in present):
            return True
    return False


_PY_LETTERS = frozenset("bBdEIOPqsSuvVx")
"""Python's switches that change nothing of what a one-liner does. Any other letter (`-i`, `-R`) asks."""
_PY_CODE_MODULES = frozenset({"timeit", "cProfile", "profile", "trace", "pdb", "code", "runpy", "doctest", "idlelib"})
"""Modules run with `-m` that run Python text given on the command line: they ask."""
_PY_SETTINGS = frozenset({"PYTHONIOENCODING", "PYTHONUTF8", "PYTHONUNBUFFERED", "PYTHONDONTWRITEBYTECODE",
                          "PYTHONWARNINGS", "PYTHONHASHSEED", "PYTHONLEGACYWINDOWSSTDIO"})
"""Settings of Python given with a one-liner that change nothing it loads. Any other `PYTHON…` setting asks."""


def _python_code(code: str, seen: set[str], here: str | None, files: bool) -> Read | None:
    if not plain_python(code):
        return Read(words=[], untold=ONE_LINER.format(program="Python"))
    if files and not seen & {"I", "P"} and _shadowed(code, here):
        return Read(words=[], untold=ONE_LINER.format(program="Python"), from_file=True)
    return None


def _python(given: list[str], here: str | None, files: bool) -> Read | None:
    """Python given its text by any road: `-c`, `-` or nothing and a here-string or a here-document. Read when the
    road is one this module parses; anything else asks: an unknown switch, `-i`, a module that runs text."""
    seen: set[str] = set()
    index = 0
    while index < len(given):
        word = given[index]
        if word == "-" or word.startswith("<"):
            break
        if word.startswith("--"):
            return None if word in ("--version", "--help") else Read(words=[], untold=ONE_LINER.format(program="Python"))
        if word.startswith("-") and len(word) > 1:
            letters, at = word[1:], 0
            while at < len(letters):
                letter = letters[at]
                if letter == "c":
                    code = letters[at + 1:] or (given[index + 1] if index + 1 < len(given) else "")
                    return _python_code(code, seen, here, files)
                if letter == "m":
                    module = letters[at + 1:] or (given[index + 1] if index + 1 < len(given) else "")
                    return Read(words=[], untold=ONE_LINER.format(program="Python")) if (
                        module.split(".")[0] in _PY_CODE_MODULES) else None
                if letter in "WX":
                    index += 0 if at + 1 < len(letters) else 1
                    break
                if letter not in _PY_LETTERS:
                    return Read(words=[], untold=ONE_LINER.format(program="Python"))
                seen.add(letter)
                at += 1
            index += 1
            continue
        return None  # a program the Agent wrote: not read here
    fed = _fed(given[index:])
    if fed is None or fed == "file":
        return Read(words=[], reader=True)
    text, as_written = fed
    if not as_written and re.search(r"[$`]", text):
        return Read(words=[], untold=ONE_LINER.format(program="Python"))  # the shell puts something in place
    return _python_code(text, seen, here, files)


def _node(words: list[str]) -> Read | None:
    """A node one-liner runs unasked only as the whole command `node -e|-p FORM` (`NODE_FORMS`); any other word with
    it (`-r ./x.js` runs a file first), and any text it is fed, asks."""
    given = words[1:]
    fed = _fed(given)
    if isinstance(fed, tuple):
        return Read(words=[], untold=ONE_LINER.format(program="node"))
    for index, word in enumerate(given):
        flag, eq, attached = word.partition("=")
        if flag in ("-e", "--eval", "-p", "--print", "-pe", "-ep"):
            code = attached if eq else (given[index + 1] if index + 1 < len(given) else "")
            printed = flag in ("-p", "--print", "-pe", "-ep")
            whole = len(given) == (1 if eq else 2) and index == 0
            if whole and (any(form.match(code) for form in NODE_FORMS) or (printed and NODE_PRINTED.match(code))):
                return None
            return Read(words=[], untold=ONE_LINER.format(program="node"))
    if "-" in given or fed == "file" or not any(not word.startswith("-") for word in given):
        return Read(words=[], reader=True)
    return None  # a program the Agent wrote: not read here


def _code_runner(name: str, given: list[str]) -> Read | None:
    flags = _CODE_RUNNERS[name]
    fed = _fed(given)
    if isinstance(fed, tuple):
        return Read(words=[], untold=ONE_LINER.format(program=name))
    for word in given:
        if word in flags or (name == "perl" and re.match(r"^-[A-Za-z]*[eE]$", word)):
            return Read(words=[], untold=ONE_LINER.format(program=name))
        if name == "deno" and word == "eval":
            return Read(words=[], untold=ONE_LINER.format(program=name))
    if fed == "file" or not any(not word.startswith("-") for word in given):
        return Read(words=[], reader=True)
    return None


# ── the reader ───────────────────────────────────────────────────────────────


def _substitutions(word: str) -> list[str]:
    """The command lines a word runs to make itself: `$(…)` and backticks, also inside double quotes, where the
    shell still runs them (`echo "$(cp …)"`, review 199). Read like any other line."""
    found: list[str] = []
    at = 0
    while at < len(word):
        if word.startswith("$(", at):
            depth, end = 1, at + 2
            while end < len(word) and depth:
                depth += {"(": 1, ")": -1}.get(word[end], 0)
                end += 1
            found.append(word[at + 2: end - 1 if depth == 0 else end])
            at = end
            continue
        if word[at] == "`":
            end = word.find("`", at + 1)
            if end < 0:
                break
            found.append(word[at + 1: end])
            at = end + 1
            continue
        at += 1
    return [line for line in found if line.strip()]


def read(words: list[str], here: str | None = None, *, files: bool = True) -> Read:
    """One command, read: the program it runs, past what only runs it, and the command lines it hands on (`lines`),
    or why they cannot be read (`untold`). `here`: the folder the command runs in, where a script or a
    `package.json` is read from. `files=False` reads no file."""
    _spend(0)
    through = _through(words)
    rest = through.words
    common = {"words": rest, "proxied": through.proxied, "fed": through.fed}
    if through.exhausted:
        return Read(**common, untold=TOO_MANY)
    found = _handed(rest, here, files, through.assigned)
    extra = _assigned_lines(through.assigned)
    if rest and (set_line := _set_line(rest)) is not None:
        extra.append(set_line)
    extra += _npm_pkg_set(rest) if rest else []
    if any(_a_variable(line) for line in extra):
        return Read(**common, untold=IN_A_VARIABLE)
    made = [line for word in words for line in _substitutions(word)]
    if (found is None or not found.untold) and rest and _settings_run(rest, through.assigned):
        names = " ".join(one.split("=", 1)[0] for one in through.assigned)
        found = Read(words=[], untold=NOT_OPENED.format(name=names), from_file=True)
    if found is None or not found.untold:
        held = next((why for line in made if (why := _held(line))), "")
        if held:
            return Read(**common, untold=MADE, opened=found.opened if found else ())
    if found is None:
        return Read(**common, lines=tuple(extra + made))
    return Read(**common, lines=tuple(extra + made) + found.lines, untold=found.untold, from_file=found.from_file,
                reader=found.reader, absent=found.absent, opened=found.opened)


def _settings_run(words: list[str], assigned: tuple[str, ...]) -> bool:
    """Settings given with a program that make it load a file of their own first: `PYTHONPATH` for Python,
    `BASH_ENV` and `ENV` for a shell (review 199). That file is not read here."""
    names = {one.split("=", 1)[0].upper() for one in assigned}
    name = program(words[0])
    if _PYTHONS.match(name):
        return any(one.startswith("PYTHON") and one not in _PY_SETTINGS for one in names)
    return name in SHELLS and bool(names & {"BASH_ENV", "ENV", "ZDOTDIR"})


def _handed(words: list[str], here: str | None, files: bool, assigned: tuple[str, ...] = ()) -> Read | None:
    if not words:
        return None
    first = words[0]
    name = program(first)
    given = words[1:]
    if first.startswith("{"):
        return _run_block(joined(words))  # PowerShell's `& { … }`: the block is run
    if name == "cmd":
        return _cmd(given)
    if name in _POWERSHELLS:
        return _powershell(name, given, here, files)
    if name in SHELLS:
        return _unix_shell(given, here, files)
    if name in ("eval",):
        return _line(" ".join(given)) if given else Read(words=[], untold=IN_A_VARIABLE)
    if name in ("invoke-expression", "iex"):
        return _invoke_expression(given)
    if name in ("invoke-command", "icm"):
        return _invoke_command(given, here, files)
    if name in (".", "source"):
        if given and given[0].startswith("{"):
            return _run_block(joined(given))
        return _script(given[0], here, files, by_shell=True) if given else None
    if name == "start":
        return _start(given)
    if name == "forfiles":
        return _forfiles(given)
    if name == "for" and any(word.lower() in ("/f", "//f") for word in given[:3]):
        return Read(words=[], untold=CMD_LOOP)  # cmd's `for /f` runs the command in its brackets and builds the next
    if name == "if":
        return _if(given)
    if name in ("do", "then", "else", "elif"):
        return _line(joined(given)) if given else None
    if name == "schtasks":
        return _schtasks(given)
    if name == "wmic":
        return _wmic(given)
    if name == "runas":
        return _runas(given)
    if name == "env":
        return _env_line(given)
    if name == "git":
        return _git(given)
    if _PYTHONS.match(name):
        return _python(given, here, files)
    if name in _NODES:
        return _node(words)
    if name in _CODE_RUNNERS:
        found = _code_runner(name, given)
        if found is not None and (name != "bun" or found.untold):
            return found
    if name in ("npm", "pnpm", "yarn", "bun"):
        return _package(words, here, files, assigned)
    if name.startswith("[scriptblock]") or "invokecommand" in first.lower() or "invokescript" in first.lower():
        return Read(words=[], untold=IN_A_VARIABLE)
    if _named_script(first):
        return _script(first, here, files, by_shell=False)
    return None


# ── what the shell puts in place of a variable ───────────────────────────────

Known = dict[tuple[str, str], tuple[str, ...]]
"""The variables of one line as far as they are certain: ("$", NAME) set by bash's `NAME=v` (its case kept), ("ps",
name) by PowerShell's `$name = v`, ("env", name) by `$env:name = v`, each with its one value once its set has run;
("touched", name) for every name the line sets or changes in a way that is not certain (`settled`)."""

_USE = re.compile(r"\$\{([A-Za-z_]\w*)\}|\$env:([A-Za-z_]\w*)|\$([A-Za-z_]\w*)|%([A-Za-z_]\w*)%"
                  r"|\$(?=[({\d@*#?!$-])|%(?=[\d~*])|![A-Za-z_]\w*!|%%?[A-Za-z](?![\w%])", re.IGNORECASE)
_LITERAL = frozenset({"null", "true", "false"})  # PowerShell's `$null`, `$true`: values, not places
_PLAIN_VALUE = re.compile(r"^[A-Za-z0-9_./:@+,=-]+$")
_PLAIN_PS_VALUE = re.compile(r"^[A-Za-z0-9_./:@+,=\\-]+$")
_BASH_SET = re.compile(r"^([A-Za-z_]\w*)=(.*)$", re.DOTALL)
_PS_SET = re.compile(r"^\$(env:)?([A-Za-z_]\w*)(?:=(.*))?$", re.IGNORECASE | re.DOTALL)
_UNSETTLING = frozenset({"eval", "source", ".", "function", "declare", "typeset", "local", "readonly", "let", "alias",
                         "trap", "set", "shopt", "builtin", "command", "exec", "read", "mapfile", "readarray",
                         "getopts", "unset", "set-variable", "sv", "new-variable", "nv", "clear-variable", "clv",
                         "remove-variable", "rv", "invoke-expression", "iex", "if", "then", "else", "elif", "fi",
                         "for", "while", "until", "do", "done", "case", "esac", "select", "{", "}", "foreach", "!",
                         "[[", "coproc", "&"})
"""Programs and words that may set a variable, or skip or repeat the command that sets one, in ways not read here:
with one anywhere in the line no variable of it is certain (review 199)."""
_SET_AFTER = re.compile(r"\s*(?:[-+*/%]?=(?!=)|\+\+|--)")


@dataclass(frozen=True)
class Settled:
    """What one command line sets for certain, and what it touches otherwise (`settled`)."""

    start: Known = field(default_factory=dict)            # the names it touches, before any set has run
    certain: dict[tuple[str, str], str] = field(default_factory=dict)  # each name set once, plainly: its value


def _plain_sets(words: list[str]) -> list[tuple[tuple[str, str], str]] | None:
    """The sets a command is made of, when it is nothing but plain sets: `X=v`, `export X=v`, `$x = v`,
    `$env:x = v`. None when it is anything else."""
    if not words:
        return None
    if words[0] == "export":
        words = words[1:]
    if words and all(_BASH_SET.match(word) for word in words):
        return [(("$", found.group(1)), found.group(2)) for found in map(_BASH_SET.match, words) if found]
    ps = _PS_SET.match(words[0]) if words else None
    if ps and ((ps.group(3) is not None and len(words) == 1) or (ps.group(3) is None and len(words) == 3
                                                                   and words[1] == "=")):
        value = ps.group(3) if ps.group(3) is not None else words[2]
        return [(("env" if ps.group(1) else "ps", ps.group(2).lower()), value)]
    return None


def _touches(text: str, name: str, any_case: bool) -> int:
    """How many times a line sets or changes a name, by any spelling: `X=`, `read X`, `for X in`, `unset X`,
    `${X:=…}`, `$x = …`, `$x++`, a word `X` anywhere. Its uses (`$X`, `${X}`, `$env:X`, cmd's `%X%`) do not count.
    bash keeps the case of a name; PowerShell does not (`any_case`)."""
    count = 0
    for found in re.finditer(rf"(?<!\w){re.escape(name)}(?!\w)", text, re.IGNORECASE if any_case else 0):
        start, end = found.start(), found.end()
        before = text[max(0, start - 6): start].lower()
        if before.endswith(("$", "$env:", "${env:")):
            count += bool(_SET_AFTER.match(text, end))
        elif before.endswith("${"):
            count += text[end: end + 1] != "}"
        elif before.endswith("%") and text[end: end + 1] == "%":
            continue
        else:
            count += 1
    return count


def settled(text: str) -> Settled:
    """The variables a command line sets for certain: a name set once, plainly (`X=v`, `export X=v`, `$x = v`),
    at the top level, joined to what comes before it by `;` or a new line and to what follows by `;`, a new
    line or `&&`, its value without space, quote, `$`, `(` or a pattern, and the name set or changed nowhere else
    in the line, inside quotes and handed-on lines included. Anything else is not certain (review 199): following
    the shell's own rules was rejected (ledger, 25 November)."""
    found = pieces(text)
    used = {(match.group(2) or match.group(4), True) if match.group(2) or match.group(4) else (name, False)
            for match in _USE.finditer(text) if (name := next((one for one in match.groups() if one), None))}
    unsettled = bool(re.search(r"\bIFS\b|\w\s*\(\s*\)", text)) or any(
        words and (program(words[0]) in _UNSETTLING or words[0] in _UNSETTLING) for _, words in found)
    candidates: dict[tuple[str, str], str] = {}
    spoiled: set[str] = set()
    for index, (before, words) in enumerate(found):
        sets = _plain_sets(words)
        if sets is None:
            continue
        after = found[index + 1][0] if index + 1 < len(found) else ""
        joined_plainly = not before.strip(";\n\r") and (not after.strip(";\n\r") or after == "&&")
        for key, value in sets:
            plain = (_PLAIN_PS_VALUE if key[0] != "$" else _PLAIN_VALUE).match(value)
            if not joined_plainly or not plain or key in candidates:
                spoiled.add(key[1].lower())
            candidates[key] = value
    certain = {} if unsettled else {
        key: value for key, value in candidates.items() if key[1].lower() not in spoiled and _touches(text, key[1], key[0] != "$") == 1}
    touched = {name.lower() for name, any_case in used if unsettled or _touches(text, name, any_case)}
    touched |= {key[1].lower() for key in candidates}
    return Settled(start={("touched", name): () for name in touched}, certain=certain)


def sets(words: list[str], plan: Settled) -> Known:
    """What one command of a line sets for the commands after it: its plain sets, when `settled` found them
    certain."""
    return {key: (value,) for key, value in (_plain_sets(words) or []) if plan.certain.get(key) == value}


def _named_value(name: str, form: str, here: str | None) -> str | None:
    """A variable of this computer from the short named list, or None. bash keeps case (`$temp` is unset, and
    `rm -rf $temp/` is `rm -rf /`), so `$NAME` is taken only in capitals; `%NAME%` and `$env:NAME` in any case.
    TMPDIR is left out: Git's bash often has none."""
    upper = name.upper()
    if form == "$" and name != upper:
        return None
    if upper in ("HOME", "USERPROFILE"):
        return os.path.expanduser("~")
    if upper == "PWD":
        return here
    if upper in ("TEMP", "TMP"):
        return tempfile.gettempdir()
    if upper in ("APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PUBLIC", "SYSTEMROOT", "WINDIR", "PROGRAMFILES"):
        return os.environ.get(upper) or None
    return None


def resolved(word: str, known: Known, here: str | None) -> tuple[str, ...] | None:
    """A word with each variable put in place, when its value is certain: one the line set once, plainly, before
    this command (`known`, `settled`), or one of this computer's named few that the line does not touch. None when
    any variable in it is not certain: unset here, set twice, read from what runs, `$_`, `$1`, `${X:-a}`, cmd's
    `!X!` and `%f`. cmd puts `%X%` in place when it reads the line, before a `set` in it runs: only the named few."""
    spellings = [""]
    at = 0
    for found in _USE.finditer(word):
        bash, env, plain, cmd = found.groups()
        name = bash or env or plain or cmd
        if plain and plain.lower() in _LITERAL:
            continue
        if name is None:
            return None
        if cmd:
            values = (value,) if (value := _named_value(cmd, "%", here)) else None
        else:
            values = known.get(("env", name.lower())) if env else (
                known.get(("$", name)) or known.get(("ps", name.lower())))
            if not values and ("touched", name.lower()) not in known:
                values = (value,) if (value := _named_value(name, "env" if env else "$", here)) else None
        if not values:
            return None
        spellings = [done + word[at:found.start()] + value for done in spellings for value in values]
        at = found.end()
    return tuple(done + word[at:] for done in spellings)


def working_folder(args: object, base: str | None) -> str | None:
    """The folder a terminal step runs in: the `workdir` it gives, else `base`. None when it cannot be told."""
    workdir = args.get("workdir") if isinstance(args, dict) else None
    if isinstance(workdir, str) and workdir.strip():
        given = workdir.strip()
        if os.path.isabs(given):
            return os.path.normpath(given)
        return os.path.normpath(os.path.join(base, given)) if base else None
    return base


# ── what the same line changes before it runs it ─────────────────────────────

_WRITERS = frozenset({"cp", "copy", "xcopy", "robocopy", "rsync", "install", "ln", "mv", "move", "ren", "rename", "tee",
                      "touch", "copy-item", "cpi", "move-item", "mi", "rename-item", "rni", "new-item", "ni",
                      "set-content", "add-content", "ac", "out-file", "tar", "bsdtar", "unzip", "7z", "7za",
                      "expand-archive", "gunzip", "gzip", "bunzip2", "unxz", "xz", "patch", "truncate", "mkfifo",
                      "rm", "del", "erase", "rmdir", "rd", "remove-item", "ri", "unlink", "dd", "wget"})
"""Programs that write, move, delete or unpack: every word they are given may be a file they change. cmd's `mklink`
is not among them: it cannot replace a file that is there, and a script or a package.json that is not there asks."""
_UNPACKERS = frozenset({"tar", "bsdtar", "unzip", "7z", "7za", "expand-archive", "gunzip", "bunzip2", "unxz", "wget"})
_IN_PLACE = frozenset({"sed", "perl", "ruby"})
_FETCH_OUT = frozenset({"-o", "--output", "-O", "--remote-name", "-outfile", "-outf", "-od", "--output-dir"})
_GIT_TREE = frozenset({"checkout", "switch", "restore", "reset", "pull", "merge", "rebase", "stash", "apply", "am",
                       "cherry-pick", "revert", "clone", "worktree", "mv", "rm", "clean", "read-tree",
                       "checkout-index", "submodule"})


def _written(words: list[str], raw: list[str]) -> list[str]:
    """The words of one command that may name a file it writes, moves, deletes or unpacks: what it redirects to,
    and every word of a program that changes files (`_WRITERS`). `.` for what unpacks or changes the tree here."""
    found: list[str] = []
    for index, word in enumerate(raw):
        if ">" in word:
            target = word.rsplit(">", 1)[1].lstrip("|")
            target = target or (raw[index + 1] if index + 1 < len(raw) else "")
            if target and not target.startswith("&"):
                found.append(target)
    if not words:
        return found
    name = program(words[0])
    given = [word for word in words[1:] if not word.startswith("-") or ":" in word]
    lowered = [word.lower() for word in words[1:]]
    if name in _WRITERS or (name in _IN_PLACE and any(word.startswith("-i") or word.startswith("-pi") for word in lowered)):
        found += [word.split(":", 1)[1] if word.startswith("-") else word.split("=", 1)[-1] if name == "dd" else word
                  for word in given]
        found += ["."] if name in _UNPACKERS else []
    elif name in ("curl", "invoke-webrequest", "iwr", "invoke-restmethod", "irm") and set(lowered) & _FETCH_OUT:
        found += given + ["."]
    elif name == "git" and set(lowered) & _GIT_TREE:
        found.append(".")
    elif name in ("npm", "pnpm", "yarn", "bun") and set(lowered) & {"init", "create", "pkg", "set-script"}:
        found.append("package.json")
    return found


def _touched_file(word: str, here: str | None, path: str) -> bool:
    """Whether a word a command writes to may be the file at `path`, or a folder it is in: it names it, a folder
    around it, or cannot be told (a variable, a pattern, no folder known)."""
    if re.search(r"[$%`*?\[{!]", word):
        return True
    whole = _whole(word, here)
    if whole is None:
        return True
    written, ran = os.path.normcase(whole).rstrip("\\/"), os.path.normcase(path)
    return ran == written or ran.startswith(written + os.sep)


# ── what is kept while one tool call is judged ───────────────────────────────

_CALL: contextvars.ContextVar[dict | None] = contextvars.ContextVar("joybot_handed_call", default=None)


@contextlib.contextmanager
def one_call() -> Iterator[None]:
    """While the guard judges one tool call: what its rules read of a command line (its commands, its scripts, the
    answer of `reading`) is read once and kept until the call is answered. Between calls nothing is kept, so a
    script changed between two calls is read as it is now (review 199)."""
    token = _CALL.set({})
    try:
        yield
    finally:
        _CALL.reset(token)


def remembered(key: tuple, make: Callable[[], object]) -> object:
    """`make()`, kept under `key` for the tool call being judged (`one_call`); made afresh outside one."""
    kept = _CALL.get()
    if kept is None:
        return make()
    if key not in kept:
        kept[key] = make()
    return kept[key]


# ── the reading of one command, bounded ──────────────────────────────────────


def _now() -> float:
    return time.monotonic()


class _Slow(Exception):
    """The reading took longer, or read more, than one command may (`MOST_SECONDS`, `MOST_READS`)."""


@dataclass
class _Budget:
    deadline: float
    reads: int = 0
    commands: int = 0  # each command read gets its own number: what it changes is not held against itself
    seen: dict = field(default_factory=dict)  # (line, here, files, depth) -> _Seen


_READING = threading.local()


def _spend(reads: int) -> None:
    """Count `reads` commands against the reading of this command line, and look at the clock. Outside a reading
    (a rule reading one command on its own) nothing is counted."""
    budget = getattr(_READING, "budget", None)
    if budget is None:
        return
    budget.reads += reads
    if budget.reads > MOST_READS or _now() > budget.deadline:
        raise _Slow


@dataclass(frozen=True)
class _Seen:
    why: str = ""
    part: str = ""                                   # the command of the line where it could not be read
    reads: int = 0                                   # how many commands were read for it, handed-on ones included
    written: tuple[tuple[str, str | None, int], ...] = ()  # (word, folder, number) each command may change
    opened: tuple[tuple[str, str, int], ...] = ()          # (file, the command of the line that runs it, number)


def untold(text: str, here: str | None = None, *, files: bool = True, depth: int = 0) -> str:
    """Why some part of a command line cannot be read, or '' when all of it can: every command it hands on, to
    `MAX_DEPTH`, its scripts and its `package.json` scripts too (`files`). `here`: the folder it runs in. After a `cd`
    the folder is no longer known, so a script named by a relative path there cannot be told."""
    return reading(text, here, files=files, depth=depth)[0]


def reading(text: str, here: str | None = None, *, files: bool = True, depth: int = 0) -> tuple[str, str]:
    """`untold`, with the command of the line where it could not be read (for the card), '' when it is the whole.
    One deadline and one count for the whole reading: past either it cannot read (`TOO_SLOW`), and nothing goes on
    reading after the answer."""
    if getattr(_READING, "budget", None) is not None:
        seen = _untold(text, here, files, depth)
        return seen.why, seen.part
    _READING.budget = _Budget(deadline=_now() + MOST_SECONDS)
    try:
        seen = _untold(text, here, files, depth)
        if seen.why:
            return seen.why, seen.part
        for path, part, number in seen.opened:
            # One command that writes a file and reads it (`npm create`, `npm pkg set`) is not held against itself.
            if any(other != number and _touched_file(word, folder, path) for word, folder, other in seen.written):
                return CHANGED.format(name=os.path.basename(path)), part
        return "", ""
    except (_Slow, RecursionError):
        return TOO_SLOW, ""
    finally:
        _READING.budget = None


def _untold(text: str, here: str | None, files: bool, depth: int) -> _Seen:
    budget: _Budget = _READING.budget
    key = (text, here, files, depth)
    if key in budget.seen:
        seen = budget.seen[key]
        _spend(seen.reads)  # read before in this line: counted again, not read again
        return seen
    found_pieces, notes = _lex(text)
    reads, written, opened = 0, [], []
    why, part = (HIDDEN, "") if "comment-quote" in notes else ("", "")
    moved = False
    fed_from: list[str] | None = None
    for before, words in ([] if why else found_pieces):
        _spend(1)
        reads += 1
        at = None if moved else here
        found = read(words, at, files=files)
        shown = joined(words)
        budget.commands += 1
        number = budget.commands
        written += [(word, at, number) for word in _written(found.words, words)]
        opened += [(path, shown, number) for path in found.opened]
        piped = before.endswith("|") and not before.endswith("||")
        if not found.untold and found.reader and piped and fed_from and found.words and program(found.words[0]) in SHELLS:
            # `cat build.sh | sh`: the script it is fed is read like any other (review 199)
            found = _script(fed_from[0], at, files, by_shell=True, kind="ps" if program(found.words[0]) in _POWERSHELLS
                            else "sh")
            opened += [(path, shown, number) for path in found.opened]
        elif not found.untold and found.reader and (piped or any(word.startswith("<") for word in found.words[1:])):
            why, part = FED, shown
            break
        if found.untold:
            why = MOVED if found.from_file and moved and found.untold in (NO_FOLDER,) else found.untold
            part = shown
            break
        if found.absent and found.absent.lower() in text.lower():
            why, part = NO_PACKAGE.format(name=found.absent), shown  # the line makes the file it runs a script from
            break
        fed_from = _catted(found.words)
        if found.words and program(found.words[0]) in _MOVERS:
            moved = True
        for line in found.lines:
            if depth + 1 > MAX_DEPTH:
                why, part = TOO_DEEP, shown
                break
            inner = _untold(line, None if moved else here, files, depth + 1)
            reads += inner.reads
            written += inner.written
            opened += [(path, shown, number) for path, _, number in inner.opened]
            if inner.why:
                why, part = inner.why, shown
                break
        if why:
            break
    seen = _Seen(why, part, reads, tuple(written), tuple(opened))
    budget.seen[key] = seen
    return seen


def _catted(words: list[str]) -> list[str] | None:
    """The one file `cat file`, `type file` or `Get-Content file` shows, which the next command of a pipe is fed."""
    if not words or program(words[0]) not in ("cat", "type", "get-content", "gc"):
        return None
    given = [word for word in words[1:] if not word.startswith("-")]
    return given if len(given) == 1 and not re.search(r"[$%`*?\[{]", given[0]) else None
