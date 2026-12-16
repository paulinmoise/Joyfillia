"""What a terminal line writes that its words do not show (brief 343, reviews 339 and 342), read on bash's reading of
the line (`bash_writes.writes`): an archive unpacked (`unpacks`, which the instruction rule asks), and a write whose
whole place is made when it runs (`untold_writes`), which the guard's rule `untold` asks outside any Workspace. A
program the line makes and then runs is `bash_writes.made_then_run`'s; what a program's own words make it run,
`program_words`'.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable

from . import bash_names, bash_writes, handed
from . import folder as folder_rules
from .actions import Ask, Call
from .bash_writes import Filled
from .shown import visible

def untold_writes(line: str, here: str | None = None) -> str | None:
    """The first place a line writes, as written, of which all is made when it runs (`bash_names.UNTOLD`: from what a
    program prints, a name the line reads, a value not followed): an arrow's target, and where `tee`, `cp`, `mv`,
    `touch`, `sed -i`, `install`, `ln` and `dd of=` write. None when there is none, or when bash's reading cannot be
    made (the guard's own card asks then: `handed.reading`)."""
    for done in bash_writes.writes(line, here).done:
        program = handed.program(done.command.words[0]) if done.command.words else ""
        for one in (*done.written, *bash_writes.targets(program, done.words[1:len(done.command.words)])):
            if any(value.startswith(bash_names.UNTOLD) and not value[value.rfind(bash_names.UNTOLD) + 1:].strip("/\\")
                   for value in one.values):
                return one.word
    return None


_TARS = frozenset({"tar", "gtar", "bsdtar"})
_SEVENS = frozenset({"7z", "7za", "7zr"})
_GZIPS = frozenset({"gzip", "gunzip", "pigz", "unpigz"})


def unpacks(words: list[str]) -> bool:
    """Whether a command unpacks an archive, wherever it puts what it holds: `tar -x` (or `x` as its first word),
    `unzip` that does not only list, test or print, `7z x` and `e`, `Expand-Archive`, `cpio -i`, gzip's `-N` (the
    name stored in the file) and `-r` (a whole folder, packed or unpacked). What an archive
    holds is not read, so in a folder that holds an instruction file every unpack asks (`instructions.changed`)."""
    if not words:
        return False
    program, given = handed.program(words[0]), words[1:]
    short = {letter for word in given if word[:1] == "-" and word[1:2] != "-" for letter in word[1:]}
    if program in _TARS:
        first = given[0] if given else ""
        return "x" in short or bool(re.fullmatch(r"[A-Za-z]*x[A-Za-z]*", first)) or bool(
            {"--extract", "--get"} & {word.split("=", 1)[0] for word in given})
    if program == "unzip":
        return not short & set("ltvzpcZ")
    if program in _SEVENS:
        return bool(given) and given[0].lower() in ("x", "e")
    if program == "cpio":
        return "i" in short or "--extract" in given
    if program in _GZIPS:  # the name stored in the file, or a whole folder (review 344, point 6)
        return bool(short & {"N", "r"} or {"--name", "--recursive"} & set(given))
    return program == "expand-archive"


def where(call: Call) -> tuple[str | None, Callable[[str], str], list[tuple[str, str]] | None]:
    """Where the work of a call runs, how its file tools read a path, and every Workspace (None: cannot be read)."""
    task_id = str(call.hook.get("task_id") or "")
    try:
        base = folder_rules.hermes_base(task_id)
        resolve = folder_rules.hermes_resolve(task_id)
    except Exception:
        # The engine's file tools cannot say where the work runs: read with no folder, so every matching name asks and
        # the Owner sees the card (fails closed); the guard's other readers of the folder do the same, unnoted.
        base, resolve = None, os.path.normpath
    try:
        workspaces = [(one.name, one.folder) for one in call.books.store.workspaces()] if call.books else None
    except Exception:
        workspaces = None  # cannot be read: every matching name asks
    return base, resolve, workspaces


UNTOLD_HEADLINE = "Write to a place Joyfillia cannot tell"
UNTOLD_EXPLAINED = ("Joyfillia cannot tell where this path leads: all of it is made when the command runs, from what a "
                    "program prints. Approve only if you expected it.")


def untold(call: Call) -> Ask | None:
    """The guard's rule (condition 1b of brief 343's approval): outside any Workspace nothing holds a write, so a
    terminal line that writes where all of the path is made when it runs (`untold_writes`) asks. In a Workspace, or
    where the work stands cannot be told, the hold judges it (`folder.outside`); Joyfillia's own places are refused
    wherever the work stands (`own_places`)."""
    if call.tool != "terminal" or not isinstance(call.args.get("command"), str):
        return None
    base, _resolve, workspaces = where(call)
    if workspaces is None or base is None or folder_rules.workspace_of(os.path.realpath(base), [
            (name, os.path.realpath(folder)) for name, folder in workspaces if folder]) is not None:
        return None
    command = call.args["command"]
    found = untold_writes(command, handed.working_folder(dict(call.args), base))
    if found is None:
        return None
    shown = visible(found)
    return Ask(kind="folder", headline=UNTOLD_HEADLINE, to=shown, body=f"{shown}\n{UNTOLD_EXPLAINED}", command=command)
