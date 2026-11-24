"""What the Owner approves is exactly what he was shown (review 191, findings 2 and 5).

A card that asks the Owner to approve a change ("Keep the change", "Merge", "Move to Company memory")
is given `digest(what)`, made when the card is made from everything the press would act on: the lines
and the Memories by their identity, and their words. The press sends it back. The door makes it again
from what is there now (`check`) and acts only when the two are the same: a change that grew, or that
differs in any way since it was shown, is refused with `NotAsShown` (409 at the door), nothing is done,
and the card is read again.
"""

from __future__ import annotations

import hashlib
import json


class NotAsShown(Exception):
    """What the press would act on is no longer what the card showed. Nothing was done."""


def digest(what: object) -> str:
    """The fingerprint of what a card shows: plain JSON (lists, strings, numbers, booleans, None)."""
    return hashlib.sha256(json.dumps(what, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def check(sent: object, what: object, said: str) -> None:
    """Refuse (`NotAsShown`, with `said`) unless `sent` is the digest of `what`, as it is now."""
    if not isinstance(sent, str) or sent != digest(what):
        raise NotAsShown(said)
