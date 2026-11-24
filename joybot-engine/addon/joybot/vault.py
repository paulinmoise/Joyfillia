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
"""

from __future__ import annotations

import ipaddress
import json
import os
import re
import secrets
import sqlite3
import unicodedata
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from . import folder as folder_rules
from . import handed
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
    # A command that hands on text it hides (an encoded command, a line in a variable) may name the Vault unseen:
    # refused, never passed (brief 184). Any other text is read word by word above, whatever wraps it; what else
    # cannot be read asks on the guard's card (`actions.cannot_read`). Scripts are not opened here; the label is the wall.
    typed = args.get("command") if tool_name == "terminal" and isinstance(args, dict) else (
        args.get("data") if tool_name == "process_manage" and isinstance(args, dict) else None)
    if isinstance(typed, str) and len(typed) <= _READ_WHOLE:
        why = handed.untold(typed, files=False)
        if why in (handed.ENCODED, handed.IN_A_VARIABLE):
            return NOT_READ.format(why=why)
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
