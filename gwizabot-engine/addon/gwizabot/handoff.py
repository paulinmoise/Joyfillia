"""Hand-offs: an Agent starting the Owner's own Claude Code or Codex program for part of its work.

Which commands are a hand-off, and whether one is held to file tools. Rules only, standard
library only. What such a program does by itself passes neither Approval nor a Budget, so a
hand-off that may do more than read and write files is put to the Owner like a send, and every
hand-off draws on the Owner's one subscription, so two run at once at most.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

AT_ONCE = 2
"""How many hand-offs may run at the same time, for the whole Company."""
COUNTS_FOR_S = 2 * 60 * 60
"""How long a hand-off that was never seen to finish still counts as running. The program that
started it may have died with the engine."""
TWO_RUNNING = "Two hand-offs are already running. Do this part yourself, or try again when one has finished."

NAMES = {"claude": "Claude Code", "codex": "Codex"}
FILE_TOOLS = frozenset({"Read", "Edit", "Write", "Glob", "Grep"})
"""Claude Code's own names for the tools that only read and write files."""

_EXTENSIONS = (".exe", ".cmd", ".bat", ".ps1")
_PRINT = {"-p", "--print"}
_ALLOWED = {"--allowedtools", "--allowed-tools"}
# Flags that let Claude Code do more than its list of tools says.
_OPENS_MORE = {"--dangerously-skip-permissions", "--allow-dangerously-skip-permissions", "--mcp-config"}
_SAFE_MODES = {"default", "plan"}
_CODEX_RUNS = {"exec", "e"}


@dataclass(frozen=True)
class Handoff:
    program: str
    """'claude' or 'codex'."""
    file_tools_only: bool
    """Whether the command itself holds the program to reading and writing files."""


def _program(word: str) -> str:
    name = re.split(r"[/\\]", word.lower())[-1]
    for extension in _EXTENSIONS:
        if name.endswith(extension):
            return name[: -len(extension)]
    return name


def _flag(word: str) -> tuple[str, str | None]:
    """A flag's name in lower case, and the value written onto it with `=`, if any."""
    name, joined, value = word.partition("=")
    return name.lower(), value if joined else None


def _claude_file_tools_only(words: list[str]) -> bool:
    tools: list[str] = []
    listed = False
    index = 1
    while index < len(words):
        name, value = _flag(words[index])
        index += 1
        if name in _OPENS_MORE:
            return False
        if name == "--permission-mode":
            mode = value if value is not None else (words[index] if index < len(words) else "")
            if mode not in _SAFE_MODES:
                return False
        if name in _ALLOWED:
            listed = True
            values = [value] if value is not None else []
            # The list may be one word with commas, or several words, up to the next flag.
            while value is None and index < len(words) and not words[index].startswith("-"):
                values.append(words[index])
                index += 1
            tools += [tool for part in values for tool in re.split(r"[,\s]+", part) if tool]
    # No list at all leaves the program to its own defaults, which nobody here can vouch for.
    return listed and bool(tools) and all(tool in FILE_TOOLS for tool in tools)


def read(words: list[str]) -> Handoff | None:
    """The hand-off those words start, if they start one: `claude -p …`, `claude --print …` or
    `codex exec …`. `words` are one command, from its program on. Asking a program for its
    version, or anything else that does not hand it work, is not a hand-off."""
    if not words or not words[0]:
        return None
    program = _program(words[0])
    if program == "claude" and any(_flag(word)[0] in _PRINT for word in words[1:]):
        return Handoff("claude", _claude_file_tools_only(words))
    if program == "codex" and len(words) > 1 and words[1].lower() in _CODEX_RUNS:
        # Which of Codex's flags hold it to file tools is not known yet (the plan's check I), so
        # no hand-off to it is taken as held: each one is put to the Owner.
        return Handoff("codex", False)
    return None
