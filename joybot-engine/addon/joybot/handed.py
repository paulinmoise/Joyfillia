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
import shlex
import stat
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field, replace

from . import bash_reading, program_words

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
ESCAPED = "a separator or a quote in it is written with a backslash (\\; or \\\"), which Joyfillia's readers split apart"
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
A_MODULE = "it runs the module {name} of Python, whose text Joyfillia does not read"
_MODULE = re.compile(r"^[A-Za-z_][\w.]*$")
NOT_LITERAL = "it runs {program} on something other than a text or a file Joyfillia has read"
OUTSIDE = "it runs a file that is not inside the folder the work runs in: {name}"
PM_FORM = "it runs {program} in a way Joyfillia does not know to run only the project's scripts it reads"


# ── the words of a command line ──────────────────────────────────────────────

SEPARATORS = ";\n|&()`"


FED_TEXT = "<<<"
"""The word a here-string or a here-document becomes, the text it feeds as the next word. `<<<'` when the text is
taken as written (a here-document whose end word is quoted); `<<<` when the shell puts its variables in place."""
_HEREDOC = re.compile(r"^\d*<<(-?)(.*)$")
_COMMENT_AFTER = " \t\r\n;|&()"


def _lex(text: str, top: bool = False) -> tuple[list[tuple[str, list[str]]], frozenset[str]]:
    """The command line as its commands, and what was noted on the way: `comment-quote` when a `#` comment holds a
    quote, which another reader takes for the start of a quoted word that hides the next line. A here-document is
    read as the words `<<<` (or `<<<'`) and its text, as a here-string is (`FED_TEXT`)."""
    found: list[tuple[str, list[str]]] = []
    words: list[str] = []
    word: list[str] = []
    quote, started, pending, before = "", False, "", ""
    first_quote: int | None = None  # where in the word its first quote opened
    dollar: int | None = None  # where in the word a `$` stands outside quotes; `ansi`: where a `$'…'` opened
    ansi: int | None = None
    signs: list[int] = []  # where in the word a `<`, a `>` or a `>|` stands outside quotes; `unsure`: escaped, or in a comment
    unsure: list[int] = []
    comment = False
    body, body_to = "", 0  # the end word of a here-document stuck to its program (`cat<<EOF`), and where its text ends
    notes: set[str] = set()
    heredocs: list[tuple[list[str], int, str, bool, bool, bool]] = []  # words, at, end word, as written, tabs, apart
    waiting: tuple[list[str], int, bool] | None = None  # `<<` stood alone: its end word comes next

    def end_word() -> None:
        nonlocal started, pending, before, first_quote, waiting, dollar, body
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
            place = "" if not comment else program_words.OURS if top else program_words.COMMENT
            words.append(program_words.Word(spelled, signs, unsure, program_words.TEXT if i < body_to else place))
            if "<<" in spelled and i >= body_to and not comment and "((" not in text:  # not `$((a<<b))`
                body = next((one.rest.lstrip("-") for one in program_words.arrows(words[-1])[2] if one.sign == "<<" and one.sure), body)
        word.clear()
        signs.clear()
        unsure.clear()
        started, first_quote, dollar = False, None, None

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
            spelled = [program_words.Word(FED_TEXT + ("'" if as_written else ""), (0, 1, 2)), program_words.Word("\n".join(lines))]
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
            elif ch == "\\" and ansi is not None and i + 1 < len(text):
                word += [ch, text[i + 1]]
                i += 1
            elif ch == quote:
                quote = ""
                if ansi is not None:  # `$'…'` as bash decodes it, so every rule names a program as bash does
                    decoded = bash_reading.ansi_c("".join(word[ansi:]))
                    word[ansi:] = list(decoded) if decoded is not None else ["$", *word[ansi:]]
                    ansi = None
            else:
                word.append(ch)
        elif comment and ch in "'\"":
            notes.add("comment-quote")  # taken as written here; another reader may open a quote
            word.append(ch)
            started = True
        elif ch in "'\"":
            quote, started = ch, True
            if dollar is not None and dollar == len(word) - 1:  # `$'…'` and `$"…"` (review 344, point 4)
                word.pop()
                ansi = len(word) if ch == "'" else None
            if first_quote is None:
                first_quote = len(word)
        elif ch in "\\`" and text[i + 1: i + 3] == "\r\n":
            i += 2  # a line continued, the shell's way or PowerShell's
        elif ch in "\\`" and text[i + 1: i + 2] == "\n":
            i += 1
        elif ch in " \t\r":
            end_word()
        elif ch == "&" and started and (text[i - 1] in "<>" or text[i + 1: i + 2] == ">"):
            word.append(ch)  # `2>&1`, `>&2`: a copy of a stream, part of its word, not a separator
        elif ch == "|" and word[-1:] == [">"] and signs[-1:] == [len(word) - 1] != unsure[-1:]:
            signs.append(len(word))  # `>|f`: one arrow, where the `>` is no letter (`\>|`)
            word.append(ch)
        elif ch == "&" and not started and text[i + 1: i + 2] == ">":
            word.append(ch)  # `&>file`: both streams to a file
            started = True
        elif ch in SEPARATORS:
            end_command()
            pending += ch
            if ch == "\n":
                comment = False
                ends = re.compile(rf"^\t*{re.escape(body)}\r?$", re.MULTILINE).search(text, i + 1) if body else None
                body, body_to = "", ends.end() if ends else body_to
                if heredocs:
                    i = bodies(i + 1)
                    continue
        else:
            if ch == "\\" and not comment and text[i + 1: i + 2] in (*SEPARATORS, "'", '"'):
                notes.add("escaped")  # `\;`, `\"`: the shell takes it as a letter; the hold's reader splits there
            if ch == "#" and not started and (i == 0 or text[i - 1] in _COMMENT_AFTER):
                comment = True  # read on as words: cmd takes `#` as a letter and runs what follows a `&`
                top = top and text[max(i - 2, 0): max(i - 1, 0)] != "\\"  # `\ #`: a word of bash's that begins with a space
            dollar = len(word) if ch == "$" and not comment else dollar
            if ch in "<>":
                signs.append(len(word))
                unsure += [len(word)] if comment or text[max(i - 1, 0)] in "\\^`" else []
            word.append(ch)
            started = True
        i += 1
    end_command()
    return found, frozenset(notes)


def pieces(text: str, top: bool = False) -> list[tuple[str, list[str]]]:
    """The command line as its commands, each with the separators before it (`|`, `&&`, `;`...) and its words.
    Quotes are honoured; nothing is run. `top`: bash runs this line itself, so its comments are marked; in a line
    handed on a `#` may be a letter (cmd's) or have lost its quotes (`joined`)."""
    return _lex(text, top)[0]


def commands(text: str) -> list[list[str]]:
    """The command line as a list of commands, each a list of words."""
    return [words for _, words in pieces(text)]


def joined(words: list[str]) -> str:
    """Words as one command line again, each with spaces or nothing in it quoted."""
    return " ".join(map(program_words.spelled, words))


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

_NONE: frozenset[str] = frozenset()
RUNNERS: dict[str, tuple[frozenset[str], frozenset[str], int]] = {
    "sudo": (frozenset({"-u", "-g", "-h", "-p", "-C", "-R", "-T", "-U", "--user", "--group", "--host", "--prompt",
                        "--close-from", "--role", "--type", "--other-user", "--command-timeout"}),
             frozenset({"-E", "-H", "-n", "-S", "-k", "-K", "-P", "-A", "-B", "-b", "--preserve-env", "--set-home",
                        "--non-interactive", "--stdin", "--reset-timestamp", "--remove-timestamp", "--preserve-groups",
                        "--askpass", "--bell", "--background"}), 0),
    "env": (frozenset({"-u", "--unset"}), frozenset({"-i", "--ignore-environment", "-0", "--null", "-v", "--debug"}), 0),
    "time": (frozenset({"-f", "--format"}), frozenset({"-p", "--portability", "-v", "--verbose"}), 0),
    "timeout": (frozenset({"-k", "-s", "--kill-after", "--signal"}),
                frozenset({"--foreground", "--preserve-status", "-v", "--verbose"}), 1),
    "nice": (frozenset({"-n", "--adjustment"}), _NONE, 0),
    "ionice": (frozenset({"-c", "-n", "--class", "--classdata"}), frozenset({"-t", "--ignore"}), 0),
    "stdbuf": (frozenset({"-i", "-o", "-e", "--input", "--output", "--error"}), _NONE, 0),
    "xargs": (frozenset({"-I", "-n", "-P", "-L", "-d", "-E", "-s", "-a", "--max-args", "--max-procs", "--replace",
                         "--delimiter", "--arg-file", "--max-lines", "--max-chars", "--eof"}),
              frozenset({"-0", "--null", "-r", "--no-run-if-empty", "-t", "--verbose", "-x", "--exit"}), 0),
    "exec": (frozenset({"-a"}), frozenset({"-c", "-l"}), 0),
    "conhost": (frozenset({"--width", "--height", "--signal", "--server", "--feature"}), frozenset({"--headless"}), 0),
    "wsl": (frozenset({"-d", "--distribution", "-u", "--user", "--shell-type"}), _NONE, 0),
    "flock": (frozenset({"-w", "--wait", "--timeout", "-E", "--conflict-exit-code"}),
              frozenset({"-s", "-x", "-e", "-n", "-u", "-o", "-F", "--shared", "--exclusive", "--nonblock", "--nb",
                         "--unlock", "--close", "--no-fork", "--verbose"}), 1),
    "command": (_NONE, frozenset({"-p", "-v", "-V"}), 0), "setsid": (_NONE, frozenset({"-f", "-w", "-c", "--fork",
                                                                                     "--wait", "--ctty"}), 0),
    "nohup": (_NONE, _NONE, 0), "call": (_NONE, _NONE, 0), "winpty": (_NONE, _NONE, 0), "builtin": (_NONE, _NONE, 0),
    "busybox": (_NONE, _NONE, 0), "!": (_NONE, _NONE, 0),
}
"""Programs that only run another program: their switches that take a value, their switches proved to change
nothing of what runs or where, and how many words of their own stand before the program they run. Any other switch
asks (review 199, round 2): `sudo -H` is not `-h host`, `env -C`, `sudo --chdir` and `wsl --cd` move the folder,
`time -o` writes a file."""
_RUNNER_MOVES = {"env": frozenset({"-C", "--chdir"}), "sudo": frozenset({"-D", "--chdir"}),
                 "time": frozenset({"-o", "--output"}), "wsl": frozenset({"--cd"})}
"""Switches that take a value and change where or what runs (the folder, a file written): they ask, and the command
after their value is still read."""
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
    unknown: str = ""        # a program in front given a switch not proved to change nothing: the command asks


_MOST_RUNNERS = MAX_DEPTH * 8
"""The most programs looked through in front of one command (`sudo env nohup …`). More: it cannot be read."""
TOO_MANY = "more programs stand in front of what it runs than Joyfillia reads"
WRAPPED = "it runs the command through {program} with a switch Joyfillia does not know to change nothing"


def _runner_switch(word: str, values: frozenset[str], plain: frozenset[str]) -> int | None:
    """How many words a runner's switch takes up (1, or 2 with its value), when it is one proved to change nothing
    (`RUNNERS`); None for any other. `--user=x`, `-uroot` and `-Hn` are read; the case is kept (`-H` is not `-h`)."""
    if word in plain:
        return 1
    if word in values:
        return 2
    if word.startswith("--"):
        return 1 if "=" in word and word.split("=", 1)[0] in values else None
    for at, letter in enumerate(word[1:], start=1):
        short = "-" + letter
        if short in values:
            return 1 if at + 1 < len(word) else 2
        if short not in plain:
            return None
    return 1


def _found_runs(rest: list[str]) -> list[str] | None:
    """What `find … -exec a \\; -exec b \\;` runs: one program, or a line of each when it runs several."""
    runs = [index for index, word in enumerate(rest) if word in _FIND_RUNS]
    if not runs:
        return None
    parts = []
    for start, end in zip(runs, [*runs[1:], len(rest)]):
        part = rest[start + 1: end]
        while part and part[-1] in (";", "\\;", "+", "';'"):
            part = part[:-1]
        parts.append(part)
    return parts[0] if len(parts) == 1 else ["sh", "-c", "\n".join(joined(part) for part in parts if part)]


def _through(words: list[str]) -> _Through:
    """The words from the program on, past `NAME=value`, `sudo`, `timeout 30`, `wsl`, `Start-Process`, an `npx`."""
    rest, proxied, fed, assigned, unknown = list(words), False, False, [], ""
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
            found = _found_runs(rest)
            if found is None:
                break
            rest = found
            continue
        if name == "env" and any(word in ("-S", "--split-string") or word.startswith("--split-string=") for word in rest):
            break  # `env -S "bash -c" …` hands a line on (`_env_line`)
        if name not in RUNNERS:
            break
        fed = fed or name == "xargs"
        value_flags, plain_flags, own_words = RUNNERS[name]
        rest = rest[1:]
        while rest and rest[0].startswith("-"):
            if rest[0] == "-" and name == "env":
                rest = rest[1:]  # `env -` is `env -i`
                continue
            if rest[0] == "--" and name in ("env", "wsl", "sudo", "nohup", "time", "exec", "flock", "timeout"):
                rest = rest[1:]
                break
            if name == "wsl" and rest[0].lower() in ("-e", "--exec"):
                rest = rest[1:]
                break
            if rest[0] == "-":
                break
            taken = _runner_switch(rest[0], value_flags, plain_flags)
            if taken is None:
                # Not proved to change nothing: the line asks (`unknown`), and the words are still looked through as
                # well as they can be, so the readers of deletes, places and sends see the command it runs.
                unknown = unknown or name
                taken = 2 if rest[0] in _RUNNER_MOVES.get(name, ()) else 1
            rest = rest[taken:]
        rest = rest[own_words:]
        if name == "flock" and rest[:1] and rest[0] in ("-c", "--command"):
            return _Through(["sh", "-c", rest[1] if len(rest) > 1 else ""], proxied, fed, tuple(assigned),
                            unknown=unknown)
    else:
        return _Through([], proxied, fed, tuple(assigned), exhausted=True)
    if rest and program(rest[0]) in _PACKAGE_RUNNERS:
        rest = rest[1:]
        while rest and rest[0].startswith("-"):
            flag, eq, value = rest[0].partition("=")
            if flag in ("-c", "--call"):  # `npx -c 'line'` runs the line in a shell
                line = value if eq else (rest[1] if len(rest) > 1 else "")
                return _Through(["sh", "-c", line], proxied, fed, tuple(assigned), unknown=unknown)
            rest = rest[2:] if flag in ("-p", "--package") and not eq else rest[1:]
    return _Through(rest, proxied, fed, tuple(assigned), unknown=unknown)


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
    only_runs: bool = False        # it does nothing but run the lines it hands on (`lines`), each judged in its turn
    defined: tuple[str, ...] = ()  # of `lines`, those it only defines, to run later (`git config alias.co …`)
    hidden: bool = False           # an arrow stands among its words: `lines` holds it once more, freed of it
    same: str = ""                 # that one of `lines`, where nothing is left to free in it: this very command

    def level(self, line: str, depth: int) -> int:
        """How deep one of `lines` is, this command standing at `depth`: one deeper, as it is handed on; the command
        itself, written with its arrows last, is handed to nobody and takes no level (brief 409). The one place that
        says so: a reader that counted otherwise would pass over what another takes for read."""
        return depth + (line != self.same)

    def handed_on(self, depth: int) -> list[tuple[str, int]]:
        """Each of `lines` with its level, those past `MAX_DEPTH` left out (`untold` asks for them: `TOO_DEEP`)."""
        return [(line, level) for line in self.lines if (level := self.level(line, depth)) <= MAX_DEPTH]


UNIX_SHELLS = frozenset({"bash", "sh", "zsh", "dash", "ksh", "fish", "ash", "mksh", "csh", "tcsh", "yash"})
SHELLS = UNIX_SHELLS | {"cmd", "powershell", "pwsh"}
_POWERSHELLS = frozenset({"powershell", "pwsh"})
_PYTHONS = re.compile(r"^(?:python(?:\d+(?:\.\d+)*)?w?|py)$")
_NODES = frozenset({"node", "nodejs"})
_CODE_RUNNERS = {"perl": ("-e", "-E"), "ruby": ("-e",), "php": ("-r",), "osascript": ("-e",), "bun": ("-e", "--eval",
                 "-p", "--print"), "deno": ("eval", "-e", "--eval"), "lua": ("-e",), "rscript": ("-e",),
                 "julia": ("-e", "--eval", "-E", "--print"), "tclsh": (), "irb": ()}
"""Interpreters whose one-liners, and whatever text they are fed, are never read: each asks."""
_SCRIPT_ENDINGS = (".sh", ".bash", ".bat", ".cmd", ".ps1")
_MOVERS = frozenset({"cd", "chdir", "pushd", "popd", "set-location", "sl", "push-location", "pop-location"})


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


_CMD_NAME = "cmd"
FOLDER_PROGRAM = "cmd would run {name} from the folder the work is in, in place of the program of that name"
_CMD_INTERNAL = _CMD_OWN - {"xcopy", "robocopy", "attrib"} | frozenset({
    "assoc", "break", "cls", "color", "date", "endlocal", "exit", "for", "ftype", "goto", "if", "path", "pause", "popd",
    "prompt", "rem", "setlocal", "shift", "time", "title", "ver", "verify", "vol"})
"""cmd's internal commands, which it never looks for in a folder: its own commands above without the three programs."""
_PATHEXT = (".com", ".exe", ".bat", ".cmd", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh", ".msc", ".ps1", ".py")


def _cmd_folder_program(line: str, here: str | None) -> str:
    """The first program of a line cmd runs that a file of the working folder answers in its place (cmd looks in that
    folder before its search path: `find.bat` runs for `find`), as written; '' for none. cmd's own commands (`type`,
    `dir`) are not looked for. Where the folder is not known, any program may be one (brief 335)."""
    for words in commands(line):
        name = words[0].strip('"') if words else ""
        if not name or "/" in name or "\\" in name or name.lower() in _CMD_INTERNAL or _named_script(name):
            continue
        if here is None:
            return name
        endings = os.environ.get("PATHEXT", "").lower().split(";") if os.environ.get("PATHEXT") else _PATHEXT
        if any(os.path.isfile(os.path.join(here, name + ending)) for ending in ("", *endings) if ending or "." in name):
            return name
    return ""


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
    lines += [re.sub(r"\^(.)", r"\1", line) for line in lines if "^" in line]  # cmd's own escape (brief 343)
    if not lines:
        return Read(words=[], untold=FED)  # cmd with no /c reads what it is fed or typed
    held = _held(lines[0])
    if held:
        return Read(words=[], untold=held)
    return Read(words=[], lines=tuple(dict.fromkeys(line for line in lines if line)))


def _switch(word: str) -> str:
    """A PowerShell switch's name, given with `-`, `/` or `//` (all run, measured), in small letters."""
    return word.lstrip("-/").split(":", 1)[0].lower()


_PS_PLAIN = ("noprofile", "nologo", "noninteractive", "mta", "sta")
_PS_PROVED_VALUES = ("executionpolicy", "windowstyle", "inputformat", "outputformat")


def _ps_switch_known(flag: str) -> int | None:
    """How many words a PowerShell switch before its command takes up, when it is one proved to change nothing of
    what runs or where: `-NoProfile`, `-ExecutionPolicy Bypass` (by any prefix PowerShell takes). None otherwise:
    `-NoExit` reads what it is typed, `-WorkingDirectory` moves, `-SettingsFile` loads a file (review 199, round 2)."""
    if len(flag) >= 3 and any(name.startswith(flag) for name in _PS_PLAIN):
        return 1
    if flag in ("ep", "ex", "w", "if", "of") or (len(flag) >= 2 and any(name.startswith(flag) for name in _PS_PROVED_VALUES)):
        return 2
    return None


def _powershell(name: str, given: list[str], here: str | None, files: bool) -> Read:
    """PowerShell runs unasked only a command it is given as text (`-Command`, loose words) or one plain `.ps1` file
    inside the folder (`-File`). What it is fed, and any switch not proved to change nothing, asks."""
    index = 0
    while index < len(given):
        word = given[index]
        if word == "-" or word.startswith("<"):
            return Read(words=[], untold=FED)
        if word.startswith(("-", "/")) and len(word) > 1:
            flag = _switch(word)
            if flag in ("e", "ec", "ea") or (len(flag) >= 2 and ("encodedcommand".startswith(flag)
                                                                 or "encodedarguments".startswith(flag))):
                return Read(words=[], untold=ENCODED)
            if flag and ("command".startswith(flag) or flag == "cwa" or "commandwithargs".startswith(flag)):
                rest = given[index + 1:]
                if not rest or rest[0] == "-" or rest[0].startswith("<"):
                    return Read(words=[], untold=FED)
                return _line(" ".join(rest))
            if flag and "file".startswith(flag):
                return _script(given[index + 1] if index + 1 < len(given) else "", here, files, by_shell=True, kind="ps")
            taken = _ps_switch_known(flag)
            if taken is None:
                return Read(words=[], untold=NOT_LITERAL.format(program=name))
            index += taken
            continue
        if word.lower().endswith(".ps1"):
            return _script(word, here, files, by_shell=True, kind="ps")
        # powershell runs loose words as a command; pwsh takes the first as a script file, then fails: read as a command.
        return _line(" ".join(given[index:]))
    return Read(words=[], untold=FED)  # it reads what it is typed


_SH_LETTERS = frozenset("euxvnfliCaBhHmPT")
"""A shell's one-letter switches proved to change nothing of what runs: how it stops, what it prints, the files it
loads that are the Owner's own (`-l`, `-i`). `-s` reads what it is fed; any other asks."""
_SH_LONG = frozenset({"--norc", "--noprofile", "--login", "--posix", "--noediting", "--verbose", "--restricted"})


def _unix_shell(given: list[str], here: str | None, files: bool, name: str = "bash") -> Read:
    """A shell runs unasked only a line it is given as text (`-c`) or one plain script file inside the folder. What
    it is fed (a pipe, `<`, `<<<`, a here-document, `/dev/stdin`, `-s`, nothing) asks (review 199, round 2)."""
    if given in (["--version"], ["--help"]):
        return Read(words=[])  # `bash --version`: it prints and stops (`-v` alone reads what it is fed)
    index = 0
    while index < len(given):
        word = given[index]
        if word.startswith("<") or word == "-":
            return Read(words=[], untold=FED)
        if re.match(r"^-[A-Za-z]*c[A-Za-z]*$", word):
            if not set(word[1:].replace("c", "")) <= _SH_LETTERS:
                return Read(words=[], untold=NOT_LITERAL.format(program=name))
            rest = [one for one in given[index + 1:] if one != "--"]
            while rest and re.match(r"^[-+][A-Za-z]+$", rest[0]) and set(rest[0][1:]) <= _SH_LETTERS:
                rest = rest[1:]
            return _line(rest[0]) if rest else Read(words=[], untold=IN_A_VARIABLE)
        if word in ("--rcfile", "--init-file"):
            # It runs that file first: a script like any other (review 199).
            first = _script(given[index + 1] if index + 1 < len(given) else "", here, files, by_shell=True, kind="sh")
            if first.untold or not files:
                return first
            then = _unix_shell(given[index + 2:], here, files, name)
            return Read(words=[], lines=first.lines + then.lines, untold=then.untold, from_file=then.from_file,
                        reader=then.reader, opened=first.opened + then.opened)
        if re.match(r"^[-+][A-Za-z]*[oO]$", word) and set(word[1:-1]) <= _SH_LETTERS:
            index += 2
            continue
        if word in _SH_LONG or (re.match(r"^[-+][A-Za-z]+$", word) and set(word[1:]) <= _SH_LETTERS):
            index += 1
            continue
        if word.startswith(("-", "+")):
            return Read(words=[], untold=NOT_LITERAL.format(program=name))  # `-s`, `--made-up`: not proved
        if word.startswith(("/dev/", "/proc/")):
            return Read(words=[], untold=FED)  # `bash /dev/stdin`: what it is fed
        return _script(word, here, files, by_shell=True, kind="sh")
    return Read(words=[], untold=FED)  # it reads what it is fed or typed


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


_STARTS_AS_NAMED = (".bat", ".cmd", ".html", ".htm", ".pdf", ".txt", ".md", ".csv", ".png", ".jpg", ".jpeg", ".gif", ".svg")
"""The endings with which `start` opens the very file it is given: for `./setup` cmd looks for `setup.cmd` (review 366)."""


def _start(given: list[str], *, plain: bool = False) -> Read:
    """cmd's `start`: its switches with one or two slashes (`/d place`, `/b`, `/wait`), then a title or the program.
    A quoted title cannot be told from the program once read, so both are read. The plain word with one place and no
    switch, where the line sets no PATH, only opens that place (brief 356; review 366): any other form may write."""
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
    plain = plain and rest == given and len(rest) == 1 and rest[0].lower().endswith(_STARTS_AS_NAMED) and not re.search(
        r"\bpath\s*\+?=", getattr(getattr(_READING, "budget", None), "line", ""), re.IGNORECASE)
    return Read(words=[], lines=tuple(lines), only_runs=plain)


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
_GIT_INCLUDES = re.compile(r"^include(?:if\..+)?\.path$", re.IGNORECASE)
_GIT_FILES = frozenset({"GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM"})
"""Settings handed to git as a file of its own (`include.path` as well): what an alias or a hook in it runs is not
read here (review 221, round 2)."""
_GIT_PAIR = re.compile(r"^GIT_CONFIG_(KEY|VALUE)_(\d+)$", re.IGNORECASE)


def _a_file(path: str) -> bool:
    """Whether a settings file handed to git names one: anything but the null device. Whatever its state now (a file
    made read-only in an earlier call can be made writable again, or already holds what it runs), git reads what is
    in it then, and that is not read here (review 221, round 3)."""
    return not nowhere(path.strip())  # `nul` and `$null` are a file and a name in bash (brief 335)


_GIT_LINE_NAMES = re.compile(r"^(?:\$env:)?(GIT_CONFIG_(?:KEY|VALUE)_\d+|GIT_CONFIG_PARAMETERS|GIT_CONFIG_COUNT"
                             r"|GIT_CONFIG_GLOBAL|GIT_CONFIG_SYSTEM)(?:=(.*))?$", re.IGNORECASE | re.DOTALL)


def git_sets(commands: Iterable[list[str]]) -> tuple[str, ...]:
    """Every setting of git's environment a line makes, anywhere on it, as `NAME=value` (brief 230): before a
    command, by `export`, `env`, `declare`, `set`, PowerShell's `$env:NAME = value`, the names set first and
    exported by name after. Read by every command of the line as if given with it (`read`)."""
    found: list[str] = []
    for words in commands:
        for at, word in enumerate(words):
            named = _GIT_LINE_NAMES.match(word)
            if not named:
                continue
            if named.group(2) is not None:
                found.append(f"{named.group(1)}={named.group(2)}")
            elif words[at + 1:at + 2] == ["="] and at + 2 < len(words):
                found.append(f"{named.group(1)}={words[at + 2]}")
    return tuple(dict.fromkeys(found))


def _git_settings(assigned: tuple[str, ...], here: str | None) -> tuple[list[str], str]:
    """What settings handed to git by its environment run (review 221, rounds 2 and 3): each `GIT_CONFIG_KEY_n`
    with its `GIT_CONFIG_VALUE_n` and each pair of `GIT_CONFIG_PARAMETERS`, read as `git -c` reads it; and why they
    cannot be read, when a settings file or a hook folder is handed that way (`GIT_CONFIG_GLOBAL`, `include.path`,
    `core.hooksPath`), whatever the file's state, the null device apart."""
    keys: dict[str, str] = {}
    values: dict[str, str] = {}
    pairs: list[tuple[str, str]] = []
    for one in assigned:
        name, _, value = one.partition("=")
        if name.upper() in _GIT_FILES and _a_file(value):
            return [], GIT_ELSEWHERE
        if name.upper() == "GIT_CONFIG_PARAMETERS":
            try:
                given = shlex.split(value)
            except ValueError:
                return [], GIT_ELSEWHERE
            pairs += [(key, setting) for key, _, setting in (one.partition("=") for one in given)]
        pair = _GIT_PAIR.match(name)
        if pair:
            (keys if pair.group(1).upper() == "KEY" else values)[pair.group(2)] = value
    pairs += [(key, values.get(number, "")) for number, key in keys.items()]
    lines: list[str] = []
    for key, value in pairs:
        if _GIT_ELSEWHERE.match(key) or (_GIT_INCLUDES.match(key) and _a_file(value)):
            return [], GIT_ELSEWHERE
        line = _git_value_line(key, value) if _GIT_RUNS.match(key) else None
        if line is not None:
            lines.append(line)
    return lines, ""


def _git_value_line(key: str, value: str) -> str | None:
    """The command line a git setting's value runs; None when the value runs none."""
    lowered = key.lower()
    if lowered.startswith("alias."):
        return value[1:] if value.startswith("!") else "git " + value
    if "credential" in lowered and not value.startswith("!"):
        return None
    return value.removeprefix("!")


def _git(given: list[str], here: str | None = None) -> Read:
    lines: list[str] = []
    defined: list[str] = []  # what `git config` writes into git's settings: run later, when it is called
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
            key = named.split("=", 1)[0]
            if _GIT_RUNS.match(key) or _GIT_ELSEWHERE.match(key) or _GIT_INCLUDES.match(key):
                return Read(words=[], untold=IN_A_VARIABLE)
        elif word.lower().startswith("ext::"):
            return Read(words=[], untold=GIT_EXT)
        if setting is not None:
            key, _, value = setting.partition("=")
            if _GIT_ELSEWHERE.match(key) or (_GIT_INCLUDES.match(key) and _a_file(value)):
                return Read(words=[], untold=GIT_ELSEWHERE)
            if _GIT_RUNS.match(key):
                line = _git_value_line(key, value)
                if line is not None:
                    lines.append(line)
        index += 1
    lines += program_words.git_tool_lines(given)  # `git difftool -x …` (brief 343)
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
                    if word.lower().startswith("alias.") and not value.startswith("!"):
                        defined.append(line)  # git's own command, run when the alias is: a `!` line is judged now
                break
    if any(_a_variable(line) for line in lines):
        return Read(words=[], untold=IN_A_VARIABLE)
    return Read(words=[], lines=tuple(lines), defined=tuple(defined))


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
    # A line its shell continues on the next (`\`, PowerShell's backtick, cmd's `^` at its end) is one command.
    mark = {"sh": "\\", "ps": "`", "bat": "^"}[kind]
    text = re.sub(re.escape(mark) + r"\r?\n", " ", text)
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
    if here is not None and not _on_network(path) and os.path.lexists(path) and not _inside(path, here):
        return Read(words=[], untold=OUTSIDE.format(name=word), from_file=True, opened=(path,))
    text = _text_of(path, MOST_READ)
    if text is None:
        if not by_shell and "/" not in word and "\\" not in word and not _on_network(path) and not os.path.lexists(path):
            return Read(words=[])  # cmd looks in the folder first, then on the PATH: a program of the computer
        return Read(words=[], untold=NOT_OPENED.format(name=word), from_file=True, opened=(path,))
    kind = kind or _kind(path)
    if not by_shell and kind == "sh" and text.startswith("#!") and not _SHELL_LINE.match(text):
        return Read(words=[], untold=NOT_A_SHELL.format(name=word), from_file=True, opened=(path,))
    return Read(words=[], lines=(_script_lines(text, path, kind),), opened=(path,))


def _inside(path: str, here: str) -> bool:
    """Whether a file is inside the folder the work runs in, by where both really are (no link leads it out)."""
    try:
        real, bound = os.path.realpath(path), os.path.realpath(here)
    except (OSError, ValueError):
        return False
    return os.path.normcase(real).startswith(os.path.normcase(bound.rstrip("\\/")) + os.sep)


def _program_file(word: str, here: str | None, files: bool, name: str) -> Read:
    """The file an interpreter runs (`python3 main.py`, `node app.js`): it runs unasked only when it is named by a
    plain word, inside the folder, and is a plain file or not there (then it runs nothing). Its text is not read (a
    program the Agent writes and runs is open by design); the file is kept in `opened`, so a line that may write it
    before it runs asks (review 199, round 2)."""
    if not files:
        return Read(words=[])
    if not word or re.search(r"[$%`*?\[{!]", word) or _held(word) or word.startswith("~"):
        return Read(words=[], untold=NOT_OPENED.format(name=word or "(none)"), from_file=True)
    if word.startswith(("/dev/", "/proc/")):
        return Read(words=[], untold=FED)
    path = _whole(word, here)
    if path is None:
        return Read(words=[], untold=NO_FOLDER, from_file=True)
    if _on_network(path):
        return Read(words=[], untold=NOT_OPENED.format(name=word), from_file=True, opened=(path,))
    try:
        seen = os.stat(path)
    except FileNotFoundError:
        return Read(words=[], opened=(path,))  # not there: it runs nothing, unless the line makes it (`opened`)
    except (OSError, ValueError):
        return Read(words=[], untold=NOT_OPENED.format(name=word), from_file=True, opened=(path,))
    if not stat.S_ISREG(seen.st_mode):
        return Read(words=[], untold=NOT_OPENED.format(name=word), from_file=True, opened=(path,))
    if not _inside(path, here or ""):
        return Read(words=[], untold=OUTSIDE.format(name=word), from_file=True, opened=(path,))
    return Read(words=[], opened=(path,))


def of_the_folder(word: str) -> bool:
    """Whether a program word names its program with a path from where the work runs (`./ls`, `bin/cat`): bash runs
    that file, not the program of the computer of the same name, so it is a program of the folder like any other
    (`folder.only_reads`, review 339). A whole path (`/usr/bin/ls`) and one from a name the shell fills in
    (`$HOME/bin/x`, `~/x`) are not read from there."""
    if "/" not in word and "\\" not in word:
        return False
    return not (word.startswith(("/", "\\", "~", "$", "%")) or re.match(r"^[A-Za-z]:", word))


def _named_script(word: str) -> bool:
    """A word that runs a script by its own name: with its folder (`./x.sh`, `.\\x.ps1`), or cmd's `x.bat`."""
    lowered = word.lower()
    return lowered.endswith(_SCRIPT_ENDINGS) and ("/" in word or "\\" in word or lowered.endswith((".bat", ".cmd")))


# ── a project's scripts (`npm run`, `yarn build`, `pnpm install`) ─────────────

_INSTALL = ("preinstall", "install", "postinstall", "prepublish", "preprepare", "prepare", "postprepare")
_PACKING = ("prepack", "prepare", "postpack")
_PM_SCRIPT_COMMANDS = {"test": ("test",), "t": ("test",), "start": ("start",), "stop": ("stop",),
                       "restart": ("restart", "stop", "start")}
"""The commands that are `run` of a script by another name, in all four tools."""
_PM_INSTALLS = frozenset({"install", "i", "ci", "add", "rebuild"})
"""The commands that install, and run the project's install scripts (`_INSTALL`)."""
_PM_QUIET = frozenset({"ls", "list", "outdated", "view", "info", "show", "help", "whoami", "ping", "prefix", "root",
                       "why", "explain", "--version", "-v", "--help", "-h"})
"""The commands proved to run none of the project's scripts and to write nothing."""
_PM_GLOBAL = frozenset({"-s", "--silent", "-q", "--quiet", "--color", "--no-color", "--json", "-d", "--verbose"})
_PM_GLOBAL_VALUES = frozenset({"--loglevel"})
"""The settings before the command proved to change nothing of what runs or where."""
_PM_RUN_PLAIN = frozenset({"--if-present", "--silent", "-s", "--quiet", "-q"})
"""The settings after `run` proved to change nothing of what runs or where."""
_PM_INSTALL_PLAIN = frozenset({"-s", "--silent", "-q", "--quiet", "-y", "--yes", "-D", "--save-dev", "-E",
                               "--save-exact", "-P", "--save-prod", "-O", "--save-optional", "--no-save", "--save",
                               "-S", "--frozen-lockfile", "--immutable", "--prefer-offline", "--offline",
                               "--production", "--prod", "--dev", "--ignore-scripts", "--legacy-peer-deps",
                               "--no-audit", "--no-fund", "--no-progress", "--pure-lockfile", "--prefer-frozen-lockfile",
                               "--no-frozen-lockfile", "--strict-peer-dependencies", "--force", "-f", "-g", "--global"})
"""The settings of an install proved to change nothing of which project's scripts run."""
_PM_LINES = frozenset({"exec", "x", "dlx"})
_PM_SETTING = re.compile(r"(?i)(?<![\w])(?:npm_config_|yarn_|pnpm_|bun_|corepack_)\w*\s*=")
MANY = "it runs the scripts of several projects (a workspace), which Joyfillia does not read"
PM_FLAG = "it gives {program} a setting Joyfillia does not know"
_PM_MANY = frozenset({"--ws", "-ws", "--workspaces", "--workspace", "-w", "-W", "--include-workspace-root", "-r",
                      "--recursive", "--filter", "-F", "--filter-prod", "--workspace-root"})
_PM_MANY_COMMANDS = frozenset({"workspace", "workspaces", "recursive", "multi", "m"})


def _pm_setting(word: str, name: str) -> str:
    """Why a setting not proved asks: a workspace's (`-ws`, `--filter`), or any other."""
    return MANY if word.split("=", 1)[0] in _PM_MANY else PM_FLAG.format(program=name)


@dataclass(frozen=True)
class _Scripts:
    """What a package manager's command runs of a project's scripts."""

    names: tuple[str, ...] = ()       # these scripts, with their pre and post scripts, when the project has them
    by_name: bool = False             # `yarn build`: runs the project's script of that name, which must be there
    extra: tuple[str, ...] = ()       # words handed to the script
    line: str | None = None           # `npm exec cp …`, `npm exec -c '…'`: a command line it runs
    install: bool = False             # an install: it also writes the project's packages and lock file
    untold: str = ""                  # why it cannot be read


def _run_words(words: list[str], name: str) -> tuple[list[str], tuple[str, ...]] | str:
    """The plain words after `run` (or `test`), and the words after `--`; or why not: any setting not proved to
    change nothing asks (`-ws`, `--prefix`, `--message`, `--w`: review 199, round 2)."""
    plain: list[str] = []
    for index, word in enumerate(words):
        if word == "--":
            return plain, tuple(words[index + 1:])
        if word.startswith("-") and word not in _PM_RUN_PLAIN:
            return _pm_setting(word, name)
        if not word.startswith("-"):
            plain.append(word)
    return plain, ()


def _project(words: list[str], assigned: tuple[str, ...]) -> _Scripts | None:
    """The one place that knows how npm, pnpm, yarn and bun run a project's scripts. A command runs unasked only in
    a form proved (review 199, round 2): the tool, settings proved to change nothing, then `run` and one script,
    `test` or `start`, an install, `exec` and a line, a command that runs no script; or, for yarn, pnpm and bun, one
    of the project's scripts by its name. Any other setting, command, workspace word or tool setting asks. None
    when it runs no script."""
    name = program(words[0])
    if any(one.split("=", 1)[0].lower().startswith(("npm_config_", "yarn_", "pnpm_", "bun_", "corepack_"))
           for one in assigned):
        return _Scripts(untold=PM_FLAG.format(program=name))
    index = 1
    while index < len(words) and words[index].startswith("-") and words[index] not in _PM_QUIET:
        word = words[index]
        if word in _PM_GLOBAL:
            index += 1
        elif word in _PM_GLOBAL_VALUES:
            index += 2
        elif word.split("=", 1)[0] in _PM_GLOBAL_VALUES and "=" in word:
            index += 1
        else:
            return _Scripts(untold=_pm_setting(word, name))
    if index >= len(words):
        return _Scripts(names=_INSTALL, install=True) if name == "yarn" else None  # `yarn` alone installs
    command, rest = words[index], words[index + 1:]
    if command in _PM_QUIET:
        return None
    if command == "init" and all(word in ("-y", "--yes") for word in rest):
        return None  # it writes a package.json and runs nothing
    if command == "pkg" and rest[:1] in (["get"], ["set"]):
        return None  # `pkg set scripts.x=…`: the line it sets is judged now (`_npm_pkg_set`)
    if command in ("run", "run-script") or command in _PM_SCRIPT_COMMANDS:
        found = _run_words(rest, name)
        if isinstance(found, str):
            return _Scripts(untold=found)
        plain, after = found
        if command in _PM_SCRIPT_COMMANDS:
            return _Scripts(names=_PM_SCRIPT_COMMANDS[command], extra=(*plain, *after))
        return _Scripts(names=(plain[0],), extra=(*plain[1:], *after)) if plain else None
    if command in _PM_INSTALLS or (name == "yarn" and command == "install"):
        if any(word.startswith("-") and word not in _PM_INSTALL_PLAIN for word in rest):
            return _Scripts(untold=PM_FLAG.format(program=name))
        return _Scripts(names=_INSTALL, install=True)
    if command in _PM_LINES:
        line_words = list(rest)
        if line_words[:1] and line_words[0] in ("-c", "--call"):
            return _Scripts(line=line_words[1] if len(line_words) > 1 else "")
        if line_words[:1] == ["--"]:
            line_words = line_words[1:]
        if any(word.startswith("-") for word in line_words[:1]):
            return _Scripts(untold=PM_FLAG.format(program=name))
        return _Scripts(line=joined(line_words)) if line_words else None
    if command in _PM_MANY_COMMANDS:
        return _Scripts(untold=MANY)
    if name in ("yarn", "pnpm", "bun") and not command.startswith("-"):
        found = _run_words(rest, name)
        if isinstance(found, str):
            return _Scripts(untold=found)
        plain, after = found
        return _Scripts(names=(command,), by_name=True, extra=(*plain, *after))
    return _Scripts(untold=PM_FORM.format(program=name))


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
    runs = not wanted.install  # an install also writes the project's packages: not only its scripts
    if wanted.line is not None:
        found = _line(wanted.line) if wanted.line.strip() else Read(words=[], untold=IN_A_VARIABLE)
        return replace(found, only_runs=True)
    folder = here
    if folder is None:
        return Read(words=[], untold=NO_FOLDER, from_file=True)
    path = os.path.join(folder, "package.json")
    shown = "package.json"
    name = program(words[0])
    if _on_network(path):
        return Read(words=[], untold=NO_PACKAGE.format(name=shown), from_file=True, opened=(path,))
    if not os.path.lexists(path):
        # npm, pnpm and yarn take the nearest package.json above: that one is outside the folder and asks. With none
        # anywhere they run nothing, unless the line makes one (`opened`). `yarn build` with none runs yarn's own
        # command or a program: it asks.
        above = next((place for place in _folders_above(folder) if os.path.lexists(os.path.join(place, "package.json"))),
                     None)
        if above is None:
            if wanted.by_name:
                return Read(words=[], untold=PM_FORM.format(program=name), from_file=True, opened=(path,))
            named_run = wanted.names and wanted.names[0] not in _INSTALL + _PACKING
            return Read(words=[], absent="package.json" if named_run else "", opened=(path,), only_runs=runs)
        return Read(words=[], untold=NO_PACKAGE.format(name=os.path.join(above, "package.json")), from_file=True,
                    opened=(path,))
    # It is read only from inside the folder the work runs in, by where it really is (no link leads it out).
    text = _text_of(path, MOST_PACKAGE)
    table = _scripts_table(text) if text is not None and _inside(path, here or folder) else None
    if table is None:
        return Read(words=[], untold=NO_PACKAGE.format(name=shown), from_file=True, opened=(path,))
    if wanted.by_name and wanted.names[0] not in table:
        # Not one of the project's scripts: yarn and pnpm run their own command or a program of that name.
        return Read(words=[], untold=PM_FORM.format(program=name), from_file=True, opened=(path,))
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
    return Read(words=[], lines=tuple(dict.fromkeys(lines)), opened=(path,), only_runs=runs)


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
_PY_SETTINGS = frozenset({"PYTHONIOENCODING", "PYTHONUTF8", "PYTHONUNBUFFERED", "PYTHONDONTWRITEBYTECODE",
                          "PYTHONWARNINGS", "PYTHONHASHSEED", "PYTHONLEGACYWINDOWSSTDIO"})
"""Settings of Python given with a one-liner that change nothing it loads. Any other `PYTHON…` setting asks."""


def _python_code(code: str, seen: set[str], here: str | None, files: bool) -> Read | None:
    if not plain_python(code):
        return Read(words=[], untold=ONE_LINER.format(program="Python"))
    if files and not seen & {"I", "P"} and _shadowed(code, here):
        return Read(words=[], untold=ONE_LINER.format(program="Python"), from_file=True)
    return None


_ONLY_PRINTS = frozenset({"--version", "-V", "--help", "-h"})
"""Switches that, given alone, make an interpreter print and stop: it runs nothing."""


def _python(given: list[str], here: str | None, files: bool) -> Read | None:
    """Python runs unasked only a `-c` text it reads as plain (`plain_python`), or one plain file inside the folder
    named by a plain word (`_program_file`), after switches proved to change nothing (`_PY_LETTERS`). Anything else
    asks (review 199, round 2): what it is fed by any name, `-`, `-m`, `-i`, an unknown switch."""
    seen: set[str] = set()
    index = 0
    if given and all(word in _ONLY_PRINTS for word in given):
        return None
    while index < len(given):
        word = given[index]
        if word == "-" or word.startswith("<"):
            return Read(words=[], untold=FED)
        if word.startswith("--"):
            return Read(words=[], untold=NOT_LITERAL.format(program="Python"))
        if word.startswith("-") and len(word) > 1:
            letters, at = word[1:], 0
            while at < len(letters):
                letter = letters[at]
                if letter == "c":
                    code = letters[at + 1:] or (given[index + 1] if index + 1 < len(given) else "")
                    return _python_code(code, seen, here, files)
                if letter in "WX":
                    index += 0 if at + 1 < len(letters) else 1
                    break
                if letter == "m" and at + 1 == len(letters) and index + 1 < len(given) and _MODULE.match(given[index + 1]):
                    # A module is a file of Python's that Joyfillia does not open: it asks, and the line is read.
                    return Read(words=[], untold=A_MODULE.format(name=given[index + 1]), from_file=True)
                if letter not in _PY_LETTERS:  # `-i`, `-R`, `-m` with no plain module: not proved
                    return Read(words=[], untold=NOT_LITERAL.format(program="Python"))
                seen.add(letter)
                at += 1
            index += 1
            continue
        return _program_file(word, here, files, "Python")  # what it is fed after the file is the program's data
    return Read(words=[], untold=FED)  # no program: it reads what it is fed or typed


def _plain_program(name: str, given: list[str], here: str | None, files: bool, *, before: tuple[str, ...] = ()) -> Read:
    """An interpreter given one program file and nothing before it but `before` (`deno run`): the file, by
    `_program_file`. Any switch before the file, and anything it is fed, asks."""
    rest = list(given)
    while rest and rest[0] in before:
        rest = rest[1:]
    if not rest or rest[0].startswith("<"):
        return Read(words=[], untold=FED)
    if rest[0].startswith("-"):
        return Read(words=[], untold=NOT_LITERAL.format(program=name))
    return _program_file(rest[0], here, files, name)


def _node(words: list[str], here: str | None, files: bool) -> Read | None:
    """node runs unasked only the whole command `node -e|-p FORM` (`NODE_FORMS`), or one plain file inside the folder
    (`node app.js`). Any switch (`-r ./x.js` runs a file first, `--test` runs what it finds), and anything it is fed,
    asks."""
    given = words[1:]
    if given and all(word in (*_ONLY_PRINTS, "-v") for word in given):
        return None  # node's `-v` is its version
    if len(given) == 2 and given[0] in ("--check", "-c") and not given[1].startswith(("-", "<")):
        return None  # `node --check a.js`: it reads the file's syntax and runs nothing
    for index, word in enumerate(given):
        flag, eq, attached = word.partition("=")
        if flag in ("-e", "--eval", "-p", "--print", "-pe", "-ep"):
            code = attached if eq else (given[index + 1] if index + 1 < len(given) else "")
            printed = flag in ("-p", "--print", "-pe", "-ep")
            whole = len(given) == (1 if eq else 2) and index == 0
            if whole and (any(form.match(code) for form in NODE_FORMS) or (printed and NODE_PRINTED.match(code))):
                return None
            return Read(words=[], untold=ONE_LINER.format(program="node"))
    return _plain_program("node", given, here, files)


def _sql_or_make(name: str, given: list[str], here: str | None, files: bool) -> Read | None:
    """sqlite3 given SQL is a one-liner (`program_words.sqlite_runs`); make runs the recipes of its Makefile, which
    must be one it can open where the folder is known (brief 343). A Makefile the line itself writes first asks
    (`bash_made`): only that one, not one a program may write (review 344, point 5)."""
    if name.startswith("sqlite"):
        if program_words.sqlite_runs(given):
            return Read(words=[], untold=ONE_LINER.format(program=name))
        return Read(words=[], untold=FED) if program_words.sqlite_fed(given) else None
    if here is None:
        return None
    read = [_program_file(one, here, files, name) for one in program_words.makefiles(given)]
    return next((replace(one, opened=()) for one in read if one.untold), None)


def _code_runner(name: str, given: list[str], here: str | None, files: bool) -> Read | None:
    """perl, ruby, php and the rest: a one-liner is never read; one plain file inside the folder runs unasked."""
    flags = _CODE_RUNNERS[name]
    if given and all(word in _ONLY_PRINTS or (word == "-v" and name in ("perl", "php", "ruby")) for word in given):
        return None  # perl, php and ruby print their version for `-v` alone and stop
    for word in given:
        if word in flags or (name == "perl" and re.match(r"^-[A-Za-z]*[eE]$", word)):
            return Read(words=[], untold=ONE_LINER.format(program=name))
        if name == "deno" and word == "eval":
            return Read(words=[], untold=ONE_LINER.format(program=name))
    return _plain_program(name, given, here, files, before=("run",) if name == "deno" else ())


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


def read(words: list[str], here: str | None = None, *, files: bool = True, line: tuple[str, ...] = ()) -> Read:
    """One command, read: the program it runs, past what only runs it, and the command lines it hands on (`lines`),
    or why they cannot be read (`untold`). `here`: the folder the command runs in, where a script or a
    `package.json` is read from. `files=False` reads no file. `line`: git's settings its line makes (`git_sets`)."""
    _spend(0)
    through = _through(words)
    rest = through.words
    common = {"words": rest, "proxied": through.proxied, "fed": through.fed}
    if through.exhausted:
        return Read(**common, untold=TOO_MANY)
    if through.unknown:
        return Read(**common, untold=WRAPPED.format(program=through.unknown))
    if rest and _program_held(rest):
        return Read(**common, untold=MADE if rest[0] == "$" or rest[0].startswith(("$(", "`")) else IN_A_VARIABLE)
    found = _handed(rest, here, files, through.assigned)
    extra = _assigned_lines(through.assigned)
    exported = tuple(rest[1:]) if rest and program(rest[0]) in ("export", "declare", "typeset") else ()
    settings, why = _git_settings(through.assigned + exported + line, here)
    if why:
        return Read(**common, untold=why)
    extra += settings
    if rest and (set_line := _set_line(rest)) is not None:
        extra.append(set_line)
    extra += _npm_pkg_set(rest) if rest else []
    if any(_a_variable(line) for line in extra):
        return Read(**common, untold=IN_A_VARIABLE)
    made = [line for word in words for line in _substitutions(word)]
    made += program_words.socat_runs(rest[1:]) if rest and program(rest[0]) == "socat" else []  # a file of the folder too
    whole = words if rest and isinstance(words[0], program_words.Word) else rest
    if rest and not (program_words.not_run(rest[0]) or rest[0].startswith("{") or program(rest[0]) in _GROUPS) and (
            freed := program_words.arrows_behind(whole)) != whole:
        # An arrow in front of a word or stuck to one (`>o rm f`, `git 2>&1 push`) hides which program runs, or its verb.
        # The line is read both ways, as written and with its arrows at its end, so a rule judges the stricter of the two
        # (briefs 357 and 409). A group's word hands its line on, which is freed there.
        ahead = words[:len(words) - len(rest)] if words[len(words) - len(rest):] == rest else through.assigned
        made.append(program_words.rewritten([*(ahead if whole is rest else ()), *freed]))
        common["hidden"] = True
        if whole is words and all(program_words.arrows_behind(one) == one for one in commands(made[-1])):
            common["same"] = made[-1]  # so a reading that takes no level ends after one
    if (found is None or not found.untold) and rest and _settings_run(rest, through.assigned):
        names = " ".join(one.split("=", 1)[0] for one in through.assigned)
        found = Read(words=[], untold=NOT_OPENED.format(name=names), from_file=True)
    if found is None or not found.untold:
        held = next((why for line in made if (why := _held(line))), "")
        if held:
            return Read(**common, lines=found.lines if found else (), untold=MADE, opened=found.opened if found else ())
    if found is None:
        return Read(**common, lines=tuple(extra + made))
    return Read(**common, lines=tuple(extra + made) + found.lines, untold=found.untold, from_file=found.from_file,
                reader=found.reader, absent=found.absent, opened=found.opened, only_runs=found.only_runs,
                defined=found.defined)


def _program_held(words: list[str]) -> bool:
    """Whether the program's own name is a variable or is made when it runs (`$C …`, `$BASH -c`, `${X}`, `%X%`), so
    which program runs cannot be told (review 199, round 2). `$HOME/bin/tool` names `tool`; PowerShell's `$x = …`
    sets a variable."""
    if len(words) > 1 and words[1] in ("=", "+=", "-=", "++", "--"):
        return False
    if _PS_SET.match(words[0]) and "=" in words[0]:
        return False
    return bool(re.search(r"[$`]|%\S|![A-Za-z_]", program(words[0])))  # `%` alone is PowerShell's ForEach-Object


def _settings_run(words: list[str], assigned: tuple[str, ...]) -> bool:
    """Settings given with a program that make it load a file of their own first: `PYTHONPATH` for Python,
    `BASH_ENV` and `ENV` for a shell (review 199). That file is not read here."""
    names = {one.split("=", 1)[0].upper() for one in assigned}
    name = program(words[0])
    if _PYTHONS.match(name):
        return any(one.startswith("PYTHON") and one not in _PY_SETTINGS for one in names)
    return name in SHELLS and bool(names & {"BASH_ENV", "ENV", "ZDOTDIR"})


_GROUPS = frozenset({"do", "then", "else", "elif", "if", "while", "until"})
_ONLY_RUNS = SHELLS | _GROUPS | {"eval", ".", "source", "invoke-expression", "iex", "invoke-command", "icm"}
"""Programs that do nothing but run the lines they are handed, each judged in its turn."""


def _handed(words: list[str], here: str | None, files: bool, assigned: tuple[str, ...] = ()) -> Read | None:
    found = _handed_on(words, here, files, assigned)
    if found is not None and words and (program(words[0]) in _ONLY_RUNS or words[0].startswith("{") or _named_script(words[0])):
        return replace(found, only_runs=True)
    return found


def _handed_on(words: list[str], here: str | None, files: bool, assigned: tuple[str, ...] = ()) -> Read | None:
    if not words:
        return None
    first = words[0]
    name = program(first)
    given = words[1:]
    if first.startswith("{"):
        return _run_block(joined(words))  # PowerShell's `& { … }`: the block is run
    if name == _CMD_NAME:
        return _cmd(given)
    if name in _POWERSHELLS:
        return _powershell(name, given, here, files)
    if name in SHELLS:
        found = _unix_shell(given, here, files, name)
        if name == "fish" and any(">|" in line for line in found.lines):
            return Read(words=[], untold=NOT_LITERAL.format(program=name))  # there `>|` is a pipe (review 410)
        return found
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
        return _start(given, plain=first.lower() in ("start", "@start"))  # not a file `./start`, `start.exe`
    if name == "forfiles":
        return _forfiles(given)
    if name == "for" and any(word.lower() in ("/f", "//f") for word in given[:3]):
        return Read(words=[], untold=CMD_LOOP)  # cmd's `for /f` runs the command in its brackets and builds the next
    if name == "if":
        return _if(given)
    if name in ("do", "then", "else", "elif", "while", "until"):
        return _line(joined(given)) if given else None  # `while cp …` runs its condition as a command
    if name == "corepack":
        return Read(words=[], untold=PM_FORM.format(program=name))  # it runs a package manager it fetches
    if name == "schtasks":
        return _schtasks(given)
    if name == "wmic":
        return _wmic(given)
    if name == "runas":
        return _runas(given)
    if name == "env":
        return _env_line(given)
    if name == "git":
        return _git(given, here)
    if _PYTHONS.match(name):
        return _python(given, here, files)
    if name in _NODES:
        return _node(words, here, files)
    if name in _CODE_RUNNERS and name != "bun":
        return _code_runner(name, given, here, files)
    if name in ("sqlite3", "sqlite", "make", "gmake", "mingw32-make"):
        return _sql_or_make(name, given, here, files)
    if name == "bun" and given[:1] and given[0] in _CODE_RUNNERS["bun"]:
        return Read(words=[], untold=ONE_LINER.format(program=name))
    if name in ("npm", "pnpm", "yarn", "bun"):
        return _package(words, here, files, assigned)
    if name.startswith("[scriptblock]") or "invokecommand" in first.lower() or "invokescript" in first.lower():
        return Read(words=[], untold=IN_A_VARIABLE)
    if _named_script(first):
        return _script(first, here, files, by_shell=False)
    if of_the_folder(first) and here is not None:  # where the work stands cannot be told: as before (review 339)
        return _program_file(first, here, files, name)  # a line that writes it before it runs it asks
    return None


# ── what the shell puts in place of a variable ───────────────────────────────

Known = dict[tuple[str, str], tuple[str, ...]]
"""The variables of one line as far as they are certain: ("$", NAME) set by bash's `NAME=v` (its case kept), ("ps",
name) by PowerShell's `$name = v`, ("env", name) by `$env:name = v`, each with its one value once its set has run;
("touched", name) for every name the line sets or changes in a way that is not certain (`settled`)."""

_USE = re.compile(r"\$\{([A-Za-z_]\w*)\}|\$env:([A-Za-z_]\w*)|\$([A-Za-z_]\w*)|%([A-Za-z_]\w*)%"
                  r"|\$(?=[({\d@*#?!$-])|%(?=[\d~*])|![A-Za-z_]\w*!|%%?[A-Za-z](?![\w%])", re.IGNORECASE)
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
    # A part of a path or of a value (`out=site/out`, `X=out`, `out.txt`) sets nothing: only a word of its own does.
    for found in re.finditer(rf"(?<![\w/\\.=:@+,-]){re.escape(name)}(?![\w/\\.])", text, re.IGNORECASE if any_case else 0):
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

_WRITES_NOTHING = frozenset({
    "echo", "printf", "cat", "ls", "dir", "pwd", "cd", "chdir", "pushd", "popd", "head", "tail", "wc", "grep", "egrep",
    "fgrep", "rg", "which", "where", "type", "test", "[", "true", "false", ":", "date", "whoami", "hostname", "uname",
    "sleep", "stat", "file", "du", "df", "id", "ps", "basename", "dirname", "realpath", "readlink", "nproc", "tree",
    "printenv", "export", "set", "exit", "return", "break", "continue", "shift", "wait", "cls", "clear", "findstr",
    "more", "diff", "cmp", "comm", "cut", "tr", "nl", "od", "xxd", "md5sum", "sha1sum", "sha256sum", "seq", "column",
    "fold", "rev", "tac", "yes", "get-childitem", "gci", "get-content", "gc", "get-location", "gl", "test-path",
    "select-string", "sls", "write-output", "write-host", "get-date", "get-process", "get-command", "gcm",
    "get-item", "gi", "resolve-path", "measure-object", "select-object", "where-object", "sort-object",
    "format-table", "format-list", "out-host", "out-string", "@echo", "rem"})
"""Commands proved to write no file of their own (what they redirect to is read apart): before a script or a
`package.json` runs, they leave it as it is (review 199, round 2: a list of what writes nothing, not of writers)."""
def _fed_writer(name: str) -> bool:
    """Whether `xargs` feeds words to a program that may write with them. A delete is left to the reader of deletes,
    which asks for one it cannot name, on its own card (`actions.deleted`)."""
    from . import actions  # actions reads commands with this module: asked when used, not when loaded

    return name not in _WRITES_NOTHING and name not in actions.DELETE_WORDS


WRITES_ITS_WORDS = frozenset({
    "cp", "mv", "copy", "move", "tee", "touch", "mkdir", "md", "rm", "del", "erase", "rmdir", "rd", "ln", "rename",
    "ren", "copy-item", "cpi", "move-item", "mi", "new-item", "ni", "remove-item", "ri", "set-content",
    "add-content", "ac", "out-file", "rename-item", "rni", "truncate", "unlink"})
"""Commands proved to write only the places they are given as words (a switch's value included: `cp -t. x`)."""
_GIT_READS = frozenset({"status", "log", "diff", "show", "rev-parse", "blame", "describe", "ls-files", "shortlog"})
EVERYTHING = "*"
"""A command not proved: it may write any file (`_touched_file`)."""


def _redirected(raw: list[str]) -> list[str]:
    """The places a command's output is sent to (`>`, `>>`, `>|`, `&>`, `2>`), not a copy of another stream (`>&2`)."""
    found: list[str] = []
    for index, word in enumerate(raw):
        if ">" in word:
            target = word.rsplit(">", 1)[1].lstrip("|")
            target = target or (raw[index + 1] if index + 1 < len(raw) else "")
            if target and not target.startswith("&") and not re.match(r"^-?\d*$", target):
                found.append(target)
    return found


def _written(found: Read, raw: list[str]) -> list[str]:
    """The places one command may write before a file it does not run itself is run: what it redirects to, and,
    unless it is proved to write nothing (`_WRITES_NOTHING`), every word it is given (`WRITES_ITS_WORDS`) or
    anything (`EVERYTHING`). A command that only runs the lines it hands on is judged by those lines."""
    targets = _redirected(raw)
    words = found.words
    if not words or found.only_runs:
        return targets
    name = program(words[0])
    if name in _WRITES_NOTHING or (_PS_SET.match(words[0]) and ("=" in words[0] or words[1:2] == ["="])):
        return targets  # PowerShell's `$x = v` sets a variable
    if name == "git" and any(word in _GIT_READS for word in words[1:3]) and not any(
            word.startswith(("--output", "-o")) for word in words):
        return targets
    if name in WRITES_ITS_WORDS:
        for word in words[1:]:
            targets.append(word)
            if word.startswith("--") and "=" in word:
                targets.append(word.split("=", 1)[1])
            elif word.startswith("-") and len(word) > 2:
                targets += [word[2:], word.split(":", 1)[-1]]
        return targets
    return [*targets, EVERYTHING]


def _touched_file(word: str, here: str | None, path: str) -> bool:
    """Whether a word a command may write may be the file at `path`, or a folder it is in: it names it (with or
    without the shell's backslashes: `ok.s\\h`), a folder around it, or cannot be told (`EVERYTHING`, a variable, a
    pattern, `~+`, no folder known)."""
    if word == EVERYTHING or re.search(r"[$%`*?\[{!]", word) or (word.startswith("~") and not re.match(r"^~([/\\]|$)", word)):
        return True
    ran = os.path.normcase(path)
    for spelling in dict.fromkeys((word, re.sub(r"\\(.)", r"\1", word))):
        whole = _whole(spelling, here)
        if whole is None:
            return True
        written = os.path.normcase(whole).rstrip("\\/")
        if ran == written or ran.startswith(written + os.sep):
            return True
    return False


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


# ── a line as bash reads it (brief 335) ──────────────────────────────────────


SHORT_LINE = 1024
"""A line this long or shorter is kept read (`as_bash`); a longer one only while it is one of the last few."""
_read_short = functools.lru_cache(maxsize=256)(bash_reading.reading)
_read_long = functools.lru_cache(maxsize=4)(bash_reading.reading)


def as_bash(text: str) -> bash_reading.Bashed:
    """A command line as the shell that runs it reads it (`bash -c`, Git's bash on Windows): every command's words
    and arrows, nested ones included, or why that cannot be told (`Bashed.why`). The one door to `bash_reading`. A
    rule that asks whether a command writes a place judges this reading beside its own, and asks where it cannot be
    made; the guard asks first (`untold`). Each rule of one call asks it of the same line, so a reading is kept: of
    short lines many, of long ones four, so lines an attacker writes cannot hold the memory (review 339: a 64 KiB
    line's reading is megabytes)."""
    return (_read_short if len(text) <= SHORT_LINE else _read_long)(text)


def nowhere(target: str) -> bool:
    """Whether an arrow pointed at `target` writes no file where the command runs: `/dev/null` only. Measured in
    Git's bash (5.3.9, 15 December 2026): `> nul`, `> NUL` and `> nul:` each make a file, and `$null` is a name like
    any other (`null=AGENTS.md; echo y >$null` wrote AGENTS.md). A copy of a stream (`2>&1`) is no arrow at all."""
    return target == "/dev/null"


def bash_written(text: str) -> tuple[str, ...] | None:
    """The words bash's arrows write to in a line, nested commands' included, `nowhere` left out; None when bash's
    reading of the line cannot be made (`as_bash`)."""
    bashed = as_bash(text)
    if bashed.why:
        return None
    return tuple(target for command in bashed.commands for _arrow, target in command.arrows if not nowhere(target))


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
    line: str = ""  # the whole command line being read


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
    written: tuple[tuple[str, str | None, int, int], ...] = ()  # (word, folder, number, last) each command may change;
    # `last`: of the commands it is not held against, which are itself and, where an arrow hides it, itself read freed
    opened: tuple[tuple[str, str, int, bool], ...] = ()    # (file, the command of the line that runs it, number, whether
    # a `start` runs it, which returns at once: what comes after may reach the file first (brief 356, review 366))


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
    _READING.budget = _Budget(deadline=_now() + MOST_SECONDS, line=text)
    try:
        seen = _untold(text, here, files, depth)
        if seen.why:
            return seen.why, seen.part
        if depth == 0 and (why := as_bash(text).why):
            return why, ""  # the shell that runs the line reads it otherwise than can be told (brief 335)
        # Commands joined by a pipe or `&` run at the same time: each may write before the other runs a file.
        together = any(before.strip() in ("|", "&", "|&") for before, _ in pieces(text))
        for path, part, number, at_once in seen.opened:
            # A file run after the line may have written it asks (review 199, round 2); a command's own writes and
            # what runs after it, in turn, are not held against it.
            if any(not other <= number <= last and (other < number or together or at_once) and _touched_file(word, folder, path)
                   for word, folder, other, last in seen.written):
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
    why, part = (HIDDEN, "") if "comment-quote" in notes else (ESCAPED, "") if "escaped" in notes else ("", "")
    moved = False
    sets = git_sets(words for _before, words in found_pieces)
    for _before, words in ([] if why else found_pieces):
        _spend(1)
        reads += 1
        at = None if moved else here
        found = read(words, at, files=files, line=sets)
        shown = joined(words)
        budget.commands += 1
        number = budget.commands
        at_once = any(program(first) in ("start", "start-process", "saps") for first in (*words[:1], *found.words[:1])
                      ) and "wait" not in {word.lower().lstrip("/-") for word in words[1:]}
        opened += [(path, shown, number, at_once) for path in found.opened]
        if not found.untold and found.fed and found.words and _fed_writer(program(found.words[0])):
            why, part = FED, shown  # `… | xargs cp x`: words it cannot see, given to a program that writes
            break
        if not found.untold and found.words and program(found.words[0]) in ("npm", "pnpm", "yarn", "bun") and (
                _PM_SETTING.search(budget.line)):
            why, part = PM_FLAG.format(program=program(found.words[0])), shown  # `export npm_config_…=…; npm …`
            break
        if found.untold:
            why = MOVED if found.from_file and moved and found.untold in (NO_FOLDER,) else found.untold
            part = shown
            break
        through = _through(words).words
        if files and through and program(through[0]) == _CMD_NAME and (
                name := next((name for line in found.lines if (name := _cmd_folder_program(line, at))), "")):
            why, part = FOLDER_PROGRAM.format(name=name), shown  # `cmd /c find x` beside a find.bat (brief 335)
            break
        if found.absent and found.absent.lower() in text.lower():
            why, part = NO_PACKAGE.format(name=found.absent), shown  # the line makes the file it runs a script from
            break
        if found.words and program(found.words[0]) in _MOVERS:
            moved = True
        for line in found.lines:
            if found.level(line, depth) > MAX_DEPTH:
                why, part = TOO_DEEP, shown
                break
            inner = _untold(line, None if moved else here, files, found.level(line, depth))
            reads += inner.reads
            written += inner.written
            opened += [(path, shown, number, at_once or started) for path, _, number, started in inner.opened]
            if inner.why:
                why, part = inner.why, shown
                break
        last = budget.commands if found.hidden else number
        written += [(word, at, number, last) for word in _written(found, words)]
        if why:
            break
    seen = _Seen(why, part, reads, tuple(written), tuple(opened))
    budget.seen[key] = seen
    return seen


