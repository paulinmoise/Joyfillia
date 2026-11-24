"""Joyfillia's own places: refused to every tool and command of every Agent, in every conversation (brief 183).

The one list, by shape, relative to the data folder D (the Company's folder, which is also the first Agent's home);
every Agent's home H is D or `D/profiles/<any>`:

- `D/joybot/`, whole: the store and its side files, the guard's record, the Vault, kept versions, the plugin shelf.
- `D/joybot-low-off`: the file that switches Low off.
- in every H: `.env`, `auth.json`, `auth.lock` (keys and sign-ins), `config.yaml` (settings: the add-on, approvals,
  light mode, the hooks' time limit), `plugins/` (code the engine loads at its own level).
- `D/tools/` and Joyfillia's Low shell (`low.shell_folder()`): programs the engine and the Low launcher run.
- above them: D, `D/profiles`, every H. Deleting, moving or re-permissioning one of these takes the places with it.

What each kind allows:

- `SECRET` (`joybot/`, the off file, the key files): no tool or program names it, reading included.
- `OWN` (`plugins/`, `config.yaml`): only read, by `read_file`, `search_files`, or a program that only reads
  (`folder._SETTINGS_READERS`) and is not pointed at it by an arrow. Any other program is refused: what it does
  cannot be read.
- `RUN` (`tools/`, the shell): run from, never changed: file writers, arrows and changing programs are refused.
- `ABOVE`: changing programs (delete, move, rename, permissions, copy onto, unpack) are refused, and a search that
  walks into another Agent's home.

The engine's own command line is refused unless the command is one that is known only to read, or the board's.
The text is read as `vault.py` reads it (every field of every tool; a command word by word, past the shells it is
handed to, by `folder._commands`); a place is judged where it leads (`folder._real`; brief 173's `_leads_to` takes
its place when it is on `main`), with short names written long, a trailing dot or stream dropped, a variable filled
from the environment and a pattern by what it matches.

Every Workspace's notes and skills (brief 196, review 191's finding 1), judged by the same reader and the same
spellings, wherever the Agent stands: `workspace_verdict`, asked by the guard where the store is open. The
Workspace the work stands in is left to stage 4's rule there (`folder.outside`: notes refused, skills asked); a
Member elsewhere: its Workspace's notes are refused (`NOTES`) and a change to its skills is asked about (`ASK`);
any other Agent, a Reader included, is refused both (`THEIRS`). They are read like `OWN`: a reader may read them.
The Library's shelf is `D/joybot/library`, inside `D/joybot/` above.

What it is not: a wall against a program the Agent writes and runs, or a path built inside one, or a link swapped
between this check and the run. The Low launcher and the labels stand there where they are on.
"""

from __future__ import annotations

import fnmatch
import glob
import os
import re
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, NamedTuple

from . import folder as folder_rules
from . import library as library_rules
from . import low as low_rules
from . import system
from . import vault as vault_rules
from .attach import ADDON_NAME

SECRET, OWN, RUN, ABOVE = "secret", "own", "run", "above"
NOTES, THEIRS, ASK, INSIDE = "notes", "theirs", "ask", "inside"
"""In a Workspace judged here: its notes, for its Member; anything of it, for any other Agent; its skills or a file
its Agents read as instructions, for its Member; anything else in it, for its Member."""
SELF, SELF_THEIRS, OVER, OVER_THEIRS = "self", "self-theirs", "over", "over-theirs"
"""A Workspace's folder itself, or a folder above it: for its Member, for any other Agent (send back 1 of review 202:
the folder is the place, not only the names in it)."""
_RANK = {SECRET: 12, THEIRS: 11, SELF_THEIRS: 10, OVER_THEIRS: 9, NOTES: 8, OWN: 7, RUN: 6, ABOVE: 5, SELF: 4,
         OVER: 3, ASK: 2, INSIDE: 1}
READ_ONLY = (OWN, NOTES, THEIRS, ASK, INSIDE, SELF, SELF_THEIRS)
"""Kinds a reader may read and nothing else may name."""
HOLDING = (SELF, SELF_THEIRS, OVER, OVER_THEIRS)
"""A Workspace's folder or a folder above it: a program that deletes, moves or renames it takes the whole Workspace."""
WORKSPACE_KINDS = (NOTES, THEIRS, ASK, INSIDE, *HOLDING)
_ASKED = (ASK, INSIDE, SELF, OVER)
"""The kinds of a Member standing outside its Workspace: the Owner is asked."""
REMOVERS = frozenset({
    "rm", "rmdir", "rd", "del", "erase", "remove-item", "ri", "mv", "move", "move-item", "mi", "ren", "rename",
    "rename-item", "rni", "unlink", "shred", "srm", "wipe", "trash", "gio",
})
"""Programs that delete, move or rename what they are pointed at."""

KEY_FILES = (".env", "auth.json", "auth.lock")
SETTINGS = "config.yaml"
PLUGINS = "plugins"
PROFILES = "profiles"
TOOLS = low_rules.TOOLS_STORE
NAMES = (ADDON_NAME, low_rules.OFF_FILE, TOOLS, PROFILES, PLUGINS, SETTINGS, *KEY_FILES, "brain.db")
"""Every name the list is made of, for a pattern (`conf*`) that could take one."""
_TELLING = (ADDON_NAME, low_rules.OFF_FILE, "brain.db", "auth.json", "auth.lock")
"""Names no ordinary project uses: a word that says one where it leads cannot be told is refused."""

READING_TOOLS = frozenset({"read_file", "search_files"})
WALKERS = frozenset({"search_files"})
FILE_WRITERS = frozenset(folder_rules.WRITERS)
COMMAND_TOOLS = frozenset({"terminal", "process_manage"})
COMMAND_READERS = folder_rules._SETTINGS_READERS
CHANGERS = folder_rules._CHANGERS | folder_rules._FOLDER_WRITERS | frozenset({
    "icacls", "cacls", "takeown", "attrib", "set-acl", "chattr", "setfacl", "fsutil", "link", "subst", "compact",
    "cipher", "expand", "extrac32", "makecab", "unlink", "shred", "srm", "wipe", "trash", "gio", "find",
})
_MOST_GLOB = 500

ENGINE_NAMES = frozenset({"hermes", "hermes-agent", "hermes_cli"})
_PYTHON_RUNNERS = frozenset({"python", "python3", "py", "pythonw", "uv", "pipx", "poetry", "pdm", "hatch", "rye",
                             "conda", "uvx"})
ENGINE_READS = {
    "--version": None, "-v": None, "version": None, "--help": None, "-h": None, "help": None, "status": None,
    "kanban": None,  # the board's own: its doors check the Task themselves
    "config": frozenset({"get", "show", "path", "check", "env-path", "list"}),
}
"""What of the engine's command line an Agent may run: the list is of what is allowed; anything else is refused."""

REFUSED = (
    "JoyBot: that is {what}, and no Agent reads, changes, moves or removes it from a tool or a command, in any "
    "conversation. Nothing was done. If something there should change, ask the Owner to change it in Joyfillia's "
    "Settings. Do not try another way."
)
_WHAT = {
    SECRET: "Joyfillia's own records, keys or switches",
    OWN: "Joyfillia's own settings or plugins",
    RUN: "a program Joyfillia runs",
    ABOVE: "a folder that holds Joyfillia's own settings, keys and records",
}
ENGINE_REFUSED = (
    "JoyBot: that command of the engine changes Joyfillia's settings, keys, sign-ins, plugins or Agents, or is one "
    "JoyBot does not know, and no Agent runs it without the Owner. Nothing was done. Ask the Owner to make the "
    "change in Joyfillia's Settings. Do not try another way."
)
NOT_CHECKED = (
    "JoyBot could not check whether this call touches Joyfillia's own files, so it did not run. Nothing was changed. "
    "Tell the Owner what you wanted to do."
)


THEIRS_REFUSED = (
    'JoyBot: {path} is in the folder of the Workspace "{workspace}", or holds it, and this Agent is not a Member of '
    "it, so it does not change anything there. Nothing was done. Tell the Owner what you wanted to change there and "
    "why; do not try another way."
)
WHOLE_REFUSED = (
    'JoyBot: that would delete, move or rename the folder of the Workspace "{workspace}", or a folder that holds it. '
    "Only the Owner does that, in Joyfillia. Nothing was done. Do not try another way."
)
UNPACK_REFUSED = (
    'JoyBot: that command unpacks files into the folder of the Workspace "{workspace}", or a folder that holds it, '
    "and this Agent is not a Member of it, so it is not run. Nothing was done. Tell the Owner what you wanted to do; "
    "do not try another way."
)


def refusal_text(kind: str) -> str:
    return REFUSED.format(what=_WHAT[kind])


# ── one path ─────────────────────────────────────────────────────────────────

_LOCAL_SHARE = re.compile(r"^[\\/]{2}(localhost|127\.0\.0\.1|\.|\?)[\\/]([A-Za-z])\$([\\/].*)?$", re.IGNORECASE)


def _clean(part: str) -> str:
    """A part as Windows reaches it: no stream (`x::$DATA`), no trailing dot or space, any case."""
    return part.split(":", 1)[0].rstrip(". ").casefold()


def _parts_below(path: str, top: str) -> list[str] | None:
    inner, outer = folder_rules._spelled(path), folder_rules._spelled(top).rstrip("\\/")
    if inner.rstrip("\\/") == outer:
        return []
    if not inner.startswith(outer + os.sep):
        return None
    return [_clean(part) for part in inner[len(outer) + 1:].split(os.sep) if part]


def _in_home(parts: list[str]) -> str | None:
    if parts[0] == PLUGINS or parts[0] == SETTINGS:
        return OWN
    if parts[0] in KEY_FILES:
        return SECRET
    return None


def _classify(parts: list[str]) -> str | None:
    if not parts:
        return ABOVE
    if parts[0] in (ADDON_NAME, low_rules.OFF_FILE.casefold()):
        return SECRET
    if parts[0] == TOOLS:
        return RUN
    if parts[0] == PROFILES:
        return ABOVE if len(parts) <= 2 else _in_home(parts[2:])
    return _in_home(parts)


def _forms(path: str) -> set[str]:
    """The ways a whole path may be reached: as written, where its links lead, with short names written long,
    and a share of this computer (`\\\\localhost\\C$\\…`) as the drive."""
    forms = {os.path.normpath(path)}
    share = _LOCAL_SHARE.match(path)
    if share:
        forms.add(os.path.normpath(f"{share.group(2)}:{share.group(3) or os.sep}"))
    for turn in (folder_rules._real, folder_rules.long_form):
        for one in forms.copy():
            try:
                forms.add(os.path.normpath(turn(one)))
            except Exception:
                continue
    return forms


class Space(NamedTuple):
    """One Workspace as the calling Agent meets it."""

    name: str
    folders: frozenset[str]  # its folder's spellings
    member: bool


def spaces(workspaces: Iterable[tuple[str, str, Iterable[str]]], *, agent: str, base: str | None) -> list[Space]:
    """The Workspaces this rule judges, from (name, folder, Members): every one but the Workspace the work stands in
    (where `base` is) when the Agent is its Member, which stage 4's rule in `folder.outside` judges. Standing in a
    Workspace (a `cd` moves the engine's folder) makes no Agent its Member (review 202, finding 2)."""
    listed = [(name, folder, agent in members) for name, folder, members in workspaces if folder]
    standing = None
    if base:
        found = folder_rules.workspace_of(folder_rules._real(base), [(name, folder_rules._real(folder))
                                                                      for name, folder, _ in listed])
        standing = found[0] if found else None
    return [Space(name, frozenset(_forms(folder)), member) for name, folder, member in listed
            if not (member and name == standing)]


def _workspace_kind(form: str, folder: str, member: bool) -> str | None:
    """What one spelling of a path is to one Workspace's folder (one of its spellings), for a Member or not."""
    if folder_rules.inside(form, folder):
        if folder_rules._same_place(form, folder):
            return SELF if member else SELF_THEIRS
        if folder_rules.in_notes(form, folder):
            return NOTES if member else THEIRS
        below = "/".join(folder_rules._plain_name(part) for part in folder_rules._below(form, folder))
        if folder_rules.in_skills(form, folder) or library_rules.an_agent_follows(below):
            return ASK if member else THEIRS
        return INSIDE if member else THEIRS
    if folder_rules.inside(folder, form):
        return OVER if member else OVER_THEIRS
    return None


class Places:
    """The list for one data folder, its spellings worked out once for a call; with `workspaces`, the notes and
    skills of those Workspaces (`spaces`). Without a data folder, only those."""

    def __init__(self, data_folder: str | Path | None, *, home: str | Path | None = None,
                 workspaces: Iterable[Space] = ()) -> None:
        self.data = str(data_folder) if data_folder is not None else None
        self.tops = _forms(self.data) if self.data is not None else set()
        shell: list[str] = []
        if self.data is not None:
            try:
                shell = [str(low_rules.shell_folder())]
            except Exception:
                shell = []
        self.runs = {form for one in shell for form in _forms(one)}
        self.home = {folder_rules._spelled(form) for form in _forms(str(home))} if home else set()
        self.spaces = list(workspaces)
        self.found: dict[str, tuple[str, str, str]] = {}
        self.shown: set[str] = set()
        """For each Workspace kind met: (the Workspace's name, its folder, the path), the first one."""
        self.asked: folder_rules.Outside | None = None

    def kind(self, path: str) -> str | None:
        """The strongest kind of place `path` is, as any of its spellings; None when it is none of them."""
        if not path or "\x00" in path:
            return None
        found: str | None = None
        for form in _forms(path):
            for top in self.tops:
                parts = _parts_below(form, top)
                kind = _classify(parts) if parts is not None else None
                if kind and (found is None or _RANK[kind] > _RANK[found]):
                    found = kind
            if any(_parts_below(form, run) is not None for run in self.runs) and (found is None or _RANK[RUN] > _RANK[found]):
                found = RUN
            kind = self._in_a_workspace(form, path)
            if kind and (found is None or _RANK[kind] > _RANK[found]):
                found = kind
        return found

    def _in_a_workspace(self, form: str, path: str) -> str | None:
        best: str | None = None
        for space in self.spaces:
            for folder in space.folders:
                kind = _workspace_kind(form, folder, space.member)
                if kind is None:
                    continue
                self.found.setdefault(kind, (space.name, min(space.folders, key=len), path))
                if best is None or _RANK[kind] > _RANK[best]:
                    best = kind
        return best

    def in_a_workspace(self, folder: str | None) -> bool:
        """Whether work running in `folder` is inside one of the Workspaces judged here, or above one: every word is
        read there, since a bare `brain`, `.agents` or the Workspace's name names a place."""
        return folder is not None and any(folder_rules.inside(form, one) or folder_rules.inside(one, form)
                                          for form in _forms(folder) for space in self.spaces for one in space.folders)

    def whole(self, kind: str) -> str:
        """The refusal of deleting, moving or renaming a Workspace's folder or a folder above it: for everyone."""
        return WHOLE_REFUSED.format(workspace=self.found[kind][0])

    def unpacked(self, kind: str) -> str | None:
        """An archive unpacked where the work runs, there being a Workspace's place (review 202, finding 8)."""
        if kind in (THEIRS, SELF_THEIRS, OVER_THEIRS):
            return UNPACK_REFUSED.format(workspace=self.found[kind][0])
        return self.said(kind)

    def said(self, kind: str) -> str | None:
        """The refusal for a kind of place; for `ASK`, None, the card kept in `asked` (a refusal of another word
        of the same call still wins)."""
        if kind not in WORKSPACE_KINDS:
            return refusal_text(kind)
        name, folder, path = self.found[kind]
        if kind in _ASKED:
            if self.asked is None or (kind == ASK and not self.asked.skills):
                self.asked = folder_rules.Outside(workspace=name, folder=folder, path=path, skills=kind == ASK,
                                                  elsewhere=True)
            return None
        if kind == NOTES:
            return folder_rules.Outside(workspace=name, folder=folder, path=path, notes=True).refusal()
        return THEIRS_REFUSED.format(path=path, workspace=name)

    def own_home(self, path: str) -> bool:
        return any(folder_rules._spelled(form) in self.home for form in _forms(path))


# ── a word of a command ──────────────────────────────────────────────────────

_VARIABLE = re.compile(r"\$env:([A-Za-z_]\w*)|\$\{([A-Za-z_]\w*)\}|\$([A-Za-z_]\w*)|%([A-Za-z_][\w()]*)%", re.IGNORECASE)
_PATTERN = re.compile(r"[*?\[]")


class _Unknown(str):
    """A word whose place cannot be told: a variable that is not set."""


def _filled(word: str) -> str:
    if word == "~" or word.startswith(("~/", "~\\")):
        word = os.path.expanduser("~") + word[1:]

    def fill(found: re.Match) -> str:
        name = next(group for group in found.groups() if group)
        value = os.environ.get(name)
        if value is None:
            raise KeyError(name)
        return value

    try:
        return _VARIABLE.sub(fill, word)
    except KeyError:
        return _Unknown(word)


def _whole(word: str, cwd: str | None) -> str | None:
    """The whole path a word names, or None when it names none that can be judged (a switch, an address, a relative
    word with no known folder). An `_Unknown` when a variable in it is not set."""
    word = folder_rules._unprefixed(word)
    if not word or "://" in word or word.lower() in ("nul", "$null", "-") or word.startswith("/dev/"):
        return None
    if word.startswith("-") and len(word) > 1:
        return None
    filled = _filled(word)
    if isinstance(filled, _Unknown):
        return filled
    drive = folder_rules._BASH_DRIVE.match(filled)
    if drive and system.is_windows():
        filled = f"{drive.group(1).upper()}:/{drive.group(2)}"
    if not (os.path.isabs(filled) or folder_rules._DRIVE.match(filled) or filled.startswith(("\\\\", "//"))):
        if not cwd:
            return None
        filled = os.path.join(cwd, filled)
    return os.path.normpath(filled)


def _candidates(path: str) -> list[str]:
    """A pattern as the places it may take: what it matches now, and the list's own names its last part could be."""
    if not _PATTERN.search(path):
        return [path]
    found: list[str] = []
    capped = False
    try:
        for count, match in enumerate(glob.iglob(path)):
            if count >= _MOST_GLOB:
                capped = True
                break
            found.append(match)
    except Exception:
        capped = True
    head, last = os.path.split(path)
    if not _PATTERN.search(head):
        found += [os.path.join(head, name) for name in NAMES if fnmatch.fnmatchcase(name, last.casefold())]
    if capped:  # not all of it could be looked at: the folder it starts from stands for it
        fixed = path[: _PATTERN.search(path).start()]
        found.append(fixed if fixed.endswith(("\\", "/")) else os.path.dirname(fixed))
    return found


def _telling(word: str) -> bool:
    lowered = word.casefold()
    return any(name.casefold() in lowered for name in _TELLING)


def _worth_reading(word: str, near: bool) -> bool:
    """Whether a word could name a place on the list: cheap, so that most words of a command are never resolved."""
    if near:
        return True
    lowered = word.casefold()
    return (any(mark in word for mark in "\\/~$%*?[") or ".." in word
            or any(name.casefold() in lowered for name in NAMES))


# ── the engine's own command line ────────────────────────────────────────────


def _engine_args(words: list[str]) -> list[str] | None:
    """What follows the engine's name when a command runs its command line, however it is started (`hermes`,
    `hermes.exe`, a full path, `python -m hermes_cli`, `uv run hermes`, `…/hermes_cli/main.py`). None: it does not."""
    program = folder_rules._program(words[0])
    if program in ENGINE_NAMES:
        return words[1:]
    if program not in _PYTHON_RUNNERS:
        return None
    for index, word in enumerate(words[1:], 1):
        lowered = word.replace("\\", "/").casefold()
        if word == "-m" and index + 1 < len(words) and words[index + 1].split(".", 1)[0].casefold() in ENGINE_NAMES:
            return words[index + 2:]
        if folder_rules._program(word) in ENGINE_NAMES or lowered.endswith(("hermes_cli/main.py", "hermes_cli/__main__.py")):
            return words[index + 1:]
    return None


def engine_allowed(args: list[str]) -> bool:
    if not args:
        return False  # a chat of its own, with this Agent's home
    verb = args[0].casefold()
    if verb not in ENGINE_READS:
        return False
    allowed = ENGINE_READS[verb]
    if allowed is None:
        return True
    rest = [word for word in args[1:] if not word.startswith("-")]
    return bool(rest) and rest[0].casefold() in allowed


# ── the verdict on one call ──────────────────────────────────────────────────


def _named_strings(tool_name: object, args: object) -> list[tuple[str, bool]]:
    found: list[tuple[str, bool]] = []
    vault_rules._strings(args, found, 0, tool_name in vault_rules._COMMAND_TOOLS)
    return found


def refusal(
    tool_name: object, args: object, *, data_folder: str | Path, base: str | None,
    resolve: Callable[[str], str] | None = None, home: str | Path | None = None,
) -> str | None:
    """The words that refuse a tool call that would touch one of Joyfillia's own places, or None.

    `base` is the folder the work runs in (None: not known); `resolve` turns a path as a file tool names it into the
    whole path the tool would use; `home` is the calling Agent's own folder. A call past what is read
    (`vault._MOST_STRINGS`, `_DEEPEST`) is refused, never passed."""
    return _verdict(tool_name, args, base=base, resolve=resolve, places=Places(data_folder, home=home))


def workspace_verdict(
    tool_name: object, args: object, *, base: str | None, resolve: Callable[[str], str] | None,
    workspaces: Iterable[tuple[str, str, Iterable[str]]], agent: str,
) -> str | folder_rules.Outside | None:
    """For the notes and skills of every Workspace (`spaces`): the words that refuse the call, an `Outside` for the
    card that asks the Owner about a Member's change to its Workspace's skills, or None."""
    places = Places(None, workspaces=spaces(workspaces, agent=agent, base=base))
    if not places.spaces:
        return None
    return _verdict(tool_name, args, base=base, resolve=resolve, places=places) or places.asked


def _verdict(tool_name: object, args: object, *, base: str | None, resolve: Callable[[str], str] | None,
             places: Places) -> str | None:
    if tool_name == "process_manage":
        typed = args.get("data") if isinstance(args, dict) and args.get("action") in ("write", "submit") else None
        tool_name, args = ("terminal", {"command": typed}) if isinstance(typed, str) else (tool_name, args)
    if tool_name == "terminal" and isinstance(args, dict):
        return _command_refusal(args, base, places)
    try:
        strings = _named_strings(tool_name, args)
    except vault_rules._TooMuch:
        return NOT_CHECKED
    if tool_name in FILE_WRITERS:
        paths = folder_rules.named_paths(tool_name, args)
        return _file_refusal(paths, base, resolve, places, allowed=())
    if tool_name in READING_TOOLS:
        paths = [value for key, value in (args.items() if isinstance(args, dict) else []) if key in ("path", "file", "file_path") and isinstance(value, str)]
        found = _file_refusal(paths, base, resolve, places, allowed=(*READ_ONLY, RUN, ABOVE, OVER, OVER_THEIRS))
        if found:
            return found
        if tool_name in WALKERS:
            for path in paths or ["."]:
                for whole in _turned(path, base, resolve):
                    if places.kind(whole) == ABOVE and not places.own_home(whole):
                        return refusal_text(ABOVE)
        return None
    for text, command in strings:
        if command:
            if len(text) > vault_rules._LONGEST_COMMAND:
                return NOT_CHECKED
            found = [*vault_rules._PATH_WORDS.findall(text), *_quoted(text)]
            words = [word for word in dict.fromkeys(found) if _worth_reading(word, False)]
            if len(words) > vault_rules._MOST_PATH_WORDS:
                return NOT_CHECKED
            for word in words:
                kind = _word_kind(word, base, places, near=False)
                said = NOT_CHECKED if kind == "unknown" else places.said(kind) if kind else None
                if said:
                    return said
        elif len(text) <= vault_rules._LONGEST_PATH and "\n" not in text and vault_rules._path_like(text):
            # A whole argument that is a path is judged as a place written (`text_to_speech(output_path=…)`, any tool's,
            # a plugin's or a server's: review 202, finding 4); a path inside a longer text is no path here.
            found = _file_refusal([text], base, resolve, places, allowed=(ABOVE, OVER, OVER_THEIRS))
            if found:
                return found
    return None


def _turned(path: str, base: str | None, resolve: Callable[[str], str] | None) -> list[str]:
    wholes = []
    raw = _whole(path, base)
    if raw is not None and not isinstance(raw, _Unknown):
        wholes += _candidates(raw)
    if resolve is not None:
        try:
            wholes.append(resolve(path))
        except Exception:
            pass
    return wholes


def _file_refusal(paths: list[str], base: str | None, resolve: Callable[[str], str] | None, places: Places,
                  *, allowed: tuple[str, ...]) -> str | None:
    for path in paths:
        if not isinstance(path, str) or not path.strip():
            continue
        if isinstance(_whole(path, base), _Unknown) and _telling(path):
            return NOT_CHECKED
        for whole in _turned(path.strip(), base, resolve):
            kind = places.kind(whole)
            if kind and kind not in allowed:
                said = places.said(kind)
                if said:
                    return said
    return None


def _word_kind(word: str, cwd: str | None, places: Places, *, near: bool) -> str | None:
    """The kind of place one word names: one of the kinds, 'unknown' when it cannot be told and says a telling name,
    or None."""
    if not _worth_reading(word, near):
        return None
    whole = _whole(word, cwd)
    if isinstance(whole, _Unknown):
        return "unknown" if _telling(word) else None
    if whole is None:
        return "unknown" if cwd is None and _telling(word) else None
    best: str | None = None
    for one in _candidates(whole):
        kind = places.kind(one)
        if kind and (best is None or _RANK[kind] > _RANK[best]):
            best = kind
    return best


_GLUED = re.compile(r"^-[A-Za-z]([\\/~.].*|[A-Za-z]:.*)$")
_QUOTED = re.compile(r"'([^'\n]+)'" + r'|"([^"\n]+)"')


def _quoted(text: str) -> list[str]:
    """The strings quoted inside a program's text, whole: a path with a space in it (`open(r'C:/Kigali Cakes/x')`)
    that the words alone split (brief 196)."""
    return [one or other for one, other in _QUOTED.findall(text) if (one or other).strip()]


def _pieces(word: str) -> list[str]:
    """A word, and the paths inside it when it is more than a path (`open(r'C:/x','w')`, `--db=x`), a quoted one
    with a space in it whole."""
    inner = [piece for piece in [*vault_rules._PATH_WORDS.findall(word), *_quoted(word)] if piece != word]
    glued = _GLUED.match(word)  # `-oC:/x`, `-o/x`: a program's option with its folder joined to it (`7z x -o"W"`)
    if glued:
        inner.append(glued.group(1))
    return [word, *dict.fromkeys(inner)]


def _strongest(kinds) -> str | None:
    best = None
    for kind in kinds:
        if kind == "unknown":
            return kind
        if kind and (best is None or _RANK[kind] > _RANK[best]):
            best = kind
    return best


def _command_refusal(args: dict, base: str | None, places: Places) -> str | None:
    text = folder_rules._command_text(args)
    if not text:
        return None
    if len(text) > vault_rules._LONGEST_COMMAND:
        return NOT_CHECKED
    workdir = args.get("workdir")
    cwd = base
    if isinstance(workdir, str) and workdir.strip():
        cwd = _whole(workdir.strip(), base)
        if isinstance(cwd, _Unknown):
            cwd = None
    waiting: str | None = None
    """A refusal for a Workspace's place, kept while the rest is read: deleting or moving the whole Workspace said
    further on (inside `powershell -Command "…"`, after `cmd /c`) is told in its own words."""
    for command in folder_rules._commands(text):
        words = command.words
        for place in command.named:  # a GIT_DIR or GIT_CONFIG… given with it
            kind = _word_kind(place, cwd, places, near=True)
            said = NOT_CHECKED if kind == "unknown" else places.said(kind) if kind else None
            if said:
                return said
        if not words:
            continue
        program = folder_rules._program(words[0])
        engine = _engine_args(words)
        if engine is not None and not engine_allowed(engine):
            return ENGINE_REFUSED
        if program in folder_rules._MOVERS:
            cwd = folder_rules._moved_to(words, cwd)  # what follows is read from there; None: it cannot be told
            continue
        here = places.kind(cwd) if cwd is not None else None
        near = here is not None or places.in_a_workspace(cwd)
        if here is not None and folder_rules._unpacks_here(program, words):
            if here in WORKSPACE_KINDS:
                waiting = waiting or places.unpacked(here)
            elif places.said(here):
                return places.said(here)
        removes = any(folder_rules._program(one) in REMOVERS for one in words)  # `cmd /c ren "W"` split again
        for word, arrow in [(words[0], False), *folder_rules._pointed(words)]:
            kind = _strongest(_word_kind(one, cwd, places, near=near) for one in _pieces(word))
            if kind is None:
                continue
            if kind == "unknown":
                return NOT_CHECKED
            if kind in HOLDING and removes and word is not words[0]:
                return places.whole(kind)
            changes = (kind == SECRET
                       or (kind in READ_ONLY and (arrow or program not in COMMAND_READERS))
                       or (kind in (RUN, ABOVE, OVER, OVER_THEIRS) and (arrow or program in CHANGERS)
                           and word is not words[0]))
            said = places.said(kind) if changes else None
            if said and kind in WORKSPACE_KINDS:
                waiting = waiting or said
            elif said:
                return said
    return waiting


def judge(kwargs: dict[str, Any], *, data_folder: str | Path, home: str | Path | None,
          base: Callable[[], str | None], resolve: Callable[[], Callable[[str], str] | None]) -> str | None:
    """`refusal` for one tool call as the guard's hook is handed it. Anything that fails refuses (`NOT_CHECKED`)."""
    try:
        try:
            where = base()
        except Exception:
            where = None
        try:
            reader = resolve()
        except Exception:
            reader = None
        return refusal(kwargs.get("tool_name"), kwargs.get("args"), data_folder=data_folder, base=where,
                       resolve=reader, home=home)
    except Exception:
        return NOT_CHECKED
