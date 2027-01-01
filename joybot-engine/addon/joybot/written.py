"""What a call would write into a file Agents follow, as the Owner reads it before the yes (brief 368).

An instruction file and a skill are lasting orders, so their card shows the words, never only the path: all that
`write_file` would write, what goes and what comes of a `patch`, and of a command, whose words cannot be known, that
they cannot be shown. `instructions.check` and the guard make the words (`of`); `outside.py` and `actions.py` put them
on the card and in the kept request (`drawn`), uncut; the guard refuses a call whose words cannot be shown (`problem`).

Words that hold a secret are refused (`WOULD_HIDE`): the card shows every word, or there is no card. `drawn` masks all the
same, in the words as they were written, before a mark is drawn beside them: the masking knows a line by its start
(`password: x`, not `- password: x`). Each line is set in, as a Loop's prompt is, so none can pass for a line
of Joyfillia's own, and each sign that does not show is written as its code (`shown.visible`).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from itertools import groupby
from typing import Any

from .shown import visible

SAYS = "What the file would say:"
EMPTY = "The file would be empty."
CHANGES = "What goes (-) and what comes (+):"
CHANGES_ALL = "What goes (-) and what comes (+), everywhere it stands:"
CANNOT_SHOW = "The new words cannot be shown here, because a command makes them. Approve only if you expected it."
MASKED = "Some of these words look like a key or a password, so they are hidden here."
TOO_LONG = (
    "JoyBot: these words do not fit whole on the Owner's card, so nothing was changed. Make the change in smaller parts "
    "with patch, or ask the Owner to write it."
)
WOULD_HIDE = (
    "JoyBot: these words hold something that looks like a key or a password. The Owner's card would hide it, so nothing "
    "was changed. Keep keys and passwords out of files Agents follow. If it is none, say it as a sentence with no "
    "colon or equals sign (\"The password is kept in the Vault.\"), or ask the Owner to write it."
)
NOT_CHECKED = (
    "JoyBot: these words could not be checked for keys and passwords, so the Owner cannot be shown them and nothing was "
    "changed. Do not try another way: tell the Owner."
)
MOST = 40_000
"""The most signs of words a card holds, counted as the window counts them (UTF-16); the window itself takes no card
past 65,536 (`approval-door.ts`, `MOST_TEXT`)."""


@dataclass(frozen=True)
class Written:
    """`head`: the line over the words. `parts`: runs of lines, each with its mark: '-' goes, '+' comes, ' ' stays, ''
    has none."""

    head: str
    parts: tuple[tuple[str, str], ...] = ()


def of(tool: object, args: object) -> Written:
    """What this call would write. For any tool but the file tools, that it cannot be shown."""
    given = args if isinstance(args, Mapping) else {}
    if tool == "write_file":
        content = _text(given.get("content"))
        return Written(SAYS, (("", content),)) if content.strip(" \t\r\n") else Written(EMPTY)
    if tool != "patch":
        return Written(CANNOT_SHOW)
    if given.get("mode") == "patch":
        lines = _lines(_text(given.get("patch")))
        marked = groupby(lines, key=lambda line: line[0] if line[:1] in ("-", "+", " ") else "")
        return Written(CHANGES, tuple((mark, "\n".join(line[len(mark):] for line in run)) for mark, run in marked))
    old, new = _text(given.get("old_string")), _text(given.get("new_string"))
    return Written(CHANGES_ALL if given.get("replace_all") else CHANGES,
                   tuple((mark, text) for mark, text in (("-", old), ("+", new)) if text))


def drawn(words: Written, hide: Callable[[str], str]) -> str:
    """The words as the card shows them, whole. `hide` masks what must not be shown (`outside._checked`); when it hid
    anything, the last line says so."""
    lines, masked = [words.head], False
    for mark, text in words.parts:
        kept = hide(text)
        masked = masked or kept != text
        before = f"  {mark} " if mark else "  "
        lines += [before + visible(line.replace("\t", "    ")) for line in _lines(kept)]
    return "\n".join([*lines, MASKED] if masked else lines)


def problem(words: Written, hide: Callable[[str], str], *, unchecked: str | None = None) -> str | None:
    """Why the Owner cannot be shown these words whole, as the Agent is told it; None when he can. `unchecked`: what
    `hide` answers when it could not look."""
    if sum(len(text) for _, text in words.parts) > 2 * MOST:
        return TOO_LONG  # not worth drawing: only a line end's own sign is ever left out
    if unchecked is not None and any(hide(text) == unchecked != text for _, text in words.parts):
        return NOT_CHECKED
    if any(hide(text) != text for _, text in words.parts):
        return WOULD_HIDE  # what the card hides, the file would still say, whole sentences of it too (review 377)
    return TOO_LONG if len(drawn(words, hide).encode("utf-16-le")) > 2 * MOST else None


def _text(value: Any) -> str:
    return value if isinstance(value, str) else "" if value is None else str(value)


def _lines(text: str) -> list[str]:
    """Text as lines, either line end taken, the one at its very end none of its own."""
    return text.replace("\r\n", "\n").removesuffix("\n").split("\n")
