"""The hold on a Workspace's folder: work that is done in a Workspace changes files in its folder only.

It is a rule JoyBot applies to what it can read, not a wall. It reads the file tools (`write_file`
and `patch`), and a command for the terminal as far as the command itself names a place outside the
folder to change, or runs from one. What a program does once it is started is not seen here. The
page that explains the limit to the Owner says so.

A change outside the folder is not refused out of hand: the Owner is asked (see the guard). So is
a change inside the folder's hidden history (`.git`, at any depth) and a git command that writes
git's own settings: a setting or hook planted there makes any program that reads the history run
what it names, outside the guard.

Work is "in a Workspace" when the folder it runs in is that Workspace's folder or inside it. Work
anywhere else (an Agent's standing conversation in the Owner's home folder, a Task) is not held.

The rule itself is pure. Where a path leads, and which folder the work runs in, are asked of
Hermes's own file tools, so that a path is read here exactly as the tool will read it.
"""

from __future__ import annotations

import fnmatch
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


_SHORT_NAME = re.compile(r"git~\d+")


def _history_name(part: str) -> bool:
    """Whether one part of a path names a hidden history. Windows reaches `.git` by `.GIT`, `.git.`,
    `.git ` and `.git::$INDEX_ALLOCATION` too, and by its short name `GIT~1`; a shell pattern that
    starts with a dot (`.g*`) may reach it as well. `.gitignore` and `.github` are not it."""
    name = part.split(":", 1)[0].rstrip(". ").lower()
    if name == ".git" or _SHORT_NAME.fullmatch(name):
        return True
    return name.startswith(".") and any(mark in name for mark in "*?[") and fnmatch.fnmatchcase(".git", name)


def in_history(path: str, folder: str) -> bool:
    """Whether `path` is in a hidden history under the folder: some part of it below the folder is
    `.git`, at any depth (a copy's or a nested project's counts too). Both are whole paths."""
    if not inside(path, folder):
        return False
    below = _spelled(path)[len(_spelled(folder).rstrip("\\/")):]
    return any(_history_name(part) for part in re.split(r"[\\/]", below) if part)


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
    history: bool = False  # the place is in the folder's hidden history, or git's own settings, instead

    def refusal(self) -> str:
        if self.history:
            return (
                f'JoyBot: this work is in the Workspace "{self.workspace}", whose folder is {self.folder}. '
                f"{self.path} is the folder's hidden history or git's own settings, so it is not changed "
                "from here without the Owner. Tell the Owner what you wanted to change there and why; "
                "do not try another way to change it."
            )
        return refusal_text(self.workspace, self.folder, self.path)

    def explained(self) -> str:
        """For the Owner, on the card that asks."""
        if self.history:
            return (
                f"An Agent wants to change the hidden history of this folder: {self.path}. "
                f'This work is in the Workspace "{self.workspace}", whose folder is {self.folder}. '
                "A change there can make a program run the next time the history is read."
            )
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
    found = [_workdir(args, base)] if _workdir(args, base) else []
    for word in _changed_words(args):
        path = _as_path(word, base)
        if path:
            found.append(path)
    return found


def _workdir(args: dict, base: str) -> str | None:
    workdir = args.get("workdir")
    if not isinstance(workdir, str) or not workdir.strip():
        return None
    return os.path.normpath(workdir.strip() if os.path.isabs(workdir.strip()) else os.path.join(base, workdir.strip()))


def _changed_words(args: dict) -> list[str]:
    """The words of a command that name what it changes or runs from: what follows an arrow, and
    what a changing program, or one that moves the work, is pointed at."""
    command = args.get("command")
    if not isinstance(command, str):
        return []
    found: list[str] = []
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
                    found.append(cut)
                continue
            if changes or redirected:
                found.append(word.split("=", 1)[-1] if word.startswith("-") and "=" in word else word)
            redirected = False
    return found


def _history_places(args: Any, base: str) -> list[str]:
    """Every place a terminal command would change or run from, a plain relative word too: the
    first reading leaves those out, since they cannot lead outside, but they can lead into `.git`."""
    if not isinstance(args, dict):
        return []
    found = [_workdir(args, base)] if _workdir(args, base) else []
    for word in _changed_words(args):
        if word.startswith("-") and ":" in word:
            word = word.split(":", 1)[1]  # PowerShell's `-Path:.git/config`
        path = _as_path(word, base)
        plain = word and not word.startswith("-") and "://" not in word and not word.startswith("/dev/")
        if path is None and plain and word.lower() not in ("nul", "$null"):
            path = os.path.normpath(os.path.join(base, word))
        if path:
            found.append(path)
    return found


# git's own settings: a command that writes them plants what the history then runs, without naming `.git`.
_GIT_TAKES = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"})
_CONFIG_TAKES = frozenset({"-f", "--file", "--blob", "--type", "--default", "--comment", "--value"})
_CONFIG_WRITES = frozenset({"--add", "--unset", "--unset-all", "--replace-all", "--rename-section", "--remove-section", "-e", "--edit"})
_CONFIG_READS = frozenset({"--get", "--get-all", "--get-regexp", "--get-urlmatch", "--get-color", "--get-colorbool", "--list", "-l"})
_CONFIG_WRITE_VERBS = frozenset({"set", "unset", "rename-section", "remove-section", "edit"})
_CONFIG_READ_VERBS = frozenset({"get", "list"})
SYSTEM_SETTINGS = "git's settings for every user of this PC"


def _git_settings(words: list[str], base: str) -> str | None:
    """Where one git command writes git's own settings, or None when it writes none.

    `git config` that sets, adds, unsets, renames or edits a key, and `clone`, `init` or
    `submodule add` told to keep settings (`-c`, `--config`) or to copy hooks from a template
    (`--template`). Ordinary git work (commit, add, checkout, merge) writes no setting."""
    if _program(words[0]) != "git":
        return None
    where, git_dir, i = base, None, 1
    while i < len(words) and words[i].startswith("-"):
        flag, eq, value = words[i].partition("=")
        if not eq and flag in _GIT_TAKES and i + 1 < len(words):
            i += 1
            value = words[i]
        if flag == "-C":
            where = os.path.join(where, value)
        elif flag == "--git-dir":
            git_dir = os.path.join(where, value)
        i += 1
    if i >= len(words):
        return None
    verb, rest = words[i].lower(), words[i + 1:]
    if verb == "config":
        return _config_written(rest, where, git_dir)
    if verb == "submodule":
        if not rest or rest[0].lower() != "add":
            return None
        rest = rest[1:]
    elif verb not in ("clone", "init"):
        return None
    keeps = any(
        word in ("-c", "--config", "--template") or word.startswith(("--config=", "--template="))
        or (word.startswith("-c") and not word.startswith("--"))
        for word in rest
    )
    return os.path.normpath(where) if keeps else None


def _config_written(rest: list[str], where: str, git_dir: str | None) -> str | None:
    """Where `git config` with these words writes, or None when it only reads."""
    writes = reads = False
    target: str | None = None
    keys: list[str] = []
    j = 0
    while j < len(rest):
        word = rest[j]
        if word.startswith("-"):
            flag, eq, value = word.partition("=")
            if not eq and flag in _CONFIG_TAKES and j + 1 < len(rest):
                j += 1
                value = rest[j]
            if flag in ("-f", "--file"):
                target = os.path.normpath(os.path.join(where, value))
            elif flag == "--global":
                target = os.path.join(os.path.expanduser("~"), ".gitconfig")
            elif flag == "--system":
                target = SYSTEM_SETTINGS
            writes = writes or flag in _CONFIG_WRITES
            reads = reads or flag in _CONFIG_READS or flag.startswith("--show-")
        else:
            keys.append(word)
        j += 1
    if keys and keys[0].lower() in _CONFIG_WRITE_VERBS:
        writes = True
    elif keys and keys[0].lower() in _CONFIG_READ_VERBS:
        reads = True
    if not writes and (reads or len(keys) < 2):
        return None
    return target or os.path.normpath(os.path.join(git_dir or os.path.join(where, ".git"), "config"))


def _settings_written(args: Any, base: str) -> list[str]:
    command = args.get("command") if isinstance(args, dict) else None
    if not isinstance(command, str):
        return []
    return [place for place in (_git_settings(words, base) for words in _command_words(command)) if place]


def _real(path: str) -> str:
    """Where a path leads once links are followed. The path itself when that cannot be told."""
    try:
        return os.path.realpath(path)
    except (OSError, ValueError):
        return path


def outside(
    tool_name: Any,
    args: Any,
    *,
    base: str | None,
    resolve: Callable[[str], str],
    workspaces: Iterable[tuple[str, str]],
) -> Outside | None:
    """The first place outside its Workspace's folder that the call would change; else the first
    place in the folder's hidden history, or git's own settings, with `history` set.

    None when the call changes no file, when the work is in no Workspace, or when every place it
    names is inside the folder and outside its history. `base` is the folder the work runs in;
    `resolve` turns a path as a file tool names it into the whole path the tool would use.
    """
    if not base:
        return None
    if tool_name == "terminal":
        wholes = command_paths(args, base)
        histories = _history_places(args, base)
        settings = _settings_written(args, base)
    else:
        wholes = [resolve(path) for path in named_paths(tool_name, args)]
        histories, settings = wholes, []
    if not wholes and not histories and not settings:
        return None
    found = workspace_of(base, workspaces)
    if found is None:
        return None
    name, folder = found
    for whole in wholes:
        if not inside(whole, folder):
            return Outside(workspace=name, folder=folder, path=whole)
    for whole in histories:
        for spelled in (whole, _real(whole)):
            if in_history(spelled, folder):
                return Outside(workspace=name, folder=folder, path=spelled, history=True)
    if settings:
        return Outside(workspace=name, folder=folder, path=settings[0], history=True)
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
