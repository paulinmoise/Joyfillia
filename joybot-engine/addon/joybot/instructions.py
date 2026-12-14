"""Which files an Agent reads as instructions: the one list (`INSTRUCTIONS`) and the name test (`named`, `follows`).

Such a file tells every later Agent in its folder what to do, so one poisoned turn outlives its conversation (review
067). The Library (`library.an_agent_follows`: what an item adds is shown whole), the notes' page names (`notes.py`)
and the hold on other Workspaces (`own_places`, through the Library) read the list here.
"""

from __future__ import annotations

import fnmatch
import os
import re

INSTRUCTIONS = frozenset({
    # read by the engine (`agent/prompt_builder.py`, `agent/subdirectory_hints.py`); SOUL.md from an Agent's home
    "agents.md", "agents.override.md", "claude.md", "hermes.md", ".hermes.md", ".cursorrules", "soul.md",
    # read by the coding programs a hand-off starts, and by the other common coding tools an Owner may open a folder with
    "claude.local.md", "gemini.md", "copilot-instructions.md", ".windsurfrules", ".clinerules",
})
"""File names read as an Agent's instructions, in any folder and compared without case. `.cursor/rules/*.mdc` is taken
by its place (`follows`)."""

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


def follows(path: str) -> bool:
    """Whether a path (either slash a separator) names a file an Agent reads as instructions: its last part by name,
    or a rule of `.cursor/rules` (`*.mdc`)."""
    parts = [_plain(part) for part in re.split(r"[\\/]", path) if part]
    if not parts:
        return False
    rules = any(parts[at:at + 2] == [".cursor", "rules"] for at in range(len(parts) - 2))
    return named(parts[-1]) or (rules and parts[-1].endswith(".mdc"))
