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
# The only other flags a hand-off may carry: they say how to answer, and open nothing. Any flag
# that is not here (a settings file, more folders, agents, plug-ins, one that does not exist yet)
# makes the hand-off wait for the Owner: nobody here can vouch for what it lets the program do.
_TAKES_A_VALUE = {"--output-format", "--model", "--max-turns", "--permission-mode"}
_SAFE_MODES = {"default", "plan"}
# Without these two the program is not shut in. Its restricted mode takes away every tool that
# runs a command or fetches a page, ignores the settings files of the user and of the folder (an
# Agent could have written one there), and keeps the file tools inside the folder it is started
# in. The other leaves out every connected app of the Owner's own setup.
_SHUTS_IN = {"--restricted", "--strict-mcp-config"}
# These only take something away.
_TAKES_AWAY = {"--no-session-persistence", "--disable-slash-commands"}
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
    shut_in: set[str] = set()
    index = 1
    while index < len(words):
        word = words[index]
        index += 1
        if not word.startswith("-"):
            continue  # what the program is asked to do
        name, value = _flag(word)
        if name in _PRINT:
            continue
        if name in _ALLOWED:
            listed = True
            values = [value] if value is not None else []
            # The list may be one word with commas, or several words, up to the next flag.
            while value is None and index < len(words) and not words[index].startswith("-"):
                values.append(words[index])
                index += 1
            tools += [tool for part in values for tool in re.split(r"[,\s]+", part) if tool]
            continue
        if name in _SHUTS_IN and value is None:
            shut_in.add(name)
            continue
        if name in _TAKES_AWAY and value is None:
            continue
        if name not in _TAKES_A_VALUE:
            return False
        if value is None:
            value = words[index] if index < len(words) else ""
            index += 1
        if name == "--permission-mode" and value not in _SAFE_MODES:
            return False
    # No list at all leaves the program to its own defaults, which nobody here can vouch for.
    return shut_in == _SHUTS_IN and listed and bool(tools) and all(tool in FILE_TOOLS for tool in tools)


def briefing() -> str:
    """What an Agent is told about handing a Task to Claude Code: the one form that needs no
    Approval. Given only while the program is on the computer and not switched off."""
    return (
        "## Handing a Task to Claude Code\n"
        "For a larger piece of writing or code in files you may hand one Task to Claude Code. It works on the "
        "Owner's own plan and costs nothing extra. Start it in your Workspace's folder, in exactly this form:\n"
        '`claude -p "<the Task>" --restricted --strict-mcp-config --allowedTools "Read,Edit,Write,Glob,Grep" --max-turns 40`\n'
        "Write the whole Task into it in plain words, with the names of the files: it knows nothing of this "
        "conversation. It can only read and write files in that folder; it cannot run commands, browse or send. "
        "At most two hand-offs run at once in the Company. Read what it wrote before you report it as done."
    )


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
