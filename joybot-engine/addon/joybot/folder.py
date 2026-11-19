"""The hold on a Workspace's folder: work that is done in a Workspace changes files in its folder only.

It is a rule JoyBot applies to what it can read, not a wall. It reads the file tools (`write_file`
and `patch`), and a command for the terminal as far as the command itself names a place outside the
folder to change, or runs from one. What a program does once it is started is not seen here. The
page that explains the limit to the Owner says so.

A change outside the folder is not refused out of hand: the Owner is asked (see the guard).

Work is "in a Workspace" when the folder it runs in is that Workspace's folder or inside it. Work
anywhere else (an Agent's standing conversation in the Owner's home folder, a Task) is not held.

The rule itself is pure. Where a path leads, and which folder the work runs in, are asked of
Hermes's own file tools, so that a path is read here exactly as the tool will read it.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

WRITERS = ("write_file", "patch")
"""The tools that change a file and name it."""

# The two ways a patch names the files it changes, as Hermes's patch tool reads them.
_ONE_FILE = re.compile(r"^\*\*\*\s*(?:Update|Add|Delete)\s+File:\s*(.+)$", re.MULTILINE)
_MOVED_FILE = re.compile(r"^\*\*\*\s*Move\s+File:\s*(.+?)\s*->\s*(.+)$", re.MULTILINE)


def named_paths(tool_name: Any, args: Any) -> list[str]:
    """Every file a call would change, as the call names them. [] for a call that changes none."""
    if tool_name not in WRITERS or not isinstance(args, dict):
        return []
    paths: list[str] = []
    if isinstance(args.get("path"), str) and args["path"].strip():
        paths.append(args["path"].strip())
    if tool_name == "patch" and isinstance(args.get("patch"), str):
        text = args["patch"]
        paths += [found.strip() for found in _ONE_FILE.findall(text)]
        for old, new in _MOVED_FILE.findall(text):
            paths += [old.strip(), new.strip()]
    return [path for path in paths if path]


def _spelled(path: str) -> str:
    """One spelling to compare with, the way the computer compares paths."""
    return os.path.normcase(os.path.normpath(path))


def inside(path: str, folder: str) -> bool:
    """Whether `path` is the folder or anywhere in it. Both are whole paths."""
    inner, outer = _spelled(path), _spelled(folder)
    if inner == outer:
        return True
    return inner.startswith(outer.rstrip("\\/") + os.sep)


def workspace_of(base: str, workspaces: Iterable[tuple[str, str]]) -> tuple[str, str] | None:
    """The (name, folder) of the Workspace the folder `base` belongs to: the closest one that holds it."""
    holding = [(name, folder) for name, folder in workspaces if folder and inside(base, folder)]
    return max(holding, key=lambda found: len(_spelled(found[1])), default=None)


def refusal_text(name: str, folder: str, path: str) -> str:
    return (
        f'JoyBot: this work is in the Workspace "{name}", whose folder is {folder}. '
        f"{path} is outside that folder, so it is not changed from here. "
        "Tell the Owner what you wanted to change and where; do not try another way to change it."
    )


@dataclass(frozen=True)
class Outside:
    """A call that would change something outside the folder of the Workspace its work is in."""

    workspace: str   # the Workspace's name
    folder: str      # its folder
    path: str        # the first place outside it that the call names, as a whole path

    def refusal(self) -> str:
        return refusal_text(self.workspace, self.folder, self.path)

    def explained(self) -> str:
        """For the Owner, on the card that asks."""
        return (
            f'This work is in the Workspace "{self.workspace}", whose folder is {self.folder}. '
            f"{self.path} is outside that folder."
        )


# Programs that change or remove what they are pointed at. A command that names a place outside
# the folder is held only when one of these, or a redirect, is what points there: reading is not held.
_CHANGERS = frozenset({
    "rm", "del", "erase", "rmdir", "rd", "mv", "move", "cp", "copy", "xcopy", "robocopy", "mkdir", "md",
    "touch", "tee", "ln", "mklink", "chmod", "chown", "truncate", "dd", "install", "rsync", "tar", "unzip",
    "sed", "ren", "rename", "remove-item", "ri", "set-content", "add-content", "ac", "out-file",
    "new-item", "ni", "move-item", "mi", "copy-item", "cpi", "rename-item", "rni", "clear-content", "clc",
})
# Programs that move the work itself to another folder: what follows them runs there.
_MOVERS = frozenset({"cd", "chdir", "pushd", "set-location", "sl"})
_SEPARATORS = ";\n|&()`"
_REDIRECT = re.compile(r"^(?:\d|&)?>>?")
_DRIVE = re.compile(r"^[A-Za-z]:[\\/]")
_BASH_DRIVE = re.compile(r"^/([A-Za-z])/(.*)$")
_HOME_NAMES = ("~", "$HOME", "${HOME}", "%USERPROFILE%", "$env:USERPROFILE", "%APPDATA%", "$env:APPDATA",
               "%LOCALAPPDATA%", "$env:LOCALAPPDATA", "%TEMP%", "$env:TEMP", "$TMPDIR")


def _command_words(text: str) -> list[list[str]]:
    """A command line as commands, each a list of words. Quotes are honoured; nothing is run."""
    commands: list[list[str]] = []
    words: list[str] = []
    word: list[str] = []
    quote = ""
    started = False
    for ch in text:
        if quote:
            if ch == quote:
                quote = ""
            else:
                word.append(ch)
        elif ch in "'\"":
            quote, started = ch, True
        elif ch in " \t\r" or ch in _SEPARATORS:
            if started:
                words.append("".join(word))
            word, started = [], False
            if ch in _SEPARATORS and words:
                commands.append(words)
                words = []
        else:
            word.append(ch)
            started = True
    if started:
        words.append("".join(word))
    if words:
        commands.append(words)
    return commands


def _program(word: str) -> str:
    name = re.split(r"[\\/]", word.strip())[-1].lower()
    for ending in (".exe", ".cmd", ".bat", ".ps1"):
        if name.endswith(ending):
            return name[: -len(ending)]
    return name


def _as_path(word: str, base: str) -> str | None:
    """The whole path a word of a command names, or None when the word is not a path that can be
    told to lead somewhere: a plain word, a switch, a web address."""
    if not word or "://" in word or word.lower() in ("nul", "$null") or word.startswith("/dev/"):
        return None
    for name in _HOME_NAMES:
        if word == name or word.startswith((name + "/", name + "\\")):
            home = os.path.expanduser("~")
            return os.path.normpath(home + word[len(name):]) if name in ("~", "$HOME", "${HOME}") else os.path.normpath(home)
    drive = _BASH_DRIVE.match(word)
    if drive and os.name == "nt":
        return os.path.normpath(f"{drive.group(1).upper()}:/{drive.group(2)}")
    if _DRIVE.match(word) or word.startswith("\\\\"):
        return os.path.normpath(word)
    if word.startswith("/"):
        # `/S` and `/MIR` are switches of Windows's own commands; `/tmp/x` and `/etc` are places.
        return os.path.normpath(word) if "/" in word[1:] or (len(word) > 3 and word[1:].islower()) else None
    if word in ("..",) or word.startswith(("../", "..\\")) or "/../" in word or "\\..\\" in word:
        return os.path.normpath(os.path.join(base, word))
    return None


def command_paths(args: Any, base: str) -> list[str]:
    """The places a terminal command would change or run from, as whole paths, as far as the
    command itself says. [] when it names none. Reading from a place is not counted."""
    if not isinstance(args, dict):
        return []
    found: list[str] = []
    workdir = args.get("workdir")
    if isinstance(workdir, str) and workdir.strip():
        found.append(os.path.normpath(workdir.strip() if os.path.isabs(workdir.strip()) else os.path.join(base, workdir.strip())))
    command = args.get("command")
    if not isinstance(command, str):
        return found
    for words in _command_words(command):
        program = _program(words[0])
        changes = program in _CHANGERS or program in _MOVERS
        redirected = False
        for word in words[1:] if changes else words:
            cut = _REDIRECT.sub("", word)
            if cut != word:
                # `> file` and `>file`: what follows the arrow is written to.
                redirected = cut == ""
                if cut:
                    path = _as_path(cut, base)
                    if path:
                        found.append(path)
                continue
            if changes or redirected:
                path = _as_path(word.split("=", 1)[-1] if word.startswith("-") and "=" in word else word, base)
                if path:
                    found.append(path)
            redirected = False
    return found


def outside(
    tool_name: Any,
    args: Any,
    *,
    base: str | None,
    resolve: Callable[[str], str],
    workspaces: Iterable[tuple[str, str]],
) -> Outside | None:
    """The first place outside its Workspace's folder that the call would change.

    None when the call changes no file, when the work is in no Workspace, or when every place it
    names is inside the folder. `base` is the folder the work runs in; `resolve` turns a path as
    a file tool names it into the whole path the tool would use.
    """
    if not base:
        return None
    if tool_name == "terminal":
        wholes = command_paths(args, base)
    else:
        wholes = [resolve(path) for path in named_paths(tool_name, args)]
    if not wholes:
        return None
    found = workspace_of(base, workspaces)
    if found is None:
        return None
    name, folder = found
    for whole in wholes:
        if not inside(whole, folder):
            return Outside(workspace=name, folder=folder, path=whole)
    return None


def refusal(
    tool_name: Any,
    args: Any,
    *,
    base: str | None,
    resolve: Callable[[str], str],
    workspaces: Iterable[tuple[str, str]],
) -> str | None:
    """What to tell the Agent when the call would change a file outside its Workspace's folder and
    nobody can be asked. None when the call may go ahead."""
    found = outside(tool_name, args, base=base, resolve=resolve, workspaces=workspaces)
    return found.refusal() if found else None


def hermes_base(task_id: str) -> str | None:
    """The folder this work runs in, as Hermes's file tools know it. None when they do not."""
    from tools.file_tools_paths import _authoritative_workspace_root

    return _authoritative_workspace_root(task_id or "default")


def hermes_resolve(task_id: str) -> Callable[[str], str]:
    """A path as Hermes's file tools would read it for this work: relative ones from its folder,
    with `..` and links followed."""
    from tools.file_tools_paths import _resolve_path_for_task

    def resolve(path: str) -> str:
        whole = _resolve_path_for_task(path, task_id or "default")
        try:
            return str(whole.resolve())
        except Exception:
            return str(whole)

    return resolve
