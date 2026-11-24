"""The store, on the app's side: listing, showing, reporting and fetching (stage 7, phase 14a, brief 131).

The store is other people's work. Everything here treats what the service sends as a stranger's:

- **Words.** Every card, item page and maker page is read failing closed against the contract's shapes
  (`joybot-engine/online/contract/v1.md`, "the store"): a field missing, of another type, longer than
  the contract allows, or not named there leaves a card out of a list (counted in `left_out`) and
  refuses a page. Control characters and the invisible marks that turn text around are taken out;
  nothing else is changed, so `<b>` stays the four characters it is. The screens show every word as
  text, never HTML.
- **A package.** `fetch()` gets the item's page, then the package, and hands back its bytes only when
  `signing.py` trusts the service's signature with the store key and the fingerprint matches three
  ways: the SHA-256 of the bytes received, the `sha256` the service signed, and the `sha256` on the
  item's page. The signed `item_id` and `kind` must be the item asked for, and the body must name
  exactly `issued_at`, `item_id`, `kind`, `sha256` and `version`. Nothing is opened, written
  or unpacked before that; `fetch()` itself never opens the bytes. Packages are fetched and checked one
  at a time, in the order served (`signing.py` keeps one highest serial per purpose; brief 088).
- **Report it** sends the item's id and the reason, nothing else; the call carries no token.

**For the phases that build on it (14b, and this phase's install step once it is allowed):**

- `items(client, *, q=None, kind=None) -> {"items": [card], "left_out": int}`
- `item(client, item_id) -> page` (a card with `maker_name`, `sha256`, `versions`)
- `maker(client, maker_id) -> {"id", "name", "about", "items": [card], "left_out"}`
- `report(client, item_id, reason) -> {"done": True}`
- `fetch(store, client, item_id) -> Package(item_id, kind, version, sha256, data)`
- A card: `id, maker_id, kind, name, line, reaches, price, checked`; `price` is `{"kind": "free"}` or
  `{"kind": "maker_site", "url", "host"}`. `KINDS` are the store's kinds.
- `Refused` (a `ValueError`) is this module's refusal: `str()` is the sentence for the Owner, `reason`
  one of `id`, `words`, `unsigned`, `unreadable`, `too-large`, `fingerprint`, or `signing.Refused`'s
  own reason. `online.Problem` from the client passes through unchanged, with its own sentence.
- `client` is an `online.Client`; `store` the add-on's `BrainStore`. Never pass `keys`: tests only.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import re
import threading
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from . import signing

KINDS = ("plugin", "starter-kit", "design-pack", "guided-session", "prompt")
"""The store's kinds (the contract's `kind` (store))."""

MOST_BYTES = 25 * 1024 * 1024
"""The largest package the contract allows, in bytes."""
MOST_NAME = 80
MOST_LINE = 200
MOST_REACH = 80
MOST_REACHES = 20
MOST_ABOUT = 500
MOST_REASON = 500
MOST_URL = 300
MOST_VERSIONS = 50
MOST_ITEMS = 500
"""A list or maker page with more cards than this is not read."""

_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+")
_CARD = frozenset({"id", "maker_id", "kind", "name", "line", "reaches", "price", "checked"})
_PAGE = _CARD | {"maker_name", "sha256", "versions"}
_MAKER = frozenset({"id", "name", "about", "items"})
_SIGNED_BODY = frozenset({"issued_at", "item_id", "kind", "sha256", "version"})
"""What a store package's signed body names (the contract's "Signed answers"), no more and no less."""

_ONE_AT_A_TIME = threading.Lock()
"""Held from asking for a package to remembering its serial, so packages are checked in the order served."""


class Refused(ValueError):
    """Something from the store that is not trusted, or a request the contract does not take. The
    message is one sentence for the Owner; `reason` says which rule."""

    def __init__(self, reason: str, sentence: str) -> None:
        super().__init__(sentence)
        self.reason = reason


@dataclass(frozen=True)
class Package:
    """A package whose signature and fingerprint passed. `data` is its bytes, not yet opened."""

    item_id: str
    kind: str
    version: int
    sha256: str
    data: bytes


# ── reading the store's words ────────────────────────────────────────────────


class _Unreadable(Exception):
    pass


def _plain(value: Any, longest: int, *, needed: bool = True) -> str:
    """The text of `value`, with control characters and invisible format marks taken out and runs of
    space made one. Not text, empty when needed, or longer than `longest` is unreadable."""
    if not isinstance(value, str) or len(value) > longest:
        raise _Unreadable
    kept = "".join(" " if c in "\t\r\n" else c for c in value if c in "\t\r\n" or unicodedata.category(c)[0] != "C")
    kept = " ".join(kept.split())
    if needed and not kept:
        raise _Unreadable
    return kept


def _an_id(value: Any) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise _Unreadable
    return value


def _price(value: Any) -> dict:
    if value == {"kind": "free"}:
        return {"kind": "free"}
    if not isinstance(value, dict) or set(value) != {"kind", "url"} or value["kind"] != "maker_site":
        raise _Unreadable
    url = value["url"]
    if not isinstance(url, str) or len(url) > MOST_URL or not url.isascii() or any(c <= " " or c == "\x7f" for c in url):
        raise _Unreadable
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise _Unreadable from None
    host = parts.hostname or ""
    if parts.scheme != "https" or parts.username is not None or parts.password is not None or port is not None:
        raise _Unreadable
    if parts.netloc.lower() != host or not _HOST.fullmatch(host):
        raise _Unreadable
    return {"kind": "maker_site", "url": url, "host": host}


def _reaches(value: Any) -> list[str]:
    if not isinstance(value, list) or len(value) > MOST_REACHES:
        raise _Unreadable
    return [_plain(one, MOST_REACH) for one in value]


def _card(value: Any, keys: frozenset[str] = _CARD) -> dict:
    if not isinstance(value, dict) or set(value) != keys:
        raise _Unreadable
    if value["kind"] not in KINDS or value["checked"] is not True:
        raise _Unreadable
    return {
        "id": _an_id(value["id"]), "maker_id": _an_id(value["maker_id"]), "kind": value["kind"],
        "name": _plain(value["name"], MOST_NAME), "line": _plain(value["line"], MOST_LINE),
        "reaches": _reaches(value["reaches"]), "price": _price(value["price"]), "checked": True,
    }


def _version(value: Any) -> int:
    if type(value) is not int or not 1 <= value <= 1_000_000:
        raise _Unreadable
    return value


def _versions(value: Any) -> list[dict]:
    if not isinstance(value, list) or not 1 <= len(value) <= MOST_VERSIONS:
        raise _Unreadable
    shown = []
    for one in value:
        if not isinstance(one, dict) or set(one) != {"version"}:
            raise _Unreadable
        shown.append({"version": _version(one["version"])})
    return shown


def _cards(value: Any) -> tuple[list[dict], int]:
    if not isinstance(value, list) or len(value) > MOST_ITEMS:
        raise _Unreadable
    kept, left_out = [], 0
    for one in value:
        try:
            kept.append(_card(one))
        except _Unreadable:
            left_out += 1
    return kept, left_out


def _asked_id(value: Any, what: str) -> str:
    try:
        return _an_id(value)
    except _Unreadable:
        raise Refused("id", f"That is not the id of {what} in the store.") from None


_WORDS = "The store sent something Joyfillia cannot read, so it is not shown."


# ── the calls ────────────────────────────────────────────────────────────────


def items(client, *, q: str | None = None, kind: str | None = None) -> dict:
    """The store's items, searched by `q` and of `kind`. Cards that cannot be fully read are left out
    and counted."""
    if q is not None and (not isinstance(q, str) or len(q) > 100):
        raise Refused("words", "A search is 100 characters at most.")
    if kind is not None and kind not in KINDS:
        raise Refused("words", "That is not a kind of thing in the store.")
    answer = client.store_items(q=q or None, kind=kind)
    try:
        if not isinstance(answer, dict) or set(answer) != {"items"}:
            raise _Unreadable
        kept, left_out = _cards(answer["items"])
    except _Unreadable:
        raise Refused("words", _WORDS) from None
    return {"items": kept, "left_out": left_out}


def item(client, item_id: Any) -> dict:
    """One item's page, read whole or refused."""
    item_id = _asked_id(item_id, "an item")
    answer = client.store_item(item_id)
    try:
        shown = _card({k: v for k, v in answer.items() if k in _CARD} if isinstance(answer, dict) and set(answer) == _PAGE
                      else None)
        if shown["id"] != item_id or not isinstance(answer["sha256"], str) or not _SHA256.fullmatch(answer["sha256"]):
            raise _Unreadable
        shown.update(maker_name=_plain(answer["maker_name"], MOST_NAME), sha256=answer["sha256"],
                     versions=_versions(answer["versions"]))
    except _Unreadable:
        raise Refused("words", _WORDS) from None
    return shown


def maker(client, maker_id: Any) -> dict:
    """A maker's page: the name, a few lines about them, and their items as cards."""
    maker_id = _asked_id(maker_id, "a maker")
    answer = client.store_maker(maker_id)
    try:
        if not isinstance(answer, dict) or set(answer) != _MAKER or answer["id"] != maker_id:
            raise _Unreadable
        kept, left_out = _cards(answer["items"])
        return {"id": maker_id, "name": _plain(answer["name"], MOST_NAME),
                "about": _plain(answer["about"], MOST_ABOUT, needed=False), "items": kept, "left_out": left_out}
    except _Unreadable:
        raise Refused("words", _WORDS) from None


def report(client, item_id: Any, reason: Any) -> dict:
    """Report it: the item's id and the Owner's reason, nothing else."""
    item_id = _asked_id(item_id, "an item")
    if not isinstance(reason, str) or not reason.strip():
        raise Refused("words", "Say what is wrong with it.")
    reason = reason.strip()
    if len(reason) > MOST_REASON:
        raise Refused("words", f"A report is {MOST_REASON} characters at most.")
    answer = client.store_report(item_id, reason)
    if answer != {"done": True}:
        raise Refused("words", "The store did not say it took the report. Try again later.")
    return {"done": True}


def _bytes(value: Any) -> bytes:
    """The package's bytes from its base64, in its one form, within MOST_BYTES."""
    if not isinstance(value, str):
        raise Refused("unreadable", "The store sent a package Joyfillia cannot read, so it was not opened.")
    if len(value) > 4 * (MOST_BYTES // 3 + 1):
        raise Refused("too-large", "The store sent a package larger than Joyfillia takes, so it was not opened.")
    try:
        data = base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        data = None
    if data is None or base64.b64encode(data).decode("ascii") != value:
        raise Refused("unreadable", "The store sent a package Joyfillia cannot read, so it was not opened.")
    if len(data) > MOST_BYTES:
        raise Refused("too-large", "The store sent a package larger than Joyfillia takes, so it was not opened.")
    return data


_NOT_CHECKED = "This package is not the one Joyfillia checked for the store, so it was not opened."


def fetch(
    store,
    client,
    item_id: Any,
    *,
    keys: signing.Keys | None = None,
    home: Path | None = None,
    now: Callable[[], datetime] | None = None,
) -> Package:
    """The package of `item_id`, once the service's signature and the fingerprint pass. Raises `Refused`
    (or `online.Problem` from the client) before anything is opened."""
    item_id = _asked_id(item_id, "an item")
    shown = item(client, item_id)
    with _ONE_AT_A_TIME:
        answer = client.store_package(item_id)
        if isinstance(answer, dict) and not answer.get("signed") and set(answer) <= {"package", "signed"}:
            raise Refused("unsigned", "The store sent this package unsigned, so it was not opened.")
        if not isinstance(answer, dict) or set(answer) != {"package", "signed"} or not isinstance(answer["signed"], str):
            raise Refused("unreadable", "The store sent a package Joyfillia cannot read, so it was not opened.")
        data = _bytes(answer["package"])
        digest = hashlib.sha256(data).hexdigest()

        def accept(found: signing.Signed) -> bool:
            body = found.body
            return (set(body) == _SIGNED_BODY and body["item_id"] == item_id and body["kind"] == shown["kind"]
                    and body["sha256"] == digest == shown["sha256"] and type(body["version"]) is int
                    and body["version"] >= 1 and type(body["issued_at"]) is int)

        try:
            found = signing.check(store, signing.STORE, answer["signed"], keys=keys, home=home, now=now, accept=accept)
        except signing.Refused as refused:
            if refused.reason == "accept":
                raise Refused("fingerprint", _NOT_CHECKED) from None
            raise Refused(refused.reason, str(refused)) from None
        except Exception:  # a locked store, or anything unforeseen: not trusted
            raise Refused("unreadable", "Joyfillia could not check this package, so it was not opened. Try again.") from None
    return Package(item_id, shown["kind"], found.body["version"], digest, data)
