"""Which files an Agent reads as instructions: the one list (`INSTRUCTIONS`), the name test (`named`, `follows`), and
the guard's rule that an Agent's change to one in the Workspace its work stands in asks the Owner (`check`, brief 318).

Such a file tells every later Agent in its folder what to do, so one poisoned turn outlives its conversation (review
067). The Library (`library.an_agent_follows`: what an item adds is shown whole), the notes' page names (`notes.py`)
and the hold on other Workspaces (`own_places`, through the Library) read the list here. The guard calls `check` as
one entry of its `RULES`.

The rule judges the Workspace the work stands in (a copy of its folder included); the other Workspaces are
`own_places.workspace_verdict`'s, which asks a Member and refuses anyone else. It reads a call as the file tools name
their paths (`folder.named_paths`), each as written and where it leads, and a command word by word through the one
command reader (`handed`): a word that can name an instruction file asks unless its program only reads
(`folder.ONLY_READ`) and no arrow points at it. Words are matched whole and in their parts, so a name inside a
one-liner (`python -c "open('AGENTS.md','w')"`) asks too. It fails closed: a matching name whose place cannot be told
(no known folder, Workspaces that cannot be read) asks. Some calls that only read ask as well (`cp AGENTS.md b.md`,
`git diff AGENTS.md`): the card says "use or change".

What it does not see: a script the Agent writes and then runs, an archive unpacked, a git command that changes the
whole tree, and a folder copied, moved or deleted whole that holds an instruction file. The Owner's own edits (the
Files screen, an editor) never reach a tool hook.
"""

from __future__ import annotations

import fnmatch
import os
import re
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from . import folder as folder_rules
from . import handed
from .actions import Ask, Call
from .shown import visible

INSTRUCTIONS = frozenset({
    # read by the engine (`agent/prompt_builder.py`, `agent/subdirectory_hints.py`); SOUL.md from an Agent's home
    "agents.md", "agents.override.md", "claude.md", "hermes.md", ".hermes.md", ".cursorrules", "soul.md",
    # read by the coding programs a hand-off starts, and by the other common coding tools an Owner may open a folder with
    "claude.local.md", "gemini.md", "copilot-instructions.md", ".windsurfrules", ".clinerules",
})
"""File names read as an Agent's instructions, in any folder and compared without case."""
SETTINGS_FOLDERS = frozenset({".claude", ".codex", ".gemini", ".cursor"})
"""Folders whose files coding tools read as settings, rules and hooks, which can run a program: everything in them is
taken like an instruction file (`follows`)."""

_SHORT = re.compile(r"([^~]{1,6})~\d+(?:\.[^.]*)?")
_PATTERN = frozenset("*?[")
_FOLDED = {name: re.sub(r"[. ]", "", name) for name in INSTRUCTIONS}


def _plain(part: str) -> str:
    """One part of a path as Windows reaches it: `AGENTS.md.`, `AGENTS.md ` and `AGENTS.md::$DATA` are `agents.md`."""
    return part.split(":", 1)[0].rstrip(". ").casefold()


def named(part: str, *, folder: str | None = None) -> bool:
    """Whether one part of a path can reach an instruction file: in any case, with a trailing dot or space or a stream,
    by an 8.3 short name (`HERMES~1.MD`), or by a shell pattern that takes one (`A*.md`). A pattern is matched against
    what `folder` holds when it is given and can be listed; otherwise against the names, so it is taken."""
    plain = _plain(part)
    if not plain:
        return False
    if plain in INSTRUCTIONS:
        return True
    short = _SHORT.fullmatch(plain)
    if short and any(folded.startswith(short.group(1)) for folded in _FOLDED.values()):
        return True
    if not _PATTERN & set(plain):
        return False
    if folder is not None:
        try:
            held = [_plain(entry) for entry in os.listdir(folder)]
        except OSError:
            held = None  # a folder that cannot be listed may hold any name: taken
        if held is not None:
            return any(name in INSTRUCTIONS and fnmatch.fnmatchcase(name, plain) for name in held)
    return any(fnmatch.fnmatchcase(name, plain) for name in INSTRUCTIONS)


def _settings_folder(part: str, *, last: bool = False) -> bool:
    """Whether one part of a path can reach a coding tool's settings folder: in any case, with a trailing dot or space
    or a stream, by its short name (`CLAUDE~1`), or, as the last part, by a pattern that takes one (`.c*`)."""
    plain = _plain(part)
    short = _SHORT.fullmatch(plain)
    if plain in SETTINGS_FOLDERS or (short and any(name[1:].startswith(short.group(1)) for name in SETTINGS_FOLDERS)):
        return True
    return last and bool(_PATTERN & set(plain)) and any(fnmatch.fnmatchcase(name, plain) for name in SETTINGS_FOLDERS)


def follows(path: str) -> bool:
    """Whether a path (either slash a separator) names a file an Agent reads as instructions: its last part by name,
    or anything in a coding tool's settings folder, that folder itself included (`.cursor/rules/*.mdc` among them)."""
    parts = [part for part in re.split(r"[\\/]", path) if part]
    if not parts:
        return False
    return named(parts[-1]) or any(_settings_folder(part, last=at == len(parts) - 1) for at, part in enumerate(parts))


def in_settings_folder(path: str) -> bool:
    """Whether `path` is in a coding tool's settings folder, or is one."""
    parts = [part for part in re.split(r"[\\/]", path) if part]
    return any(_settings_folder(part, last=at == len(parts) - 1) for at, part in enumerate(parts))


# ── the guard's rule (brief 318) ─────────────────────────────────────────────

HEADLINE = "An Agent wants to use or change a file that Agents read as instructions"
EXPLAINED = "Agents that work in this folder follow what it says, so a change here stays after this conversation."
SETTINGS_EXPLAINED = ("Coding tools read the settings in this folder, and a hook there can run a program, so a change "
                      "here stays after this conversation.")
"""The card's first line and words. Where nobody can answer, the Agent is told `actions.refusal("folder")`."""

_ARROW = re.compile(r"^(?:\d*|&)>>?[|&]?$")
_PARTS = re.compile(r"[\s'\"(),;=`<>|&{}]+")


def _words(text: str, here: str | None, depth: int = 0) -> Iterable[tuple[list[str], bool]]:
    """Each command of a line, past what only runs it, with whether its program only reads; the lines it hands on
    (`bash -c`, `cmd /c`) are read as lines of their own, to the reader's depth."""
    for words in handed.commands(text):
        if not words:
            continue
        read = handed.read(words, here, files=False)
        found = read.words or words
        yield found, handed.program(found[0]) in folder_rules.ONLY_READ
        if depth < handed.MAX_DEPTH:
            for line in read.lines:
                yield from _words(line, here, depth + 1)


def _changed_words(words: list[str], reads: bool) -> list[str]:
    """The words of one command that may name what it changes: what follows an arrow always; the rest, whole and in
    their parts, unless the program only reads."""
    found: list[str] = []
    pointed = False
    for word in words[1:]:
        if _ARROW.match(word):
            pointed = True
            continue
        if ">" in word and not word.startswith(("'", '"')):
            before, _, after = word.rpartition(">")
            found.append(after.lstrip("|&"))
            word = before.rstrip("0123456789&")
        if pointed or not reads:
            found += [word, *[part for part in _PARTS.split(word) if part and part != word]]
        pointed = False
    return found


def _whole(word: str, here: str | None) -> str | None:
    word = os.path.expanduser(word)
    if os.path.isabs(word):
        return os.path.normpath(word)
    return os.path.normpath(os.path.join(here, word)) if here else None


def _instruction(whole: str | None, written: str) -> str | None:
    """The instruction file a path names, as written or where its links lead; None when it names none."""
    last = re.split(r"[\\/]", written.rstrip("\\/"))[-1]
    if named(last, folder=os.path.dirname(whole) if whole else None) or follows(written):
        return whole or written
    if whole and os.path.lexists(whole):
        real = os.path.realpath(whole)
        if follows(real):
            return real
    return None


def changed(tool_name: Any, args: Any, *, base: str | None, resolve: Callable[[str], str],
            workspaces: Iterable[tuple[str, str]] | None) -> str | None:
    """The first instruction file in the Workspace the work stands in that the call may change, as a path; None when
    there is none. `base`: the folder the work runs in (None: not known); `resolve`: a path as a file tool reads it;
    `workspaces`: (name, folder) of every Workspace, None when they cannot be read. Where a matching name's place
    cannot be told, it is taken as inside."""
    if tool_name == "process_manage":  # typed into a running program: a shell there runs it as a command
        typed = args.get("data") if isinstance(args, Mapping) and args.get("action") in ("write", "submit") else None
        tool_name, args = ("terminal", {"command": typed}) if isinstance(typed, str) else (None, None)
    places: list[tuple[str | None, str]] = []
    if tool_name in folder_rules.WRITERS:
        for path in folder_rules.named_paths(tool_name, args):
            places.append((_whole(path, base), path))
            try:
                places.append((resolve(path), path))
            except Exception:
                places.append((None, path))  # where the tool would read it cannot be told
    elif tool_name == "terminal" and isinstance(args, Mapping) and isinstance(args.get("command"), str):
        here = handed.working_folder(dict(args), base)
        carried, folders = [], []
        for words, reads in _words(args["command"], here):
            for word in _changed_words(words, reads):
                whole = _whole(word, here)
                places.append((whole, word))
                if follows(re.split(r"[\\/]", word.rstrip("\\/"))[-1]):
                    carried.append(word)
                elif whole and (os.path.isdir(whole) or word.endswith(("/", "\\"))):
                    folders.append(whole)
        # A file or a settings folder carried into a folder by its own name (`mv /tmp/AGENTS.md site/`).
        places += [(os.path.join(into, os.path.basename(one.rstrip("\\/"))), one) for one in carried for into in folders]
    else:
        return None
    holders = _holders(base, workspaces)
    for whole, written in places:
        found = _instruction(whole, written)
        if found is None:
            continue
        if holders is None or whole is None:
            return found  # where it is cannot be told: taken as inside
        if any(folder_rules.inside(one, held) for one in {found, os.path.realpath(found)} for held in holders):
            return found
    return None


def _holders(base: str | None, workspaces: Iterable[tuple[str, str]] | None) -> list[str] | None:
    """The folder of the Workspace the work stands in, as written and where it leads; every Workspace's when where the
    work stands is not known; None when the Workspaces cannot be read."""
    if workspaces is None:
        return None
    listed = [(name, folder) for name, folder in workspaces if folder]
    if base is None:
        return [one for _, folder in listed for one in (folder, os.path.realpath(folder))]
    found = folder_rules.workspace_of(os.path.realpath(base), [(name, os.path.realpath(folder)) for name, folder in listed])
    found = found or folder_rules.workspace_of(base, listed)
    return [] if found is None else [found[1], os.path.realpath(found[1])]


def check(call: Call) -> Ask | None:
    """The guard's rule: a card when the call may change an instruction file in the Workspace its work stands in."""
    task_id = str(call.hook.get("task_id") or "")
    try:
        base = folder_rules.hermes_base(task_id)
        resolve = folder_rules.hermes_resolve(task_id)
    except Exception:
        base, resolve = None, os.path.normpath
    try:
        workspaces = [(one.name, one.folder) for one in call.books.store.workspaces()] if call.books else None
    except Exception:
        workspaces = None  # cannot be read: every matching name asks
    found = changed(call.tool, call.args, base=base, resolve=resolve, workspaces=workspaces)
    if found is None:
        return None
    command = call.args.get("command") if call.tool == "terminal" else None
    shown = visible(found)
    why = SETTINGS_EXPLAINED if in_settings_folder(found) else EXPLAINED
    return Ask(kind="folder", headline=HEADLINE, to=shown, body=f"{shown}\n{why}",
               command=command if isinstance(command, str) else call.tool)
