"""Sync, and sharing a plugin with named people, on the app's side (stage 7, phase 14b, brief 150).

The Owner's own plugins follow him to his other computer; keys, sign-ins and the Brain never do. On the
other computer nothing installs until his yes there (design, choice 12). This module owns that rule;
`online.py` makes the calls (with the account token, by `Account.call`), `secretscan.py` packs, checks
and opens, and stage 6's shelf (`plugin_shelf.py`) checks and installs after its own question.

**What is sent.** Only the Owner's own plugins: those made in one of his Workspaces (`came_from =
workspace`). The first set is on every computer already; a plugin from the store or from a link comes
again from its own place. A plugin is sent as its installed copy (`Shelf.files_of`): every file held to
the shelf's own list (`files.json`, path, size and SHA-256), nothing beside them, packed by
`secretscan.pack` with exactly those paths, and the bytes the key check read are the bytes sent. A
finding of the key check stops that plugin, with file, line and sentence, never the value; nothing is
waved through here. A plugin whose packed bytes have not changed since this computer last sent them is
not sent again.

**The switch** (`switch`, `is_on`) is kept in the store and is off until the Owner turns it on. Off,
nothing is sent and nothing is fetched (`Refused("off")`), and offers already read are thrown away.

**The other computer** (`run`, then the card). Each plugin on the account's list, and each plugin
shared with this account's email, is fetched unless it is installed here at that fingerprint, is this
computer's own last send, or was turned down at that fingerprint. Before anything is written, the
SHA-256 of the bytes received must equal the list's and the answer's `sha256` (`Refused("fingerprint")`).
Then `secretscan.unpack` opens it (only `pack`'s exact shape) into a new folder of this module's own,
`<add-on folder>/sync/offers/<token>/package/`, the key check runs on what was opened, and
`plugin_shelf.check_folder` reads it by stage 6's rules; its id must be the name it was listed under.
Anything refused leaves nothing behind. What passed is a card (`state`): `{offer, kind, from, plugin,
fingerprint}`, where `kind` is `sync` (from the Owner's other computer, `from` None) or `shared` (`from`
the sender's email), and `plugin` is the manifest as stage 6 reads it, its reach included.

"Not here" (`not_here`) remembers the name and fingerprint so the card does not come back until a new
version; a share is also taken off the service's list. "Install" (`look`) checks that the opened folder
is still exactly what was read, then hands it to stage 6's shelf, whose install sheet and
`/plugins/install` are the yes.

**For the screens and the phases after this one:**

- Every public call but `is_on`, `switch` and `state` starts with the switch (`NOT_BEHIND_THE_SWITCH`; a test
  reads this module). Off, each refuses with `Refused("off")` before anything else.
- `is_on(store) -> bool`; `switch(store, on) -> {"on"}`.
- `run(store, account, folder) -> {"on": True, "sent": {"sent", "same", "refused"}, "offers": {"offers",
  "refused"}}`; each refused entry is `{name, reason, sentence, findings}`.
- `state(store, folder) -> {"on", "offers": [card], "refused": [{offer, kind, name, reason, sentence}]}`: no call
  to the service, no lock, nothing written. What arrived and was refused is remembered (MOST_REMEMBERED) and
  not fetched again at that fingerprint; "Not here" takes it like a card. A run fetches at most MOST_FETCHED
  packages and stops after MOST_RUN_BYTES; one name listed many times is one card.
- `share(store, account, folder, plugin_id, emails) -> {"done": True}`: an own plugin this computer has
  sent, and 1 to 20 emails; nothing else is sent. No screen gives it the Owner's press yet, so its door
  (`/online/sync/share`) refuses every caller.
- A sender's email is read whole or not at all, by the shelf's one reader (`plugin_shelf.read_sender`, 80
  characters). An arriving plugin stage 6's rules refuse gets one sentence of Joyfillia's own (`NOT_A_PLUGIN`),
  never the shelf's words, which may quote the sender's manifest.
- `not_here(store, account, folder, offer) -> {"done": True}`; `look(store, folder, offer) -> the install
  sheet's facts, with "staged"`.
- `Refused` (a `ValueError`): `str()` is the sentence for the Owner, `reason` one of `off`, `switch`,
  `offer`, `own`, `emails`, `unreadable`, `too-large`, `fingerprint`, `name`, `unpack`, `left-out`, `keys`
  (with `findings`), `plugin`, `changed`. `plugin_shelf.Refused` from the shelf and `online.Problem` from
  the client pass through unchanged, with their own sentences.
- `account` is an `online.Account`; `store` the add-on's `BrainStore`; `folder` the add-on's folder of
  the data folder. Never pass `vault_match` except from stage 5's Vault, or in tests.

Stated plainly (the design): the service holds the bytes and the fingerprint together, so a fingerprint
proves the package was not changed between the list and the bytes, not that the service is honest. What
stands against a harmful plugin pushed with a stolen account token is the Owner's yes on that computer,
after stage 6's question shows what it can reach.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
import re
import shutil
import stat
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from . import plugin_shelf, secretscan

SYNC = "sync"
"""This module's folder, in the add-on's folder of the data folder."""
OFFERS = "offers"
"""Where plugins from the other computer wait, opened and checked, for the Owner's yes or no."""
PACKAGE = "package"
OFFER_FILE = "offer.json"

ON_KEY = "sync.on"
SENT_KEY = "sync.sent."
"""`sync.sent.<plugin id>`: the SHA-256 of the packed bytes this computer last sent for it."""
NO_KEY = "sync.no."
"""`sync.no.sync:<name>` or `sync.no.shared:<share id>`: the fingerprint the Owner said "Not here" to."""
REFUSED_KEY = "sync.refused"
"""What arrived and was refused, newest last, at most MOST_REMEMBERED: not fetched again at that fingerprint,
and answerable "Not here" like a card (review 157)."""
MOST_REMEMBERED = 100

NOT_BEHIND_THE_SWITCH = ("is_on", "switch", "state")
"""The only public calls that do not start with the switch: the switch itself, and reading it. A test reads
this module and fails when another public call does not begin with `_need_on(store)`."""

KINDS = ("sync", "shared")
MOST_LISTED = 100
"""A list from the service longer than this is not read (the contract: 50 synced, 50 shared waiting)."""
MOST_EMAILS = 20
MOST_PACKAGE = secretscan.MOST_BYTES
"""The largest package the contract carries, in bytes."""
MOST_FETCHED = 10
"""Packages fetched in one run at most; the rest wait for the next run."""
MOST_RUN_BYTES = 50 * 1024 * 1024
"""Once a run has fetched this many bytes, it fetches nothing more."""

_SHA256 = re.compile(r"[0-9a-f]{64}")
_SHARE_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")
_TOKEN = re.compile(r"[0-9a-f]{32}")
_EMAIL = plugin_shelf.SENDER
"""An email: one plain-ASCII address, in the shape `online.py` reads one."""
_EMAIL_MAX = 254
"""The contract's longest email, for the addresses the Owner types to share with."""
_OFFER_KEYS = frozenset({"kind", "key", "name", "sha256", "from", "share_id", "fingerprint", "plugin", "at"})

_ONE_AT_A_TIME = threading.Lock()
"""Held by every step that reads or writes the offers' folder or the remembered fingerprints."""

OFF = "Your plugins on your other computers are switched off. Switch them on in Your account first."
_UNREADABLE = "Joyfillia's online service sent a list of plugins Joyfillia cannot read, so nothing was taken from it."
_PACKAGE_UNREADABLE = "This plugin came in a form Joyfillia cannot read, so it was not opened."
_TOO_LARGE = "This plugin is larger than Joyfillia takes, so it was not opened."
_NOT_WHAT_WAS_SENT = "This plugin is not the one your other computer sent (it changed on the way), so it was not opened."
_CHANGED = "This plugin changed since Joyfillia read it, so it was not installed. Wait for the next card."
NOT_A_PLUGIN = "This plugin is not in the shape Joyfillia takes, so it was not opened."
"""The one sentence for an arriving plugin stage 6's rules refuse: the shelf's own words may quote the manifest,
which is the sender's (review 157)."""
_NOT_A_PACK = "This plugin did not come in the shape Joyfillia packs, so it was not opened."


class Refused(ValueError):
    """Something sync will not do or take. The message is one sentence for the Owner; `reason` says which
    rule."""

    def __init__(self, reason: str, sentence: str, findings: tuple[dict, ...] = ()) -> None:
        super().__init__(sentence)
        self.reason = reason
        self.findings = findings
        """For `keys`: each finding as a file, a line and a sentence; never the value."""

    def as_dict(self, name: str | None) -> dict:
        return {"name": name, "reason": self.reason, "sentence": str(self), "findings": list(self.findings)}


# ── the switch, and what is remembered ───────────────────────────────────────


def _setting(store, key: str) -> str | None:
    rows = store.read("SELECT value FROM settings WHERE key = ?", (key,))
    return rows[0][0] if rows and isinstance(rows[0][0], str) else None


def _put(store, key: str, value: str) -> None:
    store.write(lambda db: db.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
        (key, value)))


def is_on(store) -> bool:
    """Whether the Owner switched sync on. Anything kept but "1" is off."""
    return _setting(store, ON_KEY) == "1"


def switch(store, on: Any, *, folder: Path | None = None) -> dict:
    """The Owner's switch. Off throws away the offers read so far (`folder`, when given)."""
    if type(on) is not bool:
        raise Refused("switch", "Say on or off.")
    with _ONE_AT_A_TIME:
        _put(store, ON_KEY, "1" if on else "0")
        if not on and folder is not None:
            shutil.rmtree(Path(folder) / SYNC / OFFERS, ignore_errors=True)
    return {"on": on}


def _need_on(store) -> None:
    if not is_on(store):
        raise Refused("off", OFF)


# ── sending the Owner's own plugins ──────────────────────────────────────────


def _own(shelf: plugin_shelf.Shelf) -> list:
    return [installed for installed in shelf.listed() if installed.came_from == "workspace"]


def _present(files: Path) -> set[str]:
    """Every plain file under `files`, as paths with `/`. A link, junction or anything else refuses."""
    found = set()
    for here, folders, names in os.walk(files, followlinks=False):
        for name in folders + names:
            whole = Path(here) / name
            about = whole.lstat()
            if stat.S_ISLNK(about.st_mode) or os.path.isjunction(whole) or not (
                    stat.S_ISDIR(about.st_mode) or stat.S_ISREG(about.st_mode)):
                raise Refused("plugin", "This plugin's installed copy holds a link or a file of another kind, so it"
                                        " was not sent.")
            if stat.S_ISREG(about.st_mode):
                found.add(whole.relative_to(files).as_posix())
    return found


def _listing(files: Path) -> dict[str, str]:
    """The shelf's own list of the installed copy's files: {path: sha256}, read failing closed."""
    changed = Refused("plugin", "This plugin's installed copy is not what the shelf installed, so it was not sent."
                                " Install it again from its Workspace.")
    try:
        kept = json.loads((files / plugin_shelf.FILES_LIST).read_text(encoding="utf-8"))
        rows = kept["files"]
        listed = {}
        for row in rows:
            path, size, digest = row["path"], row["size"], row["sha256"]
            if (set(row) != {"path", "size", "sha256"} or not isinstance(path, str) or type(size) is not int
                    or not isinstance(digest, str) or not _SHA256.fullmatch(digest) or path in listed
                    or path == plugin_shelf.FILES_LIST):
                raise changed
            listed[path] = digest
    except Refused:
        raise
    except (OSError, ValueError, KeyError, TypeError):
        raise changed from None
    if not listed or _present(files) != set(listed) | {plugin_shelf.FILES_LIST}:
        raise changed
    for path, digest in listed.items():
        if hashlib.sha256(files.joinpath(*path.split("/")).read_bytes()).hexdigest() != digest:
            raise changed
    return listed


def _packed(shelf: plugin_shelf.Shelf, installed, vault_match) -> bytes:
    """An own plugin's installed copy, packed and checked: the bytes to send."""
    files = shelf.files_of(installed.manifest.id)
    listed = _listing(files)
    try:
        packed = secretscan.pack(files, sorted(listed), vault_match=vault_match)
    except ValueError as why:
        raise Refused("plugin", str(why)) from None
    if packed.left_out:
        raise Refused("left-out", "This plugin holds files Joyfillia does not check, so it was not sent.")
    if not packed.ok:
        found = tuple({"path": f.path, "line": f.line, "sentence": f.sentence} for f in packed.findings)
        raise Refused("keys", "This plugin holds what looks like a key or a password, so it was not sent.", found)
    inside = secretscan.unpacked(packed.data)
    if {path: hashlib.sha256(data).hexdigest() for path, data in inside.items()} != listed:
        raise Refused("plugin", "This plugin changed while it was being packed, so it was not sent. Try again.")
    return packed.data


def _send_one(account, name: str, data: bytes, digest: str) -> None:
    answer = account.call(lambda client, token: client.sync_put(token, name, base64.b64encode(data).decode("ascii")))
    if (not isinstance(answer, dict) or set(answer) != {"name", "sha256", "updated_at"} or answer["name"] != name
            or answer["sha256"] != digest):
        raise Refused("unreadable", "Joyfillia's online service did not say it kept this plugin as it was sent."
                                    " It will be sent again next time.")


def send(store, account, folder: Path, *, vault_match: secretscan.VaultMatch | None = None) -> dict:
    """Send each own plugin whose packed bytes changed since this computer last sent them."""
    _need_on(store)
    shelf = plugin_shelf.Shelf(store, Path(folder))
    result: dict[str, list] = {"sent": [], "same": [], "refused": []}
    for installed in _own(shelf):
        name = installed.manifest.id
        try:
            data = _packed(shelf, installed, vault_match)
            digest = hashlib.sha256(data).hexdigest()
            if _setting(store, SENT_KEY + name) == digest:
                result["same"].append(name)
                continue
            _send_one(account, name, data, digest)
        except Refused as refused:
            result["refused"].append(refused.as_dict(name))
            continue
        _put(store, SENT_KEY + name, digest)
        result["sent"].append(name)
    return result


# ── sharing with named people ────────────────────────────────────────────────


def _emails(value: Any) -> list[str]:
    if not isinstance(value, list) or not 1 <= len(value) <= MOST_EMAILS:
        raise Refused("emails", f"Name 1 to {MOST_EMAILS} people by their email.")
    kept = []
    for one in value:
        if not isinstance(one, str) or len(one) > _EMAIL_MAX or not _EMAIL.fullmatch(one):
            raise Refused("emails", "One of these is not an email address.")
        if one.lower() not in kept:
            kept.append(one.lower())
    return kept


def share(store, account, folder: Path, plugin_id: Any, emails: Any) -> dict:
    """Share an own plugin this computer has sent with named people: its name and their emails, nothing else.
    No screen gives the Owner's press for it yet, so its door refuses every caller (review 157)."""
    _need_on(store)
    emails = _emails(emails)
    shelf = plugin_shelf.Shelf(store, Path(folder))
    not_own = Refused("own", "Only a plugin you made, already on your other computers, can be shared.")
    try:
        installed = shelf.get(plugin_id)
    except (LookupError, plugin_shelf.Refused):
        raise not_own from None
    name = installed.manifest.id
    if installed.came_from != "workspace" or _setting(store, SENT_KEY + name) is None:
        raise not_own
    answer = account.call(lambda client, token: client.share_plugin(token, name, emails))
    if answer != {"done": True}:
        raise Refused("unreadable", "Joyfillia's online service did not say it shared the plugin. Try again later.")
    return {"done": True}


# ── the other computer: fetch, check, open, and wait for the Owner ───────────


def _offers_folder(folder: Path) -> Path:
    return Path(folder) / SYNC / OFFERS


def _readable_email(value: Any) -> str:
    """A sender's email as sync reads it itself, then as the shelf's one reader does: whole, or not at all."""
    if not isinstance(value, str) or len(value) > plugin_shelf.SENDER_MOST or not _EMAIL.fullmatch(value):
        raise _Unreadable
    try:
        return plugin_shelf.read_sender(value)
    except plugin_shelf.Refused:
        raise _Unreadable from None


class _Unreadable(Exception):
    pass


def _listed(answer: Any, keys: frozenset[str]) -> list[dict]:
    if not isinstance(answer, dict) or set(answer) != {"plugins"} or not isinstance(answer["plugins"], list):
        raise Refused("unreadable", _UNREADABLE)
    if len(answer["plugins"]) > MOST_LISTED:
        raise Refused("unreadable", _UNREADABLE)
    return [one if isinstance(one, dict) and set(one) == keys else None for one in answer["plugins"]]


def _wanted(account) -> tuple[list[dict], list[dict]]:
    """What the service lists for this computer: [{kind, key, name, sha256, from, share_id}], and what could
    not be read."""
    wanted, refused = [], []
    synced = account.call(lambda client, token: client.sync_plugins(token))
    for one in _listed(synced, frozenset({"name", "sha256", "updated_at", "size"})):
        try:
            if one is None or not isinstance(one["sha256"], str) or not _SHA256.fullmatch(one["sha256"]):
                raise _Unreadable
            name = plugin_shelf.checked_id(one["name"])
        except (_Unreadable, plugin_shelf.Refused):
            refused.append(Refused("unreadable", _UNREADABLE).as_dict(None))
            continue
        wanted.append({"kind": "sync", "key": f"sync:{name}", "name": name, "sha256": one["sha256"],
                       "from": None, "share_id": None})
    shared = account.call(lambda client, token: client.shared_plugins(token))
    for one in _listed(shared, frozenset({"id", "name", "sha256", "at", "from"})):
        try:
            if (one is None or not isinstance(one["id"], str) or not _SHARE_ID.fullmatch(one["id"])
                    or not isinstance(one["sha256"], str) or not _SHA256.fullmatch(one["sha256"])):
                raise _Unreadable
            name = plugin_shelf.checked_id(one["name"])
            sender = _readable_email(one["from"])
        except (_Unreadable, plugin_shelf.Refused):
            refused.append(Refused("unreadable", _UNREADABLE).as_dict(None))
            continue
        wanted.append({"kind": "shared", "key": f"shared:{one['id']}", "name": name, "sha256": one["sha256"],
                       "from": sender, "share_id": one["id"]})
    return wanted, refused


def _package_bytes(value: Any) -> bytes:
    """A package's bytes from its base64, in its one form, within MOST_PACKAGE."""
    if not isinstance(value, str):
        raise Refused("unreadable", _PACKAGE_UNREADABLE)
    if len(value) > 4 * (MOST_PACKAGE // 3 + 1):
        raise Refused("too-large", _TOO_LARGE)
    try:
        data = base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        raise Refused("unreadable", _PACKAGE_UNREADABLE) from None
    if base64.b64encode(data).decode("ascii") != value:
        raise Refused("unreadable", _PACKAGE_UNREADABLE)
    if len(data) > MOST_PACKAGE:
        raise Refused("too-large", _TOO_LARGE)
    return data


def _fetched(account, want: dict) -> bytes:
    """The bytes of one listed plugin, once their SHA-256 equals the list's and the answer's."""
    if want["kind"] == "sync":
        answer = account.call(lambda client, token: client.sync_get(token, want["name"]))
        keys, same = {"name", "package", "sha256", "updated_at"}, ("name", want["name"])
    else:
        answer = account.call(lambda client, token: client.shared_get(token, want["share_id"]))
        keys, same = {"id", "name", "package", "sha256"}, ("id", want["share_id"])
    if not isinstance(answer, dict) or set(answer) != keys or answer[same[0]] != same[1]:
        raise Refused("unreadable", _PACKAGE_UNREADABLE)
    if answer["name"] != want["name"]:
        raise Refused("name", "This plugin came under another name than it was listed with, so it was not opened.")
    data = _package_bytes(answer["package"])
    if not hashlib.sha256(data).hexdigest() == answer["sha256"] == want["sha256"]:
        raise Refused("fingerprint", _NOT_WHAT_WAS_SENT)
    return data


def _open(data: bytes, want: dict, offers: Path, vault_match) -> dict:
    """Open checked bytes into a new offer folder, check them for keys and by stage 6's rules, and keep the
    offer. Anything refused leaves nothing behind."""
    token = uuid.uuid4().hex
    place = offers / token
    offers.mkdir(parents=True, exist_ok=True)
    place.mkdir()
    keep = False
    try:
        package = place / PACKAGE
        try:
            secretscan.unpack(data, package, most_entries=plugin_shelf.MOST_FILES, most_bytes=plugin_shelf.MOST_BYTES)
        except ValueError:
            raise Refused("unpack", _NOT_A_PACK) from None
        checked = secretscan.pack(package, vault_match=vault_match)
        if checked.left_out:
            raise Refused("left-out", "This plugin holds files Joyfillia does not check, so it was not opened.")
        if not checked.ok:
            found = tuple({"path": f.path, "line": f.line, "sentence": f.sentence} for f in checked.findings)
            raise Refused("keys", "This plugin holds what looks like a key or a password, so it was not opened.", found)
        try:
            read = plugin_shelf.check_folder(package)
        except plugin_shelf.Refused:
            raise Refused("plugin", NOT_A_PLUGIN) from None
        if read.manifest.id != want["name"]:
            raise Refused("name", "This plugin came under another name than its own, so it was not opened.")
        offer = {**want, "fingerprint": read.fingerprint, "plugin": read.manifest.as_dict(), "at": time.time()}
        with open(place / OFFER_FILE, "x", encoding="utf-8", newline="\n") as out:
            json.dump(offer, out)
        keep = True
        return {**offer, "token": token}
    finally:
        if not keep:
            shutil.rmtree(place, ignore_errors=True)


def _read_offers(folder: Path, *, tidy: bool) -> list[dict]:
    """The offers waiting, each read whole; one that cannot be read is left out, and thrown away when `tidy`."""
    offers = _offers_folder(folder)
    if not offers.is_dir():
        return []
    kept = []
    for place in sorted(offers.iterdir()):
        try:
            if not _TOKEN.fullmatch(place.name) or place.is_symlink() or not place.is_dir():
                raise _Unreadable
            offer = json.loads((place / OFFER_FILE).read_text(encoding="utf-8"))
            if not isinstance(offer, dict) or set(offer) != _OFFER_KEYS or offer["kind"] not in KINDS:
                raise _Unreadable
        except (_Unreadable, OSError, ValueError):
            if tidy:
                shutil.rmtree(place, ignore_errors=True)
            continue
        kept.append({**offer, "token": place.name})
    return sorted(kept, key=lambda offer: (offer["at"], offer["token"]))


def _kept_offers(folder: Path) -> list[dict]:
    return _read_offers(folder, tidy=True)


def _readable_offers(folder: Path) -> list[dict]:
    return _read_offers(folder, tidy=False)


def _card(offer: dict) -> dict:
    return {"offer": offer["token"], "kind": offer["kind"], "from": offer["from"], "plugin": offer["plugin"],
            "fingerprint": offer["sha256"]}


def _installed_at(shelf: plugin_shelf.Shelf) -> set[tuple[str, str]]:
    return {(installed.manifest.id, installed.commit) for installed in shelf.listed()}


def fetch(store, account, folder: Path, *, vault_match: secretscan.VaultMatch | None = None) -> dict:
    """Read what the service lists for this computer and make a card of each new plugin that passes."""
    _need_on(store)
    wanted, refused = _wanted(account)
    shelf = plugin_shelf.Shelf(store, Path(folder))
    installed = _installed_at(shelf)
    offers = _offers_folder(folder)
    waiting = {(o["kind"], o["key"], o["sha256"]): o for o in _kept_offers(folder)}
    remembered = {(r["key"], r["sha256"]) for r in _remembered(store)}
    still, seen = set(), set()
    fetched = taken = 0
    for want in wanted:
        once = (want["kind"], want["key"]) if want["kind"] == "sync" else (want["kind"], want["from"], want["name"])
        if once in seen:  # one name listed many times is one card
            continue
        seen.add(once)
        if ((want["kind"] == "sync" and _setting(store, SENT_KEY + want["name"]) == want["sha256"])
                or _setting(store, NO_KEY + want["key"]) == want["sha256"]
                or (want["key"], want["sha256"]) in remembered
                or (want["name"], want["sha256"]) in installed):
            continue
        ident = (want["kind"], want["key"], want["sha256"])
        still.add(ident)
        if ident in waiting:
            continue
        if fetched >= MOST_FETCHED or taken >= MOST_RUN_BYTES:
            continue  # its turn comes at the next run
        fetched += 1
        try:
            data = _fetched(account, want)
            taken += len(data)
            _open(data, want, offers, vault_match)
        except Refused as why:
            refused.append(why.as_dict(want["name"]))
            _remember_refused(store, want, why)
    for ident, offer in waiting.items():
        if ident not in still:
            shutil.rmtree(offers / offer["token"], ignore_errors=True)
    return {"offers": [_card(offer) for offer in _kept_offers(folder)], "refused": refused}


def run(store, account, folder: Path, *, vault_match: secretscan.VaultMatch | None = None) -> dict:
    """Send what changed, then read what waits: what `POST /online/sync/run` does."""
    _need_on(store)
    with _ONE_AT_A_TIME:
        _need_on(store)
        sent = send(store, account, folder, vault_match=vault_match)
        offers = fetch(store, account, folder, vault_match=vault_match)
    return {"on": True, "sent": sent, "offers": offers}


def state(store, folder: Path) -> dict:
    """The switch, the cards waiting and what arrived and was refused, from this computer alone. It reads without
    the lock a run holds, so a screen is never kept waiting on the service; it writes nothing."""
    if not is_on(store):
        return {"on": False, "offers": [], "refused": []}
    installed = _installed_at(plugin_shelf.Shelf(store, Path(folder)))
    cards = [_card(offer) for offer in _readable_offers(folder) if (offer["name"], offer["sha256"]) not in installed]
    refused = [{"offer": r["token"], "kind": r["kind"], "name": r["name"], "reason": r["reason"],
                "sentence": r["sentence"]} for r in _remembered(store)]
    return {"on": True, "offers": cards, "refused": refused}


# ── what arrived and was refused, remembered ─────────────────────────────────

_REMEMBERED_KEYS = frozenset({"token", "kind", "key", "name", "sha256", "share_id", "reason", "sentence"})


def _remembered(store) -> list[dict]:
    """What was refused on arrival, newest last; anything kept that cannot be read whole is left out."""
    try:
        kept = json.loads(_setting(store, REFUSED_KEY) or "[]")
    except ValueError:
        return []
    if not isinstance(kept, list):
        return []
    return [one for one in kept if isinstance(one, dict) and set(one) == _REMEMBERED_KEYS
            and one["kind"] in KINDS and isinstance(one["token"], str) and _TOKEN.fullmatch(one["token"])][-MOST_REMEMBERED:]


def _keep_remembered(store, kept: list[dict]) -> None:
    _put(store, REFUSED_KEY, json.dumps(kept[-MOST_REMEMBERED:]))


def _remember_refused(store, want: dict, why: Refused) -> None:
    """Remember a refused arrival by its key and fingerprint, with Joyfillia's own sentence for it."""
    kept = [one for one in _remembered(store) if one["key"] != want["key"]]
    kept.append({"token": uuid.uuid4().hex, "kind": want["kind"], "key": want["key"], "name": want["name"],
                 "sha256": want["sha256"], "share_id": want["share_id"], "reason": why.reason, "sentence": str(why)})
    _keep_remembered(store, kept)


_NOT_WAITING = "That plugin is not waiting here. Look at the cards again."


def _offer(folder: Path, token: Any) -> dict:
    if not isinstance(token, str) or not _TOKEN.fullmatch(token):
        raise Refused("offer", _NOT_WAITING)
    for offer in _kept_offers(folder):
        if offer["token"] == token:
            return offer
    raise Refused("offer", _NOT_WAITING)


def not_here(store, account, folder: Path, token: Any) -> dict:
    """The Owner's "Not here", on a card or on something refused: remembered by name and fingerprint; a share is
    taken off the service's list."""
    _need_on(store)
    with _ONE_AT_A_TIME:
        if not isinstance(token, str) or not _TOKEN.fullmatch(token):
            raise Refused("offer", _NOT_WAITING)
        kept = _remembered(store)
        refused = [one for one in kept if one["token"] == token]
        if refused:
            offer = refused[0]
            _keep_remembered(store, [one for one in kept if one["token"] != token])
        else:
            offer = _offer(folder, token)
            shutil.rmtree(_offers_folder(folder) / offer["token"], ignore_errors=True)
        _put(store, NO_KEY + offer["key"], offer["sha256"])
    if offer["kind"] == "shared":
        account.call(lambda client, t: client.shared_delete(t, offer["share_id"]))
    return {"done": True}


def look(store, folder: Path, token: Any) -> dict:
    """The Owner's "Install" on a card: the opened folder, checked to be exactly what was read, handed to
    stage 6's shelf for its install sheet. Nothing is installed here."""
    _need_on(store)
    with _ONE_AT_A_TIME:
        offer = _offer(folder, token)
        package = _offers_folder(folder) / offer["token"] / PACKAGE
        try:
            read = plugin_shelf.check_folder(package)
        except plugin_shelf.Refused:
            raise Refused("changed", _CHANGED) from None
        if read.fingerprint != offer["fingerprint"]:
            raise Refused("changed", _CHANGED)
        # Stage 6's shelf copies the folder, checks the copy again and holds the install to it; its sheet shows
        # the true source (`sync`, or `shared` by the sender's email) and its yes is `/plugins/install`.
        sheet = plugin_shelf.Shelf(store, Path(folder)).stage(
            package, came_from=offer["kind"], commit=offer["sha256"], sender=offer["from"] or "")
        if sheet.get("fingerprint") != offer["fingerprint"]:  # the copy the shelf made must be the one read
            raise Refused("changed", _CHANGED)
        return sheet
