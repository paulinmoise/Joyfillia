"""The Vault (stage 5, phase 2): keys, passwords and saved logins, kept by Windows for the Owner's user.

What holds against an Agent's program at Low (brief 145, question 1): each value is in a file of its own in
`<data folder>/joybot/vault/`, a folder labelled "no read up" with inheritance, so a program at Low cannot
list it or open a file in it. That label is the only wall: Windows' data protection (`CryptProtectData`, for
the Owner's user) keeps a copy taken off this computer or read by another user unreadable, but a program at
Low may unprotect a blob it is handed. So:

- no file is ever labelled on its own (`os.replace` drops a file's own label); a file is made inside the
  folder and takes the folder's label;
- before and after every write the module asks Windows whether a program at Low is refused the folder and
  every file in it (`low.reads_shut`), and refuses, undoing the write, when it is not;
- a Vault file, or a copy of one, never leaves the folder: a write goes to a temporary file beside it.

Names, kinds, hosts, the names chosen for each Workspace and the first-use yeses are rows of the store; a value
never is. A value leaves this module through five calls only: `for_secret_source` (the engine's secret source, stage
5 phase 7), `for_command` (one command's environment, phase 8), `for_page_field` (a field of a page in Joyfillia's
browser, phase 13), `for_mail` (Mail's own server signing in, brief 214) and `for_plugin` (an account plugin's
request, brief 215). A sixth road is not an entry's: the door's key (brief 254, `keep_door_key`), kept in `door/`
inside the folder and read only by the app's helper (`door.py`), neither counted by `_handed` nor known to the search.
`is_same_key` gives no value: only whether a key is one the caller already holds, for
Joyfillia's own look at an Agent's old file (brief 227). Where a value may go is read from its own protected file,
in the read that gives the value, never from a row of the store (which only says which file): a saved login is typed
into a page of its own site only, goes to Mail only for the exact mail hosts the Owner marked at his press
(`mark_for_mail`), and a key goes to a plugin only on its own site; one rule says whether an address is on a site
(`on_site`). Every hand-over is counted before the value leaves (`_handed`), and
refused from a frame that holds no value (`_handing`). Nothing here writes a value to a log, the store, an error or
an answer.

Whether a text holds a value is asked of `Vault.asking` or `Vault.match` (brief 187), which answer only an entry's
name and a place in the caller's own text. It is the one search for Vault values in the add-on: no other module is
handed a value to look for it. How often it found something is kept in the store (`vault_callers`, `vault_finds`);
where, in the Vault's own folder (`PLACES`), for the Owner.
"""

from __future__ import annotations

import base64
import bisect
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import shutil
import sqlite3
import threading
import time
import unicodedata
from collections import deque
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from urllib.parse import quote, quote_plus, urlsplit

from . import door
from . import folder as folder_rules
from . import handed
from . import low
from . import system
from .attach import ADDON_NAME
from .store import BrainStore, utc_now

FOLDER = "vault"
KINDS = ("key", "password", "login")
COMMAND_PREFIX = "VAULT_"
"""An entry is named in a command as `$VAULT_` and its name in capitals, every other sign as `_`."""
_SUFFIX = ".vault"
_LONGEST_NAME = 60
_LONGEST_VALUE = 16_384
_LONGEST_USERNAME = 320
_ENTROPY = b"Joyfillia Vault 1"
_LOCAL_NAMES = ("localhost", "localhost.localdomain")

_FILE = re.compile(r"[0-9a-f]{32}" + re.escape(_SUFFIX))
"""An entry's file, as `add` names it: 32 hex signs in lower case and `.vault`, a bare name and nothing else."""

NOT_SAFE = ("The Vault's folder could not be shut to Agents' programs, so nothing was kept. Nothing an Agent "
            "runs can read it now either.")
ONLY_WINDOWS = "The Vault keeps values with Windows' own protection, so it works only on Windows."
UNREADABLE = "The value of “{name}” could not be read. Use “Change” to type it again."
NOT_PROTECTED = "Windows would not protect the value, so nothing was kept."
FILE_NOT_OWN = ("“{name}” does not point at a file of the Vault's own, so nothing of it was read or kept. Remove it "
                "and add it again.")
"""The store's row names a file that is not one `add` made (review 225): nothing is read, written or deleted there."""
LEFT_OPEN = ("The Vault's folder can be read by Agents' programs again (its protection was lost, as a copy or a restore "
             "of the data folder can do), so no value was handed out. Joyfillia shuts it again the next time you add "
             "or change a value in the Vault.")
MAIL_REFUSED = ("The Vault gave this mail server no sign-in: only a saved login you marked for Mail goes, and only to "
                "the mail servers you named for it. Check it in the Vault, or try again later.")
"""Every refusal of `for_mail`, whatever the cause: whoever chose the name learns nothing of the entries."""
MAIL_HOSTS = "Name one or two mail servers for this login, like imap.example.com and smtp.example.com."
MOST_MAIL_HOSTS = 2
"""Reading and sending."""
MOST_HANDED_ROWS = 1_000
"""Rows of the record of hand-overs kept, the newest (one per name, host, to whom and day)."""
LOGIN_WITHOUT_SITE = ("“{name}” was saved before the Vault kept its site with it, so it is typed into no page until "
                      "you press “Change” on it once in the Vault.")
"""A saved login whose protected file holds no site (kept before brief 224): typed nowhere until the Owner's Change."""
LOGIN_TO_COMMAND = "“{name}” is a saved login: it is typed into its site's page, never given to a command."
NOT_COUNTED = ("The Vault could not write down this hand-over in its record, so nothing was handed out. Try again in "
               "a moment.")
"""A hand-over that could not be counted (`_handed`): none leaves uncounted."""
NOT_HANDED = "The Vault could not hand this out, so nothing was handed out. Look at the entry in the Vault."
"""A fault inside a hand-over that has no sentence of its own: its words, which might hold a value, are never said."""
PLUGIN_REFUSED = ("The Vault added no key to this request: only a key kept for this very site and chosen for this "
                  "Workspace goes. Check it in the Vault.")
"""Every refusal of `for_plugin`, whatever the cause: the plugin's page reads it, and learns nothing of the entries."""
_SHOWN_NAME = 64
"""A name the caller gave is written back at most this long, without control signs."""


def _shown(word: object) -> str:
    """A name someone gave, as it may be written back: plain signs only, cut short."""
    plain = "".join(sign for sign in str(word) if not unicodedata.category(sign).startswith("C")).strip()
    return plain if len(plain) <= _SHOWN_NAME else plain[:_SHOWN_NAME] + "…"


def _own_file(file: object) -> str | None:
    """`file` as the name of an entry's file, only as `add` makes it (`_FILE`): a bare name, no folder, no other
    case, no dot, space or stream after it. None for anything else: such a row is read, written and deleted nowhere."""
    return file if isinstance(file, str) and _FILE.fullmatch(file) else None


class VaultRefused(ValueError):
    """A refusal in words that may be shown as they are: never a value in them."""


class NotChosen(VaultRefused):
    """The name is not one of those chosen for the Workspace; `chosen` are the ones that are."""

    def __init__(self, name: str, chosen: list[str]) -> None:
        self.chosen = chosen
        names = ", ".join(f"“{one}”" for one in chosen) if chosen else "none"
        super().__init__(f"“{_shown(name)}” is not chosen for this Workspace. Chosen for it: {names}.")


class NotSafe(VaultRefused):
    """The folder is not shut to programs at Low, or Windows would not protect the value: nothing kept."""


class NotFound(LookupError):
    """No such entry or Workspace: raised by the Vault's own lookups, in its own words."""


class Unreadable(VaultRefused):
    """An entry's file could not be read, or is not one of the Vault's own: raised by `Vault._read` alone."""


class NotCounted(VaultRefused):
    """A hand-over the record could not count, so it was refused (`NOT_COUNTED`). It clears when the store answers."""


@dataclass(frozen=True)
class Entry:
    """What may be shown of an entry: never its value."""

    name: str
    kind: str
    host: str | None
    command_name: str
    workspace_ids: tuple[int, ...]
    yes_agents: tuple[str, ...]
    added_at: str
    changed_at: str

    def as_dict(self) -> dict:
        shown = asdict(self)
        shown["workspace_ids"], shown["yes_agents"] = list(self.workspace_ids), list(self.yes_agents)
        return shown


@dataclass(frozen=True)
class SavedLogin:
    """A saved login, for a page field on its own site or for a mail server the Owner marked: `site` is where it
    was handed. The password is left out of its printed form."""

    site: str
    username: str
    password: str = field(repr=False)


# ── checking what the Owner typed ─────────────────────────────────────────────────────────────


def command_name(name: str) -> str:
    """The name an Agent writes in a command: `VAULT_` and the name in capitals, every other sign as `_`."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    word = re.sub(r"[^A-Z0-9]+", "_", plain.upper()).strip("_")
    return COMMAND_PREFIX + word if word else ""


def _checked_name(name: object) -> str:
    if not isinstance(name, str) or not name.strip():
        raise VaultRefused("Give it a name.")
    name = " ".join(name.split())
    if len(name) > _LONGEST_NAME:
        raise VaultRefused(f"A name is {_LONGEST_NAME} letters at most.")
    if any(unicodedata.category(sign).startswith("C") for sign in name):
        raise VaultRefused("A name has letters, digits and spaces only.")
    if not command_name(name):
        raise VaultRefused("Give it a name with at least one letter from A to Z or a digit.")
    return name


def _checked_value(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise VaultRefused("Type the value to keep.")
    if len(value) > _LONGEST_VALUE:
        raise VaultRefused("That value is too long for the Vault.")
    if "\x00" in value:
        raise VaultRefused("That value holds a sign the Vault cannot keep.")
    return value


def _checked_username(username: object) -> str:
    if not isinstance(username, str) or not username.strip():
        raise VaultRefused("A saved login needs the name you sign in with.")
    if len(username) > _LONGEST_USERNAME or any(unicodedata.category(sign).startswith("C") for sign in username):
        raise VaultRefused("That sign-in name cannot be kept.")
    return username.strip()


def _host_of(address: str) -> str | None:
    """The host of an address or a bare host, in lower case, as written: no trailing dot taken off, no other
    letters turned into plain ones. None if it has none."""
    text = address.strip()
    if "://" not in text:
        text = "https://" + text
    try:
        parts = urlsplit(text)
        host = parts.hostname
        if parts.scheme not in ("http", "https") or not host or parts.username is not None or parts.password is not None:
            return None
        return host.lower()
    except ValueError:
        return None


def _a_number(label: str) -> bool:
    """Whether a part of a host reads as a number to a browser or to Windows: digits, or `0x` and hex digits
    (the URL standard's "ends in a number"). `127.1`, `0x7f.0.0.1` and `0177.0.0.1` all reach this computer."""
    return bool(re.fullmatch(r"[0-9]+|0x[0-9a-f]*", label))


def _page_site(page: object) -> str | None:
    """The host an address names, as a page's or a request's: https only, on its standard port. None otherwise."""
    if not isinstance(page, str):
        return None
    try:
        parts = urlsplit(page.strip())
        if parts.scheme != "https" or parts.port not in (None, 443):
            return None
    except ValueError:
        return None
    return _host_of(page)


def _signs_in(payload: dict) -> bool:
    """Whether a protected file is a saved login's: only a login's holds a sign-in name (`Vault._details`). The file
    says so, whatever kind the store's row names."""
    return isinstance(payload.get("username"), str) and bool(payload["username"])


def _file_kind(payload: dict, row_kind: object) -> str | None:
    """What a protected file says it is: its kept kind (`Vault._details`, from brief 224). A file of before holds no
    kind: a sign-in name makes it a login, a site a key; a key with no site and a password look alike in it, so only
    between those two the store's row says which. None when the row names a login for a file with no sign-in name."""
    if "kind" in payload:
        return payload["kind"] if payload["kind"] in KINDS else None
    if _signs_in(payload):
        return "login"
    if "host" in payload:
        return "key"
    return row_kind if row_kind in ("key", "password") else None


def _same_value(one: object, other: object) -> bool:
    """Whether two values are the same, by fingerprints compared in memory and never kept."""
    if not isinstance(one, str) or not isinstance(other, str):
        return False
    return hmac.compare_digest(hashlib.sha256(one.encode("utf-8")).digest(),
                               hashlib.sha256(other.encode("utf-8")).digest())


def _site_in(payload: dict, kind: str) -> str | None:
    """Where the value of a protected file may go: the site kept inside it for `kind` ("key" or "login"), read from
    the file alone (`Vault._details`). None when the file holds none, or is not of that kind."""
    if kind not in ("key", "login") or (kind == "login") != _signs_in(payload):
        return None
    site = payload.get("host")
    return site if isinstance(site, str) and site else None


def checked_host(address: object) -> str:
    """The one host a key is for, or a saved login's site: a name on the internet with a dot in it. An address
    of numbers or this computer's own name is refused: a key for this computer would let a program at Low
    listen for it."""
    host = _host_of(address) if isinstance(address, str) else None
    if not host:
        raise VaultRefused("Give the site's name in plain letters, like api.example.com.")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise VaultRefused("Give the site's name, not its numbers.")
    labels = host.split(".")
    if _a_number(labels[-1]):
        raise VaultRefused("Give the site's name, not its numbers.")
    if (host in _LOCAL_NAMES or host.endswith(".localhost") or len(labels) < 2 or len(host) > 253
            or not all(re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels)):
        raise VaultRefused("Give the site's name, like api.example.com.")
    return host


def _whole_host(word: object) -> str | None:
    """The spelling rule: `word` as a whole name on the internet, in lower case (`checked_host`'s spelling, written
    whole: no scheme, port, path, sign-in name or space, no dot at the end, letters A to Z only before upper case is
    made lower, so a coded `xn--` name is a name of its own; never numbers or this computer's name). None otherwise."""
    if not isinstance(word, str) or not word.isascii():
        return None
    try:
        host = checked_host(word)
    except VaultRefused:
        return None
    return host if host == word.lower() else None


def on_site(host: object, site: object) -> bool:
    """The one rule of whether an address is on a site, for every hand-over that judges one (Mail, a page, a
    plugin): `host` asked, as a whole name (`_whole_host`; upper case is made lower), is `site` itself, exactly as
    the Vault keeps it. Never a name under it, around it or like it."""
    host = _whole_host(host)
    return host is not None and host == site


def _marked(payload: dict) -> tuple[str, ...]:
    """The mail hosts the Owner marked, as `mark_for_mail` keeps them in the protected file beside a login's value
    and sign-in name: a list of one or two. Anything else is no mark."""
    hosts = payload.get("mail")
    if not isinstance(payload.get("username"), str) or not payload["username"]:
        return ()
    if not isinstance(hosts, list) or not 1 <= len(hosts) <= MOST_MAIL_HOSTS:
        return ()
    return tuple(hosts)  # an entry that is not a whole host as kept is never `on_site`


# ── the engine's own tools never reach the Vault's files (review 156, finding 4) ─────────────────
#
# Measured on a gateway of the worker's own (send back 1 of brief 153): the engine's `read_file` opens a Vault
# file and answers that it is binary, with its size and no content. Its write, patch and search tools, and any
# other tool, are not held by that, and a command runs at the normal level when the Low launcher is off. So the
# guard asks `tool_refusal` before every tool call, and refuses any path into the Vault, however it is spelled.

KEPT_OUT = ("The Vault's files are Joyfillia's own: no Agent's tool may open, change, list, search or copy them. "
            "Use a Vault entry by its name instead.")
NOT_CHECKED = ("Joyfillia could not read this call whole to check that it keeps out of the Vault (it is too long or "
               "nested too deep), so it was not run. Split it into smaller calls.")
NOT_READ = ("Joyfillia could not read this command whole to check that it keeps out of the Vault ({why}), so it was "
            "not run. Write the command out plainly.")
_READ_WHOLE = 8 * 1024
"""A command up to this long is read for what it hands on (`handed.untold`); a longer one asks before it runs
(`actions.TOO_LONG`)."""
_WALKERS = frozenset({"search_files"})
"""Tools that go down into the folders below the one they are given: a folder above the Vault reaches it."""
_COMMAND_TOOLS = frozenset({"terminal", "process_manage"})
_COMMAND_FIELDS = frozenset({"command", "cmd", "script", "code"})
"""Text a shell or an interpreter runs: read word by word, since any word of it may be a path."""
_PATH_WORDS = re.compile(r"[^\s\"'`<>|;&()=,]+")
_MOST_STRINGS, _DEEPEST, _MOST_PATH_WORDS, _LONGEST_COMMAND, _LONGEST_PATH = 1_000, 20, 400, 200_000, 32_767
"""Past any of these the call is refused (`NOT_CHECKED`), never passed unread. A file's content is not split into
words, so a long file is written as it is: the limits are on what is read for paths."""
_NAMED = re.compile(r"(?:^|[\\/])" + ADDON_NAME + r"[\\/]+" + FOLDER + r"(?:[\\/]|$)", re.IGNORECASE)


class _TooMuch(Exception):
    """The call is past a limit of what the rule reads."""


def folder_of(data_folder: str | Path) -> Path:
    """The Vault's folder in a data folder (the one all Agents share)."""
    return Path(data_folder) / ADDON_NAME / FOLDER


def _forms(path: str, resolve: Callable[[str], str] | None) -> set[str]:
    """The ways one path may be read: as written, with links and junctions followed (Windows' own spellings with
    them: a trailing dot, `::$INDEX_ALLOCATION`), with short names written long, and as the engine's file tools
    read it for this work (`resolve`). Case, either slash, `..` and the long-path prefix are made one by
    `folder.inside`."""
    forms = {path}
    for turn in (os.path.realpath, folder_rules.long_form, resolve):
        if turn is None:
            continue
        turned = set()
        for one in forms:
            try:
                turned.add(str(turn(one)))
            except Exception:
                continue  # a reading that fails adds nothing; the others still count
        forms |= turned
    return forms


def _held(path: str, vaults: set[str], resolve: Callable[[str], str] | None, walks: bool) -> bool:
    if not path.strip() or "\x00" in path:
        return False
    return any(folder_rules.inside(form, one) or (walks and folder_rules.inside(one, form))
               for form in _forms(path.strip(), resolve) for one in vaults)


def holds(path: str, *, data_folder: str | Path, resolve: Callable[[str], str] | None = None, walks: bool = False) -> bool:
    """Whether `path` is the Vault's folder or anything in it, however it is spelled; with `walks`, a folder
    above it as well (a tool that goes down into what is below reaches the Vault from there)."""
    if not isinstance(path, str):
        return False
    return _held(path, _forms(str(folder_of(data_folder)), None), resolve, walks)


def _strings(value: object, found: list[tuple[str, bool]], depth: int, command: bool) -> None:
    """Every string of a call's arguments, with whether it is a command. Raises `_TooMuch` past a limit."""
    if depth > _DEEPEST:
        raise _TooMuch
    if isinstance(value, str):
        if len(found) >= _MOST_STRINGS:
            raise _TooMuch
        found.append((value, command))
    elif isinstance(value, dict):
        for key, one in value.items():
            _strings(one, found, depth + 1, command or key in _COMMAND_FIELDS)
    elif isinstance(value, (list, tuple)):
        for one in value:
            _strings(one, found, depth + 1, command)


def _path_like(word: str) -> bool:
    return "\\" in word or "/" in word or ":" in word or "~" in word


def tool_refusal(tool_name: object, args: object, *, data_folder: str | Path,
                 resolve: Callable[[str], str] | None = None) -> str | None:
    """`KEPT_OUT` when any text of a tool call names a path into the Vault: every field of every tool read whole,
    the files a patch names, and a command word by word. `NOT_CHECKED` when the call is past a limit of what is
    read (`_MOST_STRINGS` strings, `_DEEPEST` levels, a command longer than `_LONGEST_COMMAND` or with more than
    `_MOST_PATH_WORDS` words that look like paths): a call not read whole is refused, never passed. None
    otherwise.

    What it is not: the wall against a program at Low (the folder's label is). It reads text: with the Low launcher
    off, or in a plan run, a command that reaches the Vault by `cd` and a relative name, a wildcard such as `vaul?`,
    or a path joined from variables is not stopped by it; the label is the wall there."""
    walks = tool_name in _WALKERS
    found: list[tuple[str, bool]] = []
    try:
        _strings(args, found, 0, tool_name in _COMMAND_TOOLS)
    except _TooMuch:
        return NOT_CHECKED
    if tool_name == "patch":
        found += [(path, False) for path in folder_rules.named_paths("patch", args)]
    vaults = _forms(str(folder_of(data_folder)), None)
    for text, command in found:
        if _NAMED.search(text.replace("\"", "")):
            return KEPT_OUT
        words = []
        if command:
            if len(text) > _LONGEST_COMMAND:
                return NOT_CHECKED
            words = [word for word in _PATH_WORDS.findall(text) if _path_like(word)]
            if len(words) > _MOST_PATH_WORDS:
                return NOT_CHECKED
        if len(text) <= _LONGEST_PATH and "\n" not in text and _path_like(text):
            words.append(text)  # the whole value, as a tool that opens a path is given it
        if any(_held(word, vaults, resolve, walks) for word in words):
            return KEPT_OUT
    # A command that hands on text written in code (an encoded command) may name the Vault unseen: refused, never
    # passed (brief 184). Any other text is read word by word above, whatever wraps it; what else cannot be read,
    # a line held in a variable included, asks on the guard's card (`actions.cannot_read`): ordinary work is never
    # refused without a card (review 199, round 2). Scripts are not opened here; the label is the wall.
    typed = args.get("command") if tool_name == "terminal" and isinstance(args, dict) else (
        args.get("data") if tool_name == "process_manage" and isinstance(args, dict) else None)
    if isinstance(typed, str) and len(typed) <= _READ_WHOLE:
        why = handed.untold(typed, files=False)
        if why == handed.ENCODED:
            return NOT_READ.format(why=why)
    return None


# ── Windows' data protection, for the Owner's user ────────────────────────────────────────────


def _crypt(data: bytes, *, protect: bool, entropy: bytes = _ENTROPY) -> bytes:
    if os.name != "nt":
        raise NotSafe(ONLY_WINDOWS)
    import ctypes
    from ctypes import wintypes as w

    class Blob(ctypes.Structure):
        _fields_ = [("cbData", w.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    call = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    call.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p,
                     w.DWORD, ctypes.POINTER(Blob)]
    call.restype = w.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    given = ctypes.create_string_buffer(data, len(data))
    salted = ctypes.create_string_buffer(entropy, len(entropy))
    inward = Blob(len(data), ctypes.cast(given, ctypes.POINTER(ctypes.c_char)))
    salt = Blob(len(entropy), ctypes.cast(salted, ctypes.POINTER(ctypes.c_char)))
    out = Blob()
    # CRYPTPROTECT_UI_FORBIDDEN; for the user, never for the whole machine.
    if not call(ctypes.byref(inward), None, ctypes.byref(salt), None, None, 0x1, ctypes.byref(out)):
        ctypes.memset(given, 0, len(data))
        raise NotSafe(NOT_PROTECTED)
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        if not protect:
            ctypes.memset(out.pbData, 0, out.cbData)
        ctypes.memset(given, 0, len(data))
        kernel32.LocalFree(out.pbData)


def _shut(folder: Path) -> bool:
    """Whether Windows refuses a program at Low the folder and every file in it. Anything that goes wrong in
    asking counts as open."""
    try:
        return bool(low.reads_shut(folder))
    except Exception:
        return False


def _ready(folder: Path) -> None:
    """`folder` exists and Low is refused it, or nothing is written (`NotSafe`). Needs no store: the Vault's own
    files and the door's key (brief 254) are kept through it."""
    if os.name != "nt":
        raise NotSafe(ONLY_WINDOWS)
    folder.mkdir(parents=True, exist_ok=True)
    if not _shut(folder):
        try:
            low.shut_reads(folder)
        except Exception:
            pass
        if not _shut(folder):
            raise NotSafe(NOT_SAFE)


# ── the door's key (brief 254): a sixth road out of the Vault, to the app's helper only ──────────
#
# The engine's door makes one key per engine process the first time it refuses a caller whose level it cannot read
# (`dashboard/plugin_api.py`), and keeps it here: `<Vault's folder>/door/<id>.door`, protected for the Owner's user
# with the door's own salt (`door.SALT`), made inside the folder so it takes the folder's label, beside the port the
# engine listens on and its process number. It is not an entry: no row in the store, never on the Vault's page, never
# chosen for a Workspace, never in a command, not counted by `_handed` and not known to the Vault's search (`asking`).
# It leaves through one road: `door.py`, which the app's main process runs, and which gives it only for the port its
# engine listens on. What the wall is: the folder's label, as for every Vault value. A program at Low cannot list or
# open the folder; a program of the Owner's at Medium can read the file, unprotect it and start the helper, so the key
# never tells the app from such a program (brief 238, question 3): it lets the app above Medium in, nothing more.


def _door_folder(data_folder: str | Path) -> Path:
    return folder_of(data_folder) / door.FOLDER


def _sweep_door_keys(place: Path, keep: str) -> None:
    """Take away the files of engines that are gone, and writes left half done. Only names the door makes."""
    try:
        names = os.listdir(place)
    except OSError:
        return
    for name in names:
        one = place / name
        stem, _, suffix = name.partition(".")
        if not door.ID.fullmatch(stem) or stem == keep:
            continue
        try:
            if name.endswith(".new"):
                if time.time() - one.stat().st_mtime > 60:
                    one.unlink()
            elif f".{suffix}" == door.SUFFIX:
                held = door.kept(one)
                if held is None or not door.alive(held["pid"]):
                    one.unlink()
        except OSError:
            continue


def keep_door_key(data_folder: str | Path, key: str, *, port: int, pid: int, door_id: str) -> bool:
    """Keep the door's key under `door_id` (see above). False, with nothing left behind, when the folder cannot be shut
    to Low, Windows will not protect it, or the file could not be written; the door then keeps no key and judges as it
    did before the key existed."""
    place = door.file_of(data_folder, door_id)
    if place is None or not door.KEY.fullmatch(key) or not system.is_windows():
        return False
    folder = place.parent
    temporary = folder / f"{door_id}.{secrets.token_hex(4)}.new"
    try:
        _ready(folder_of(data_folder))
        _ready(folder)
        _sweep_door_keys(folder, door_id)
        blob = _crypt(door.payload(key, port=port, pid=pid), protect=True, entropy=door.SALT)
        with open(temporary, "xb") as out:
            out.write(blob)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, place)
        # Another engine's sweep may take a file away while this looks: asked again once before it counts as open.
        if not (_shut(folder) or _shut(folder)):
            place.unlink(missing_ok=True)
            return False
        return True
    except (VaultRefused, OSError):
        place.unlink(missing_ok=True)
        return False
    finally:
        temporary.unlink(missing_ok=True)


def forget_door_key(data_folder: str | Path, door_id: str) -> None:
    """Take the door's file away (a clean stop of its engine)."""
    place = door.file_of(data_folder, door_id)
    try:
        if place is not None:
            place.unlink(missing_ok=True)
    except OSError:
        pass  # the next engine's sweep takes it away


# ── whether a text holds a value: the one search (brief 187) ──────────────────────────────────
#
# `Vault.asking(caller)` opens one ask: it counts against the caller's asks, reads every value once and makes
# its forms here, so no caller is handed a value to search for. Each text given to the ask is answered as an
# entry's name and a place in the caller's own text, and nothing else; `close` drops every form built.
# `Vault.match(text, caller=...)` is one ask of one text.
#
# Searched, each form alone: the value as written; its UTF-8 and UTF-16 (both orders) bytes, read one letter per
# byte (a text given as bytes is read so); base64 and URL-safe base64 after 0, 1 or 2 other bytes, followed by
# more or at the end (with and without `=`); hex in either case; percent-encoded (either case, `+` for a space);
# JSON-escaped (ASCII or not, with `\/` or `/`); reversed. Whitespace (any number of spaces, tabs and line
# breaks, anywhere) is taken out of the text and of the value before every search but that of a short value as
# written, so a value broken over lines or spaced out is found; a part of a value that holds whitespace needs
# only PART letters of the value, its whitespace counted.
#
# Not searched, by this design: a form of a form (base64 of UTF-16, hex of a reversed value, base64 twice; the
# callers read UTF-16 and base64 themselves and ask about what they decode); a value in other letter case,
# under another Unicode normalisation, or in ROT13; signs other than whitespace put in (dashes, zero-width
# signs, soft hyphens, NUL); other escapes (`\n` written as two signs, HTML entities, quoted-printable, `\x`
# escapes); whitespace inside UTF-16 bytes; a value shorter than PART split by whitespace (it would match
# ordinary words run together), or in an encoded form shorter than SHORTEST_ENCODED signs.
#
# What the Vault answers is never kept in a regular expression (the `re` module keeps patterns for the whole
# process): every search here is a lookup of plain strings in tables the ask owns and drops.

PART = 16
"""A run of this many letters of a value (in a form: as many as code them, `_RUNS`) is a hit: half the shortest
common key (32 hex digits), and long enough that no run of ordinary words equals one of a key."""
SHORTEST_ENCODED = 8
"""A value shorter than PART is found whole only: as written, standing alone (not inside a longer run of letters
and digits); in an encoded form (UTF-16, hex, base64), anywhere, when that form is this long or longer."""
MOST_TEXT = 32 * 1024 * 1024
"""The most letters (or bytes) one text may hold: above the biggest file `cloud_pack` reads whole (the key check's
25 MiB). More: refused, never cut."""
MOST_SECONDS = 20.0
"""The longest one text may take, by `_clock`, read inside every loop of the search (every _CHECK_EVERY places
looked at). Past it: refused, and the ask ends."""
MOST_ASK_SECONDS = 30 * 60
"""The longest one ask may stay open (`cloud_pack.MOST_SECONDS`, the longest `make`)."""
MOST_ASKS = 30
"""Asks per caller per data folder per hour, kept in memory: one ask is one `make`."""
MOST_FINDS = 3
"""Asks that found something, per caller, since the Owner last said go on (`go_on`), counted in the store in one
transaction each. The third stops that caller until the Owner says go on again, however far apart they were. The
Owner is told at the first find, once per go on. A real find is rare: it means a leak, or someone trying guesses."""
MOST_SPANS = 1_000
"""Places one search keeps: past them it stops looking and answers what it found."""
CALLERS = frozenset({"cloud_pack"})
"""The modules that may ask, by name. The call is Python inside the add-on's process: no door, tool or page reaches
it (`test_vault_match.py` reads every module for that). A new caller is a new name here, and a review. It is no
wall against code already inside the process, which may give any name (and could call `for_command`)."""
_CALLER_WORDS = {"cloud_pack": "making a package for a cloud computer"}
PLACES = "found"
"""The folder, inside the Vault's, where the place of each find is kept for the Owner, one file per find named by
its row in `vault_finds`: never a value. Not in the store, which an Agent's tool can still read until brief 183
shuts it; behind the Vault folder's label (a program at Low cannot read it) and refused to every Agent's tool by
the guard (`tool_refusal`), as the values are. The files are also the count's second witness: a file whose row is
gone means rows were taken away (`_stopped`)."""
WORKROOM = "packing"
"""The folder, inside the Vault's, where a caller builds what may not be watched while it is built (`workroom`)."""
_HOUR = 3600

_RUNS = {"plain": PART, "utf16": 2 * PART, "hex": 2 * PART, "base64": PART * 4 // 3 - 4}
"""The length of a hit in each kind of form. base64: the groups of four that lie wholly inside PART letters."""
_PLACES_PER_CHUNK = 100_000
"""Grams made at once: what bounds the memory of a search beside the text and its copy without whitespace."""
_CHECK_EVERY = 256
_BLOCK = 4 * 1024
_URL_SAFE = str.maketrans("+/", "-_")
_WHITESPACE = re.compile(r"\s+")

NOT_A_CALLER = "Only a part of Joyfillia named for it may ask the Vault whether a text holds one of its values."
NOT_TEXT = "The Vault searches letters or bytes only, so this was not searched."
TOO_LONG = "The text is longer than the Vault searches at once, so it was not searched."
TOO_SLOW = "Searching the text for the Vault's values took too long, so it was not taken as holding none."
TOO_OFTEN = "The Vault was asked too often in an hour, so this was not searched. Try again later."
STOPPED = ("The Vault found its values in what this was about to send three times since you last let it go on, so "
           "it stopped answering until you let it go on from the Vault's page.")
TOLD_NOTE = ("The Vault found one of your saved secrets in what Joyfillia was about to send ({what}), so nothing was "
             "sent. A third time, it stops answering until you let it go on. Look at the Vault's page.")
NOT_WHOLE = ("The Vault's count of what it found is missing or does not add up, so it stopped answering until you let "
             "it go on from the Vault's page.")
NO_PRESS = "Only the Owner's own press on the Vault's page lets the Vault go on answering."
LIST_UNREADABLE = "The Vault's list of entries could not be read, so the text was not taken as holding none."
VALUE_UNREADABLE = "The value of “{name}” could not be read, so the text was not taken as holding none."
FINDS_UNREADABLE = ("The Vault's record of what it found could not be read or kept, so it stopped answering until you "
                    "let it go on from the Vault's page.")
NO_WORKROOM = "Joyfillia could not make a place hidden from Agents to build this in, so nothing was made."
ENDED = "This ask of the Vault has ended. Ask again."
NOT_SEARCHED = "The Vault could not search this, so it was not taken as holding none."

_clock: Callable[[], float] = time.monotonic
"""The clock of the deadlines and of the asks counted in memory. A test holds it."""
_sleep: Callable[[float], object] = time.sleep
"""The wait between two tries of a locked store (`Vault._handed`). A test holds it with the clock."""
_ASKED: dict[tuple[str, str], deque] = {}
"""Per (Vault folder, caller): when it opened an ask, within the last hour."""
_ASKED_LOCK = threading.Lock()


class CannotMatch(VaultRefused):
    """The Vault could not say whether the text holds a value. Never an answer of "none"; never a value in it, and
    raised with no cause, no context and no frame that held a value."""


class AskedTooOften(CannotMatch):
    """The caller opened more than MOST_ASKS asks in an hour."""


class Stopped(CannotMatch):
    """The caller's asks found something MOST_FINDS times since the Owner last said go on, or the record of finds
    is missing, unreadable or went backwards: stopped until the Owner says go on."""


class TooSlow(CannotMatch):
    """A text took longer than MOST_SECONDS, or the ask longer than MOST_ASK_SECONDS."""


class TooLong(CannotMatch):
    """A text longer than MOST_TEXT."""


class _Stop(Exception):
    """Inside this module only: the error to raise, once out of every frame that held a value."""

    def __init__(self, kind: type[VaultRefused], sentence: str) -> None:
        super().__init__(sentence)
        self.kind, self.sentence = kind, sentence


class _Enough(Exception):
    """MOST_SPANS places found."""


@dataclass(frozen=True)
class Hit:
    """Where a value of the entry `name` stands in the caller's text: `length` letters (bytes, for bytes) from
    `start`. Nothing else of the value. Unpacks as `(start, end)`, the shape `secretscan.VaultMatch` takes."""

    name: str
    start: int
    length: int

    def __iter__(self):
        return iter((self.start, self.start + self.length))


def _value_forms(value: str) -> list[tuple[str, str, bool]]:
    """(form, kind of `_RUNS`, whether it is read as words) for each form searched."""
    raw = value.encode("utf-8")
    words = {value, value[::-1], raw.decode("latin-1")}
    for encoded in (quote(value, safe=""), quote_plus(value, safe="")):
        lower = "".join(part[:2].lower() + part[2:] if index else part
                        for index, part in enumerate(encoded.split("%")))
        words |= {encoded, lower}
    for escaped in (json.dumps(value)[1:-1], json.dumps(value, ensure_ascii=False)[1:-1]):
        words |= {escaped, escaped.replace("/", "\\/")}
    forms = [(one, "plain", True) for one in words]
    forms += [(value.encode(code).decode("latin-1"), "utf16", False) for code in ("utf-16-le", "utf-16-be")]
    forms += [(raw.hex(), "hex", False), (raw.hex().upper(), "hex", False)]
    coded = set()
    for lead in range(3):
        whole = base64.b64encode(b"\0" * lead + raw).decode("ascii")
        skip, full = (4 if lead else 0), (lead + len(raw)) // 3 * 4
        for one in (whole[skip:full], whole[skip:], whole[skip:].rstrip("=")):
            coded |= {one, one.translate(_URL_SAFE)}
    forms += [(one, "base64", False) for one in coded]
    return [form for form in forms if form[0]]


def _run_without_whitespace(form: str, run: int) -> int:
    """How many letters a run of `run` letters of `form` keeps, at least, once its whitespace is taken out."""
    if not _WHITESPACE.search(form) or len(form) <= run:
        return min(run, len(_WHITESPACE.sub("", form)))
    spaces = [1 if sign.isspace() else 0 for sign in form]
    most = now = sum(spaces[:run])
    for at in range(run, len(form)):
        now += spaces[at] - spaces[at - run]
        most = max(most, now)
    return run - most


def _stands_alone(text: str, start: int, end: int) -> bool:
    """No letter or digit beside a find, on a side where the find begins or ends with one."""
    if text[start].isalnum() and start > 0 and text[start - 1].isalnum():
        return False
    return not (text[end - 1].isalnum() and end < len(text) and text[end].isalnum())


class _Tier:
    """Stretches of fixed lengths of the forms, found by looking up a gram of `gram` letters at every stride-th
    place of a text. The stride is the shortest stretch less the gram, plus one: a stretch that long holds one
    whole gram that starts at such a place. The work at a place does not grow with the value."""

    def __init__(self, gram: int, *, standing_alone: bool = False) -> None:
        self.gram, self.standing_alone = gram, standing_alone
        self.windows: dict[int, dict[str, str]] = {}
        self.grams: dict[str, set[int]] = {}

    def add(self, form: str, run: int, entry: str) -> None:
        windows = self.windows.setdefault(run, {})
        for at in range(len(form) - run + 1):
            windows.setdefault(form[at:at + run], entry)
        for at in range(len(form) - self.gram + 1):
            self.grams.setdefault(form[at:at + self.gram], set()).add(run)

    def forget(self) -> None:
        for windows in self.windows.values():
            windows.clear()
        self.windows.clear()
        self.grams.clear()

    def search(self, text: str, on_time: Callable[[], None], found: list[tuple[int, int, str]]) -> None:
        if not self.windows:
            return
        stride = min(self.windows) - self.gram + 1
        last = len(text) - self.gram + 1
        known = self.grams.keys()
        checked = 0
        for start in range(0, max(last, 0), stride * _PLACES_PER_CHUNK):
            on_time()
            places = range(start, min(last, start + stride * _PLACES_PER_CHUNK), stride)
            grams = [text[at:at + self.gram] for at in places]
            common = known & set(grams)
            if not common:
                continue
            for at, gram in zip(places, grams):
                if gram not in common:
                    continue
                checked += 1
                if checked % _CHECK_EVERY == 0:
                    on_time()
                for run in self.grams[gram]:
                    windows, first, final = self.windows[run], None, None
                    for begin in range(max(0, at + self.gram - run), at + 1):
                        entry = windows.get(text[begin:begin + run])
                        if entry is not None and (not self.standing_alone or _stands_alone(text, begin, begin + run)):
                            final = (begin, begin + run, entry)
                            first = first or final
                    if first is not None:
                        found += [first] if final is first else [first, final]
                        if len(found) >= MOST_SPANS:
                            raise _Enough


class _Squeezed:
    """A text with its whitespace taken out, and the way back to the places of the text: the letters kept in each
    block of _BLOCK letters, counted once, then halving inside one block."""

    def __init__(self, text: str) -> None:
        self.text = _WHITESPACE.sub("", text)
        self._original = text
        self._counts: list[int] | None = None

    def place(self, start: int, end: int, on_time: Callable[[], None]) -> tuple[int, int]:
        if len(self.text) == len(self._original):
            return start, end
        return self._back(start, on_time), self._back(end - 1, on_time) + 1

    def _back(self, at: int, on_time: Callable[[], None]) -> int:
        text = self._original
        if self._counts is None:
            counts = [0]
            for begin in range(0, len(text), _BLOCK):
                if begin % (_BLOCK * 1024) == 0:
                    on_time()
                counts.append(counts[-1] + len(_WHITESPACE.sub("", text[begin:begin + _BLOCK])))
            self._counts = counts
        block = bisect.bisect_right(self._counts, at) - 1
        low, high = block * _BLOCK, min(len(text), block * _BLOCK + _BLOCK) - 1
        need = at - self._counts[block]
        while low < high:
            middle = (low + high) // 2
            if len(_WHITESPACE.sub("", text[block * _BLOCK:middle + 1])) > need:
                high = middle
            else:
                low = middle + 1
        return low


class _Search:
    """The forms of every value of one reading of the Vault, in tables only the ask holds. Never printed."""

    def __init__(self) -> None:
        self.empty = True
        self.long = _Tier(8)
        """Squeezed forms whose hit is PART letters or more."""
        self.middle = _Tier(4)
        """Squeezed forms whose hit is SHORTEST_ENCODED to PART letters."""
        self.alone = _Tier(4, standing_alone=True)
        """A short value as written, of 4 letters or more: standing alone, in the text as given."""
        self.tiny: list[tuple[str, str]] = []
        """A short value as written, of fewer than 4 letters."""

    def __repr__(self) -> str:
        return "<the Vault's search>"

    def add(self, name: str, value: str) -> None:
        self.empty = False
        short = len(value) < PART
        for form, kind, words in _value_forms(value):
            if short and words:
                if len(form) >= self.alone.gram:
                    self.alone.add(form, len(form), name)
                else:
                    self.tiny.append((form, name))
                continue
            squeezed = _WHITESPACE.sub("", form)
            run = len(squeezed) if short else _run_without_whitespace(form, _RUNS[kind])
            if run < SHORTEST_ENCODED:
                continue
            (self.long if run >= PART else self.middle).add(squeezed, run, name)

    def forget(self) -> None:
        for tier in (self.long, self.middle, self.alone):
            tier.forget()
        self.tiny.clear()

    def find(self, text: str, on_time: Callable[[], None]) -> list[Hit]:
        found: list[tuple[int, int, str]] = []
        try:
            self.alone.search(text, on_time, found)
            for needle, entry in self.tiny:
                at = text.find(needle)
                while at >= 0:
                    if len(found) % _CHECK_EVERY == 0:
                        on_time()
                    if _stands_alone(text, at, at + len(needle)):
                        found.append((at, at + len(needle), entry))
                        if len(found) >= MOST_SPANS:
                            raise _Enough
                    at = text.find(needle, at + 1)
        except _Enough:
            pass
        squeezed = _Squeezed(text)
        on_time()
        inside: list[tuple[int, int, str]] = []
        for tier in (self.long, self.middle):
            try:
                tier.search(squeezed.text, on_time, inside)
            except _Enough:
                break
        for hit in _hits(inside):  # joined first: each stretch is taken back once
            found.append((*squeezed.place(hit.start, hit.start + hit.length, on_time), hit.name))
        return _hits(found)


def _hits(found: list[tuple[int, int, str]]) -> list[Hit]:
    """One hit per entry per stretch of text: places that touch or overlap are joined."""
    joined: list[Hit] = []
    for name in sorted({entry for _, _, entry in found}):
        spans = sorted((start, end) for start, end, entry in found if entry == name)
        start, end = spans[0]
        for one_start, one_end in spans[1:]:
            if one_start <= end:
                end = max(end, one_end)
                continue
            joined.append(Hit(name, start, end - start))
            start, end = one_start, one_end
        joined.append(Hit(name, start, end - start))
    return sorted(joined, key=lambda hit: (hit.start, hit.name))


def _count_ask(folder: Path, caller: str) -> None:
    """Counts an ask against the caller's asks this hour, or refuses it. One count for every spelling of the
    folder."""
    now = _clock()
    key = (os.path.normcase(os.path.realpath(folder)), caller)
    with _ASKED_LOCK:
        asks = _ASKED.setdefault(key, deque())
        while asks and asks[0] <= now - _HOUR:
            asks.popleft()
        if len(asks) >= MOST_ASKS:
            raise _Stop(AskedTooOften, TOO_OFTEN)
        asks.append(now)


class Asking:
    """One ask of the Vault by one caller (`Vault.asking`): call it with each text; `place` is where the next
    text comes from, kept with a find for the Owner (never shown to the caller). Closed, it holds nothing. Any
    failure closes it, and `failed` says which kind of failure it was. A find is kept (`Vault._found_one`) when
    the ask closes, never when it is found: the store and the Inbox change at the same step whichever text hit."""

    def __init__(self, vault: Vault, caller: str, search: _Search) -> None:
        self._vault, self.caller, self._search = vault, caller, search
        self._until = _clock() + MOST_ASK_SECONDS
        self._found: tuple[list[str], str] | None = None
        self.place = ""
        self.failed: type[CannotMatch] | None = None

    def __repr__(self) -> str:
        return f"<an ask of the Vault by {self.caller}>"

    def __enter__(self) -> Asking:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        """Keep the find, if any (raises `Stopped` when it could not be kept), and drop every form."""
        search, self._search = self._search, None
        found, self._found = self._found, None
        failure = None
        try:
            if found is not None:
                entries, where = found
                if where and search is not None and search.find(where, lambda: None):
                    where = "a name that holds the secret itself"
                self._vault._found_one(self.caller, entries, where)
        except _Stop as stop:
            failure = (stop.kind, stop.sentence)
        except Exception:
            failure = (Stopped, FINDS_UNREADABLE)
        finally:
            found = where = None
            if search is not None:
                search.forget()
        if failure:
            raise failure[0](failure[1])

    def __call__(self, text: str | bytes) -> list[Hit]:
        """Where a value stands in `text`, in any form `_value_forms` makes, whole or a run of PART letters: one
        `Hit` per entry per stretch, at most MOST_SPANS places. `[]` only when every value was searched.
        Raises `CannotMatch` (`TooLong`, `TooSlow`, `Stopped`) and ends the ask otherwise."""
        failure = None
        try:
            return self._ask(text)
        except _Stop as stop:
            failure = (stop.kind, stop.sentence)
        except Exception:
            failure = (CannotMatch, NOT_SEARCHED)
        text = None  # what the caller gave may hold a value: no frame that raises keeps it
        self.failed = failure[0]
        try:
            self.close()
        except CannotMatch:
            pass  # the failure that ended the ask is the one told
        raise failure[0](failure[1])

    def _ask(self, text: str | bytes) -> list[Hit]:
        if self._search is None:
            raise _Stop(CannotMatch, ENDED)
        if isinstance(text, (bytes, bytearray, memoryview)):
            text = bytes(text)
            if len(text) > MOST_TEXT:
                raise _Stop(TooLong, TOO_LONG)
            text = text.decode("latin-1")
        elif not isinstance(text, str):
            raise _Stop(CannotMatch, NOT_TEXT)
        if len(text) > MOST_TEXT:
            raise _Stop(TooLong, TOO_LONG)
        deadline = min(_clock() + MOST_SECONDS, self._until)

        def on_time() -> None:
            if _clock() > deadline:
                raise _Stop(TooSlow, TOO_SLOW)

        on_time()
        if self._search.empty:
            return []
        hits = self._search.find(text, on_time)
        if hits and self._found is None:  # kept at close: nothing else is done now that would not be done anyway
            self._found = (sorted({hit.name for hit in hits}), self.place if isinstance(self.place, str) else "")
        return hits


# ── who may let the Vault go on ───────────────────────────────────────────────────────────


class OwnerPress:
    """The Owner's press: on "Let it go on" on the Vault's page, the only thing `Vault.go_on` takes; on marking a
    saved login for Mail (brief 214), the only thing `Vault.mark_for_mail` takes. The press is known by the door
    that serves the page (refusing any caller below Medium, `dashboard/plugin_api.py`), and that door is not built:
    its brief adds it with its drawing. Until then nothing in the add-on can make one, so every call of either is
    refused. Code inside the add-on's process could still forge one: no wall against it."""

    def __init__(self, *_given: object) -> None:
        raise VaultRefused(NO_PRESS)


# ── the Vault ─────────────────────────────────────────────────────────────────────────────────


class Vault:
    """The Vault of the data folder the store is in."""

    def __init__(self, store: BrainStore, *, now: Callable[[], str] = utc_now) -> None:
        self._store = store
        self._now = now
        self._folder = Path(store.folder) / FOLDER

    @property
    def folder(self) -> Path:
        return self._folder

    # ── the folder and its files ──────────────────────────────────────────────

    def _ready(self) -> None:
        """The folder exists and Low is refused it, or nothing is written."""
        _ready(self._folder)

    def _place(self, name: str, file: object) -> Path:
        """Where an entry's file is: inside the Vault's own folder, under a name `add` made (`_own_file`). Refused
        otherwise (`FILE_NOT_OWN`), before anything is read, written or deleted."""
        own = _own_file(file)
        if own is None:
            raise Unreadable(FILE_NOT_OWN.format(name=_shown(name)))
        return self._folder / own

    def _write(self, name: str, file: str, payload: dict) -> None:
        """Protect `payload` and keep it as `file`, made inside the folder so it takes the folder's label.
        Afterwards Low must be refused it, or the file is removed and the write refused."""
        target = self._place(name, file)
        blob = _crypt(json.dumps(payload).encode("utf-8"), protect=True)
        self._ready()
        temporary = self._folder / f"{target.name}.{secrets.token_hex(4)}.new"
        try:
            with open(temporary, "xb") as out:
                out.write(blob)
                out.flush()
                os.fsync(out.fileno())
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
        if not _shut(self._folder):
            target.unlink(missing_ok=True)
            raise NotSafe(NOT_SAFE)

    def _read(self, name: str, file: str) -> dict:
        place = self._place(name, file)
        try:
            payload = json.loads(_crypt(place.read_bytes(), protect=False).decode("utf-8"))
        except (OSError, ValueError):
            raise Unreadable(UNREADABLE.format(name=name)) from None
        if not isinstance(payload, dict) or not isinstance(payload.get("value"), str):
            raise Unreadable(UNREADABLE.format(name=name))
        return payload

    # ── the rows ──────────────────────────────────────────────────────────────

    def _row(self, word: str) -> tuple:
        """(id, name, kind, host, command_name, file) of the entry named `word`, by its name or its command name."""
        if not isinstance(word, str) or not word.strip():
            raise NotFound("Say which entry of the Vault.")
        word = " ".join(word.strip().lstrip("$").split())
        columns = "SELECT id, name, kind, host, command_name, file FROM vault_entries WHERE "
        # By its name first, then by its command name. `add` refuses a name that is another entry's command name,
        # so the two never point at two entries.
        rows = (self._store.read(columns + "name = ? COLLATE NOCASE", (word,))
                or self._store.read(columns + "command_name = ?", (word.upper(),)))
        if not rows:
            raise NotFound(f"There is nothing named “{_shown(word)}” in the Vault.")
        return rows[0]

    def _entry(self, row: tuple) -> Entry:
        entry_id, name, kind, host, command, _file = row[:6]
        chosen = self._store.read("SELECT workspace_id FROM vault_chosen WHERE entry_id = ? ORDER BY workspace_id",
                                  (entry_id,))
        yeses = self._store.read("SELECT agent_id FROM vault_yes WHERE entry_id = ? ORDER BY agent_id", (entry_id,))
        added, changed = self._store.read("SELECT added_at, changed_at FROM vault_entries WHERE id = ?", (entry_id,))[0]
        return Entry(name=name, kind=kind, host=host, command_name=command,
                     workspace_ids=tuple(one for (one,) in chosen), yes_agents=tuple(one for (one,) in yeses),
                     added_at=added, changed_at=changed)

    @staticmethod
    def _details(kind: str, value: object, host: object, username: object) -> tuple[str | None, dict]:
        if kind not in KINDS:
            raise VaultRefused("An entry is a key, a password or a saved login.")
        payload = {"value": _checked_value(value), "kind": kind}  # what it is, beside the value (brief 224)
        if kind == "key":
            kept_host = checked_host(host) if host not in (None, "") else None
            if kept_host:  # the site a key goes to, inside its protected file: never only a row of the store (review 217)
                payload["host"] = kept_host
        elif kind == "login":
            kept_host = checked_host(host)
            payload["username"] = _checked_username(username)
            payload["host"] = kept_host  # where it may be typed, inside its protected file (brief 224)
        else:
            if host not in (None, ""):
                raise VaultRefused("A password is not tied to a site. Keep it as a saved login instead.")
            kept_host = None
        return kept_host, payload

    # ── what the Owner does ───────────────────────────────────────────────────

    def add(self, name: str, kind: str, value: str, *, host: str | None = None, username: str | None = None) -> Entry:
        """Keep a new value under a name: a key (with the one host it is for, if any), a password, or a saved
        login (with its site and the name signed in with)."""
        name = _checked_name(name)
        kept_host, payload = self._details(kind, value, host, username)
        command, file, now = command_name(name), secrets.token_hex(16) + _SUFFIX, self._now()

        def work(db: sqlite3.Connection) -> None:
            same = db.execute(
                "SELECT name FROM vault_entries WHERE name = ? COLLATE NOCASE OR command_name = ? OR command_name = ?"
                " OR upper(name) = ?", (name, command, name.upper(), command)).fetchone()
            if same:
                raise VaultRefused(f"“{same[0]}” is already in the Vault under a name Agents would write the same way. "
                                   "Choose another name.")
            db.execute("INSERT INTO vault_entries (name, command_name, kind, host, file, added_at, changed_at)"
                       " VALUES (?, ?, ?, ?, ?, ?, ?)", (name, command, kind, kept_host, file, now, now))
            self._write(name, file, payload)

        try:
            self._store.write(work)
        except BaseException:
            self._place(name, file).unlink(missing_ok=True)
            raise
        return self.entry(name)

    def change(self, name: str, value: str, *, host: str | None = None, username: str | None = None) -> Entry:
        """Replace the value (and the host, site or sign-in name) of an entry. Its kind, its old site and its old
        sign-in name are read from its protected file, never the store's row (brief 224). Its Workspaces stay; a saved
        login keeps its first-use yeses and its Mail mark only while the site in its file and its sign-in name both
        stay (a login of before, with no site in its file, loses them at its first Change). A key given no host keeps
        the site in its protected file; an empty host takes its site away."""
        entry_id, kept_name, row_kind, _host, _command, file = self._row(name)
        try:
            old = self._read(kept_name, file)
        except VaultRefused:
            old = {}  # unreadable: typed again whole, nothing carried over
        kind = _file_kind(old, row_kind) or row_kind
        if kind == "key" and host is None:  # only the value typed: the key keeps its file's site, never the row's
            host = _site_in(old, "key")
        kept_host, payload = self._details(kind, value, host, username)
        old_site = _site_in(old, "login") if kind == "login" else None
        same_login = old_site is not None and kept_host == old_site and old.get("username") == payload["username"]
        if same_login and "mail" in old:
            # The Owner's mark for Mail was his press for this site and this sign-in name: carried over as it is while
            # both stay; with either changed it is taken off, and the Owner marks again.
            payload["mail"] = old["mail"]
        now = self._now()

        def work(db: sqlite3.Connection) -> None:
            db.execute("UPDATE vault_entries SET kind = ?, host = ?, changed_at = ? WHERE id = ?",
                       (kind, kept_host, now, entry_id))
            if kind == "login" and not same_login:
                db.execute("DELETE FROM vault_yes WHERE entry_id = ?", (entry_id,))
            self._write(kept_name, file, payload)

        self._store.write(work)
        return self.entry(kept_name)

    def remove(self, name: str) -> None:
        """Forget an entry: its file, its Workspaces and its yeses. A row that names a file not the Vault's own
        (`_own_file`) is forgotten and no file is deleted: Remove is the Owner's way out of such a row."""
        entry_id, _name, _kind, _host, _command, file = self._row(name)
        own = _own_file(file)

        def work(db: sqlite3.Connection) -> None:
            for table, column in (("vault_chosen", "entry_id"), ("vault_yes", "entry_id"), ("vault_entries", "id")):
                db.execute(f"DELETE FROM {table} WHERE {column} = ?", (entry_id,))
            if own is not None:
                (self._folder / own).unlink(missing_ok=True)

        self._store.write(work)

    def entries(self) -> list[Entry]:
        """Every entry, by name: never a value."""
        rows = self._store.read("SELECT id, name, kind, host, command_name, file FROM vault_entries ORDER BY name")
        return [self._entry(row) for row in rows]

    def entry(self, name: str) -> Entry:
        return self._entry(self._row(name))

    def entries_shown(self) -> list[Entry]:
        """Every entry as the Vault's page shows it and its "Change" form starts from: its kind and its site read
        from its protected file, never the store's row's (review 217 round 2, brief 224). A file with no site (a
        login of before) or that cannot be read shows none, so the form starts empty. Reads every file: for the
        page only, never a hook."""
        rows = self._store.read("SELECT id, name, kind, host, command_name, file FROM vault_entries ORDER BY name")
        return [self._shown_entry(row) for row in rows]

    def _shown_entry(self, row: tuple) -> Entry:
        try:
            payload = self._read(row[1], row[5])
        except VaultRefused:
            payload = {}
        kind = _file_kind(payload, row[2]) or row[2]
        return replace(self._entry(row), kind=kind, host=_site_in(payload, kind))

    # ── names chosen per Workspace ────────────────────────────────────────────

    def _workspace_exists(self, workspace_id: object) -> int:
        if isinstance(workspace_id, bool) or not isinstance(workspace_id, int):
            raise NotFound("Say which Workspace.")
        if not self._store.read("SELECT 1 FROM workspaces WHERE id = ?", (workspace_id,)):
            raise NotFound("That Workspace does not exist.")
        return workspace_id

    def choose(self, workspace_id: int, names: list[str]) -> list[str]:
        """The names an Agent working in this Workspace may use, all of them at once."""
        workspace_id = self._workspace_exists(workspace_id)
        if not isinstance(names, list) or not all(isinstance(one, str) for one in names):
            raise VaultRefused("Give the names as a list.")
        ids = sorted({self._row(one)[0] for one in names})

        def work(db: sqlite3.Connection) -> None:
            db.execute("DELETE FROM vault_chosen WHERE workspace_id = ?", (workspace_id,))
            db.executemany("INSERT INTO vault_chosen (entry_id, workspace_id) VALUES (?, ?)",
                           [(one, workspace_id) for one in ids])

        self._store.write(work)
        return self.chosen(workspace_id)

    def chosen(self, workspace_id: int) -> list[str]:
        return [name for (name,) in self._store.read(
            "SELECT e.name FROM vault_entries e JOIN vault_chosen c ON c.entry_id = e.id WHERE c.workspace_id = ?"
            " ORDER BY e.name", (workspace_id,))]

    def check(self, name: str, workspace_id: int) -> Entry:
        """The entry, if its name is chosen for the Workspace. Refused otherwise, with the names that are."""
        workspace_id = self._workspace_exists(workspace_id)
        try:
            row = self._row(name)
        except LookupError:
            raise NotChosen(_shown(name), self.chosen(workspace_id)) from None
        if not self._store.read("SELECT 1 FROM vault_chosen WHERE entry_id = ? AND workspace_id = ?",
                                (row[0], workspace_id)):
            raise NotChosen(row[1], self.chosen(workspace_id))
        return self._entry(row)

    # ── the first-use yes of a saved login, per Agent ─────────────────────────

    def _login(self, name: str) -> tuple:
        row = self._row(name)
        if row[2] != "login":
            raise VaultRefused(f"“{row[1]}” is not a saved login.")
        return row

    def keep_yes(self, name: str, agent_id: str) -> None:
        """The Owner said yes to this Agent's first use of this saved login: it is not asked again."""
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise VaultRefused("Say which Agent.")
        entry_id = self._login(name)[0]
        self._store.write(lambda db: db.execute(
            "INSERT OR REPLACE INTO vault_yes (entry_id, agent_id, given_at) VALUES (?, ?, ?)",
            (entry_id, agent_id.strip(), self._now())))

    def take_back_yes(self, name: str, agent_id: str) -> None:
        """The next use of this saved login by this Agent asks again."""
        entry_id = self._login(name)[0]
        self._store.write(lambda db: db.execute("DELETE FROM vault_yes WHERE entry_id = ? AND agent_id = ?",
                                                (entry_id, str(agent_id).strip())))

    def has_yes(self, name: str, agent_id: str) -> bool:
        entry_id = self._login(name)[0]
        return bool(self._store.read("SELECT 1 FROM vault_yes WHERE entry_id = ? AND agent_id = ?",
                                     (entry_id, str(agent_id).strip())))

    # ── the four ways a value leaves the Vault ────────────────────────────────
    #
    # Each asks Windows first whether a program at Low is still refused the folder and every file in it, and hands
    # out nothing when it is not. The answer is not kept: a label lost a moment ago is seen at the next call.

    def _still_shut(self) -> None:
        # No folder yet holds no value: the lookup that follows says the name is not in the Vault.
        if self._folder.exists() and not _shut(self._folder):
            raise NotSafe(LEFT_OPEN)

    def for_secret_source(self, name: str) -> str:
        """A key, for the engine's secret source (phase 7): engine keys belong to no Workspace. A key by its file
        (`_file_kind`), not only by its row. Counted before it leaves (`_handed`), as "secret source" under its
        command name."""

        def work() -> str:
            kept_name, payload = self._key(name)
            self._count(kept_name, command_name(kept_name), "secret source")
            return payload["value"]

        return self._handing(work)

    def is_same_key(self, name: str, value: str) -> bool:
        """Whether the key kept under `name` is exactly `value`; never the value itself. Joyfillia's own look at an
        Agent's old file (`vault_keys.Keys.leftovers`, its one caller) takes a line out only when it holds the Vault's
        key. Nothing leaves the add-on, so nothing is counted or written, and a store held by another writer changes
        nothing in the answer (brief 227). Refused as `for_secret_source` refuses."""

        def work() -> bool:
            _kept_name, payload = self._key(name)
            return _same_value(payload["value"], value)

        return self._handing(work)

    def _key(self, name: str) -> tuple[str, dict]:
        """An engine key's kept name and its protected file, read: a key by its row and by its file (`_file_kind`)."""
        self._still_shut()
        _id, kept_name, kind, _host, _command, file = self._row(name)
        if kind != "key":
            raise _Stop(VaultRefused, f"“{kept_name}” is not a key.")
        payload = self._read(kept_name, file)
        if _file_kind(payload, kind) != "key":  # a password's or a login's file under a row that says key
            raise _Stop(VaultRefused, f"“{kept_name}” is not a key.")
        return kept_name, payload

    def for_command(self, name: str, workspace_id: int) -> dict[str, str]:
        """A key or a password, for one command's environment (phase 8), under its command name, if the name is
        chosen for the Workspace. Never a saved login, by its row or by its file. Counted before it leaves
        (`_handed`). Whether the command may have it is the guard's to ask first."""

        def work() -> dict[str, str]:
            self._still_shut()
            entry = self.check(name, workspace_id)
            if entry.kind == "login":
                raise _Stop(VaultRefused, LOGIN_TO_COMMAND.format(name=entry.name))
            _id, kept_name, _kind, _host, _command, file = self._row(entry.name)
            command = command_name(kept_name)  # made from the name, never the row's column
            payload = self._read(kept_name, file)
            if _signs_in(payload):  # a login's file under a row that says otherwise
                raise _Stop(VaultRefused, LOGIN_TO_COMMAND.format(name=kept_name))
            self._count(kept_name, command, "command")
            return {command: payload["value"]}

        return self._handing(work)

    def for_page_field(self, name: str, workspace_id: int, page: str) -> SavedLogin:
        """A saved login, for its own site's page (phase 13), if the name is chosen for the Workspace and the page is
        `on_site` of the site kept in the login's protected file, over https on its standard port. The site, the
        sign-in name and the value come from one read of the file; the store's row only says which file. A login whose
        file holds no site (saved before brief 224) is typed nowhere until the Owner presses Change on it. Counted
        before it leaves (`_handed`). Whether the Agent asks first is the guard's."""

        def work() -> SavedLogin:
            self._still_shut()
            entry = self.check(name, workspace_id)
            if entry.kind != "login":
                raise _Stop(VaultRefused, f"“{entry.name}” is not a saved login.")
            _id, kept_name, _kind, _host, _command, file = self._row(entry.name)
            payload = self._read(kept_name, file)
            if not _signs_in(payload):  # a key's or a password's file under a row that says login
                raise _Stop(VaultRefused, f"“{kept_name}” is not a saved login.")
            site = _site_in(payload, "login")
            if site is None:
                raise _Stop(VaultRefused, LOGIN_WITHOUT_SITE.format(name=kept_name))
            if not on_site(_page_site(page), site):
                raise _Stop(VaultRefused, f"“{kept_name}” is typed only into https://{site}, so not into this page.")
            self._count(kept_name, site, "page")
            return SavedLogin(site=site, username=payload["username"], password=payload["value"])

        return self._handing(work)

    def for_mail(self, name: str, host: str) -> SavedLogin:
        """A saved login, for Mail's own server signing in to `host` (brief 214): handed over only when `host` is one
        of the mail hosts the Owner marked for it (`mark_for_mail`). The mark, the sign-in name and the value come
        from one read of the entry's protected file; the store's row only says which file. Counted before it
        leaves (`_handed`). Every refusal is `MAIL_REFUSED` (a folder Low could read again is `LEFT_OPEN`, said
        before any name is looked at). Mail's server is the one caller, with its own account's name and hosts."""
        self._still_shut()

        def work() -> SavedLogin:
            _id, kept_name, _kind, _host, _command, file = self._row(name)
            payload = self._read(kept_name, file)
            marked = [one for one in _marked(payload) if on_site(host, one)]
            if not marked:
                raise VaultRefused(MAIL_REFUSED)
            self._count(kept_name, marked[0], "mail")
            return SavedLogin(site=marked[0], username=payload["username"], password=payload["value"])

        return self._handing(work, every=MAIL_REFUSED)

    @staticmethod
    def _handing(work: Callable[[], object], *, every: str | None = None):
        """One hand-over: `work`'s answer, or its refusal raised afresh from this frame, which never holds the value
        (no cause, no context, no frame of `work` in its traceback). Only the Vault's own sentences are said: a
        `_Stop` raised by a hand-over, the Vault's own kinds (`NotFound`, `NotChosen`, `Unreadable`) and a `NotSafe`
        in one of its fixed sentences; or `every`, when the hand-over has one sentence for all. Anything else, a
        `VaultRefused` or a `LookupError` of other words included, is `NOT_HANDED`, its own words unsaid."""
        refusal = None
        try:
            return work()
        except _Stop as stop:
            refusal = VaultRefused(every) if every else stop.kind(stop.sentence)
        except Exception as error:
            if every:
                refusal = VaultRefused(every)
            elif (type(error) in (NotFound, NotChosen, Unreadable)
                  or (type(error) is NotSafe and str(error) in (LEFT_OPEN, NOT_SAFE, ONLY_WINDOWS, NOT_PROTECTED))):
                refusal = error.with_traceback(None)  # its words name no value; what it was raised from is dropped
                refusal.__cause__ = refusal.__context__ = None
                refusal.__suppress_context__ = False
            else:
                refusal = VaultRefused(NOT_HANDED)
        raise refusal

    def _count(self, name: str, where: str, to: str) -> None:
        """`_handed`, or the hand-over is refused (`NOT_COUNTED`): none leaves uncounted."""
        try:
            self._handed(name, where, to)
        except Exception:
            raise _Stop(NotCounted, NOT_COUNTED) from None

    def _handed(self, name: str, host: str, to: str) -> None:
        """One hand-over counted in the store, per name, host, to whom and day, with the last time; never the value.
        The newest `MOST_HANDED_ROWS` rows are kept. Another writer holding the store is waited for until
        `MOST_SECONDS` by the Vault's clock, then the hand-over is refused: none leaves uncounted."""
        now = self._now()

        row = (name, host, to, now[:10])

        def work(db: sqlite3.Connection) -> None:
            db.execute("INSERT INTO vault_handed (name, host, handed_to, day, times, last_at) VALUES (?, ?, ?, ?, 1, ?)"
                       " ON CONFLICT (name, host, handed_to, day) DO UPDATE SET times = times + 1,"
                       " last_at = excluded.last_at", (*row, now))
            # Kept: this hand-over's row, and the newest others by the order they were written (`rowid`), never by a
            # day a writer of the store could set ahead (review 225).
            mine = "name = ? AND host = ? AND handed_to = ? AND day = ?"
            db.execute(f"DELETE FROM vault_handed WHERE NOT ({mine}) AND rowid NOT IN (SELECT rowid FROM vault_handed"
                       f" WHERE NOT ({mine}) ORDER BY rowid DESC LIMIT ?)", (*row, *row, MOST_HANDED_ROWS - 1))
            if not db.execute("SELECT 1 FROM vault_handed WHERE name = ? AND host = ? AND handed_to = ? AND day = ?"
                              " AND last_at = ?", (*row, now)).fetchone():
                raise _Stop(NotCounted, NOT_COUNTED)  # read back in the same write: a count the store skipped

        self._store.write_within(work, MOST_SECONDS, clock=lambda: _clock(), sleep=lambda wait: _sleep(wait))

    def handed(self) -> list[dict]:
        """The record of hand-overs, the newest first: name, host, to whom, day, how many times, the last. Never a
        value. Read by nobody yet (the Vault's page and Health wait for their design)."""
        rows = self._store.read("SELECT name, host, handed_to, day, times, last_at FROM vault_handed"
                                " ORDER BY day DESC, last_at DESC, name, host")
        return [{"name": name, "host": host, "to": to, "day": day, "times": times, "last": last}
                for name, host, to, day, times, last in rows]

    def mark_for_mail(self, name: str, hosts: list[str], *, press: OwnerPress) -> list[str]:
        """The Owner's press: the saved login goes to Mail for these one or two exact mail hosts (reading and
        sending), kept in its protected file beside the value; an empty list takes the mark off. Refused for
        anything but an `OwnerPress`, which nothing makes yet: the Mail row of Connected apps, with its drawing,
        brings the press."""
        if type(press) is not OwnerPress:  # a kind of press made elsewhere is no press
            raise VaultRefused(NO_PRESS)
        if not isinstance(hosts, list) or len(hosts) > MOST_MAIL_HOSTS:
            raise VaultRefused(MAIL_HOSTS)
        kept = []
        for one in hosts:
            host = _whole_host(one)
            if host is None:
                raise VaultRefused(MAIL_HOSTS)
            if host not in kept:
                kept.append(host)
        _id, kept_name, _kind, _host, _command, file = self._login(name)

        def work(db: sqlite3.Connection) -> None:
            payload = self._read(kept_name, file)
            payload.pop("mail", None)
            if kept:
                payload["mail"] = kept
            self._write(kept_name, file, payload)

        self._store.write(work)
        return kept

    def for_plugin(self, name: str, workspace_id: int, address: str) -> str:
        """A key, for one request of an account plugin's box (stage 6, phase 8b), if the name is chosen for the
        Workspace, its file is a key's, and the request's address is `on_site` of the site kept with the key in its
        protected file, by the rule of a page's saved login (`_page_site`): https on its standard port. The site and
        the value come from one read of the file; the store's row only says which file, so an Agent that writes the
        store moves nothing (review 217). Counted before it leaves (`_handed`). Only the door asks, for the installed
        manifest's name; the box adds it as a header in the main process. Every refusal is `PLUGIN_REFUSED`, raised
        from a frame that holds no value."""

        def work() -> str:
            self._still_shut()
            entry = self.check(name, workspace_id)
            _id, kept_name, _kind, _host, _command, file = self._row(entry.name)
            payload = self._read(kept_name, file)
            site = _site_in(payload, "key")  # a key's file only: a password's holds no site, a login's a sign-in name
            if site is None or not on_site(_page_site(address), site):
                raise VaultRefused(PLUGIN_REFUSED)
            self._count(kept_name, site, "plugin")
            return payload["value"]

        return self._handing(work, every=PLUGIN_REFUSED)

    # ── whether a text holds a value (brief 187) ──────────────────────────────
    #
    # Every `CannotMatch` that leaves these calls is raised fresh, after the `except` that caught the cause, from
    # a frame that holds no value: no cause, no context, no frame of a reading in its traceback.

    def _read_search(self) -> _Search:
        """Every value's forms. Any entry that cannot be read refuses the whole search, never a search of the
        others alone; what was built is dropped first."""
        try:
            rows = self._store.read("SELECT id, name, file FROM vault_entries ORDER BY id")
        except Exception:
            raise _Stop(CannotMatch, LIST_UNREADABLE) from None
        search, failed, value = _Search(), None, None
        try:
            for _id, name, file in rows:
                try:
                    value = self._read(name, file)["value"]
                except Exception:
                    failed = name
                    break
                search.add(name, value)
                value = None
        except BaseException:
            search.forget()
            raise
        finally:
            value = None
        if failed is not None:
            search.forget()
            raise _Stop(CannotMatch, VALUE_UNREADABLE.format(name=_shown(failed)))
        return search

    def _open(self, caller: object) -> Asking:
        if not isinstance(caller, str) or caller not in CALLERS:
            raise _Stop(CannotMatch, NOT_A_CALLER)
        if self._stopped(caller):
            raise _Stop(Stopped, STOPPED)
        _count_ask(self._folder, caller)
        return Asking(self, caller, self._read_search())

    def asking(self, caller: str) -> Asking:
        """One ask by `caller` (one of CALLERS): counted once against MOST_ASKS this hour, the values read once.
        Call it with each text; close it when done (or use it in `with`). Raises `CannotMatch` (`Stopped`,
        `AskedTooOften`) when the caller may not ask, or when the list of entries, an entry's value (off Windows,
        any entry) or the record of finds cannot be read. A folder Low could read again (`LEFT_OPEN`) does not
        stop it: no value is handed out here."""
        failure = None
        try:
            return self._open(caller)
        except _Stop as stop:
            failure = (stop.kind, stop.sentence)
        except Exception:
            failure = (CannotMatch, LIST_UNREADABLE)
        raise failure[0](failure[1])

    def match(self, text: str | bytes, *, caller: str) -> list[Hit]:
        """One ask of one text: `asking(caller)(text)`, then closed."""
        failure, ask = None, None
        try:
            ask = self.asking(caller)
            return ask(text)
        except CannotMatch as error:
            failure = (type(error), str(error))
        finally:
            if ask is not None:
                ask.close()
        text = None
        raise failure[0](failure[1])

    # ── what was found, for the Owner ─────────────────────────────────────────

    def _stopped(self, caller: str) -> bool:
        """Whether the caller is stopped: MOST_FINDS finds since the last go on, or a record that is not whole.
        Never "clean" for a record not understood: missing, unreadable, not numbers, or gone backwards (a count
        set back, rows taken away: fewer rows than ids ever given, or a place file whose row is gone)."""
        try:
            row = self._store.read("SELECT finds, finds_at_go_on, told FROM vault_callers WHERE caller = ?", (caller,))
            kept = self._store.read("SELECT count(*) FROM vault_finds WHERE caller = ?", (caller,))[0][0]
            whole = self._whole()
        except _Stop:
            raise
        except Exception:
            raise _Stop(Stopped, FINDS_UNREADABLE) from None
        if not whole or len(row) != 1 or not all(type(one) is int for one in row[0]):
            raise _Stop(Stopped, NOT_WHOLE)
        finds, at_go_on, told = row[0]
        if not 0 <= at_go_on <= finds or kept != finds or told not in (0, 1):
            raise _Stop(Stopped, NOT_WHOLE)
        return finds - at_go_on >= MOST_FINDS

    def _missing_finds(self) -> set[int]:
        """The finds whose rows are gone: ids given (by the table's own sequence, which rows taken away leave as it
        was) or named by a place file in PLACES, with no row."""
        given = self._store.read("SELECT seq FROM sqlite_sequence WHERE name = 'vault_finds'")
        rows = {one for (one,) in self._store.read("SELECT id FROM vault_finds")}
        named = set()
        places = self._folder / PLACES
        if places.is_dir():
            for one in places.iterdir():
                if one.suffix != ".txt" or not one.stem.isdigit():
                    raise _Stop(Stopped, NOT_WHOLE)
                named.add(int(one.stem))
        high = max([given[0][0] if given else 0, *named, *rows])
        return set(range(1, high + 1)) - rows

    def _whole(self) -> bool:
        return not self._missing_finds()

    def _found_one(self, caller: str, entries: list[str], where: str) -> None:
        """One more ask that found something: counted, with its entries' names, in one transaction; its place kept
        in PLACES; the Owner told at the first find since the last go on."""

        def work(db: sqlite3.Connection) -> tuple[int, bool]:
            row = db.execute("SELECT finds, told FROM vault_callers WHERE caller = ?", (caller,)).fetchone()
            if row is None or type(row[0]) is not int:
                raise _Stop(Stopped, NOT_WHOLE)  # counted nowhere: the next ask is refused for it
            db.execute("UPDATE vault_callers SET finds = finds + 1, told = 1 WHERE caller = ?", (caller,))
            found = db.execute("INSERT INTO vault_finds (caller, found_at, entries) VALUES (?, ?, ?)",
                               (caller, self._now(), json.dumps(entries))).lastrowid
            return found, not row[1]

        try:
            found, tell = self._store.write(work)
        except _Stop:
            raise
        except Exception:
            raise _Stop(Stopped, FINDS_UNREADABLE) from None
        try:
            places = self._folder / PLACES
            places.mkdir(exist_ok=True)
            with open(places / f"{found}.txt", "x", encoding="utf-8", newline="\n") as out:
                out.write(_shown(where))
        except OSError:
            pass  # counted already: only the Owner's detail is lost
        if tell:
            try:
                from .inbox import Inbox

                Inbox(self._store).add_note("refused", TOLD_NOTE.format(what=_CALLER_WORDS.get(caller, caller)))
            except Exception:
                self._store.write(lambda db: db.execute("UPDATE vault_callers SET told = 0 WHERE caller = ?",
                                                        (caller,)))

    def finds(self) -> list[dict]:
        """What the Vault found, newest first, for the Owner's Vault page: caller, time, entry names, place. Never
        a value. No door shows it yet."""
        rows = self._store.read("SELECT id, caller, found_at, entries FROM vault_finds ORDER BY id DESC")
        listed = []
        for found, caller, at, entries in rows:
            try:
                where = (self._folder / PLACES / f"{found}.txt").read_text(encoding="utf-8")
            except OSError:
                where = ""
            listed.append({"caller": caller, "at": at, "entries": json.loads(entries), "where": where})
        return listed

    def go_on(self, caller: str, *, press: OwnerPress) -> None:
        """The Owner's press: the caller may ask again, its count set aside and the record made whole again (a row
        put back, with no names, for each find whose row was gone). Refused for anything but an `OwnerPress`, which
        nothing makes yet."""
        if type(press) is not OwnerPress:  # a kind of press made elsewhere is no press
            raise VaultRefused(NO_PRESS)
        if caller not in CALLERS:
            raise VaultRefused(NOT_A_CALLER)

        missing = self._missing_finds()

        def work(db: sqlite3.Connection) -> None:
            for found in sorted(missing):
                db.execute("INSERT OR IGNORE INTO vault_finds (id, caller, found_at, entries) VALUES (?, ?, ?, '[]')",
                           (found, caller, self._now()))
            kept = db.execute("SELECT count(*) FROM vault_finds WHERE caller = ?", (caller,)).fetchone()[0]
            db.execute("INSERT OR REPLACE INTO vault_callers (caller, finds, finds_at_go_on, told) VALUES (?, ?, ?, 0)",
                       (caller, kept, kept))

        self._store.write(work)

    def workroom(self) -> Path:
        """A new empty folder inside the Vault's folder, for what may not be watched while it is built: a program
        at Low cannot list or read it (the folder's label, checked on Windows) and the guard refuses every Agent's
        tool there (`tool_refusal`). The caller moves out what is whole and removes the rest."""
        try:
            if system.is_windows():
                self._ready()
            else:
                self._folder.mkdir(parents=True, exist_ok=True)
            room = self._folder / WORKROOM / secrets.token_hex(8)
            room.mkdir(parents=True)
        except Exception:
            raise VaultRefused(NO_WORKROOM) from None
        if system.is_windows() and not _shut(self._folder):
            shutil.rmtree(room, ignore_errors=True)
            raise VaultRefused(NO_WORKROOM)
        return room
