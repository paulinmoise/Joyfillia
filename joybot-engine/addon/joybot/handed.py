"""What a command hands to another shell or program (brief 184). The one reader of it.

A program that only runs the program after it (`sudo`, `env`, `nohup`, `xargs`, `find -exec`, `wsl`,
`Start-Process`) is looked through (`read`). A program handed a command line of its own (`cmd /c`,
`powershell -Command`, `bash -c`, `Invoke-Expression`, git's aliases, a shell script, an `npm run` script)
gives that line back, and every rule reads it as it reads any command, to `MAX_DEPTH`. What cannot be read
(an encoded command, a line in a variable, a shell fed its commands, a one-liner, a script that cannot be
opened, a nesting past the cap) is said once, with the reason (`untold`), and asks: a rule never passes it
unread. Each spelling here was run on Windows from Git's bash and from PowerShell (brief 184's approach).

Standard library only. It reads; it runs nothing. A program the Agent writes and runs (`python build.py`),
and a file changed between this reading and the run, are not covered.
"""

from __future__ import annotations

import ast
import builtins
import functools
import json
import os
import re
import tempfile
from dataclasses import dataclass

MAX_DEPTH = 3
"""How many command lines deep a line handed on is read. Deeper asks (`TOO_DEEP`)."""
MOST_READ = 8 * 1024
"""The longest shell script read, as the longest command (`actions.MOST_READ`). Longer asks."""
MOST_PACKAGE = 1024 * 1024
"""The largest `package.json` read for its scripts. Larger asks."""

ENCODED = "it hands PowerShell a command written in code (an encoded command)"
IN_A_VARIABLE = "the command it hands on is in a variable, or made when it runs"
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


def pieces(text: str) -> list[tuple[str, list[str]]]:
    """The command line as its commands, each with the separators before it (`|`, `&&`, `;`...) and its words.
    Quotes are honoured; nothing is run."""
    found: list[tuple[str, list[str]]] = []
    words: list[str] = []
    word: list[str] = []
    quote, started, pending, before = "", False, "", ""

    def end_word() -> None:
        nonlocal started, pending, before
        if started:
            if not words:
                before, pending = pending, ""
            words.append("".join(word))
        word.clear()
        started = False

    def end_command() -> None:
        nonlocal words
        end_word()
        if words:
            found.append((before, words))
        words = []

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
        elif ch in "'\"":
            quote, started = ch, True
        elif ch in "\\`" and text[i + 1: i + 3] == "\r\n":
            i += 2  # a line continued, the shell's way or PowerShell's
        elif ch in "\\`" and text[i + 1: i + 2] == "\n":
            i += 1
        elif ch in " \t\r":
            end_word()
        elif ch in SEPARATORS:
            end_command()
            pending += ch
        else:
            word.append(ch)
            started = True
        i += 1
    end_command()
    return found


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
            rest = rest[1:]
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


SHELLS = frozenset({"cmd", "powershell", "pwsh", "bash", "sh", "zsh", "dash", "ksh", "fish", "ash", "mksh", "csh",
                    "tcsh", "yash"})
_POWERSHELLS = frozenset({"powershell", "pwsh"})
_PYTHONS = re.compile(r"^(?:python(?:\d+(?:\.\d+)*)?w?|py)$")
_NODES = frozenset({"node", "nodejs"})
_CODE_RUNNERS = {"perl": ("-e", "-E"), "ruby": ("-e",), "php": ("-r",), "osascript": ("-e",), "bun": ("-e", "--eval",
                 "-p", "--print"), "deno": ("eval", "-e", "--eval")}
"""Interpreters whose one-liners are never read: each asks."""
_SCRIPT_ENDINGS = (".sh", ".bash", ".bat", ".cmd", ".ps1")
_MOVERS = frozenset({"cd", "chdir", "pushd", "popd", "set-location", "sl", "push-location", "pop-location"})
_PS_VALUES = ("executionpolicy", "windowstyle", "workingdirectory", "configurationname", "configurationfile",
              "inputformat", "outputformat", "version", "psconsolefile", "settingsfile", "custompipename")
_PS_SHORT_VALUES = frozenset({"ep", "ex", "w", "wd", "if", "of", "o", "v", "sf"})


def _takes_value(flag: str) -> bool:
    """Whether a PowerShell switch, by any prefix PowerShell takes (`-exec`, `-ExecutionPolicy`), is given a value."""
    return flag in _PS_SHORT_VALUES or (len(flag) >= 2 and any(name.startswith(flag) for name in _PS_VALUES))


def _a_variable(line: str) -> bool:
    """Whether a line handed on is, or starts with, a variable or something made when it runs."""
    first = line.strip()[:1]
    return not line.strip() or first in "$%`(" or line.strip().startswith(("@(", "[scriptblock]"))


def _line(text: str) -> Read:
    return Read(words=[], untold=IN_A_VARIABLE) if _a_variable(text) else Read(words=[], lines=(text,))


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
        return Read(words=[], reader=True)
    if any(_a_variable(line) for line in lines[:1]):
        return Read(words=[], untold=IN_A_VARIABLE)
    return Read(words=[], lines=tuple(dict.fromkeys(line for line in lines if line)))


def _switch(word: str) -> str:
    """A PowerShell switch's name, given with `-`, `/` or `//` (all run, measured), in small letters."""
    return word.lstrip("-/").split(":", 1)[0].lower()


def _powershell(name: str, given: list[str], here: str | None, files: bool) -> Read:
    index = 0
    while index < len(given):
        word = given[index]
        if word == "-":
            return Read(words=[], reader=True)
        if word.startswith(("-", "/")) and len(word) > 1:
            flag = _switch(word)
            if flag in ("e", "ec", "ea") or (len(flag) >= 2 and ("encodedcommand".startswith(flag)
                                                                 or "encodedarguments".startswith(flag))):
                return Read(words=[], untold=ENCODED)
            if flag and ("command".startswith(flag) or flag == "cwa" or "commandwithargs".startswith(flag)):
                rest = given[index + 1:]
                if rest == ["-"]:
                    return Read(words=[], reader=True)
                return _line(" ".join(rest)) if rest else Read(words=[], reader=True)
            if flag and "file".startswith(flag):
                return _script(given[index + 1] if index + 1 < len(given) else "", here, files, by_shell=True)
            index += 2 if _takes_value(flag) else 1
            continue
        if word.lower().endswith(".ps1"):
            return _script(word, here, files, by_shell=True)
        # powershell runs loose words as a command; pwsh takes the first as a script file, then fails: read as a command.
        return _line(" ".join(given[index:]))
    return Read(words=[], reader=True)


def _unix_shell(given: list[str], here: str | None, files: bool) -> Read:
    index = 0
    while index < len(given):
        word = given[index]
        if word in ("-", "-s") or word.startswith("<") or (re.match(r"^-[A-Za-z]*s[A-Za-z]*$", word) and "c" not in word):
            return Read(words=[], reader=True)  # it runs what it is fed: a pipe, `<<<`, `<`
        if re.match(r"^-[A-Za-z]*c[A-Za-z]*$", word):
            rest = [one for one in given[index + 1:] if one != "--"]
            while rest and re.match(r"^[-+][A-Za-z]+$", rest[0]):
                rest = rest[1:]
            return _line(rest[0]) if rest else Read(words=[], untold=IN_A_VARIABLE)
        if word in ("--rcfile", "--init-file") or re.match(r"^[-+][A-Za-z]*[oO]$", word):
            index += 2
            continue
        if word.startswith(("-", "+")):
            index += 1
            continue
        return _script(word, here, files, by_shell=True)
    return Read(words=[], reader=True)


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
                return _script(given[index + 1] if index + 1 < len(given) else "", here, files, by_shell=True)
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

_READ_FILES: dict[tuple[str, int, int], str | None] = {}
_MOST_REMEMBERED = 32


def _bash_drive(word: str) -> str:
    found = re.match(r"^/([A-Za-z])(/.*)?$", word)
    return f"{found.group(1).upper()}:{found.group(2) or '/'}" if found and os.name == "nt" else word


def _whole(word: str, here: str | None) -> str | None:
    word = os.path.expanduser(_bash_drive(word.strip().strip("'\"")))
    if os.path.isabs(word) or re.match(r"^[A-Za-z]:[\\/]", word):
        return os.path.normpath(word)
    return os.path.normpath(os.path.join(here, word)) if here else None


def _text_of(path: str, most: int) -> str | None:
    """A file's text, when it can be read whole within `most` bytes; else None. Remembered by size and time."""
    try:
        seen = os.stat(path)
    except OSError:
        return None
    key = (path, seen.st_mtime_ns, seen.st_size)
    if key in _READ_FILES:
        return _READ_FILES[key]
    text = None
    if seen.st_size <= most:
        try:
            with open(path, "rb") as file:
                data = file.read(most + 1)
            if len(data) <= most:
                text = data.decode("utf-8-sig")
        except (OSError, UnicodeDecodeError):
            text = None
    while len(_READ_FILES) >= _MOST_REMEMBERED:
        _READ_FILES.pop(next(iter(_READ_FILES)), None)
    _READ_FILES[key] = text
    return text


def _script_lines(text: str, path: str) -> str:
    """A script's commands: without comments and cmd's `@echo off`, its own folder written out (`%~dp0`)."""
    folder = os.path.dirname(path)
    kept = []
    for line in text.splitlines():
        plain = line.strip()
        lowered = plain.lower()
        if not plain or plain.startswith(("#", "::")) or lowered.startswith(("rem ", "@rem ")) or lowered == "rem":
            continue
        if lowered in ("@echo off", "echo off", "setlocal", "@setlocal"):
            continue
        line = re.sub(r"%~dp0", lambda _: folder + os.sep, line, flags=re.IGNORECASE)
        line = re.sub(r"\$PSScriptRoot", lambda _: folder, line, flags=re.IGNORECASE)
        kept.append(line)
    return "\n".join(kept)


def _script(word: str, here: str | None, files: bool, *, by_shell: bool) -> Read:
    """A shell script, read as its lines. One that cannot be opened whole asks."""
    if not files:
        return Read(words=[])
    if not word or _a_variable(word):
        return Read(words=[], untold=IN_A_VARIABLE)
    if not by_shell and "/" not in word and "\\" not in word and here is None:
        return Read(words=[])  # cmd's `x.bat` with no folder known: a program of the computer
    path = _whole(word, here)
    if path is None:
        return Read(words=[], untold=NO_FOLDER, from_file=True)
    text = _text_of(path, MOST_READ)
    if text is None:
        if not by_shell and "/" not in word and "\\" not in word and not os.path.lexists(path):
            return Read(words=[])  # cmd looks in the folder first, then on the PATH: a program of the computer
        return Read(words=[], untold=NOT_OPENED.format(name=word), from_file=True)
    return Read(words=[], lines=(_script_lines(text, path),))


def _named_script(word: str) -> bool:
    """A word that runs a script by its own name: with its folder (`./x.sh`, `.\\x.ps1`), or cmd's `x.bat`."""
    lowered = word.lower()
    return lowered.endswith(_SCRIPT_ENDINGS) and ("/" in word or "\\" in word or lowered.endswith((".bat", ".cmd")))


# ── a project's scripts (`npm run`) ──────────────────────────────────────────

_NPM_RUN = frozenset({"run", "run-script", "rum", "urn"})
_NPM_OWN = {"test": "test", "t": "test", "tst": "test", "start": "start", "stop": "stop", "restart": "restart"}
_SHORT_OWN = frozenset({"add", "install", "i", "update", "up", "upgrade", "remove", "rm", "uninstall", "link", "unlink",
                        "import", "rebuild", "rb", "prune", "fetch", "patch", "patch-commit", "exec", "dlx", "create",
                        "init", "list", "ls", "outdated", "why", "audit", "publish", "pack", "store", "root", "bin",
                        "config", "setup", "env", "server", "deploy", "licenses", "help", "info", "upgrade-interactive",
                        "workspace", "workspaces", "cache", "global", "set", "version", "x", "build", "pm", "test"})
"""Commands of pnpm, yarn and bun themselves: their name is not a script's."""
_FOLDER_FLAGS = ("--prefix", "-C", "--dir", "--cwd")
_MANY_FLAGS = ("-w", "--workspace", "--workspaces", "-ws", "-r", "--recursive", "--filter", "-F")


def _scripts_named(words: list[str]) -> tuple[list[str], str | None, list[str]] | None:
    """The scripts a package manager's command runs, the folder flag given, and words passed after `--`.
    None when the command runs no script of the project."""
    name = program(words[0])
    rest, folder, extra = [], None, []
    index = 1
    while index < len(words):
        word = words[index]
        if word == "--":
            extra = words[index + 1:]
            break
        flag, eq, value = word.partition("=")
        if flag in _FOLDER_FLAGS:
            folder = value if eq else (words[index + 1] if index + 1 < len(words) else "")
            index += 1 if eq else 2
            continue
        if flag in _MANY_FLAGS:
            return ["*"], None, [], False
        if not word.startswith("-"):
            rest.append(word)
        index += 1
    if not rest:
        return None
    first = rest[0]
    if first in _NPM_RUN or (name != "npm" and first == "run"):
        return ([rest[1]], folder, [*rest[2:], *extra], False) if len(rest) > 1 else None
    if name == "npm":
        own = _NPM_OWN.get(first)
        return ((["stop", "start", "restart"] if own == "restart" else [own]), folder, extra, False) if own else None
    if name in ("pnpm", "yarn") and first in ("test", "start"):
        return [first], folder, extra, False
    if first in _SHORT_OWN:
        return None
    return [first], folder, [*rest[1:], *extra], True  # `pnpm build`: a script when the project has one by that name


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


def _package(words: list[str], here: str | None, files: bool) -> Read | None:
    named = _scripts_named(words)
    if named is None or not files:
        return None
    scripts, folder_flag, extra, by_name = named
    if scripts == ["*"]:
        return Read(words=[], untold=NO_PACKAGE.format(name="the scripts of several projects"), from_file=True)
    folder = _whole(folder_flag, here) if folder_flag else here
    if folder is None:
        return Read(words=[], untold=NO_FOLDER, from_file=True)
    path = os.path.join(folder, "package.json")
    shown = os.path.join(folder_flag, "package.json") if folder_flag else "package.json"
    if not os.path.lexists(path):
        # npm, pnpm and yarn take the nearest package.json above: that one is outside the folder and asks. With none
        # anywhere they run nothing (`yarn lint` is then yarn's own command), unless the line makes one (`untold`).
        above = next((place for place in _folders_above(folder) if os.path.lexists(os.path.join(place, "package.json"))),
                     None)
        if above is None:
            return None if by_name else Read(words=[], absent="package.json")
        return Read(words=[], untold=NO_PACKAGE.format(name=os.path.join(above, "package.json")), from_file=True)
    text = _text_of(path, MOST_PACKAGE)
    try:
        # It is read only from inside the folder the work runs in, by where it really is (no link leads it out).
        real, bound = os.path.realpath(path), os.path.realpath(here or folder)
        inside = os.path.normcase(real).startswith(os.path.normcase(bound.rstrip("\\/")) + os.sep)
        found = json.loads(text) if text is not None else None
    except (OSError, ValueError):
        inside, found = False, None
    if found is None or not inside or not isinstance(found, dict):
        return Read(words=[], untold=NO_PACKAGE.format(name=shown), from_file=True)
    table = found.get("scripts", {})
    if not isinstance(table, dict):
        return Read(words=[], untold=NO_PACKAGE.format(name=shown), from_file=True)
    if by_name and scripts[0] not in table:
        return None
    lines: list[str] = []
    for script in scripts:
        for name in (f"pre{script}", script, f"post{script}"):
            if name not in table:
                continue
            line = table[name]
            if not isinstance(line, str):
                return Read(words=[], untold=NO_PACKAGE.format(name=shown), from_file=True)
            if name == script and extra:
                line = f"{line} {joined(extra)}"
            lines.append(line)
    prefix = f'cd "{folder}" && ' if folder_flag else ""
    return Read(words=[], lines=tuple(prefix + line for line in lines))


# ── one-liners ───────────────────────────────────────────────────────────────

PY_MODULES: dict[str, frozenset[str] | None] = {
    "sys": frozenset({"version", "version_info", "platform", "executable", "argv", "stdin", "stdout", "stderr",
                      "maxsize", "byteorder", "implementation"}),
    "json": frozenset({"load", "loads", "dumps"}),
    "platform": frozenset({"system", "release", "version", "machine", "python_version", "platform", "architecture",
                           "node", "processor", "python_implementation"}),
    "math": None,  # every name of math is a number or a calculation
}
"""The modules a Python one-liner may use and run unasked, with the names of each it may use (None: any public one)."""
PY_NAMES = frozenset({"print", "len", "str", "int", "float", "bool", "list", "dict", "tuple", "set", "sorted",
                      "reversed", "sum", "min", "max", "abs", "round", "range", "enumerate", "zip", "any", "all",
                      "repr", "chr", "ord", "hex", "bin", "oct", "divmod"})
"""Python's own names a one-liner may use: none reaches a file, a program, the network or other code."""
PY_METHODS = frozenset({"keys", "values", "items", "get", "split", "rsplit", "strip", "lstrip", "rstrip", "join", "upper",
                        "lower", "title", "replace", "startswith", "endswith", "count", "index", "find", "splitlines",
                        "append", "extend", "sort", "isdigit", "isalpha", "zfill", "ljust", "rjust", "center", "read",
                        "readline", "readlines", "write", "major", "minor", "micro", "name", "real", "imag"})
"""The names a one-liner may use on a value (`x.split()`, `sys.stdin.read()`, `sys.stdout.write()`)."""
_PY_OWN = frozenset(dir(builtins))
_PY_NODES = (ast.Module, ast.Expr, ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Import, ast.ImportFrom, ast.alias,
             ast.Call, ast.keyword, ast.Attribute, ast.Name, ast.Load, ast.Store, ast.Constant, ast.JoinedStr,
             ast.FormattedValue, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Subscript, ast.Slice,
             ast.List, ast.Tuple, ast.Dict, ast.Set, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp,
             ast.comprehension, ast.Starred, ast.For, ast.If, ast.While, ast.Pass, ast.Break, ast.Continue,
             ast.NamedExpr, ast.operator, ast.unaryop, ast.boolop, ast.cmpop, ast.expr_context)
"""The forms of Python a one-liner may be written in. No function, class, lambda, `with`, `try`, `del` or `global`."""

NODE_FORMS = (
    re.compile(r"^\s*console\.log\(\s*(?:process\.version|process\.platform|-?\d+(?:\.\d+)?|'[^'\\`$]*'|\"[^\"\\`$]*\")"
               r"\s*\)\s*;?\s*$"),
)
"""The whole node one-liners that run unasked: `console.log` of `process.version`, `process.platform`, a number or a
plain string. For `-p`, the same value alone as well."""
NODE_PRINTED = re.compile(r"^\s*(?:process\.version|process\.platform|-?\d+(?:\.\d+)?|'[^'\\`$]*'|\"[^\"\\`$]*\")\s*;?\s*$")


def plain_python(code: str) -> bool:
    """Whether a Python one-liner touches nothing: read by Python's own parser, every form, name, attribute and call in
    it is on the lists above. Anything else, and anything that does not parse, is not plain."""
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
    for node in nodes:
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Store):
            # A name bound in the line counts only when it is no name of Python's own: `print(open(…)); open = 1`
            # reads the real `open` before the line binds its own.
            ours = node.id in bound and node.id not in _PY_OWN
            if node.id.startswith("_") or not (node.id in PY_NAMES or node.id in modules or ours):
                return False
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


def _python(given: list[str]) -> Read | None:
    index = 0
    while index < len(given):
        word = given[index]
        found = re.match(r"^-([bBdEhiIOPqsSuvVx]*)c(.*)$", word)
        if found:
            code = found.group(2) if found.group(2) else (given[index + 1] if index + 1 < len(given) else "")
            return None if plain_python(code) else Read(words=[], untold=ONE_LINER.format(program="Python"))
        if word in ("-X", "-W"):
            index += 2
            continue
        if word == "-m" or word.startswith("-m") or not word.startswith("-"):
            return None  # a module or a program the Agent wrote: not read here
        if word == "-":
            return Read(words=[], reader=True)
        index += 1
    return Read(words=[], reader=True)


def _node(words: list[str]) -> Read | None:
    """A node one-liner runs unasked only as the whole command `node -e|-p FORM` (`NODE_FORMS`); any other word with
    it (`-r ./x.js` runs a file first) asks."""
    given = words[1:]
    for index, word in enumerate(given):
        flag, eq, attached = word.partition("=")
        if flag in ("-e", "--eval", "-p", "--print", "-pe", "-ep"):
            code = attached if eq else (given[index + 1] if index + 1 < len(given) else "")
            printed = flag in ("-p", "--print", "-pe", "-ep")
            whole = len(given) == (1 if eq else 2) and index == 0
            if whole and (any(form.match(code) for form in NODE_FORMS) or (printed and NODE_PRINTED.match(code))):
                return None
            return Read(words=[], untold=ONE_LINER.format(program="node"))
    if "-" in given or not any(not word.startswith("-") for word in given):
        return Read(words=[], reader=True)
    return None  # a program the Agent wrote: not read here


def _code_runner(name: str, given: list[str]) -> Read | None:
    flags = _CODE_RUNNERS[name]
    for word in given:
        if word in flags or (name == "perl" and re.match(r"^-[A-Za-z]*[eE]$", word)):
            return Read(words=[], untold=ONE_LINER.format(program=name))
        if name == "deno" and word == "eval":
            return Read(words=[], untold=ONE_LINER.format(program=name))
    return None


# ── the reader ───────────────────────────────────────────────────────────────


def read(words: list[str], here: str | None = None, *, files: bool = True) -> Read:
    """One command, read: the program it runs, past what only runs it, and the command lines it hands on (`lines`),
    or why they cannot be read (`untold`). `here`: the folder the command runs in, where a script or a
    `package.json` is read from. `files=False` reads no file."""
    through = _through(words)
    rest = through.words
    common = {"words": rest, "proxied": through.proxied, "fed": through.fed}
    if through.exhausted:
        return Read(**common, untold=TOO_MANY)
    found = _handed(rest, here, files)
    extra = _assigned_lines(through.assigned)
    if rest and (set_line := _set_line(rest)) is not None:
        extra.append(set_line)
    extra += _npm_pkg_set(rest) if rest else []
    if any(_a_variable(line) for line in extra):
        return Read(**common, untold=IN_A_VARIABLE)
    if found is None:
        return Read(**common, lines=tuple(extra))
    return Read(**common, lines=tuple(extra) + found.lines, untold=found.untold, from_file=found.from_file,
                reader=found.reader, absent=found.absent)


def _handed(words: list[str], here: str | None, files: bool) -> Read | None:
    if not words:
        return None
    first = words[0]
    name = program(first)
    given = words[1:]
    if first.startswith("{"):
        return _line(_block(joined(words)))  # PowerShell's `& { … }`: the block is run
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
            return _line(_block(joined(given)))
        return _script(given[0], here, files, by_shell=True) if given else None
    if name == "start":
        return _start(given)
    if name == "forfiles":
        return _forfiles(given)
    if name == "for" and given and given[0].startswith(("%", "/")):
        return Read(words=[], untold=CMD_LOOP)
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
        return _python(given)
    if name in _NODES:
        return _node(words)
    if name in _CODE_RUNNERS:
        found = _code_runner(name, given)
        if found is not None:
            return found
    if name in ("npm", "pnpm", "yarn", "bun"):
        return _package(words, here, files)
    if name.startswith("[scriptblock]") or "invokecommand" in first.lower() or "invokescript" in first.lower():
        return Read(words=[], untold=IN_A_VARIABLE)
    if _named_script(first):
        return _script(first, here, files, by_shell=False)
    return None


# ── what the shell puts in place of a variable ───────────────────────────────

Known = dict[tuple[str, str], tuple[str, ...]]
"""What the commands before one in the same line set: ("$", NAME) by bash's `NAME=v` (its case kept), ("ps", name)
by PowerShell's `$name = v`, ("env", name) by `$env:name = v`. An empty value: set to what cannot be told."""

_USE = re.compile(r"\$\{([A-Za-z_]\w*)\}|\$env:([A-Za-z_]\w*)|\$([A-Za-z_]\w*)|%([A-Za-z_]\w*)%"
                  r"|\$(?=[({\d@*#?!$-])|%(?=[\d~*])", re.IGNORECASE)
_LITERAL = frozenset({"null", "true", "false"})  # PowerShell's `$null`, `$true`: values, not places
_MOST_SPELLINGS = 16
_SET = re.compile(r"^([A-Za-z_]\w*)(\+?)=(.*)$", re.DOTALL)
_PS_SET = re.compile(r"^\$(env:)?([A-Za-z_]\w*)(?:(\+?)=(.*))?$", re.IGNORECASE | re.DOTALL)
_DECLARERS = frozenset({"export", "declare", "local", "readonly", "typeset"})
_READERS = frozenset({"read", "mapfile", "readarray", "getopts", "let", "unset"})
SAME_SHELL = frozenset({"do", "then", "else", "elif", "{", "(", "time", "eval", "builtin", "command", "exec", ".",
                        "source", "while", "until", "if", "!"})
"""What runs the line it is handed in the shell that read it, so the variables set before it still hold."""
_PS_VARIABLES = frozenset({"set-variable", "sv", "new-variable", "nv", "clear-variable", "clv", "remove-variable", "rv"})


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
    if upper in ("APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PUBLIC", "SYSTEMROOT", "WINDIR"):
        return os.environ.get(upper) or None
    return None


def resolved(word: str, known: Known, here: str | None) -> tuple[str, ...] | None:
    """A word with each variable put in place, as the shell would: one set before it in the same line (`known`),
    or one of this computer's named few (`_named_value`). More than one spelling for a loop's variable. None when
    a variable cannot be told: unset here, read from what runs (`read`, `$(…)`), `$_`, `$1`, `${X:-a}`. cmd puts
    `%X%` in place when it reads the line, before a `set` in it runs: `%X%` is only ever the named few."""
    spellings = [""]
    at = 0
    for found in _USE.finditer(word):
        bash, env, plain, cmd = found.groups()
        name = bash or env or plain or cmd
        if plain and plain.lower() in _LITERAL:
            continue
        if name is None:
            return None
        if env:
            values = known.get(("env", env.lower())) or (
                (value,) if (value := _named_value(env, "env", here)) else None)
        elif cmd:
            values = (value,) if (value := _named_value(cmd, "%", here)) else None
        else:
            values = known.get(("$", name)) or known.get(("ps", name.lower())) or (
                (value,) if (value := _named_value(name, "$", here)) else None)
        if not values:
            return None
        spellings = [done + word[at:found.start()] + value for done in spellings for value in values]
        if len(spellings) > _MOST_SPELLINGS:
            return None
        at = found.end()
    return tuple(done + word[at:] for done in spellings)


def sets(words: list[str], known: Known, here: str | None) -> Known:
    """What one command sets for the commands after it in the same line: bash's `X=v` alone or after `export`,
    PowerShell's `$x = v` and `$env:x = v`, a `for X in …` loop. A value that cannot be told is kept empty, so a
    later use asks; so is a name `read`, `unset`, `printf -v`, `X+=` or `Set-Variable` changes."""
    found: Known = {}
    if not words:
        return found

    def value(text: str) -> tuple[str, ...]:
        return resolved(text, known, here) or ()

    plain = [_SET.match(word) for word in words]
    if all(plain):
        for match in plain:
            if match:
                found[("$", match.group(1))] = () if match.group(2) else value(match.group(3))
        return found
    ps = _PS_SET.match(words[0])
    if ps and (ps.group(4) is not None or (len(words) >= 2 and words[1] in ("=", "+="))):
        key = ("env" if ps.group(1) else "ps", ps.group(2).lower())
        given = ps.group(4) if ps.group(4) is not None else (words[2] if len(words) == 3 else None)
        appended = bool(ps.group(3)) or words[1:2] == ["+="]
        found[key] = () if appended or given is None or (ps.group(4) is not None and len(words) > 1) else value(given)
        return found
    name = program(words[0])
    given = words[1:]
    if name in ("while", "until", "if", "!", "time", "do", "then", "else"):
        return sets(given, known, here)  # `while read f`: what follows the keyword is the command
    if name in _DECLARERS:
        flagged = any(word.startswith(("-", "+")) for word in given)
        for word in given:
            match = _SET.match(word)
            if match:
                found[("$", match.group(1))] = () if flagged or match.group(2) else value(match.group(3))
    elif name in _READERS or name in _PS_VARIABLES:
        for word in given:
            bare = word.lstrip("$").split("=", 1)[0]
            if re.fullmatch(r"[A-Za-z_]\w*", bare):
                found[("$", bare)] = ()
                found[("ps", bare.lower())] = ()
    elif name == "printf" and "-v" in given[:-1]:
        found[("$", given[given.index("-v") + 1])] = ()
    elif name == "for" and len(given) >= 2 and given[1] == "in" and re.fullmatch(r"[A-Za-z_]\w*", given[0]):
        values: list[str] = []
        for word in given[2:]:
            one = resolved(word, known, here)
            if one is None:
                values = []
                break
            values += one
        found[("$", given[0])] = tuple(values) if len(values) <= _MOST_SPELLINGS else ()
    for word in given:
        match = _SET.match(word)
        if match and ("$", match.group(1)) not in found and name not in _DECLARERS:
            found[("$", match.group(1))] = ()  # `let X=1`, `declare -n X=…` in a form not read above: cannot be told
    return found


def working_folder(args: object, base: str | None) -> str | None:
    """The folder a terminal step runs in: the `workdir` it gives, else `base`. None when it cannot be told."""
    workdir = args.get("workdir") if isinstance(args, dict) else None
    if isinstance(workdir, str) and workdir.strip():
        given = workdir.strip()
        if os.path.isabs(given):
            return os.path.normpath(given)
        return os.path.normpath(os.path.join(base, given)) if base else None
    return base


def untold(text: str, here: str | None = None, *, files: bool = True, depth: int = 0) -> str:
    """Why some part of a command line cannot be read, or '' when all of it can: every command it hands on, to
    `MAX_DEPTH`, its scripts and its `package.json` scripts too (`files`). `here`: the folder it runs in. After a `cd`
    the folder is no longer known, so a script named by a relative path there cannot be told."""
    moved = False
    for before, words in pieces(text):
        found = read(words, None if moved else here, files=files)
        if found.untold:
            if found.from_file and moved and found.untold in (NO_FOLDER,):
                return MOVED
            return found.untold
        if found.absent and found.absent.lower() in text.lower():
            return NO_PACKAGE.format(name=found.absent)  # the line makes the file it runs a script from
        piped = before.endswith("|") and not before.endswith("||")
        if found.reader and (piped or any(word.startswith("<") for word in found.words[1:])):
            return FED
        if found.words and program(found.words[0]) in _MOVERS:
            moved = True
        for line in found.lines:
            if depth + 1 > MAX_DEPTH:
                return TOO_DEEP
            inner = untold(line, None if moved else here, files=files, depth=depth + 1)
            if inner:
                return inner
    return ""
