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

Names, kinds, hosts, the names chosen for each Workspace and the first-use yeses are rows of the store; a
value never is. A value leaves this module through three calls only: `for_secret_source` (the engine's
secret source, stage 5 phase 7), `for_command` (one command's environment, phase 8) and `for_page_field`
(a field of a page in Joyfillia's browser, phase 13). Nothing here writes a value to a log, the store, an
error or an answer.

Whether a text holds a value is asked of `Vault.match` (brief 187), which answers only an entry's name and a
place in the caller's own text. It is the one search for Vault values in the add-on: no other module is handed a
value to look for it.
"""

from __future__ import annotations

import base64
import bisect
import ipaddress
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import unicodedata
from collections import deque
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import quote, quote_plus, urlsplit

from . import folder as folder_rules
from . import low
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

NOT_SAFE = ("The Vault's folder could not be shut to Agents' programs, so nothing was kept. Nothing an Agent "
            "runs can read it now either.")
ONLY_WINDOWS = "The Vault keeps values with Windows' own protection, so it works only on Windows."
UNREADABLE = "The value of “{name}” could not be read. Use “Change” to type it again."
LEFT_OPEN = ("The Vault's folder can be read by Agents' programs again (its protection was lost, as a copy or a restore "
             "of the data folder can do), so no value was handed out. Joyfillia shuts it again the next time you add "
             "or change a value in the Vault.")
_SHOWN_NAME = 64
"""A name the caller gave is written back at most this long, without control signs."""


def _shown(word: object) -> str:
    """A name someone gave, as it may be written back: plain signs only, cut short."""
    plain = "".join(sign for sign in str(word) if not unicodedata.category(sign).startswith("C")).strip()
    return plain if len(plain) <= _SHOWN_NAME else plain[:_SHOWN_NAME] + "…"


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
    """A saved login, for a page field on its own site only. The password is left out of its printed form."""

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
    """The site of a page a saved login may be typed into: https only, on its standard port. None otherwise."""
    if not isinstance(page, str):
        return None
    try:
        parts = urlsplit(page.strip())
        if parts.scheme != "https" or parts.port not in (None, 443):
            return None
    except ValueError:
        return None
    return _host_of(page)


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
    return None


# ── Windows' data protection, for the Owner's user ────────────────────────────────────────────


def _crypt(data: bytes, *, protect: bool) -> bytes:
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
    entropy = ctypes.create_string_buffer(_ENTROPY, len(_ENTROPY))
    inward = Blob(len(data), ctypes.cast(given, ctypes.POINTER(ctypes.c_char)))
    salt = Blob(len(_ENTROPY), ctypes.cast(entropy, ctypes.POINTER(ctypes.c_char)))
    out = Blob()
    # CRYPTPROTECT_UI_FORBIDDEN; for the user, never for the whole machine.
    if not call(ctypes.byref(inward), None, ctypes.byref(salt), None, None, 0x1, ctypes.byref(out)):
        ctypes.memset(given, 0, len(data))
        raise NotSafe("Windows would not protect the value, so nothing was kept.")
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


# ── whether a text holds a value: the one search (brief 187) ──────────────────────────────────
#
# `Vault.match` answers where a value stands in a text the caller already holds, as an entry's name and a place,
# and nothing else. It makes each value's other forms here, so no caller is handed a value to search for.
#
# Searched, each form alone: the value as written; its UTF-8 and UTF-16 (both orders) bytes, read one letter per
# byte (a text given as bytes is read so); base64 and URL-safe base64 after 0, 1 or 2 other bytes, followed by
# more or at the end (with and without `=`); hex in either case; percent-encoded (either case, `+` for a space);
# JSON-escaped (ASCII or not, with `\/` or `/`); reversed. Whitespace (any number of spaces, tabs and line
# breaks, anywhere) is taken out of the text and of the value before every search but that of a short value as
# written, so a value broken over lines or spaced out is found.
#
# Not searched, by this design: a form of a form (base64 of UTF-16, hex of a reversed value, base64 twice; the
# callers read UTF-16 and base64 themselves and ask about what they decode); a value in other letter case;
# other escapes (`\n` written as two signs, HTML entities, quoted-printable, `\x` escapes); whitespace inside
# UTF-16 bytes; a value shorter than PART split by whitespace (it would match ordinary words run together), or
# in an encoded form shorter than SHORTEST_ENCODED signs.

PART = 16
"""A run of this many letters of a value (in a form: as many as code them, `_RUNS`) is a hit: half the shortest
common key (32 hex digits), and long enough that no run of ordinary words equals one of a key."""
SHORTEST_ENCODED = 8
"""A value shorter than PART is found whole only: as written, standing alone (not inside a longer run of letters
and digits); in an encoded form (UTF-16, hex, base64), anywhere, when that form is this long or longer."""
MOST_TEXT = 64 * 1024 * 1024
"""The most letters (or bytes) one ask may hold: above the key check's biggest piece and `cloud_pack`'s biggest
file. More: refused, never cut."""
MOST_SECONDS = 20.0
"""The longest one ask may take, by `_clock`. Past it: refused. The clock is read between steps, so one step (a
single search of a regular expression over the whole text) may run past it before the refusal."""
MOST_ASKS = 20_000
"""Asks per caller, per data folder, per minute: a package of 20,000 files asks about ten times a file within
its thirty minutes."""
MOST_FINDS = 60
"""Asks that found something, per caller, per data folder, per minute. An oracle learns one letter per find; a
real leak is refused at its first."""
CALLERS = frozenset({"cloud_pack"})
"""The modules that may ask, by name. The call is Python inside the add-on's process: no door, tool or page reaches
it (`test_vault_match.py` reads every module for that). A new caller is a new name here, and a review."""

_RUNS = {"plain": PART, "utf16": 2 * PART, "hex": 2 * PART, "base64": PART * 4 // 3 - 4}
"""The length of a hit in each kind of form. base64: the groups of four that lie wholly inside PART letters."""
_GRAM = 8
_STRIDE = PART - _GRAM + 1
"""Every _STRIDE-th place of the text is looked up as a gram of _GRAM letters: a run of PART holds one whole."""
_CHUNK = _STRIDE * 100_000
_CHECK_EVERY = 512
_URL_SAFE = str.maketrans("+/", "-_")
_WHITESPACE = re.compile(r"\s+")

NOT_A_CALLER = "Only a part of Joyfillia named for it may ask the Vault whether a text holds one of its values."
NOT_TEXT = "The Vault searches letters or bytes only, so this was not searched."
TOO_LONG = "The text is longer than the Vault searches at once, so it was not searched."
TOO_SLOW = "Searching the text for the Vault's values took too long, so it was not taken as holding none."
TOO_OFTEN = "The Vault was asked too often in a minute, so this was not searched. Try again in a minute."
LIST_UNREADABLE = "The Vault's list of entries could not be read, so the text was not taken as holding none."
VALUE_UNREADABLE = "The value of “{name}” could not be read, so the text was not taken as holding none."

_clock: Callable[[], float] = time.monotonic
"""The clock of `match`'s bounds and limits. A test holds it."""
_ASKED: dict[tuple[str, str], tuple[deque, deque]] = {}
"""Per (Vault folder, caller): when it asked, and when an ask found something, within the last minute."""
_ASKED_LOCK = threading.Lock()


class CannotMatch(VaultRefused):
    """The Vault could not say whether the text holds a value. Never an answer of "none"; never a value in it."""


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
        words |= {encoded, re.sub(r"%[0-9A-F]{2}", lambda found: found.group().lower(), encoded)}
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


class _Search:
    """The forms of every value of one reading of the Vault, ready to search a text with. Never printed."""

    def __init__(self, values: list[tuple[str, str]]) -> None:
        self.empty = not values
        self.windows: dict[int, dict[str, str]] = {}
        """For each length of a hit, every stretch of that length of every form, and whose it is."""
        self.grams: dict[str, set[int]] = {}
        """Every _GRAM letters of every form, and the lengths of hit of the forms they are in."""
        alone: dict[str, str] = {}
        squeezed_whole: dict[str, str] = {}
        for name, value in values:
            short = len(value) < PART
            for text, kind, words in _value_forms(value):
                if short and words:
                    alone.setdefault(text, name)
                    continue
                text = _WHITESPACE.sub("", text)
                if short or len(text) < PART:
                    if len(text) >= SHORTEST_ENCODED:
                        squeezed_whole.setdefault(text, name)
                    continue
                self._index(text, min(_RUNS[kind], len(text)), name)
        self.alone = self._pattern(alone)
        self.whole = self._pattern(squeezed_whole)
        self.alone_names, self.whole_names = alone, squeezed_whole
        self.longest = max(map(len, [*alone, *squeezed_whole, ""])) + 1

    def __repr__(self) -> str:
        return "<the Vault's search>"

    def _index(self, form: str, run: int, entry: str) -> None:
        windows = self.windows.setdefault(run, {})
        for at in range(len(form) - run + 1):
            windows.setdefault(form[at:at + run], entry)
        for at in range(len(form) - _GRAM + 1):
            self.grams.setdefault(form[at:at + _GRAM], set()).add(run)

    @staticmethod
    def _pattern(needles: dict[str, str]) -> re.Pattern | None:
        """One alternation of plain needles, longest first. Whether a find stands alone is asked after it: a
        look-behind in the pattern would cost the engine its fast scan for the first letters."""
        if not needles:
            return None
        return re.compile("|".join(re.escape(needle) for needle in sorted(needles, key=len, reverse=True)))


def _on_time(deadline: float) -> None:
    if _clock() > deadline:
        raise CannotMatch(TOO_SLOW)


def _word_sign(text: str, at: int) -> bool:
    return 0 <= at < len(text) and text[at].isalnum()


def _found_by(pattern: re.Pattern | None, names: dict[str, str], text: str, longest: int, deadline: float, *,
              standing_alone: bool = False) -> list[tuple[int, int, str]]:
    """Every place `pattern` matches in `text`, searched in chunks so the clock is read between them. With
    `standing_alone`, a find that begins or ends with a letter or digit counts only when no letter or digit
    stands beside it there; one that does not count is searched past by one letter, not by its length."""
    found: list[tuple[int, int, str]] = []
    if pattern is None:
        return found
    checked = 0
    for start in range(0, max(len(text), 1), _CHUNK):
        _on_time(deadline)
        end, stop = min(len(text), start + _CHUNK), min(len(text), start + _CHUNK + longest)
        at = start
        while at < end:
            one = pattern.search(text, at, stop)
            if one is None or one.start() >= end:
                break
            checked += 1
            if checked % _CHECK_EVERY == 0:
                _on_time(deadline)
            word = one.group()
            if standing_alone and ((word[0].isalnum() and _word_sign(text, one.start() - 1))
                                   or (word[-1].isalnum() and _word_sign(text, one.end()))):
                at = one.start() + 1
                continue
            found.append((one.start(), one.end(), names[word]))
            at = one.end()
    return found


def _runs(search: _Search, text: str, deadline: float) -> list[tuple[int, int, str]]:
    """Every run of a form in `text` at least as long as its form's hit. A run that long holds a whole gram of
    _GRAM letters at one of every _STRIDE places; at each such place whose gram is a form's, every stretch of a
    hit's length around it is looked up, and the first and last that are a form's are kept (together they cover
    the run there). The work at a place does not grow with the value, however often a gram repeats in it."""
    found: list[tuple[int, int, str]] = []
    last = len(text) - _GRAM + 1
    if last <= 0 or not search.grams:
        return found
    known = search.grams.keys()
    checked = 0
    for start in range(0, last, _CHUNK):
        _on_time(deadline)
        places = range(start, min(last, start + _CHUNK), _STRIDE)
        grams = [text[at:at + _GRAM] for at in places]
        common = known & set(grams)
        if not common:
            continue
        for at, gram in zip(places, grams):
            if gram not in common:
                continue
            checked += 1
            if checked % _CHECK_EVERY == 0:
                _on_time(deadline)
            for run in search.grams[gram]:
                windows, first, final = search.windows[run], None, None
                for begin in range(max(0, at + _GRAM - run), at + 1):
                    entry = windows.get(text[begin:begin + run])
                    if entry is not None:
                        final = (begin, begin + run, entry)
                        first = first or final
                if first is not None:
                    found += [first] if final is first else [first, final]
    return found


class _Squeezed:
    """A text with its whitespace taken out, and the way back to the places of the text."""

    def __init__(self, text: str) -> None:
        self.text = _WHITESPACE.sub("", text)
        self._original = text
        self._at: list[int] | None = None
        self._removed: list[int] = []

    def place(self, start: int, end: int) -> tuple[int, int]:
        if len(self.text) == len(self._original):
            return start, end
        if self._at is None:
            self._at, removed = [], 0
            for gap in _WHITESPACE.finditer(self._original):
                self._at.append(gap.start() - removed)
                removed += gap.end() - gap.start()
                self._removed.append(removed)

        def back(at: int) -> int:
            before = bisect.bisect_right(self._at, at) - 1
            return at + (self._removed[before] if before >= 0 else 0)

        return back(start), back(end - 1) + 1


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


def _asked(folder: Path, caller: str, now: float) -> tuple[deque, deque]:
    """Counts this ask against the caller's limits, or refuses it."""
    with _ASKED_LOCK:
        asks, finds = _ASKED.setdefault((str(folder), caller), (deque(), deque()))
        for times in (asks, finds):
            while times and times[0] <= now - 60:
                times.popleft()
        if len(asks) >= MOST_ASKS or len(finds) >= MOST_FINDS:
            raise CannotMatch(TOO_OFTEN)
        asks.append(now)
        return asks, finds


# ── the Vault ─────────────────────────────────────────────────────────────────────────────────


class Vault:
    """The Vault of the data folder the store is in."""

    def __init__(self, store: BrainStore, *, now: Callable[[], str] = utc_now) -> None:
        self._store = store
        self._now = now
        self._folder = Path(store.folder) / FOLDER
        self._search: _Search | None = None
        self._search_key: tuple | None = None

    @property
    def folder(self) -> Path:
        return self._folder

    # ── the folder and its files ──────────────────────────────────────────────

    def _ready(self) -> None:
        """The folder exists and Low is refused it, or nothing is written."""
        if os.name != "nt":
            raise NotSafe(ONLY_WINDOWS)
        self._folder.mkdir(parents=True, exist_ok=True)
        if not _shut(self._folder):
            try:
                low.shut_reads(self._folder)
            except Exception:
                pass
            if not _shut(self._folder):
                raise NotSafe(NOT_SAFE)

    def _write(self, file: str, payload: dict) -> None:
        """Protect `payload` and keep it as `file`, made inside the folder so it takes the folder's label.
        Afterwards Low must be refused it, or the file is removed and the write refused."""
        blob = _crypt(json.dumps(payload).encode("utf-8"), protect=True)
        self._ready()
        target, temporary = self._folder / file, self._folder / f"{file}.{secrets.token_hex(4)}.new"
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
        try:
            payload = json.loads(_crypt((self._folder / file).read_bytes(), protect=False).decode("utf-8"))
        except (OSError, ValueError):
            raise VaultRefused(UNREADABLE.format(name=name)) from None
        if not isinstance(payload, dict) or not isinstance(payload.get("value"), str):
            raise VaultRefused(UNREADABLE.format(name=name))
        return payload

    # ── the rows ──────────────────────────────────────────────────────────────

    def _row(self, word: str) -> tuple:
        """(id, name, kind, host, command_name, file) of the entry named `word`, by its name or its command name."""
        if not isinstance(word, str) or not word.strip():
            raise LookupError("Say which entry of the Vault.")
        word = " ".join(word.strip().lstrip("$").split())
        columns = "SELECT id, name, kind, host, command_name, file FROM vault_entries WHERE "
        # By its name first, then by its command name. `add` refuses a name that is another entry's command name,
        # so the two never point at two entries.
        rows = (self._store.read(columns + "name = ? COLLATE NOCASE", (word,))
                or self._store.read(columns + "command_name = ?", (word.upper(),)))
        if not rows:
            raise LookupError(f"There is nothing named “{_shown(word)}” in the Vault.")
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
        payload = {"value": _checked_value(value)}
        if kind == "key":
            kept_host = checked_host(host) if host not in (None, "") else None
        elif kind == "login":
            kept_host = checked_host(host)
            payload["username"] = _checked_username(username)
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
            self._write(file, payload)

        try:
            self._store.write(work)
        except BaseException:
            (self._folder / file).unlink(missing_ok=True)
            raise
        return self.entry(name)

    def change(self, name: str, value: str, *, host: str | None = None, username: str | None = None) -> Entry:
        """Replace the value (and the host, site or sign-in name) of an entry. Its Workspaces stay; a saved
        login moved to another site, or given another sign-in name, loses its first-use yeses."""
        entry_id, kept_name, kind, old_host, _command, file = self._row(name)
        kept_host, payload = self._details(kind, value, host, username)
        now = self._now()
        same_login = False
        if kind == "login" and kept_host == old_host:
            try:
                same_login = self._read(kept_name, file).get("username") == payload["username"]
            except VaultRefused:
                pass

        def work(db: sqlite3.Connection) -> None:
            db.execute("UPDATE vault_entries SET host = ?, changed_at = ? WHERE id = ?", (kept_host, now, entry_id))
            if kind == "login" and not same_login:
                db.execute("DELETE FROM vault_yes WHERE entry_id = ?", (entry_id,))
            self._write(file, payload)

        self._store.write(work)
        return self.entry(kept_name)

    def remove(self, name: str) -> None:
        """Forget an entry: its file, its Workspaces and its yeses."""
        entry_id, _name, _kind, _host, _command, file = self._row(name)

        def work(db: sqlite3.Connection) -> None:
            for table, column in (("vault_chosen", "entry_id"), ("vault_yes", "entry_id"), ("vault_entries", "id")):
                db.execute(f"DELETE FROM {table} WHERE {column} = ?", (entry_id,))
            (self._folder / file).unlink(missing_ok=True)

        self._store.write(work)

    def entries(self) -> list[Entry]:
        """Every entry, by name: never a value."""
        rows = self._store.read("SELECT id, name, kind, host, command_name, file FROM vault_entries ORDER BY name")
        return [self._entry(row) for row in rows]

    def entry(self, name: str) -> Entry:
        return self._entry(self._row(name))

    # ── names chosen per Workspace ────────────────────────────────────────────

    def _workspace_exists(self, workspace_id: object) -> int:
        if isinstance(workspace_id, bool) or not isinstance(workspace_id, int):
            raise LookupError("Say which Workspace.")
        if not self._store.read("SELECT 1 FROM workspaces WHERE id = ?", (workspace_id,)):
            raise LookupError("That Workspace does not exist.")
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

    # ── the three ways a value leaves the Vault ───────────────────────────────
    #
    # Each asks Windows first whether a program at Low is still refused the folder and every file in it, and hands
    # out nothing when it is not. The answer is not kept: a label lost a moment ago is seen at the next call.

    def _still_shut(self) -> None:
        # No folder yet holds no value: the lookup that follows says the name is not in the Vault.
        if self._folder.exists() and not _shut(self._folder):
            raise NotSafe(LEFT_OPEN)

    def for_secret_source(self, name: str) -> str:
        """A key, for the engine's secret source (phase 7): engine keys belong to no Workspace."""
        self._still_shut()
        _id, kept_name, kind, _host, _command, file = self._row(name)
        if kind != "key":
            raise VaultRefused(f"“{kept_name}” is not a key.")
        return self._read(kept_name, file)["value"]

    def for_command(self, name: str, workspace_id: int) -> dict[str, str]:
        """A key or a password, for one command's environment (phase 8), under its command name, if the name is
        chosen for the Workspace. Whether the command may have it is the guard's to ask first."""
        self._still_shut()
        entry = self.check(name, workspace_id)
        if entry.kind == "login":
            raise VaultRefused(f"“{entry.name}” is a saved login: it is typed into its site's page, never given to a command.")
        _id, kept_name, _kind, _host, command, file = self._row(entry.name)
        return {command: self._read(kept_name, file)["value"]}

    def for_page_field(self, name: str, workspace_id: int, page: str) -> SavedLogin:
        """A saved login, for its own site's page (phase 13), if the name is chosen for the Workspace and the
        page's site is exactly the one it was saved for, over https on its standard port. Whether the Agent asks
        first is the guard's."""
        self._still_shut()
        entry = self.check(name, workspace_id)
        if entry.kind != "login":
            raise VaultRefused(f"“{entry.name}” is not a saved login.")
        if _page_site(page) != entry.host:
            raise VaultRefused(f"“{entry.name}” is typed only into https://{entry.host}, so not into this page.")
        _id, kept_name, _kind, _host, _command, file = self._row(entry.name)
        payload = self._read(kept_name, file)
        return SavedLogin(site=entry.host, username=str(payload.get("username", "")), password=payload["value"])

    # ── whether a text holds a value (brief 187) ──────────────────────────────

    def _searchable(self) -> _Search:
        """Every value's forms, read again whenever an entry, its file or the list of entries has changed. Any
        entry that cannot be read refuses the whole search: never a search of the others alone."""
        try:
            rows = self._store.read("SELECT id, name, file, changed_at FROM vault_entries ORDER BY id")
        except Exception:
            raise CannotMatch(LIST_UNREADABLE) from None
        try:
            seen = tuple((*row, os.stat(self._folder / row[2]).st_mtime_ns) for row in rows)
        except (OSError, ValueError):
            seen = None  # a file not there is the reading's to refuse, by the entry's name
        if seen is not None and self._search is not None and self._search_key == seen:
            return self._search
        values = []
        for _id, name, file, _changed in rows:
            try:
                values.append((name, self._read(name, file)["value"]))
            except Exception:
                raise CannotMatch(VALUE_UNREADABLE.format(name=_shown(name))) from None
        self._search, self._search_key = _Search(values), seen
        return self._search

    def match(self, text: str | bytes, *, caller: str) -> list[Hit]:
        """Where a value kept in the Vault stands in `text`, in any form `_value_forms` makes, whole or a run of
        PART letters of it: one `Hit` (the entry's name and a place in `text`) per entry per stretch. `[]` only
        when every entry was read and searched, an empty Vault included.

        Raises `CannotMatch`, never answers `[]`, when: `caller` is not in CALLERS; the caller is past MOST_ASKS
        or MOST_FINDS this minute; `text` is not letters or bytes, or longer than MOST_TEXT; the list of entries
        or any entry's value cannot be read (off Windows, any entry); the search runs past MOST_SECONDS.

        A folder Low could read again (`LEFT_OPEN`) does not stop it: no value is handed out here."""
        if not isinstance(caller, str) or caller not in CALLERS:
            raise CannotMatch(NOT_A_CALLER)
        now = _clock()
        deadline = now + MOST_SECONDS
        _asks, finds = _asked(self._folder, caller, now)
        if isinstance(text, (bytes, bytearray, memoryview)):
            text = bytes(text)
            if len(text) > MOST_TEXT:
                raise CannotMatch(TOO_LONG)
            text = text.decode("latin-1")
        elif not isinstance(text, str):
            raise CannotMatch(NOT_TEXT)
        if len(text) > MOST_TEXT:
            raise CannotMatch(TOO_LONG)
        search = self._searchable()
        _on_time(deadline)
        if search.empty:
            return []
        found = _found_by(search.alone, search.alone_names, text, search.longest, deadline, standing_alone=True)
        squeezed = _Squeezed(text)
        _on_time(deadline)
        in_squeezed = _runs(search, squeezed.text, deadline)
        in_squeezed += _found_by(search.whole, search.whole_names, squeezed.text, search.longest, deadline)
        found += [(*squeezed.place(start, end), entry) for start, end, entry in in_squeezed]
        hits = _hits(found)
        if hits:
            with _ASKED_LOCK:
                finds.append(now)
        return hits
