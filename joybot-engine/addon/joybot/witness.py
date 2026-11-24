"""The store's witness: a small record outside the store that says a store was made, when, and how far it has come
(send back 1 of review 194, block 1).

A store an Agent cut to nothing, removed, or put back from an older copy cannot say so itself: an empty store reads as
one with no Budget and nothing spent. So the store keeps an id, the time it was made and a count in its own settings
(`store.py`), and the same three are kept here, in a file no Agent can write:

- where: `%LOCALAPPDATA%/Joyfillia/witness/<the store folder's own name>.json`, beside Joyfillia's copy of Git and
  outside the data folder. Not in the Vault's folder: that is inside `joybot/`, and removing `joybot/` (one of the
  reviewer's three ways) would take the witness with the store. A program at Low cannot write there (the folder
  has the user's ordinary label), and `own_places.py` refuses it to every tool and command.
- the count grows by one with every spend and every setting written (`BrainStore.counted`), in the store first,
  then here. So the witness's count is never ahead of the store's unless the store went back.

What it decides (`verdict`): no witness and no store is a first start, and goes on (a new Company must work). A
witness and no store, an empty store, a store with another id, or a count behind the witness's, is "cannot tell":
`BrainStore` raises `StoreNotTheOne` and nothing is made, so the guard holds, and so does every other opener. Only
the Owner's press makes a new store when the witness says one existed (`start_afresh`); there is no screen for it
yet.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

HOME_ENV = "JOYFILLIA_WITNESS_HOME"
"""Where the witnesses are kept, when set (the tests set it to a folder of their own)."""


@dataclass(frozen=True)
class Seen:
    store: str  # the store's id
    made: str
    count: int


def folder() -> Path:
    set_here = os.environ.get(HOME_ENV)
    if set_here:
        return Path(set_here)
    local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(local) / "Joyfillia" / "witness"


def _file(store_folder: str | Path) -> Path:
    key = os.path.normcase(os.path.realpath(os.fspath(store_folder)))
    return folder() / (hashlib.sha256(key.encode("utf-8")).hexdigest()[:32] + ".json")


def read(store_folder: str | Path) -> Seen | None:
    """What the witness says of the store in `store_folder`; None when no store was ever witnessed there. A witness
    that cannot be read raises: it is not the same as none."""
    path = _file(store_folder)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    found = json.loads(text)
    return Seen(store=str(found["store"]), made=str(found["made"]), count=int(found["count"]))


def write(store_folder: str | Path, seen: Seen) -> None:
    """Keep `seen` for the store in `store_folder`, whole or not at all. A count is never taken back: two programs
    writing at once leave the higher one, or the lower, both of which the store has reached."""
    path = _file(store_folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".witness-", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump({"store": seen.store, "made": seen.made, "count": seen.count}, out)
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


STORE_GONE = "a store was made here and is not here now"
STORE_OTHER = "the store here is not the one that was made here"
STORE_BEHIND = "the store has fewer records than it had"


def verdict(witnessed: Seen | None, store: Seen | None) -> str | None:
    """Why the store cannot be trusted, or None. `store` is None when there is no store (or an empty one)."""
    if witnessed is None:
        return None
    if store is None:
        return STORE_GONE
    if store.store != witnessed.store:
        return STORE_OTHER
    if store.count < witnessed.count:
        return STORE_BEHIND
    return None


def start_afresh(store_folder: str | Path) -> None:
    """The Owner's press: forget the store that was witnessed here, so that the next start makes a new, empty one.
    Joyfillia has no screen for it yet; nothing in the add-on calls it on its own."""
    try:
        _file(store_folder).unlink()
    except FileNotFoundError:
        pass
