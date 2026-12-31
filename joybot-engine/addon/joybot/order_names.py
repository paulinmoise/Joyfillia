"""Which file names an Agent reads as its instructions: the one list (`INSTRUCTIONS`) and the name test (`named`,
`follows`). `instructions.py` (the guard's rule), `orders_on_disk.py`, the Library (`library.an_agent_follows`) and the
notes' page names (`notes.py`) read it."""

from __future__ import annotations

import fnmatch
import os
import re

INSTRUCTIONS = frozenset({
    # read by the engine (`agent/prompt_builder.py`, `agent/subdirectory_hints.py`); SOUL.md from an Agent's home
    "agents.md", "agents.override.md", "claude.md", "hermes.md", ".hermes.md", ".cursorrules", "soul.md",
    # read by the coding programs a hand-off starts, and by the other common coding tools an Owner may open a folder with
    "claude.local.md", "gemini.md", "qwen.md", "copilot-instructions.md", ".windsurfrules", ".clinerules",
})
"""File names read as an Agent's instructions, in any folder and compared without case."""
SETTINGS_FILES = frozenset({".mcp.json"})
"""Files a coding tool reads as settings that start programs: taken like an instruction file, kept off the notes'
page names (`notes.py` reads `INSTRUCTIONS` only)."""
SETTINGS_FOLDERS = frozenset({".claude", ".codex", ".gemini", ".cursor", ".clinerules", ".windsurf", ".roo", ".hermes",
                              ".github/instructions"})
"""Folders whose files coding tools read as rules, settings and hooks, which can run a program (`.hermes`: as the
engine's own gate takes it, `tools/file_tools_write_guards.py`): everything in them is taken like an instruction file
(`follows`). A folder of two parts is matched part by part."""

_NAMES = INSTRUCTIONS | SETTINGS_FILES
_SHORT = re.compile(r"([^~]{1,6})~\d+(?:\.[^.]*)?")
PATTERN = frozenset("*?[")
JOINED = re.compile(r"['\"]\s*\+|\+\s*['\"]")
MADE = re.compile(r"[$`{]|" + JOINED.pattern)
"""A part of a word the shell or PowerShell fills in when it runs (`${X}`, `$(…)`, a backtick, `{a,b}`, `'A'+'B'`):
what it names cannot be told here."""
_FOLDED = {name: re.sub(r"[. ]", "", name) for name in _NAMES}
_SINGLE = frozenset(folder for folder in SETTINGS_FOLDERS if "/" not in folder)
_DEEP = tuple(tuple(folder.split("/")) for folder in SETTINGS_FOLDERS if "/" in folder)


def plain_part(part: str) -> str:
    """One part of a path as Windows reaches it: `AGENTS.md.`, `AGENTS.md ` and `AGENTS.md::$DATA` are `agents.md`."""
    return part.split(":", 1)[0].rstrip(". ").casefold()


def holds_one(folder: str) -> bool:
    """Whether `folder` holds, at its top, an instruction file or a coding tool's settings folder. A folder that cannot
    be listed may hold anything: it does."""
    try:
        held = [plain_part(entry) for entry in os.listdir(folder)]
    except OSError:
        return True
    return any(name in _NAMES or name in _SINGLE for name in held)


def named(part: str, *, folder: str | None = None) -> bool:
    """Whether one part of a path can reach an instruction file: in any case, with a trailing dot or space or a stream,
    by an 8.3 short name (`HERMES~1.MD`), by a shell pattern that takes one (`A*.md`), or by a name made when the
    command runs (`MADE`). A pattern is matched against what `folder` holds when it is given and can be listed, and a
    made name is taken when `folder` holds one (`holds_one`); with no folder to look in, both are taken."""
    if MADE.search(part):
        return folder is None or holds_one(folder)
    plain = plain_part(part)
    if not plain:
        return False
    if plain in _NAMES:
        return True
    short = _SHORT.fullmatch(plain)
    if short and any(folded.startswith(short.group(1)) for folded in _FOLDED.values()):
        return True
    if not PATTERN & set(plain):
        return False
    if folder is not None:
        try:
            held = [plain_part(entry) for entry in os.listdir(folder)]
        except OSError:
            held = None  # a folder that cannot be listed may hold any name: taken
        if held is not None:
            return any(name in _NAMES and fnmatch.fnmatchcase(name, plain) for name in held)
    return any(fnmatch.fnmatchcase(name, plain) for name in _NAMES)


def _settings_folder(part: str, *, last: bool = False) -> bool:
    """Whether one part of a path can reach a coding tool's settings folder: in any case, with a trailing dot or space
    or a stream, by its short name (`CLAUDE~1`), or, as the last part, by a pattern that takes one (`.c*`)."""
    plain = plain_part(part)
    short = _SHORT.fullmatch(plain)
    if plain in _SINGLE or (short and any(name[1:].startswith(short.group(1)) for name in _SINGLE)):
        return True
    return last and bool(PATTERN & set(plain)) and any(fnmatch.fnmatchcase(name, plain) for name in _SINGLE)


def in_settings_folder(path: str) -> bool:
    """Whether `path` is in a coding tool's settings folder, or is one."""
    parts = [part for part in re.split(r"[\\/]", path) if part]
    plain = [plain_part(part) for part in parts]
    if any(tuple(plain[at:at + len(deep)]) == deep for deep in _DEEP for at in range(len(plain))):
        return True
    return any(_settings_folder(part, last=at == len(parts) - 1) for at, part in enumerate(parts))


def follows(path: str) -> bool:
    """Whether a path (either slash a separator) names a file an Agent reads as instructions: its last part by name,
    or anything in a coding tool's settings folder, that folder itself included (`.cursor/rules/*.mdc` among them)."""
    parts = [part for part in re.split(r"[\\/]", path) if part]
    if not parts:
        return False
    return named(parts[-1]) or in_settings_folder(path)
