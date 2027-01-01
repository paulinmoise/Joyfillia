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
"""Unicode's own classes the eye cannot see or trust on a card: control, format (bidi overrides and isolates,
zero-width ones, tags), surrogate, private use, unassigned, line and paragraph separators."""
DEFAULT_IGNORABLE = (
    (0x034F, 0x034F), (0x115F, 0x1160), (0x17B4, 0x17B5), (0x180B, 0x180D), (0x180F, 0x180F), (0x2065, 0x2065),
    (0x3164, 0x3164), (0xFE00, 0xFE0F), (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0xE0000, 0xE0FFF),
)
"""Unicode's Default_Ignorable_Code_Point beyond the format class: Other_Default_Ignorable_Code_Point and the
variation selectors, as DerivedCoreProperties.txt lists them. The language's `unicodedata` does not carry that
property, so its lines are written here; `brain/notes.ts` asks the same property of its own regular expressions."""
FILLERS = frozenset({0x2800, 0x2D7F, 0x1107F, 0x113D0, 0x11A47, 0x11A99, 0x11F42, 0x13441, 0x13442, 0x16FE4, 0x1D159})
"""Characters that show nothing which no class above names: the blank braille pattern, the Tifinagh consonant
joiner, the Brahmi number joiner, the Tulu-Tigalari conjoiner, the Zanabazar and Soyombo subjoiners, the Kawi
conjoiner, the two blank Egyptian hieroglyphs, the Khitan filler and the musical null notehead."""
_EMOJI_JOINER, _PRESENTATION, _KEYCAP = "\u200d", ("\ufe0e", "\ufe0f"), "\u20e3"
_SKIN = range(0x1F3FB, 0x1F400)


def _unseen(c: str) -> bool:
    code = ord(c)
    return (
        unicodedata.category(c) in UNSEEN
        or code in FILLERS
        or any(low <= code <= high for low, high in DEFAULT_IGNORABLE)
    )


def _pictograph(c: str) -> bool:
    return unicodedata.category(c) == "So" and ord(c) not in FILLERS


def _part_of_an_emoji(chars: list[str], at: int) -> bool:
    """A joiner or a presentation selector that belongs to an emoji sequence, so it is seen as part of it: the
    joiner between two pictographs (each perhaps with its selector or skin tone), a selector right after a
    pictograph or in a keycap (`1`, the selector, the enclosing keycap). Anywhere else it is unseen."""
    c, after = chars[at], chars[at + 1] if at + 1 < len(chars) else ""
    if c in _PRESENTATION:
        before = chars[at - 1] if at else ""
        return bool(before) and (_pictograph(before) or (before in "0123456789#*" and after == _KEYCAP))
    if c == _EMOJI_JOINER:
        back = at - 1
        while back >= 0 and (chars[back] in _PRESENTATION or ord(chars[back]) in _SKIN):
            back -= 1
        return back >= 0 and _pictograph(chars[back]) and bool(after) and _pictograph(after)
    return False


_JOINERS = ("\u200c", "\u200d")
_MARKS = ("\u200e", "\u200f")
_TAG_RANGE = range(0xE0000, 0xE0080)
_FLAGS = frozenset(
    tuple("\U0001f3f4" + "".join(chr(0xE0000 + ord(letter)) for letter in region) + "\U000e007f")
    for region in ("gbeng", "gbsct", "gbwls")
)
"""The only flags made of tags (England, Scotland, Wales), whole. Any other run of tags may carry hidden words
(review 325): it is refused, wherever it stands."""
_FLAG_LENGTH = 7


def _plain(c: str, kinds: str) -> bool:
    """`c` is a character of one of `kinds` (Unicode's first letters: "L" letters, "M" marks) that shows itself."""
    return bool(c) and unicodedata.category(c)[0] in kinds and not _unseen(c)


def _ascii_letter(c: str) -> bool:
    return c.isascii() and c.isalpha()


def _right_to_left(c: str) -> bool:
    """A letter that reads right to left (Hebrew, Arabic and their kin)."""
    return _plain(c, "L") and unicodedata.bidirectional(c) in ("R", "AL")


def _in_its_place(chars: list[str], at: int) -> bool:
    """In text written in lines (brief 320, the orchestrator's ruling after review 323): a sign ordinary writing
    needs, where it hides nothing and turns nothing around. One non-joiner or joiner directly between two letters or
    marks, never two ASCII letters (Persian, Urdu, the Indian scripts, Sinhala); one left-to-right or right-to-left
    mark directly beside a letter that reads right to left, never at either end and never beside another unseen sign
    (Arabic, Hebrew); the tags of one of the three
    flags made of tags (`_FLAGS`), whole and exactly."""
    c = chars[at]
    before, after = chars[at - 1] if at else "", chars[at + 1] if at + 1 < len(chars) else ""
    if c in _JOINERS:
        # Never between two ASCII letters: there it hides nothing, but makes a look-alike that an exact match
        # and a word filter miss (review 325).
        return _plain(before, "LM") and _plain(after, "LM") and not (_ascii_letter(before) and _ascii_letter(after))
    if c in _MARKS:
        # Only beside a letter that reads right to left: beside any other it can turn numbers around (review 325).
        return bool(before) and bool(after) and not _unseen(before) and not _unseen(after) and (
            _right_to_left(before) or _right_to_left(after))
    if ord(c) in _TAG_RANGE:
        # One of the three flags, by a fixed compare of its seven characters: at most seven windows, so linear.
        return any(
            tuple(chars[start:start + _FLAG_LENGTH]) in _FLAGS
            for start in range(max(0, at - _FLAG_LENGTH + 1), at)
        )
    return False


def _unseen_at(chars: list[str], *, lines: bool = False) -> list[int]:
    """Where in `chars` stands a character the Owner cannot see: the one list `visible` writes by name. With `lines`,
    a sign in its place in ordinary writing is seen (`_in_its_place`). Read whole before anything is written."""
    found: list[int] = []
    base = False
    for at, c in enumerate(chars):
        kind = unicodedata.category(c)
        hidden = _unseen(c) and not _part_of_an_emoji(chars, at) and not (lines and _in_its_place(chars, at))
        if hidden or (kind.startswith("M") and not base):
            found.append(at)
            base = False
        else:
            base = base if kind.startswith("M") else not (c.isspace() or c == '"')
    return found


def visible(text: str, *, mark: str | None = None, lines: bool = False) -> str:
    """`text` with every character the Owner cannot see written as its code in brackets, [U+202E]: what Unicode
    classes as unseen (`UNSEEN`, `DEFAULT_IGNORABLE`), the `FILLERS` no class names, and a combining mark that stands
    on nothing (at the start, after a space, a quote or a character written so). A joiner inside an emoji sequence
    is part of it. What the Owner reads is all there is; no character a reader could take for the end of a line is
    left raw. `mark` writes each as that instead (the delete card's file names, "?"). With `lines`, a sign in its
    place in ordinary writing (`_in_its_place`) is left as it is: how a note draws a Memory. A card draws every one
    by code, as the screens' table (`unseen.cases.json`) says. Never raises. Not idempotent with `lines` (review 325,
    left on purpose): a joiner judged by raw neighbours that are then drawn by code keeps its sign, so drawing twice
    may differ from once; the check (`shows_as_is`) is always asked of the raw text, so nothing hides."""
    chars = list(text)
    out = list(chars)
    for at in _unseen_at(chars, lines=lines):
        out[at] = f"[U+{ord(chars[at]):04X}]" if mark is None else mark
    return "".join(out)


def visible_lines(text: str) -> str:
    """Text written in lines (a worker's report, what a command printed) with every sign that does not show written by
    its code: `visible(lines=True)`, its line ends and tabs kept. The one way such text is drawn: a worker's report to
    the Boss (`reports.py`) and a worker's pane (`task_work.py`) call it."""
    return "\n".join(
        "\t".join(_drawn(part) for part in line.split("\t")) for line in text.replace("\r\n", "\n").split("\n")
    )


def _drawn(part: str) -> str:
    # Plain letters all show: most such text is only that, and is not looked at sign by sign.
    return part if part.isascii() and part.isprintable() else visible(part, lines=True)


def _lines_of(text: str) -> list[str]:
    """Text written in lines, as `shows_as_is(lines=True)` reads it: split at each line break, a tab read as a space."""
    return text.replace("\r\n", "\n").replace("\t", " ").split("\n")


def shows_as_is(text: str, *, lines: bool = False) -> bool:
    """Whether every character of `text` is seen as it is (`visible` changes nothing). A rule that refuses such
    text (a Loop's fields, `loops.py`; a page's name, `notes.py`) asks this. With `lines`, text written in lines (a
    Memory, `store.py`; a line of a note, `notes.py`): a line break (`\n`, `\r\n`) and a tab pass as what they are,
    and so does a sign in its place in ordinary writing (`_in_its_place`); every other control, direction or
    zero-width sign is still unseen (brief 320)."""
    return all(visible(line, lines=lines) == line for line in (_lines_of(text) if lines else [text]))


DIRECTION = frozenset({0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)})
"""The signs that turn the order of text around: the marks, embeddings, overrides and isolates."""
ZERO_WIDTH = frozenset({0x180E, 0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF})
_KINDS = (
    ("sign that turns text around", "signs that turn text around"),
    ("zero-width sign", "zero-width signs"),
    ("control sign", "control signs"),
    ("sign that does not show on screen", "signs that do not show on screen"),
)


def unseen_said(text: str, *, lines: bool = False) -> str:
    """What in `text` does not show, said by kind and count, never quoted: a refusal carries no hidden sign back
    into a conversation (brief 320). '' when everything shows (`shows_as_is`)."""
    counts = [0] * len(_KINDS)
    for line in _lines_of(text) if lines else [text]:
        chars = list(line)
        for at in _unseen_at(chars, lines=lines):
            code = ord(chars[at])
            kind = 0 if code in DIRECTION else 1 if code in ZERO_WIDTH else 2 if unicodedata.category(chars[at]) == "Cc" else 3
            counts[kind] += 1
    said = [f"{n} {one if n == 1 else many}" for n, (one, many) in zip(counts, _KINDS) if n]
    return ", ".join(said[:-1]) + (" and " if len(said) > 1 else "") + said[-1] if said else ""


class NotAsShown(Exception):
    """What the press would act on is no longer what the card showed. Nothing was done."""


def digest(what: object) -> str:
    """The fingerprint of what a card shows: plain JSON (lists, strings, numbers, booleans, None)."""
    return hashlib.sha256(json.dumps(what, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def check(sent: object, what: object, said: str) -> None:
    """Refuse (`NotAsShown`, with `said`) unless `sent` is the digest of `what`, as it is now."""
    if not isinstance(sent, str) or sent != digest(what):
        raise NotAsShown(said)
