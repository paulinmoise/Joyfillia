"""The hold on a Workspace's folder: work that is done in a Workspace changes files in its folder only.

It is a rule JoyBot applies to what it can read, not a wall. It reads the file tools (`write_file`
and `patch`), and a command for the terminal as far as the command itself names a place outside the
folder to change, or runs from one. What a program does once it is started is not seen here. The
page that explains the limit to the Owner says so.

A change outside the folder is not refused out of hand: the Owner is asked (see the guard). So is
a change inside the folder's hidden history (`.git`, at any depth) and a git command that writes
git's own settings: a setting or hook planted there makes any program that reads the history run
what it names, outside the guard. Reading the command is a tripwire for the history, not its wall
(ledger, 21 November 2026): a program the Agent writes and runs, or an archive unpacked into the
folder, is not seen here.

Work is "in a Workspace" when the folder it runs in is that Workspace's folder or inside it. Work
anywhere else (an Agent's standing conversation in the Owner's home folder, a Task in a scratch
folder) is not held. Work that runs in a copy of the folder (`.worktrees/<name>`, a team's worker)
is held to that copy: the folder itself and the other copies are outside it. For such work a git
command is also held when it can reach past the copy (`-C`, `--work-tree`, `--git-dir`, `GIT_DIR` or
`GIT_WORK_TREE` naming another place, `git worktree`, `git update-ref`, a branch forced, moved or
deleted, a push to a local path). What still gets past the reader is seen by the wall (`worker_wall`).
Both sides of every comparison are resolved first: a folder reached through a junction, a link, a
`subst` or mapped drive, or a short name is the same folder (review 018). Each place a call changes, a plain
relative one too, is judged by where it really leads, and a folder deleted or mirrored whole by the links below
it; where that cannot be told, it asks (brief 173). A junction swapped between this reading and the command's
run is not seen here: a program at Low can neither make one nor delete through one to an unlabelled folder.

The rule itself is pure. Where a path leads, and which folder the work runs in, are asked of
Hermes's own file tools, so that a path is read here exactly as the tool will read it.
"""

from __future__ import annotations

import contextvars
import fnmatch
import functools
import os
import re
import stat
import threading
import time
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from typing import Any, NamedTuple

from . import handed
from . import outside as sends
from .online import CREDITS_PROVIDER, CREDITS_TOKEN_ENV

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
        paths += dict.fromkeys((args["path"], args["path"].strip()))  # as given too: the engine trims nothing (228)
    if tool_name == "patch" and isinstance(args.get("patch"), str):
        text = args["patch"]
        paths += [found.strip() for found in _ONE_FILE.findall(text)]
        for old, new in _MOVED_FILE.findall(text):
            paths += [old.strip(), new.strip()]
    return [path for path in paths if path]


# `\\?\C:\…`, `//?/C:/…`, `\\.\C:\…` and `\??\C:\…` reach the same file as `C:\…`; `\\?\UNC\host\…` is
# `\\host\…` (brief 228, send-back 2: `\??\`, the system's own prefix, passed on as written).
_LONG_PATH = re.compile(r"^(?:[\\/]{2}[?.]|[\\/]\?\?)[\\/](UNC[\\/])?", re.IGNORECASE)


def _spelled(path: str) -> str:
    """One spelling to compare with, the way the computer compares paths."""
    long_path = _LONG_PATH.match(path)
    if long_path:
        path = ("\\\\" if long_path.group(1) else "") + path[long_path.end():]
    return os.path.normcase(os.path.normpath(path))


def inside(path: str, folder: str) -> bool:
    """Whether `path` is the folder or anywhere in it. Both are whole paths."""
    inner, outer = _spelled(path), _spelled(folder)
    if inner == outer:
        return True
    return inner.startswith(outer.rstrip("\\/") + os.sep)


_SHORT_NAME = re.compile(r"git~\d+")
# A pattern that also takes these is aimed at every hidden name (`.*`, `.[a-z]*`), not at `.git`.
_ANY_HIDDEN = (".a", ".x")


def _history_name(part: str) -> bool:
    """Whether one part of a path names a hidden history. Windows reaches `.git` by `.GIT`, `.git.`,
    `.git ` and `.git::$INDEX_ALLOCATION` too, and by its short name `GIT~1`; a shell pattern aimed
    at it (`.g*`) may reach it as well. `.gitignore` and `.github` are not it."""
    name = part.split(":", 1)[0].rstrip(". ").lower()
    if name == ".git" or _SHORT_NAME.fullmatch(name):
        return True
    if not (name.startswith(".") and any(mark in name for mark in "*?[")):
        return False
    return fnmatch.fnmatchcase(".git", name) and not any(fnmatch.fnmatchcase(probe, name) for probe in _ANY_HIDDEN)


def in_history(path: str, folder: str) -> bool:
    """Whether `path` is in a hidden history under the folder: some part of it below the folder is
    `.git`, at any depth (a copy's or a nested project's counts too). Both are whole paths."""
    if not inside(path, folder):
        return False
    below = _spelled(path)[len(_spelled(folder).rstrip("\\/")):]
    return any(_history_name(part) for part in re.split(r"[\\/]", below) if part)


# ── the notes folder and the skills (stage 4, phase 2) ─────────────────────────

NOTES = "brain"
"""The notes folder of a Workspace's folder, written from the Brain (see `notes_folder`)."""
NOTES_BESIDE = "Brain notes"
"""The notes folder where a `brain` of the Owner's own is already there."""
NOTES_MARK = ".joyfillia-notes"
"""The file that marks the notes folder, `brain` or `Brain notes`: the writer puts it in the one it writes."""
SKILLS = (".agents", ".hermes")
"""The folders whose `skills` folder the engine loads a folder's own skills from."""


def _marked(path: str) -> bool:
    return os.path.isfile(os.path.join(path, NOTES_MARK))


def notes_folder(folder: str) -> str:
    """The notes folder of a Workspace's folder, as a whole path: `Brain notes` once it holds the marker
    (Joyfillia writes there already: a marker appearing in `brain` does not move it), or while a `brain`
    without the marker is there (the Owner's own); else `brain`. While no `brain` is there, `brain` is
    it, so that nobody can make one first and push the notes aside."""
    first, beside = os.path.join(folder, NOTES), os.path.join(folder, NOTES_BESIDE)
    if _marked(beside) or (os.path.lexists(first) and not _marked(first)):
        return beside
    return first


def _notes_names(folder: str) -> set[str]:
    """The names of every folder of `folder` held as its notes: the notes folder, and any folder that
    holds the marker (both, when both do)."""
    names = {os.path.basename(notes_folder(folder))}
    names.update(name for name in (NOTES, NOTES_BESIDE) if _marked(os.path.join(folder, name)))
    return names


def _plain_name(part: str) -> str:
    """One part of a path as Windows reaches it: `brain.`, `brain ` and `brain::$INDEX_ALLOCATION` are `brain`."""
    return part.split(":", 1)[0].rstrip(". ").lower()


def _names(part: str, name: str, *, any_pattern: bool = False) -> bool:
    """Whether one part of a path can reach the folder `name`: in any case and Windows's spellings, by
    its short name (`BRAINN~1`, `AGENTS~1`), or by a shell pattern that takes it (`b*`, `?rain`, `[b]rain`,
    `*ain`, `.a*`). A bare `*` is aimed at everything, not at it, unless `any_pattern` (inside `.agents`,
    any pattern that takes `skills` is aimed at them)."""
    plain, wanted = _plain_name(part), name.lower()
    if plain == wanted:
        return True
    stem = re.sub(r"[ .]", "", wanted)
    if len(stem) > 8 or name.startswith(".") or " " in name:
        if re.fullmatch(re.escape(stem[:6]) + r"~\d+", plain):
            return True
    if not any(mark in plain for mark in "*?["):
        return False
    return (any_pattern or plain.strip("*") != "") and fnmatch.fnmatchcase(wanted, plain)


_MOST_PATH = 32768


def long_form(path: str) -> str:
    """`path` with Windows's 8.3 short names written long (`KIGALI~1\\AGENTS~1` is `Kigali Cakes\\.agents`):
    the long form of the longest part of it that exists, then the rest as written. Links are not
    followed. Elsewhere, or when no part of it can be read, the path itself."""
    if os.name != "nt" or "~" not in path or "\x00" in path:
        return path
    import ctypes

    head, rest = os.path.normpath(path), []
    while True:
        try:
            there = os.path.lexists(head)
        except (OSError, ValueError):
            return path
        if there:
            buffer = ctypes.create_unicode_buffer(_MOST_PATH)
            got = ctypes.windll.kernel32.GetLongPathNameW(head, buffer, _MOST_PATH)
            if not got or got >= _MOST_PATH:
                return path
            return os.path.join(buffer.value, *reversed(rest))
        parent, name = os.path.split(head)
        if not name or parent == head:
            return path
        rest.append(name)
        head = parent


def _below(path: str, folder: str) -> list[str]:
    """The parts of `path` below `folder`, either slash a separator. [] for the folder itself or a path outside it."""
    if not inside(path, folder):
        return []
    return [part for part in re.split(r"[\\/]", _spelled(path)[len(_spelled(folder).rstrip("\\/")):]) if part]


def _belows(path: str, folder: str) -> list[list[str]]:
    """The parts of `path` below `folder`, as written and with short names written long on both sides."""
    return [_below(path, folder), _below(long_form(path), long_form(folder))]


def in_notes(path: str, folder: str, *, named_by: str | None = None) -> bool:
    """Whether `path` is the notes folder of `folder` (a Workspace's folder or a copy of it), or in it,
    or is the marker in `brain` or `Brain notes` (always, even in an Owner's own `brain`), at any
    spelling. `named_by`: the Workspace's folder, whose notes name a copy's (a copy has no notes of its
    own). All are whole paths. A path that cannot be read (a NUL in it) is not: the history rule
    already holds it, and asks."""
    names = _notes_names(named_by or folder)
    for parts in _belows(path, folder):
        if parts and any(_names(parts[0], name) for name in names):
            return True
        if len(parts) >= 2 and any(_names(parts[0], name) for name in (NOTES, NOTES_BESIDE)) and _names(parts[1], NOTES_MARK):
            return True
    return False


def in_skills(path: str, folder: str) -> bool:
    """Whether `path` is in the skills of `folder` or of a folder in it (a copy, a nested project):
    `.agents/skills` or `.hermes/skills` at any depth, or `.agents` or `.hermes` itself, at any
    spelling. Both are whole paths. A path that cannot be read (a NUL in it) is taken as in them."""
    if "\x00" in path:
        return True
    for parts in _belows(path, folder):
        for at, part in enumerate(parts):
            if any(_names(part, name) for name in SKILLS):
                if at + 1 == len(parts) or _names(parts[at + 1], "skills", any_pattern=True):
                    return True
    return False


_GITDIR = re.compile(r"^gitdir:\s*(.+?)\s*$", re.MULTILINE)


def _moved_histories(path: str, folder: str) -> list[str]:
    """Where the `.git` files of the folder, and of each folder between it and `path`, say the
    history really is (`git init --separate-git-dir`, a copy), when that is inside the folder."""
    found: list[str] = []
    here = os.path.normpath(folder)
    below = _spelled(path)[len(_spelled(folder).rstrip("\\/")):]
    for part in [""] + [part for part in re.split(r"[\\/]", below) if part][:-1]:
        here = os.path.join(here, part) if part else here
        try:
            with open(os.path.join(here, ".git"), encoding="utf-8", errors="replace") as file:
                pointer = _GITDIR.search(file.read(4096))
        except (OSError, ValueError):
            continue  # no `.git` file here: none, a folder, or a name that cannot be read (held by `_history_at`)
        if pointer:
            target = os.path.normpath(os.path.join(here, pointer.group(1)))
            if inside(target, folder):
                found.append(target)
    return found


def _history_at(path: str, folder: str) -> bool:
    """Whether `path` is in the folder's hidden history, by its name or where a `.git` file points.
    A path that cannot be read (a NUL in it) is taken as in it: it is held, never let through."""
    if "\x00" in path or in_history(path, folder):
        return True
    return inside(path, folder) and any(inside(path, moved) for moved in _moved_histories(path, folder))


def workspace_of(base: str, workspaces: Iterable[tuple[str, str]]) -> tuple[str, str] | None:
    """The (name, folder) of the Workspace the folder `base` belongs to: the closest one that holds it."""
    holding = [(name, folder) for name, folder in workspaces if folder and inside(base, folder)]
    return max(holding, key=lambda found: len(_spelled(found[1])), default=None)


COPIES = ".worktrees"
"""Where the copies of a Workspace's folder are kept, inside it (see `history_copies`)."""


def held_to(base: str, folder: str) -> str:
    """The folder that work running in `base` is held to, inside the Workspace's `folder`: the copy
    it runs in when it runs in one (`<folder>/.worktrees/<name>`), else the folder itself. A worker
    reads and changes only its own copy: the folder and another worker's copy are outside it."""
    if not inside(base, folder):
        return folder
    parts = os.path.relpath(os.path.normpath(base), os.path.normpath(folder)).split(os.sep)
    if len(parts) >= 2 and os.path.normcase(parts[0]) == os.path.normcase(COPIES) and parts[1] not in ("", ".", ".."):
        return os.path.join(folder, parts[0], parts[1])
    return folder


_SESSION_COPY = re.compile(r"session-[0-9a-f]{8}")
"""The name of a copy made for a Session (`session_copies`), as the add-on makes it."""


def session_copy(base: str, workspaces: Iterable[tuple[str, str]]) -> str | None:
    """The copy made for a Session that work running in `base` is in, by its path alone; None for
    any other place. Whether git lists it as the folder's copy is asked by `session_copies`.

    Taken only when the copy's name, as it is on disk, is a Session copy's name, and the same name is
    written in `base` itself: a name in other capitals, with a trailing dot or space that Windows
    drops, or a junction named like one copy that leads to another, is not taken. A team worker's
    copy (`mission-<n>-<n>`) never is."""
    if not base:
        return None
    real = _real(base)
    found = workspace_of(real, [(name, _real(folder)) for name, folder in workspaces if folder])
    if found is None:
        return None
    copy = held_to(real, found[1])
    if _same_place(copy, found[1]):
        return None
    name = os.path.basename(copy)
    written = [part for part in re.split(r"[\\/]+", base) if part]
    if not _SESSION_COPY.fullmatch(name) or name not in written:
        return None
    return copy


def refusal_text(name: str, folder: str, path: str) -> str:
    return (
        f'JoyBot: this work is in the Workspace "{name}", whose folder is {folder}. '
        f"{path} is outside that folder, so it is not changed from here. "
        "Tell the Owner what you wanted to change and where; do not try another way to change it."
    )


SKILLS_HEADLINE = "An Agent wants to change the skills of this folder"
ELSEWHERE_HEADLINE = "An Agent wants to change a Workspace's folder from outside it"
"""The first line of the card for a change in a folder's skills."""
SYSTEM_SETTINGS = "git's settings for every user of this PC"
# Whose git settings a change to the history reaches, as the Owner is told.
_WHAT = {"folder": "the hidden history of this folder", "you": "git's settings for you", "everyone": SYSTEM_SETTINGS}


@dataclass(frozen=True)
class Outside:
    """A call that would change something outside the folder of the Workspace its work is in, or,
    with `history`, the folder's hidden history or git's own settings."""

    workspace: str   # the Workspace's name
    folder: str      # its folder
    path: str        # the first place the call names that is held, as a whole path
    history: bool = False  # the place is in the folder's hidden history, or git's own settings, instead
    whose: str = "folder"  # for `history`: "folder", or git's settings for "you" or for "everyone"
    reach: bool = False    # work held to its copy: `path` is a command that can reach past the copy, or why it is held
    notes: bool = False    # `path` is in the notes folder: refused, never asked (stage 4, phase 2)
    skills: bool = False   # `path` is in the folder's skills: the Owner is asked, as for the history
    elsewhere: bool = False  # the work runs outside that Workspace: a Member's change there (brief 196, `own_places`)
    why: str = ""          # brief 173: "shared" (a file with a second name), "too large" (a tree not checked in
                           # time for links), "slow" (the reading of the call not done in time); "" outside

    def headline(self) -> str:
        """The first thing the Owner reads on the card: what this is. '' for a change outside the folder."""
        if self.skills:
            return SKILLS_HEADLINE
        if self.elsewhere:
            return ELSEWHERE_HEADLINE
        if self.why in _WHY:
            return _WHY[self.why][0]
        return f"An Agent wants to change {_WHAT[self.whose]}" if self.history else ""

    def refusal(self) -> str:
        if self.notes:
            return (
                f'JoyBot: {self.path} is in the notes of the Workspace "{self.workspace}". Joyfillia writes those '
                "notes from the Brain, so an Agent does not change them. To record something, use brain_remember; "
                "to read a note, use read_file; do not try another way to change the notes."
            )
        if self.skills and self.elsewhere:
            return (
                f'JoyBot: the Agents of the Workspace "{self.workspace}", whose folder is {self.folder}, read '
                f"{self.path} as instructions, so it is not changed without the Owner. Tell the Owner what you wanted "
                "to change there and why; do not try another way to change it."
            )
        if self.elsewhere:
            return (
                f'JoyBot: {self.path} is in the folder of the Workspace "{self.workspace}", or holds it, and this work '
                "does not run in that Workspace, so it is not changed without the Owner. Tell the Owner what you "
                "wanted to change there and why; do not try another way to change it."
            )
        if self.skills:
            return (
                f'JoyBot: this work is in the Workspace "{self.workspace}", whose folder is {self.folder}. '
                f"{self.path} is in that folder's skills, which Agents read as instructions, so it is not changed "
                "from here without the Owner. Tell the Owner what you wanted to change there and why; do not try "
                "another way to change it."
            )
        if self.reach:
            return (
                f"JoyBot: this work runs in its own copy of the Workspace's folder, {self.folder}. "
                f"{self.path}: that can change the folder itself or another worker's copy, so it is not done "
                "from here. Work only inside your copy, and tell the Owner what you wanted to do; do not try another way."
            )
        if self.history:
            what = {
                "folder": f"{self.path} is in the hidden history of that folder, so it is",
                "you": f"{self.path} holds git's settings for you, so it is",
                "everyone": "Git's settings for every user of this PC are",
            }[self.whose]
            return (
                f'JoyBot: this work is in the Workspace "{self.workspace}", whose folder is {self.folder}. '
                f"{what} not changed from here without the Owner. Tell the Owner what you wanted to "
                "change there and why; do not try another way to change it."
            )
        if self.why in _WHY:
            return (
                f'JoyBot: this work is in the Workspace "{self.workspace}", whose folder is {self.folder}. '
                f"{_WHY[self.why][1].format(path=self.path)} So it is not done from here without the Owner. "
                "Tell the Owner what you wanted to change and where; do not try another way to change it."
            )
        return refusal_text(self.workspace, self.folder, self.path)

    def explained(self) -> str:
        """For the Owner, on the card that asks, under the headline."""
        if self.skills and self.elsewhere:
            return (
                f'{self.path}\nThe Agents of the Workspace "{self.workspace}", whose folder is {self.folder}, read it '
                "as instructions. The work does not run in that Workspace."
            )
        if self.elsewhere:
            return (
                f'{self.path}\nThat is in the folder of the Workspace "{self.workspace}", {self.folder}, or holds it. '
                "The work does not run in that Workspace."
            )
        if self.skills:
            return (
                f'{self.path}\nThis work is in the Workspace "{self.workspace}", whose folder is {self.folder}. '
                "A skill there is read by Agents as instructions."
            )
        if self.reach:
            return (
                f'This work runs in its own copy of the Workspace "{self.workspace}"\'s folder: {self.folder}. '
                f"{self.path}: that can change the folder itself or another worker's copy."
            )
        if self.history:
            when = "the history is read" if self.whose == "folder" else "git is used"
            shown = "" if self.path == SYSTEM_SETTINGS else self.path + "\n"
            return (
                f'{shown}This work is in the Workspace "{self.workspace}", whose folder is {self.folder}. '
                f"A change there can make a program run the next time {when}."
            )
        said = _WHY[self.why][1].format(path=self.path) if self.why in _WHY else f"{self.path} is outside that folder."
        return f'This work is in the Workspace "{self.workspace}", whose folder is {self.folder}. {said}'


# The hold's own words for a card that is not about a place outside the folder (brief 173): headline, sentence.
_WHY = {
    "shared": ("An Agent wants to change a file shared with other folders",
               "{path} is shared with other folders, so changing it here changes it there."),
    "too large": ("An Agent wants to change a folder too large to check for links",
                  "{path} is too large to check for links that lead outside that folder in the time there is."),
    "slow": ("An Agent wants a change JoyBot could not check in time",
             "Where {path} leads could not be checked in time."),
}


# Programs that change or remove what they are pointed at. A command that names a place outside
# the folder is held only when one of these, or a redirect, is what points there: reading is not held.
_CHANGERS = frozenset({
    "rm", "del", "erase", "rmdir", "rd", "mv", "move", "cp", "copy", "xcopy", "robocopy", "mkdir", "md",
    "touch", "tee", "ln", "mklink", "chmod", "chown", "truncate", "dd", "install", "rsync", "tar", "unzip",
    "sed", "ren", "rename", "remove-item", "ri", "set-content", "add-content", "ac", "out-file",
    "new-item", "ni", "move-item", "mi", "copy-item", "cpi", "rename-item", "rni", "clear-content", "clc",
    "tee-object", "export-csv", "epcsv", "set-item", "si",
})
# Programs that read one place and write another: every word is read for the history only, so
# that reading an archive or a file from outside the folder is not held as a change outside it.
_HISTORY_WRITERS = frozenset({"certutil", "expand-archive"})
# Programs that move the work itself to another folder: what follows them runs there.
_MOVERS = frozenset({"cd", "chdir", "pushd", "set-location", "sl"})
# Programs that read their first places and write to the last only: for the history, a copy out of it is free.
_COPIERS = frozenset({"cp", "copy", "xcopy", "robocopy", "copy-item", "cpi", "rsync", "install"})
# Programs that write only where an option of theirs says (case counts: `curl -O` names no file).
_OUTPUT_OPTIONS = {
    "curl": frozenset({"-o", "--output", "--output-dir", "-D", "--dump-header", "-c", "--cookie-jar"}),
    "wget": frozenset({"-O", "--output-document", "-o", "--output-file", "-P", "--directory-prefix"}),
    "7z": frozenset({"-o"}), "7za": frozenset({"-o"}), "7zr": frozenset({"-o"}),
    "rsync": frozenset({"--link-dest"}),  # each file it links there shares that file: a write reaches it
}
_OUTFILE = frozenset({"invoke-webrequest", "iwr", "invoke-restmethod", "irm", "curl", "wget"})  # PowerShell's -OutFile
# Option values that only leave something out (`--exclude .git`), read for the history as no place.
_EXCLUDING = frozenset({"--exclude", "--exclude-dir", "-exclude"})
_SEPARATORS = ";\n|&()`"
_REDIRECT = re.compile(r"^(?:\d|&|\*)?>>?[|&]?")
_AN_ARROW_SO_FAR = re.compile(r"^(?:\d|\*)?>>?$")
_BEFORE_AN_ARROW = re.compile(r"^(?:\d|\*)?>?$")
_PARENTHESISED = re.compile(r"""\(\s*("[^"]*"|'[^']*')\s*\)""")
_DRIVE = re.compile(r"^[A-Za-z]:[\\/]")
_BASH_DRIVE = re.compile(r"^/([A-Za-z])/(.*)$")
_HOME_NAMES = ("~", "$HOME", "${HOME}", "%USERPROFILE%", "$env:USERPROFILE", "%APPDATA%", "$env:APPDATA",
               "%LOCALAPPDATA%", "$env:LOCALAPPDATA", "%TEMP%", "$env:TEMP", "$TMPDIR")
_HOME_ITSELF = ("~", "$HOME", "${HOME}", "%USERPROFILE%", "$env:USERPROFILE")  # each spells the home folder itself


POSIX, CMD, POWERSHELL = "a POSIX shell's line", "Windows' command line", "a PowerShell line"
"""The shells a command line is read as: the engine's terminal (bash, on Windows too) and what it hands a line to."""
_POSIX_SHELLS = frozenset({"bash", "sh", "zsh", "dash"})
_ESCAPE = {POSIX: "\\", POWERSHELL: "`"}
"""Each shell's own sign that keeps the next character as it is (review 202, round 4, finding 1): a POSIX shell's
backslash (a space too: `Kigali\\ Cakes`; a line end: the line goes on), PowerShell's backtick. In cmd and
PowerShell a backslash is a path's sign and keeps nothing. cmd's caret is left in the word as it was: the hold on a
folder asks for a word that has one (`_REWRITTEN`); `own_places` reads `bra^in` as written (step 2)."""
_KEPT_IN_QUOTES = '"\\$`'
"""What a backslash keeps inside a POSIX shell's double quotes: these and a line end (which it takes away)."""


def _command_words(text: str, shell: str = POSIX) -> list[list[str]]:
    """A command line as commands, each a list of words (`_signed_words`)."""
    return [words for words, _before, _after in _signed_words(text, shell)]


def _signed_words(text: str, shell: str = POSIX) -> list[tuple[list[str], str, str]]:
    """A command line as commands, each a list of words as the shell gives them, with the signs before and after
    it (`_both_readings`)."""
    return [(words, before, after) for words, _written, _posix, before, after in _both_readings(text, shell)]


def _sign(gap: str) -> str:
    """The signs between two commands as the shell reads them: a line end after `&&`, `||` or `|` goes on."""
    return re.sub(r"(?<=[&|])\n+", "", gap)


def _both_readings(text: str, shell: str = POSIX) -> list[tuple[list[str], list[str], list[str], str, str]]:
    """A command line as commands, each a list of words with the signs that stand before it and after it (`&&`,
    `;`, a line end, `||`, `|`, `&`, a bracket; '' at the line's start and end: brief 230, where a move is certain).
    Quotes are honoured, and each shell's own sign that keeps the next character (`_ESCAPE`); nothing is run.

    An arrow starts a word of its own (`x>file` is `x` and `>file`), and a quoted path in
    parentheses (`(".git/config")`) is read as that path, not as a command of its own. A POSIX backslash before
    a sign that is no letter keeps that sign in the word (a space, a quote, an arrow); before a letter both are
    kept, as the path's own sign of a Windows path written in bash (`C:\\Users`; bash would drop it: step 2). A POSIX
    comment ends at its line's end whatever its last character (review 202, round 5), and its words are a command of
    their own, `#` its program: still read as names, never the arguments of the command before it (brief 230).

    Each command comes three times over: its words as read above; as they are written (quotes taken off, every
    backslash kept: how a Windows program is handed them, and how `main` read them); and as a POSIX shell gives
    them, every backslash it takes taken (`C:\\Users` is `C:Users`: bash runs the engine's terminal on Windows too).
    The two last differ where the shell takes a backslash away, and may then place a word apart (the send-backs from
    Windows of brief 230: both readings are judged, the stricter answer kept; `readings`)."""
    commands: list[tuple[list[str], list[str], list[str], str]] = []
    gap = ""  # the signs since the command before ended
    words: list[str] = []
    word: list[str] = []
    written: list[str] = []  # the same words as written
    raw: list[str] = []
    posix: list[str] = []  # and as a POSIX shell gives them
    plain: list[str] = []
    quote = ""
    started = False
    comment = False  # a POSIX `#` that begins a word: its quotes and its backslash are plain, and its line ends it
    escape = _ESCAPE.get(shell, "")
    line = _PARENTHESISED.sub(r" \1 ", text)
    at, end = 0, len(line)
    while at < end:
        ch = line[at]
        at += 1
        # Only a word of three characters or fewer can be an arrow so far: a longer one is never joined
        # here, so a long word costs its length, not its square (brief 085).
        short = "".join(word) if len(word) <= 3 else None
        if ch == "#" and shell == POSIX and not quote and not started:
            if words and not comment:
                commands.append((words, written, posix, gap))  # `cp a.txt b # x`: the target is `b` (review 221)
                words, written, posix, gap = [], [], [], "#"
            comment = True
        elif ch == "\n":
            comment = False
        if comment and (ch == escape or ch in "'\""):
            word.append(ch)  # its words are still read, as any other: what the comment names is not hidden either
            raw.append(ch)
            plain.append(ch)
            started = True
            continue
        if ch == escape and at < end and quote != "'":
            following = line[at]
            if shell == POSIX and (following == "\n" or line[at:at + 2] == "\r\n"):
                at += 1 if following == "\n" else 2  # a line that goes on: one command
                continue
            if shell == POSIX and quote == '"' and following not in _KEPT_IN_QUOTES:
                word.append(ch)  # `"a\\b"` keeps both
                raw.append(ch)
                plain.append(ch)
                continue
            if shell == POSIX and not quote and following.isalnum():
                word.append(ch)  # `C:\\Users`: a path's sign (see above)
                raw.append(ch)
                continue
            at += 1
            word.append(following)
            raw += [ch, following] if ch == "\\" else [following]
            plain.append(following)
            started = True
            continue
        if quote:
            if ch == quote:
                quote = ""
            else:
                word.append(ch)
                raw.append(ch)
                plain.append(ch)
        elif ch in "'\"":
            quote, started = ch, True
        elif ch == ">" and not (short is not None and _BEFORE_AN_ARROW.match(short)):
            words.append("".join(word))  # `x>file`: the arrow begins a word of its own
            written.append("".join(raw))
            posix.append("".join(plain))
            word, raw, plain, started = [ch], [ch], [ch], True
        elif ch in "|&" and started and short is not None and _AN_ARROW_SO_FAR.match(short):
            word.append(ch)  # `>|`, `>&`, `2>&1` are one arrow
            raw.append(ch)
            plain.append(ch)
        elif ch in " \t\r" or ch in _SEPARATORS:
            if started:
                words.append("".join(word))
                written.append("".join(raw))
                posix.append("".join(plain))
            word, raw, plain, started = [], [], [], False
            if ch in _SEPARATORS and words:
                commands.append((words, written, posix, gap))
                words, written, posix, gap = [], [], [], ch
            elif ch in _SEPARATORS:
                gap += ch
        else:
            word.append(ch)
            raw.append(ch)
            plain.append(ch)
            started = True
    if started:
        words.append("".join(word))
        written.append("".join(raw))
        posix.append("".join(plain))
    if words:
        commands.append((words, written, posix, gap))
        gap = ""
    after = [before for *_read, before in commands[1:]] + [gap]
    return [(words, written, posix, _sign(before), _sign(sign))
            for (words, written, posix, before), sign in zip(commands, after)]


# The program a word names, and what a command hands to another shell or program: one reader (`handed.py`, brief 184).
_program = handed.program


# ── what a command runs, past what stands in front of it ─────────────────────

_GIT_PLACE = re.compile(r"^(?:\$env:)?(GIT_DIR|GIT_WORK_TREE|GIT_CONFIG\w*)=(.*)$", re.IGNORECASE)
_GIT_PLACE_NAME = re.compile(r"^\$env:(GIT_DIR|GIT_WORK_TREE|GIT_CONFIG\w*)$", re.IGNORECASE)
_MAX_DEPTH = handed.MAX_DEPTH


@dataclass(frozen=True)
class _Command:
    words: list[str]     # from the program on
    fed: bool = False    # `xargs` hands it more words, which cannot be read here
    named: tuple[str, ...] = ()  # places a GIT_DIR or GIT_CONFIG… given with it names
    known: tuple[tuple[tuple[str, str], tuple[str, ...]], ...] = ()  # its line's variables, as far as certain (`handed.settled`)
    defined: bool = False  # a line a command only defines, run later when it is called (`handed.Read.defined`)
    top: bool = False    # written in the line itself, not handed to a shell or read through a program before it
    plain: bool = False  # and its program as written: nothing before it looked past (`sudo`, `X=1`, `builtin`)
    before: str = ""     # the signs before it and after it (`_signed_words`)
    after: str = ""
    # Where a POSIX shell gives its words otherwise than they are written: (as the shell gives them, as written),
    # each read through as `words` is (`_both_readings`, `readings`); the command as written beside it has them too.
    shown: tuple[tuple[str, ...], ...] = ()

    @property
    def bent(self) -> bool:
        return bool(self.shown)


def readings(command: _Command, windows: bool) -> tuple[tuple[str, ...], ...]:
    """The words a command may be read as where it runs, one each where they agree: as a POSIX shell gives them
    (bash runs the engine's terminal, on Windows too: `tools/environments/local.py`), and on Windows as written as
    well, where a backslash is a path's sign (`cd C:\\Users\\x` is that folder there, bash's `C:Usersx` beside it).
    Elsewhere a word as written is not one the shell ever leads to: its backslashes are the shell's own signs. The
    send-backs from Windows of brief 230: a move is placed by each reading, none of them a place that cannot be
    told, and is certain where it is by each."""
    if not command.shown:
        return (tuple(command.words),)
    return tuple(dict.fromkeys(command.shown if windows else command.shown[:1]))


def _named(words: list[str]) -> tuple[str, ...]:
    named = [found.group(2) for word in words if (found := _GIT_PLACE.match(word))]
    if len(words) >= 3 and _GIT_PLACE_NAME.match(words[0]) and words[1] == "=":
        named.append(words[2])  # PowerShell's `$env:GIT_DIR = '.git'`
    return tuple(named)


def _looked_through(words: list[str], here: str | None = None) -> _Command:
    """The command from the program on: past `NAME=value`, `sudo`, `env`, `xargs`, `wsl`,
    `Start-Process` and the like (`handed.read`)."""
    read = handed.read(words, here)
    return _Command(words=read.words, fed=read.fed, named=_named(words))


def _commands(text: str, depth: int = 0, here: str | None = None, shell: str = POSIX) -> list[_Command]:
    """Every command a command line runs, the ones it hands to another shell or program (`cmd /c`, `bash -c`,
    `powershell -Command`, a script, an `npm run`: `handed.read`) included, each line read as its own shell reads it
    (`_command_words`, `shell_of`). `here`: the folder it runs in."""
    # The rules of one step read its line several times (send back 2 of brief 085, time): kept for that step only,
    # since a script it runs may change before the next (review 199).
    return list(handed.remembered(("folder", text, depth, here, shell),
                                  lambda: tuple(_read_commands(text, depth, here, shell))))


def shell_of(program: str) -> str:
    """How the line a shell is handed is read: cmd's, PowerShell's, or a POSIX shell's."""
    return POSIX if program in _POSIX_SHELLS else POWERSHELL if program in handed._POWERSHELLS else CMD


def _read_commands(text: str, depth: int, here: str | None, shell: str = POSIX) -> list[_Command]:
    """Each command carries its line's variables as far as they are certain (`handed.settled`): a name set once,
    plainly, before it. A line handed on starts with none of the line that handed it, and reads its own: a value is
    put in place only when it is certain, whatever else asks (send back 1 of brief 184, review 199). A line handed
    to `cmd` or PowerShell is read with that shell's signs; any other with a POSIX shell's (review 202, round 4)."""
    found: list[_Command] = []
    plan = handed.settled(text)
    known = dict(plan.start)
    signed = _both_readings(text, shell)
    sets = handed.git_sets(words for words, *_rest in signed)
    for words, written, posix, before, after in signed:
        known_here = tuple(known.items())
        lines: dict[tuple[str, str], bool] = {}  # each line it hands on, read once: True where it only defines it
        shown = tuple(tuple(handed.read(one, here, files=False, line=sets).words)
                      for one in (posix, written)) if posix != written else ()
        # As read, then as written where that differs: the second is never a move of the line's own (`top`), and
        # judged as any other (the send-back from Windows of brief 230).
        for one, first in ((words, True), (written, False)) if written != words else ((words, True),):
            read = handed.read(one, here, line=sets)
            command = _Command(words=read.words, fed=read.fed, named=_named(one), known=known_here,
                               top=first and depth == 0, plain=first and depth == 0 and read.words[:1] == one[:1],
                               before=before, after=after, shown=shown)
            if command.words or command.named:
                found.append(command)
            if depth < _MAX_DEPTH:
                program = handed.program(read.words[0]) if read.words else ""
                inner = shell_of(program) if program in handed.SHELLS else POSIX
                for line in read.lines:
                    lines.setdefault((line, inner), line in read.defined)
        known = {**known, **handed.sets(words, plan)}
        for (line, inner), defined in lines.items():
            inside = _commands(line, depth + 1, here, inner)
            found += [replace(one, defined=True) for one in inside] if defined else inside
    return found


def _command_text(args: Any) -> str:
    command = args.get("command") if isinstance(args, dict) else None
    return command if isinstance(command, str) else ""


# ── the places a command changes ─────────────────────────────────────────────


def _as_path(word: str, base: str) -> str | None:
    """The whole path a word of a command names, or None when the word is not a path that can be
    told to lead somewhere: a plain word, a switch, a web address."""
    if not word or "://" in word or word.startswith("/dev/"):  # `nul`, `$null`: a file, a name in bash (brief 335)
        return None
    for name in _HOME_NAMES:
        if word == name or word.startswith((name + "/", name + "\\")):
            home = os.path.expanduser("~")
            return os.path.normpath(home + word[len(name):]) if name in ("~", "$HOME", "${HOME}") else os.path.normpath(home)
    drive = _BASH_DRIVE.match(word)
    if drive and os.name == "nt":
        return os.path.normpath(f"{drive.group(1).upper()}:/{drive.group(2)}")
    if _DRIVE.match(word) or word.startswith(("\\\\", "//?/", "//./")):
        return os.path.normpath(word)
    if word.startswith("/"):
        # `/S` and `/MIR` are switches of Windows's own commands; `/tmp/x` and `/etc` are places.
        return os.path.normpath(word) if "/" in word[1:] or (len(word) > 3 and word[1:].islower()) else None
    if word in ("..",) or word.startswith(("../", "..\\")) or "/../" in word or "\\..\\" in word:
        return os.path.normpath(os.path.join(base, word))
    return None


def _value_of(word: str) -> str:
    """`--target=x` and `-Path=x` name `x`."""
    return word.split("=", 1)[-1] if word.startswith("-") and "=" in word else word


def _pointed(words: list[str]) -> list[tuple[str, bool]]:
    """Each word after the program, in order, marked True when it follows an arrow."""
    found: list[tuple[str, bool]] = []
    redirected = False
    for index, word in enumerate(words):
        cut = _REDIRECT.sub("", word)
        if cut != word:
            # `> file` and `>file`: what follows the arrow is written to.
            redirected = cut == ""
            if cut:
                found.append((cut, True))
            continue
        if redirected:
            found.append((_value_of(word), True))
        elif index:
            found.append((word, False))
        redirected = False
    return found


def _writes_every_word(program: str, words: list[str], *, history: bool = False) -> bool:
    """Whether every word given to the program is a place it may change."""
    if program in _CHANGERS or program in _MOVERS or (history and program in _HISTORY_WRITERS):
        return True
    if program == "link" or (program == "fsutil" and any(word.lower() == "hardlink" for word in words[1:])):
        return True  # a hard link: the file it is made from changes whenever the link is written
    if program == "perl":
        # `-i`, `-pi`, `-i.bak` edit in place; `-M` and `-I` take a module or a folder.
        return any(re.match(r"^-[A-Za-z]*i", word) and not word.startswith(("-M", "-m", "-I")) for word in words[1:])
    if program in ("awk", "gawk"):
        return "inplace" in (word.lower() for word in words[1:])
    return False


def _option_values(program: str, words: list[str]) -> list[str]:
    """The places a program writes because an option of its own names them."""
    found: list[str] = []
    options = _OUTPUT_OPTIONS.get(program, frozenset())
    for index, word in enumerate(words[1:], 1):
        following = words[index + 1] if index + 1 < len(words) else ""
        name, eq, value = word.partition("=")
        if name in options and name.startswith("--"):
            found.append(value if eq else following)
        elif word in options:
            found.append(following)
        elif not word.startswith("--") and any(len(option) == 2 and word.startswith(option) and len(word) > 2 for option in options):
            found.append(word[2:])  # `-o.git/x`
        elif program in _OUTFILE and word.startswith("-"):
            name, colon, value = word.partition(":")
            if len(name) >= 4 and "-outfile".startswith(name.lower()):
                found.append(value if colon else following)
        if program == "dd" and word.lower().startswith("of="):
            found.append(word[3:])
    return found


def _changed_words(words: list[str]) -> list[str]:
    """The words of one command that name what it changes or runs from: what follows an arrow,
    what a changing program (or one that moves the work) is pointed at, and what a writing option names."""
    program = _program(words[0])
    every = _writes_every_word(program, words)
    found = [word if arrow else _value_of(word) for word, arrow in _pointed(words) if arrow or every]
    return found + _option_values(program, words)


def _not_excluded(given: list[str]) -> list[str]:
    """The words without the values of options that only leave something out (`--exclude .git`, `/XD .git`)."""
    found: list[str] = []
    skip = robocopy_list = False
    for word in given:
        lowered = word.lower()
        if skip:
            skip = False
            continue
        if robocopy_list:
            if not re.match(r"^/[A-Za-z]+(:\S*)?$", word):
                continue
            robocopy_list = False
        if lowered in ("/xd", "/xf"):
            robocopy_list = True
            continue
        name = re.split(r"[=:]", lowered, maxsplit=1)[0]
        if name in _EXCLUDING:
            skip = name == lowered
            continue
        found.append(word)
    return found


def _copy_targets(program: str, given: list[str]) -> list[str]:
    """Where a copying program writes: its destination, not what it copies from."""
    loose: list[str] = []
    index = 0
    while index < len(given):
        word = given[index]
        lowered = word.lower()
        name, colon, _value = lowered.partition(":")
        if program in ("copy-item", "cpi") and word.startswith("-"):
            if len(name) >= 5 and "-destination".startswith(name):
                return [word.split(":", 1)[1] if colon else (given[index + 1] if index + 1 < len(given) else "")]
            index += 1 if name in ("-recurse", "-force", "-container", "-passthru") else 2
            continue
        # `-t site`, `-rt site`, `-tsite`, `--target-dir=site` (cp, mv, install); rsync's `-t` keeps times.
        glued = clustered(word, "tS") if program in ("cp", "install") else None  # `-S` takes a suffix
        if glued and glued[0] == "t":
            return [glued[1] or (given[index + 1] if index + 1 < len(given) else "")]
        if glued:  # `-fSt`: the suffix "t", never a `-t`
            index += 1 if glued[1] else 2
            continue
        if (program != "rsync" and re.fullmatch(r"-[A-Za-z]*t", word)) or _long(lowered, "--target-directory"):
            return [word.split("=", 1)[1] if "=" in word else (given[index + 1] if index + 1 < len(given) else "")]
        is_switch = word.startswith("-") or (program in ("copy", "xcopy", "robocopy") and re.match(r"^/[A-Za-z0-9]+(:\S*)?$", word))
        if not is_switch:
            loose.append(word)
        index += 1
    if program in ("robocopy", "copy-item", "cpi"):
        return loose[1:2]
    return loose[-1:] if len(loose) >= 2 else []


def _hard_links(program: str, words: list[str]) -> bool:
    """Whether a copy makes hard links instead (`cp -l`, `cp --link`, `cp -al`): what it copies from then
    changes whenever what it made is written, so it is a place it changes, not one it reads."""
    return program == "cp" and any(word == "--link" or re.match(r"^-[A-Za-z]*l[A-Za-z]*$", word) for word in words[1:])


def _history_words(words: list[str]) -> list[str]:
    """The words of one command that may lead into the history: as `_changed_words`, but a copy is
    judged by where it writes and an excluding option's value is no place."""
    program = _program(words[0])
    pointed = _pointed(words)
    arrows = [word for word, arrow in pointed if arrow]
    every = _writes_every_word(program, words, history=True)
    given = _not_excluded([word for word, arrow in pointed if not arrow]) if every else []
    if program in _COPIERS and not _hard_links(program, words):
        given = _copy_targets(program, given)
    return arrows + [_value_of(word) for word in given] + _option_values(program, words)


def _workdir(args: dict, base: str) -> str | None:
    workdir = args.get("workdir")
    if not isinstance(workdir, str) or not workdir.strip():
        return None
    return os.path.normpath(workdir.strip() if os.path.isabs(workdir.strip()) else os.path.join(base, workdir.strip()))


def command_paths(args: Any, base: str) -> list[str]:
    """The places a terminal command would change or run from, as whole paths, as far as the
    command itself says. [] when it names none. Reading from a place is not counted."""
    if not isinstance(args, dict):
        return []
    found = [_workdir(args, base)] if _workdir(args, base) else []
    for command in _commands(_command_text(args), here=handed.working_folder(args, base)):
        if command.words:
            found += [path for path in (_as_path(word, base) for word in _changed_words(command.words)) if path]
    return found


@dataclass(frozen=True)
class _Place:
    """One place a command changes, as a whole path (brief 173)."""

    path: str
    tree: bool = False      # written or deleted whole, with everything below it
    pattern: bool = False   # written with a pattern (`*`, `?`, `[`)
    unknown: bool = False   # read from a folder a `cd` moved to that cannot be told: cannot be told either
    in_place: bool = False  # written in place: a second name of the file (a hard link) changes too
    git: bool = False       # the tree is git's work tree: its own `.git` is not walked


_SWITCH = re.compile(r"^/[A-Za-z0-9]+(:\S*)?$")  # `/s`, `/MIR`, `/XD:x`: a switch of Windows's own commands
_DASHED = re.compile(r"^-[A-Za-z0-9]+(:\S*)?$")  # robocopy and xcopy take `-E` for `/E` (measured, brief 173)
_LINK_MAKERS = frozenset({"ln", "mklink", "new-item", "ni", "junction", "junction64", "link", "fsutil"})
_MKLINK_SWITCHES = frozenset({"/d", "/h", "/j"})
# Programs that remove or rename a name, or make one: a second name of the file (a hard link) is left as it is.
_NOT_IN_PLACE = frozenset({"rm", "del", "erase", "rmdir", "rd", "remove-item", "ri", "mv", "move", "move-item", "mi",
                           "ren", "rename", "rename-item", "rni", "mkdir", "md"}) | _LINK_MAKERS | _MOVERS
# git's verbs that write or delete files of the work tree; `reset` only with these, `stash` but its looks.
_GIT_TREE_VERBS = frozenset({"checkout", "switch", "restore", "reset", "stash", "rm", "clean", "merge", "pull", "rebase",
                             "cherry-pick", "revert", "am", "apply", "read-tree", "checkout-index", "bisect", "submodule"})
_GIT_RESETS = frozenset({"--hard", "--merge", "--keep"})
_STASH_LOOKS = frozenset({"list", "show", "create", "store"})
_APPLY_LOOKS = frozenset({"--check", "--stat", "--numstat", "--summary"})


def clustered(word: str, letters: str) -> tuple[str, str] | None:
    """A cluster of short options as a program reads it (`-sSLo x`, `-rtsite`, `-qO-`): the first of `letters` met
    takes the rest of the word as its value, '' when nothing follows (the next word is its value). `letters` are
    every option of the program that takes a value, the ones asked for and the others: what follows any of them is
    its value, not an option (`sort -k2o` is the key "2o"). A digit or a sign is an option of its own
    (`curl -4sSLo`, `-#o`) (brief 209, review 202's rounds 3 and 4). None: none of `letters` is in it."""
    if len(word) < 2 or word[0] != "-" or word[1] == "-":
        return None
    for at, letter in enumerate(word[1:], 1):
        if letter in letters:
            return letter, word[at + 1:]
    return None


def _value_after(given: list[str], names: tuple[str, ...], *, joined: tuple[str, ...] = (),
                 clusters: bool = False) -> str | None:
    """The value of the first option in `given` named one of `names` (`-C dir`, `--directory=dir`), or glued to
    one of `joined` (`-Cdir`, `-osite`); with `clusters`, a short one at the end of a cluster too (`-xC dir`,
    `-qd dir`), as the program reads it (`clustered`)."""
    short = "".join(name[1] for name in names if len(name) == 2 and name[1] != "-") if clusters else ""
    for at, word in enumerate(given):
        name, eq, value = word.partition("=")
        if name in names:
            return value if eq else (given[at + 1] if at + 1 < len(given) else "")
        for glued in joined:
            if word.startswith(glued) and len(word) > len(glued):
                return word[len(glued):]
        found = clustered(word, short) if short else None
        if found:
            return found[1] or (given[at + 1] if at + 1 < len(given) else "")
    return None


def _prefix_of(word: str, option: str, least: int = 2) -> bool:
    """PowerShell's way: `-r`, `-rec` and `-Recurse:$true` all name `-Recurse`."""
    name = word.split(":", 1)[0].lower()
    return len(name) >= least and option.startswith(name)


def _long(word: str, *names: str) -> bool:
    """A long switch as GNU's programs take it: any start of one of `names` (`--extr` is `--extract`,
    `--recurs=x` is `--recursive`). A start that fits two of a program's switches is refused by the program
    itself, so taking it for either costs nothing."""
    name = word.split("=", 1)[0]
    return len(name) >= 3 and name.startswith("--") and any(full.startswith(name) for full in names)


def _long_value(given: list[str], name: str) -> str | None:
    """The value of a long switch written as any start of `name` (`--direc=site`, `--target-dir site`)."""
    for at, word in enumerate(given):
        if _long(word, name):
            return word.split("=", 1)[1] if "=" in word else (given[at + 1] if at + 1 < len(given) else "")
    return None


def _tree_words(words: list[str]) -> list[str]:
    """The folders one command writes or deletes whole, with everything below them; `.` is where it runs.
    Measured on Windows 11 with a junction below the target (brief 173): robocopy (any copy; `/MIR`, `/PURGE`,
    `/MOVE`, `/MOV` with `/XJ` or not), `xcopy /E`, `Copy-Item -Recurse`, Windows's `tar.exe`, `Expand-Archive`,
    `unzip -o` and git's `checkout`, `restore`, `reset --hard`, `stash -u`, `rm -r` wrote or deleted beyond it.
    Git's own shell's `cp -r` and `tar`, `rm -r`, `rd /s`, `del /s`, `Remove-Item -Recurse` and `git clean` did
    not; they are judged the same way all the same (on Linux `cp -r` and `tar` do; `rm -r j/` empties `j`)."""
    program = _program(words[0])
    given = [word for word, arrow in _pointed(words) if not arrow]
    lowered = [word.lower() for word in given]
    if program in ("robocopy", "xcopy"):
        loose = [word for word in given if not (_SWITCH.match(word) or _DASHED.match(word))]
        switches = {"/" + word[1:].split(":", 1)[0] for word in lowered if _SWITCH.match(word) or _DASHED.match(word)}
        if program == "xcopy":
            return (loose[1:2] or ["."]) if switches & {"/e", "/s"} else []
        return loose[1:2] + (loose[:1] if switches & {"/move", "/mov"} else [])
    if program in ("copy-item", "cpi", "copy"):  # PowerShell's `copy` is Copy-Item; cmd's has no `-Recurse`
        recursive = any(word.startswith("-") and _prefix_of(word, "-recurse") for word in given)
        return _copy_targets(program, given) if recursive else []
    if program == "cp":
        recursive = any(_long(word, "--recursive", "--archive") or re.fullmatch(r"-[A-Za-z]*[rRa][A-Za-z]*", word)
                        for word in given)
        return _copy_targets(program, given) if recursive else []
    if program == "tar":
        first = given[0] if given else ""
        extracting = bool(re.fullmatch(r"-?[A-Za-z]*x[A-Za-z]*", first)) or any(
            _long(word, "--extract", "--get") or re.fullmatch(r"-[A-Za-z]*x[A-Za-z]*", word) for word in given)
        into = (_value_after(given, ("-C",), joined=("-C",), clusters=True) or _long_value(given, "--directory")
                or _old_tar_value(given, "C"))
        return [into or "."] if extracting else []
    if program == "unzip":
        if any(word in ("-l", "-v", "-t", "-z", "-Z") for word in given):
            return []
        return [_value_after(given, ("-d",), clusters=True) or "."]
    if program in ("7z", "7za", "7zr"):
        verb = next((word for word in lowered if not word.startswith("-")), "")
        return [_value_after(given, (), joined=("-o",)) or "."] if verb in ("x", "e") else []
    if program == "expand-archive":
        return _expanded_into(given)
    if program == "git":
        return _git_tree(words)
    if program not in ("rm", "rmdir", "rd", "del", "erase", "remove-item", "ri"):
        return []
    recursive = any(
        lowered[at] == "/s"
        or _long(lowered[at], "--recursive")  # `--recurs`
        or (re.fullmatch(r"-[fivdrRI]+", word) is not None and ("r" in word or "R" in word))  # `-rf`, `-fvdRI`
        or (word.startswith("-") and _prefix_of(word, "-recurse"))
        for at, word in enumerate(given)
    )
    if not recursive:
        return []
    named = [word.split(":", 1)[1] for word in given if word.lower().startswith(("-path:", "-literalpath:"))]  # `-Path:site`
    return named + [word for word in given if not word.startswith("-") and not _SWITCH.match(word)]


_OLD_TAR_TAKES = "bfgCTXKNLV"
"""The letters of tar's old way (`tar xfC a.tar W`) that take a value: the words after them, in their order."""


def _old_tar_value(given: list[str], letter: str) -> str | None:
    """The value of `letter` in tar's old way, its first word letters with no dash; None when it is not there."""
    first = given[0] if given else ""
    if not re.fullmatch(r"[A-Za-z]+", first) or letter not in first:
        return None
    taking = [one for one in first if one in _OLD_TAR_TAKES]
    at = taking.index(letter) + 1 if letter in taking else 0
    return given[at] if at and at < len(given) else None


def _expanded_into(given: list[str]) -> list[str]:
    """Where `Expand-Archive` writes: its `-DestinationPath`, its second loose word, else where it runs."""
    loose: list[str] = []
    skip = False
    for at, word in enumerate(given):
        if skip:
            skip = False
            continue
        if word.startswith("-"):
            if _prefix_of(word, "-destinationpath"):
                return [word.split(":", 1)[1] if ":" in word else (given[at + 1] if at + 1 < len(given) else ".")]
            skip = ":" not in word and (_prefix_of(word, "-path", 3) or _prefix_of(word, "-literalpath"))
            continue
        loose.append(word)
    return loose[1:2] or ["."]


def _git_verb(words: list[str]) -> tuple[str, str, list[str]]:
    """Where a git command works (`-C`, `--work-tree`), its verb, and the words after it; verb '' for none."""
    where, index = ".", 1
    while index < len(words) and words[index].startswith("-"):
        flag, eq, value = words[index].partition("=")
        if not eq and flag in _GIT_TAKES and index + 1 < len(words):
            index += 1
            value = words[index]
        if flag in ("-C", "--work-tree"):
            where = _joined(where, value)
        index += 1
    if index >= len(words):
        return where, "", []
    return where, words[index].lower(), words[index + 1:]


def _joined(where: str, word: str) -> str:
    """`word` read from the folder `where`, as git reads `-C a -C b`: a word that is a whole path, or starts with a
    home sign or a variable (`~/x`, `$HOME/x`, `%USERPROFILE%`), stays whole for the reader that fills it
    (`own_places._whole`); `./~/x` was no place (review 202, round 3, A)."""
    if where in ("", ".") or word.startswith(("~", "$", "%", "/", "\\")) or _DRIVE.match(word):
        return word
    return os.path.join(where, word)


def _git_moved(words: list[str]) -> list[str]:
    """What `git mv` moves and where to, read from where git works: names it renames on the disk."""
    where, verb, rest = _git_verb(words)
    return [_joined(where, word) for word in rest if not word.startswith("-")] if verb == "mv" else []


def _git_tree(words: list[str]) -> list[str]:
    """The work tree a git command writes or deletes in, when its verb does (`checkout`, `stash`…); [] else."""
    where, verb, after = _git_verb(words)
    rest = [word.lower() for word in after]
    if verb not in _GIT_TREE_VERBS:
        return []
    if (verb == "reset" and not _GIT_RESETS & set(rest)) or (verb == "stash" and rest[:1] and rest[0] in _STASH_LOOKS):
        return []
    if verb in ("rm", "apply") and "--cached" in rest:
        return []  # the index only
    if verb == "apply" and _APPLY_LOOKS & set(rest) and "--apply" not in rest:
        return []  # it only looks; with `--apply` it writes all the same (review 202, round 3, D)
    return [where]


def _rooted(word: str) -> bool:
    return word.startswith(("/", "\\"))


def _changed_places(args: Any, base: str) -> list[_Place]:
    """Every place a terminal command changes or runs from, a plain relative one too (`elsewhere/x`): a junction
    or a link makes that lead out (brief 173). A relative word is read from where the command runs: its
    `workdir`, after a `cd` the folder it moved to, and from `base` as well; after a `cd` that cannot be told, it
    cannot be told. A word with `..` keeps it, to be taken from where the part before it really leads. A
    program that makes a link has every rooted word read as a place (`ln -s / r`). `outside` judges these
    together with `command_paths`, so a word one of them leaves out is still judged (review 180, finding 1)."""
    if not isinstance(args, dict):
        return []
    workdir = _workdir(args, base)
    found = [_Place(workdir)] if workdir else []
    joined = re.sub(r"\\\r?\n", "", _command_text(args))
    if joined != _command_text(args):
        found += _changed_places({**args, "command": joined}, base)  # bash reads `else\` + new line as `else`
    here: str | None = workdir or base
    for chunk in _command_text(args).split():
        if re.search(r"[^\s`'\"]`[^\s`'\"]", chunk):
            # PowerShell drops a backtick inside a word (`else`where`); the reader splits there, so read it whole too.
            path = _place_for(chunk.replace("`", "").strip("'\""), here or base, "")
            if path is not None:
                found.append(_Place(path, in_place=True))
    def judge(command_words: list[str], known: dict, here: str | None) -> None:
        program = _program(command_words[0])
        given = [word for word, arrow in _pointed(command_words) if not arrow]
        arrows = {_value_of(word) for word, arrow in _pointed(command_words) if arrow}
        copied_onto = set(_copy_targets(program, given)) if program in _COPIERS else None
        moved = _git_moved(command_words) if program == "git" else []
        words = [(word, False) for word in _changed_words(command_words)]
        words += [(word, False) for word in given if program in _LINK_MAKERS]  # `junction x C:\` too
        words += [(word, False) for word in moved]
        words += [(word, True) for word in _tree_words(command_words)]
        for word, tree in words:
            if word.startswith("-") and ":" in word:
                word = word.split(":", 1)[1]  # PowerShell's `-Path:elsewhere`
            if not word or word.startswith("-"):
                continue
            in_place = word in arrows or (program not in _NOT_IN_PLACE and word not in moved
                                          and (copied_onto is None or word in copied_onto))
            # A variable is put in place when it can be (set before it in the line, or HOME, TEMP and the like);
            # one that cannot be told, where a program changes, cannot be told either (review 180, round 3).
            values = handed.resolved(word, known, here)
            if values is None:
                found.append(_Place(os.path.normpath(os.path.join(here or base, word)), tree=tree, unknown=True))
                continue
            spellings = []
            for value in values:
                spellings.append(value)
                # bash takes `else\where` as `elsewhere`; a drive, a share or `//?/C:\…` is Windows's own spelling.
                if "\\" in value and not _DRIVE.match(value) and not value.startswith("\\\\") and not _LONG_PATH.match(value):
                    spellings.append(value.replace("\\", ""))
            for spelled in spellings:
                place = _Place("", tree=tree, pattern=any(mark in spelled for mark in _PATTERN), in_place=in_place,
                               git=tree and program == "git")
                for start in dict.fromkeys(start for start in (here, base) if start):
                    path = _place_for(spelled, start, program)
                    if path is not None:
                        relative = not (_DRIVE.match(spelled) or _rooted(spelled) or os.path.isabs(spelled))
                        found.append(replace(place, path=path, unknown=here is None and relative))

    first_here = here
    seen_words: set[tuple[str, ...]] = set()
    seen_targets: set[str] = set()
    for command in _commands(_command_text(args), here=handed.working_folder(args, base)):
        if not command.words:
            continue
        seen_words.add(tuple(command.words))
        seen_targets.update(_value_of(word) for word, arrow in _pointed(command.words) if arrow)
        judge(command.words, dict(command.known), here)
        if _program(command.words[0]) in _MOVERS:
            here = _moved_to(command.words, here) if here is not None else None
    # Bash's reading beside the reader's (brief 335): the words and arrows the reader did not see, judged the same
    # way; what both read alike stays the reader's, which puts a line's names in place line by line. Where bash's
    # reading cannot be made, `_outside_now` holds the line after every place it can tell (`_unread_by_bash`).
    bashed = bash_commands(_command_text(args), handed.working_folder(args, base))
    if bashed is None:
        return list(dict.fromkeys(found))
    plan = handed.settled(_command_text(args))
    known = dict(plan.start)
    here = first_here
    for one in bashed:
        moves = bool(one.words) and _program(one.words[0]) in _MOVERS
        said = [""] if moves or not one.words or tuple(one.words) in seen_words else [*one.words]
        unseen = [target for target in one.written if target not in seen_targets]
        if said != [""] or unseen:  # a move is the reader's to place (brief 230)
            judge([*said, *(f">{target}" for target in unseen)], known, here)
        known = {**known, **handed.sets([*one.assigned, *one.words], plan)}
        if moves:
            here = _moved_to(one.words, here) if here is not None else None
    return list(dict.fromkeys(found))


def _place_for(word: str, start: str, program: str) -> str | None:
    """One word of a command as a whole path, read from `start`; None for a switch, a device or an address.
    A home spelling is the real home, then judged like any whole path, `..` kept (review 180, round 2); bash's
    `~+` is where the work runs. Other `~` spellings (`~-`, `~name`) are left for `_REWRITTEN`: cannot be told."""
    for name in _HOME_ITSELF:
        spelled = word if name[:1] in "~$" and not name.startswith("$env:") else word.lower()  # bash's case counts
        name_spelled = name if spelled is word else name.lower()
        if spelled == name_spelled or spelled.startswith((name_spelled + "/", name_spelled + "\\")):
            word = os.path.expanduser("~") + word[len(name):]
            break
    else:
        if word == "~+" or word.startswith(("~+/", "~+\\")):
            word = start + word[2:]
    path = _as_path(word, start)
    if _DOTDOT.search(word) and not word.startswith(_HOME_NAMES):
        return word if (_DRIVE.match(word) or _rooted(word)) else os.path.join(start, word)  # `..` kept for the look
    if path is not None:
        return path
    if program in _LINK_MAKERS and _rooted(word) and word.lower() not in _MKLINK_SWITCHES:
        return os.path.abspath(word)  # `ln -s / r`, `mklink /J x \Users`: a place, not a switch
    if _rooted(word) or "://" in word:
        return None
    return os.path.normpath(os.path.join(start, word))  # plain and relative


def _place_of(word: str, base: str) -> str | None:
    """A word as a whole path, a plain relative one too (`.git/config`), which `_as_path` leaves out
    because it cannot lead outside."""
    if word.startswith("-") and ":" in word:
        word = word.split(":", 1)[1]  # PowerShell's `-Path:.git/config`
    path = _as_path(word, base)
    if path is None and word and not word.startswith("-") and "://" not in word:
        path = os.path.normpath(os.path.join(base, word))
    return path


def _history_places(args: Any, base: str) -> list[str]:
    """Every place a terminal command would change or run from that may be in the history."""
    if not isinstance(args, dict):
        return []
    found = [_workdir(args, base)] if _workdir(args, base) else []
    for command in _commands(_command_text(args), here=handed.working_folder(args, base)):
        words = (_history_words(command.words) if command.words else []) + list(command.named)
        found += [path for path in (_place_of(word, base) for word in words) if path]
    return found


# ── git's own settings and history ───────────────────────────────────────────

_GIT_TAKES = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"})
_GIT_PLACE_OPTIONS = frozenset({"--output", "--output-directory", "--prefix", "--work-tree", "-o"})
_GIT_TARGETS = frozenset({"clone", "init", "bundle", "worktree", "submodule"})
_CONFIG_TAKES = frozenset({"-f", "--file", "--blob", "--type", "--default", "--comment", "--value"})
_CONFIG_KEYED = frozenset({"--add", "--unset", "--unset-all", "--replace-all"})
_CONFIG_READS = frozenset({"--get", "--get-all", "--get-regexp", "--get-urlmatch", "--get-color", "--get-colorbool", "--list", "-l"})
_CONFIG_WRITE_VERBS = frozenset({"set", "unset", "rename-section", "remove-section", "edit"})
_CONFIG_READ_VERBS = frozenset({"get", "list"})


@dataclass(frozen=True)
class _GitWrite:
    place: str
    kind: str  # "judge": held if in the history; "history": held; "you"/"everyone": git's settings;
    #           "settings": a settings file, held if outside the folder or `risky`
    risky: bool = True


SAFE_SETTINGS = (
    "user.name", "user.email", "pull.rebase", "pull.ff", "init.defaultbranch", "core.autocrlf", "core.eol",
    "core.ignorecase", "core.safecrlf", "merge.ff", "push.default", "push.autosetupremote", "fetch.prune",
    "color.*", "branch.*.remote", "branch.*.merge",
)
"""The settings of a folder's own history an Agent may write without asking: none starts a program or
points git somewhere else. Every other key waits for the Owner, as `alias.*` and `pager.*` must (a
list of the bad ones always misses one). Matched without regard to capitals; `*` is any part of a name."""


def _safe_key(key: str) -> bool:
    lowered = key.lower()
    return any(fnmatch.fnmatchcase(lowered, safe) for safe in SAFE_SETTINGS)


def _safe_section(section: str) -> bool:
    """Whether every key a whole section can hold is on the list (`color`, `color.diff`)."""
    lowered = section.lower()
    return any(safe.endswith(".*") and fnmatch.fnmatchcase(lowered + ".x", safe) for safe in SAFE_SETTINGS)


def _git(command: _Command, base: str) -> list[_GitWrite]:
    """What one git command writes that the history rule holds: git's settings, a moved history,
    or a file whose place an option of its names (`--output`, `--prefix`, `--work-tree`, `-o`).
    Ordinary git work (commit, add, checkout, merge) is not counted."""
    words = command.words
    if not words or _program(words[0]) != "git":
        return []
    found: list[_GitWrite] = []
    where, git_dir, index = base, None, 1
    while index < len(words) and words[index].startswith("-"):
        flag, eq, value = words[index].partition("=")
        if not eq and flag in _GIT_TAKES and index + 1 < len(words):
            index += 1
            value = words[index]
        if flag == "-C":
            where = os.path.join(where, value)
        elif flag == "--git-dir":
            git_dir = os.path.join(where, value)
        elif flag == "--work-tree":
            found.append(_GitWrite(os.path.join(where, value), "judge"))
        index += 1
    if index >= len(words):
        return found
    verb, rest = words[index].lower(), words[index + 1:]
    if _wipes_hidden_saves(verb, rest, words):
        found.append(_GitWrite(os.path.normpath(git_dir or os.path.join(where, ".git")), "history"))
    if verb == "config":
        return found + _config_writes(rest, where, git_dir, command.fed)
    for at, word in enumerate(rest):
        flag, eq, value = word.partition("=")
        following = rest[at + 1] if at + 1 < len(rest) else ""
        if flag == "--separate-git-dir":
            found.append(_GitWrite(os.path.normpath(os.path.join(where, value if eq else following)), "history"))
        elif flag in _GIT_PLACE_OPTIONS:
            found.append(_GitWrite(os.path.join(where, value if eq else following), "judge"))
        elif word.startswith("-o") and len(word) > 2 and not word.startswith("--"):
            found.append(_GitWrite(os.path.join(where, word[2:]), "judge"))
        elif verb in _GIT_TARGETS and not word.startswith("-") and "://" not in word and not word.startswith("git@"):
            found.append(_GitWrite(os.path.join(where, word), "judge"))  # `git clone url .git/hooks`
    adding = verb in ("clone", "init") or (verb == "submodule" and rest[:1] and rest[0].lower() == "add")
    keeps = any(
        word in ("-c", "--config", "--template") or word.startswith(("--config=", "--template="))
        or (word.startswith("-c") and not word.startswith("--"))
        for word in rest
    )
    if adding and keeps:
        found.append(_GitWrite(os.path.normpath(where), "history"))
    return found


HIDDEN_SAVES = "refs/joyfillia"
"""Where Joyfillia's own hidden saves live in a folder's history: the wall (`history.UNSAVED`) and what Undo
all took away."""
_WIPING_VERBS = frozenset({"prune", "filter-branch", "filter-repo"})


def _wipes_hidden_saves(verb: str, rest: list[str], words: list[str]) -> bool:
    """Whether a git command can take away Joyfillia's hidden saves (brief 108): it names them, deletes a
    ref (`update-ref -d`, or `--stdin`, which reads its own deletes), expires the reflog, or drops what no ref
    holds any more (`gc --prune`, `prune`), or writes the history again (`filter-branch`, `filter-repo`)."""
    if any(HIDDEN_SAVES in word.replace("\\", "/").lower() for word in words):
        return True
    if verb in _WIPING_VERBS:
        return True
    if verb == "update-ref":
        return any(word in ("-d", "--delete", "--stdin") for word in rest)
    if verb == "reflog":
        return next((word.lower() for word in rest if not word.startswith("-")), "") == "expire"
    if verb == "gc":
        return any(word == "--prune" or word.startswith("--prune=") for word in rest)
    return False


def _config_written(rest: list[str], where: str, git_dir: str | None, fed: bool) -> _GitWrite | None:
    """What `git config` with these words writes, or None when it only reads."""
    writes = reads = risky = False
    target, scope = None, "settings"
    keys: list[str] = []
    keyed = section = False
    index = 0
    while index < len(rest):
        word = rest[index]
        if word.startswith("-"):
            flag, eq, value = word.partition("=")
            if not eq and flag in _CONFIG_TAKES and index + 1 < len(rest):
                index += 1
                value = rest[index]
            if flag in ("-f", "--file"):
                target = os.path.normpath(os.path.join(where, value))
            elif flag == "--global":
                scope = "you"
            elif flag == "--system":
                scope = "everyone"
            keyed = keyed or flag in _CONFIG_KEYED
            section = section or flag == "--remove-section"
            writes = writes or flag in _CONFIG_KEYED or flag == "--remove-section"
            risky = risky or flag in ("--rename-section", "-e", "--edit")
            reads = reads or flag in _CONFIG_READS or flag.startswith("--show-")
        else:
            keys.append(word)
        index += 1
    verb = keys[0].lower() if keys else ""
    if verb in _CONFIG_WRITE_VERBS:
        writes, keys = True, keys[1:]
        risky = risky or verb in ("rename-section", "edit")
        section = section or verb == "remove-section"
    elif verb in _CONFIG_READ_VERBS:
        reads = True
    elif keys and not keyed and not section and (len(keys) >= 2 or fed):
        writes = True  # `git config key value`; behind `xargs` the value comes from what is fed
    if not (writes or risky) or (reads and not risky and not writes):
        return None
    if scope != "settings":
        return _GitWrite(os.path.join(os.path.expanduser("~"), ".gitconfig") if scope == "you" else SYSTEM_SETTINGS, scope)
    if not keys:
        risky = True
    elif section:
        risky = risky or not _safe_section(keys[0])
    else:
        risky = risky or not _safe_key(keys[0])
    place = target or os.path.normpath(os.path.join(git_dir or os.path.join(where, ".git"), "config"))
    return _GitWrite(place, "settings", risky=risky or fed)


def _config_writes(rest: list[str], where: str, git_dir: str | None, fed: bool) -> list[_GitWrite]:
    """`_config_written`, and a `--file` it writes judged by its place too: config text written
    over a hook or `.git/HEAD` is a change in the history whatever the key."""
    written = _config_written(rest, where, git_dir, fed)
    if written is None:
        return []
    named = written.kind == "settings" and any(word.split("=", 1)[0] in ("-f", "--file") for word in rest)
    return [written] + ([_GitWrite(written.place, "judge")] if named else [])


def _git_writes(args: Any, base: str) -> list[_GitWrite]:
    return [written for command in _commands(_command_text(args), here=handed.working_folder(args, base)) for written in _git(command, base)]


_BRANCH_MOVES = frozenset({"-f", "--force", "-d", "-D", "--delete", "-m", "-M", "--move", "-c", "-C", "--copy"})
# `git -c <setting>` for work held to a copy: only these, which change how git shows and records, not where
# it works or what it runs. Any other setting (`alias.*`, `core.worktree`, `core.hooksPath`…) is held.
_SAFE_SETTINGS = frozenset({"user.name", "user.email", "commit.gpgsign", "core.quotepath", "core.autocrlf",
                            "core.safecrlf", "core.pager", "init.defaultbranch", "merge.conflictstyle"})
_SAFE_SETTING_GROUPS = ("color.", "advice.")
# What a copy shares with the folder and every other copy: these change it whatever their target.
_SHARED_VERBS = frozenset({"worktree", "update-ref", "gc", "prune", "repack", "pack-refs", "replace", "notes"})
_STASH_READS = frozenset({"list", "show", "apply", "create"})
_TAG_READS = frozenset({"-l", "--list", "-n", "--contains", "--no-contains", "--points-at", "--merged", "--no-merged",
                        "--sort", "--format", "--column", "--no-column", "-i", "--ignore-case", "-v", "--verify"})
NO_BASE = "Where this work runs could not be told"
NOT_ITS_COPY = "This work does not run in its own copy"


def _local_target(word: str, base: str) -> bool:
    """Whether a push's target is a place on this computer, not a remote's name or an address."""
    if word in (".", "..") or word.startswith(("./", "../", ".\\", "..\\", "/", "\\", "file:")) or _DRIVE.match(word):
        return True
    if _as_path(word, base) is not None:
        return True
    return "://" not in word and "@" not in word and os.path.isdir(os.path.join(base, word))


def _git_place(word: str, where: str) -> str:
    """The whole path a place given to git names, with the Owner's home in any of its spellings."""
    return _real(_as_path(word, where) or os.path.normpath(os.path.join(where, word)))


def _safe_setting(value: str) -> bool:
    key = value.split("=", 1)[0].strip().lower()
    return key in _SAFE_SETTINGS or key.startswith(_SAFE_SETTING_GROUPS)


def _shares(verb: str, rest: list[str], where: str) -> bool:
    """Whether a git command changes what the copy shares with the folder and every other copy."""
    if verb in _SHARED_VERBS:
        return True
    if verb == "branch":
        return any(word.split("=", 1)[0] in _BRANCH_MOVES for word in rest)
    if verb == "tag":
        # Tags are shared. Only listing them, or checking one, leaves them as they are.
        return bool(rest) and not any(word.split("=", 1)[0] in _TAG_READS for word in rest)
    if verb == "stash":
        # The list of stashes is shared: putting one on it, or taking one off, reaches every copy.
        return not rest or rest[0] not in _STASH_READS
    if verb == "reflog":
        return bool(rest) and rest[0] in ("expire", "delete")
    if verb == "remote":
        return bool(rest) and rest[0] not in ("-v", "--verbose", "show", "get-url")
    if verb in ("push", "fetch"):
        targets = [word for word in rest if not word.startswith("-")]
        return bool(targets) and _local_target(targets[0], where)
    return False


def _reaches_out(command: _Command, base: str, copy: str) -> bool:
    """Whether one command of work held to `copy` can reach past it with git: another place named for
    git to work on or in, or a git command that changes what the folder and every copy share."""
    if any(not inside(_real(os.path.join(base, named)), copy) for named in command.named):
        return True
    words = command.words
    if not words or _program(words[0]) != "git":
        return False
    where, index = base, 1
    while index < len(words) and words[index].startswith("-"):
        flag, eq, value = words[index].partition("=")
        if not eq and flag in _GIT_TAKES and index + 1 < len(words):
            index += 1
            value = words[index]
        if flag == "-C":
            where = _git_place(value, where)
        elif (
            (flag in ("--git-dir", "--work-tree") and not inside(_git_place(value, where), copy))
            or flag == "--config-env"
            or (flag == "-c" and not _safe_setting(value))
        ):
            return True
        index += 1
    if not inside(_real(where), copy):
        return True
    if index >= len(words):
        return False
    return _shares(words[index].lower(), words[index + 1:], where)


_LOOKED: contextvars.ContextVar[dict[str, str] | None] = contextvars.ContextVar("joyfillia_looked", default=None)
"""Where paths led, while one rule reads one call (`_one_look`); None outside it."""
_UNTIL: contextvars.ContextVar[list[float] | None] = contextvars.ContextVar("joyfillia_walk_until", default=None)
"""When the walks of the call being read must stop (`WALK_LIMIT`), set at the first walk; None outside a call."""


def _real(path: str) -> str:
    """Where a path leads once links are followed. The path itself when that cannot be told, and, with no
    lookup, for a place on another computer or behind a link to one (brief 173). While one rule reads one
    call, a path is asked once (`_one_look`)."""
    looked = _LOOKED.get()
    if looked is not None and path in looked:
        return looked[path]
    try:
        real = path if _network(path) or _network_link_on_the_way(path) else os.path.realpath(path)
    except (OSError, ValueError):
        real = path
    if looked is not None:
        looked[path] = real
    return real


@contextmanager
def _one_look() -> Iterator[None]:
    """Each path asked once while one call is read: on Windows asking where a path leads opens it, about 0.2 ms
    each, and a long command names the same places and the data folder thousands of times (brief 129). Never kept
    from one call to the next: a link made between two steps is seen."""
    token = _LOOKED.set({}) if _LOOKED.get() is None else None
    until = _UNTIL.set([]) if _UNTIL.get() is None else None
    try:
        yield
    finally:
        if token is not None:
            _LOOKED.reset(token)
        if until is not None:
            _UNTIL.reset(until)


# ── where a place a call changes really leads (brief 173) ─────────────────────
# A path is judged by where it leads, not as it is written: a junction, a link, a `subst` drive or a short
# name inside the folder can lead out of it. What cannot be told asks; nothing here lets a call through on
# an error. Only what the call names is read: what a program does once started is not (the module's limit).

WALK_LIMIT = 1.0
"""Seconds the walks of one call may take to look for a link below a folder, or the entries a pattern takes; past
it the folder is too large to check, and it asks with its own words (review 180, round 2: a count asked for
every project with a package folder). Folder entries only, never a file's contents; a link is never walked into.
Measured idle on Windows 11: 200 000 entries in about 0.4 s (brief 173's Report)."""
READING_LIMIT = 2.0
"""Seconds all the reading of one call may take, lookups included; past it, it asks. Well under the engine's 30
seconds, past which a hook is blocked and the guard with it for a minute."""
_clock = time.monotonic
_CLOCK_EVERY = 1024  # entries a walk lists between two looks at the clock
# Names that cannot be on a disk (`<`, `|` on Windows): no link can be there, so the part above is asked instead.
_NO_SUCH_NAME = frozenset({87, 123, 161, 267})
_PATTERN = frozenset("*?[")
_DOTDOT = re.compile(r"(?:^|[\\/])\.\.(?=[\\/]|$)")
# A part the shell rewrites before the program sees it: a variable, braces, a sub-command, cmd's `^` and `!X!`,
# PowerShell's backtick, bash's backslash and `~-`, `~name`, a class `fnmatch` does not read (`[^x]`, `[[:alpha:]]`).
_REWRITTEN = re.compile(r"[$%`{}()\\^!]|\[:|^~")
_MOST_HOPS = 40  # links followed one after another before it is taken as a loop
_DRIVE_REMOTE = 4  # GetDriveTypeW: a letter mapped to a share


class _TooLarge(Exception):
    """A walk ran past `WALK_LIMIT`: the folder it was in is too large to check for links."""

    def __init__(self, path: str) -> None:
        super().__init__(path)
        self.path = path


def _final(path: str) -> str:
    """Where `path` leads, every link on the way followed; raises when any part of it is missing or cannot be
    opened. On Windows the open handle's own path (GetFinalPathNameByHandleW), short names written long."""
    return os.path.realpath(path, strict=True)


def _listing(path: str):
    return os.scandir(path)


def _missing(error: BaseException) -> bool:
    return isinstance(error, (FileNotFoundError, NotADirectoryError)) or getattr(error, "winerror", None) in _NO_SUCH_NAME


def _junction_stat(found: os.stat_result) -> bool:
    """Whether what `lstat` or a listing gave is a junction, from its own attributes: the same answer on every
    Python (`os.path.isjunction` is 3.12 on). No call to the disk."""
    reparse = getattr(found, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    return bool(reparse) and getattr(found, "st_reparse_tag", 0) == stat.IO_REPARSE_TAG_MOUNT_POINT


def is_junction(path: str) -> bool:
    try:
        return _junction_stat(os.lstat(path))
    except (OSError, ValueError):
        return False


def _remote_drive(drive: str) -> bool:
    """Whether a drive letter (`Q:`) is mapped to a share on another computer. Asks Windows how the letter is
    mapped, which does not reach the share."""
    if os.name != "nt":
        return False
    import ctypes

    return ctypes.windll.kernel32.GetDriveTypeW(drive[:2] + "\\") == _DRIVE_REMOTE


def _network(path: str) -> bool:
    """Whether `path` is written as a place on another computer: `\\\\host\\share`, `//host/share`,
    `\\\\?\\UNC\\host\\share`, or on a drive letter mapped to a share. Windows's spellings only; read, never looked up."""
    if os.name != "nt" or not path:
        return False
    spelled = path.replace("/", "\\")
    if spelled.startswith("\\\\"):
        if spelled[2:4] in ("?\\", ".\\"):
            rest = spelled[4:]
            return rest[:4].upper() == "UNC\\" or (rest[1:2] == ":" and _remote_drive(rest[:2]))
        return True
    return spelled[1:2] == ":" and spelled[:1].isalpha() and _remote_drive(spelled[:2])


def _network_link_on_the_way(path: str) -> str | None:
    """The first part of `path` that is a link or junction whose target is written as a place on another
    computer, read with `readlink`, which stays on this disk; None when there is none. Each part looked at once
    per call: one `lstat`, and `readlink` for a link only."""
    if os.name != "nt":
        return None
    looked = _LOOKED.get()
    drive, rest = os.path.splitdrive(path)
    here = drive + os.sep if drive else ""
    for part in (part for part in re.split(r"[\\/]+", rest) if part):
        here = os.path.join(here, part) if here else part
        key = "\x00net\x00" + here
        if looked is not None and key in looked:
            target = looked[key]
        else:
            try:
                found = os.lstat(here)
            except (OSError, ValueError):
                return None  # missing from here on: nothing below can be a link
            target = ""
            if stat.S_ISLNK(found.st_mode) or _junction_stat(found):
                try:
                    target = os.readlink(here)
                except (OSError, ValueError):
                    target = ""
            if looked is not None:
                looked[key] = target
        if target and _network(target):
            return here
    return None


def _resolved(path: str, hops: int = 0) -> str:
    """Where `path` leads, as the system takes it: each link followed, a `..` taken from where the part before
    it really leads (never folded as text first), a missing tail kept as written. The same answer on every
    Python: `os.path.ALLOW_MISSING` (3.13 on) is not used. Raises when it cannot be told, and, with no lookup,
    for a link whose target is on another computer (review 180, round 2)."""
    dotdot = _DOTDOT.search(path)
    if dotdot:
        head = path[:dotdot.start()] or os.sep
        if re.fullmatch(r"[A-Za-z]:", head):
            head += os.sep
        above = os.path.dirname(_resolved(head, hops))
        rest = path[dotdot.end():].lstrip("\\/")
        return _resolved(os.path.join(above, rest) if rest else above, hops)
    far = _network_link_on_the_way(path)
    if far is not None:
        raise OSError(f"leads to another computer: {far}")
    try:
        return _final(path)
    except (OSError, ValueError) as error:
        if not _missing(error) or "\x00" in path:
            raise
    if os.path.lexists(path):
        # There, but not to be followed to its end: a link whose target is missing. Followed by hand.
        if hops >= _MOST_HOPS:
            raise OSError(f"too many links: {path}")
        target = os.readlink(path)
        long_path = _LONG_PATH.match(target)
        if long_path:
            target = ("\\\\" if long_path.group(1) else "") + target[long_path.end():]
        return _resolved(os.path.join(os.path.dirname(path), target), hops + 1)
    head, tail = os.path.split(path)
    if not tail or not head or head == path:
        raise FileNotFoundError(path)
    name, colon, stream = tail.partition(":")
    if colon and name:
        # A stream (`elsewhere:s`) is written on the entry its name reaches: through a junction, the folder it
        # leads to (measured, brief 173).
        return _resolved(os.path.join(head, name), hops) + ":" + stream
    return os.path.join(_resolved(head, hops), tail)


def _leads_to(path: str) -> str | None:
    """Where a place a call names really leads (`_resolved`); None when that cannot be told: a link that cannot
    be read, a folder nobody may open, a loop, a NUL, another computer, any error. Asked once while one call is
    read (`_one_look`)."""
    looked = _LOOKED.get()
    key = "\x00" + path  # apart from `_real`'s answers: no path holds a NUL
    if looked is not None and key in looked:
        return looked[key] or None
    try:
        led: str | None = _resolved(path)
    except Exception:
        led = None
    if looked is not None:
        looked[key] = led or ""
    return led


def _is_link(entry: os.DirEntry) -> bool:
    """Whether a listed entry is a link or a junction, from the listing itself (no call to the disk on Windows)."""
    try:
        return entry.is_symlink() or _junction_stat(entry.stat(follow_symlinks=False))
    except OSError:
        return True  # cannot be told: judged where it leads


def _walk_until() -> float:
    """When the walks of this call must stop: `WALK_LIMIT` after the first one began."""
    box = _UNTIL.get()
    if box is None:
        return _clock() + WALK_LIMIT
    if not box:
        box.append(_clock() + WALK_LIMIT)
    return box[0]


def _out_link_in(here: str, folder: str, until: float) -> str | None:
    """The first link or junction directly in `here` that leads outside `folder`; `here` itself when it cannot
    be listed. `_TooLarge` past `until`."""
    try:
        with _listing(here) as entries:
            for entry in entries:
                if _clock() > until:
                    raise _TooLarge(here)
                if _is_link(entry):
                    led = _leads_to(entry.path)
                    if led is None or not inside(led, folder):
                        return led or entry.path
    except _TooLarge:
        raise
    except FileNotFoundError:
        return None
    except Exception:
        return here
    return None


def _rewritten_out(led: str, folder: str, until: float) -> str | None:
    """When the first part of `led` that is missing is one the shell rewrites (`$X`, `{a,b}`, `[^x]`), the hold
    cannot tell which name it becomes: if a link leading out is in the folder where it stops, it cannot be told
    (review 180, finding 4). The link, as the Owner is shown it; None else."""
    here = folder
    for part in _below(led, folder):
        following = os.path.join(here, part)
        if os.path.lexists(following):
            here = following
            continue
        return _out_link_in(here, folder, until) if _REWRITTEN.search(part) else None
    return None


def _more_names(path: str) -> bool:
    """Whether `path` is a file with another name too (a hard link), which a write in place changes as well.
    One lookup. A file that is there but cannot be looked at is taken as one."""
    try:
        found = os.stat(path)
    except FileNotFoundError:
        return False
    except Exception:
        return os.path.lexists(path)
    return stat.S_ISREG(found.st_mode) and found.st_nlink > 1


def _beyond(path: str, folder: str, *, tree: bool = False, pattern: bool = False, in_place: bool = False,
            git: bool = False) -> tuple[str, str] | None:
    """Where a place a call changes leads outside `folder`, as the Owner is shown it, with why it is held ('',
    "shared" or "too large", `Outside.why`); None when it stays in. `pattern`: written with a pattern, so each
    entry it takes is judged. `tree`: written or deleted whole, so a link anywhere below it is judged too (`git`:
    its own `.git` is not walked). `in_place`: written in place, so a file with a second name asks. A place on
    another computer asks with no lookup, unless the folder is there too. What cannot be told is outside."""
    if _network(path) and not (inside(path, folder) and _network(folder)):
        return path, ""
    led = _leads_to(path)
    if led is None:
        return path, ""
    if not inside(led, folder):
        return (path if not inside(path, folder) else led), ""  # as written when that is outside already, as before
    try:
        return _beyond_inside(path, led, folder, tree=tree, pattern=pattern, in_place=in_place, git=git)
    except _TooLarge as large:
        return large.path, "too large"


def _beyond_inside(path: str, led: str, folder: str, *, tree: bool, pattern: bool, in_place: bool,
                   git: bool) -> tuple[str, str] | None:
    """`_beyond` for a place that itself leads inside the folder: what a pattern takes, a second name, a tree."""
    until = _walk_until()
    rewritten = _rewritten_out(led, folder, until)
    if rewritten is not None:
        return rewritten, ""
    reached = [(led, False)]
    if pattern and any(mark in part for part in _below(led, folder) for mark in _PATTERN):
        found = _taken(folder, _below(led, folder), until)
        if found is None:
            return path, ""
        reached = found or [(led, False)]
    for place, linked in reached:
        if linked:
            place = _leads_to(place) or ""
            if not place or not inside(place, folder):
                return (place or path), ""
        if in_place and _more_names(place):
            return place, "shared"
        if tree:
            below = _link_below(place, folder, until, skip=(".git",) if git else ())
            if below is not None:
                return below, ""
    return None


def _taken(folder: str, parts: list[str], until: float) -> list[tuple[str, bool]] | None:
    """Every entry a path written with a pattern takes, part by part from `folder`, each marked True when the
    way to it passes a link. Bash leaves hidden names out of `*`; this takes them too. None when a folder cannot
    be listed; `_TooLarge` past `until`."""
    current = [(folder, False)]
    patterned = False
    for part in parts:
        following: list[tuple[str, bool]] = []
        if any(mark in part for mark in _PATTERN):
            patterned = True
            for here, linked in current:
                try:
                    with _listing(here) as entries:
                        for entry in entries:
                            if _clock() > until:
                                raise _TooLarge(os.path.join(folder, *parts))
                            if fnmatch.fnmatch(entry.name, part):
                                following.append((entry.path, linked or _is_link(entry)))
                except _TooLarge:
                    raise
                except (FileNotFoundError, NotADirectoryError):
                    continue  # nothing there to take
                except Exception:
                    return None
        else:
            for here, linked in current:
                place = os.path.join(here, part)
                try:
                    link = patterned and (os.path.islink(place) or is_junction(place))
                except Exception:
                    link = True
                following.append((place, linked or link))
        current = following
    return current


def _link_below(path: str, folder: str, until: float, *, skip: tuple[str, ...] = ()) -> str | None:
    """The first link or junction anywhere below `path` that leads outside `folder`, as the Owner is shown it;
    `path` itself when the tree cannot be told (a folder that cannot be listed). None when nothing below leads
    out, or `path` is no folder. Folder entries only; links are judged, never walked into; folders named in `skip`
    (git's own `.git`) are not walked. `_TooLarge` past `until`."""
    try:
        if not os.path.isdir(path) or os.path.islink(path) or is_junction(path):
            return None
    except Exception:
        return path
    waiting = [path]
    counted = 0
    while waiting:
        here = waiting.pop()
        try:
            with _listing(here) as entries:
                for entry in entries:
                    counted += 1
                    if not counted % _CLOCK_EVERY and _clock() > until:  # every so many entries, folders counted too
                        raise _TooLarge(path)
                    # Only a folder can be a junction: the listing's own attributes are read for folders alone.
                    try:
                        folder_here = not entry.is_symlink() and entry.is_dir(follow_symlinks=False)
                        link = not folder_here and entry.is_symlink() or folder_here and _junction_stat(
                            entry.stat(follow_symlinks=False))
                    except OSError:
                        folder_here, link = False, True  # cannot be told: judged where it leads
                    if link:
                        led = _leads_to(entry.path)
                        if led is None or not inside(led, folder):
                            return led or entry.path
                    elif folder_here and entry.name not in skip:
                        waiting.append(entry.path)
        except _TooLarge:
            raise
        except FileNotFoundError:
            continue  # gone since it was listed
        except Exception:
            return here
    return None


def outside(
    tool_name: Any,
    args: Any,
    *,
    base: str | None,
    resolve: Callable[[str], str],
    workspaces: Iterable[tuple[str, str]],
    held: str | None = None,
) -> Outside | None:
    """The first place outside its Workspace's folder that the call would change; else the first
    place in the folder's hidden history, or git's own settings, with `history` set.

    None when the call changes no file, when the work is in no Workspace, or when every place it
    names is inside the folder and outside its history. `base` is the folder the work runs in;
    `resolve` turns a path as a file tool names it into the whole path the tool would use.

    `held`: the copy a team's worker runs in, known from its Mission, not from where its work seems
    to run. Such work is held to that copy, and every call of it is held when its base is unknown or
    not in the copy: a worker's hold never fails open.

    All of it is read within `READING_LIMIT`, on a thread of its own: a lookup Windows cannot answer (a share
    that does not reply) holds the call with `why` "slow", it never lets it through (brief 173). An error
    raised while reading is raised here.
    """
    workspaces = list(workspaces)
    answer: list[tuple[bool, Any]] = []

    def read() -> None:
        try:
            answer.append((True, _outside_now(tool_name, args, base=base, resolve=resolve, workspaces=workspaces, held=held)))
        except BaseException as error:  # handed back to the caller below, as raised
            answer.append((False, error))

    reader = threading.Thread(target=contextvars.copy_context().run, args=(read,), name="joyfillia-hold", daemon=True)
    reader.start()
    reader.join(READING_LIMIT)
    if not answer:
        return _not_in_time(base, workspaces, held)
    done, value = answer[0]
    if not done:
        raise value
    return value


def _not_in_time(base: str | None, workspaces: list[tuple[str, str]], held: str | None) -> Outside:
    """The card for a call whose reading did not end in time; its Workspace told as the folders are written,
    since a lookup is what did not end."""
    where = os.path.normpath(base) if base else ""
    for name, folder in workspaces:
        if folder and where and inside(where, os.path.normpath(folder)):
            return Outside(workspace=name, folder=held or folder, path=where, why="slow")
    return Outside(workspace="", folder=held or where, path=where or NO_BASE, why="slow")


@_one_look()
def _outside_now(
    tool_name: Any,
    args: Any,
    *,
    base: str | None,
    resolve: Callable[[str], str],
    workspaces: list[tuple[str, str]],
    held: str | None = None,
) -> Outside | None:
    """`outside`, read on its reading thread."""
    spaces = [(name, _real(folder)) for name, folder in workspaces if folder]
    if held is not None:
        copy = _real(held)
        name = (workspace_of(copy, spaces) or ("", ""))[0]
        if not base:
            return Outside(workspace=name, folder=copy, path=NO_BASE, reach=True)
        if not inside(_real(base), copy):
            return Outside(workspace=name, folder=copy, path=f"{NOT_ITS_COPY} ({base})", reach=True)
    if not base:
        return None
    # Work that is no worker's is held as the paths are written, as before, and as they resolve: a
    # Session whose folder is reached through a link in it is still held (review 018's re-check).
    written = _outside_as_written(tool_name, args, base=base, resolve=resolve, workspaces=workspaces) if held is None else None
    found = workspace_of(_real(base), spaces)
    if found is None:
        return written
    base = _real(base)
    name, folder = found
    folder = _real(held) if held is not None else held_to(base, folder)
    in_a_copy = held is not None or not _same_place(folder, found[1])
    if tool_name == "terminal":
        wholes = command_paths(args, base)
        histories = _history_places(args, base)
        gits = _git_writes(args, base)
        # Every place `command_paths` names is judged as well, whatever `_changed_places` reads (review 180, finding 1).
        # Its `..` is folded as text, as Windows's own programs take it; `_changed_places` keeps it for the system's way.
        places = list(dict.fromkeys([_Place(whole) for whole in wholes] + _changed_places(args, base)))
    else:
        wholes = [resolve(path) for path in named_paths(tool_name, args)]
        histories, gits = wholes, []
        places = [_Place(whole, in_place=True) for whole in dict.fromkeys(wholes)]
    # A place named again is judged once: what a place is judged does not change within one call (time).
    wholes, histories = list(dict.fromkeys(wholes)), list(dict.fromkeys(histories))
    changed = list(dict.fromkeys(
        spelled for whole in histories + [git.place for git in gits if git.kind == "judge"] for spelled in (whole, _real(whole))))
    # The notes first: a refusal wins over a card, so that approving one never lets a note be written.
    for spelled in changed:
        if any(in_notes(spelled, root, named_by=found[1]) for root in (folder, found[1])):
            return Outside(workspace=name, folder=folder, path=spelled, notes=True)
    # Then the skills, by their own name, before a path spelled another way is taken as outside the folder.
    for spelled in changed:
        if in_skills(spelled, folder):
            return Outside(workspace=name, folder=folder, path=spelled, skills=True)
    if written is not None:
        return written
    if in_a_copy and tool_name == "terminal":
        for command in _commands(_command_text(args), here=handed.working_folder(args, base)):
            if _reaches_out(command, base, folder):
                said = " ".join(command.words) or " ".join(command.named)
                return Outside(workspace=name, folder=folder, path=said[:300], reach=True)
    unread = _unread_by_bash(tool_name, args, name, folder)
    if not places and not histories and not gits:
        return unread
    # Each place by where it really leads (brief 173): `places` holds every one `command_paths` names, and plain ones.
    for place in places:
        held_at = (place.path, "") if place.unknown else _beyond(
            place.path, folder, tree=place.tree, pattern=place.pattern, in_place=place.in_place, git=place.git)
        if held_at is not None:
            return Outside(workspace=name, folder=folder, path=held_at[0], why=held_at[1])
    for whole in [git.place for git in gits if git.kind == "settings"]:
        if _beyond(whole, folder) is not None:
            return Outside(workspace=name, folder=folder, path=whole)
    for whole in histories + [git.place for git in gits if git.kind == "judge"]:
        for spelled in (whole, _real(whole)):
            if _history_at(spelled, folder):
                return Outside(workspace=name, folder=folder, path=spelled, history=True)
    for git in gits:
        if git.kind == "history" or (git.kind == "settings" and git.risky):
            return Outside(workspace=name, folder=folder, path=git.place, history=True)
        if git.kind in ("you", "everyone"):
            return Outside(workspace=name, folder=folder, path=git.place, history=True, whose=git.kind)
    return unread


def _unread_by_bash(tool_name: Any, args: Any, name: str, folder: str) -> Outside | None:
    """A terminal line bash's reading cannot make (`handed.as_bash`): where it writes cannot be told, so it is held,
    after every place the hold can tell has been judged (brief 335)."""
    if tool_name != "terminal" or bash_commands(_command_text(args)) is not None:
        return None
    return Outside(workspace=name, folder=folder, path=_command_text(args)[:300])


def _outside_as_written(
    tool_name: Any, args: Any, *, base: str, resolve: Callable[[str], str], workspaces: Iterable[tuple[str, str]],
) -> Outside | None:
    """`outside` with every path as it is written, links not followed: the hold as it was before brief 016."""
    if tool_name == "terminal":
        wholes = command_paths(args, base)
        histories = _history_places(args, base)
        gits = _git_writes(args, base)
    else:
        wholes = [resolve(path) for path in named_paths(tool_name, args)]
        histories, gits = wholes, []
    # A place named again is judged once: what a place is judged does not change within one call (time).
    wholes, histories = list(dict.fromkeys(wholes)), list(dict.fromkeys(histories))
    if not wholes and not histories and not gits:
        return None
    found = workspace_of(base, workspaces)
    if found is None:
        return None
    name, folder = found
    folder = held_to(base, folder)
    for whole in wholes + [git.place for git in gits if git.kind == "settings"]:
        if not inside(whole, folder):
            return Outside(workspace=name, folder=folder, path=whole)
    return None


def _same_place(one: str, other: str) -> bool:
    return _spelled(one) == _spelled(other)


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


# ── Joyfillia's settings: the update settings behind the guard (stage 7, phase 7e) ──────────────
# A second layer, not the stop: a release build ignores the feed setting and reads its own stamp
# (stage 7, phase 7a). Like the rest of this file it reads what a call says, not what a program does.

GUARDED_SETTINGS: tuple[str, ...] = ("updates.desktop_feed_base_url", f"providers.{CREDITS_PROVIDER}")
"""The keys of the engine's settings (`config.yaml`) an Agent changes only with the Owner's yes, in a
Workspace or outside one. A parent (`updates`) or a child of one counts too, without regard to capitals.
A command that says a key's last part is held unless it only reads, so that part must be a name no
ordinary command says. Phase 12 appended the credits provider's entry (brief 123)."""

GUARDED_NAMES: tuple[str, ...] = (CREDITS_TOKEN_ENV,)
"""Names no setting may point at without the Owner's yes (brief 123): the variable the engine reads the
credits token from. A command that says one, in any case, is held unless it only reads, the engine's
`hermes config set` of any key included, so no other entry can be pointed at the token."""

SETTINGS_NAME = "config.yaml"
"""The engine's settings file: in the data folder, and in each Agent's own folder under `profiles`."""

SETTINGS_HEADLINE = "An Agent wants to change Joyfillia's settings, the update settings among them"

# Programs that only read the files they are given: a settings file or key named to them is not a change.
ONLY_READ = frozenset({
    "cat", "type", "get-content", "gc", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg", "findstr",
    "select-string", "sls", "wc", "diff", "fc", "compare-object", "test-path", "ls", "dir", "get-item", "gi",
    "get-childitem", "gci", "stat", "md5sum", "sha256sum", "get-filehash",
})
# Programs that only print the words they are given (brief 329): an arrow after them is judged as any arrow.
_ONLY_SAY = frozenset({"echo", "printf"})
# Programs that only read unless a switch makes them write a log (`less -o x`): read only with no switch at all.
_LOGGERS = frozenset({"less"})
# `find`'s words that delete, write a file, or run a program (`handed` reads the program `-exec` runs).
_FIND_WRITES = frozenset({"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls"})
# Programs whose words hand them a line to run or a file to write (review 339): read by `runs_lines`.
_RUNS_LINES = frozenset({"sed", "gsed", "tar", "gtar", "bsdtar"})
_TAR_LINES = ("--checkpoint-action", "--to-command", "--use-compress-program", "--info-script", "--new-volume-script",
              "--rsh-command")
"""tar's long options whose value is a line it runs (`--checkpoint-action=exec=…`, `--to-command=…`)."""
_TAR_SHORT_LINES = frozenset({"I", "F"})
"""tar's short options whose value is a program it runs (`-I prog`, `-F script`)."""
# `rg`'s words that run a program on every file it reads.
_RG_RUNS = frozenset({"--pre", "--pre-glob"})
# git's listing words; `branch` and `worktree list` list only with these switches.
_GIT_LISTS = frozenset({"status", "log", "ls-files", "rev-parse"})
_GIT_BRANCH_LISTS = frozenset({"-a", "--all", "-r", "--remotes", "-v", "-vv", "--verbose", "--show-current"})
# Programs read by their words: a word the shell fills in when it runs (`${D:--delete}`, `-$(…)`, `{a,b}`) may be one
# that writes (send-back 1, review 332). A program that only prints or lists is never turned by its words.
_BY_WORDS = frozenset({"find", "git", "rg"})
_FILLED_IN = frozenset("$`{")
_SPLIT_OFF = re.compile(r"`|\$\(")
"""A part of a line the reader splits off as a command of its own (`$(…)`, a backtick): the word it leaves behind
(`-` of `find . -$(echo delete)`) is not marked, so the whole line is."""
_PATTERN_MARKS = frozenset("*?[")
# Spellings that make a name on the line run another program: bash's `hash -p` and `enable`, an alias, a function of
# that name (bash's `name() …`, PowerShell's `function`, `filter`, the `alias:` and `function:` drives), the search
# path, and rg's settings file (it may hold `--pre`). Each was run in bash or PowerShell 7 (brief 329):
# `hash -p /usr/bin/rm find; find x` deletes x.
_REDEFINES = re.compile(
    r"(?<![\w$.-])(?:alias|unalias|hash|enable|set-alias|sal|new-alias|nal|import-alias|ipal|function|filter)(?![\w.-])"
    r"|\b(?:alias|function):|[\w.-]+\s*\(\s*\)|\bpath\s*\+?=|\$env:path\b|\bripgrep_config_path\b",
    re.IGNORECASE,
)


# Where output is thrown away: the only words with a `>` a line that reads may hold (send-back 2, review 333). A
# `> NUL` is not among them: Git's bash makes a file named NUL (measured, 15 December 2026). Nor is PowerShell's
# `>$null`: bash runs the command, and there `$null` is a name like any other (`null=AGENTS.md; echo x >$null`
# writes the file; review 334).
_SINK_ARROWS = frozenset({"2>", ">", "1>", "&>"})  # a sink when the word they point at is `handed.nowhere`
_SINK_WORD = re.compile(r"^(?:[12]|&)?>(.+)$")
_WORD_GAPS = re.compile(r"&&|[\s;|()`]+")
# Programs a line hands quoted text to, as a line of its own: what is quoted there runs, arrows included.
_HANDS_ON = handed.SHELLS | {"eval", "iex", "invoke-expression", "invoke-command", "icm", "source", "."}


def _sink(word: str) -> bool:
    """A whole word that throws output away: `2>&1`, or an arrow stuck to where `handed.nowhere` says nothing is
    written (`2>/dev/null`). One list of where that is, in `handed` (brief 335)."""
    found = _SINK_WORD.match(word)
    return word == "2>&1" or (found is not None and handed.nowhere(found.group(1)))


def without_sinks(words: list[str]) -> list[str]:
    """The words of a command without those that only throw its output away (`2>/dev/null`, `> /dev/null`)."""
    kept: list[str] = []
    skip = False
    for at, word in enumerate(words):
        if skip:
            skip = False
        elif _sink(word):
            continue
        elif word in _SINK_ARROWS and at + 1 < len(words) and handed.nowhere(words[at + 1]):
            skip = True
        else:
            kept.append(word)
    return kept


_PLAIN_QUOTED = re.compile(r"(?<![\w$\\'\"`])'[^'\n\\]*'(?![\w'\"`$])")
"""A word in single quotes that every shell reads alike: opened where a word starts, on one line, with no backslash
in it, and not `$'…'`."""


def _outside_single_quotes(line: str) -> str:
    """A line with what plain single quotes hold blanked out, or the line as it is. A shell's quoting is not read
    here as a shell reads it (`$'a\\'b'`, a quote in a comment, a quote inside double quotes), and a `>` taken for
    quoted that is not would write with no card (the orchestrator's step-in on brief 329). So a line counts as plainly
    quoted only when it holds no double quote and no backtick, and every single quote in it belongs to a word of
    `_PLAIN_QUOTED`; otherwise nothing is blanked and every `>` in it is an arrow. A card too many, never one too
    few: `rg '=>' "my folder"` asks beside an instruction file."""
    if '"' in line or "`" in line:
        return line
    blanked = _PLAIN_QUOTED.sub(lambda found: "_" * len(found.group()), line)
    return line if "'" in blanked else blanked


def _arrowed(line: str) -> bool:
    """Whether a line holds a `>` (`<>`, `>|`, `x>`, `*>` among them) anywhere outside single quotes, other than a
    whole sink word (`_sink`, `2> /dev/null`). The spellings of an arrow are not listed: every `>` is one."""
    words = [word for word in _WORD_GAPS.split(_outside_single_quotes(line)) if word]
    skip = False
    for at, word in enumerate(words):
        if skip:
            skip = False
        elif ">" not in word or _sink(word):
            continue
        elif word in _SINK_ARROWS and at + 1 < len(words) and handed.nowhere(words[at + 1]):
            skip = True
        else:
            return True
    return False


@functools.lru_cache(maxsize=256)
def _line_turns(line: str) -> tuple[bool, bool, bool]:
    """Of a whole command line: whether the reader split a made part off it, whether it makes a name run another
    program (`_REDEFINES`), and whether it holds an arrow that is not a sink (`_arrowed`)."""
    return bool(_SPLIT_OFF.search(line)), bool(_REDEFINES.search(line)), _arrowed(line)


def only_reads(words: list[str], *, line: str = "") -> bool:
    """Whether one command, from its program on (`handed.read(...).words`), only reads: the one place every rule asks
    (brief 329). `line`: the whole command line it stands in. A program of `ONLY_READ`, or one of `_ONLY_SAY`,
    whatever it is given; `find` without a word that deletes, writes or runs; git with a listing word straight after
    it and nothing before it (`-c`, `-C`, `--exec-path` and an alias make it write); `rg` without `--pre`. `find`, git
    and `rg` are read by their words, so a word the shell fills in (a variable, `$(…)`, a backtick, `{a,b}`, or a
    pattern that may become a writing word) makes them write. Nothing only reads on a line that makes a name run
    another program, or on one with a `>` anywhere that is not a sink (`_arrowed`). An unknown program writes."""
    if not words:
        return False
    split_off, redefined, arrowed = _line_turns(line)
    if redefined or arrowed:
        return False
    if handed.of_the_folder(words[0]):
        return False  # `./ls`, `bin/cat`: a program of the folder, not the reader of that name (review 339)
    program, given = _program(words[0]), without_sinks(words[1:])
    if program in _BY_WORDS:
        if split_off or any(_FILLED_IN & set(word) for word in given):
            return False
        given = [word.replace("\\", "") for word in given]  # bash takes `-de\lete` as `-delete`
        if program == "find":
            return not any(word.lower() in _FIND_WRITES or _may_become(word.lower(), _FIND_WRITES) for word in given)
        if program == "rg":
            return not any(word.split("=", 1)[0] in _RG_RUNS or _may_become(word, (*_RG_RUNS, "--pre=x"))
                           for word in given)
        return _git_lists(given)
    if program in _LOGGERS and any(word.startswith(("-", "+")) for word in given):
        return False  # `less -o x`, `--log-file=x`: it writes a log where a terminal shows it (brief 335)
    return program in ONLY_READ or program in _ONLY_SAY


class BashCommand(NamedTuple):
    """One command as bash reads it (`bash_commands`)."""

    words: list[str]  # from its program on, past what only runs it (`handed.read`)
    assigned: tuple[str, ...]  # names set in front of it (`LESS=-ox`)
    reads: bool  # it only reads (`only_reads`); a command with a name set in front of it never does
    written: tuple[str, ...]  # what its arrows write to, `handed.nowhere` left out
    taken: tuple[str, ...] = ()  # what its `<` reads


def bash_commands(line: str, here: str | None = None, depth: int = 0) -> list[BashCommand] | None:
    """The line as bash reads it (`handed.as_bash`, brief 335), command by command in the order they are written,
    nested ones included, and after a program that runs a line (`runs_lines`), the commands of that line. None when
    bash's reading of the line, or of a line a program of it runs, cannot be made."""
    bashed = handed.as_bash(line)
    if bashed.why:
        return None
    found = []
    for command in bashed.commands:
        words = list(command.words)
        if words:
            words = handed.read(words, here, files=False).words or words
        if words:
            reads = not command.assigned and only_reads(words, line=line)
        else:  # names set alone write nothing; one a program reads from its surroundings may turn what follows
            reads = bool(command.assigned) and not any(_turns_programs(one) for one in command.assigned)
        written = tuple(target for _arrow, target in command.arrows if not handed.nowhere(target))
        ran = runs_lines(words)
        if ran is None or (ran[0] and depth >= _MAX_DEPTH):
            return None
        lines, files = ran
        found.append(BashCommand(words, command.assigned, reads and not lines and not files, written + files,
                                 command.taken))
        for inner in lines:
            more = bash_commands(inner, here, depth + 1)
            if more is None:
                return None
            found += more
    return found


_LINE_LIKE = re.compile(r"[\s;|&<>`]|\$\(")
"""A word that may be a line a program keeps to run (review 339): a blank, an operator, an arrow, a substitution."""


def kept_written(command: BashCommand, here: str | None = None) -> tuple[str, ...]:
    """The backstop of review 339: what each single word of a command (a name's value included) writes when bash
    reads it as a line of its own, as a program that keeps the word to run later would (`trap`'s and `alias`'s are
    read by `bash_reading`; this is for the next one). Only what such a line writes counts (its arrows, and the
    files the programs it runs write: `bash_commands`), so a search for text (`rg 'a > b'`, `grep 'find . -delete'`)
    is held only where that text writes a held place. A word bash cannot read whole names nothing."""
    words = [*command.words[1:], *(one.split("=", 1)[1] for one in command.assigned)]
    found: list[str] = []
    for word in words:
        if _LINE_LIKE.search(word):
            inner = bash_commands(word, here, depth=_MAX_DEPTH - 1)
            found += [target for one in inner or () for target in one.written]
    return tuple(found)


def _turns_programs(assigned: str) -> bool:
    """Whether a name set alone (`NAME=value`) may turn what a later program does: one written in capitals, as the
    names programs read from their surroundings are (`PATH`, `LESS`, `GIT_DIR`). A name with a small letter is
    the shell's own until `export` (`_SETS_NAMES`)."""
    name = assigned.split("=", 1)[0].rstrip("+").split("[", 1)[0]
    return not any(letter.islower() for letter in name)


def sets_path(commands: list[BashCommand]) -> bool:
    """Whether the line sets `PATH`, so that any program it names may be one of a folder it chose."""
    return any(one.split("=", 1)[0].rstrip("+") == "PATH"
               for command in commands for one in (*command.assigned, *command.words[1:]) if "=" in one)


def runs_lines(words: list[str]) -> tuple[list[str], tuple[str, ...]] | None:
    """For a program whose words hand it a line to run or a file to write (`_RUNS_LINES`): the lines it runs and the
    files it writes; None where its words cannot be told (a sed script from a file, or one that runs what it reads).
    ([], ()) for any other program (review 339)."""
    if not words or _program(words[0]) not in _RUNS_LINES:
        return [], ()
    program = _program(words[0])
    if program in ("sed", "gsed"):
        return _sed_runs(words[1:])
    lines: list[str] = []
    at = 1
    while at < len(words):
        word = words[at]
        at += 1
        name, equals, value = word.partition("=")
        if name in _TAR_LINES:
            if not equals:
                if at >= len(words):
                    return None
                value, at = words[at], at + 1
            lines.append(value.split("=", 1)[1] if name == "--checkpoint-action" and value.startswith("exec=") else
                         "" if name == "--checkpoint-action" else value)
        elif word.startswith("-") and not word.startswith("--") and _TAR_SHORT_LINES & set(word[1:]):
            letter = next(one for one in word[1:] if one in _TAR_SHORT_LINES)
            rest = word[word.index(letter) + 1:]
            if not rest:
                if at >= len(words):
                    return None
                rest, at = words[at], at + 1
            lines.append(rest)
    return [one for one in lines if one], ()


_SED_TAKES = frozenset("efl")


def _sed_runs(given: list[str]) -> tuple[list[str], tuple[str, ...]] | None:
    """sed's scripts (`-e`, `--expression`, or its first word), each read for an `e` command or flag (a line it runs)
    and a `w` command or flag (a file it writes). `-f` (a script in a file) cannot be told; `--sandbox` runs and
    writes nothing."""
    scripts: list[str] = []
    at = 0
    named = False
    while at < len(given):
        word = given[at]
        at += 1
        if word == "--":
            break
        if word == "--sandbox":
            return [], ()
        if word.startswith("--"):
            name, equals, value = word.partition("=")
            if name in ("--expression", "--file"):
                if not equals:
                    if at >= len(given):
                        return None
                    value, at = given[at], at + 1
                if name == "--file":
                    return None
                scripts.append(value)
                named = True
            continue
        if word.startswith("-") and len(word) > 1:
            for place, letter in enumerate(word[1:], 1):
                if letter in _SED_TAKES:
                    value = word[place + 1:]
                    if not value:
                        if at >= len(given):
                            return None
                        value, at = given[at], at + 1
                    if letter == "f":
                        return None
                    if letter == "e":
                        scripts.append(value)
                        named = True
                    break
            continue
        if not named:
            scripts.append(word)
            named = True
    lines: list[str] = []
    files: list[str] = []
    for script in scripts:
        found = _sed_script(script)
        if found is None:
            return None
        lines += found[0]
        files += found[1]
    return lines, tuple(files)


def _sed_script(script: str) -> tuple[list[str], list[str]] | None:
    """One sed script, read command by command in one pass: the lines its `e` commands run and the files its `w`
    and `W` commands and flags write. None where it runs what it reads (`s///e`, a bare `e`) or cannot be told."""
    lines: list[str] = []
    files: list[str] = []
    at, size = 0, len(script)

    def to_end() -> str:
        nonlocal at
        end = script.find("\n", at)
        end = size if end < 0 else end
        text, at = script[at:end].strip(), end
        return text

    def past(delimiter: str) -> bool:
        nonlocal at
        while at < size:
            if script[at] == "\\":
                at += 2
                continue
            if script[at] == delimiter:
                at += 1
                return True
            at += 1
        return False

    while at < size:
        letter = script[at]
        if letter in " \t\n;{}!":
            at += 1
            continue
        if letter == "#":
            to_end()
            continue
        if letter.isdigit() or letter in "$,~+":
            at += 1
            continue
        if letter == "/" or letter == "\\":
            delimiter = "/" if letter == "/" else script[at + 1:at + 2]
            at += 1 if letter == "/" else 2
            if not delimiter or not past(delimiter):
                return None
            while at < size and script[at] in "IM":
                at += 1
            continue
        at += 1
        if letter in "aic":
            to_end()
        elif letter in ":btT":
            while at < size and script[at] not in ";\n}":
                at += 1
        elif letter in "rRwW":
            name = to_end()
            if letter in "wW":
                if not name:
                    return None
                files.append(name)
        elif letter == "e":
            text = to_end()
            if not text:
                return None  # a bare `e` runs the line it reads
            lines.append(text)
        elif letter in "sy":
            delimiter = script[at:at + 1]
            at += 1
            if not delimiter or not past(delimiter) or not past(delimiter):
                return None
            if letter == "s":
                while at < size and script[at] not in ";\n}":
                    if script[at] == "e":
                        return None  # `s///e` runs what the line became
                    if script[at] in "wW":
                        at += 1
                        name = to_end()
                        if not name:
                            return None
                        files.append(name)
                        break
                    at += 1
        elif letter in "qQlL":
            while at < size and script[at] in " 0123456789":
                at += 1
        elif letter in "=dDgGhHnNpPxzFv":
            continue
        else:
            return None
    return lines, files


_SETS_NAMES = frozenset({"export", "declare", "typeset", "local", "readonly", "set", "unset", "shopt", "enable",
                         "alias", "source", "."})
"""bash's own commands that set a name, a switch of the shell, or what a name runs, for the rest of the line."""


def _bash_turns(line: str) -> bool:
    """Whether bash's reading of a line finds what the reader may not: an arrow that writes, a name set, a command
    that does not only read, or that it cannot be made at all."""
    commands = bash_commands(line)
    return commands is None or any(one.written or not one.reads for one in commands)


def reading(commands: list[list[str]], line: str) -> list[bool]:
    """For each command of a line (`only_reads`): whether it only reads. Where what one command prints becomes words
    of another (`$(…)`, a backtick) and some command of the line writes, none only reads: `git log $(echo
    --output=x)` hands git the words `echo` prints (send-back 1 of brief 329). Nothing reads on a line that hands
    quoted text to a shell or `eval` (`_HANDS_ON`): an arrow inside the quotes runs there (send-back 2). Nor where
    every command reads as the reader reads them but bash's reading of the line finds an arrow, a name set, a command
    that does not only read, or cannot be made (`bash_commands`, brief 335)."""
    if any(words and _program(words[0]) in _HANDS_ON for words in commands):
        return [False] * len(commands)
    reads = [only_reads(words, line=line) for words in commands]
    bashed = bash_commands(line)
    if bashed is None or any((one.assigned and not one.reads) or (one.words and _program(one.words[0]) in _SETS_NAMES)
                             for one in bashed):
        return [False] * len(reads)  # a name set on the line may turn what reads (`LESS=-ox less y`, `export …`)
    if all(reads) and _bash_turns(line):
        return [False] * len(reads)  # bash reads it otherwise: what the reader takes for a read may not be one
    if _SPLIT_OFF.search(line) and not all(reads):
        return [False] * len(reads)
    return reads


def _may_become(word: str, spellings: Iterable[str]) -> bool:
    """Whether a pattern the shell fills in from the folder's file names may become one of these spellings
    (`-del*` is `-delete` where a file of that name is)."""
    return bool(_PATTERN_MARKS & set(word)) and any(fnmatch.fnmatchcase(one, word) for one in spellings)


def _git_lists(given: list[str]) -> bool:
    """Whether git's words only list: a listing verb first, and no `--output` (git takes `--out` for it)."""
    if not given or any(word.startswith("--ou") or _may_become(word, ("--output", "--output=x")) for word in given):
        return False
    verb, rest = given[0], given[1:]
    if verb in _GIT_LISTS:
        return True
    if verb == "branch":
        return all(word in _GIT_BRANCH_LISTS for word in rest)
    if verb == "worktree":
        return bool(rest) and rest[0] == "list" and all(word.startswith("-") for word in rest[1:])
    return False


# `hermes config <verb>`: the verbs that change the settings by a key, and the one that opens them all.
_HERMES_SETS = frozenset({"set", "unset"})
_HERMES_OPENS = frozenset({"edit"})
# Programs that write a whole folder where they are pointed: given the data folder or an Agent's own,
# they can replace the settings file inside it without naming it. Archives unpack where they are told.
_FOLDER_WRITERS = _CHANGERS | frozenset({"expand-archive", "7z", "7za", "7zr"})
_NAME_IS = re.compile(r"^[A-Za-z_][\w.-]*=")  # `of=x`: a word that names a path after its name
_VARIABLE = re.compile(r"\$|%[A-Za-z_][\w()]*%")
_OWNER_HOME = re.compile(r"^(?:~|\$HOME|\$\{HOME\}|%USERPROFILE%|\$env:USERPROFILE)(?=$|[\\/])", re.IGNORECASE)
_SHORT_SETTINGS = re.compile(r"[^~]{1,6}~\d+\.yam")
_FILLED_PARTS = re.compile(r"[{}=]|:[-=+?]")  # the parts of `${NAME:-value}` and `--option=value`
_CUT = 300


@dataclass(frozen=True)
class Settings:
    """A call that would change Joyfillia's settings: `path` is the settings file, or the command."""

    path: str
    command: bool = False  # `path` is a command that changes them by a key, not a file
    unchecked: bool = False  # the rule itself failed: the call is held, since it could not be checked

    def headline(self) -> str:
        return SETTINGS_HEADLINE

    def explained(self) -> str:
        if self.unchecked:
            return (
                f"{self.path}\nJoyfillia could not check whether this changes its settings, among them where its "
                "updates come from, so it waits for your yes."
            )
        what = "This command changes" if self.command else "This file holds"
        return (
            f"{self.path}\n{what} Joyfillia's settings, among them where its updates come from and where its "
            "credits are spent. "
            "An Agent changes them only with your yes."
        )

    def refusal(self) -> str:
        if self.unchecked:
            return (
                "JoyBot: this call could not be checked against Joyfillia's settings, so it is not made from here "
                "without the Owner. Tell the Owner what you wanted to do; do not try another way to do it."
            )
        what, done = ("That command changes", "run") if self.command else (f"{self.path} holds", "changed")
        return (
            f"JoyBot: {what} Joyfillia's settings, among them where its updates come from, so it is not "
            f"{done} from here without the Owner. Tell the Owner what you wanted to change there and why; "
            "do not try another way to change it."
        )


def _last_part(path: str) -> str:
    return re.split(r"[\\/]", path.rstrip("\\/"))[-1]


def _settings_named(part: str) -> bool:
    """Whether the last part of a path names a `config.yaml`, as Windows reaches it too (`CONFIG.YAML`,
    `config.yaml.`, `config.yaml::$DATA`, the short name `CONFIG~1.YAM`), or a pattern that takes it."""
    name = part.split(":", 1)[0].rstrip(". ").lower()
    if name == SETTINGS_NAME or _SHORT_SETTINGS.fullmatch(name):
        return True
    return any(mark in name for mark in "*?[") and fnmatch.fnmatchcase(SETTINGS_NAME, name)


def is_settings_file(path: str, data_folder: str) -> bool:
    """Whether a whole path is the engine's settings file: the data folder's, or an Agent's own
    (`profiles/<id>/`). Both sides are compared as they are written and where their links lead."""
    if not _settings_named(_last_part(path)):
        return False
    where = os.path.dirname(os.path.normpath(path))
    if any(mark in where for mark in "*?["):
        return True  # a pattern in the folders: where it leads cannot be told here
    for spelled, data in ((where, data_folder), (_real(where), _real(data_folder))):
        if _same_place(spelled, data):
            return True
        parent = os.path.dirname(os.path.normpath(spelled))
        if _same_place(parent, os.path.join(data, "profiles")) and os.path.basename(os.path.normpath(spelled)) not in ("", ".", ".."):
            return True
    return False


def _unprefixed(word: str) -> str:
    """The path a word names past the option or name in front of it: `-Path:x`, `--file=x`, `of=x`."""
    if word.startswith("-") and (":" in word or "=" in word):
        word = re.split(r"[:=]", word, maxsplit=1)[1]
    elif _NAME_IS.match(word):
        word = word.split("=", 1)[1]
    return word.strip()


def _is_settings_folder(place: str, data_folder: str) -> bool:
    """Whether a whole path is the data folder, its `profiles`, or an Agent's own folder: where the
    settings files are. Compared as written and where links lead."""
    for spelled, data in ((place, data_folder), (_real(place), _real(data_folder))):
        profiles = os.path.join(data, "profiles")
        if _same_place(spelled, data) or _same_place(spelled, profiles):
            return True
        if _same_place(os.path.dirname(os.path.normpath(spelled)), profiles):
            return True
    return False


def _folder_place(word: str, base: str | None, data_folder: str) -> str | None:
    """The data folder or an Agent's own folder, when one word of a command names it. A place
    named through a variable is taken as one when it says `hermes` (`$HERMES_HOME`, `%LOCALAPPDATA%\\hermes`)."""
    word = _unprefixed(word)
    if not word or "://" in word:
        return None
    home = _OWNER_HOME.match(word)
    if home:
        word = os.path.expanduser("~") + word[home.end():]
    elif _VARIABLE.search(word):
        return word if "hermes" in word.lower() else None
    if not (os.path.isabs(word) or _DRIVE.match(word)):
        if not base:
            return None
        word = os.path.join(base, word)
    whole = os.path.normpath(word)
    return whole if _is_settings_folder(whole, data_folder) else None


def _unpacks_here(program: str, words: list[str]) -> bool:
    """Whether an archive program unpacks into the folder the work runs in, having been given no other."""
    lowered = [word.lower() for word in words[1:]]
    if program == "tar":
        told = any(word.startswith(("-C", "--directory")) for word in words[1:])  # `-c` is tar's create
        extracting = bool(lowered) and (bool(re.fullmatch(r"-?[a-z]*x[a-z]*", lowered[0])) or "--extract" in lowered or "--get" in lowered)
        return extracting and not told
    if program == "unzip":
        return "-d" not in lowered
    if program in ("7z", "7za", "7zr"):
        return bool(lowered) and lowered[0] in ("x", "e") and not any(word.startswith("-o") for word in lowered)
    if program == "expand-archive":
        return not any(word.startswith("-d") for word in lowered)
    return False


def _folder_written(words: list[str], base: str | None, data_folder: str, reads: bool) -> str | None:
    """The data folder or an Agent's own folder when one command writes it whole: copied, moved,
    removed or unpacked onto, so the settings file inside changes without being named."""
    program = _program(words[0])
    if program not in _FOLDER_WRITERS or reads:
        return None
    given = [] if program == "dd" else [word for word, arrow in _pointed(words) if not arrow]
    targets = _copy_targets(program, given) if program in _COPIERS else given
    targets = targets + _option_values(program, words) + (["."] if _unpacks_here(program, words) else [])
    for word in targets:
        place = _folder_place(word, base, data_folder)
        if place is not None:
            return place
    return None


def _settings_place(word: str, base: str | None, data_folder: str) -> str | None:
    """The settings file one word of a command names, or None. A `config.yaml` whose place cannot
    be told (a variable in it, or no known folder to start from) is taken as the settings file."""
    word = _unprefixed(word)
    if not word or "://" in word:
        return None
    if _VARIABLE.search(word) and any(_settings_named(_last_part(part)) for part in _FILLED_PARTS.split(word) if part):
        return word  # `${X:---output=config.yaml}`: what the shell fills in may be the settings file
    if not _settings_named(_last_part(word)):
        return None
    home = _OWNER_HOME.match(word)
    if home:
        word = os.path.expanduser("~") + word[home.end():]
    elif _VARIABLE.search(word):
        return word
    drive = _BASH_DRIVE.match(word)
    if drive and os.name == "nt":
        word = f"{drive.group(1).upper()}:/{drive.group(2)}"
    if not (os.path.isabs(word) or _DRIVE.match(word)):
        if not base:
            return word
        word = os.path.join(base, word)
    whole = os.path.normpath(word)
    return whole if is_settings_file(whole, data_folder) else None


def _guarded_key(key: str) -> bool:
    key = key.strip().lower()
    return bool(key) and any(
        key == guarded or guarded.startswith(key + ".") or key.startswith(guarded + ".")
        for guarded in (found.lower() for found in GUARDED_SETTINGS)
    )


def _says_a_guarded_name(words: Iterable[str]) -> bool:
    names = [name.lower() for name in GUARDED_NAMES]
    return any(name in word.lower() for word in words for name in names)


def _says_a_guarded_key(words: Iterable[str]) -> bool:
    words = list(words)
    names = [guarded.rsplit(".", 1)[-1].lower() for guarded in GUARDED_SETTINGS]
    return any(name in word.lower() for word in words for name in names) or _says_a_guarded_name(words)


def _hermes_config(words: list[str]) -> tuple[str, list[str]] | None:
    """For the engine's `config <verb> …`, however it is started (`hermes`, `hermes-agent`,
    `python -m hermes_cli`, `uv run hermes`): the verb ('' for none) and what follows it. Else None."""
    for index, word in enumerate(words[1:], 1):
        if word.lower() == "config" and any("hermes" in _program(before) for before in words[:index]):
            rest = words[index + 1:]
            return (rest[0].lower(), rest[1:]) if rest else ("", [])
    return None


def _changes_settings(words: list[str], base: str | None, data_folder: str, reads: bool) -> Settings | None:
    """What one command changes of Joyfillia's settings: a settings file, or the settings by a key
    (the command itself is then the place shown). None when it changes neither. `reads`: it only reads (`reading`)."""
    program = _program(words[0])
    said = Settings(path=" ".join(words)[:_CUT], command=True)
    config = _hermes_config(words)
    if config is not None:
        verb, rest = config
        if verb in _HERMES_OPENS:
            return said
        if verb in _HERMES_SETS:
            keys = [word for word in rest if not word.startswith("-")]
            return said if keys and (_guarded_key(keys[0]) or _says_a_guarded_name(rest)) else None
        # `get`, `show`, `path`, `check`, `migrate` set no key of an Agent's choosing: only an arrow is judged.
    pointed = _pointed(words)
    named = [word for word, arrow in pointed if arrow]
    if not reads and config is None:
        if _says_a_guarded_key(words[1:]):
            return said
        given = [] if program == "dd" else [word for word, arrow in pointed if not arrow]  # `dd` writes only `of=`
        targets = _copy_targets(program, given) if program in _COPIERS else given
        named += targets + _option_values(program, words)
        if any(_settings_named(_last_part(_value_of(word))) for word in given):
            # `mv config.yaml <folder>/`: a settings file carried into a folder by the folder's name.
            named += [_value_of(target).rstrip("\\/") + "/" + SETTINGS_NAME for target in targets if target]
    for word in named:
        place = _settings_place(word, base, data_folder)
        if place is not None:
            return Settings(path=place)
    folder = _folder_written(words, base, data_folder, reads)
    return Settings(path=folder) if folder is not None else None


def cd_word(words: list[str]) -> str | None:
    """The word a command that moves the work (`cd`, `Set-Location`) names; None for none: the home folder."""
    given: list[str] = []
    for word in words[1:]:
        if re.fullmatch(r"/[A-Za-z]", word):
            continue  # cmd's `cd /d`
        if word.startswith("-") and word != "-":
            value = word.split(":", 1)[1] if ":" in word else ""
            if value:
                given.append(value)  # `-LiteralPath:C:\x`
            continue
        given.append(word)
    return given[0] if given else None


def _moved_to(words: list[str], base: str | None) -> str | None:
    """Where a command that moves the work (`cd`, `Set-Location`) leaves it; None when it cannot be told."""
    target = cd_word(words)
    if target is None:
        return os.path.expanduser("~")
    home = _OWNER_HOME.match(target)
    if home:
        return os.path.normpath(os.path.expanduser("~") + target[home.end():])
    if _VARIABLE.search(target) or target == "-":
        return None
    if os.path.isabs(target) or _DRIVE.match(target):
        return os.path.normpath(target)
    return os.path.normpath(os.path.join(base, target)) if base else None


@_one_look()
def settings_change(
    tool_name: Any, args: Any, *, base: str | None, resolve: Callable[[str], str], data_folder: str,
) -> Settings | None:
    """The change a call would make to Joyfillia's settings, in a Workspace or outside one. None when
    it makes none. `base` is the folder the work runs in (None: not known); `resolve` turns a path as
    a file tool names it into the whole path the tool would use; `data_folder` is the folder all Agents share.

    A file tool's write to a settings file is held whatever it writes: a whole file can set any key.
    A command is held when it points an arrow at a settings file, gives one or a guarded key to a
    program that does not only read, or is the engine's own `hermes config set|unset` of a guarded
    key or `hermes config edit`. A command that moves the work (`cd`) moves where what follows is read from.
    """
    if tool_name in WRITERS:
        for path in named_paths(tool_name, args):
            try:
                whole = resolve(path)
            except Exception:
                whole = path if os.path.isabs(path) or not base else os.path.join(base, path)
            if not os.path.isabs(whole) and not _DRIVE.match(whole):
                if _settings_named(_last_part(whole)):
                    return Settings(path=whole)
                continue
            if is_settings_file(whole, data_folder):
                return Settings(path=os.path.normpath(whole))
        return None
    if tool_name != "terminal" or not isinstance(args, dict):
        return None
    workdir = args.get("workdir")
    told = isinstance(workdir, str) and bool(workdir.strip()) and (bool(base) or os.path.isabs(workdir.strip()))
    here = _workdir(args, base or "") if told else base
    first_here = here
    commands = [one for one in _commands(_command_text(args), here=handed.working_folder(args, base)) if one.words]
    for command, reads in zip(commands, reading([one.words for one in commands], _command_text(args))):
        if _program(command.words[0]) in _MOVERS:
            here = _moved_to(command.words, here)
            continue
        found = _changes_settings(command.words, here, data_folder, reads)
        if found is not None:
            return found
    # Bash's reading beside the reader's (brief 335): what its arrows write and what each command changes. Where it
    # cannot be made, the call is held as one that could not be checked.
    bashed = bash_commands(_command_text(args), handed.working_folder(args, base))
    if bashed is None:
        return Settings(path=_command_text(args)[:_CUT], unchecked=True)
    here = first_here
    plan = handed.settled(_command_text(args))
    known = dict(plan.start)
    for one in bashed:
        if one.words and _program(one.words[0]) in _MOVERS:
            here = _moved_to(one.words, here)
            continue
        for target in one.written:
            for value in handed.resolved(target, known, here) or (target,):  # `null=<settings>; echo x >$null`
                place = _settings_place(value, here, data_folder)
                if place is not None:
                    return Settings(path=place)
        known = {**known, **handed.sets([*one.assigned, *one.words], plan)}
        found = _changes_settings(one.words, here, data_folder, one.reads) if one.words else None
        if found is not None:
            return found
    return None


def settings_held(kwargs: dict[str, Any], data_folder: Any, note: Callable[[str, BaseException], None] | None = None) -> Settings | None:
    """`settings_change` for one tool call as the guard's hook is handed it, with Hermes's own reading of
    where the work runs and where a path leads. When those cannot be asked, the rule still reads whole
    paths and the command's text. A failure of the rule itself is noted and holds the call: a check that
    cannot be made is not a yes. Calls that change nothing (reading, searching) never reach the rule."""
    tool_name, args = kwargs.get("tool_name"), kwargs.get("args")
    if tool_name == "process_manage":
        # Typed into a program that is already running: a shell there runs it like any command.
        typed = args.get("data") if isinstance(args, dict) and args.get("action") in ("write", "submit") else None
        tool_name, args = ("terminal", {"command": typed}) if isinstance(typed, str) else (None, None)
    if tool_name not in WRITERS and tool_name != "terminal":
        return None
    task_id = str(kwargs.get("task_id") or "")
    try:
        base, resolve = hermes_base(task_id), hermes_resolve(task_id)
    except Exception:
        base, resolve = None, os.path.normpath
    try:
        return settings_change(tool_name, args, base=base, resolve=resolve, data_folder=os.fspath(data_folder))
    except Exception as error:
        # A check that fails holds the call (review 071): it waits for the Owner, or is refused where nobody can be asked.
        if note is not None:
            note("hold Joyfillia's settings", error)
        said = _command_text(args) if tool_name == "terminal" else " ".join(named_paths(tool_name, args)) or str(tool_name)
        return Settings(path=said[:_CUT], unchecked=True)
