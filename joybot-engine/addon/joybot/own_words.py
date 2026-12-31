"""What an Agent says about its own work: one sentence for each file it changed, and a line for the save.

The rule this module owns: in what shape an Agent says it, when what it said is kept, and when it may be shown.
Called by `BrainProvider` (`__init__.py`), which teaches the layout and hands over each finished turn, and by the door
`/folders/history/changes`, which puts a kept sentence beside git's own answer.

An Agent can be wrong, can lie, and can be told what to write by a page it read. So a sentence is only ever put beside
what git says, never in its place, and:

- it is kept only when the turn's own steps, which the engine wrote and not the Agent, show that this Agent changed
  that file with a file tool, and git lists the file as changed in the folder of the Workspace the Session started in.
  A file changed by a command has no such step, so it has no sentence;
- it is shown only while the file is byte for byte what it was then, and no save was made since;
- it is one line, bounded, with no sign a person cannot see and nothing that looks like a key.

What does not pass is not kept, and the file shows as git gives it. Nothing is guessed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import secretscan, shown

MOST_LETTERS = 140
"""The longest sentence, and the longest line for a save. A longer one is refused, not cut: half a sentence can say
the opposite."""
MOST_FILES = 10
"""The most files read from one answer."""
_MOST_LINES = 60
"""How many lines from its end an answer is read."""

BRIEFING = "\n".join(
    [
        "# What you changed",
        "When you changed files in this Workspace's folder, end your answer with one line for each file, at most "
        f"{MOST_FILES}, then one line for all of it, in exactly this layout:",
        "CHANGED: <the file's path> | <what is different now, in at most 12 plain words>",
        "SAVE: <everything you changed since the last save, in at most 12 plain words>",
        "Write for a person who does not read code. Name only files you changed yourself; changed none, write no such "
        "line. When you also propose WORKERS, that split comes last. The Owner reads these lines in Save and share.",
    ]
)
"""What an Agent in a Session of a Workspace is taught, on a key and on the plan (`taught`)."""

_DRESSING = r"[\s>#*_`•\-]*"
_LINE = re.compile(rf"{_DRESSING}(CHANGED|SAVE)[*_`]*:[*_`]*(.*)", re.DOTALL)
_PASSED_BY = re.compile(rf"{_DRESSING}(?:(?:WORKERS?|IN)[*_`]*:.*)?", re.DOTALL | re.IGNORECASE)
"""What may stand among the lines at the end: nothing, a model's marks, and the split of `teams.SPLIT_BRIEFING`."""


@dataclass(frozen=True)
class Told:
    """What the end of one answer says: each file with its sentence, and the line for the save. Not yet checked."""

    changed: tuple[tuple[str, str], ...] = ()
    save: str = ""


def read(answer: object) -> Told:
    """The lines at the very end of an answer. The first line from the end that is none of them ends the reading, so a
    layout quoted higher up, from a web page for example, is not read."""
    if not isinstance(answer, str):
        return Told()
    changed: list[tuple[str, str]] = []
    save = ""
    for line in reversed(answer.rsplit("\n", _MOST_LINES)[-_MOST_LINES:]):
        found = _LINE.fullmatch(line)
        if found is None:
            if _PASSED_BY.fullmatch(line):
                continue
            break
        what, said = found.group(1), found.group(2).strip(" \r*")
        if what == "SAVE":
            save = save or said
            continue
        path, bar, about = said.partition("|")
        if bar:
            changed.append((path.strip(" `\"'"), about.strip(" ")))
    return Told(tuple(reversed(changed))[:MOST_FILES], save)


def sentence(said: object) -> str:
    """A sentence as it may be kept, or '' when it may not: one line, bounded, every sign of it seen, no key in it."""
    if not isinstance(said, str) or not said.strip() or len(said) > MOST_LETTERS or "\t" in said:
        return ""
    if not shown.shows_as_is(said, lines=True) or "\n" in said or secretscan.check_text("sentence", said):
        return ""
    return said
