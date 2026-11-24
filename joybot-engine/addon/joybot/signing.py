"""Every signature check of the add-on, in one module (stage 7, phase 2b, brief 061).

The online service signs three kinds of thing, each with a key of its own: a Pro token, a notice, and a
store package. The store key is not the Pro key, and a key is checked only for its own purpose, so a Pro
token cannot pass for a notice. The add-on holds only the public halves, handed by the app at spawn;
it never holds a private key.

**The signed thing** is one line of text, `<key id>.<payload>.<signature>`:

- the key id: 1 to 64 of `A-Z a-z 0-9 _ -`;
- the payload: UTF-8 JSON `{"purpose", "key", "serial", "ends", "body"}`, in base64url without padding.
  `purpose` is `pro`, `notice` or `store`; `key` is the key id again; `serial` a whole number from 0,
  raised by the service for each new thing of that purpose; `ends` ISO 8601 with a zone; `body` an
  object, whatever that purpose carries;
- the signature: Ed25519 over the payload's bytes, in base64url without padding.

Both base64 parts must be in their one canonical form, so every byte of the line counts. `sign()` makes
the line; it is for the stand-in and for tests, which make their own keys for each run.

**The keys handed by the app**: `JOYFILLIA_PUBLIC_KEYS`, JSON
`{"pro": [{"id": "...", "key": "<base64url of the 32-byte public key>"}], "notice": [...], "store": [...]}`.
A purpose's list holds its current key and, before a rotation, the next one beside it: a key is replaced
by shipping the next in a release before the old one is retired. A value that cannot be read, a key id
twice in a purpose, or one public key under two purposes refuses everything. The text comes only from
`online.handed_keys_text()`: `online.py` alone reads what the app handed, and refuses it when the data
folder's `.env` or another layer of the engine's loader names any of the four values the app hands, so
this module refuses everything then too (`Refused("env")`). The keys need no flag and no address, so a
Pro token is checked without a connection.

This is the one format: the contract (`joybot-engine/online/contract/v1.md`, "Signed answers") describes
it field by field, and the stand-in issues it; where they differ, this module is right (stage 7 design,
choice 25).

**Serials**: the highest serial that passed is kept in the store for each purpose. A lower one is
refused, so an old notice cannot be played again to undo a newer one; the same one again passes, so a
Pro token can be read at every start, except for a purpose in `ONCE` (store packages), where it is refused. Only a thing that passed every check, the caller's included,
raises it. A store package is checked in the order it was served: one served earlier and checked after
a later one is refused.

**The clock**: the latest time at which a thing was remembered is kept in the store too (`seen_at`, the
latest of all purposes). A clock more than a day (`CLOCK_SLACK`) before it refuses everything, so an
ended Pro token cannot be revived by setting the clock back by more than that. The time remembered is
always before the end date of the thing that passed, so a clock once set ahead and put right refuses
for at most that thing's life.

**Checking and remembering are two steps.** `verify()` checks the signature, the purpose, the key id,
the end date, the clock and that the serial is not below the highest remembered; it changes nothing.
`commit()` remembers it (the serial and the time), checking again in the same transaction.
`check(..., accept=)` does `verify`, then the caller's `accept` on what it says, then `commit` only when
`accept` returns `True`; anything else, or an exception from it, is `Refused("accept")` and nothing is
remembered. So a thing the service signed for another computer, put on the person's connection with a
higher serial, refuses only itself (review 091, finding 1).

**For the phases that call it (2, 3c, 13, 14a):**

- Any exception from `check()` means "not trusted", not only `Refused`: a locked or full store raises
  `sqlite3.Error`, and something unforeseen may raise anything else. Catch them all as a refusal.
- Pass `accept` with every check whose meaning depends on more than the signature: 3c's computer id,
  14a's fingerprint of the bytes. Without it, whatever verifies is remembered.
- Never pass `keys`: they come only from `online.handed_keys_text()`. The parameter is for tests.
- The serial is one high-water mark per purpose, not per item, account or computer. So the service keeps
  one counter per purpose and signs at the moment it serves: a store package signed ahead of time, or a
  Pro token of another account, with a lower serial than one already seen here, is refused. For 14a:
  check each package as it arrives, one at a time; two fetched at once and checked in the other order
  refuse the earlier one.
- For 13: a notice that is not verified never means "nothing switched off". A `.env` line naming a
  value the app hands, a clock set back, or an answer someone on the connection replaced, each refuses
  the notice; keep in force what the last trusted notice switched off.
- An end date is read against this computer's clock, with the floor above: a clock set back by less
  than a day still passes. That is a limit of checking on the computer (3c's 30 days without a
  connection rests on it), for phase 16 to weigh with the service's own times.
- Where the keys came from is `online.py`'s check (the data folder's `.env`, a `.env` beside the
  engine's install, the administrator's `.env`, the secret sources `config.yaml` names); this module
  reads no `.env` of its own.

Stated plainly (the design's interface section): signatures defend against the network and the service;
they do not defend against a program that can write the data folder, which can change the add-on itself.
"""

from __future__ import annotations

import base64
import binascii
import json
import re
import sqlite3
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from . import online

PRO, NOTICE, STORE = "pro", "notice", "store"
PURPOSES = (PRO, NOTICE, STORE)
ONCE = frozenset({STORE})
"""Purposes whose serial passes once: a store package is signed as it is served, with the next serial, so
the same serial again is a replay of the last answer (brief 131, review 133). A Pro token and a notice
are read again by design (at every start, once a day), so an equal serial passes for them."""
KEYS_ENV = online.KEYS_ENV

MAX_SIGNED = 256 * 1024
"""Longest signed line, in characters. A store package is signed by its fingerprint, not its bytes."""
CLOCK_SLACK = timedelta(days=1)
"""How far before the latest time already seen this computer's clock may be before nothing is trusted."""
_MAX_SERIAL = 2**63 - 1
_KEY_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
_BASE64URL = re.compile(r"[A-Za-z0-9_-]*")
_WHAT = {PRO: "Pro token", NOTICE: "notice", STORE: "store package"}


class Refused(Exception):
    """A signed thing that is not trusted. `reason` is one of: keys, env, form, purpose, key, signature,
    ended, serial, clock, accept. The message is one sentence for a person; it never holds the thing or a key."""

    def __init__(self, reason: str, sentence: str) -> None:
        super().__init__(sentence)
        self.reason = reason


@dataclass(frozen=True)
class Signed:
    """What a signed thing says, once its signature, purpose, end date and serial have passed."""

    purpose: str
    key: str
    serial: int
    ends: datetime
    body: dict


@dataclass(frozen=True)
class Keys:
    """The public keys handed by the app: for each purpose, key id to key."""

    by_purpose: Mapping[str, Mapping[str, Ed25519PublicKey]]

    def find(self, purpose: str, key_id: str) -> Ed25519PublicKey | None:
        return self.by_purpose.get(purpose, {}).get(key_id)

    def purpose_of(self, key_id: str) -> str | None:
        return next((purpose for purpose, keys in self.by_purpose.items() if key_id in keys), None)


# ── the keys ─────────────────────────────────────────────────────────────────


def keys_from_text(text: str) -> Keys:
    """The keys from the value the app hands. Anything it cannot fully read refuses everything."""
    try:
        handed = json.loads(text)
        if not isinstance(handed, dict):
            raise ValueError
        by_purpose: dict[str, dict[str, Ed25519PublicKey]] = {}
        seen: dict[bytes, str] = {}
        for purpose in PURPOSES:
            entries = handed.get(purpose, [])
            if not isinstance(entries, list):
                raise ValueError
            keys: dict[str, Ed25519PublicKey] = {}
            for entry in entries:
                if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not isinstance(entry.get("key"), str):
                    raise ValueError
                key_id, raw = entry["id"], _unbase64(entry["key"])
                if not _KEY_ID.fullmatch(key_id) or key_id in keys or len(raw) != 32 or seen.get(raw, purpose) != purpose:
                    raise ValueError
                seen[raw] = purpose
                keys[key_id] = Ed25519PublicKey.from_public_bytes(raw)
            by_purpose[purpose] = keys
    except (ValueError, TypeError, RecursionError):
        raise Refused("keys", "The public keys this copy of Joyfillia was given cannot be read, so nothing signed is trusted.") from None
    return Keys(by_purpose)


def handed_keys(*, home: Path | None = None, environ: Mapping[str, str] | None = None) -> Keys:
    """The keys the app handed at spawn, as `online.py` reads them. Refused when another layer of the
    engine's loader names any value the app hands, or when none were handed."""
    try:
        text = online.handed_keys_text(home=home, environ=environ)
    except online.Problem as problem:
        name, where = problem.extra.get("name"), problem.extra.get("where")
        if isinstance(name, str) and isinstance(where, str):
            sentence = (f"{where[0].upper()}{where[1:]} sets {name}, which only the app may hand, so nothing signed"
                        " is trusted until that is removed.")
        else:
            sentence = "Joyfillia cannot tell where its public keys came from, so nothing signed is trusted."
        raise Refused("env", sentence) from None
    if not text:
        raise Refused("keys", "This copy of Joyfillia was given no public keys, so nothing signed is trusted.")
    return keys_from_text(text)


# ── checking ─────────────────────────────────────────────────────────────────


def check(
    store,
    purpose: str,
    text: str,
    *,
    keys: Keys | None = None,
    home: Path | None = None,
    now: Callable[[], datetime] | None = None,
    accept: Callable[[Signed], bool] | None = None,
) -> Signed:
    """`text` checked as a thing of `purpose` (`verify`), then `accept` run on what it says, then
    remembered (`commit`) only when `accept` returns `True`. Raises `Refused`.

    `accept` is the caller's own check (a Pro token's computer id, a package's fingerprint). Anything
    but a plain `True`, or any exception from it, is `Refused("accept")` and nothing is remembered.
    Without `accept`, whatever verifies is remembered."""
    at = (now or _utc_now)()
    found = verify(store, purpose, text, keys=keys, home=home, now=lambda: at)
    if accept is not None:
        try:
            yes = accept(found)
        except Exception:  # the caller could not say yes, so it is not trusted
            yes = False
        if yes is not True:
            raise Refused("accept", f"This {_WHAT[purpose]} is not for this computer or this use, so it is not trusted.")
    commit(store, found, now=lambda: at)
    return found


def verify(
    store,
    purpose: str,
    text: str,
    *,
    keys: Keys | None = None,
    home: Path | None = None,
    now: Callable[[], datetime] | None = None,
) -> Signed:
    """`text` checked as a thing of `purpose`, with that purpose's key, by key id: signature, purpose,
    key id, end date, a clock not set back, and a serial not below the highest remembered. Changes
    nothing. Raises `Refused`. `keys` are the handed keys unless given (only tests give them)."""
    what = _WHAT.get(purpose)
    if what is None:
        raise Refused("purpose", "Joyfillia checks no signed thing of that kind.")
    keys = handed_keys(home=home) if keys is None else keys
    key_id, payload, signature = _parts(text, what)

    public = keys.find(purpose, key_id)
    if public is None:
        other = keys.purpose_of(key_id)
        if other is not None:
            raise Refused("purpose", f"This is signed with the key for a {_WHAT[other]}, not a {what}, so it is not trusted.")
        raise Refused("key", f"This {what} is signed by a key this copy of Joyfillia does not know, so it is not trusted.")
    try:
        public.verify(signature, payload)
    except InvalidSignature:
        raise Refused("signature", f"This {what} was changed after it was signed, or not signed by Joyfillia, so it is not trusted.") from None

    found = _content(payload, what)
    if found.purpose != purpose:
        raise Refused("purpose", f"This is a {_WHAT.get(found.purpose, 'thing of another kind')}, not a {what}, so it is not trusted.")
    if found.key != key_id:
        raise Refused("form", f"This {what} names another key inside than outside, so it is not trusted.")
    at = (now or _utc_now)()
    _against_memory(store.read("SELECT purpose, serial, seen_at FROM signed_serials"), found, at)
    return found


def commit(store, found: Signed, *, now: Callable[[], datetime] | None = None) -> None:
    """Remember `found`, a thing `verify` passed and the caller accepted: the highest serial of its
    purpose, and the latest time seen. Checked again in the same transaction, so a newer thing remembered
    in between still refuses it. Raises `Refused`."""
    if found.purpose not in _WHAT:
        raise Refused("purpose", "Joyfillia checks no signed thing of that kind.")
    at = (now or _utc_now)()

    def work(db: sqlite3.Connection) -> None:
        rows = db.execute("SELECT purpose, serial, seen_at FROM signed_serials").fetchall()
        _against_memory(rows, found, at)
        mine = next((row for row in rows if row[0] == found.purpose), None)
        serial = found.serial if mine is None else max(mine[1], found.serial)
        seen = at if mine is None else max(_time(mine[2]), at)
        db.execute(
            "INSERT INTO signed_serials (purpose, serial, seen_at) VALUES (?, ?, ?)"
            " ON CONFLICT (purpose) DO UPDATE SET serial = excluded.serial, seen_at = excluded.seen_at",
            (found.purpose, serial, seen.astimezone(UTC).isoformat()),
        )

    store.write(work)


def _against_memory(rows: list[tuple], found: Signed, at: datetime) -> None:
    """Refuses `found` at `at` against what is remembered: a clock more than `CLOCK_SLACK` before the
    latest time seen, an end date passed, a serial below its purpose's highest."""
    what = _WHAT[found.purpose]
    try:
        latest = max((_time(row[2]) for row in rows), default=None)
    except ValueError:
        raise Refused("clock", "Joyfillia cannot read the last time it checked something signed, so nothing signed is trusted.") from None
    if latest is not None and at < latest - CLOCK_SLACK:
        raise Refused("clock", "This computer's clock is more than a day behind a time Joyfillia has already seen,"
                               " so nothing signed is trusted until the clock is right.")
    if at >= found.ends:
        raise Refused("ended", f"This {what} ended on {found.ends.date().isoformat()}, so it is not trusted.")
    highest = next((row[1] for row in rows if row[0] == found.purpose), None)
    if highest is not None and found.serial < highest:
        raise Refused("serial", f"A newer {what} has already been seen, so this older one is not trusted.")
    if highest is not None and found.serial == highest and found.purpose in ONCE:
        raise Refused("serial", f"This {what} has already been taken once, so it is not taken again.")


def _time(text) -> datetime:
    """A time the store remembers. Anything not ISO 8601 with a zone raises `ValueError`."""
    if not isinstance(text, str):
        raise ValueError
    found = datetime.fromisoformat(text)
    if found.tzinfo is None:
        raise ValueError
    return found


def _parts(text: str, what: str) -> tuple[str, bytes, bytes]:
    try:
        if not isinstance(text, str) or len(text) > MAX_SIGNED:
            raise ValueError
        key_id, payload, signature = text.split(".")
        if not _KEY_ID.fullmatch(key_id):
            raise ValueError
        payload, signature = _unbase64(payload), _unbase64(signature)
        if not payload or len(signature) != 64:
            raise ValueError
        return key_id, payload, signature
    except ValueError:
        raise Refused("form", f"This {what} is not in the signed form, so it is not trusted.") from None


def _content(payload: bytes, what: str) -> Signed:
    try:
        content = json.loads(payload.decode("utf-8"))
        if not isinstance(content, dict) or set(content) != {"purpose", "key", "serial", "ends", "body"}:
            raise ValueError
        purpose, key_id, serial, ends, body = (content[name] for name in ("purpose", "key", "serial", "ends", "body"))
        if not isinstance(purpose, str) or not isinstance(key_id, str) or not isinstance(body, dict):
            raise ValueError
        if type(serial) is not int or not 0 <= serial <= _MAX_SERIAL:
            raise ValueError
        ended = datetime.fromisoformat(ends) if isinstance(ends, str) else None
        if ended is None or ended.tzinfo is None:
            raise ValueError
    except (ValueError, TypeError, RecursionError):
        raise Refused("form", f"This {what} is not in the signed form, so it is not trusted.") from None
    return Signed(purpose, key_id, serial, ended, body)


# ── making one, for the stand-in and tests ───────────────────────────────────


def sign(private: Ed25519PrivateKey, purpose: str, key_id: str, serial: int, ends: datetime | str, body: dict) -> str:
    """The signed line for `body`. The add-on never calls this: it holds no private key."""
    payload = json.dumps(
        {"purpose": purpose, "key": key_id, "serial": serial,
         "ends": ends.isoformat() if isinstance(ends, datetime) else ends, "body": body},
        separators=(",", ":"), sort_keys=True,
    ).encode("utf-8")
    return f"{key_id}.{_base64(payload)}.{_base64(private.sign(payload))}"


def public_key_text(private: Ed25519PrivateKey) -> str:
    """The public half, as the app hands it in `JOYFILLIA_PUBLIC_KEYS`."""
    return _base64(private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw))


# ── base64url, in its one form ───────────────────────────────────────────────


def _base64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unbase64(text: str) -> bytes:
    if not isinstance(text, str) or not _BASE64URL.fullmatch(text) or len(text) % 4 == 1:
        raise ValueError
    try:
        raw = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except binascii.Error:
        raise ValueError from None
    if _base64(raw) != text:
        raise ValueError
    return raw


def _utc_now() -> datetime:
    return datetime.now(UTC)
