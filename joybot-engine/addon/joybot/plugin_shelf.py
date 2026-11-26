"""The shelf of plugins: what a plugin is, and installing, copying, updating and removing one.

A plugin is a folder: a `plugin.json` that declares what it reaches and what an Agent may ask of it,
and plain web files. This file owns every rule of that contract (stage-6-design.md, "The contract of
a plugin"). Everything here treats a plugin as hostile, wherever it came from: a folder is checked
for kinds of file, counts, sizes and links before anything is copied, and the manifest that counts
is the one read back from the copied files, never from the source.

The installed layout (stage-6-plan.md): `<data folder>/joybot/plugins/<id>/<version>/` holds the
files and `<data folder>/joybot/plugins/<id>/current.json` names the version in use. Only this file
writes there; the box reads it and writes nothing.
"""

from __future__ import annotations

import errno
import hashlib
import ipaddress
import json
import os
import re
import shutil
import sqlite3
import stat
import time
import unicodedata
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from . import system
from .store import BrainStore, note_problem, utc_now


class Refused(ValueError):
    """A plugin, or a step asked of the shelf, that cannot be. The words say why, for the Owner."""


# ── the contract ─────────────────────────────────────────────────────────────

MANIFEST = "plugin.json"
CURRENT = "current.json"
PLUGINS = "plugins"
"""The installed plugins' folder, in the add-on's folder of the data folder."""
DRAFTS = ".drafts"
"""Where a draft box's files are (phase 6), per Workspace: `.drafts/<workspace>/<id>/`. Never an id: an id cannot
start with a dot."""
STAGED = ".staging"
"""Copies looked at on the install sheet and not yet installed. Never an id either."""
FETCHING = ".fetching"
"""Where a link's commit is fetched before it is staged (phase 7, `plugin_link.py`). Never an id either."""
STAGED_FOR_S = 3600
"""A staged copy older than this is thrown away at the next look."""
MOST_STAGED = 5
"""At most this many staged copies wait on the shelf; the oldest goes when another is made."""
KIT = "kit"
"""The path the box serves Joyfillia's own `joyfillia.js` at; a plugin may hold nothing there."""
FILES_LIST = "files.json"
"""Written by the shelf into each installed version: every path the box may serve, its size and hash."""
COPIES = "plugins"
"""Where "Copy to change it" puts a copy, in a Workspace's folder."""

MOST_FILES = 200
MOST_BYTES = 10 * 1024 * 1024
MOST_MANIFEST_BYTES = 64 * 1024
MOST_HOSTS = 3
MOST_FIELDS = 12
MOST_TEXT = 4000
MOST_LIST = 100
MOST_ACTIONS = 30
MOST_SAYS = 120
MOST_NAME = 40
MOST_DESCRIPTION = 200

FILE_KINDS = frozenset({".html", ".js", ".css", ".png", ".svg", ".webp", ".woff2"})
"""The kinds of file a plugin may hold, beside its `plugin.json`."""
KINDS = ("simple", "service", "account", "paid")
FILES_REACH = ("pick", "save")
CHOICES = ("allowed", "asks_first", "not_allowed")
"""The Owner's choice per action: "Allowed", "Asks first", "Not allowed"."""
CAME_FROM = ("first_set", "workspace", "link", "store", "sync", "shared")
"""Where a plugin comes from. `store` (stage 7, phase 14a, brief 131): a package from the store, whose
signature and fingerprint `shelf.py` checked and which `secretscan.unpack` opened; its source is
`store:<item id>` and its commit the fingerprint the service signed. `sync` and `shared` (stage 7, phase
14b, brief 150): a package from the Owner's other computer, or shared with him by someone, whose
fingerprint `sync.py` checked and which `secretscan.unpack` opened; the source is `sync`, or
`shared:<the sender's email>`, the maker kept is MAKER_SYNC or that email, and the commit the package's
fingerprint. The email is someone else's words: a screen shows it framed, never inside a sentence."""
MAKER_SYNC = "Your other computer"
"""The maker kept for a plugin from the Owner's other computer; the screens show their own words for it."""
MAKER_JOYFILLIA = "Joyfillia"
MADE_IN = "Made in {workspace}"
MADE_IN_GONE = "Made in a Workspace since removed"

FIRST_SET = ("board", "colours", "icons", "data-table", "pictures", "qr-codes", "timer", "notepad", "timeline")
"""The ids kept for Joyfillia's own first set: no other plugin may take one."""

_ID = re.compile(r"[a-z0-9][a-z0-9-]{2,39}")
_ACTION = re.compile(r"[a-z][a-z0-9_]{0,39}")
_FIELD = re.compile(r"[a-z][a-z0-9_]{0,39}")
_VERSION = re.compile(r"(\d{1,6})\.(\d{1,6})\.(\d{1,6})")
_KEY_NAME = re.compile(r"[A-Za-z0-9_.-]{1,60}")
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_PATH_PART = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._-]{0,99}")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_DEVICES = frozenset({"CON", "PRN", "AUX", "NUL"} | {f"{kind}{n}" for kind in ("COM", "LPT") for n in range(10)})
_TOKEN = re.compile(r"[0-9a-f]{32}")
_STORE_ITEM = re.compile(r"[A-Za-z0-9_-]{1,64}")
_FINGERPRINT = re.compile(r"[0-9a-f]{64}")
SENDER = re.compile(r"[!-?A-~]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63})+")
"""One email address, plain ASCII, in the shape `online.py` reads one; SENDER_MOST characters at most."""
SENDER_MOST = 80
"""The one limit on a sender's email (review 157): what every screen shows whole. Longer is refused, never cut."""


def read_sender(value: Any) -> str:
    """The email of the person who shared a plugin, whole and in lower case: one plain-ASCII address of at most
    SENDER_MOST characters, or refused. The one reader, for this shelf and for `sync.py`."""
    if not isinstance(value, str) or len(value) > SENDER_MOST or not SENDER.fullmatch(value):
        raise Refused("A shared plugin needs the one email address, of at most 80 plain characters, of the person who"
                      " shared it.")
    return value.lower()
MOST_STORE_MAKER = 80
_OWN_NAMES = ("joyfla", "joybot")
"""Joyfillia's own names as `looks_like_joyfillia` reads them: no maker from the store may hold either."""
_MAKER_NAME = re.compile(r"[A-Za-z0-9 .,&'-]+")
_MAKER_MARKS = re.compile(r"[ .,&'-]+")
_LOOK_ALIKE = str.maketrans({"1": "l", "0": "o", "i": "l"})
_OTHER_ALPHABETS = str.maketrans(
    {
        # Letters of other alphabets that are drawn like a Latin one (after case folding): Cyrillic, Greek and IPA.
        "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0443": "y", "\u0445": "x",
        "\u0456": "i", "\u0457": "i", "\u0458": "j", "\u04cf": "l", "\u0501": "d", "\u051b": "q", "\u051d": "w",
        "\u04bb": "h", "\u0455": "s", "\u0432": "b", "\u043d": "h", "\u0442": "t", "\u043a": "k", "\u043c": "m",
        "\u03bf": "o", "\u03b9": "i", "\u03b1": "a", "\u03bd": "v", "\u03f3": "j", "\u03ba": "k", "\u03c1": "p",
        "\u03c4": "t", "\u03c5": "u", "\u03b5": "e", "\u03b7": "n", "\u0131": "i", "\u0269": "i", "\u029d": "j",
        "\u0251": "a", "\u0261": "g", "\u026a": "i", "\u029f": "l", "\u1d0f": "o", "\u0185": "b",
    }
)
MAKER_LETTERS = "A maker's name may hold only the letters A to Z, digits, spaces and . , & ' -"
MAKER_FORGED = "A maker in the store may not use Joyfillia's name"


def _folded(name: str) -> str:
    """`name` as the eye may read it in Latin letters: compatibility forms made plain (full-width, mathematical), case
    folded, accents and other marks taken off, and letters of other alphabets drawn like a Latin one turned into it."""
    plain = unicodedata.normalize("NFKD", unicodedata.normalize("NFKC", name).casefold())
    return "".join(c for c in plain if not unicodedata.category(c).startswith("M")).translate(_OTHER_ALPHABETS)


def looks_like_joyfillia(name: str) -> bool:
    """Whether a maker's name is, or looks like, Joyfillia's own (or JoyBot's), from the start of one of its
    words, in any case, with marks or spaces inside, `1` for `l`, `0` for `o` and a letter written twice:
    "Joy Bot", "The J0yfi11ia team". Inside a word it is not: "Enjoy Bots Ltd" passes (review 133). A name in other
    alphabets is folded first (`_folded`): "J\u043eyfillia" with a Cyrillic o, full-width and mathematical letters, accents
    (send back 2 of brief 162: the pay dialog asks the same question of a plugin's name)."""
    words = [w for w in _MAKER_MARKS.split(_folded(name).translate(_LOOK_ALIKE)) if w]
    for start in range(len(words)):
        letters = re.sub(r"[^a-z]", "", "".join(words[start:]))
        if any(re.sub(r"(.)\1+", r"\1", letters).startswith(own) for own in _OWN_NAMES):
            return True
    return False


def maker_problem(name: str) -> str | None:
    """Why a maker's name from the store is refused, or None: the one rule, for `plugin_shelf` and `shelf`.
    Only ASCII letters, digits, spaces and . , & ' - are taken; then the name may not look like Joyfillia's."""
    if not _MAKER_NAME.fullmatch(name):
        return MAKER_LETTERS + "."
    if looks_like_joyfillia(name):
        return MAKER_FORGED + "."
    return None
_NUMERIC_HOST = re.compile(r"[0-9]+|0x[0-9a-f]*")
"""An id Chromium reads as an address in a standard scheme's host (`1234` is `0.0.4.210`): the box can never
open it, so the shelf refuses it too (the box's `isPluginId`, brief 047's review)."""
_FIELD_TYPES = ("text", "number", "yes_no", "one_of", "list")
_REACH_KEYS = ("network", "account", "files", "checkout")


@dataclass(frozen=True)
class Action:
    name: str
    says: str
    input: dict
    output: dict
    changes: bool


@dataclass(frozen=True)
class Manifest:
    id: str
    name: str
    description: str
    version: str
    start: str
    kind: str
    network: tuple[str, ...] = ()
    account: dict | None = None
    """{"host": …, "key": the Vault's name of the key}. The key itself is never here."""
    files: tuple[str, ...] = ()
    checkout: str | None = None
    actions: tuple[Action, ...] = ()

    def reach(self) -> dict:
        return {
            "network": list(self.network),
            "account": dict(self.account) if self.account else None,
            "files": list(self.files),
            "checkout": self.checkout,
        }

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "start": self.start,
            "kind": self.kind,
            "reach": self.reach(),
            "actions": [
                {"name": a.name, "says": a.says, "input": a.input, "output": a.output, "changes": a.changes}
                for a in self.actions
            ],
        }


@dataclass(frozen=True)
class Checked:
    """A folder that passed every rule: its manifest, its files (paths from the folder, with `/`),
    their size and a fingerprint of them all, so an install can be held to what the Owner saw."""

    manifest: Manifest
    files: tuple[str, ...]
    size: int
    fingerprint: str


MOST_NAMED = 64
"""The longest word of a plugin a refusal names; a longer one is spoken of by its kind."""
_PATH_WORD = re.compile(r"[A-Za-z0-9._~-]{1,100}")


def _plain_host(value: str) -> bool:
    return bool(value) and all(_LABEL.fullmatch(label) for label in value.lower().split("."))


def _plain_path(value: str) -> bool:
    return all(_PATH_WORD.fullmatch(part) for part in value.split("/"))


_WORDS: dict[str, tuple[Callable[[str], bool], str, str]] = {
    # kind: (the plain rule a word must pass to be named, how a named word is shown, what stands for it otherwise)
    "host": (_plain_host, "{!r}", "A host"),
    "id": (lambda value: bool(_ID.fullmatch(value)), "{}", "this plugin"),
    "version": (lambda value: bool(_VERSION.fullmatch(value)), "{}", "a version"),
    "action": (lambda value: bool(_ACTION.fullmatch(value)), "{}", "an action"),
    "key": (lambda value: bool(_FIELD.fullmatch(value)), "{}", "a key"),
    "start": (_plain_path, "The plugin's start {!r}", "The plugin's start"),
    "file": (_plain_path, "{}", "A file of the plugin"),
    "hosts": (_plain_host, "{}", "its hosts"),
    "staged": (lambda value: bool(_TOKEN.fullmatch(value)), "{}", "the staged copy"),
    "the file": (_plain_path, "The file {}", "A file of the plugin"),
    "the folder": (_plain_path, "The folder {}", "A folder of the plugin"),
}


def _word(kind: str, value: Any) -> str:
    """The one way a refusal of the shelf speaks a word the plugin wrote (a host, an id, a version, an
    action's or a key's name, a path). The word is named only when it passes the plain rule of its kind
    and is at most MOST_NAMED characters (a list: every word of it); otherwise the kind stands for it,
    so a word written as a sentence can never speak on the page, or to an Agent, as Joyfillia."""
    plain, shown, instead = _WORDS[kind]
    words = value if isinstance(value, (list, tuple)) else [value]
    if words and all(isinstance(word, str) and len(word) <= MOST_NAMED and plain(word) for word in words):
        return ", ".join(shown.format(word) for word in words)
    return instead


def version_key(version: str) -> tuple[int, int, int]:
    found = _VERSION.fullmatch(version)
    if not found:
        raise Refused("The plugin's version must be three numbers, like 1.0.0.")
    return int(found[1]), int(found[2]), int(found[3])


def checked_id(value: Any) -> str:
    """A plugin's id, as the rule says. Used for every id that comes from outside, before any path."""
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise Refused(
            "The plugin's id must be 3 to 40 lowercase letters, digits and dashes, starting with a letter or a digit."
        )
    if value.upper() in _DEVICES:
        raise Refused(f"The plugin's id {_word('id', value)} is a name Windows keeps for a device. Give it another id.")
    if _NUMERIC_HOST.fullmatch(value):
        raise Refused(f"The plugin's id {_word('id', value)} reads as a number. Give it an id with a letter or a dash.")
    return value


def _text(data: dict, key: str, longest: int, *, needed: bool = True) -> str:
    value = data.get(key, "")
    if not isinstance(value, str):
        raise Refused(f"The plugin's {key} must be plain text.")
    value = value.strip()
    if needed and not value:
        raise Refused(f"The plugin's {key} is missing.")
    if len(value) > longest:
        raise Refused(f"The plugin's {key} is at most {longest} characters.")
    if _CONTROL.search(value):
        raise Refused(f"The plugin's {key} must be plain text, without control characters.")
    return value


def _host(value: Any) -> str:
    """A whole host name over https, kept as its bare name. Refused in words otherwise."""
    if not isinstance(value, str) or not value.strip():
        raise Refused("A host in reach.network must be a host name, like api.example.com.")
    text = value.strip()
    if "://" in text:
        scheme, _, rest = text.partition("://")
        if scheme.lower() != "https":
            raise Refused(f"{_word('host', text)} in reach.network: a plugin talks only over https.")
        text = rest.removesuffix("/")
    host = text.lower()
    bare = host.strip("[]")
    try:
        ipaddress.ip_address(bare)
    except ValueError:
        pass
    else:
        raise Refused(f"{_word('host', value)} in reach.network: an address by number is not allowed; give a host name.")
    labels = host.split(".")
    if (
        len(host) > 253
        or len(labels) < 2
        or not all(_LABEL.fullmatch(label) for label in labels)
        or not labels[-1].isalpha()
        or host.endswith((".local", ".localhost", ".internal", ".lan", ".home"))
    ):
        raise Refused(
            f"{_word('host', value)} in reach.network is not a whole host name, like api.example.com "
            "(no port, path, star or name of this computer)."
        )
    return host


def _checkout(value: Any) -> str:
    if not isinstance(value, str) or len(value) > 500 or _CONTROL.search(value):
        raise Refused("reach.checkout must be the https address of the maker's checkout.")
    try:
        parts = urlsplit(value.strip())
        port = parts.port
    except ValueError:
        raise Refused("reach.checkout is not an address that can be read.") from None
    if parts.scheme != "https":
        raise Refused("reach.checkout must be an https address.")
    if parts.username or parts.password or port or not parts.hostname:
        raise Refused("reach.checkout must be a plain https address, without a name, password or port.")
    _host(parts.hostname)
    return value.strip()


def _field_spec(spec: Any, where: str, *, in_list: bool = False) -> dict:
    if not isinstance(spec, dict):
        raise Refused(f"{where} must describe the field, like {{\"type\": \"text\", \"longest\": 200}}.")
    kind = spec.get("type")
    if kind not in _FIELD_TYPES:
        raise Refused(f"{where}: its type must be one of " + ", ".join(_FIELD_TYPES) + ".")
    allowed = {"type", "optional"} | {"text": {"longest"}, "one_of": {"of"}, "list": {"of", "most"}}.get(kind, set())
    unknown = sorted(set(spec) - allowed)
    if unknown:
        raise Refused(f"{where} has what the contract does not know: {_word('key', unknown)}.")
    optional = spec.get("optional", False)
    if not isinstance(optional, bool):
        raise Refused(f"{where}: optional must be true or false.")
    kept: dict = {"type": kind}
    if optional:
        kept["optional"] = True
    if kind == "text":
        longest = spec.get("longest")
        if isinstance(longest, bool) or not isinstance(longest, int) or longest < 1:
            raise Refused(f"{where}: a text field needs its longest length, a whole number.")
        if longest > MOST_TEXT:
            raise Refused(f"{where}: a text field is at most {MOST_TEXT} characters long.")
        kept["longest"] = longest
    elif kind == "one_of":
        choices = spec.get("of")
        if (
            not isinstance(choices, list)
            or not 1 <= len(choices) <= MOST_LIST
            or not all(isinstance(c, str) and c and len(c) <= 100 and not _CONTROL.search(c) for c in choices)
            or len(set(choices)) != len(choices)
        ):
            raise Refused(f"{where}: one_of needs a list of 1 to {MOST_LIST} different words.")
        kept["of"] = list(choices)
    elif kind == "list":
        if in_list:
            raise Refused(f"{where}: a list cannot hold lists.")
        most = spec.get("most")
        if isinstance(most, bool) or not isinstance(most, int) or most < 1 or most > MOST_LIST:
            raise Refused(f"{where}: a list holds at most {MOST_LIST} items; say how many with \"most\".")
        kept["of"] = _field_spec(spec.get("of"), f"{where}'s items", in_list=True)
        kept["most"] = most
    return kept


def _fields(value: Any, where: str) -> dict:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise Refused(f"{where} must be an object of named fields.")
    if len(value) > MOST_FIELDS:
        raise Refused(f"{where} has {len(value)} fields; an action takes or gives at most {MOST_FIELDS}.")
    kept = {}
    for name, spec in value.items():
        if not isinstance(name, str) or not _FIELD.fullmatch(name):
            raise Refused(f"{where}: a field's name must be lowercase letters, digits and _.")
        kept[name] = _field_spec(spec, f"{where}.{_word('key', name)}")
    return kept


def _actions(value: Any) -> tuple[Action, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise Refused("The plugin's actions must be a list.")
    if len(value) > MOST_ACTIONS:
        raise Refused(f"A plugin has at most {MOST_ACTIONS} actions.")
    found: list[Action] = []
    for item in value:
        if not isinstance(item, dict):
            raise Refused("Each action must be an object with its name, says, input, output and changes.")
        name = item.get("name")
        if not isinstance(name, str) or not _ACTION.fullmatch(name):
            raise Refused("An action's name must be lowercase letters, digits and _.")
        if any(action.name == name for action in found):
            raise Refused(f"Two actions are named {_word('action', name)}.")
        says = item.get("says")
        if not isinstance(says, str) or not says.strip() or len(says.strip()) > MOST_SAYS or _CONTROL.search(says):
            raise Refused(f"The action {_word('action', name)}: says must be one plain sentence of at most {MOST_SAYS} characters.")
        changes = item.get("changes", False)
        if not isinstance(changes, bool):
            raise Refused(f"The action {_word('action', name)}: changes must be true or false.")
        found.append(
            Action(
                name=name,
                says=says.strip(),
                input=_fields(item.get("input"), f"The action {_word('action', name)}'s input"),
                output=_fields(item.get("output"), f"The action {_word('action', name)}'s output"),
                changes=changes,
            )
        )
    return tuple(found)


def is_plain_name(name: str) -> bool:
    """A name a plugin's file or folder may have: letters, digits, `.`, `_` and `-`, not starting with
    a dot, not ending with one, and not a name Windows keeps for a device (`nul.js` is the device)."""
    return bool(_PATH_PART.fullmatch(name)) and not name.endswith(".") and name.split(".")[0].upper() not in _DEVICES


def _start(value: Any, files: Iterable[str]) -> str:
    if value is None:
        value = "index.html"
    if not isinstance(value, str) or not value.strip():
        raise Refused("The plugin's start must name its first page.")
    named = value.strip()
    parts = named.split("/")
    if "\\" in named or ":" in named or named.startswith("/") or not all(is_plain_name(p) for p in parts):
        raise Refused(f"{_word('start', named)} must be a page inside its folder, like index.html.")
    if not named.endswith(".html"):
        raise Refused(f"{_word('start', named)} must be an .html page.")
    if named not in set(files):
        raise Refused(f"{_word('start', named)} is not in its folder.")
    return named


ACCOUNT_ONE_HOST = (
    "A plugin that uses your account talks to its account's host and no other: reach.network names that one host, "
    "and reach.account names it with the Vault's name of the key."
)
"""Review 217, finding 2 (ruled for the Owner): what an account plugin reads with the key can go only where the key goes."""


def parse_manifest(data: Any, files: Iterable[str]) -> Manifest:
    """The manifest, every rule of the contract checked. `files` are the folder's files, with `/`."""
    if not isinstance(data, dict):
        raise Refused("plugin.json must hold one object.")
    plugin_id = checked_id(data.get("id"))
    name = _text(data, "name", MOST_NAME)
    description = _text(data, "description", MOST_DESCRIPTION)
    version = data.get("version")
    if not isinstance(version, str):
        raise Refused("The plugin's version must be three numbers, like 1.0.0.")
    version_key(version)
    kind = data.get("kind", "simple")
    if kind not in KINDS:
        raise Refused("The plugin's kind must be one of " + ", ".join(KINDS) + ".")
    reach = data.get("reach") or {}
    if not isinstance(reach, dict):
        raise Refused("The plugin's reach must be an object.")
    unknown = sorted(set(reach) - set(_REACH_KEYS))
    if unknown:
        raise Refused(f"The plugin asks for a reach the contract does not know: {_word('key', unknown)}.")

    network_given = reach.get("network") or []
    if not isinstance(network_given, list):
        raise Refused("reach.network must be a list of host names.")
    if len(network_given) > MOST_HOSTS:
        raise Refused(f"reach.network names {len(network_given)} hosts; a plugin talks to at most {MOST_HOSTS}.")
    network = tuple(dict.fromkeys(_host(host) for host in network_given))
    if network and kind == "simple":
        raise Refused("A simple plugin reaches nothing: reach.network must be empty.")

    account = reach.get("account")
    if account is not None:
        if kind != "account":
            raise Refused("reach.account is only for a plugin of the account kind.")
        if not isinstance(account, dict) or set(account) != {"host", "key"}:
            raise Refused("reach.account must name its host and the Vault's name of the key, and nothing else.")
        host = _host(account["host"])
        if host not in network:
            raise Refused("reach.account's host must be in reach.network.")
        if not isinstance(account["key"], str) or not _KEY_NAME.fullmatch(account["key"]):
            raise Refused("reach.account's key must be the Vault's name of the key, not the key.")
        account = {"host": host, "key": account["key"]}
    if kind == "account" and (account is None or network != (account["host"],)):
        raise Refused(ACCOUNT_ONE_HOST)

    files_reach = reach.get("files") or []
    if not isinstance(files_reach, list) or not all(f in FILES_REACH for f in files_reach):
        raise Refused("reach.files may hold only pick and save.")

    checkout = reach.get("checkout")
    if checkout is not None:
        if kind != "paid":
            raise Refused("reach.checkout is only for a plugin of the paid kind.")
        checkout = _checkout(checkout)

    return Manifest(
        id=plugin_id,
        name=name,
        description=description,
        version=version,
        start=_start(data.get("start"), files),
        kind=kind,
        network=network,
        account=account,
        files=tuple(dict.fromkeys(files_reach)),
        checkout=checkout,
        actions=_actions(data.get("actions")),
    )


# ── the folder ───────────────────────────────────────────────────────────────


def _is_link(path: Path) -> bool:
    return path.is_symlink() or os.path.isjunction(path)


def _walk(folder: Path) -> list[tuple[str, Path, os.stat_result]]:
    """Every file of the folder: (its path from the folder with `/`, its whole path, its lstat).
    Refused in words, naming it, at the first link, junction, hard link, file of another kind,
    or past the caps."""
    if not folder.is_dir() or _is_link(folder):
        raise Refused("That plugin's folder does not exist.")
    found: list[tuple[str, Path, os.stat_result]] = []
    total = 0
    for here, folders, names in os.walk(folder, followlinks=False):
        base = Path(here)
        for name in sorted(folders):
            whole = base / name
            shown = whole.relative_to(folder).as_posix()
            if _is_link(whole):
                raise Refused(f"{_word('file', shown)} is a link or junction; a plugin may hold none.")
            if not is_plain_name(name):
                raise Refused(f"{_word('the folder', shown)} has a name a plugin may not use.")
            if base == folder and name.lower() == KIT:
                raise Refused("kit/ is Joyfillia's own path; a plugin may hold nothing there.")
        folders.sort()
        for name in sorted(names):
            whole = base / name
            shown = whole.relative_to(folder).as_posix()
            about = whole.lstat()
            if stat.S_ISLNK(about.st_mode) or _is_link(whole):
                raise Refused(f"{_word('file', shown)} is a link; a plugin may hold none.")
            if not stat.S_ISREG(about.st_mode):
                raise Refused(f"{_word('file', shown)} is not a plain file.")
            if about.st_nlink > 1:
                raise Refused(f"{_word('file', shown)} is a hard link to a file elsewhere; a plugin may hold none.")
            if not is_plain_name(name):
                raise Refused(f"{_word('the file', shown)} has a name a plugin may not use.")
            if shown != MANIFEST and Path(name).suffix.lower() not in FILE_KINDS:
                raise Refused(
                    f"{_word('file', shown)} is not a kind of file a plugin may hold "
                    "(only plugin.json, .html, .js, .css, .png, .svg, .webp and .woff2)."
                )
            found.append((shown, whole, about))
            total += about.st_size
            if len(found) > MOST_FILES:
                raise Refused(f"The plugin has more than {MOST_FILES} files.")
            if total > MOST_BYTES:
                raise Refused(f"The plugin is larger than {MOST_BYTES // (1024 * 1024)} MB.")
    refuse_case_twins(shown for shown, _, _ in found)
    return found


def refuse_case_twins(paths: Iterable[str]) -> None:
    """Refused in words when two files or folders differ only by case (`a.js` and `A.js`): on this
    computer they are one name, so one would overwrite the other in the copy."""
    seen: dict[str, str] = {}
    for path in paths:
        parts = path.split("/")
        for depth in range(1, len(parts) + 1):
            named = "/".join(parts[:depth])
            other = seen.setdefault(named.lower(), named)
            if other != named:
                raise Refused(f"{_word('file', [other, named])} differ only by case; a plugin may not hold both.")


def folder_in(workspace_folder: str | Path, path: Any) -> Path:
    """A plugin's folder named from a Workspace's folder (`plugins/jam-jar`), as a whole path. Refused
    in words when it is not a folder inside it: a door never takes a folder from anywhere else."""
    if not isinstance(path, str) or not path.strip():
        raise Refused("Say which folder holds the plugin.")
    base = Path(workspace_folder).resolve()
    named = Path(path.strip())
    if named.is_absolute() or named.drive:
        raise Refused("Name the plugin's folder from the Workspace's folder, not from the drive.")
    whole = (base / named).resolve()
    if whole == base or base not in whole.parents:
        raise Refused("That folder is outside the Workspace's folder.")
    if not whole.is_dir():
        raise Refused("That folder does not exist.")
    return whole


def _read_manifest(path: Path) -> Any:
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise Refused("The folder has no plugin.json.") from None
    if len(raw) > MOST_MANIFEST_BYTES:
        raise Refused("plugin.json is too large.")
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise Refused("plugin.json is not readable JSON.") from None


def check_folder(folder: Path) -> Checked:
    """A plugin's folder checked against every rule, nothing copied. Refused in words, naming the
    rule and the file, when one fails."""
    folder = Path(folder)
    walked = _walk(folder)
    paths = [shown for shown, _, _ in walked]
    if MANIFEST not in paths:
        raise Refused("The folder has no plugin.json.")
    manifest = parse_manifest(_read_manifest(folder / MANIFEST), paths)
    digest = hashlib.sha256()
    for shown, whole, _ in walked:
        digest.update(shown.encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(whole.read_bytes()).digest())
    return Checked(manifest, tuple(paths), sum(about.st_size for _, _, about in walked), digest.hexdigest())


def _copy_checked(walked: list[tuple[str, Path, os.stat_result]], into: Path) -> None:
    """Copy the walked files into `into`, a new folder. The copy is made again from the folder by `_copy_safely`,
    which opens nothing through a link (brief 136, send back 1), and every file copied must be the very file that was
    walked, at the same path: a file or folder swapped for a link, or through a junction, since it was walked is
    refused, and so is a file added or gone."""
    if not walked:
        return
    shown, whole, _ = walked[0]
    root = whole
    for _ in shown.split("/"):
        root = root.parent
    copied = _copy_safely(root, into)
    seen = {found: about for found, _, about in walked}
    if set(copied) != set(seen):
        raise Refused("The plugin changed while it was being copied. Try again.")
    for found, about in seen.items():
        if not _same(copied[found][1], about):
            raise _changed(found)


def _remove_tree(path: Path) -> bool:
    """Remove a folder of the shelf's, never following a link (`system.remove_tree`, the Library's too). False when
    something is held open."""
    try:
        system.remove_tree(path)
        return True
    except OSError:
        return False


NOT_MOVED_IN = "Joyfillia could not put the copy into the Workspace's folder. Nothing was copied. Try again in a moment."
NOT_FINISHED = "Joyfillia could not put the copy into the Workspace's folder. The copy was not finished. Try again in a moment."
LEADS_OUTSIDE = "The Workspace's plugins folder leads outside it; the copy is not made there."


def _move_in(made: Path, target: Path, meant: Path, home: Path) -> None:
    """Move `made`, a folder of the shelf's own, to `target` in a Workspace's folder, and check what landed: the very
    folder that was made (the same file system identity), not through a link, at the real place `meant`. Else what
    landed is taken out by `target` alone (`_take_out`), and refused. On another drive the folder is copied, not moved,
    and only its place can be checked."""
    made_about = os.lstat(made)
    try:
        os.replace(made, target)
        moved = made_about
    except OSError as error:
        if error.errno != errno.EXDEV:
            raise Refused(NOT_MOVED_IN) from None
        try:
            shutil.copytree(made, target)
        except FileExistsError:
            raise Refused(NOT_MOVED_IN) from None  # something is at `target` that is not the copy: left alone
        except OSError:
            _take_out_half_made(target, meant)
            raise Refused(NOT_FINISHED) from None
        moved = None
    if not _landed(target, meant, moved):
        _take_out(target, made, moved, home)
        raise Refused(LEADS_OUTSIDE)


def _landed(target: Path, meant: Path, made: os.stat_result | None) -> bool:
    """Whether `target` is a folder, not a link and not through one, at the real place `meant`, and (when it was moved)
    the very folder `made` was. Anything that cannot be told is not landed."""
    try:
        about = os.lstat(target)
        if _is_link(target.parent) or _is_link(target) or not stat.S_ISDIR(about.st_mode):
            return False
        if made is not None and (about.st_dev, about.st_ino) != (made.st_dev, made.st_ino):
            return False
        real = os.path.realpath(target)
    except OSError:
        return False
    final = _folder_final_path(target) if system.is_windows() else real
    want = os.path.normcase(str(meant))
    return final is not None and os.path.normcase(final) == want and os.path.normcase(real) == want


def _take_out_half_made(target: Path, meant: Path) -> None:
    """A copy to another drive that failed half way: what was made at `target` is removed by that path, never through a
    link (`system.remove_tree`), and only while its folder and it are no link and it is at the real place `meant`.
    Otherwise it is left (known issues)."""
    try:
        if system.is_link(target):
            system.remove_tree(target)  # the link itself, never what it leads to
            return
        if _is_link(target.parent) or os.path.normcase(os.path.realpath(target)) != os.path.normcase(str(meant)):
            return
        system.remove_tree(target)
    except OSError:
        return


def _take_out(target: Path, made: Path, moved: os.stat_result | None, home: Path) -> None:
    """Take out what landed at `target`, by that path only (review 203): a link or a junction found there is unlinked,
    never walked into. A moved folder is moved back by that path into the shelf's own folder, beside `made`, and removed
    there only when it is the very folder made; anything else is put back where it came from. A folder copied to
    another drive is left: what its path leads to now may be anything."""
    try:
        if system.is_link(target):
            system.remove_tree(target)
            return
        if moved is None:
            return
        came_from = os.path.realpath(target)
        held = made.with_name(made.name + "-back")
        os.replace(target, held)
    except OSError:
        return
    try:
        about = os.lstat(held)
        if (about.st_dev, about.st_ino) == (moved.st_dev, moved.st_ino) and not system.is_link(held):
            system.remove_tree(held)
        else:
            os.replace(held, came_from)  # not the copy: put back as it was
    except OSError as error:
        note_problem(home, agent="joyfillia", operation="plugin_copy_take_out", error=error)


def _write_json(path: Path, data: dict) -> None:
    fresh = path.with_name(f".{path.name}.{uuid.uuid4().hex}")
    fresh.write_text(json.dumps(data), encoding="utf-8")
    os.replace(fresh, path)


# ── what an Agent may do ─────────────────────────────────────────────────────


def reaches_nothing(manifest: Manifest) -> bool:
    """No host, no account and no checkout. Files the Owner picks himself, each time, do not count
    (brief 050, F7)."""
    return not (manifest.network or manifest.account or manifest.checkout)


def starting_choice(manifest: Manifest) -> str:
    """The Owner's choice an action starts with: Allowed for a plugin that reaches nothing, whether
    or not the action changes its own data; Asks first for any other."""
    return "allowed" if reaches_nothing(manifest) else "asks_first"


def action_difference(old: Manifest, new: Manifest) -> tuple[list[str], list[str]]:
    """(the actions of `new` that `old` had with another sentence, input, output or changes; the
    actions `old` did not have)."""
    before = {action.name: action for action in old.actions}
    changed = [a.name for a in new.actions if a.name in before and a != before[a.name]]
    added = [a.name for a in new.actions if a.name not in before]
    return changed, added


def reach_difference(old: Manifest, new: Manifest) -> tuple[dict, dict]:
    """(what `new` reaches that `old` did not, what `old` reached that `new` does not), by kind."""

    def kinds(manifest: Manifest) -> dict[str, list]:
        return {
            "network": list(manifest.network),
            "account": [manifest.account] if manifest.account else [],
            "files": list(manifest.files),
            "checkout": [manifest.checkout] if manifest.checkout else [],
        }

    before, after = kinds(old), kinds(new)
    added = {kind: [item for item in after[kind] if item not in before[kind]] for kind in after}
    gone = {kind: [item for item in before[kind] if item not in after[kind]] for kind in before}
    return added, gone


_NOTHING = {"network": [], "account": [], "files": [], "checkout": []}

_FIRST_SET_NOTED: set[tuple[str, str]] = set()
FIRST_SET_REFUSED = "first-set-refused.json"
"""On the shelf: the first-set updates refused, each said once (review 206, F4)."""
FIRST_SET_DIR = Path(__file__).resolve().parent / "first_set"
_STARTED: set[str] = set()  # the add-on folders whose first set this process has installed at its start


def install_first_set_at_start(home: Path, first_set: Path = FIRST_SET_DIR) -> list[str]:
    """The add-on's start (`register`, brief 172): the first set installed once in this process, each plugin never
    again after the Owner removed it (`Shelf.install_first_set`). Never raises: a store that will not open, or any
    other failure, is noted as a problem and the add-on starts."""
    home = Path(home)
    if str(home) in _STARTED:
        return []
    _STARTED.add(str(home))
    try:
        store = BrainStore(home)
    except Exception as problem:  # the add-on starts whatever happens here
        note_problem(home, agent="joyfillia", operation="plugin_first_set", error=problem)
        return []
    try:
        return Shelf(store, home).install_first_set(first_set)
    except Exception as problem:
        note_problem(home, agent="joyfillia", operation="plugin_first_set", error=problem)
        return []
    finally:
        store.close()
"""(the data folder, the id) of first-set plugins already noted as broken while this program runs."""


# ── the shelf ────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Installed:
    manifest: Manifest
    maker: str
    """Where it came from, as shown: "Joyfillia", "Made in <Workspace>", or the link's host and owner.
    Never the plugin's own claim."""
    came_from: str
    source: str
    commit: str
    installed_at: str
    updated_at: str
    workspace_id: int | None = None
    new: dict = field(default_factory=lambda: {kind: [] for kind in _NOTHING})
    """Set by an update: the reach new since the version before."""
    removed: dict = field(default_factory=lambda: {kind: [] for kind in _NOTHING})

    def as_dict(self, choices: dict[str, str]) -> dict:
        plugin = self.manifest.as_dict()
        for action in plugin["actions"]:
            action["choice"] = choices.get(action["name"], "not_allowed")
        return {
            **plugin,
            "maker": self.maker,
            "came_from": self.came_from,
            "link": self.source if self.came_from == "link" else "",
            "commit": self.commit,
            "installed_at": self.installed_at,
            "updated_at": self.updated_at,
        }


def _link_maker(link: Any) -> str:
    """The host and owner of a link's address, as its maker: git.example.org/ana/timer."""
    try:
        parts = urlsplit(link.strip()) if isinstance(link, str) else None
    except ValueError:
        parts = None
    if not parts or parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise Refused("A plugin from a link needs the https address it came from.")
    return f"{parts.hostname}{parts.path.rstrip('/').removesuffix('.git')}"


class Shelf:
    """The installed plugins of this computer. `home` is the add-on's folder in the data folder."""

    def __init__(self, store: BrainStore, home: Path) -> None:
        self._store = store
        self._home = Path(home)
        self._plugins = self._home / PLUGINS

    # ── reading ──────────────────────────────────────────────────────────────

    def _workspace_names(self) -> dict[int, str]:
        return {workspace.id: workspace.name for workspace in self._store.workspaces()}

    def _source(
        self, came_from: str, folder: Path, link: str, store_item: str = "", maker: str = "", commit: str = "",
        sender: str = "",
    ) -> tuple[str, str, int | None]:
        """(the maker as kept, the source, the Workspace) of a plugin from `folder`. A Workspace's
        plugin is the Workspace's whose folder holds it; one in no Workspace's folder is refused. A store
        plugin's maker is the name the store's checked page gives, never the plugin's own claim."""
        if came_from == "first_set":
            return MAKER_JOYFILLIA, "first_set", None
        if came_from == "link":
            return _link_maker(link), link.strip(), None
        if came_from == "store":
            if not isinstance(store_item, str) or not _STORE_ITEM.fullmatch(store_item):
                raise Refused("A plugin from the store needs the store's id for it.")
            if not isinstance(commit, str) or not _FINGERPRINT.fullmatch(commit):
                raise Refused("A plugin from the store needs the fingerprint the store signed.")
            if (not isinstance(maker, str) or not maker.strip() or len(maker) > MOST_STORE_MAKER
                    or _CONTROL.search(maker)):
                raise Refused("A plugin from the store needs its maker's name, as the store gives it.")
            problem = maker_problem(maker)
            if problem:
                raise Refused(f"{MAKER_LETTERS if problem.startswith(MAKER_LETTERS) else MAKER_FORGED}, so this plugin is not installed.")
            return maker.strip(), f"store:{store_item}", None
        if came_from in ("sync", "shared"):
            if not isinstance(commit, str) or not _FINGERPRINT.fullmatch(commit):
                raise Refused("A plugin from your other computer, or shared with you, needs its package's fingerprint.")
            if came_from == "sync":
                return MAKER_SYNC, "sync", None
            sender = read_sender(sender)
            return sender, f"shared:{sender}", None
        if came_from != "workspace":
            raise Refused("Say where the plugin comes from: " + ", ".join(CAME_FROM) + ".")
        whole = Path(folder).resolve()
        holders = []
        for workspace in self._store.workspaces():
            if workspace.folder:
                base = Path(workspace.folder).resolve()
                if base in whole.parents:
                    holders.append((len(base.parts), workspace.id))
        if not holders:
            raise Refused("That plugin's folder is not in a Workspace's folder.")
        return "", str(whole), max(holders)[1]

    @staticmethod
    def _shown_maker(maker: str, came_from: str, workspace_id: int | None, names: dict[int, str]) -> str:
        if came_from != "workspace":
            return maker
        name = names.get(workspace_id) if workspace_id is not None else None
        return MADE_IN.format(workspace=name) if name else MADE_IN_GONE

    def _installed(self, row: tuple, names: dict[int, str]) -> Installed:
        _, _, maker, came_from, source, workspace_id, commit, kept, installed_at, updated_at = row
        data = json.loads(kept)
        manifest = Manifest(
            id=data["id"],
            name=data["name"],
            description=data["description"],
            version=data["version"],
            start=data["start"],
            kind=data["kind"],
            network=tuple(data["reach"]["network"]),
            account=data["reach"]["account"],
            files=tuple(data["reach"]["files"]),
            checkout=data["reach"]["checkout"],
            actions=tuple(Action(**action) for action in data["actions"]),
        )
        shown = self._shown_maker(maker, came_from, workspace_id, names)
        return Installed(manifest, shown, came_from, source, commit, installed_at, updated_at, workspace_id)

    _ROW = "id, version, maker, came_from, source, workspace_id, commit_id, manifest, installed_at, updated_at"

    def listed(self) -> list[Installed]:
        rows = self._store.read(f"SELECT {self._ROW} FROM plugins")
        names = self._workspace_names()
        return sorted((self._installed(row, names) for row in rows), key=lambda p: (p.manifest.name.lower(), p.manifest.id))

    def get(self, plugin_id: Any) -> Installed:
        rows = self._store.read(f"SELECT {self._ROW} FROM plugins WHERE id = ?", (checked_id(plugin_id),))
        if not rows:
            raise LookupError("There is no such plugin.")
        return self._installed(rows[0], self._workspace_names())

    def choices(self, plugin_id: Any) -> dict[str, str]:
        installed = self.get(plugin_id)
        kept = dict(self._store.read("SELECT action, choice FROM plugin_choices WHERE plugin_id = ?", (installed.manifest.id,)))
        return {action.name: kept.get(action.name, "not_allowed") for action in installed.manifest.actions}

    def verified_manifest(self, plugin_id: Any) -> Manifest:
        """The installed manifest as the shelf verified it at install: the version in use's `plugin.json`, held to the
        size and hash `files.json` recorded then, read with the shelf's own rule, and the same as the store's row.
        Refused when any two disagree: a row or a file changed after the Owner's yes (review 217, finding 1)."""
        installed = self.get(plugin_id)
        manifest = installed.manifest
        folder = self._plugins / manifest.id / manifest.version
        refused = Refused(
            f"The files of the plugin {_word('id', manifest.id)} are not as they were installed, so it is not used. "
            "Install it again."
        )
        try:
            listing = json.loads((folder / FILES_LIST).read_text(encoding="utf-8"))["files"]
            recorded = [one for one in listing if isinstance(one, dict) and one.get("path") == MANIFEST]
            data = (folder / MANIFEST).read_bytes()
            if _is_link(folder) or _is_link(folder / MANIFEST) or len(recorded) != 1:
                raise refused
            if recorded[0].get("size") != len(data) or recorded[0].get("sha256") != hashlib.sha256(data).hexdigest():
                raise refused
            verified = parse_manifest(json.loads(data.decode("utf-8")), [one.get("path") for one in listing])
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            raise refused from None
        if verified.as_dict() != manifest.as_dict():
            raise refused
        return verified

    def files_of(self, plugin_id: Any) -> Path:
        """The folder of the version in use."""
        installed = self.get(plugin_id)
        return self._plugins / installed.manifest.id / installed.manifest.version

    # ── the sheet ────────────────────────────────────────────────────────────

    def _may_take(self, manifest: Manifest, came_from: str, source: str, folder_name: str) -> Installed | None:
        """The plugin it updates, or None for a new one. Refused when the id is not its to take."""
        if came_from == "first_set":
            if manifest.id not in FIRST_SET or manifest.id != folder_name:
                raise Refused(f"{_word('id', manifest.id)} is not a plugin of Joyfillia's first set.")
        elif manifest.id in FIRST_SET:
            raise Refused(f"The name {_word('id', manifest.id)} is kept for Joyfillia's own plugin. Give the plugin another id.")
        try:
            before = self.get(manifest.id)
        except LookupError:
            return None
        if (before.came_from, before.source) != (came_from, source):
            raise Refused(
                f"A plugin named {_word('id', manifest.id)} is already installed from somewhere else. Give this one another id."
            )
        if version_key(manifest.version) <= version_key(before.manifest.version):
            raise Refused(
                f"{_word('id', manifest.id)} {_word('version', before.manifest.version)} is installed; an update needs a "
                f"higher version than {_word('version', before.manifest.version)}."
            )
        return before

    def _choices_after(self, manifest: Manifest, before: Installed | None, new: dict) -> dict[str, str]:
        """The choices after installing `manifest`. An update never makes an action more permissive than
        the Owner left it: an action that changed takes the stricter of its new starting choice and his
        choice before (the orchestrator's ruling on brief 048), and what was Allowed asks first again
        when the plugin now reaches more."""
        start = starting_choice(manifest)
        if before is None:
            return {action.name: start for action in manifest.actions}
        kept = self.choices(before.manifest.id)
        changed, _ = action_difference(before.manifest, manifest)
        reaches_more = bool(new["network"] or new["account"] or new["files"] or new["checkout"])  # review 206, F1
        after = {}
        for action in manifest.actions:
            choice = kept.get(action.name, start)
            if action.name in changed:
                choice = max(choice, start, key=CHOICES.index)  # CHOICES runs from loosest to strictest
            if choice == "allowed" and reaches_more:
                choice = "asks_first"
            after[action.name] = choice
        return after

    def _facts(self, checked: Checked, maker: str, came_from: str, commit: str, before: Installed | None) -> dict:
        new, removed = reach_difference(before.manifest, checked.manifest) if before else (dict(_NOTHING), dict(_NOTHING))
        changed, added = action_difference(before.manifest, checked.manifest) if before else ([], [])
        return {
            "plugin": checked.manifest.as_dict(),
            "maker": maker,
            "came_from": came_from,
            "commit": commit,
            "files": len(checked.files),
            "size": checked.size,
            "fingerprint": checked.fingerprint,
            "update_of": before.manifest.version if before else None,
            "new": new,
            "removed": removed,
            "changed_actions": changed,
            "new_actions": added,
            "choices": self._choices_after(checked.manifest, before, new),
        }

    # ── install ──────────────────────────────────────────────────────────────

    def _sweep_staged(self) -> None:
        """Before a copy is staged: throw away copies older than STAGED_FOR_S, and the oldest of the
        rest until there is room for one more within MOST_STAGED (brief 082: a disk filled by looks)."""
        staged = self._plugins / STAGED
        if not staged.is_dir():
            return
        waiting = []
        for old in staged.iterdir():
            try:
                made = old.stat().st_mtime
            except OSError:
                continue
            if time.time() - made > STAGED_FOR_S:
                _remove_tree(old)
            else:
                waiting.append((made, old))
        for _, old in sorted(waiting)[: max(0, len(waiting) - (MOST_STAGED - 1))]:
            _remove_tree(old)

    def stage(
        self, folder: Path, *, came_from: str, link: str = "", commit: str = "", store_item: str = "", maker: str = "",
        sender: str = "",
    ) -> dict:
        """Copy the plugin in `folder` to the shelf, where no Agent can write, check the copy, and give
        what the install sheet shows of it, with `staged`, the copy's token. The Owner's yes installs
        exactly that copy (`install_staged`), whatever happens to `folder` after (brief 050, F5)."""
        folder = Path(folder)
        maker, source, workspace_id = self._source(came_from, folder, link, store_item, maker, commit, sender)
        shown = self._shown_maker(maker, came_from, workspace_id, self._workspace_names())
        if not isinstance(commit, str) or len(commit) > 64 or _CONTROL.search(commit):
            raise Refused("The commit must be its id.")
        self._sweep_staged()
        token = uuid.uuid4().hex
        place = self._plugins / STAGED / token
        (place / "files").mkdir(parents=True)
        try:
            _copy_checked(_walk(folder), place / "files")
            checked = check_folder(place / "files")  # the copy is what counts, never the source
            before = self._may_take(checked.manifest, came_from, source, folder.name)
            kept = {
                "came_from": came_from,
                "source": source,
                "maker": maker,
                "workspace_id": workspace_id,
                "commit": commit,
                "folder_name": folder.name,
                "fingerprint": checked.fingerprint,
            }
            _write_json(place / "staged.json", kept)
        except BaseException:
            _remove_tree(place)
            raise
        return {**self._facts(checked, shown, came_from, commit, before), "staged": token}

    def install_staged(self, token: Any, *, seen: str | None = None) -> Installed:
        """Install the copy `stage` made, once. `seen`, when given, is the fingerprint the Owner was
        shown; another is refused. The staged copy is gone after, installed or not."""
        if not isinstance(token, str) or not _TOKEN.fullmatch(token):
            raise LookupError("That plugin was not looked at. Look at it again.")
        place = self._plugins / STAGED / token
        try:
            kept = json.loads((place / "staged.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise LookupError("That plugin was not looked at, or it was too long ago. Look at it again.") from None
        try:
            return self._install_copy(place / "files", kept, seen)
        finally:
            _remove_tree(place)

    def install(
        self, folder: Path, *, came_from: str, link: str = "", commit: str = "", seen: str | None = None
    ) -> Installed:
        """Stage and install in one step: for the first set, which has no sheet, and for tests."""
        staged = self.stage(folder, came_from=came_from, link=link, commit=commit)
        return self.install_staged(staged["staged"], seen=seen)

    def _install_copy(self, files: Path, kept: dict, seen: str | None) -> Installed:
        checked = check_folder(files)
        if checked.fingerprint != kept["fingerprint"] or (seen is not None and seen != checked.fingerprint):
            raise Refused("The plugin changed since you looked at it. Look at it again before installing.")
        manifest = checked.manifest
        came_from, source, maker, commit = kept["came_from"], kept["source"], kept["maker"], kept["commit"]
        workspace_id = kept["workspace_id"]
        place = self._plugins / manifest.id
        if _is_link(place):
            raise Refused("The shelf's folder for this plugin is a link; it is not used.")
        # What the box may serve: these paths, these sizes, these bytes, and nothing else (brief 050, F4).
        listing = []
        for shown in checked.files:
            data = files.joinpath(*shown.split("/")).read_bytes()
            listing.append({"path": shown, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        _write_json(files / FILES_LIST, {"files": listing})

        def work(db: sqlite3.Connection) -> Installed:
            before = self._may_take(manifest, came_from, source, kept["folder_name"])
            new, removed = reach_difference(before.manifest, manifest) if before else (dict(_NOTHING), dict(_NOTHING))
            choices = self._choices_after(manifest, before, new)
            if before is None:
                self._drop_data_not_its_own(db, manifest.id, came_from, source)
            now = utc_now()
            as_kept = json.dumps(manifest.as_dict())
            if before:
                db.execute(
                    "UPDATE plugins SET version = ?, maker = ?, workspace_id = ?, commit_id = ?, manifest = ?, updated_at = ?"
                    " WHERE id = ?",
                    (manifest.version, maker, workspace_id, commit, as_kept, now, manifest.id),
                )
            else:
                db.execute(
                    f"INSERT INTO plugins ({self._ROW}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (manifest.id, manifest.version, maker, came_from, source, workspace_id, commit, as_kept, now, now),
                )
            db.execute("DELETE FROM plugin_choices WHERE plugin_id = ?", (manifest.id,))
            db.executemany(
                "INSERT INTO plugin_choices (plugin_id, action, choice) VALUES (?, ?, ?)",
                [(manifest.id, action, choice) for action, choice in choices.items()],
            )
            db.execute(
                "INSERT INTO plugin_installs (plugin_id, version, what, came_from, source, commit_id, at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (manifest.id, manifest.version, "update" if before else "install", came_from, source, commit, now),
            )
            # The files last, inside the transaction: if they cannot be put in place, nothing is recorded.
            place.mkdir(parents=True, exist_ok=True)
            target = place / manifest.version
            if target.exists() and not _remove_tree(target):
                raise Refused("The shelf could not make room for this version. Close the plugin and try again.")
            os.replace(files, target)
            _write_json(place / CURRENT, {"version": manifest.version})
            return Installed(
                manifest,
                self._shown_maker(maker, came_from, workspace_id, self._workspace_names()),
                came_from,
                source,
                commit,
                before.installed_at if before else now,
                now,
                workspace_id,
                new,
                removed,
            )

        installed = self._store.write(work)
        for other in place.iterdir():
            if other.is_dir() and other.name != installed.manifest.version:
                _remove_tree(other)  # an earlier version still held open goes at the next install
        return installed

    @staticmethod
    def _drop_data_not_its_own(db: sqlite3.Connection, plugin_id: str, came_from: str, source: str) -> None:
        """Data kept under this id is the new plugin's only when it comes from the same source as the
        plugin last removed with its data kept; any other plugin of that id starts empty (brief 082)."""
        last = db.execute(
            "SELECT came_from, source FROM plugin_installs WHERE plugin_id = ? AND what = 'remove'"
            " ORDER BY id DESC LIMIT 1",
            (plugin_id,),
        ).fetchone()
        if last != (came_from, source):
            db.execute("DELETE FROM plugin_data WHERE plugin_id = ?", (plugin_id,))

    def _update_first_set(self, plugin_id: str, folder: Path) -> bool:
        """Update a first-set plugin installed now to the higher version in `folder` (brief 195). Never one the Owner
        removed: it is not installed, so it never comes back. Never one that reaches more, or is of another kind:
        there is no install sheet at a start, and an update never widens what a plugin reaches without one (review
        206, F1). The reach read is the reach of the one copy that is installed (review 210, R4).

        Only a refusal of the add-on's own files (they reach more, change kind, or do not pass the shelf's check:
        the same bytes give the same answer) is remembered, so the same manifest is not tried at every start (F4).
        Any other failure, a busy disk or a locked store, is noted once in this process and tried again at the
        next start (review 206, R1)."""
        try:
            installed = self.get(plugin_id)
        except LookupError:
            return False
        if installed.came_from != "first_set":
            return False
        try:
            mark = hashlib.sha256((folder / MANIFEST).read_bytes()).hexdigest()
        except OSError:
            return False
        refused = self._first_set_refused()
        if refused.get(plugin_id) == mark:
            return False
        token = None
        try:
            version = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))["version"]
            if version_key(version) <= version_key(installed.manifest.version):
                return False
            staged = self.stage(folder, came_from="first_set")
            token = staged["staged"]
            if any(staged["new"].values()) or staged["plugin"]["kind"] != installed.manifest.kind:
                raise Refused(
                    f"{_word('id', plugin_id)} {_word('version', staged['plugin']['version'])} of Joyfillia's first set reaches"
                    " more than the version installed, or is of another kind. It is not installed without the install sheet."
                )
        except (Refused, ValueError, KeyError) as problem:  # the add-on's own files are what is wrong
            if token:
                _remove_tree(self._plugins / STAGED / token)
            _write_json(self._plugins / FIRST_SET_REFUSED, {**refused, plugin_id: mark})
            self._note_first_set_once(plugin_id, problem)
            return False
        except Exception as problem:  # one plugin that fails never stops the others
            self._note_first_set_once(plugin_id, problem)
            return False
        try:
            self.install_staged(token)
        except Exception as problem:  # not the files' fault: the next start tries again
            self._note_first_set_once(plugin_id, problem)
            return False
        return True

    def _note_first_set_once(self, plugin_id: str, problem: Exception) -> None:
        """The list asks at every start and often; a problem of one plugin is said once in a process."""
        noted = (str(self._home), plugin_id)
        if noted not in _FIRST_SET_NOTED:
            _FIRST_SET_NOTED.add(noted)
            note_problem(self._home, agent="joyfillia", operation="plugin_first_set", error=problem)

    def _first_set_refused(self) -> dict[str, str]:
        """The first-set updates refused: each plugin's id and the fingerprint of the manifest refused."""
        try:
            kept = json.loads((self._plugins / FIRST_SET_REFUSED).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return {key: value for key, value in kept.items() if isinstance(key, str) and isinstance(value, str)} if isinstance(kept, dict) else {}

    def _first_set_installed(self, plugin_id: str) -> bool:
        return bool(
            self._store.read(
                "SELECT 1 FROM plugin_installs WHERE came_from = 'first_set' AND plugin_id = ? LIMIT 1", (plugin_id,)
            )
        )

    def install_first_set(self, first_set: Path) -> list[str]:
        """Install the first set from `first_set/<id>/`: each plugin once, never again after the Owner
        removed it, and updated when the add-on brings a higher version of one still installed (brief 195:
        a plugin shipped broken is mended by the next add-on). A missing or empty folder installs nothing
        and says nothing; a plugin of it that does not pass the shelf is skipped and noted as a problem."""
        first_set = Path(first_set)
        if not first_set.is_dir():
            return []
        had = {row[0] for row in self._store.read("SELECT DISTINCT plugin_id FROM plugin_installs WHERE came_from = 'first_set'")}
        done = []
        for plugin_id in FIRST_SET:
            folder = first_set / plugin_id
            if not (folder / MANIFEST).is_file():
                continue
            if plugin_id in had:
                if self._update_first_set(plugin_id, folder):
                    done.append(plugin_id)
                continue
            try:
                self.install(folder, came_from="first_set")
                done.append(plugin_id)
            except Exception as problem:  # one plugin that fails never stops the others (brief 172)
                if self._first_set_installed(plugin_id):
                    continue  # another start installed it a moment before this one: nothing went wrong (review 176)
                self._note_first_set_once(plugin_id, problem)
        return done

    # ── the Owner's choices ──────────────────────────────────────────────────

    def set_choice(self, plugin_id: Any, action: Any, choice: Any) -> dict[str, str]:
        if choice not in CHOICES:
            raise Refused("The choice must be one of " + ", ".join(CHOICES) + ".")
        installed = self.get(plugin_id)
        if not any(a.name == action for a in installed.manifest.actions):
            raise LookupError(f"{_word('id', installed.manifest.id)} has no action {_word('action', action)}.")
        self._store.write(
            lambda db: db.execute(
                "INSERT INTO plugin_choices (plugin_id, action, choice) VALUES (?, ?, ?)"
                " ON CONFLICT (plugin_id, action) DO UPDATE SET choice = excluded.choice",
                (installed.manifest.id, action, choice),
            )
        )
        return self.choices(installed.manifest.id)

    # ── remove ───────────────────────────────────────────────────────────────

    def remove(self, plugin_id: Any, *, keep_data: bool = True) -> None:
        """Remove a plugin and its files; its data too only when asked. The box stops serving it the
        moment `current.json` is gone, which is done inside the transaction."""
        installed = self.get(plugin_id)
        plugin = installed.manifest.id
        place = self._plugins / plugin

        def work(db: sqlite3.Connection) -> None:
            db.execute("DELETE FROM plugins WHERE id = ?", (plugin,))
            db.execute("DELETE FROM plugin_choices WHERE plugin_id = ?", (plugin,))
            if not keep_data:
                db.execute("DELETE FROM plugin_data WHERE plugin_id = ?", (plugin,))
            db.execute(
                "INSERT INTO plugin_installs (plugin_id, version, what, came_from, source, commit_id, at)"
                " VALUES (?, ?, 'remove', ?, ?, ?, ?)",
                (plugin, installed.manifest.version, installed.came_from, installed.source, installed.commit, utc_now()),
            )
            try:
                (place / CURRENT).unlink(missing_ok=True)
            except OSError:
                raise Refused(f"{_word('id', plugin)} could not be removed. Stop it and try again.") from None

        self._store.write(work)
        _remove_tree(place)

    # ── copy ─────────────────────────────────────────────────────────────────

    def copy(self, plugin_id: Any, workspace_folder: Path) -> Path:
        """Copy an installed plugin into the Workspace's folder at `plugins/<id>-copy/`, with a new id,
        to be changed and installed as a plugin of its own. The original is not touched."""
        installed = self.get(plugin_id)
        workspace = Path(workspace_folder)
        if not workspace.is_absolute() or not workspace.is_dir() or _is_link(workspace):
            raise Refused("This Workspace has no folder to copy into.")
        workspace = workspace.resolve()
        base = workspace / COPIES
        if base.exists() and (_is_link(base) or not base.is_dir()):
            raise Refused("The Workspace's plugins folder is a link or a file; the copy is not made there.")
        base.mkdir(exist_ok=True)
        if _is_link(base) or base.resolve().parent != workspace:
            raise Refused("The Workspace's plugins folder leads outside it; the copy is not made there.")
        taken = {p.manifest.id for p in self.listed()}
        for n in range(1, 100):
            suffix = "-copy" if n == 1 else f"-copy-{n}"
            new_id = installed.manifest.id[: 40 - len(suffix)].rstrip("-") + suffix
            target = base / new_id
            if new_id not in taken and new_id not in FIRST_SET and not target.exists():
                break
        else:
            raise Refused("There are too many copies of this plugin in the Workspace's folder.")
        # Review 192, finding 4: the add-on runs above the Agent's level, so nothing is written through the Workspace's
        # folder but one move. The copy is made and changed in the shelf's own folder, where no Agent swaps anything,
        # moved in, and then looked at: not the very folder it made, at the place it meant, and it is taken out.
        made = self._plugins / f".{uuid.uuid4().hex}"  # a dot: never an id, never served
        try:
            shutil.copytree(
                self._plugins / installed.manifest.id / installed.manifest.version,
                made,
                ignore=lambda here, names: [FILES_LIST] if FILES_LIST in names and Path(here).name == installed.manifest.version else [],
            )
            data = json.loads((made / MANIFEST).read_text(encoding="utf-8"))
            name = installed.manifest.name
            data["id"] = new_id
            data["name"] = name if len(name) + 7 > MOST_NAME else f"{name} (copy)"
            (made / MANIFEST).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            _move_in(made, target, workspace / COPIES / new_id, self._home)
        finally:
            _remove_tree(made)
        return target

    # ── stage 6, phase 7: a plugin from a link (brief 137) ───────────────────
    # `plugin_link.py` owns the address and the fetch; the shelf gives it a place no Agent can write,
    # takes the fetched folder from there only, stages it as any install, and clears the place.

    def fetch_place(self) -> Path:
        """A new, empty folder of the shelf's for one fetch. Places left from a fetch older than
        STAGED_FOR_S are thrown away first."""
        base = self._plugins / FETCHING
        if base.is_dir() and not _is_link(base):
            for old in base.iterdir():
                try:
                    if time.time() - old.lstat().st_mtime > STAGED_FOR_S:
                        _remove_fetched(old)
                except OSError:
                    continue
        place = base / uuid.uuid4().hex
        place.mkdir(parents=True)
        if _is_link(base) or place.resolve().parent != base.resolve():
            _remove_tree(place)
            raise Refused("The shelf's place for fetching is a link; nothing is fetched there.")
        return place

    def drop_fetch_place(self, place: Path) -> None:
        """Clear a place `fetch_place` made, git's read-only object files included. Anything else is
        left alone."""
        place = Path(place)
        if place.parent == self._plugins / FETCHING and _TOKEN.fullmatch(place.name):
            _remove_fetched(place)

    def stage_link(self, files: Path, *, link: str, commit: str) -> dict:
        """Take a link's fetched folder (`<fetch place>/files`) and stage it as any install: what the
        install sheet shows, with `staged`. The yes installs that copy; nothing is fetched again. The
        fetch place is cleared, staged or refused. `link` is the source `plugin_link.link_source` wrote,
        `commit` the fetched commit's id."""
        files = Path(files)
        place = files.parent
        try:
            if files.name != "files" or place.parent != self._plugins / FETCHING or not _TOKEN.fullmatch(place.name):
                raise Refused("The shelf takes a fetched plugin only from its own place for fetching.")
            if not isinstance(commit, str) or not _COMMIT.fullmatch(commit):
                raise Refused("A plugin from a link needs the id of the commit it was fetched at.")
            return self.stage(files, came_from="link", link=link, commit=commit)
        finally:
            self.drop_fetch_place(place)


    # ── stage 6, phase 6: drafts and the installs Agents asked for (brief 136) ──

    def write_draft(self, folder: Path, plugin_id: str, workspace_id: Any) -> Checked:
        """The folder copied to `.drafts/<workspace>/<id>/`, checked there (the copy counts, never the source), with
        its `files.json`: what that Workspace's draft box serves, and no other Workspace's. The Workspace's number is
        checked as the door checks it. The draft before it goes; nothing is left half made."""
        from .plugin_door import _workspace_id

        plugin_id = checked_id(plugin_id)
        workspace = _workspace_id(workspace_id)
        if isinstance(workspace_id, str) and str(workspace) != workspace_id:
            raise Refused("The Workspace the plugin was opened for is not a Workspace's number.")
        drafts = self._plugins / DRAFTS / str(workspace)
        drafts.mkdir(parents=True, exist_ok=True)
        if _is_link(drafts) or _is_link(drafts.parent) or _is_link(self._plugins):
            raise Refused("The shelf's drafts folder is a link; it is not used.")
        fresh = drafts / f".{uuid.uuid4().hex}"  # a dot: never an id, never served
        fresh.mkdir()
        try:
            checked = _copy_and_check(Path(folder), fresh)
            if checked.manifest.id != plugin_id:
                raise Refused(f"plugin.json's id is not {_word('id', plugin_id)}, the folder's name. " + FOLDER_IS_ITS_ID)
            _write_json(fresh / FILES_LIST, _files_listing(fresh, checked))
            target = drafts / plugin_id
            if (target.exists() or _is_link(target)) and not _remove_tree(target):
                raise Refused("The draft box of this plugin is still open and holds its files. Try again in a moment.")
            os.replace(fresh, target)
        except BaseException:
            _remove_tree(fresh)
            raise
        self.tidy_drafts(keep=target)
        return checked

    def remove_draft(self, plugin_id: Any, workspace_id: Any) -> None:
        """A draft's box closed: its folder goes (send back 1 of brief 136)."""
        from .plugin_door import _workspace_id

        plugin, workspace = checked_id(plugin_id), _workspace_id(workspace_id)
        _remove_tree(self._plugins / DRAFTS / str(workspace) / plugin)

    def tidy_drafts(self, *, at_start: bool = False, keep: Path | None = None) -> None:
        """Drafts do not pile up: one older than DRAFT_FOR_S goes (its box lasts 10 minutes at most), at the add-on's
        start every one older than DRAFT_GRACE_S, a half-made copy older than that, and then the oldest until at most
        MOST_DRAFTS and MOST_DRAFT_BYTES stay. `keep`, the draft just made, stays. Never follows a link."""
        drafts = self._plugins / DRAFTS
        if not drafts.is_dir() or _is_link(drafts):
            return
        now = time.time()
        found = []
        for per_workspace in drafts.iterdir():
            if _is_link(per_workspace) or not per_workspace.is_dir():
                _remove_tree(per_workspace)
                continue
            for draft in per_workspace.iterdir():
                try:
                    age = now - draft.lstat().st_mtime
                except OSError:
                    continue
                young = age < DRAFT_GRACE_S
                if draft == keep:
                    continue
                if _is_link(draft) or (draft.name.startswith(".") and not young) or age > DRAFT_FOR_S or (at_start and not young):
                    _remove_tree(draft)
                elif not draft.name.startswith("."):
                    found.append((now - age, draft))
            if not any(per_workspace.iterdir()):
                _remove_tree(per_workspace)
        sizes = {draft: _tree_size(draft) for _, draft in found}
        total = sum(sizes.values()) + (_tree_size(keep) if keep is not None else 0)
        count = len(found) + (1 if keep is not None else 0)
        for _, draft in sorted(found):  # the oldest first
            if count <= MOST_DRAFTS and total <= MOST_DRAFT_BYTES:
                break
            if _remove_tree(draft):
                count -= 1
                total -= sizes[draft]


    def mark_asked(self, token: Any, request: int | None) -> None:
        """An Agent asked to install the staged copy `token`, on the Approval request `request`."""
        if not isinstance(token, str) or not _TOKEN.fullmatch(token):
            raise LookupError("No such staged copy.")
        if request is not None and (isinstance(request, bool) or not isinstance(request, int)):
            raise Refused("The request is its number.")
        place = self._plugins / STAGED / token
        if not (place / "staged.json").is_file():
            raise LookupError("No such staged copy.")
        _write_json(place / ASKED, {"request": request})


    def asked(self) -> list[dict]:
        """The staged copies Agents asked to install and not yet installed or thrown away, newest first: what the
        install sheet shows of each (read again from the copy), its token and the request's number."""
        staged = self._plugins / STAGED
        if not staged.is_dir():
            return []
        found = []
        names = self._workspace_names()
        for place in staged.iterdir():
            try:
                if not _TOKEN.fullmatch(place.name) or _is_link(place) or time.time() - place.stat().st_mtime > STAGED_FOR_S:
                    continue
                asked = json.loads((place / ASKED).read_text(encoding="utf-8"))
                kept = json.loads((place / "staged.json").read_text(encoding="utf-8"))
                checked = check_folder(place / "files")
                if checked.fingerprint != kept["fingerprint"]:
                    continue
                try:
                    before = self.get(checked.manifest.id)
                except LookupError:
                    before = None
                shown = self._shown_maker(kept["maker"], kept["came_from"], kept["workspace_id"], names)
                facts = self._facts(checked, shown, kept["came_from"], kept["commit"], before)
                request = asked.get("request")
                found.append((place.stat().st_mtime, {**facts, "staged": place.name, "request": request if isinstance(request, int) else None}))
            except (OSError, ValueError, KeyError, TypeError, Refused):
                continue  # what cannot be read whole is not shown
        return [facts for _, facts in sorted(found, key=lambda item: item[0], reverse=True)]


    def drop_staged(self, token: Any) -> None:
        if isinstance(token, str) and _TOKEN.fullmatch(token):
            _remove_tree(self._plugins / STAGED / token)


def _remove_fetched(place: Path) -> None:
    """Remove a fetch place of the shelf's, never following a link. git marks its object files read-only,
    which Windows will not remove: the mark is taken off a file that refuses, and it is tried again."""

    def writable_and_again(remove, path, _problem) -> None:
        try:
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
            remove(path)
        except OSError:
            pass

    if _is_link(place):
        _remove_tree(place)
    elif place.is_dir():
        shutil.rmtree(place, onexc=writable_and_again)


_COMMIT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
"""A commit's id, as git writes it (SHA-1 or SHA-256)."""


# ── stage 6, phase 6: an Agent builds a plugin (brief 136) ──────────────────
# The Agent's three tools: `plugin_start` writes a starting point into its Workspace's folder, `plugin_check` checks a
# folder there and runs it in a draft box, `plugin_install` asks the Owner, whose Install on the sheet is the only yes
# that installs. What an Agent wrote is someone else's code: a folder is taken only from inside a Workspace's folder
# the Agent is a Member of, named by the plugin's id; whatever the plugin wrote (its file names in a refusal, its
# answers and errors) reaches the Agent only through `plugin_door.frame`. The door is imported inside the functions:
# it imports this file.
#
# The interface for the phases after this one:
# - `start(store, home, args, agent=…)`, `check(store, home, args, agent=…)`, `install_asked(store, home, args,
#   agent=…)`: the bodies of the three tools, each answering a string for the Agent; `TOOL_SCHEMAS`;
# - `ask_install(store, home, args, agent=…, unwatched=…)` -> `InstallAsk`, and `install_card`: what the guard calls
#   for `plugin_install`; `Shelf.mark_asked(token, request)` and `Shelf.asked()`, the staged installs Agents asked for,
#   which `GET /plugins/asked` gives the screen to open the install sheet from;
# - `Shelf.write_draft(folder, plugin_id, workspace_id)`: the folder copied to `.drafts/<workspace>/<id>/` with its
#   `files.json`, as the box serves a draft to that Workspace's draft box only.

STARTS = Path(__file__).resolve().parent / "plugin_starts"
"""The four starting points, one folder per kind, each a plugin of the contract as it is."""
VAULT_BUILT = True
"""Stage 5's Vault. Until it existed, `plugin_start` refused the account kind (design, choice 16); since stage 6's
phase 8b the box adds its key to the account plugin's requests (brief 215)."""
START_TOOL, CHECK_TOOL, INSTALL_TOOL = "plugin_start", "plugin_check", "plugin_install"
ASKED = "asked.json"
"""Beside a staged copy an Agent asked to install: the facts the sheet shows and the Approval request's number."""
STARTED_PATH = COPIES + "/{id}"
MOST_DRAFTS = 10
"""At most this many drafts stay on the shelf at once, every Workspace together; the oldest go first."""
MOST_DRAFT_BYTES = 50 * 1024 * 1024
"""At most this many bytes of drafts stay at once; each draft is also at most MOST_BYTES."""
DRAFT_FOR_S = 600
"""A draft older than this goes: its box lasts 10 minutes at most."""
DRAFT_GRACE_S = 120
"""At the add-on's start every draft older than this goes; a younger one may be another process's check."""
_FD_WALK = hasattr(os, "O_NOFOLLOW") and os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd and os.scandir in os.supports_fd
_DIR_FLAGS = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
_FILE_FLAGS = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)

NO_VAULT = (
    "The own account starting point comes with the Vault, which is not built yet. Use service for a plugin that "
    "talks to one service without an account of the Owner's."
)
NO_WORKSPACE_TO_BUILD_IN = "A plugin is built in a Workspace's folder, and you are a Member of none. Nothing was written."
NO_FOLDER = "That Workspace has no folder to build a plugin in."
FOLDER_IS_ITS_ID = (
    "Name the plugin's folder by its id, as plugin_start does: plugins/<id>. The id is 3 to 40 lowercase letters, "
    "digits and dashes."
)
NOBODY_SEES_THE_SHEET = (
    "JoyBot: installing a plugin waits for the Owner's Install on the install sheet, and {where}. Nothing was "
    "installed. Do not try another way. Say that the plugin is ready, so the Owner can install it from its folder."
)
_WHERE_NOBODY = {
    "in_task": "nobody watches a Task to look at it",
    "unattended": "nobody is watching this run to look at it",
    "approvals_off": "approvals are switched off, so the Owner would not be asked",
}
NOBODY_WATCHES_THE_CHECK = (
    "JoyBot: plugin_check runs the plugin's page, so it runs only where the Owner watches, and {where}. Nothing was "
    "run. Do not try another way. Say that you built the plugin and that checking it needs the Owner watching."
)

CONTRACT = """A plugin is a folder of plain web files, with no build step. plugin_start gives you a starting point's files as text: write each with your file tools at plugins/<id>/<path>, then change them there; keep the plugin inside this Workspace's folder.
- plugin.json is the manifest. id: 3 to 40 lowercase letters, digits and dashes, the same as the folder's name. name: at most 40 characters. description: one sentence, at most 200. version: three numbers, raised on every update. start: the first page, index.html if absent. kind: simple, service, account or paid.
- reach says what it may touch, and the box allows nothing more: network, at most 3 whole host names over https (none for simple); account (account only), its one host, which network then names alone, and the Vault's name of the key: the box adds that key, as "Authorization: Bearer", to the page's own fetches to that host, so the page never sees it and never asks anyone for a key; files, pick and save, each the Owner's own press; checkout, the maker's https checkout (paid only).
- actions are what an Agent may ask of it: name (lowercase letters, digits, _), says (the sentence the Owner reads), input and output (at most 12 named fields, each text with a longest length up to 4000, number, yes_no, one_of a list, or a list of these up to 100), changes (true when it changes its own data).
- Files allowed: plugin.json, .html, .js, .css, .png, .svg, .webp, .woff2; at most 200 files and 10 MB; no links, no folder named kit.
- The page loads Joyfillia's kit with <script src="/kit/joyfillia.js"></script>: joyfillia.data.get/set/list/remove keep its data in this Workspace; joyfillia.actions.on(name, handler) answers an action with an object of its output fields; a thrown error is the action's error.
- It cannot open windows, other pages, the clipboard or files beyond what the Owner picks; it reaches only its own hosts. Show text with textContent, never as markup.
- First show the Owner a drawing: the first page with no data and no reach. Then plugin_check with an example input for every action, until it passes. Then plugin_install: the Owner says yes on the install sheet."""

_START_FIELDS = frozenset({"id", "kind", "name", "workspace"})
_CHECK_FIELDS = frozenset({"path", "examples", "workspace"})
_INSTALL_FIELDS = frozenset({"path", "workspace"})
_WORKSPACE_FIELD = {
    "type": "string",
    "description": "The Workspace's name. Leave it out for the first Workspace you are a Member of.",
}
TOOL_SCHEMAS = [
    {
        "name": START_TOOL,
        "description": (
            "Start a plugin for the Owner: write a starting point into the Workspace's folder at plugins/<id>/ and get "
            "the contract a plugin keeps, in plain words. Kinds: simple (reaches nothing), service (talks to one "
            "host), account (talks to one host with the Owner's own account: the box adds the key the Vault keeps, and "
            "the plugin never sees or asks for it), paid (sold through the maker's own checkout)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "The plugin's id: 3 to 40 lowercase letters, digits and dashes."},
                "kind": {"type": "string", "enum": list(KINDS)},
                "name": {"type": "string", "description": "The name on its tab, at most 40 characters."},
                "workspace": _WORKSPACE_FIELD,
            },
            "required": ["id", "kind"],
        },
    },
    {
        "name": CHECK_TOOL,
        "description": (
            "Check a plugin's folder with the shelf's rules and run it in a draft box with no reach and throwaway "
            "data: each action once, with your example input. Returns every refusal and every error, as the "
            "plugin's data."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "The plugin's folder, from the Workspace's folder: plugins/<id>."},
                "examples": {
                    "type": "object",
                    "description": "An example input for every action, by the action's name.",
                },
                "workspace": _WORKSPACE_FIELD,
            },
            "required": ["path", "examples"],
        },
    },
    {
        "name": INSTALL_TOOL,
        "description": (
            "Ask the Owner to install a plugin from its folder. He is shown the install sheet; only his Install "
            "there installs it."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "The plugin's folder, from the Workspace's folder: plugins/<id>."},
                "workspace": _WORKSPACE_FIELD,
            },
            "required": ["path"],
        },
    },
]


def _answer(plugin_id: str | None, **answer: Any) -> str:
    """The one way the three tools answer the Agent. Before any plugin's folder is read, `plugin_id` is None and the
    answer holds only Joyfillia's and the Agent's own words, as JSON. Once the folder (or the shelf's record of it) is
    read, everything, a refusal too, goes through `plugin_door.frame`: a word from `plugin.json` or a file's name is
    never loose."""
    if plugin_id is None:
        return json.dumps(answer, ensure_ascii=False)
    from .plugin_door import frame

    return frame(plugin_id, answer)


def _refused_words(plugin_id: str | None, words: str) -> str:
    """A refusal for the guard's answer: framed once the plugin's folder may have been read."""
    return words if plugin_id is None else _answer(plugin_id, ok=False, error=words)


def _args(args: Any, fields: frozenset[str], needed: Iterable[str]) -> dict:
    if not isinstance(args, dict) or not set(needed) <= set(args) or not set(args) <= fields:
        raise Refused(f"Give exactly {_word('key', sorted(needed))}" + (" and may name the workspace." if "workspace" in fields else "."))
    return args


def _workspace_of(store: BrainStore, agent: Any, named: Any) -> Any:
    """The Workspace the Agent builds in, as `plugin_use` chooses it, with a folder. Refused in words otherwise."""
    from .access import target_for

    if not isinstance(agent, str) or not agent:
        raise Refused(NO_WORKSPACE_TO_BUILD_IN)
    if named is not None and not isinstance(named, str):
        raise Refused("The Workspace is named by its name.")
    workspaces = store.workspaces()
    try:
        layer, workspace_id = target_for(agent, workspaces, named)
    except PermissionError as refused:
        raise Refused(str(refused)) from None
    if layer != "workspace" or workspace_id is None:
        raise Refused(NO_WORKSPACE_TO_BUILD_IN)
    workspace = next(w for w in workspaces if w.id == workspace_id)
    folder = Path(workspace.folder) if workspace.folder else None
    if folder is None or not folder.is_absolute() or not folder.is_dir() or _is_link(folder):
        raise Refused(NO_FOLDER)
    return workspace


def _plugin_folder(store: BrainStore, agent: Any, args: dict) -> tuple[Any, Path, str]:
    """(the Workspace, the plugin's folder inside its folder, the plugin's id as the folder names it)."""
    workspace = _workspace_of(store, agent, args.get("workspace"))
    folder = folder_in(workspace.folder, args.get("path"))
    if not _ID.fullmatch(folder.name):
        raise Refused(FOLDER_IS_ITS_ID)
    try:
        return workspace, folder, checked_id(folder.name)
    except Refused:
        raise Refused(FOLDER_IS_ITS_ID) from None


def _files_listing(files: Path, checked: Checked) -> dict:
    listing = []
    for shown in checked.files:
        data = files.joinpath(*shown.split("/")).read_bytes()
        listing.append({"path": shown, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return {"files": listing}


def _starting_files(kind: str, plugin_id: str, name: str) -> list[dict]:
    """The starting point's files as text, `plugin.json` with the id and name given; checked against the shelf's
    rules before they are handed out. Joyfillia's own files, read from the add-on's folder."""
    walked = _walk(STARTS / kind)
    files = []
    for shown, whole, _ in walked:
        text = whole.read_text(encoding="utf-8")
        if shown == MANIFEST:
            data = json.loads(text)
            data["id"], data["name"] = plugin_id, name
            text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
            parse_manifest(data, [found for found, _, _ in walked])
        files.append({"path": shown, "content": text})
    return files


def start(store: BrainStore, home: Path, args: Any, *, agent: str) -> str:
    """`plugin_start`: the contract in plain words and one starting point's files as text (each its path and whole
    content), for the Agent to write at `plugins/<id>/` with its own file tools, at its own level and under the guard.
    The add-on writes nothing into a Workspace's folder on an Agent's word (the orchestrator's ruling on brief 142). It
    only reads: refused when the Agent is in no such Workspace, or `plugins/<id>` is a link, a file or holds anything."""
    try:
        args = _args(args, _START_FIELDS, ("id", "kind"))
        plugin_id = checked_id(args["id"])
        if plugin_id in FIRST_SET:
            raise Refused(f"The name {_word('id', plugin_id)} is kept for Joyfillia's own plugin. Give the plugin another id.")
        kind = args["kind"]
        if kind not in KINDS:
            raise Refused("The kind must be one of " + ", ".join(KINDS) + ".")
        if kind == "account" and not VAULT_BUILT:
            raise Refused(NO_VAULT)
        name = _text(args, "name", MOST_NAME, needed=False) or plugin_id.replace("-", " ").capitalize()[:MOST_NAME]
        workspace = Path(_workspace_of(store, agent, args.get("workspace")).folder)
        for place in (workspace / COPIES, workspace / COPIES / plugin_id):
            try:
                about = os.lstat(place)
            except FileNotFoundError:
                break
            if stat.S_ISLNK(about.st_mode) or _is_link(place) or not stat.S_ISDIR(about.st_mode):
                raise Refused(f"{_word('file', place.relative_to(workspace).as_posix())} is a link or a file. Give the plugin another id.")
        else:
            with os.scandir(workspace / COPIES / plugin_id) as inside:
                if next(inside, None) is not None:
                    raise Refused(
                        f"{_word('file', STARTED_PATH.format(id=plugin_id))} already holds something. Change that plugin, "
                        "or give this one another id."
                    )
        files = _starting_files(kind, plugin_id, name)
    except Refused as refused:
        return _answer(None, ok=False, error=str(refused))
    except OSError:
        return _answer(None, ok=False, error="Joyfillia could not read the Workspace's folder. Nothing was given.")
    return _answer(
        None, ok=True, path=STARTED_PATH.format(id=plugin_id), kind=kind, contract=CONTRACT, files=files,
        says=f"Write each file at {_word('file', STARTED_PATH.format(id=plugin_id))}/<path> with your file tools, as it is.",
    )


def check(
    store: BrainStore, home: Path, args: Any, *, agent: str, door: Any = None, timeout: float | None = None
) -> str:
    """`plugin_check`: the folder checked with the shelf's rules, copied to `.drafts/<id>/`, opened in a draft box
    (its own partition family, its own throwaway data, no reach) by putting each declared action on the door's list
    with the draft's stamp and the Agent's example input, and every refusal, answer and error handed back inside the
    plugin's frame. It passes only when every action answered with its output."""
    from . import plugin_door

    try:
        args = _args(args, _CHECK_FIELDS, ("path", "examples"))
        workspace, folder, plugin_id = _plugin_folder(store, agent, args)
        examples = args["examples"]
        if not isinstance(examples, dict):
            raise Refused("examples holds an example input for every action, by the action's name.")
    except Refused as refused:
        return _answer(None, ok=False, error=str(refused))
    door = door or plugin_door.Door(store, home)
    report: dict[str, Any] = {"passed": False, "refusals": [], "actions": []}
    try:
        if door.paused():
            raise Refused(plugin_door.PAUSED)
        checked = Shelf(store, home).write_draft(folder, plugin_id, workspace.id)
        manifest = checked.manifest
        door.drop_draft(plugin_id, workspace.id)  # what a crash left of an earlier draft box (brief 112's note)
        stamp = plugin_door.Stamp(plugin_id, workspace.id, True)
        names = {action.name for action in manifest.actions}
        report["refusals"] += [
            f"An example names {_word('action', name)}, which the plugin does not have." for name in examples if name not in names
        ]
        calls = []
        for action in manifest.actions:
            if action.name not in examples:
                report["actions"].append({"action": action.name, "error": "No example input was given, so it was not run."})
                continue
            try:
                calls.append((action.name, door.put(stamp, action.name, examples[action.name], manifest=manifest)))
            except Refused as refused:
                report["actions"].append({"action": action.name, "error": str(refused)})
        for name, call in calls:  # put together, so the waits overlap
            try:
                answered = door.wait(call) if timeout is None else door.wait(call, timeout=timeout)
            except plugin_door.NoAnswer as said:
                answered = {"error": str(said)}
            report["actions"].append({"action": name, **answered})
        report["passed"] = not report["refusals"] and all("output" in entry for entry in report["actions"])
    except Refused as refused:
        report["refusals"].append(str(refused))
    except (OSError, sqlite3.Error):
        report["refusals"].append("Joyfillia could not copy the plugin into its draft box. Try again.")
    return _answer(plugin_id, **report)


# ── the Agent's preview of a plugin's page (brief 166, fault 2) ─────────────────────────────────────
# The wall is the box's (`apps/desktop/electron/joyfillia-plugin-box.ts`, `isPluginPage`): nothing but a box ever shows a
# page from a plugin's folder or a draft. These are the words for the Agent that asks the preview for one, by the
# same rule, so it learns the way that works.

PREVIEW_TOOL = "desktop_preview"
PREVIEW_REFUSED = (
    "That is a plugin's page, and a plugin's page runs only in its box, never in the preview. To see your plugin "
    "work, use plugin_check; the Owner opens an installed plugin from the Plugins button. Nothing was opened."
)


def _preview_targets(store: BrainStore, agent: Any, url: str) -> list[Path]:
    """The files a preview of `url` could show: a `file:` address or a path; a relative one in each Workspace's folder
    the Agent works in. Empty for a web address."""
    from urllib.parse import unquote, urlsplit
    from urllib.request import url2pathname

    target = url.strip().strip("`").strip()
    if "://" in target or target.lower().startswith("file:"):
        parts = urlsplit(target)
        if parts.scheme.lower() != "file":
            return []
        if "%2f" in parts.path.lower() or "%5c" in parts.path.lower():
            raise ValueError("an encoded slash")
        local = url2pathname(parts.path) if system.is_windows() else unquote(parts.path)
        if parts.netloc and parts.netloc.lower() != "localhost":
            local = f"//{parts.netloc}{local}"
        return [Path(local)]
    given = Path(target).expanduser()
    if given.is_absolute():
        return [given]
    workspaces = [w for w in store.workspaces() if agent in (*w.member_ids, *w.reader_ids) and w.folder]
    return [Path(w.folder) / given for w in workspaces]


def _in_a_plugin_folder(real: Path) -> bool:
    for folder in real.parents:
        if folder.parent.name.lower() == COPIES and _ID.fullmatch(folder.name.lower()):
            try:
                if (folder / MANIFEST).is_file():
                    return True
            except OSError:
                return True
    return False


def preview_refusal(store: BrainStore, home: Path, args: Any, *, agent: Any) -> str | None:
    """For the guard: PREVIEW_REFUSED when the Agent's `desktop_preview` would open a page whose real path is in the
    add-on's folder (installed plugins, drafts, staging, the store's packages) or in a `plugins/<id>/` folder holding
    `plugin.json`; a `file:` address it cannot read is refused too. None otherwise."""
    if not isinstance(args, dict) or args.get("action") != "open" or not isinstance(args.get("url"), str):
        return None
    try:
        targets = _preview_targets(store, agent, args["url"])
        add_on = Path(os.path.realpath(home))
        for target in targets:
            real = Path(os.path.realpath(target))
            if real == add_on or add_on in real.parents or _in_a_plugin_folder(real):
                return PREVIEW_REFUSED
    except (OSError, ValueError):
        return PREVIEW_REFUSED
    return None


def check_refusal(unwatched: str | None) -> str | None:
    """For the guard: the words for a `plugin_check` where nobody watches (a Task, a Loop's run, approvals off), else
    None. A check runs the Agent's own page in a draft box, and a page can still look up a name of its choosing (the
    WebRTC leak in known issues), so it is a tool that acts, never a read (review 192, finding 3)."""
    if unwatched is None:
        return None
    where = unwatched if unwatched in _WHERE_NOBODY else "unattended"
    return NOBODY_WATCHES_THE_CHECK.format(where=_WHERE_NOBODY[where])


@dataclass(frozen=True)
class InstallAsk:
    """What the shelf said of an Agent's `plugin_install`: ask (the Owner's card, `staged` the copy the sheet shows)
    or refuse (`words`; `outcome` when it is because nobody would see the sheet)."""

    go: str
    words: str = ""
    outcome: str = ""
    staged: dict | None = None
    workspace: str = ""


def ask_install(store: BrainStore, home: Path, args: Any, *, agent: str, unwatched: str | None = None) -> InstallAsk:
    """For the guard: the folder staged where no Agent can write, for the Owner's install sheet; refused before any
    card when it cannot be staged or nobody would see the sheet. Anything not understood is refused. A refusal that
    may repeat the plugin's words comes framed (`_refused_words`)."""
    plugin_id = None
    try:
        args = _args(args, _INSTALL_FIELDS, ("path",))
        workspace, folder, plugin_id = _plugin_folder(store, agent, args)
        if unwatched is not None:
            where = unwatched if unwatched in _WHERE_NOBODY else "unattended"
            return InstallAsk("refuse", NOBODY_SEES_THE_SHEET.format(where=_WHERE_NOBODY[where]), outcome=where)
        staged = Shelf(store, home).stage(folder, came_from="workspace")
        if staged["plugin"]["id"] != plugin_id:
            Shelf(store, home).drop_staged(staged["staged"])
            raise Refused(FOLDER_IS_ITS_ID)
    except (Refused, LookupError) as refused:
        return InstallAsk("refuse", _refused_words(plugin_id, str(refused)))
    except (OSError, sqlite3.Error):
        return InstallAsk("refuse", _refused_words(plugin_id, "Joyfillia could not copy the plugin to look at it. Nothing was asked."))
    return InstallAsk("ask", staged=staged, workspace=workspace.name)


def install_card(asked: InstallAsk, number: int | None = None) -> str:
    """The Owner's card for an install. Only the shelf's own words and the checked id, version and hosts: the plugin's
    name and description are on the sheet, drawn as text. Its last line names the request."""
    from .outside import INSTALL_MARK, REQUEST_LINE
    from .plugin_door import visible

    if asked.go != "ask" or not asked.staged:
        raise ValueError("Only an ask has a card.")
    plugin = asked.staged["plugin"]
    reach = plugin["reach"]
    hosts = list(reach["network"])
    lines = [
        INSTALL_MARK,
        visible(f"Install the plugin {_word('id', plugin['id'])} {_word('version', plugin['version'])}: look at it on the install sheet."),
        visible(f"Workspace: {asked.workspace}"),
        visible(f"It talks to {_word('hosts', hosts)}") if hosts else "It reaches nothing outside this computer.",
        f"Install sheet: {_word('staged', asked.staged['staged'])}",
    ]
    if number is not None:
        lines.append(f"{REQUEST_LINE}{number}")
    return "\n".join(lines)


def install_asked(store: BrainStore, home: Path, args: Any, *, agent: str) -> str:
    """`plugin_install`, after the card: it installs nothing and reads nothing of the Agent's folder. It says, from the
    shelf's own record, whether the plugin made from that folder is installed and which version, which only the
    Owner's Install on the sheet does. Framed: the version is the plugin's word."""
    try:
        args = _args(args, _INSTALL_FIELDS, ("path",))
        _, folder, plugin_id = _plugin_folder(store, agent, args)
    except Refused as refused:
        return _answer(None, ok=False, installed=False, error=str(refused))
    try:
        installed = Shelf(store, home).get(plugin_id)
    except LookupError:
        installed = None
    done = installed is not None and installed.came_from == "workspace" and installed.source == str(folder.resolve())
    if not done:
        return _answer(
            plugin_id, ok=True, installed=False, id=plugin_id,
            says=f"{_word('id', plugin_id)} is not installed: only the Owner's Install on the install sheet installs it. Do not try another way.",
        )
    return _answer(
        plugin_id, ok=True, installed=True, id=plugin_id, version=installed.manifest.version,
        updated_at=installed.updated_at,
        says=f"The Owner installed {_word('id', plugin_id)}, version {_word('version', installed.manifest.version)}. It opens from the Plugins button.",
    )


# ── reading an Agent's folder (send back 1 of brief 136, item 2) ─────────────
# `plugin_check` and `plugin_install` read a folder an Agent controls and write into the shelf's own `.drafts` and
# `.staging`. The Agent may swap a link or junction in at any moment. So the folder is copied in one walk that opens
# every folder and file without following a link (on POSIX: `O_NOFOLLOW` and each folder's own handle; elsewhere:
# each folder's identity compared before and after it is read, and every folder above a file compared again once the
# file is open), refuses a link at every level, writes only names it checked under the shelf's own new folder, and the
# copy is then checked and compared with what was read. What is checked is the copy, never the source.


def _changed(shown: str) -> Refused:
    return Refused(f"{_word('file', shown) if shown else 'The folder'} changed while it was being copied. Try again.")


def _same(a: os.stat_result, b: os.stat_result) -> bool:
    return (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)


def _file_ok(shown: str, about: os.stat_result) -> None:
    if stat.S_ISLNK(about.st_mode):
        raise Refused(f"{_word('file', shown)} is a link; a plugin may hold none.")
    if not stat.S_ISREG(about.st_mode):
        raise Refused(f"{_word('file', shown)} is not a plain file.")
    if about.st_nlink > 1:
        raise Refused(f"{_word('file', shown)} is a hard link to a file elsewhere; a plugin may hold none.")
    if shown != MANIFEST and Path(shown).suffix.lower() not in FILE_KINDS:
        raise Refused(
            f"{_word('file', shown)} is not a kind of file a plugin may hold "
            "(only plugin.json, .html, .js, .css, .png, .svg, .webp and .woff2)."
        )


class _Copy:
    def __init__(self, into: Path) -> None:
        self.into = into
        self.copied: dict[str, tuple[int, os.stat_result]] = {}
        self.total = 0

    def names(self, names: list[str], prefix: str) -> list[str]:
        names = sorted(names)
        refuse_case_twins(names)
        for name in names:
            if not is_plain_name(name):
                raise Refused(f"{_word('the file', prefix + name)} has a name a plugin may not use.")
        return names

    def folder(self, shown: str) -> None:
        if shown.lower() == KIT:
            raise Refused("kit/ is Joyfillia's own path; a plugin may hold nothing there.")
        self.into.joinpath(*shown.split("/")).mkdir()

    def file(self, shown: str, handle: Any, about: os.stat_result) -> None:
        data = handle.read(MOST_BYTES - self.total + 1)
        self.total += len(data)
        if self.total > MOST_BYTES:
            raise Refused(f"The plugin is larger than {MOST_BYTES // (1024 * 1024)} MB.")
        if len(self.copied) >= MOST_FILES:
            raise Refused(f"The plugin has more than {MOST_FILES} files.")
        with open(self.into.joinpath(*shown.split("/")), "xb") as out:
            out.write(data)
        self.copied[shown] = (len(data), about)


def _copy_by_handles(folder_fd: int, prefix: str, copy: _Copy) -> None:
    with os.scandir(folder_fd) as listing:
        names = copy.names([entry.name for entry in listing], prefix)
    for name in names:
        shown = prefix + name
        about = os.stat(name, dir_fd=folder_fd, follow_symlinks=False)
        if stat.S_ISLNK(about.st_mode):
            raise Refused(f"{_word('file', shown)} is a link or junction; a plugin may hold none.")
        if stat.S_ISDIR(about.st_mode):
            copy.folder(shown)
            try:
                inner = os.open(name, _DIR_FLAGS, dir_fd=folder_fd)
            except OSError:
                raise _changed(shown) from None
            try:
                if not _same(os.fstat(inner), about):
                    raise _changed(shown)
                _copy_by_handles(inner, shown + "/", copy)
            finally:
                os.close(inner)
            continue
        _file_ok(shown, about)
        try:
            handle = os.fdopen(os.open(name, _FILE_FLAGS, dir_fd=folder_fd), "rb")
        except OSError:
            raise _changed(shown) from None
        with handle:
            now = os.fstat(handle.fileno())
            if not _same(now, about) or now.st_nlink > 1 or not stat.S_ISREG(now.st_mode):
                raise _changed(shown)
            copy.file(shown, handle, now)


def _file_final_path(handle: Any, path: Path) -> str | None:
    """Where the open file `handle` (opened from `path`) really is: on Windows, read from the handle; None elsewhere."""
    return system.final_path_of_file(handle)


def _folder_final_path(folder: Path) -> str | None:
    """Where the folder `folder` really is: on Windows, opened (following a junction, never opening the junction
    itself) and read from its handle; None elsewhere or when it cannot be opened."""
    return system.final_path_of_folder(folder)


def _inside(found: str | None, root: str, shown: str) -> None:
    """Refused unless `found`, a handle's real path, is the checked plugin folder `root` or inside it. A path that
    cannot be told is refused, never let through."""
    if found is None:
        raise Refused(f"Joyfillia could not tell where {_word('file', shown) if shown else 'the folder'} really is, so it was not copied.")
    where, base = os.path.normcase(os.path.normpath(found)), os.path.normcase(os.path.normpath(root))
    if where != base and not where.startswith(base.rstrip("\\/") + os.sep):
        raise Refused(f"{_word('file', shown) if shown else 'The folder'} leads outside the plugin's folder; nothing was copied from it.")


def _copy_by_paths(
    folder: Path, prefix: str, copy: _Copy, above: list[tuple[Path, os.stat_result]], root: str = ""
) -> None:
    """Where a folder cannot be opened without following a link (Windows): each folder's identity compared before and
    after it is read, every folder above a file compared again once the file is open, and the real path of every
    folder and file read from its own handle and refused unless it is inside `root`, the checked plugin folder's."""

    def still(chain: list[tuple[Path, os.stat_result]]) -> None:
        for place, seen in chain:
            now = place.lstat()
            if _is_link(place) or not stat.S_ISDIR(now.st_mode) or not _same(now, seen):
                raise _changed(prefix.rstrip("/"))

    with os.scandir(folder) as listing:
        names = copy.names([entry.name for entry in listing], prefix)
    _inside(_folder_final_path(folder), root, prefix.rstrip("/"))
    still(above)
    for name in names:
        shown, whole = prefix + name, folder / name
        about = whole.lstat()
        if stat.S_ISLNK(about.st_mode) or _is_link(whole):
            raise Refused(f"{_word('file', shown)} is a link or junction; a plugin may hold none.")
        if stat.S_ISDIR(about.st_mode):
            copy.folder(shown)
            _copy_by_paths(whole, shown + "/", copy, [*above, (whole, about)], root)
            continue
        _file_ok(shown, about)
        with open(whole, "rb") as handle:
            now = os.fstat(handle.fileno())
            if not _same(now, about) or now.st_nlink > 1 or not stat.S_ISREG(now.st_mode):
                raise _changed(shown)
            _inside(_file_final_path(handle, whole), root, shown)
            still(above)
            copy.file(shown, handle, now)


def _copy_safely(folder: Path, into: Path) -> dict[str, tuple[int, os.stat_result]]:
    """Copy the plugin in `folder` into `into`, an empty folder of the shelf's own: {path: (size, its file's stat as it
    was opened)} of what was copied.
    Refused in words at the first link, junction or swap, at any level."""
    folder = Path(folder)
    Path(into).mkdir(parents=True, exist_ok=True)
    copy = _Copy(Path(into))
    if _FD_WALK:
        try:
            top = os.open(folder, _DIR_FLAGS)
        except OSError:
            raise Refused("That plugin's folder does not exist, or it is a link.") from None
        try:
            _copy_by_handles(top, "", copy)
        finally:
            os.close(top)
    else:
        try:
            about = folder.lstat()
        except OSError:
            raise Refused("That plugin's folder does not exist.") from None
        if _is_link(folder) or not stat.S_ISDIR(about.st_mode):
            raise Refused("That plugin's folder does not exist, or it is a link.")
        root = _folder_final_path(folder)
        if root is None:
            raise Refused("Joyfillia could not tell where the plugin's folder really is, so it was not copied.")
        _copy_by_paths(folder, "", copy, [(folder, about)], root)
    return copy.copied


def _copy_and_check(folder: Path, into: Path) -> Checked:
    """The folder copied by `_copy_safely`, the copy checked with every rule, and what was checked compared with
    what was copied: the same paths and the same sizes, or refused."""
    copied = _copy_safely(folder, into)
    checked = check_folder(into)
    sizes = {shown: (into.joinpath(*shown.split("/"))).lstat().st_size for shown in checked.files}
    if sizes != {shown: size for shown, (size, _) in copied.items()}:
        raise Refused("The plugin changed while it was being copied. Try again.")
    return checked


def _tree_size(place: Path | None) -> int:
    if place is None:
        return 0
    total = 0
    for here, _, names in os.walk(place, followlinks=False):
        for name in names:
            try:
                total += os.lstat(os.path.join(here, name)).st_size
            except OSError:
                continue
    return total

