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
twice in a purpose, or one public key under two purposes refuses everything. The engine loads the data
folder's `.env` over its environment, so keys named there refuse everything too; the file is read by the
engine's own reader, as its loader reads it (`_named_in_env_file`). (Phase 2's `online.py` owns that rule
for the three values the app hands; until it lands, the same check is made here, and `online.py` takes
this reading, not a pattern of its own.)

**Serials**: the highest serial that passed is kept in the store for each purpose. A lower one is
refused, so an old notice cannot be played again to undo a newer one; the same one again passes, so a
Pro token can be read at every start. Only a thing that passed every other check raises it.

**For the phases that call it (2, 3c, 13, 14a):**

- Any exception from `check()` means "not trusted", not only `Refused`: a locked or full store raises
  `sqlite3.Error`, an engine without `hermes_constants` raises `ImportError`. Catch them all as a refusal.
- The serial is one high-water mark per purpose, not per item, account or computer. So the service keeps
  one counter per purpose and signs at the moment it serves: a store package signed ahead of time, or a
  Pro token of another account, with a lower serial than one already seen here, is refused. `check()`
  raises the mark before the caller's own checks, so a Pro token for another computer id raises it too.
- An end date is read against this computer's clock. A clock set back makes an expired thing pass; that
  is a limit of checking on the computer (3c's 30 days without a connection rests on it), for phase 16
  to weigh with the service's own times.
- Only the data folder's `.env` is refused here. Other layers of the engine's loader can set the variable
  too (`hermes_cli/env_loader.py:720-770`): a `.env` beside the engine's install (over the environment
  when the data folder has none), the external secret sources named in `config.yaml`, and the
  administrator-managed `.env` (last, over everything; outside the threat model, as only an administrator
  writes it). `.op.env` only fills a variable that is not set. Phase 2 hands the keys and checks where
  the variable came from, not only `.env`.

Stated plainly (the design's interface section): signatures defend against the network and the service;
they do not defend against a program that can write the data folder, which can change the add-on itself.
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
import sqlite3
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

PRO, NOTICE, STORE = "pro", "notice", "store"
PURPOSES = (PRO, NOTICE, STORE)
KEYS_ENV = "JOYFILLIA_PUBLIC_KEYS"

MAX_SIGNED = 256 * 1024
"""Longest signed line, in characters. A store package is signed by its fingerprint, not its bytes."""
_MAX_SERIAL = 2**63 - 1
_KEY_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
_BASE64URL = re.compile(r"[A-Za-z0-9_-]*")
_WHAT = {PRO: "Pro token", NOTICE: "notice", STORE: "store package"}


class Refused(Exception):
    """A signed thing that is not trusted. `reason` is one of: keys, env, form, purpose, key, signature,
    ended, serial. The message is one sentence for a person; it never holds the thing or a key."""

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


def handed_keys(*, home: Path | None = None, environ: Mapping[str, str] = os.environ) -> Keys:
    """The keys the app handed at spawn, refused when the data folder's `.env` names them."""
    if any(_named_in_env_file(folder) for folder in ([Path(home)] if home is not None else _data_folders())):
        raise Refused(
            "env",
            f"The data folder's .env file sets {KEYS_ENV}, which only the app may hand, so nothing signed is trusted"
            " until that line is removed.",
        )
    text = environ.get(KEYS_ENV)
    if not text:
        raise Refused("keys", "This copy of Joyfillia was given no public keys, so nothing signed is trusted.")
    return keys_from_text(text)


def _named_in_env_file(home: Path) -> bool:
    """Whether the engine's loader would set the keys from `home/.env`. The file is read by the engine's
    own reader, `_dotenv_assignments` (`hermes_cli/env_loader.py:454-481`): a BOM stripped, UTF-16
    rewritten, NULs dropped, then its dotenv parser (`:350-364`), so `export`, tabs and a single-quoted
    name count as the loader counts them. A name is compared in upper case: on Windows the environment
    has one variable for every case of a name (`:159-164`); elsewhere that refuses a little more than
    needed. Anything that cannot be read or parsed counts as naming them."""
    path = home / ".env"
    try:
        from hermes_cli.env_loader import _dotenv_assignments

        names = [name for name, _value in _dotenv_assignments(path)]
    except FileNotFoundError:
        return False
    except Exception:
        return True  # It cannot be read, so it cannot be shown not to name them.
    return any(name.upper() == KEYS_ENV for name in names)


def _data_folders() -> list[Path]:
    """The engine loads the `.env` of the folder it was started in, which a profile's turn can differ
    from (`hermes_cli/env_loader.py`, `load_hermes_dotenv`); both are read."""
    from hermes_constants import get_hermes_home, get_process_hermes_home

    return [Path(get_process_hermes_home()), Path(get_hermes_home())]


# ── checking ─────────────────────────────────────────────────────────────────


def check(
    store,
    purpose: str,
    text: str,
    *,
    keys: Keys | None = None,
    home: Path | None = None,
    now: Callable[[], datetime] | None = None,
) -> Signed:
    """`text` checked as a thing of `purpose`, with that purpose's key, by key id. Raises `Refused`.

    `store` is the add-on's `BrainStore`, which keeps the highest serial for each purpose. `keys` are
    the handed keys unless given."""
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
    if at >= found.ends:
        raise Refused("ended", f"This {what} ended on {found.ends.date().isoformat()}, so it is not trusted.")
    store.write(lambda db: _keep_highest(db, purpose, found.serial, at, what))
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


def _keep_highest(db: sqlite3.Connection, purpose: str, serial: int, at: datetime, what: str) -> None:
    row = db.execute("SELECT serial FROM signed_serials WHERE purpose = ?", (purpose,)).fetchone()
    if row is not None and serial < row[0]:
        raise Refused("serial", f"A newer {what} has already been seen, so this older one is not trusted.")
    if row is None or serial > row[0]:
        db.execute(
            "INSERT INTO signed_serials (purpose, serial, seen_at) VALUES (?, ?, ?)"
            " ON CONFLICT (purpose) DO UPDATE SET serial = excluded.serial, seen_at = excluded.seen_at",
            (purpose, serial, at.astimezone(UTC).isoformat()),
        )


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
