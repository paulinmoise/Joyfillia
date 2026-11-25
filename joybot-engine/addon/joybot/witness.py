"""The store's witness: a small record outside the store that says a store was made, when, and how far it has come
(brief 183, send backs 1 and 2 of review 194).

A store an Agent cut to nothing, removed, or put back from an older copy cannot say so itself: an empty store reads as
one with no Budget and nothing spent. So the store keeps an id, the time it was made and a count in its own settings
(`store.py`), and the same three are kept here, in a file no Agent can write:

- where: `%LOCALAPPDATA%/Joyfillia/witness/<a name made from the store folder's path>.json`, beside Joyfillia's copy
  of Git and outside the data folder. Not in the Vault's folder: that is inside `joybot/`, and removing `joybot/`
  would take the witness with the store. A program at Low cannot write there (the folder has the user's ordinary
  label), and `own_places.py` refuses it to every tool and command. Only `LOCALAPPDATA` says where: the tests replace
  `folder` itself, and nothing an Agent can set moves it.
- the name is made from the store folder's path as written, its last part not followed: a link put in place of
  `joybot` is not another store's folder (and `BrainStore` refuses a store folder that is a link, and a data folder
  that is one: brief 211, a link in place of the data folder got a new name and so a fresh witness).
- the count grows by one with every spend and every setting written (`BrainStore.counted`), in the store first. The
  witness is told at once for a setting (a Budget is one), and for spending at most once a minute in each program,
  and at every open where the store is ahead. What an attacker gains from the gap: a store put back from a copy made
  within the last minute is taken, so up to a minute of spending is forgotten. Putting a store back needs a road not
  at Low (the table in brief 183), the same road that could remove the witness itself.
- it is written whole or not at all: a new file, flushed to the disk, then put in place of the old one by the system
  (`system.replace_durably`). A power cut leaves the old witness or the new one, never none.

What it decides (`verdict`): no witness and no store is a first start, and goes on (a new Company must work). A
witness and no store, an empty store, a store with another id, or a count behind the witness's, is "cannot tell":
`BrainStore` raises `StoreNotTheOne` and nothing is made, so the guard holds, and so does every other opener. A
witness that is empty or cannot be parsed while the store is whole and carries its id is mended from the store, and
Health says so (`Seen.mended`): only a store that is missing, empty, older or another's holds. A witness that another
program has open is tried again for a moment, then answers "busy". Only the Owner's press makes a new store where the
witness says one existed (`start_afresh`); there is no screen for it yet.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import sys
import time
from dataclasses import dataclass
from pathlib import Path

try:
    from . import system
except ImportError:  # loaded by its file alone, beside `store.py` (several programs at once, in the tests)
    import importlib.util as _util

    _spec = _util.spec_from_file_location("joyfillia_store_system", Path(__file__).with_name("system.py"))
    system = _util.module_from_spec(_spec)
    sys.modules[_spec.name] = system  # a dataclass finds its module here
    _spec.loader.exec_module(system)

TRY_FOR_S = 1.0
"""How long a witness another program has open is tried again, reading or writing, before it is "busy"."""


class Busy(OSError):
    """The witness could not be read or written for a moment: another program has it open."""


class Damaged(ValueError):
    """The witness is there and says nothing that can be read: empty, cut short, or not the witness's own form."""


@dataclass(frozen=True)
class Seen:
    store: str  # the store's id
    made: str
    count: int
    mended: str = ""  # when the witness was last mended from the store, for Health


def folder() -> Path:
    local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(local) / "Joyfillia" / "witness"


def _file(store_folder: str | Path) -> Path:
    written = os.path.abspath(os.fspath(store_folder))
    above, last = os.path.split(written.rstrip("\\/"))
    key = os.path.normcase(os.path.join(os.path.realpath(above), last))
    return folder() / (hashlib.sha256(key.encode("utf-8")).hexdigest()[:32] + ".json")


def _again(work):
    """`work`, tried again for `TRY_FOR_S` while the system says another program has the file."""
    until = time.monotonic() + TRY_FOR_S
    while True:
        try:
            return work()
        except PermissionError as error:
            if time.monotonic() >= until:
                raise Busy(str(error)) from error
            time.sleep(0.05)


def read(store_folder: str | Path) -> Seen | None:
    """What the witness says of the store in `store_folder`; None when no store was ever witnessed there. Raises
    `Busy` when another program keeps it, `Damaged` when it says nothing that can be read: neither is "none"."""
    path = _file(store_folder)
    try:
        data = _again(path.read_bytes)
    except FileNotFoundError:
        return None
    try:
        found = json.loads(data.decode("utf-8"))  # bytes that are no text are damaged too (brief 211)
        return Seen(store=str(found["store"]), made=str(found["made"]), count=int(found["count"]),
                    mended=str(found.get("mended") or ""))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise Damaged(str(error)) from error


def write(store_folder: str | Path, seen: Seen) -> None:
    """Keep `seen` for the store in `store_folder`, whole or not at all: written to a new file, flushed to the disk,
    then put in place of the old one. Two programs writing at once leave the higher count or the lower, both of
    which the store has reached."""
    path = _file(store_folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".witness-", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump({"store": seen.store, "made": seen.made, "count": seen.count, "mended": seen.mended}, out)
            out.flush()
            os.fsync(out.fileno())
        _again(lambda: system.replace_durably(temporary, path))
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


STORE_GONE = "a store was made here and is not here now"
STORE_OTHER = "the store here is not the one that was made here"
STORE_BEHIND = "the store has fewer records than it had"
STORE_LINKED = "the store's folder leads somewhere else"
WITNESS_DAMAGED = "the record that vouches for the store cannot be read, and the store cannot mend it"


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
    Joyfillia has no screen for it yet; nothing in the add-on calls it on its own. Its brief must also put aside
    whatever store is there (review 194, round 2): as written it keeps it."""
    try:
        _file(store_folder).unlink()
    except FileNotFoundError:
        pass
