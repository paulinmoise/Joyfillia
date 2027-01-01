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

**Installing** (`look`, then the Owner's yes). A trusted package is opened only by `secretscan.unpack`,
into a new folder of the add-on's own (`<add-on folder>/store/.staging/<token>/`), and the key check
(`secretscan.pack`) runs on what was opened before anything else reads it. Then the module that owns
the kind checks it again by its own rules and takes it from there; this module never installs:

- a plugin goes to `plugin_shelf.Shelf.stage(..., came_from="store")`, which copies and checks it and
  gives the install sheet's facts and token; the Owner's yes is the existing `/plugins/install`;
- a starter kit, design pack, guided Session or prompt is read by `library.read_shelf` from a shelf of
  its own in the staging folder; `add()` is the Owner's press "Add to" a Workspace, by `library.Library`,
  after its files are found exactly as they were looked at. An item with the id of one of Joyfillia's
  own items is refused.

**For the phases that build on it (14b, and this phase's install step once it is allowed):**

- `items(client, *, q=None, kind=None) -> {"items": [card], "left_out": int}`
- `item(client, item_id) -> page` (a card with `maker_name`, `sha256`, `versions`)
- `maker(client, maker_id) -> {"id", "name", "about", "items": [card], "left_out"}`
- `report(client, item_id, reason) -> {"done": True}`
- `fetch(store, client, item_id) -> Package(item_id, kind, version, sha256, data, page)`
- `look(store, client, folder, item_id, *, own_items) -> {"kind", "item", "look"}` for a plugin (the
  sheet's facts, with `staged`), `{"kind", "item", "staged", "adds", "follows"}` for a Library item
  (`adds` is the Library's own view of what it adds, a guided Session's whole instruction included;
  `follows` is every skill file, whole, as `{path, text}`); `add(store, folder, staged, workspace_id, *, replace)` returns
  `library.Added` or raises `library.AskFirst`. `folder` is the add-on's folder of the data folder.
- A card: `id, maker_id, kind, name, line, reaches, price, checked`; `price` is `{"kind": "free"}` or
  `{"kind": "maker_site", "url", "host"}`. `KINDS` are the store's kinds.
- `Refused` (a `ValueError`) is this module's refusal: `str()` is the sentence for the Owner, `reason`
  one of `id`, `words`, `unsigned`, `unreadable`, `too-large`, `fingerprint`, `unpack` (not in the shape
  `secretscan.pack` writes), `left-out` (holds what the key check does not read), `keys` (with
  `findings`), `format` (not in the Library's format, or the id of one of Joyfillia's own), `changed`,
  or `signing.Refused`'s own reason. A plugin the plugin shelf refuses raises `plugin_shelf.Refused`. `online.Problem` from the client passes through unchanged, with its own sentence.
- `client` is an `online.Client`; `store` the add-on's `BrainStore`. Never pass `keys`: tests only.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
import re
import shutil
import threading
import time
import unicodedata
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from . import library, plugin_shelf, secretscan, signing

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

    def __init__(self, reason: str, sentence: str, findings: tuple[dict, ...] = ()) -> None:
        super().__init__(sentence)
        self.reason = reason
        self.findings = findings
        """For `keys`: each finding of the key check as a file, a line and a sentence; never the value."""


@dataclass(frozen=True)
class Package:
    """A package whose signature and fingerprint passed. `data` is its bytes, not yet opened."""

    item_id: str
    kind: str
    version: int
    sha256: str
    data: bytes
    page: dict = field(default_factory=dict, compare=False, repr=False)
    """The item's page as `item()` read it, the maker's name included."""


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


def _maker_name(value: Any) -> str:
    """A maker's name from the store, as it came, refused unless `plugin_shelf.maker_problem` (the one rule)
    takes it: plain letters, digits, spaces and five marks, and nothing like Joyfillia's own name."""
    name = _plain(value, MOST_NAME)
    problem = plugin_shelf.maker_problem(value)
    if problem:
        raise Refused("maker", problem[:-1] + ", so it is not shown.")
    return name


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
        shown.update(maker_name=_maker_name(answer["maker_name"]), sha256=answer["sha256"],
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
        return {"id": maker_id, "name": _maker_name(answer["name"]),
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
    return Package(item_id, shown["kind"], found.body["version"], digest, data, shown)


# ── installing: open, check for keys, hand to the module that owns the kind ──

STORE = "store"
"""The store's folder, in the add-on's folder of the data folder."""
STAGED = ".staging"
STAGED_FOR_S = 3600
"""A staged package older than this is thrown away at the next look."""
MOST_STAGED = 5
LIBRARY_KINDS = {"starter-kit": "starter-kit", "design-pack": "design-pack", "guided-session": "guided",
                 "prompt": "prompt"}
"""The store's kinds that are Library items, and the Library's name for each."""
_TOKEN = re.compile(r"[0-9a-f]{32}")
_LIBRARY_ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_CHANGED = "The item changed since you looked at it. Look at it again."


def _sweep(staging: Path) -> None:
    """Throw away staged packages older than STAGED_FOR_S, and the oldest until one more fits."""
    if not staging.is_dir():
        return
    waiting = []
    for old in staging.iterdir():
        try:
            made = old.lstat().st_mtime
        except OSError:
            continue
        if time.time() - made > STAGED_FOR_S:
            shutil.rmtree(old, ignore_errors=True)
        else:
            waiting.append((made, old))
    for _, old in sorted(waiting)[: max(0, len(waiting) - (MOST_STAGED - 1))]:
        shutil.rmtree(old, ignore_errors=True)


def _files_digest(where: Path) -> str:
    """The paths and bytes of every file under `where`, as one hash. A link or anything but a plain file
    or folder refuses."""
    digest = hashlib.sha256()
    for here, folders, names in os.walk(where, followlinks=False):
        folders.sort()
        for name in sorted(folders + names):
            whole = Path(here) / name
            if whole.is_symlink() or os.path.isjunction(whole) or not (whole.is_dir() or whole.is_file()):
                raise Refused("changed", _CHANGED)
        for name in sorted(names):
            whole = Path(here) / name
            digest.update(whole.relative_to(where).as_posix().encode("utf-8") + b"\0")
            digest.update(hashlib.sha256(whole.read_bytes()).digest())
    return digest.hexdigest()


def _library_id(unpacked: Path) -> str:
    """The id a Library item's `item.json` gives, to name its folder on the staging shelf. Only the id is
    read here; `library.read_shelf` reads the whole item, and that the id is its folder's name."""
    try:
        raw = (unpacked / "item.json").read_bytes()
        ident = json.loads(raw.decode("utf-8")).get("id") if len(raw) <= library.MAX_ITEM_JSON else None
    except (OSError, ValueError, AttributeError, RecursionError):
        ident = None
    if not isinstance(ident, str) or len(ident) > 60 or not _LIBRARY_ID.fullmatch(ident):
        raise Refused("format", "This item is not in the Library's format, so it was not added.")
    return ident


def _what_agents_follow(item: library.Item) -> list[dict]:
    """Every file of the item an Agent reads as instructions, whole, as text: a skill item's files, and
    whatever `library.an_agent_follows` names (skills' files, AGENTS.md, CLAUDE.md and the other instruction
    files). A guided Session's instruction and steps are in `item.as_dict()`. A file that is not UTF-8 text
    cannot be shown, so the item is refused (review 133: the press shows everything an Agent will follow)."""
    follows = []
    for path in item.adds:
        if item.kind == "skill" or library.an_agent_follows(path):
            try:
                follows.append({"path": path, "text": item.source(path).read_bytes().decode("utf-8")})
            except UnicodeDecodeError:
                raise Refused("format", "A file an Agent would follow in this item is not plain text, so it cannot"
                                        " be shown, and it was not added.") from None
    return follows


def look(
    store,
    client,
    folder: Path,
    item_id: Any,
    *,
    own_items: Iterable[str] = (),
    keys: signing.Keys | None = None,
    home: Path | None = None,
    now: Callable[[], datetime] | None = None,
    vault_match: secretscan.VaultMatch | None = None,
) -> dict:
    """Fetch a store item's package, open it, check it for keys, and hand it to the module that owns its
    kind, for the Owner to look at before saying yes. Nothing is installed or added here."""
    package = fetch(store, client, item_id, keys=keys, home=home, now=now)
    staging = Path(folder) / STORE / STAGED
    _sweep(staging)
    place = staging / uuid.uuid4().hex
    place.mkdir(parents=True)
    keep = False
    try:
        unpacked = place / "package"
        try:
            secretscan.unpack(package.data, unpacked)
        except ValueError as why:
            raise Refused("unpack", str(why)) from None
        checked = secretscan.pack(unpacked, vault_match=vault_match)
        if checked.left_out:  # what the key check leaves out of a pack, it has not read: not taken
            raise Refused("left-out", "This package holds files Joyfillia does not check ("
                          + ", ".join(checked.left_out[:5]) + "), so it was not opened.")
        if not checked.ok:
            found = tuple({"path": f.path, "line": f.line, "sentence": f.sentence} for f in checked.findings)
            raise Refused("keys", "This package holds what looks like a key or a password, so it was not opened.", found)
        if package.kind == "plugin":
            facts = plugin_shelf.Shelf(store, Path(folder)).stage(
                unpacked, came_from="store", commit=package.sha256, store_item=package.item_id,
                maker=package.page["maker_name"])
            return {"kind": "plugin", "item": package.page, "look": facts}
        kind = LIBRARY_KINDS[package.kind]
        ident = _library_id(unpacked)
        if ident in set(own_items):
            raise Refused("format", "This item has the name of one of Joyfillia's own Library items, so it was not added.")
        (place / "shelf" / kind).mkdir(parents=True)
        os.rename(unpacked, place / "shelf" / kind / ident)
        read = library.read_shelf(place / "shelf")
        item = read.items.get(ident)
        if item is None or item.kind != kind:
            why = dict(read.left_out).get(f"{kind}/{ident}")
            said = f" The Library says: {why}." if why in library.OWN_REASONS else ""
            raise Refused("format", "This item is not in the Library's format, so it was not added." + said)
        follows = _what_agents_follow(item)
        (place / "staged.json").write_text(json.dumps({
            "item_id": package.item_id, "sha256": package.sha256, "kind": kind, "id": ident,
            "files": _files_digest(place / "shelf")}), encoding="utf-8")
        keep = True
        return {"kind": package.kind, "item": package.page, "staged": place.name, "adds": item.as_dict(),
                "follows": follows}
    finally:
        if not keep:
            shutil.rmtree(place, ignore_errors=True)


def add(store, folder: Path, staged: Any, workspace_id: int, *, replace: bool | str = False,
        first_save: Callable[[], bool] | None = None) -> library.Added:
    """The Owner's press "Add to" a Workspace, for a Library item `look` staged: added by `library.py`
    exactly as it was looked at, with its questions. `library.AskFirst` keeps it staged for the question; anything
    else, the add included, ends it."""
    if not isinstance(staged, str) or not _TOKEN.fullmatch(staged):
        raise LookupError("That item was not looked at. Look at it again.")
    place = Path(folder) / STORE / STAGED / staged
    try:
        kept = json.loads((place / "staged.json").read_text(encoding="utf-8"))
        ident, files = kept["id"], kept["files"]
    except (OSError, ValueError, KeyError, TypeError):
        raise LookupError("That item was not looked at, or it was too long ago. Look at it again.") from None
    try:
        if _files_digest(place / "shelf") != files:
            raise Refused("changed", _CHANGED)
        shelf = library.read_shelf(place / "shelf")
        if ident not in shelf.items:
            raise Refused("changed", _CHANGED)
        result = library.Library(store, shelf).add(workspace_id, ident, replace=replace, first_save=first_save)
    except library.AskFirst:
        raise
    except BaseException:
        shutil.rmtree(place, ignore_errors=True)
        raise
    shutil.rmtree(place, ignore_errors=True)
    return result
