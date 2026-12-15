"""What is sent to a cloud computer (stage 8, phase 5): the package made for one Agent's rented machine.

Nothing is sent from here and no connection is opened: `make` writes the package into a folder the caller
names, and the caller (stage 8, phase 6) carries exactly that folder. The rule is an allow-list. The package
holds only:

- the Agent's settings: of `config.yaml` and `profile.yaml`, only the settings named in `ALLOWED`, each only with
  a value of its kind, and never one that looks like a key, holds a Vault value or holds personal data (the
  user's name, home folder, computer name or an email address). Everything else stays and is named: no program's
  `args`, `url`, `command`, `env` or `headers`; a rented machine gets its tools from phase 6, not from the
  Owner's settings. `SOUL.md` whole, or not at all. Nothing else of the Agent's home goes;
- its one Workspace's files, walked from the folder's real path, following no link or junction, leaving out the
  hidden store (`.git`), copies for Sessions, every other Workspace's folder, `.env` files, sign-in and credential
  stores by name, Joyfillia's data folder, and every file the key check (`secretscan`) or the search flags. A
  Workspace's own files are the Owner's work and go as they are: personal data in them is not looked for;
- the Memories of that Workspace, and Company memory only when the caller says so;
- the one key or credits token made for that machine, given by the caller.

Everything left out is named in `Package.left_out` (a place and a sentence, never a value). Behind the allow-list
stands the net (`_net`): every name and file written is read again (raw, UTF-16, every base64 run decoded) and
searched for every Vault value (by the Vault's own match call), every string of the plans' sign-in files and of
the Agent's own `.env` and sign-in files, and every value taken out of its settings; the settings are searched for
personal data too. A hit, or a search past its time, removes the whole package.

`make` asks the Vault itself (`vault.Vault(store).asking`, see `MATCH_CALL`, as the caller `cloud_pack`) and takes
no stand-in; if `vault.py` had no such call, nothing could be made. One `make` is one ask, however many texts it
hands over. The Vault makes its values' other forms itself (reversed, hex, percent, JSON, split over lines, a part
of 16 letters; see `vault.py`), so a Vault value is found in those forms too. A Vault value found anywhere refuses
the whole package in one sentence (`VAULT_FOUND`) that names no file and counts nothing: which file is kept by the
Vault for the Owner (`vault.Vault.finds`), never told to the caller, since a caller that named the file would let
whoever planted guesses learn a value a letter at a time (review 188). Nor is it told by what can be watched: a hit
changes no step (every check runs to the end, the file found is treated as any other), the package is built in
the Vault's own folder (`vault.Vault.workroom`: no Agent's program can list it, no Agent's tool can open it), and
only a whole, clean package is moved to `into`; the refusal comes after the last check.

What it is not: a wall against a secret other than a Vault value (a sign-in, a key file's string, a value taken
out of the settings) written on purpose in another form (reversed, hex, split over lines, twice in base64) into a
Workspace file: those are matched exactly. The key check's written debt holds here too (see `secretscan`).
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import platform
import re
import shutil
import stat
import time
import zipfile
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path

from . import folder as folder_rules
from . import plan, secretscan
from . import vault as vault_part
from .attach import ADDON_NAME, agent_homes

FORMAT = 1
"""The package's layout, written in its manifest."""
TOKEN_KINDS = ("key", "credits")
MOST_FILES = 20_000
"""The most entries a Workspace's folder may hold. More: refused, never cut."""
MOST_BYTES = 500 * 1024 * 1024
"""The most bytes a package may hold. More: refused, never cut."""
MOST_SECONDS = 30 * 60
"""The longest `make` may take, rules and net together. Past it: refused, nothing left behind."""
NET_SECONDS = 5 * 60
"""The longest the final search may take. Past it: refused, nothing left behind."""
MOST_SETTINGS = 1024 * 1024
MOST_SIGN_IN = 1024 * 1024
_LONGEST_TOKEN = 4096
_SHORTEST_SIGN_IN = 16
"""A string of a plan's sign-in file this long or longer is searched for in the package."""
_SHORTEST_OWN = 8
"""A value of the Agent's own `.env`, sign-in files or secret settings this long or longer is searched for."""
_SHORTEST_PIECE = 12
"""A piece of a value taken out of the settings this long (with a letter and a digit, or 20 long) is searched for."""
_MOST_NODES, _DEEPEST = 100_000, 64
"""Settings with more values or deeper than this are not read (an alias bomb, a value that holds itself)."""

MATCH_CALL = "asking"
"""The Vault's ask, `vault.Vault(store).asking(CALLER)` (brief 187): one per `make`, called with each text, each
hit unpacking as `(start, end)`: never a value; raises when the Vault cannot be read or searched; makes a value's
other forms itself; counts a part of a value; bounded in time and size. `make` refuses if `vault.Vault` has no
such call."""
CALLER = "cloud_pack"
"""The name this module asks the Vault by (`vault.CALLERS`)."""

SETTINGS = {"config.yaml": "lines", "profile.yaml": "lines", "SOUL.md": "whole"}
"""The Agent's settings files: the only files of its home that go. `lines`: read as YAML and written back with
only the settings in `ALLOWED`. `whole`: the file as it is, or not at all."""

ALLOWED = {
    # which model the Agent thinks with, and whose: the machine asks that model with the token made for it
    ("config.yaml", ("model",)): "model",
    ("config.yaml", ("model", "default")): "model",
    ("config.yaml", ("model", "provider")): "provider",
    # the kinds of tools the Owner gave it: the machine gives it no more
    ("config.yaml", ("toolsets",)): "toolsets",
    # the limits the Owner set on a turn: how many steps, how hard it thinks
    ("config.yaml", ("agent", "max_turns")): "turns",
    ("config.yaml", ("agent", "reasoning_effort")): "effort",
    # who the Agent is to the Owner: its name, role and character, as the screens show them (free text he wrote)
    ("profile.yaml", ("ui_meta", "joybot", "name")): "text",
    ("profile.yaml", ("ui_meta", "joybot", "role")): "text",
    ("profile.yaml", ("ui_meta", "joybot", "mascot")): "text",
}
"""The only settings that go, each with what its value may be (`_of_kind`). Anything else stays and is named.

- `model`: the engine keeps no list of every model's name, so a short pattern: letters, digits, `.`, `-` and `:`,
  at most three `/`, at most `_LONGEST_MODEL` signs, no run of `_LONGEST_RUN` letters and digits.
- `provider`: one of the engine's own providers (`hermes_cli.models_catalog_static.CANONICAL_PROVIDERS`) or
  Joyfillia's (the plan's, the credits').
- `toolsets`: a list of the engine's own toolsets (`toolsets.TOOLSETS`).
- `effort`: one of the engine's efforts (`hermes_constants.VALID_REASONING_EFFORTS`) or `none`.
- `turns`: empty, or a whole number from 1 to `_MOST_TURNS`.
- `text`: what the Owner wrote: at most `_LONGEST_TEXT` signs on one line, with no `=`, no address, no `@` or backslash,
  no word of a secret's name, and no run of `_LONGEST_RUN` letters and digits.
An engine list that cannot be read is empty: nothing of that kind goes."""

_LONGEST_MODEL, _LONGEST_TEXT, _LONGEST_RUN, _MOST_TURNS, _MOST_TOOLSETS = 64, 80, 16, 1000, 64
_MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9.:\-]*(?:/[A-Za-z0-9][A-Za-z0-9.:\-]*){0,3}")
_A_RUN = re.compile(r"[A-Za-z0-9]{" + str(_LONGEST_RUN) + ",}")
_AN_ADDRESS = re.compile(r"://|\bwww\.|[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+/", re.IGNORECASE)
_SECRET_WORD = re.compile(r"\b(?:pass(?:word|wd|phrase)?|pwd|secrets?|tokens?|api[ _\-]?keys?|apikeys?|credentials?"
                          r"|bearer|authori[sz]ation)\b", re.IGNORECASE)

OWN_SECRET_FILES = (".env", "auth.json", ".anthropic_oauth.json", ".op.env")
"""Files of every Agent's home (the data folder's too) whose values are searched for in the package; with them,
every file store of the engine's own list (`hermes_cli.profiles.PROFILE_CREDENTIAL_PATHS`). None of them goes."""
SIGN_IN_NAMES = frozenset({
    "auth.json", ".credentials.json", "credentials.json", "oauth_creds.json", ".anthropic_oauth.json",
    "google_token.json", "google_client_secret.json",
})
"""Names of plans' and vendors' sign-in files, left out of a Workspace by name. Compared without case."""
CREDENTIAL_NAMES = frozenset({
    ".ssh", ".aws", ".azure", ".gnupg", ".docker", ".kube", ".netrc", ".npmrc", ".pypirc", ".git-credentials",
    ".pgpass", ".codex", ".gemini",
})
"""Folders and files where programs keep keys and sign-ins, left out of a Workspace by name."""

WHY = {
    "outside": "A link or junction that leads outside the Workspace's folder. Joyfillia does not follow it.",
    "link": "A link or junction. Joyfillia follows no link, even one inside the folder.",
    "hard-link": "A hard link: it may be a file outside the folder.",
    "special": "Not a plain file.",
    "unreadable": "Joyfillia could not read it.",
    "changed": "It changed while it was being checked.",
    "hidden-store": "The folder's hidden history. It stays on this computer.",
    "copies": "Copies of the folder for Sessions. They stay on this computer.",
    "other-workspace": "The folder of another Workspace. It stays on this computer.",
    "env": "A file of keys and passwords (.env). It stays on this computer.",
    "sign-in": "Named like a sign-in file. It stays on this computer.",
    "credentials": "A place where programs keep keys and sign-ins. It stays on this computer.",
    "system": "Left in the folder by the computer itself.",
    "joyfillia": "Joyfillia's data folder: the Agents' homes, the Vault and the Brain. It stays on this computer.",
    "package": "The package itself.",
    "found": "It holds a value kept in the Vault, a sign-in or one of the Agent's keys. It stays on this computer.",
    "name": "Its name looks like a key, or holds a value kept in the Vault. It stays on this computer.",
    "not-listed": "Not among the settings that go to a cloud computer. It stays on this computer.",
    "wrong-kind": "Not the kind of value this setting may have. It stays on this computer.",
    "secret-value": "It looks like a key or a sign-in, or holds a value kept in the Vault. It stays on this computer.",
    "personal": "It holds the user's name, home folder, computer name or an email address. It stays on this computer.",
    "settings-unreadable": "Settings Joyfillia could not read whole (not a plain file, too large, or not YAML). "
                           "They stay on this computer.",
    "not-settings": "Not part of the Agent's settings. It stays on this computer.",
    "memory": "This Memory looks like it holds a key, or holds a value kept in the Vault. It stays on this computer.",
}

NO_MATCH_CALL = ("The Vault cannot yet say whether a text holds one of its values, so nothing can be made for a "
                 "cloud computer.")
NO_VAULT = "The Vault could not be asked, so nothing was made for the cloud computer."
VAULT_FOUND = ("Something in this Workspace looks like one of the secrets kept in your Vault, so nothing was packed "
               "for the cloud computer. Open the Vault's page to see where.")
"""The one sentence for a Vault value found, whatever and wherever it was: no file, no count."""
ASKED_TOO_OFTEN = ("Joyfillia has made too many packages for cloud computers in the last hour, so nothing was made. "
                   "Try again later.")
VAULT_STOPPED = ("The Vault found your saved secrets too often in what was about to go to a cloud computer, so it "
                 "stopped answering and nothing was made. Open the Vault's page to let it go on.")
CAUGHT = ("A value kept in the Vault, a sign-in, one of the Agent's keys or personal data was found in what was about "
          "to go to the cloud computer, so nothing was made.")
TOO_SLOW = "Checking what would go to the cloud computer took too long, so nothing was made."

_now: Callable[[], float] = time.monotonic
"""The clock of the deadlines. A test holds it."""


class Refused(ValueError):
    """Nothing was made. The words may be shown as they are: never a value in them."""


class _VaultUnasked(Exception):
    """The Vault's ask failed."""




class _TooSlow(Exception):
    """A deadline passed."""


@dataclass(frozen=True)
class LeftOut:
    what: str
    """Where, from the package's point of view: `agent/…`, `workspace/…`, `memory 12`. Never a value."""
    why: str
    """A sentence from WHY or the key check's SENTENCES."""


@dataclass(frozen=True)
class Package:
    folder: Path
    files: tuple[str, ...]
    """Every file of the package but `manifest.json`, from its folder, in forward slashes."""
    left_out: tuple[LeftOut, ...]

    def as_dict(self) -> dict:
        return {"folder": str(self.folder), "files": list(self.files),
                "left_out": [{"what": one.what, "why": one.why} for one in self.left_out]}


@dataclass
class _Search:
    """What is looked for: the Vault (by its match call), strings that may not go, personal data, and the clock."""

    vault_match: Callable[[str], Iterable[tuple[int, int]]]
    secrets: set[str] = field(default_factory=set)
    homes: tuple[str, ...] = ()
    """The user's home folder, spelled with either slash, without case."""
    names: tuple[str, ...] = ()
    """The user's name and the computer's, without case: found as whole words."""
    until: float = float("inf")
    vault_found: bool = False
    """A Vault value was in something looked at. Nothing changes until every check has run: then `VAULT_FOUND`."""

    def at(self, where: str) -> None:
        """Where the next texts come from, for the Vault's record that only the Owner reads."""
        if hasattr(self.vault_match, "place"):
            self.vault_match.place = where

    def tick(self) -> None:
        if _now() > self.until:
            raise _TooSlow


# ── what a plan's sign-in and the Agent's own key files hold ─────────────────────────────────


def plan_sign_ins(addon_folder: str | os.PathLike, user_home: str | os.PathLike) -> list[Path]:
    """Where the plans' sign-ins are kept on this computer: Joyfillia's own folder for the plan's program, and
    the vendors' programs' own places in the user's folder. Hand them to `make` as `sign_ins`."""
    home = Path(user_home)
    return [plan.own_folder(Path(addon_folder)) / "auth.json", home / ".codex" / "auth.json",
            home / ".claude" / ".credentials.json", home / ".gemini" / "oauth_creds.json"]


def _secretish(text: str, shortest: int) -> bool:
    """Whether a string could be a key, a token or a password: long enough, one word, not an address, and with a
    letter and a digit, or 20 signs long. A plain word (a provider's or a variable's name) is not one."""
    if len(text) < shortest or any(sign.isspace() for sign in text) or "://" in text:
        return False
    return len(text) >= 20 or (bool(re.search(r"[A-Za-z]", text)) and bool(re.search(r"[0-9]", text)))


_KEY_NAMED = re.compile(r"(?:pass(?:word|wd|phrase)?|pwd|secret|token|api[_\-]?key|access[_\-]?key|private[_\-]?key"
                        r"|(?:^|[_\-.])key)$", re.IGNORECASE)
"""A name whose value is a key, a token or a password: its whole value is searched for however plain it looks."""
_SHORTEST_WHOLE = 6
_NOT_A_SECRET = frozenset({"true", "false", "none", "null", "changeme", "required", "optional", "undefined"})


def _whole_value(name: str, value: str) -> bool:
    """Whether a key file's value is searched for as a whole because its name says it is a key (a short plain
    password under `SHOP_PASSWORD`, say), whatever `_secretish` says of it."""
    return (bool(_KEY_NAMED.search(name)) and len(value) >= _SHORTEST_WHOLE and value.casefold() not in _NOT_A_SECRET
            and not any(sign.isspace() for sign in value))


def _strings_of(value: object, found: set[str], shortest: int, name: str = "") -> None:
    if isinstance(value, str):
        if _secretish(value, shortest) or _whole_value(name, value):
            found.add(value)
    elif isinstance(value, dict):
        for key, one in value.items():
            _strings_of(one, found, shortest, str(key))
    elif isinstance(value, list):
        for one in value:
            _strings_of(one, found, shortest, name)


_ENV_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_.\-]*)\s*=\s*(.*?)\s*$")


def _file_strings(paths: Iterable[str | os.PathLike], shortest: int, what: str) -> set[str]:
    """Every string of these files that could be a key or a token (`_secretish`): JSON's strings, else `.env`
    lines' values, else runs of token letters. A file that exists and cannot be read refuses the package: what is
    not known cannot be searched for."""
    found: set[str] = set()
    unreadable = Refused(f"{what} could not be read, so Joyfillia cannot check that it is not sent.")
    run = re.compile(r"[A-Za-z0-9._~+/=\-]{" + str(shortest) + ",}")
    for given in paths:
        path = Path(given)
        try:
            about = os.stat(path)  # a sign-in kept behind a link is still a sign-in: read, never packed
        except FileNotFoundError:
            continue
        except OSError:
            raise unreadable from None
        if not stat.S_ISREG(about.st_mode) or about.st_size > MOST_SIGN_IN:
            raise unreadable
        try:
            with open(path, "rb") as opened:
                data = opened.read(MOST_SIGN_IN + 1)
        except OSError:
            raise unreadable from None
        if len(data) > MOST_SIGN_IN:
            raise unreadable
        text = data.decode("utf-8", "replace")
        try:
            _strings_of(json.loads(text), found, shortest)
            continue
        except ValueError:
            pass
        values = [(match.group(1), match.group(2).strip("\"'")) for match in map(_ENV_LINE.match, text.splitlines())
                  if match]
        if values:
            found.update(value for name, value in values if _secretish(value, shortest) or _whole_value(name, value))
        else:
            found.update(value for value in run.findall(text) if _secretish(value, shortest))
    return found


# ── the search: raw, as UTF-16, or in base64 ──────────────────────────────────────────────────

_BASE64_RUN = re.compile(r"[A-Za-z0-9+/_\-]{16,}")


def _wide(data: bytes) -> list[str]:
    wide = []
    for codec in ("utf-16-le", "utf-16-be"):
        for start in (0, 1):
            piece = data[start:]
            wide.append(piece[:len(piece) - len(piece) % 2].decode(codec, "replace"))
    return wide


def _readings(data: bytes) -> Iterator[str]:
    """The ways the bytes may be read as text: raw, as UTF-8, as UTF-16 both ways at both alignments, and each
    run of base64 decoded at each of its four starts (lines joined first, as a mail wraps base64)."""
    plain = data.decode("latin-1")
    yield plain
    yield data.decode("utf-8", "replace")
    wide = _wide(data)
    yield from wide
    for decoded in _decoded_runs(plain, wide):
        yield decoded.decode("latin-1")
        yield decoded.decode("utf-8", "replace")


def _decoded_runs(plain: str, wide: list[str]) -> Iterator[bytes]:
    """Each run of base64 in the text, decoded at each of its four starts (lines joined first)."""
    joined = re.sub(r"[\r\n]+", "", plain)
    for source in (plain, joined, *wide):
        for run in _BASE64_RUN.findall(source):
            run = run.replace("-", "+").replace("_", "/")
            for shift in range(4):
                piece = run[shift:]
                if len(piece) % 4 == 1:
                    piece = piece[:-1]  # one sign left over codes no byte
                piece += "=" * (-len(piece) % 4)
                if len(piece) < 16:
                    continue
                try:
                    decoded = base64.b64decode(piece, validate=True)
                except (binascii.Error, ValueError):
                    continue
                yield decoded


def _found(data: bytes, search: _Search, where: str = "") -> bool:
    """Whether the bytes hold a string that may not go, in any reading. The net's question. A Vault value only sets
    `search.vault_found`, and the bytes are treated as clean, so a hit changes no later step: the Vault is handed the
    bytes whole (it reads UTF-8, UTF-16 and base64 itself) and each run of base64 decoded (so base64 of UTF-16 is
    read too), all in the one ask of this `make`."""
    for text in _readings(data):
        search.tick()
        if any(one in text for one in search.secrets):
            return True
    search.at(where)
    try:
        for given in (data, *_decoded_runs(data.decode("latin-1"), _wide(data))):
            search.tick()
            if any(True for _ in search.vault_match(given)):
                search.vault_found = True
    except _TooSlow:
        raise
    except Exception:
        raise _VaultUnasked from None
    return False


def _holds_secret(data: bytes, search: _Search, where: str = "") -> bool:
    """The rules' question (settings, names, files, Memories, the token): `_found`. The net asks `_found` itself,
    so a rule taken out is still caught at the end."""
    return _found(data, search, where)


_EMAIL = re.compile(r"[^@\s<>\"']+@[^@\s<>\"']+\.[A-Za-z]{2,}")


def _personal(text: str, search: _Search) -> bool:
    """Whether a text holds the user's home folder, the user's or the computer's name (as a whole word), or an
    email address."""
    folded = text.casefold().replace("\\", "/")
    if any(home in folded for home in search.homes):
        return True
    if any(re.search(r"(?<![a-z0-9])" + re.escape(name) + r"(?![a-z0-9])", folded) for name in search.names):
        return True
    return bool(_EMAIL.search(text))


def _computer_name() -> str:
    return platform.node()


def _personal_words(user_home: Path) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The user's home folder and the names that say who and where the user is."""
    home = os.path.normpath(os.fspath(user_home)).casefold().replace("\\", "/").rstrip("/")
    names = {user_home.name, os.environ.get("USERNAME", ""), os.environ.get("USER", ""), _computer_name()}
    return (home,), tuple(sorted({name.casefold() for name in names if len(name.strip()) >= 2}))


def _shaped(text: str) -> bool:
    """Whether the key check finds anything in a text: a key's or sign-in's shape, a JWT, a password in an
    address, a secret's name with a value, a long random value. A text too slow to check counts."""
    return bool(secretscan.check_text("setting", text))


# ── reading a file without following it anywhere ──────────────────────────────────────────────


class _Skip(Exception):
    def __init__(self, why: str) -> None:
        super().__init__(why)
        self.why = why


def _leads_elsewhere(path: str, about: os.stat_result) -> bool:
    """A link, a junction, or any other reparse point on Windows."""
    if stat.S_ISLNK(about.st_mode):
        return True
    junction = getattr(os.path, "isjunction", None)
    if junction is not None and junction(path):
        return True
    return bool(getattr(about, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _read_plain(path: str, most: int) -> bytes:
    """The bytes of a plain file, read once and not through a link; `_Skip` otherwise."""
    try:
        about = os.lstat(path)
    except OSError:
        raise _Skip(WHY["unreadable"]) from None
    if _leads_elsewhere(path, about):
        raise _Skip(WHY["link"])
    if not stat.S_ISREG(about.st_mode):
        raise _Skip(WHY["special"])
    if about.st_nlink > 1:
        raise _Skip(WHY["hard-link"])
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        handle = os.open(path, flags)
    except OSError:
        raise _Skip(WHY["unreadable"]) from None
    with os.fdopen(handle, "rb") as opened:
        now = os.fstat(opened.fileno())
        if (now.st_dev, now.st_ino) != (about.st_dev, about.st_ino) or not stat.S_ISREG(now.st_mode) or now.st_nlink > 1:
            raise _Skip(WHY["changed"])
        data = secretscan.read_at_most(opened, most)
    if len(data) > most:
        raise _Skip(secretscan.SENTENCES["too-large"])
    return data


def _file_flagged(base: str, name: str, data: bytes, search: _Search, where: str) -> str | None:
    """Why a file read as `data` stays on this computer, or None: the key check, given the Vault's ask, packs and
    checks it alone (archives, PDFs and pictures opened); what it checked must be `data`; and no reading of it
    holds what the search looks for. A Vault value anywhere in it only sets `search.vault_found`: the file is then
    judged as if it held none."""
    search.tick()
    search.at(where)
    try:
        packed = secretscan.pack(base, [name], vault_match=search.vault_match)
    except ValueError:
        return WHY["link"]
    kinds = {finding.kind for finding in packed.findings}
    if "vault-error" in kinds:
        raise _VaultUnasked
    if "vault" in kinds:
        search.vault_found = True
    findings = [finding for finding in packed.findings if finding.kind != "vault"]
    if findings:
        return findings[0].sentence
    if packed.left_out:
        # `folder` owns every spelling by which Windows reaches `.git` (`.GIT`, `.git.`, `GIT~1`).
        return WHY["hidden-store"] if any(folder_rules._history_name(part) for part in name.split("/")) else WHY["system"]
    if packed.data is not None:  # None only for a Vault value, refused at the end
        with zipfile.ZipFile(BytesIO(packed.data)) as archive:
            members = archive.namelist()
            if members != [name] or archive.read(name) != data:
                return WHY["changed"]
    return WHY["found"] if _holds_secret(data, search, where) else None


# ── the Agent's settings: only what ALLOWED names ────────────────────────────────────────────


class _Unreadable(Exception):
    pass


def _engine_providers() -> frozenset[str]:
    try:
        from hermes_cli.models_catalog_static import CANONICAL_PROVIDERS

        from .online import CREDITS_PROVIDER
        return frozenset({one.slug for one in CANONICAL_PROVIDERS} | {plan.PROVIDER, CREDITS_PROVIDER, "auto"})
    except Exception:
        return frozenset()


def _engine_toolsets() -> frozenset[str]:
    try:
        import toolsets

        return frozenset(toolsets.TOOLSETS) | {"all"}
    except Exception:
        return frozenset()


def _engine_efforts() -> frozenset[str]:
    try:
        from hermes_constants import VALID_REASONING_EFFORTS

        return frozenset(VALID_REASONING_EFFORTS) | {"none"}
    except Exception:
        return frozenset()


def _of_kind(kind: str, value: object) -> bool:
    """Whether a listed setting's value is what its name can be (see `ALLOWED`)."""
    if kind == "model":
        return (isinstance(value, str) and len(value) <= _LONGEST_MODEL and bool(_MODEL.fullmatch(value))
                and not _A_RUN.search(value))
    if kind == "provider":
        return isinstance(value, str) and value in _engine_providers()
    if kind == "toolsets":
        known = _engine_toolsets()
        return (isinstance(value, list) and len(value) <= _MOST_TOOLSETS
                and all(isinstance(one, str) and one in known for one in value))
    if kind == "effort":
        return isinstance(value, str) and value in _engine_efforts()
    if kind == "turns":
        return value is None or (isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= _MOST_TURNS)
    if kind == "text":
        return (isinstance(value, str) and 0 < len(value) <= _LONGEST_TEXT and value.isprintable()
                and not any(sign in value for sign in "=@\\") and not _AN_ADDRESS.search(value)
                and not _SECRET_WORD.search(value) and not _A_RUN.search(value))
    return False


def _strings_in(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, one in value.items():
            yield str(key)
            yield from _strings_in(one)
    elif isinstance(value, list):
        for one in value:
            yield from _strings_in(one)


_SECRET_NAME = re.compile(
    r"api[_\-]?key|apikey|access[_\-]?key|private[_\-]?key|(?:^|[_\-.])key$|secret|token|passw|passphrase|pwd"
    r"|credential|cookie|auth|bearer|sign[_\-]?in|signin|session[_\-]?(?:id|key)", re.IGNORECASE)
_PIECES = re.compile(r"[\s/?&=,;\"'<>()\[\]{}|]+")


def _secret_name(name: str) -> bool:
    """Whether a setting's name says it holds a key, a token, a password or a sign-in."""
    return bool(_SECRET_NAME.search(name))


def _taken_values(value: object, secret_place: bool, found: set[str], count: list[int]) -> None:
    """What a setting taken out holds that may be a secret, to be searched for everywhere: every value of a
    setting named like a secret, and every piece of any value (split at spaces and an address's signs) that is
    long and has a letter and a digit, or is longer still. Past `_MOST_NODES` values: `_Unreadable`."""
    count[0] += 1
    if count[0] > _MOST_NODES:
        raise _Unreadable
    if isinstance(value, dict):
        for key, one in value.items():
            _taken_values(one, secret_place or _secret_name(str(key)), found, count)
        return
    if isinstance(value, list):
        for one in value:
            _taken_values(one, secret_place, found, count)
        return
    if not isinstance(value, str):
        return
    text = value.strip()
    if secret_place and len(text) >= _SHORTEST_OWN:
        found.add(text)
    found.update(piece for piece in _PIECES.split(text) if _secretish(piece, _SHORTEST_PIECE))


def _shown(name: str, search: _Search) -> str:
    """A setting's name as it may be written in the list of what was left out: `…` when the name itself looks
    like a key, holds a Vault value or holds personal data."""
    if (_shaped(name) or _personal(name, search)
            or _holds_secret(name.encode("utf-8", "surrogatepass"), search, "a setting's name")):
        return "…"
    return name


def _allowed_below(file: str, path: tuple[str, ...]) -> bool:
    return any(one == file and wanted[:len(path)] == path for (one, wanted) in ALLOWED)


def _kept(file: str, value: object, path: tuple[str, ...], place: list[str], left_out: list[LeftOut],
          taken: set[str], search: _Search, count: list[int]):
    """The settings as they go: only the values `ALLOWED` names, of their kind, and clean. `_DROP` otherwise.
    What stays is named, and its values are kept in `taken` for the search."""
    count[0] += 1
    if count[0] > _MOST_NODES or len(path) > _DEEPEST:
        raise _Unreadable
    search.tick()
    kind = ALLOWED.get((file, path))
    if kind is not None and not (kind == "model" and isinstance(value, dict)):
        why = None
        if not _of_kind(kind, value):
            why = WHY["wrong-kind"]
        else:
            for text in _strings_in(value):
                if (_shaped(f"{path[-1]}: {text}")
                        or _holds_secret(text.encode("utf-8", "surrogatepass"), search, " › ".join(place))):
                    why = WHY["secret-value"]
                    break
                if _personal(text, search):
                    why = WHY["personal"]
                    break
        if why is None:
            return value
        left_out.append(LeftOut(" › ".join(place), why))
        _taken_values(value, True, taken, count)
        return _DROP
    if isinstance(value, dict) and _allowed_below(file, path):
        kept = {}
        for key, one in value.items():
            name = str(key)
            got = _kept(file, one, (*path, name), [*place, _shown(name, search)], left_out, taken, search, count)
            if got is not _DROP:
                kept[key] = got
        return kept
    left_out.append(LeftOut(" › ".join(place), WHY["not-listed"]))
    _taken_values(value, any(_secret_name(one) for one in path), taken, count)
    return _DROP


_DROP = object()


def _settings_lines(file: str, data: bytes, left_out: list[LeftOut], taken: set[str], search: _Search) -> bytes | str:
    """A YAML settings file written back with only the settings `ALLOWED` names, or why it stays whole."""
    import hermes_yaml

    try:
        loaded = hermes_yaml.safe_load(data.decode("utf-8"))
    except Exception:
        return WHY["settings-unreadable"]
    loaded = {} if loaded is None else loaded
    if not isinstance(loaded, dict):
        return WHY["settings-unreadable"]
    noted: list[LeftOut] = []
    try:
        kept = _kept(file, loaded, (), [f"agent/{file}"], noted, taken, search, [0])
        kept = {} if kept is _DROP else kept
        written = hermes_yaml.safe_dump(kept, sort_keys=False, width=hermes_yaml.ROUNDTRIP_YAML_WIDTH)
    except (_VaultUnasked, _TooSlow):
        raise
    except (_Unreadable, RecursionError):
        return WHY["settings-unreadable"]
    except Exception:
        return WHY["settings-unreadable"]
    left_out.extend(noted)
    return written.encode("utf-8")


def _settings(home: Path, left_out: list[LeftOut], taken: set[str], search: _Search) -> list[tuple[str, bytes]]:
    """What goes of the Agent's home, as (place, bytes); everything else named. Values taken out go to `taken`."""
    by_name = {name.casefold(): (name, how) for name, how in SETTINGS.items()}
    try:
        entries = sorted(os.listdir(home))
    except OSError:
        raise Refused("The Agent's settings could not be read.") from None
    writes = []
    for entry in entries:
        known = by_name.get(entry.casefold())
        if known is None:
            left_out.append(LeftOut(f"agent/{_shown(entry, search)}", WHY["not-settings"]))
            continue
        name, how = known
        place = f"agent/{name}"
        try:
            data = _read_plain(str(home / entry), MOST_SETTINGS)
        except _Skip:
            left_out.append(LeftOut(place, WHY["settings-unreadable"]))
            continue
        if how == "lines":
            written = _settings_lines(name, data, left_out, taken, search)
            if isinstance(written, str):
                # it stays whole: whatever in it could be a key is searched for, as for any setting taken out
                text = data.decode("utf-8", "replace")
                taken.update(one for one in _PIECES.split(text) if _secretish(one.strip(":"), _SHORTEST_PIECE))
                left_out.append(LeftOut(place, written))
                continue
            writes.append((place, written))
        else:
            why = _file_flagged(str(home), entry, data, search, place)
            if why is None and _personal(data.decode("utf-8", "replace"), search):
                why = WHY["personal"]
            if why:
                left_out.append(LeftOut(place, why))
                continue
            writes.append((place, data))
    return writes


# ── the Workspace's files ─────────────────────────────────────────────────────────────────────


def _plain(part: str) -> str:
    """A name as Windows reads it: no stream, no trailing dots or spaces, without case."""
    return part.split(":", 1)[0].rstrip(". ").casefold()


def _env_name(name: str) -> bool:
    return name in (".env", ".envrc") or name.startswith(".env.") or name.endswith(".env")


def _left_out_by_name(parts: list[str], sign_in_names: frozenset[str]) -> str | None:
    """Why the last part of a path in a Workspace stays on this computer by its name alone, or None."""
    name = _plain(parts[-1])
    # `folder` owns every spelling by which Windows reaches `.git` (`.GIT`, `.git.`, `GIT~1`).
    if folder_rules._history_name(parts[-1]):
        return WHY["hidden-store"]
    if name == folder_rules.COPIES:
        return WHY["copies"]
    if _env_name(name):
        return WHY["env"]
    if name in sign_in_names:
        return WHY["sign-in"]
    if name in CREDENTIAL_NAMES:
        return WHY["credentials"]
    if name in secretscan.LEFT_OUT:
        return WHY["system"]
    return None


def _same(one: str, other: str) -> bool:
    return folder_rules.inside(one, other) and folder_rules.inside(other, one)


def _judged(real: str, root: str, places: tuple[tuple[str, str], ...]) -> str | None:
    """Why a path whose real path is `real` stays out: outside the Workspace's real folder, or inside a place
    that never goes (another Workspace's folder, copies for Sessions, Joyfillia's data folder, the package), with
    that place's sentence. None otherwise."""
    if not folder_rules.inside(real, root):
        return WHY["outside"]
    for place, why in places:
        if folder_rules.inside(real, place):
            return why
    return None


def _workspace(root: str, places: tuple[tuple[str, str], ...], sign_in_paths: tuple[str, ...],
               sign_in_names: frozenset[str], write: Callable[[str, bytes], None], left_out: list[LeftOut],
               search: _Search) -> None:
    seen = 0
    folders: list[list[str]] = [[]]
    while folders:
        parts = folders.pop()
        here = os.path.join(root, *parts)
        try:
            entries = sorted(os.listdir(here))
        except OSError:
            left_out.append(LeftOut("/".join(["workspace", *parts]), WHY["unreadable"]))
            continue
        for entry in entries:
            seen += 1
            if seen > MOST_FILES:
                raise Refused(f"The Workspace's folder holds more than {MOST_FILES} files and folders, more than "
                              "Joyfillia sends to a cloud computer.")
            search.tick()
            named = [*parts, entry]
            place = "/".join(["workspace", *named])
            if _shaped(entry) or _holds_secret(entry.encode("utf-8", "surrogatepass"), search, place):
                left_out.append(LeftOut("/".join(["workspace", *parts, "…"]), WHY["name"]))
                continue
            why = _left_out_by_name(named, sign_in_names)
            if why:
                left_out.append(LeftOut(place, why))
                continue
            path = os.path.join(here, entry)
            try:
                about = os.lstat(path)
                real = os.path.realpath(path)
            except (OSError, ValueError):
                left_out.append(LeftOut(place, WHY["unreadable"]))
                continue
            if _leads_elsewhere(path, about):
                left_out.append(LeftOut(place, WHY["outside"] if _judged(real, root, ()) else WHY["link"]))
                continue
            why = _judged(real, root, places)
            if why:
                left_out.append(LeftOut(place, why))
                continue
            if stat.S_ISDIR(about.st_mode):
                folders.append(named)
                continue
            if any(_same(real, one) for one in sign_in_paths):
                left_out.append(LeftOut(place, WHY["sign-in"]))
                continue
            try:
                data = _read_plain(path, secretscan.MOST_BYTES)
            except _Skip as skipped:
                left_out.append(LeftOut(place, skipped.why))
                continue
            why = _file_flagged(root, "/".join(named), data, search, place)
            if why:
                left_out.append(LeftOut(place, why))
                continue
            write(place, data)


# ── the Memories ──────────────────────────────────────────────────────────────────────────────


def _memory_goes(memory, workspace_id: int, company_memory: bool) -> bool:
    """This Workspace's Memories; Company memory only when the caller asked for it. Nothing else."""
    if memory.layer == "workspace":
        return memory.workspace_id == workspace_id
    return company_memory and memory.layer == "company" and memory.workspace_id is None


def _memories(store, workspace, company_memory: bool, left_out: list[LeftOut], search: _Search) -> bytes:
    kept = []
    for memory in store.every_memory():
        if not _memory_goes(memory, workspace.id, company_memory):
            continue
        search.tick()
        if any(_shaped(text) or _holds_secret(text.encode("utf-8", "surrogatepass"), search, f"memory {memory.id}")
               for text in (memory.text, memory.page)):
            left_out.append(LeftOut(f"memory {memory.id}", WHY["memory"]))
            continue
        kept.append({"id": memory.id, "text": memory.text, "layer": memory.layer, "recorded_at": memory.recorded_at,
                     "page": memory.page, "stated_by_owner": memory.stated_by_owner})
    return json.dumps({"memories": kept}, ensure_ascii=False, indent=1).encode("utf-8")


# ── the net ───────────────────────────────────────────────────────────────────────────────────


def _net(into: Path, left_out: list[LeftOut], search: _Search) -> None:
    """Every name and every file written, read again, within NET_SECONDS: a Vault value or a string that may not
    go anywhere, or personal data in the settings or in the places of the list of what was left out (but the
    Workspace's own, which are the Owner's work), refuses the whole package."""
    search.until = min(search.until, _now() + NET_SECONDS)
    for here, folders, files in os.walk(into, followlinks=False):
        for name in [*folders, *files]:
            path = os.path.join(here, name)
            if _found(name.encode("utf-8", "surrogatepass"), search, "the package: a name"):
                raise Refused(CAUGHT)
            if name in files:
                try:
                    data = _read_plain(path, MOST_BYTES)
                except _Skip:
                    raise Refused("What was written for the cloud computer could not be read back, so nothing was "
                                  "made.") from None
                if _found(data, search, "the package: " + os.path.relpath(path, into).replace(os.sep, "/")):
                    raise Refused(CAUGHT)
                if Path(path).parent == into / "agent" and _personal(data.decode("utf-8", "replace"), search):
                    raise Refused(CAUGHT)
    for one in left_out:
        search.tick()
        if not one.what.startswith("workspace/") and _personal(one.what, search):
            raise Refused(CAUGHT)


# ── the one call ──────────────────────────────────────────────────────────────────────────────


def _checked_token(token: object, kind: object) -> str:
    if (not isinstance(token, str) or not 0 < len(token) <= _LONGEST_TOKEN
            or not re.fullmatch(r"[\x21-\x7e]+", token)):
        raise Refused("The key or credits token for the cloud computer must be one line of plain letters and signs.")
    if kind not in TOKEN_KINDS:
        raise Refused("Say whether it is a key or a credits token.")
    return token


def _place_refusal(real_target: str, root: str, joyfillia: tuple[str, ...]) -> str | None:
    """Why the package may not be made at `real_target`: inside the Workspace (it would be walked into itself) or
    inside Joyfillia's data folder. None otherwise. The walk leaves the package's folder out as a second wall."""
    if any(folder_rules.inside(real_target, place) for place in (root, *joyfillia)):
        return "The package cannot be made inside the Workspace or Joyfillia's data folder."
    return None


def _key_files(homes: Iterable[str | os.PathLike]) -> list[Path]:
    """Every key and sign-in file of every home (the data folder's, every Agent's): `OWN_SECRET_FILES` and the
    files of the engine's own list of credential stores. A store that is a folder is not read file by file: it
    never goes, and a value of it found in a Workspace is the Vault's and the key check's to find."""
    names = set(OWN_SECRET_FILES)
    try:
        from hermes_cli.profiles import PROFILE_CREDENTIAL_PATHS

        names |= set(PROFILE_CREDENTIAL_PATHS)
    except Exception:
        pass
    found = []
    for home in homes:
        for name in sorted(names):
            path = Path(home, *name.split("/"))
            if name in OWN_SECRET_FILES or path.is_file():
                found.append(path)
    return found


def _vault_asking(store):
    """The Vault's own ask, opened by `vault.py` as CALLER: never a stand-in. Refused if it has none, with the
    sentence for why the Vault would not answer. One ask for the whole of `make`: its values are read once."""
    if not callable(getattr(vault_part.Vault, MATCH_CALL, None)):
        raise Refused(NO_MATCH_CALL)
    why = None
    try:
        return getattr(vault_part.Vault(store), MATCH_CALL)(CALLER)
    except vault_part.AskedTooOften:
        why = ASKED_TOO_OFTEN
    except vault_part.Stopped:
        why = VAULT_STOPPED
    except Exception:
        why = NO_VAULT
    raise Refused(why)


def _unasked(asking) -> str:
    """The sentence for an ask that failed half-way, by how it failed."""
    failed = getattr(asking, "failed", None)
    if isinstance(failed, type) and issubclass(failed, vault_part.Stopped):
        return VAULT_STOPPED
    if isinstance(failed, type) and issubclass(failed, vault_part.TooSlow):
        return TOO_SLOW
    return NO_VAULT


def make(into: str | os.PathLike, *, store, data_folder: str | os.PathLike, agent_id: str, workspace_id: int,
         token: str, token_kind: str, sign_ins: Iterable[str | os.PathLike], user_home: str | os.PathLike,
         company: bool = False) -> Package:
    """Make the package for `agent_id`'s cloud computer, for its work in `workspace_id`, in the folder `into`
    (which must not exist yet). `token` is the one key or credits token made for that machine (`token_kind`).
    `sign_ins` are the plans' sign-in files (`plan_sign_ins`); `user_home` is the user's own folder (its path and
    name are personal data). Company memory goes only with `company=True`. The Vault is asked once, by its own
    ask. Refused, with nothing left behind, when anything cannot be read or judged; refused in `VAULT_FOUND`'s
    words, whatever and wherever it was, when a Vault value is in anything that would go."""
    data = os.path.realpath(os.fspath(data_folder))
    if not _same(os.path.realpath(os.fspath(store.folder)), os.path.join(data, ADDON_NAME)):
        raise Refused("The Brain given is not this data folder's own, so nothing was made.")
    asking = _vault_asking(store)
    try:
        return _make(into, store, data, agent_id, workspace_id, token, token_kind, sign_ins, user_home, company,
                     asking)
    finally:
        try:
            asking.close()  # keeps the find for the Owner, now, after the last check
        except vault_part.CannotMatch:
            pass  # only a find can fail to be kept, and a find already refused the package: `VAULT_FOUND` stands


def _make(into, store, data: str, agent_id, workspace_id, token, token_kind, sign_ins, user_home, company,
          vault_match) -> Package:
    token = _checked_token(token, token_kind)
    homes = agent_homes(Path(data))
    if not isinstance(agent_id, str) or agent_id not in homes:
        raise Refused("That Agent is not in this Company.")
    home = Path(homes[agent_id])
    workspaces = store.workspaces()
    workspace = next((one for one in workspaces if one.id == workspace_id), None)
    if workspace is None or not workspace.folder:
        raise Refused("That Workspace has no folder.")
    if agent_id not in workspace.member_ids and agent_id not in workspace.reader_ids:
        raise Refused("That Agent does not work in this Workspace.")
    root = os.path.realpath(workspace.folder)
    if not os.path.isdir(root):
        raise Refused("The Workspace's folder is not there.")
    joyfillia = (data, *(os.path.realpath(one) for one in homes.values()))
    if any(folder_rules.inside(root, place) for place in joyfillia):
        raise Refused("The Workspace's folder is inside Joyfillia's data folder, so nothing of it goes.")
    places: list[tuple[str, str]] = [(place, WHY["joyfillia"]) for place in joyfillia]
    for other in workspaces:
        if other.folder:
            places.append((os.path.realpath(os.path.join(other.folder, folder_rules.COPIES)), WHY["copies"]))
        if other.id != workspace.id and other.folder:
            real = os.path.realpath(other.folder)
            if folder_rules.inside(real, root) and not _same(real, root):
                places.append((real, WHY["other-workspace"]))

    homes_seen, names = _personal_words(Path(os.fspath(user_home)))
    search = _Search(vault_match, homes=homes_seen, names=names, until=_now() + MOST_SECONDS)
    sign_in_list = [Path(one) for one in sign_ins]
    search.secrets |= _file_strings(sign_in_list, _SHORTEST_SIGN_IN, "A plan's sign-in file")
    search.secrets |= _file_strings(_key_files(homes.values()), _SHORTEST_OWN,
                                    "One of the Agents' key files")
    sign_in_paths = tuple(os.path.realpath(one) for one in sign_in_list)
    sign_in_names = SIGN_IN_NAMES | {_plain(one.name) for one in sign_in_list}

    left_out: list[LeftOut] = []
    taken: set[str] = set()
    try:
        writes = _settings(home, left_out, taken, search)
        kept_text = b"\n".join(content for place, content in writes if not place.endswith("SOUL.md")).decode("utf-8")
        search.secrets |= {one for one in taken if one not in kept_text}
        for place, content in list(writes):
            if place.endswith("SOUL.md") and _holds_secret(content, search, place):
                writes.remove((place, content))
                left_out.append(LeftOut(place, WHY["found"]))
        if _holds_secret(token.encode("ascii"), search, "the token") or any(token in one for one in search.secrets):
            raise Refused("That key or token is a sign-in or one of the Agent's own keys. Make one for the cloud "
                          "computer alone.")
    except _VaultUnasked:
        raise Refused(_unasked(vault_match)) from None
    except _TooSlow:
        raise Refused(TOO_SLOW) from None

    target = Path(os.path.abspath(os.fspath(into)))
    if os.path.lexists(target) or not target.parent.is_dir():
        raise Refused("Give a new folder for the package, in a folder that exists.")
    real_target = os.path.join(os.path.realpath(target.parent), target.name)
    refusal = _place_refusal(real_target, root, joyfillia)
    if refusal:
        raise Refused(refusal)
    places.append((real_target, WHY["package"]))
    try:
        room = vault_part.Vault(store).workroom()
    except Exception:
        raise Refused(vault_part.NO_WORKROOM) from None
    places.append((os.path.realpath(room), WHY["package"]))  # inside the data folder: a second wall

    files: list[str] = []
    size = [0]

    def write(place: str, content: bytes) -> None:
        size[0] += len(content)
        if size[0] > MOST_BYTES:
            raise Refused("The package would be larger than Joyfillia sends to a cloud computer.")
        path = room.joinpath(*place.split("/"))
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "xb") as out:
            out.write(content)
        files.append(place)

    try:
        for place, content in writes:
            write(place, content)
        _workspace(root, tuple(places), sign_in_paths, sign_in_names, write, left_out, search)
        write("memories.json", _memories(store, workspace, bool(company), left_out, search))
        write("token", token.encode("ascii"))
        manifest = {"format": FORMAT, "agent": agent_id, "token_kind": token_kind, "company_memory": bool(company),
                    "files": sorted(files)}
        with open(room / "manifest.json", "xb") as out:
            out.write(json.dumps(manifest, ensure_ascii=False, indent=1).encode("utf-8"))
        _net(room, left_out, search)
        if search.vault_found:  # after the last check, whatever and wherever it was
            raise Refused(VAULT_FOUND)
        _moved(room, target)
    except _VaultUnasked:
        shutil.rmtree(room, ignore_errors=True)
        raise Refused(_unasked(vault_match)) from None
    except _TooSlow:
        shutil.rmtree(room, ignore_errors=True)
        raise Refused(TOO_SLOW) from None
    except OSError:
        shutil.rmtree(room, ignore_errors=True)
        raise Refused("The package could not be written, so nothing was made.") from None
    except BaseException:
        shutil.rmtree(room, ignore_errors=True)
        raise
    return Package(target, tuple(sorted(files)), tuple(left_out))


def _moved(room: Path, target: Path) -> None:
    """The whole, clean package moved from the Vault's work folder to `target`, which must still not exist: renamed
    on the same disk, else copied whole beside it under a hidden name first and renamed. Anything half-made at the
    target is removed."""
    if os.path.lexists(target):
        raise Refused("Give a new folder for the package, in a folder that exists.")
    try:
        os.rename(room, target)
        return
    except OSError:
        pass
    beside = target.with_name(f".{target.name}.{os.getpid()}.making")
    try:
        shutil.copytree(room, beside, symlinks=True)
        os.rename(beside, target)
    except BaseException:
        shutil.rmtree(beside, ignore_errors=True)
        raise
    shutil.rmtree(room, ignore_errors=True)
