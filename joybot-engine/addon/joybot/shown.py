"""What the Owner approves is exactly what he was shown (review 191, findings 2 and 5).

A card that asks the Owner to approve a change ("Keep the change", "Merge", "Move to Company memory")
is given `digest(what)`, made when the card is made from everything the press would act on: the lines
and the Memories by their identity, and their words. The press sends it back. The door makes it again
from what is there now (`check`) and acts only when the two are the same: a change that grew, or that
differs in any way since it was shown, is refused with `NotAsShown` (409 at the door), nothing is done,
and the card is read again.

What the Owner can see at all is here too, the one list for every card (review 201, finding 1):
`visible` writes each character he cannot see or trust as its code in brackets, [U+202E], and
`shows_as_is` tells whether a text has none. The plugin door, the delete card (`actions.py`), a Loop's
fields and the Brain's cards ask these.
"""

from __future__ import annotations

import hashlib
import json
import unicodedata


UNSEEN = frozenset({"Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp"})
"""Kinds of character the eye cannot see or cannot trust on a card: controls (DEL and C1 among them), format
characters (bidi overrides and isolates, zero-width ones, tag characters), surrogates, private and unassigned ones,
line and paragraph separators. Each is written on the card as its code in brackets."""
UNSEEN_CODES = frozenset(
    {0x034F, 0x115F, 0x1160, 0x180B, 0x180C, 0x180D, 0x180F, 0x2800, 0x3164, 0xFFA0}
    | set(range(0xFE00, 0xFE10))
    | set(range(0xE0100, 0xE01F0))
)
"""Characters of other kinds that show nothing or change nothing the eye sees: the combining grapheme joiner, the
Hangul fillers, the Mongolian free variation selectors, the blank braille pattern and every variation selector."""


def visible(text: str, *, mark: str | None = None) -> str:
    """`text` with every character of `UNSEEN` and `UNSEEN_CODES` written as its code in brackets, [U+202E], and a
    combining mark that stands on nothing (at the start, after a space, a quote or a character written so): what the
    Owner reads is all there is. No character a reader could take for the end of a line is left raw. `mark` writes
    each as that instead (the delete card's file names, "?")."""
    out: list[str] = []
    base = False
    for c in text:
        kind = unicodedata.category(c)
        if kind in UNSEEN or ord(c) in UNSEEN_CODES or (kind.startswith("M") and not base):
            out.append(f"[U+{ord(c):04X}]" if mark is None else mark)
            base = False
        else:
            out.append(c)
            base = base if kind.startswith("M") else not (c.isspace() or c == '"')
    return "".join(out)


def shows_as_is(text: str) -> bool:
    """Whether every character of `text` is seen as it is (`visible` changes nothing): no character of `UNSEEN` or
    `UNSEEN_CODES`, no combining mark on nothing, no new line. A rule that refuses such text (a Loop's fields,
    `loops.py`; a note's changed line, `notes.py`) asks this."""
    return visible(text) == text


class NotAsShown(Exception):
    """What the press would act on is no longer what the card showed. Nothing was done."""


def digest(what: object) -> str:
    """The fingerprint of what a card shows: plain JSON (lists, strings, numbers, booleans, None)."""
    return hashlib.sha256(json.dumps(what, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def check(sent: object, what: object, said: str) -> None:
    """Refuse (`NotAsShown`, with `said`) unless `sent` is the digest of `what`, as it is now."""
    if not isinstance(sent, str) or sent != digest(what):
        raise NotAsShown(said)
