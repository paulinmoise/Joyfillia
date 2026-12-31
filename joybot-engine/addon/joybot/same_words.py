"""Whether two Memories say the same words: the one rule for the nightly tidy-up, which merges copies (`tidy.py`), and
for the store, where a Memory written again in the same words is not reworded (`BrainStore.replace_note`).

It reads two texts and nothing else, and takes nothing of the add-on, so both may use it."""

from __future__ import annotations

_OPENING = "\"'“‘«(¡¿"
_CLOSING = ".,;:!?…\"'”’»)"
"""The signs of a sentence that may stand at a word's start or end. Nothing else is ever set aside: not a
dash, a currency sign, a percent, a slash or a bracket (`[x]` is a box ticked), and nothing inside a word."""
_ENDS_A_SENTENCE = ".!?…"
_ASKS = "?¿"
"""Never set aside, on either side: "Rent is paid?" asks what "Rent is paid" says (review 358, finding 9)."""


def _parts(text: str) -> tuple[tuple[str, str, str], ...]:
    """Each word as (the signs before it, the word, the signs after it). A word is what stands between
    spaces. The first letter of a sentence's first word is set in small letters; no other letter is."""
    found = []
    starts = True
    for raw in text.split():
        core = raw.lstrip(_OPENING)
        word = core.rstrip(_CLOSING)
        before, after = raw[: len(raw) - len(core)], core[len(word):]
        if not word:
            before, word, after = "", raw, ""  # signs alone are a word of their own, never set aside
        elif starts:
            word = word[0].lower() + word[1:]
        found.append((before, word, after))
        starts = any(sign in _ENDS_A_SENTENCE for sign in (after or word))
    return tuple(found)


def words(text: str) -> tuple[str, ...]:
    """A Memory's words, with only spaces, the signs of a sentence at a word's ends and the capital at a
    sentence's start set aside: what tells two Memories apart, and what most-shared words are counted in.

    Inside a word nothing is removed or moved, so an address, a number, a file's name or an amount stays as
    written: `pay.kivu-supplies` is not `pay-kivu.supplies`, `1,000` is not `1.000`, and "US" is not "us".
    Two Memories with the same words are exact copies only when `same_words` also says so."""
    return tuple(word for _, word, _ in _parts(text))


def said(text: str) -> tuple[tuple[str, bool], ...]:
    """A Memory's `words`, each with whether a question mark stands at it: what copies are gathered by, so one that
    asks never stands between two that say the same."""
    return tuple((word, any(sign in before + after for sign in _ASKS)) for before, word, after in _parts(text))


def same_words(one: str, other: str) -> bool:
    """Whether two Memories are exact copies: the same words, asked or said alike (`said`), and at each word's
    start and end the same signs, or none on one of them. "Flour comes on Mondays!" is "flour comes on Mondays";
    "Ship Friday?" is neither "Ship Friday." nor "Ship Friday", since the one asks and the others say."""
    a, b = _parts(one), _parts(other)
    alike = lambda x, y: x == y or not x or not y
    return said(one) == said(other) and all(
        alike(ba, bb) and alike(aa, ab) for (ba, _, aa), (bb, _, ab) in zip(a, b)
    )
